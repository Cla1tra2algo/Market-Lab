import sqlite3
import json as js
import hashlib

def column_exists(cursor, table, column):
    l = cursor.execute(f"PRAGMA table_info({table})").fetchall()
    l = [r[1] for r in l]
    return column in l

class MarketLabDataBase:

    def __init__(self, name):
        self.name = name
        self.conn = sqlite3.connect(self.name)
        self.cursor = self.conn.cursor()

    def get_symbol(self):
        row = self.cursor.execute("""SELECT symbol FROM database_metadata""").fetchone()[0]
        return row

    def get_timeframe(self):
        row = self.cursor.execute("""SELECT timeframe FROM database_metadata""").fetchone()[0]
        return row
        
    def add_column(self, column, table):
        self.cursor.execute(f"""
        ALTER TABLE {table}
        ADD COLUMN {column}""")
        self.conn.commit()

    def drop_column(self, column, table):
        self.cursor.execute(f"""
        ALTER TABLE {table}
        DROP COLUMN {column}""")
        self.conn.commit()

    def database_commit(self):
        self.conn.commit()

    def get_last_timestamp(self, table, column):
        start_timestamp = self.cursor.execute(f"""SELECT MAX(open_time) FROM {table} WHERE {column} IS NOT NULL""").fetchone()[0]
        return start_timestamp

    def get_columns(self, table):
        rows = self.cursor.execute(f"""PRAGMA table_info({table})""").fetchall()
        columns = [r[0] for r in rows]
        return columns

    def get_first_timestamp(self, table, column):
        last = self.cursor.execute(f"""SELECT MIN(open_time) FROM {table} WHERE {column} IS NOT NULL""").fetchone()[0]
        return last

    def close_database(self):
        self.database_commit()
        self.conn.close()

    def save_indicator(self, name, results, parameters):

        cursor = self.cursor
        json_para = js.dumps(parameters)
        
        cursor.executemany(f"""
        UPDATE candles
        SET {name} = ?
        WHERE open_time = ?
    """, results)

        cursor.execute(f"""
            INSERT INTO indicators_metadata (column_name, function_name, parameters)
            VALUES (?, ?, ?)
    """, (name, function.__name__, json_para))

        self.conn.commit()

    def save_event(self, name, results, parameters):

        cursor = self.cursor
        json_para = js.dumps(parameters)
        
        cursor.executemany(f"""
        UPDATE status
        SET {name} = ?
        WHERE open_time = ?
    """, results)

        cursor.execute(f"""
            INSERT INTO indicators_metadata (column_name, function_name, parameters)
            VALUES (?, ?, ?)
    """, (name, function.__name__, json_para))

        self.conn.commit()

    def get_data(self, table, column):
        cursor = self.cursor

        rows = cursor.execute(f"""
                SELECT {column}
                FROM {table}
                ORDER BY open_time
    """).fetchall()
        data = [r[0] for r in rows]
        return data
    
    def get_data_notnull(self, table, column):
        cursor = self.cursor

        rows = cursor.execute(f"""
                SELECT {column}
                FROM {table}
                WHERE {column} IS NOT NULL
                ORDER BY open_time
    """).fetchall()
        data = [r[0] for r in rows]
        return data

    def get_hash(self) -> list:
        r = self.cursor.execute("""SELECT hash FROM indicators_metadata""").fetchall()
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

    def calculate_hash(self, data):
        h = hashlib.sha256(data.encode()).hexdigest()
        return h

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
        
        self.cursor.execute("""CREATE TABLE IF NOT EXISTS database_metadata(for_marketlab INTEGER PRIMARY KEY,
        symbol TEXT,
        timeframe TEXT)""")

        self.database_commit()

        self.cursor.execute("""
                INSERT INTO database_metadata(symbol, timeframe, for_marketlab)
                VALUES (?, ?, ?)
        """, (symbol, timeframe, 1))

        self.cursor.execute("""CREATE TABLE IF NOT EXISTS indicators_metadata(indicator_name TEXT PRIMARY KEY, 
        function_name TEXT, 
        parameters TEXT,
        hash TEXT)""")

        self.cursor.execute("""CREATE TABLE IF NOT EXISTS events_metadata(event_name TEXT PRIMARY KEY, 
        function_name TEXT, 
        parameters TEXT,
        hash TEXT)""")

        self.database_commit()

    def delete_values(self, table, name):
        self.cursor.execute(f"""
                        DELETE FROM ({table})
                        WHERE column_name = ?
                """, (name,))

    def insert_download_data(self, values, open_time):

        features = "open_time, open, high, low, close, volume, close_time, quote_asset_vol, number_of_trades, taker_buy_base_asset_volume, taker_buy_quote_asset_volume"
        
        self.cursor.execute(
            f"INSERT OR IGNORE INTO candles ({features}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", 
            values
            )

        self.cursor.execute(
            "INSERT OR IGNORE INTO status (open_time) VALUES (?)", (open_time,))

    def add_calculated_indicator(self, results: list, name: str, json_para, function_name):

        para_dict = js.loads(json_para)

        data_for_h =  para_dict | {"f" : function_name}

        h = self.calculate_hash(data_for_h)

        self.cursor.executemany(f"""
        UPDATE candles
        SET {name} = ?
        WHERE open_time = ?
    """, results)

        self.cursor.execute(f"""
        INSERT INTO indicators_metadata (indicator_name, function_name, parameters, hash)
        VALUES (?, ?, ?)
""", (name, function_name, json_para, h))
        self.database_commit()

    def add_calculated_event(self, results: list, name: str, json_para, function_name):
        para_dict = js.loads(json_para)
        data_for_h =  para_dict | {"f" : function_name}
        h = self.calculate_hash(data_for_h)

        self.cursor.executemany(f"""
        UPDATE status
        SET {name} = ?
        WHERE open_time = ?
    """, results)

        self.cursor.execute(f"""
        INSERT INTO events_metadata (event_name, function_name, parameters, hash)
        VALUES (?, ?, ?)
""", (name, function_name, json_para, h))

        self.database_commit()

    def column_exists(cursor, table, column):
        cursor.execute(f"PRAGMA table_info({table})")
        return column in {row[1] for row in cursor.fetchall()}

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

class MarketLabRessources:

    def __init__(self, name):

        self.name = name
        self.conn = sqlite3.connect(self.name)
        self.cursor = self.conn.cursor()

    def create_ressources_database(self):
        self.cursor.execute("""
            CREATE TABLE indicator_dict(
            indicator_name PRIMARY KEY,
            nb_parameters REAL,
            recommended_parameters TEXT,
            type TEXT,
            indicator_list TEXT,
            forced_parameters TEXT              
            )
            """)

        self.cursor.execute("""
            CREATE TABLE event_dict(
            event_name PRIMARY KEY,
            nb_parameters REAL,
            recommended_parameters TEXT,
            type TEXT,
            event_list TEXT,
            forced_parameters TEXT
            )
""")

# form of event and indicator list : {"name_1" : function_1,
#                                     "name_2" : function_2,
#                                      ...
#                                     "name_n" : function_n}
        self.conn.commit()

    def get_indicator_nb_parameters(self, name: str) -> int:
        nb = self.cursor.execute(f"""
        SELECT nb_parameters
        FROM indicator_list
        WHERE indicator_name = {name}""").fetchone()[0]
        return nb

    def get_indicator_recommended_parameters(self, name: str) -> list:
        r = self.cursor.execute(f"""
        SELECT recommended parameters
        FROM indicator_dict
        WHERE indicator_name = {name}""").fetchone()[0]

        r = js.loads(r)
        r = r["r"]
        r = [i[0] for i in r]
        return r

    def get_indicator_prompt(self, name: str) -> list:
        r = self.cursor.execute(f"""
        SELECT recommended parameters
        FROM indicator_dict
        WHERE indicator_name = {name}""").fetchone()[0]

        r = js.loads(r)
        r = r["r"]

        r = [i[1] for i in r]
        
        return r

    def get_indicator_prompt_verification(self, name: str) ->list:
        r = self.cursor.execute(f"""
        SELECT recommended parameters
        FROM indicator_dict
        WHERE indicator_name = {name}""").fetchone()[0]

        r = js.loads(r)
        r = r["r"]

        r = [i[2] for i in r]
        
        return r

    def get_indicator_type(self, name: str) -> str:
        t = self.cursor.exectue(f"""
        SELECT type
        FROM indicator_dict
        WHERE indicator_name = {name}""").fetchone()[0]
        return t

    def get_indicator_dict(self) -> dict:
        l = self.cursor.execute("""SELECT indicator_list FROM indicator_dict""").fetchall()
        l = js.loads(l)
        return l 

    def get_indicator_function(self, name: str) -> function:
        f = self.get_indicator_dict()
        f = f[name]
        return f

    def get_indicator_forced_parameters(self, name: str):
        r = self.cursor.execute(f"SELECT forced_parameters FROM indicator_dict WHERE indicator_name = {name}").fetchone()[0]
        r = js.loads(r)
        r = r.values()
        r = [l[0] for l in r]
        return r

    def get_indicator_index_forced_parameter(self, name):
        r = self.cursor.execute(f"SELECT forced_parameters FROM indicator_dict WHERE indicator_name = {name}").fetchone()[0]
        r = js.loads(r)
        r = r.values()
        r = [l[1] for l in r]
        return r

    def get_event_nb_parameters(self, name: str) -> int:
        nb = self.cursor.execute(f"""
        SELECT nb_parameters
        FROM event_dict
        WHERE event_name = {name}""").fetchone()[0]
        return nb

    def get_event_recommended_parameters(self, name: str) -> dict:
        r = self.cursor.execute(f"""
        SELECT recommended_parameters
        FROM event_dict
        WHERE event_name = {name}""").fetchone()[0]
 
        r = r["r"]

        return r

    def get_event_type(self, name):
        t = self.cursor.exectue(f"""
        SELECT type
        FROM event_dict
        WHERE event_name = {name}""").fetchone()[0]
        return t

    def get_event_dict(self):
        l = self.cursor.execute("""SELECT event_list FROM event_list""").fetchone()[0]
        l = js.loads(l)
        return l 

    def get_event_prompt(self, name):
        r = self.cursor.execute(f"""
        SELECT recommended parameters
        FROM indicator_dict
        WHERE indicator_name = {name}""").fetchone()[0]

        r = js.loads(r)
        r = r["r"]

        r = [i[1] for i in r]
        
        return r

    def get_event_prompt_verification(self, name: str) -> list:
        r = self.cursor.execute(f"""
        SELECT recommended parameters
        FROM indicator_dict
        WHERE indicator_name = {name}""").fetchone()[0]

        r = js.loads(r)
        r = r["r"]

        r = [i[2] for i in r]
        
        return r

    def get_event_function(self, name: str) -> function:
        f = self.get_event_dict()
        f = f[name]
        return f

    def get_event_forced_parameters(self, name: str):
        r = self.cursor.execute(f"SELECT forced_parameters FROM event_dict WHERE event_name = {name}").fetchone()[0]
        r = js.loads(r)
        r = r.values()
        r = [l[0] for l in r]
        return r

    def get_event_index_forced_parameter(self, name):
        r = self.cursor.execute(f"SELECT forced_parameters FROM event_dict WHERE event_name = {name}").fetchone()[0]
        r = js.loads(r)
        r = r.values()
        r = [l[1] for l in r]
        return r

    def add_indicator(self, ressources: dict):

        name = ressources["name"]   
        nb = ressources["nb"]       # nb of parameters
        r = ressources["r"]         # recommended parameters
        f = ressources["f"]         # function
        t = ressources["t"]         # type (custom or general_app)
        fp = ressources["fp"]

        r = {"r" : r}               # form of recommended parameters : {"r" : [(para_1: str, prompt: str, validation: function lambda),
        r = js.dumps(r)             #                                          (para_2: str, prompt: str, valisation: function lambda),
                                    #                                           ...
                                    #                                          (para_n: str, prompt: str, validation: function lambda)]}

        indicator_list = self.get_indicator_dict()
        indicator_list[f.__name__] = f
        indicator_list = js.dumps(indicator_list)

        self.cursor.execute("""
        INSERT INTO indicator_dict (indicator_name, nb_parameters, recommended_parameters, type, forced_parameters)
        VALUES (?, ?, ?, ?)""", (name, nb, r, t, fp))

        self.cursor.execute(f"""
        UPDATE indicator_dict
        SET indicator_list = {indicator_list}""")

        self.conn.commit()

    def add_events(self, ressources):

        name = ressources["name"]
        nb = ressources["nb"]
        r = ressources["r"]
        f = ressources["f"]
        t = ressources["t"]
        fp = ressources["fp"]

        r = {"r" : r}
        r = js.dumps(r)

        event_list = self.get_event_dict()
        event_list[f.__name__] = f
        event_list = js.dumps(event_list)

        self.cursor.execute(""""
        INSERT INTO events_dict (event_name, nb_parameters, recommended_parameters, type, forced_parameters)
        VALUES (?, ?, ?, ?)""", (name, nb, r, t, fp))

        self.conn.commit()

    def build_ressources(self, name: str, nb: int, r: list, f: function, t: str, fp: list) -> dict:
        d = {"name" : name,
             "nb" : nb,
             "r" : r,
             "f" : f,
             "t" : t,
             "fp" : fp}

        return d 

    def create_ressources(self, nb: int, r: list, f: function, t: str) -> dict:
        ressources = {
            "name" : f.__name__,
            "nb" : nb,
            "r" : r,
            "f" : f,
            "t" : t, 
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
