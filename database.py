import sqlite3
import json as js
import hashlib
import re

def column_exists(cursor, table, column):
    rows = cursor.execute(f"PRAGMA table_info({table})").fetchall()
    cols = [r[1] for r in rows]
    return column in cols

class MarketLabDataBase:

    def __init__(self, name):
        self.name = name
        self.conn = sqlite3.connect(self.name)
        self.cursor = self.conn.cursor()

    def create_database(self, symbol, timeframe):
        self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS candles(
                    open_time INTEGER PRIMARY KEY,
                    open REAL,
                    high REAL,
                    low REAL,
                    close REAL,
                    volume REAL, 
                    close_time REAL,
                    quote_asset_vol REAL, 
                    number_of_trades REAL,
                    taker_buy_base_asset_volume REAL,
                    taker_buy_quote_asset_volume REAL)""")
        
        self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS status(
                    open_time INTEGER PRIMARY KEY)""")
        
        self.cursor.execute("""CREATE TABLE IF NOT EXISTS database_metadata(for_marketlab INTEGER,
        symbol TEXT,
        timeframe TEXT,
        custom_module TEXT PRIMARY KEY,
        custom_module_path TEXT,
        custom_events_dict_name TEXT,
        custom_indicators_dict_name TEXT)""")

        self.database_commit()

        self.cursor.execute("""
                INSERT INTO database_metadata(
                symbol,
                timeframe,
                for_marketlab)
                VALUES (?, ?, ?)
        """, (symbol, timeframe, 1))

        self.cursor.execute("""CREATE TABLE IF NOT EXISTS indicators_metadata(indicator_name TEXT PRIMARY KEY, 
        function_name TEXT, 
        parameters TEXT,
        window INTEGER,
        hash TEXT,
        args TEXT)""")

        self.cursor.execute("""CREATE TABLE IF NOT EXISTS events_metadata(event_name TEXT PRIMARY KEY, 
        function_name TEXT, 
        parameters TEXT,
        window INTEGER,
        hash TEXT,
        args TEXT)""")
        self.database_commit()

        # One database may use several independent custom modules.  The older
        # database_metadata columns are retained for backwards compatibility,
        # while this table is the authoritative registry for new databases.
        self.cursor.execute("""CREATE TABLE IF NOT EXISTS custom_modules(
            module_path TEXT PRIMARY KEY,
            module_name TEXT NOT NULL,
            indicators_dict_name TEXT,
            events_dict_name TEXT,
            registered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        self.database_commit()

        values = ["open_time", 
                    "open", 
                    "high", 
                    "low", 
                    "close", 
                    "volume", 
                    "close_time", 
                    "quote_asset_vol", 
                    "number_of_trades", 
                    "taker_buy_base_asset_volume", 
                    "taker_buy_quote_asset_volume"
                    ]

        for i in values:
            data_for_h = self.build_data_for_hash(i, 1, i, 0)
            h = self.calculate_hash(data_for_h)
            self.cursor.execute("""INSERT INTO indicators_metadata (function_name, parameters, indicator_name, hash) VALUES (?, ?, ?, ?)""",
                                (i, i, i, h))
            self.database_commit()
        
    def get_symbol(self):
        row = self.cursor.execute("""SELECT symbol FROM database_metadata""").fetchone()[0]
        return row

    def get_timeframe(self):
        row = self.cursor.execute("""SELECT timeframe FROM database_metadata""").fetchone()[0]
        return row
        
    def add_column(self, column, table, column_type="REAL"):
        safe_table = table.strip()
        safe_column = column.strip()

        if safe_table not in {"candles", "status"}:
            raise ValueError(f"Columns can only be added to candles or status, not {table!r}.")
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", safe_column):
            raise ValueError("Table and column names must be non-empty.")
        safe_type = column_type.upper()
        if safe_type not in {"REAL", "TEXT", "INTEGER"}:
            raise ValueError(f"Unsupported column type: {column_type!r}")

        # Avoid adding a column that already exists.
        if self.column_exists(safe_table, safe_column):
            return

        # Quote identifiers to avoid SQL syntax errors for valid names.
        self.cursor.execute(
            f'ALTER TABLE "{safe_table}" ADD COLUMN "{safe_column}" {safe_type}'
        )
        self.conn.commit()

    def drop_column(self, column, table):
        # Implement DROP COLUMN by rebuilding the table without the column.
        # This follows the documented SQLite pattern and tries to be compatible
        # with a wide range of SQLite versions (avoids using ALTER TABLE DROP COLUMN).
        if table not in {"candles", "status"} or not isinstance(column, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", column):
            raise ValueError("table and column must be provided")

        # Ensure column exists
        self.cursor.execute(f"PRAGMA table_info({table})")
        cols_info = self.cursor.fetchall()
        cols = [c[1] for c in cols_info]

        if column not in cols:
            # nothing to do
            return False

        # The time key is structural and must never be removed.
        if column == "open_time":
            raise ValueError("open_time cannot be dropped")

        keep_cols = [c for c in cols if c != column]

        if not keep_cols:
            raise ValueError("Cannot drop the only column in the table")

        # Get original CREATE TABLE statement
        row = self.cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
        if not row:
            raise RuntimeError(f"Table {table} does not exist in sqlite_master")
        create_sql = row[0]

        # Build column definitions for the new table using PRAGMA info.
        col_defs = []
        pk_cols = []
        for cid, name, ctype, notnull, dflt_value, pk in cols_info:
            if name == column:
                continue
            part = f'"{name}" {ctype}' if ctype else f'"{name}"'
            if notnull:
                part += ' NOT NULL'
            if dflt_value is not None:
                part += f' DEFAULT {dflt_value}'
            col_defs.append(part)
            if pk:
                pk_cols.append(name)

        # If primary key is composite or single, preserve it in table definition.
        pk_clause = ''
        if pk_cols:
            pk_clause = f', PRIMARY KEY ({", ".join(["\""+c+"\"" for c in pk_cols])})'

        tmp_table = f"{table}__rebuild"

        try:
            # Use a transaction to ensure atomicity
            self.cursor.execute("BEGIN")

            # Create new table
            create_new = f'CREATE TABLE "{tmp_table}" ({", ".join(col_defs)}{pk_clause})'
            self.cursor.execute(create_new)

            # Copy data
            cols_csv = ", ".join([f'"{c}"' for c in keep_cols])
            insert_sql = f'INSERT INTO "{tmp_table}" ({cols_csv}) SELECT {cols_csv} FROM "{table}"'
            self.cursor.execute(insert_sql)

            # Drop old table
            self.cursor.execute(f'DROP TABLE "{table}"')

            # Rename new table
            self.cursor.execute(f'ALTER TABLE "{tmp_table}" RENAME TO "{table}"')

            # Recreate indices and triggers if any (copy CREATE statements from sqlite_master)
            # Collect index/trigger create SQL for the original table
            objs = self.cursor.execute("SELECT type, name, sql FROM sqlite_master WHERE tbl_name = ? AND sql NOT NULL", (table,)).fetchall()
            # Note: after DROP TABLE and RENAME, sqlite_master entries for indices/triggers are removed.
            # Recreate them using stored SQL but ensure the target table name matches.
            recreate_errors = []
            for typ, name, sql in objs:
                if not sql:
                    continue
                try:
                    # Attempt to replace old table name occurrences with the new table name
                    adjusted_sql = sql.replace(f'"{table}"', f'"{table}"')
                    self.cursor.execute(adjusted_sql)
                except sqlite3.OperationalError as e:
                    recreate_errors.append((name, str(e)))

            if recreate_errors:
                # Log recreate failures into a lightweight table so caller can inspect
                try:
                    self.cursor.execute("CREATE TABLE IF NOT EXISTS migration_logs(name TEXT, error TEXT)")
                    self.cursor.executemany("INSERT INTO migration_logs(name, error) VALUES (?, ?)", recreate_errors)
                except Exception:
                    pass

            self.conn.commit()
            return True
        except Exception:
            # Roll back on error and remove temp table if present
            try:
                self.cursor.execute("ROLLBACK")
            except Exception:
                pass
            raise

    def database_commit(self):
        self.conn.commit()

    def get_last_timestamp(self):
        start_timestamp = self.cursor.execute(f"""SELECT MAX(open_time) FROM candles""").fetchone()[0]
        return start_timestamp

    def get_last_spec_timestamp(self, name):
        start = self.cursor.execute(f"SELECT MAX(open_time) FROM candles WHERE {name} IS NOT NULL").fetchone()[0]
        return start

    def get_columns(self, table):
        rows = self.cursor.execute(f"""PRAGMA table_info({table})""").fetchall()
        columns = [r[1] for r in rows]
        return columns

    def get_first_timestamp(self, table, column):
        last = self.cursor.execute(f"""SELECT MIN(open_time) FROM {table} WHERE {column} IS NOT NULL""").fetchone()[0]
        return last

    def close_database(self):
        self.database_commit()
        self.conn.close()

    def save_indicator(self, name, results, parameters):
        """Backwards-compatible helper: write `results` into `candles` and ensure metadata present.

        Parameters:
        - name: column name to write
        - results: iterable of (value, open_time)
        - parameters: parameters object (will be JSON-encoded into metadata)
        """
        cursor = self.cursor
        json_para = js.dumps(parameters)

        cursor.executemany(f"""
            UPDATE candles
            SET "{name}" = ?
            WHERE open_time = ?
        """, results)

        # metadata: insert if missing. function name unknown here, leave NULL
        if name not in self.get_data("indicators_metadata", "indicator_name"):
            try:
                cursor.execute("""
                    INSERT INTO indicators_metadata (indicator_name, function_name, parameters)
                    VALUES (?, ?, ?)
                """, (name, None, json_para))
            except Exception:
                pass

        self.conn.commit()

    def save_event(self, name, results, parameters):
        cursor = self.cursor
        json_para = js.dumps(parameters)

        cursor.executemany(f"""
            UPDATE status
            SET "{name}" = ?
            WHERE open_time = ?
        """, results)

        # metadata: insert if missing
        if name not in self.get_data("events_metadata", "event_name"):
            try:
                cursor.execute("""
                    INSERT INTO events_metadata (event_name, function_name, parameters)
                    VALUES (?, ?, ?)
                """, (name, None, json_para))
            except Exception:
                pass

        self.conn.commit()

    def get_data_by_open_time(self, table, column):
        cursor = self.cursor

        rows = cursor.execute(f"""
                SELECT {column}
                FROM {table}
                ORDER BY open_time ASC
    """).fetchall()
        data = [r[0] for r in rows]
        return data

    def get_data(self, table, column):
        cursor = self.cursor
        rows = cursor.execute(f"""
                SELECT {column}
                FROM {table}
               """).fetchall()
        data = [r[0] for r in rows]
        return data
    
    def get_data_notnull(self, table, column):
        cursor = self.cursor

        rows = cursor.execute(f"""
                SELECT {column}
                FROM {table}
                WHERE {column} IS NOT NULL
                ORDER BY open_time ASC
    """).fetchall()
        data = [r[0] for r in rows]
        return data

    def get_data_where_col_equal_b(self, column, table, where, value):
        r = self.cursor.execute(f"SELECT {column} FROM {table} WHERE {where} = ?", (value,)).fetchone()[0]
        return r


    def get_data_where_col_INN(self, col1, col_where_inn, table1):
        r = self.cursor.execute(f"""SELECT {col1} FROM {table1} WHERE {col_where_inn} IS NOT NULL ORDER BY open_time ASC""").fetchall()
        r = [i[0] for i in r]
        return r

    def get_data_where_col_IN(self, col1, col_where_in, table1):
        r = self.cursor.execute(f"""SELECT {col1} FROM {table1} WHERE {col_where_in} IS NULL OR {col_where_in} = 0 ORDER BY open_time ASC""").fetchall()
        r = [i[0] for i in r]
        return r

    def get_data_where_col_INN_in_range(self, data, col, table, nb):
        r = self.cursor.execute(f"SELECT {data} FROM {table} WHERE {col} IS NOT NULL ORDER BY open_time DESC").fetchmany(nb)
        r = [i[0] for i in r]
        r.reverse()
        return r

    def get_hash_list(self) -> list:
        r = self.cursor.execute("""SELECT hash FROM indicators_metadata""").fetchall()
        r = [l[0] for l in r]
        print(r)
        return r 

    def get_hash_indic(self) -> list:
        r = self.cursor.execute("""SELECT hash FROM indicators_metadata""").fetchall()
        r = [l[0] for l in r]
        return r 

    def get_hash_event(self):
        # events metadata table is named 'events_metadata'
        r = self.cursor.execute("""SELECT hash FROM events_metadata""").fetchall()
        r = [l[0] for l in r]
        return r 

    def get_open_times(self):
        rows = self.cursor.execute(f"""
            SELECT open_time
            FROM candles
            ORDER BY open_time
            """).fetchall()

        rows = [r[0] for r in rows]

        return rows

    def get_name_corres_to_indic_hash(self, h):
        name = self.cursor.execute(f"SELECT indicator_name FROM indicators_metadata WHERE hash = ?", (h,)).fetchone()[0]
        return name

    def get_name_corres_to_event_hash(self, h):
        name = self.cursor.execute(f"SELECT event_name FROM events_metadata WHERE hash = ?", (h,)).fetchone()[0]
        return name

    def get_last_calculated_timestamp(self, table, column):
        last = self.cursor.execute(f"SELECT MAX(open_time) FROM {table} WHERE {column} IS NOT NULL").fetchone()[0]
        return last

    def get_custom_module(self):
        modules = self.cursor.execute("SELECT custom_module FROM database_metadata").fetchall()
        modules = [r[0] for r in modules]
        return modules

    def get_custom_indic_dict_name(self, module):
        name = self.cursor.execute("SELECT custom_indicators_dict_name FROM database_metadata WHERE custom_module = ?", (module,)).fetchone()[0]
        return name

    def get_custom_event_dict_name(self, module):
        name = self.cursor.execute("SELECT custom_events_dict_name FROM database_metadata WHERE custom_module = ?", (module,)).fetchone()[0]
        return name

    def calculate_hash(self, data):
        h = hashlib.sha256(data.encode()).hexdigest()
        return h

    def build_data_for_hash(self, parameters: list, window: int, f, *args):

        if args:
            if type(args) == tuple:
                args_list = args[0]
            args_list = list(args)
            args_list = [str(r) for r in args_list]
            if args is int:
                args_list = [str(args)]
        else:
            args_list = ["0"]

        if type(f) != str:
            f_name = f.__name__
        else:
            f_name = f

        if type(parameters) != list:
            parameters = [parameters]

        hash = parameters + args_list + [str(window), f_name]
        return "-".join(hash)

    def delete_values(self, table, name, value):
        self.cursor.execute(f"""DELETE FROM {table} WHERE {value} = ?""", (name, ))
        self.database_commit()

    def insert_download_data(self, values, open_time):

        features = "open_time, open, high, low, close, volume, close_time, quote_asset_vol, number_of_trades, taker_buy_base_asset_volume, taker_buy_quote_asset_volume"
        
        self.cursor.execute(
            f"INSERT OR IGNORE INTO candles ({features}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", 
            values
            )

        self.cursor.execute(
            "INSERT OR IGNORE INTO status (open_time) VALUES (?)", (open_time,))

    def add_calculated_indicator(self, results: list, name: str, json_para, function_name, data_for_h, json_args, window):
        h = self.calculate_hash(data_for_h)

        # write indicator values for matching open_time rows
        self.cursor.executemany(f"""
         UPDATE candles
         SET "{name}" = ?
         WHERE open_time = ?
        """, results)

        # Recalculation is an update, not a second metadata record.  An UPSERT
        # also recovers databases where an interrupted column replacement left
        # metadata behind.
        self.cursor.execute("""
            INSERT INTO indicators_metadata (indicator_name, function_name, parameters, hash, args, window)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(indicator_name) DO UPDATE SET
                function_name=excluded.function_name, parameters=excluded.parameters,
                hash=excluded.hash, args=excluded.args, window=excluded.window
        """, (name, function_name, json_para, h, json_args, window))
        self.database_commit()

    def add_update_indicator(self, name, results):

        # write indicator values for matching open_time rows
        self.cursor.executemany(f"""
         UPDATE candles
         SET {name} = ?
         WHERE open_time = ?
        """, results)
        self.database_commit()

    def add_calculated_event(self, results: list, name: str, json_para, function_name, data_for_h, json_args, window):
        h = self.calculate_hash(data_for_h)

        # write event values for matching open_time rows
        self.cursor.executemany(f"""
         UPDATE status
         SET "{name}" = ?
         WHERE open_time = ?
        """, results)

        # See add_calculated_indicator: stale metadata must not make an event
        # update fail with UNIQUE constraint failed.
        self.cursor.execute("""
            INSERT INTO events_metadata (event_name, function_name, parameters, hash, args, window)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(event_name) DO UPDATE SET
                function_name=excluded.function_name, parameters=excluded.parameters,
                hash=excluded.hash, args=excluded.args, window=excluded.window
        """, (name, function_name, json_para, h, json_args, window))

        self.database_commit()

    def add_update_event(self, name, results):

        # write indicator values for matching open_time rows
        self.cursor.executemany(f"""
         UPDATE status
         SET {name} = ?
         WHERE open_time = ?
        """, results)
        self.database_commit()

    def column_exists(self, table, column):
        self.cursor.execute(f"PRAGMA table_info({table})")
        return column in [row[1] for row in self.cursor.fetchall()]

    def count(self, table, column):
        nb = self.cursor.execute(f"SELECT COUNT({column}) FROM {table}").fetchone()[0]
        return nb

    def count_between_ab(self, table, column, borne_min, borne_max):
        nb = self.cursor.execute(f"""
        SELECT COUNT(*) 
        FROM {table}
        WHERE {column} >= ?
        AND {column} < ?
        """, (borne_min, borne_max)).fetchone()[0]
        return nb

    def count_between_ab_with_status(self, column, borne_min, borne_max, status, comparator_to_zero: str):
        nb_peaks = self.cursor.execute(f"""
            SELECT COUNT(*)
            FROM status AS s
            JOIN candles AS c ON c.open_time = s.open_time
            WHERE s."{status}" {comparator_to_zero} 0
            AND c."{column}" >= ?
            AND c."{column}" < ?
        """, (borne_min, borne_max)).fetchone()[0]

        return nb_peaks

    def count_between_ab_cd_with_status(self, column_1, column_2, borne_min_1, borne_max_1, borne_min_2, borne_max_2, status, comarator_to_zero: str):
        nb = self.cursor.execute(f"""
                SELECT COUNT(*)
                FROM candles AS c
                JOIN status AS s ON s.open_time = c.open_time
                WHERE s."{status}" {comarator_to_zero} 0
                AND c."{column_1}" >= ? AND c."{column_1}" < ?
                AND c."{column_2}" >= ? AND c."{column_2}" < ?
            """, (borne_min_1, borne_max_1, borne_min_2, borne_max_2)).fetchone()[0]

        return nb

    def count_between_ab_cd(self, column_1, column_2, borne_min_1, borne_max_1, borne_min_2, borne_max_2):
        nb = self.cursor.execute(f"""
                SELECT COUNT (*)
                FROM candles AS c
                WHERE c."{column_1}" >= ? AND c."{column_1}" < ?
                AND c."{column_2}" >= ? AND c."{column_2}" < ?
            """, (borne_min_1, borne_max_1, borne_min_2, borne_max_2)).fetchone()[0]

        return nb 

    def count_disctinc(self, table, column):
        nb = self.cursor.execute(f"""
                        SELECT COUNT(DISTINCT {column})
                        FROM {table}
                        WHERE {column} IS NOT NULL""").fetchone()[0]
        return nb

    def count_new_data(self, table, column, window):
        if not window: 
            return None

        if table == "candles":
            nb = self.cursor.execute(f"SELECT COUNT(open_time) FROM {table} WHERE {column} IS NULL").fetchall()[0]

        else:
            nb = self.cursor.execute(f"""SELECT COUNT(candles.open_time) FROM candles 
                                     INNER JOIN {table}
                                     ON candles.open_time = {table}.open_time
                                     WHERE {table}.{column} IS NULL""").fetchall()[0]

        nb = nb[0]
        nb -= window - 1
        return nb

    def get_indicator_metadata(self, name):
        funciton_name = self.get_data_where_col_equal_b("function_name", "indicators_metadata", "indicator_name", name)
        parameters = self.get_data_where_col_equal_b("parameters", "indicators_metadata", "indicator_name", name)
        args = self.get_data_where_col_equal_b("args", "indicators_metadata", "indicator_name", name)
        w  = self.get_data_where_col_equal_b("window", "indicators_metadata", "indicator_name", name)

        # parameters/args are stored as JSON strings in metadata — decode them if present
        try:
            parameters = js.loads(parameters) if parameters is not None else None
        except Exception:
            parameters = parameters
        try:
            args = js.loads(args) if args is not None else []
        except Exception:
            args = args

        # return function_name, parameters, args, window, indicator_name (caller expects 5 values)
        return funciton_name, parameters, args, w

    def get_events_metadata(self, name):
        funciton_name = self.get_data_where_col_equal_b("function_name", "events_metadata", "event_name", name)
        parameters = self.get_data_where_col_equal_b("parameters", "events_metadata", "event_name", name)
        args = self.get_data_where_col_equal_b("args", "events_metadata", "event_name", name)
        w = self.get_data_where_col_equal_b("window", "events_metadata", "event_name", name)

        try:
            parameters = js.loads(parameters) if parameters is not None else None
        except Exception:
            parameters = parameters
        try:
            args = js.loads(args) if args is not None else []
        except Exception:
            args = args

        return funciton_name, parameters, args, w, name

class MarketLabRessources:

    def __init__(self, dictionary_indic: dict, dictionary_event):
        self.dictionary_indic = dictionary_indic
        self.dictionary_event = dictionary_event

    def get_indicator_nb_parameters(self, name: str) -> int:
        nb = self.get_indicator_recommended_parameters(name)
        return len(nb)

    def get_indicator_recommended_parameters(self, name: str) -> list:
        try:
            r = self.dictionary_indic[name]
            r = r["r"]
            r = [l[0] for l in r]
            return r
        except (IndexError, KeyError):
            return None

    def get_indicator_prompt(self, name: str) -> list:
        try:
            r = self.dictionary_indic[name]
            r = r["r"]
            r = [l[1] for l in r]
            return r
        except (IndexError, KeyError):
            return None

    def get_indicator_prompt_verification(self, name: str) ->list:
        try:
            r = self.dictionary_indic[name]
            r = r["r"]
            r = [l[2] for l in r]
            return r
        except (IndexError, KeyError):
            return None


    def get_indicator_function(self, name: str) -> function:
        f = self.dictionary_indic[name]
        f = f["f"]
        return f

    def get_indicator_forced_parameters(self, name: str):
        try:
            fp = self.dictionary_indic[name]
            fp = fp["fp"]
            if not fp:
                return None
            fp = [r[0] for r in fp]
            return fp
        except (IndexError, KeyError):
            return None

    def get_indicator_index_forced_parameter(self, name):
        try:
            fp = self.dictionary_indic[name]
            fp = fp["fp"]
            if not fp:
                return None
            fp = [r[1] for r in fp]
            return fp
        except (IndexError, KeyError):
            return None

    def get_indicator_hash_fp(self, name):
        h = self.dictionary_indic[name]
        h = h["fp"]
        if len(h) == 0:
            return None
        try:
            h = [r[2] for r in h]
            return h
        except  (KeyError, IndexError):
            return None

    def get_indicator_window_bool(self, name):
        w = self.dictionary_indic[name]
        w = w["w"]
        return w[0]

    def get_indicator_window_value(self, name):
        w = self.dictionary_indic[name]
        w = w["w"]
        return w[1]

    def get_indicator_args(self, name):
        try:
            args = self.dictionary_indic[name]
            args = args["args"]
            args = [r[0] for r in args]
            return args
        except (KeyError, IndexError):
            return None

    def get_indicator_args_prompt(self, name):
        try:
            args = self.dictionary_indic[name]
            args = args["args"]
            args = [r[1] for r in args]
            return args
        except (KeyError, IndexError):
            return None

    def get_indicator_args_verification(self, name):
        try:
            args = self.dictionary_indic[name]
            args = args["args"]
            args = [r[2] for r in args]
            return args
        except (KeyError, IndexError):
            return None

    def get_indicator_return(self, name):
        r = self.dictionary_indic[name]
        r = r["return"]
        return r

    def get_indicator_list(self) -> list:
        d = self.dictionary_indic.keys()
        return list(d)

    def get_indicator_name_with_function(self, n):
        for i in self.dictionary_indic.keys():
            definition = self.dictionary_indic[i]
            if definition["name"] == n or getattr(definition.get("f"), "__name__", None) == n:
                return i

    def get_event_name_with_function(self, n):
        for i in self.dictionary_event.keys():
            definition = self.dictionary_event[i]
            if definition["name"] == n or getattr(definition.get("f"), "__name__", None) == n:
                return i
            
    def get_event_nb_parameters(self, name: str) -> int:
        nb = self.dictionary_event[name]
        nb = nb["nb"]
        return nb

    def get_event_recommended_parameters(self, name: str) -> dict:
        r = self.dictionary_event[name]
        r = r["r"]
        r = [j[0] for j in r]
        return r

    def get_event_type(self, name):
        t = self.dictionary_event[name]["t"]
        return t

    def get_event_list(self):
        d = self.dictionary_event.keys()
        return list(d)

    def get_event_prompt(self, name):
        r = self.dictionary_event[name]
        r = r["r"]
        r = [j[1] for j in r]
        return r

    def get_event_prompt_verification(self, name: str) -> list:
        r = self.dictionary_event[name]
        r = r["r"]
        r = [j[2] for j in r]
        return r

    def get_event_function(self, name: str) -> function:
        f = self.dictionary_event[name]
        f = f["f"]
        return f

    def get_event_forced_parameters(self, name: str):
        fp = self.dictionary_event[name]
        fp = fp["fp"]
        fp = [r[0] for r in fp]
        return fp

    def get_event_index_forced_parameter(self, name):
        fp = self.dictionary_event[name]
        fp = fp["fp"]
        fp = [r[1] for r in fp]
        return fp

    def get_event_args(self, name):
        try:
            args_list = self.dictionary_event[name]["args"]
            args_list = [r[0] for r in args_list]
            return args_list
        except (KeyError, IndexError):
            return None

    def get_event_args_prompt(self, name):
        try:
            args_list = self.dictionary_event[name]["args"]
            args_list = [r[1] for r in args_list]
            return args_list
        except (IndexError, KeyError):
            return None

    def get_event_args_verif(self, name):
        try:
            args_list = self.dictionary_event[name]["args"]
            args_list = [r[2] for r in args_list]
            return args_list
        except (IndexError, KeyError):
            return None

    def get_event_window_bool(self, name):
        w = self.dictionary_event[name]["w"][0]
        return w

    def get_event_window_value(self, name):
        w = self.dictionary_event[name]["w"][1]
        return w

    def get_event_return(self, name):
        r = self.dictionary_event[name]
        return r["return"]



    def add_indicator(self, ressources: dict, root_dict: dict):

        name = ressources["name"]   
        r = ressources["r"]         # recommended parameters
        f = ressources["f"]         # function
        fp = ressources["fp"]

                                    #                                          (para_2: str, prompt: str, valisation: function lambda),
                                    #                                           ...
                                    #                                          (para_n: str, prompt: str, validation: function lambda)]}
        # remove deprecated/optional keys that should not be persisted
        if 't' in ressources:
            ressources = {k: v for k, v in ressources.items() if k != 't'}

        root_dict = ressources | root_dict
        return root_dict

    def add_multiple_indicators(self, dictionary: dict, root_dict: dict):
        keys_list = dictionary.keys()
        for key in keys_list:
            ressources = dictionary[key]
            root_dict = self.add_indicator(ressources, root_dict=root_dict)
        return root_dict

    def add_event(self, ressources: dict, root_dict: dict):
        root_dict = ressources | root_dict
        return root_dict

    def add_multiple_event(self, dictionary: dict, root_dict: dict):
        return {**root_dict, **dictionary}

    def create_ressources(self, nb: int, r: list, f: function) -> dict:
        ressources = {
            "name" : f.__name__,
            "r" : r,
            "f" : f,
        }
        return ressources

    def create_recommended_parameters(self, recommended: list, prompt: list, verification: list) -> list:
        r = []

        if len(recommended) != len(prompt) or len(recommended) != len(verification) or len(prompt) != len(verification):
            return None

        for i in range(len(recommended)):
            r.append((recommended[i], prompt[i], verification[i]))

        return r

def validate_tables(tables_list, tables):
    missing_tables = []
    for i in range(tables_list):
        if tables[i] not in tables_list:
            missing_tables.append(tables[i])

    if len(missing_tables) > 0:
        return False, missing_tables

    else:
        return True, missing_tables
    
def validate_table_candles(cursor):
    return column_exists(cursor=cursor, table="candles", column="open_time")

def validate_table_status(cursor):
    validate = column_exists(cursor=cursor, table="status", column="open_time")
    return validate

def validate_table_indicatorsmetadata(cursor):
    validate = (None, None, None,)
    validate[0] = column_exists(cursor=cursor, table="indicators_metadata", column="column_name")
    validate[1] = column_exists(cursor=cursor, table="indicators_metadata", column="function_name")
    validate[2] = column_exists(cursor=cursor, table="indicators_metadata", column="parameters")

    if False in validate:
        return 
    else:
        return True
