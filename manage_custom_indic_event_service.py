from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location
from database import *
import questionary


CUSTOM_TEMPLATE = '''"""Personal Market Lab indicators and events.

Only load code that you wrote or trust: this file is executed by Market Lab.
"""
hash_open_time = '74c0b56f1e8733025125b4a8b241623c4bc8c074337c3a0fe15e6401997a445b'
hash_open = 'd8fb63150989e91f040401cef597f115bf5069030f01d04807426fff2a671889'
hash_high = '4d103f58da6cf588dbbb42ea49a83944260ef1843780cb13482ba969c6afe04a'
hash_low = '3a15e3347d8b27f6f3ec5254b7eb7dc342a4267c4e3ef39a55f7f6e18e43ce54'
hash_close = '30cc8c118b30f8fa7be6e2d10ad5cb8a8dbeb8388ab3d12374b46906dfcb7b45'
hash_volume = '811d687746716865477bcdd92a0be1d6443007336d05b0064081c359d3ece467'
hash_close_time = '9c6ac736db519764d87a3eeaa2887b4b225173529f6caf4245e75f678899a007'
hash_quote_asset_vol = '91fd573cc6283645b0b38441835930dc4055f821b9a24b107ebdd4c5a8e7cdd5'
hash_number_of_trades = '75081fc25263867a798c973403356d8f6f34e828e87aa389625f25c60ba3f491'
hash_taker_buy_base_asset_volume = 'd2edd23291eb49e9d33ee6f8b0243c7a698eae24b738253f03095cd4ffd7cfb1'
hash_taker_buy_quote_asset_volume = '406bf08af2b1f2bf3876b8216d203c9066af9d323d7442380fe0a301fd87c454'

def _isint(value):
    try:
        int(value)
        return True
    except ValueError:
        return False

def _isfloat(value):
    try:
        float(value)
        return True
    except ValueError:
        return False




def median_price(data):
    """Return the midpoint of the latest high and low values."""
    high = data[0]
    low = data[1]
    return (high[-1] + low[-1]) / 2


def close_above_open(cursor, columns):
    """Create a status equal to 1 when close is above open, otherwise 0."""
    close_column, open_column = columns
    rows = cursor.execute(
        f"SELECT open_time, \\"{close_column}\\", \\"{open_column}\\" FROM candles ORDER BY open_time"
    ).fetchall()

    status_columns = {row[1] for row in cursor.execute("PRAGMA table_info(status)")}
    if "close_above_open" not in status_columns:
        cursor.execute("ALTER TABLE status ADD COLUMN close_above_open")
    cursor.executemany(
        "UPDATE status SET close_above_open = ? WHERE open_time = ?",
        [(int(close > open_), open_time) if close is not None and open_ is not None else (0, open_time)
         for open_time, close, open_ in rows],
    )
    cursor.connection.commit()


indicator_dict = {
    "median_price": {"name" : "median_price",
                     "nb" : 0,
                     "r" : [],
                     "f" : "median_price",
                     "t": "general_app",
                     "fp" : [("high", 0, hash_high), ("low", 1, hash_low)]
    }
}

event_dict = {
    "close_above_open": (close_above_open, 2, ["close", "open"]),
}
'''

def import_custom_indic_to_base(ressources: MarketLabRessources, custom_file, custom_indic, base_indic):

    CUSTOM_FILE = Path(__file__).resolve().parent / custom_file

    spec = spec_from_file_location(custom_file, CUSTOM_FILE)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)

    custom_indicator_dict = getattr(module, custom_indic, {})

    base_indic = ressources.add_multiple_indicators(custom_indicator_dict, base_indic)
    
    return base_indic, module


def import_custom_indic(custom_file, indicator_dict):

    CUSTOM_FILE = Path(__file__).resolve().parent / custom_file

    spec = spec_from_file_location(custom_file, CUSTOM_FILE)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)

    raw = getattr(module, indicator_dict, {})

    def _normalize_registry(module, raw_registry):
        if not isinstance(raw_registry, dict):
            return {}
        out = {}
        for key, val in raw_registry.items():
            # canonical dict shape
            if isinstance(val, dict):
                f = val.get('f')
                if isinstance(f, str):
                    f = getattr(module, f, f)
                nb = val.get('nb', len(val.get('r', [])) if val.get('r') else 0)
                r = val.get('r', [])
                t = val.get('t', 'general_app')
                fp = val.get('fp', [])
                w = val.get('w', (False, 1))
                ret = val.get('return', 'single')
                args = val.get('args', None)
                item = {'name': val.get('name', key), 'nb': nb, 'r': r, 'f': f, 't': t, 'fp': fp, 'w': w, 'return': ret}
                if args is not None:
                    item['args'] = args
                out[key] = item

            elif isinstance(val, (list, tuple)):
                # legacy: (fn, nb, recommended)
                fn = val[0] if len(val) > 0 else None
                if isinstance(fn, str):
                    fn = getattr(module, fn, fn)
                nb = val[1] if len(val) > 1 and isinstance(val[1], int) else (len(val[2]) if len(val) > 2 and isinstance(val[2], list) else 0)
                r = val[2] if len(val) > 2 and isinstance(val[2], list) else []
                out[key] = {'name': key, 'nb': nb, 'r': r, 'f': fn, 't': 'general_app', 'fp': [], 'w': (False, 1), 'return': 'single'}

            else:
                # unsupported entry
                continue

        return out

    return _normalize_registry(module, raw)

def create_custom_indicators_file(file_name):

    CUSTOM_FILE = Path(__file__).resolve().parent / file_name

    if CUSTOM_FILE.exists():
        return True, ""

    CUSTOM_FILE.write_text(CUSTOM_TEMPLATE, encoding="utf-8")

    return True, f"{file_name} created! Open your code editor to start building your own indicators and events (for more details: https://github.com/Cla1tra2algo/Market-Lab.git)"


def register_custom_module(db, module_path: str, indicators_dict_name: str | None, events_dict_name: str | None, dry_run: bool = False, backup: bool = True):
    """
    Import a custom module from `module_path`, validate indicator/event dicts and
    register the module in the database metadata.

    Returns: (True, "") on success or (False, error_message) on failure.
    """
    from importlib.util import spec_from_file_location, module_from_spec
    from pathlib import Path

    def _validate_dict(obj, kind: str):
        if obj is None:
            return False, f"{kind} dictionary is missing"
        if not isinstance(obj, dict):
            return False, f"{kind} object must be a dict, got {type(obj).__name__}"

        errors = []
        for key, val in obj.items():
            if not isinstance(key, str):
                errors.append(f"key {key!r} is not a string")
                continue

            if isinstance(val, dict):
                if 'f' not in val:
                    errors.append(f"entry '{key}' missing 'f' (function)")
                if 'r' not in val:
                    errors.append(f"entry '{key}' missing 'r' (recommended params)")
                if 'nb' not in val:
                    errors.append(f"entry '{key}' missing 'nb' (number of parameters)")
            elif isinstance(val, (list, tuple)):
                if len(val) < 2:
                    errors.append(f"entry '{key}' tuple must contain at least (function, nb)")
                else:
                    fn = val[0]
                    nb = val[1]
                    if not (callable(fn) or isinstance(fn, str)):
                        errors.append(f"entry '{key}' function must be callable or str name")
                    if not isinstance(nb, int):
                        errors.append(f"entry '{key}' nb must be int")
            else:
                errors.append(f"entry '{key}' has unsupported type {type(val).__name__}")

        if errors:
            return False, '; '.join(errors)
        return True, ''

    p = Path(module_path)
    if not p.is_absolute():
        p = Path(__file__).resolve().parent / module_path

    if not p.exists():
        return False, f"module file not found: {p}"

    try:
        spec = spec_from_file_location(p.stem, p)
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
    except Exception as e:
        return False, f"failed to import module: {e}"

    if indicators_dict_name:
        indic_obj = getattr(module, indicators_dict_name, None)
        ok, msg = _validate_dict(indic_obj, 'indicator')
        if not ok:
            return False, f"indicator dict validation failed: {msg}"

    if events_dict_name:
        event_obj = getattr(module, events_dict_name, None)
        ok, msg = _validate_dict(event_obj, 'event')
        if not ok:
            return False, f"event dict validation failed: {msg}"

    if indicators_dict_name is None and events_dict_name is None:
        return False, "no dict names supplied"
    # If dry_run requested, only validate and return success without touching DB
    module_name = p.stem
    if dry_run:
        return True, ''

    # Optionally create a backup copy of the database file before modification
    try:
        if backup and hasattr(db, 'name') and isinstance(db.name, str) and db.name not in (':memory:', ''):
            from shutil import copy2
            import time
            bak_path = f"{db.name}.backup.{int(time.time())}"
            try:
                copy2(db.name, bak_path)
            except Exception:
                # non-fatal: continue without backup
                pass

        cur = db.cursor
        cur.execute("UPDATE database_metadata SET custom_module = ?, custom_events_dict_name = ?, custom_indicators_dict_name = ? WHERE for_marketlab = 1", (module_name, events_dict_name, indicators_dict_name))
        if cur.rowcount == 0:
            cur.execute("INSERT OR REPLACE INTO database_metadata (custom_module, custom_events_dict_name, custom_indicators_dict_name) VALUES (?, ?, ?)", (module_name, events_dict_name, indicators_dict_name))
        db.database_commit()
    except Exception as e:
        return False, f"database update failed: {e}"

    return True, ''


def command_register_custom_module():
    """Interactive command to register and sync a custom module.

    Prompts the user (Questionary) for DB path, module file, and dict names.
    On validation errors the user is asked to retry or cancel.
    On success the module dicts are merged into the running dictionaries.
    """
    while True:
        db_path = questionary.text("Path to SQLite DB (or :memory:)", default="marketlab.db").ask()
        module_file = questionary.text("Module file (relative to project)", default="custom_indicators.py").ask()
        indic_name = questionary.text("Indicators dict name (or empty)", default="indicator_dict").ask()
        events_name = questionary.text("Events dict name (or empty)", default="event_dict").ask()

        if indic_name == "":
            indic_name = None
        if events_name == "":
            events_name = None

        try:
            db = MarketLabDataBase(db_path)
            # ensure metadata table exists (create minimal schema if empty)
            try:
                db.cursor.execute("SELECT 1 FROM database_metadata LIMIT 1")
            except Exception:
                # create minimal schema
                db.create_database("__test__", "1m")

            ok, msg = register_custom_module(db, module_file, indicators_dict_name=indic_name, events_dict_name=events_name)
            if not ok:
                retry = questionary.confirm(f"Registration failed: {msg}\nTry again?").ask()
                if retry:
                    continue
                else:
                    return False, msg

            # Sync imported dicts into runtime structures
            # Load module and merge dicts into mf.INDICATOR_DICT and ev.base_event_dict
            spec = spec_from_file_location(Path(module_file).stem, Path(module_file))
            module = module_from_spec(spec)
            spec.loader.exec_module(module)

            if indic_name:
                # normalize registry to canonical shape
                custom_indic = import_custom_indic(module_file, indic_name)
                # lazy import heavy modules
                import math_formula as mf
                import event as ev
                ressources = MarketLabRessources(mf.INDICATOR_DICT, ev.base_event_dict)
                mf.INDICATOR_DICT = ressources.add_multiple_indicators(custom_indic, mf.INDICATOR_DICT)

            if events_name:
                custom_events = import_custom_indic(module_file, events_name)
                import math_formula as mf
                import event as ev
                ressources = MarketLabRessources(mf.INDICATOR_DICT, ev.base_event_dict)
                ev.base_event_dict = ressources.add_multiple_event(custom_events, ev.base_event_dict)

            questionary.print("Module registered and synced successfully.")
            return True, ''

        except Exception as e:
            retry = questionary.confirm(f"Unexpected error: {e}\nTry again?").ask()
            if retry:
                continue
            return False, str(e)
