from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location
from inspect import signature
import re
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


def close_above_open(data, window_open_times):
    """Mark the current candle as positive or negative versus its open."""
    close, open_ = data[0][-1], data[1][-1]
    if close is None or open_ is None:
        return ([], 1), ([], -1)
    if close > open_:
        return ([window_open_times[-1]], 1), ([], -1)
    if close < open_:
        return ([], 1), ([window_open_times[-1]], -1)
    return ([], 1), ([], -1)


indicator_dict = {
    "median_price": {
        "name": "median_price",
        "nb": 2,
        "r": [
            ("high", "Select the high series:", lambda value, available: (value in available, "Choose a listed column.")),
            ("low", "Select the low series:", lambda value, available: (value in available, "Choose a listed column.")),
        ],
        "f": median_price,
        "fp": [],
        "w": (False, 1),
        "return": "single",
    },
}

event_dict = {
    "close_above_open": {
        "name": "close_above_open",
        "nb": 2,
        "r": [
            ("close", "Select the close series:", lambda value, available: (value in available, "Choose a listed column.")),
            ("open", "Select the open series:", lambda value, available: (value in available, "Choose a listed column.")),
        ],
        "f": close_above_open,
        "t": "general_app",
        "fp": [],
        "w": (False, 1),
        "return": "index",
    },
}
'''

_AUTO = object()
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")

def import_custom_indic_to_base(ressources: MarketLabRessources, custom_file, custom_indic, base_indic):

    CUSTOM_FILE = Path(custom_file).expanduser()
    if not CUSTOM_FILE.is_absolute():
        CUSTOM_FILE = Path.cwd() / CUSTOM_FILE

    spec = spec_from_file_location(custom_file, CUSTOM_FILE)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)

    custom_indicator_dict = getattr(module, custom_indic, {})

    for name in custom_indicator_dict:
        print(f"Imported custom indicator: {name}")

    base_indic = ressources.add_multiple_indicators(custom_indicator_dict, base_indic)
    
    return base_indic, module


def import_custom_indic(custom_file, indicator_dict):

    CUSTOM_FILE = Path(custom_file).expanduser()
    if not CUSTOM_FILE.is_absolute():
        CUSTOM_FILE = Path.cwd() / CUSTOM_FILE

    spec = spec_from_file_location(custom_file, CUSTOM_FILE)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)

    raw = getattr(module, indicator_dict, {})

    for name in raw:
        print(f"Imported custom indicator: {name}")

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
                fp = val.get('fp', [])
                w = val.get('w', (False, 1))
                ret = val.get('return', 'single')
                args = val.get('args', None)
                item = {
                    'name': val.get('name', key), 'nb': nb, 'r': r, 'f': f,
                    'fp': fp, 'w': w, 'return': ret,
                    # The event menu reads this field even though the generic
                    # calculator is currently the only supported event type.
                    't': val.get('t', 'general_app'),
                }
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
                out[key] = {
                    'name': key, 'nb': nb, 'r': r, 'f': fn, 'fp': [],
                    'w': (False, 1), 'return': 'single', 't': 'general_app',
                }

            else:
                # unsupported entry
                continue

        return out

    return _normalize_registry(module, raw)


def load_custom_module(module_path, indicators_dict_name=_AUTO, events_dict_name=_AUTO):
    """Load a custom module once and return canonical indicator/event registries.

    This is deliberately the single importer used by registration, reload, and
    database restoration.  Older modules using tuple definitions are normalized
    here, so the rest of the application only sees the service registry shape.
    """
    path = Path(module_path).expanduser()
    if not path.is_absolute():
        path = Path.cwd() / path
    path = path.resolve()
    if not path.is_file() or path.suffix != ".py":
        raise ValueError(f"Custom module not found: {path}")
    spec = spec_from_file_location(f"market_lab_custom_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Cannot load custom module: {path}")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)

    # Omitting both names means "load whichever standard registries exist".
    # Explicit None still means "skip this registry".
    if indicators_dict_name is _AUTO and events_dict_name is _AUTO:
        indicators_dict_name = "indicator_dict" if hasattr(module, "indicator_dict") else None
        events_dict_name = "event_dict" if hasattr(module, "event_dict") else None
        if not indicators_dict_name and not events_dict_name:
            raise ValueError("Module must define indicator_dict and/or event_dict")

    def normalize(name, kind):
        if not name:
            return {}
        raw = getattr(module, name, None)
        if raw is None:
            raise ValueError(f"Dictionary '{name}' is missing in {path.name}")
        if not isinstance(raw, dict):
            raise ValueError(f"Dictionary '{name}' must be a dict")
        result = {}
        for key, definition in raw.items():
            # Reuse the canonical normalizer while retaining this already loaded
            # module so function-name references resolve correctly.
            if isinstance(definition, dict):
                value = dict(definition)
                function = value.get("f")
                if isinstance(function, str):
                    function = getattr(module, function, None)
                value["f"] = function
                value.setdefault("name", key)
                value.setdefault("r", [])
                value.setdefault("nb", len(value["r"]))
                value.setdefault("fp", [])
                value.setdefault("w", (False, 1))
                value.setdefault("return", "single")
                value.setdefault("t", "general_app")
            elif isinstance(definition, (tuple, list)) and len(definition) >= 2:
                function = definition[0]
                if isinstance(function, str):
                    function = getattr(module, function, None)
                recommendations = definition[2] if len(definition) > 2 and isinstance(definition[2], list) else []
                if recommendations and all(isinstance(item, str) for item in recommendations):
                    recommendations = [
                        (item, f"Select {item}:",
                         lambda value, available: (value in available, "Choose a listed column."))
                        for item in recommendations
                    ]
                value = {"name": key, "f": function, "nb": definition[1], "r": recommendations,
                         "fp": [], "w": (False, 1), "return": "single", "t": "general_app"}
            else:
                raise ValueError(f"Invalid definition for '{key}'")
            if not isinstance(key, str) or not _IDENTIFIER.fullmatch(key):
                raise ValueError(f"'{key}' must be a valid identifier")
            if not callable(value["f"]):
                raise ValueError(f"'{key}' must provide a callable function")
            if not isinstance(value["nb"], int) or value["nb"] < 0:
                raise ValueError(f"'{key}' has an invalid parameter count")
            if not isinstance(value["r"], list) or not isinstance(value["w"], (tuple, list)) or len(value["w"]) != 2:
                raise ValueError(f"'{key}' has an invalid canonical definition")
            if value["nb"] != len(value["r"]):
                raise ValueError(f"'{key}' declares {value['nb']} parameters but defines {len(value['r'])}")
            if not all(isinstance(item, (tuple, list)) and len(item) == 3 and callable(item[2]) for item in value["r"]):
                raise ValueError(f"'{key}' parameter definitions must be (name, prompt, validator) triples")
            if not isinstance(value["w"][0], bool) or not (isinstance(value["w"][1], int) or str(value["w"][1]).lower() == "all"):
                raise ValueError(f"'{key}' has an invalid window definition")
            if value["return"] not in {"single", "all", "index"}:
                raise ValueError(f"'{key}' has an unsupported return mode")
            if "args" in value and not all(isinstance(item, (tuple, list)) and len(item) == 3 and callable(item[2]) for item in value["args"]):
                raise ValueError(f"'{key}' argument definitions must be (name, prompt, validator) triples")
            try:
                # Indicators receive data; events receive data and timestamps.
                # Arguments are passed as one tuple when declared.
                required = 1 if kind == "indicator" else 2
                if value.get("args"):
                    required += 1
                signature(value["f"]).bind(*([None] * required))
            except TypeError as error:
                raise ValueError(f"'{key}' has an incompatible {kind} function signature: {error}") from error
            # Registry key is the stable persisted identity. Avoid a successful
            # first calculation that cannot later be resolved by update_data.
            value["name"] = key
            result[key] = value
        return result

    indicators = normalize(indicators_dict_name, "indicator")
    events = normalize(events_dict_name, "event")

    for name in indicators:
        print(f"Imported custom indicator: {name}")
    for name in events:
        print(f"Imported custom event: {name}")

    return indicators, events, path


def load_registered_custom_modules(db, ressources):
    """Restore all custom definitions registered with *db* into resources.

    Returns the restored indicator and event dictionaries; a missing module is
    reported as a ValueError rather than silently leaving calculated metadata
    unusable.
    """
    db.cursor.execute("""CREATE TABLE IF NOT EXISTS custom_modules(
        module_path TEXT PRIMARY KEY, module_name TEXT NOT NULL,
        indicators_dict_name TEXT, events_dict_name TEXT,
        registered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    rows = db.cursor.execute(
        "SELECT module_name, module_path, indicators_dict_name, events_dict_name FROM custom_modules"
    ).fetchall()
    if not rows:
        # One-time fallback for databases that used the former single-module
        # fields before custom_modules was introduced.
        try:
            rows = db.cursor.execute(
                "SELECT custom_module, custom_module_path, custom_indicators_dict_name, custom_events_dict_name "
                "FROM database_metadata WHERE for_marketlab = 1 AND custom_module IS NOT NULL"
            ).fetchall()
        except sqlite3.OperationalError:
            rows = db.cursor.execute(
                "SELECT custom_module, custom_indicators_dict_name, custom_events_dict_name "
                "FROM database_metadata WHERE for_marketlab = 1 AND custom_module IS NOT NULL"
            ).fetchall()
            rows = [(module, None, indic, event) for module, indic, event in rows]
    indicators, events = {}, {}
    for module, saved_path, indic_name, event_name in rows:
        candidates = [saved_path, module, f"{module}.py"]
        path = next((p for p in candidates if p and Path(p).expanduser().exists()), None)
        if path is None:
            raise ValueError(f"Registered custom module '{module}' is unavailable")
        custom_indicators, custom_events, _ = load_custom_module(path, indic_name, event_name)
        indicator_conflicts = set(indicators).intersection(custom_indicators)
        event_conflicts = set(events).intersection(custom_events)
        if indicator_conflicts or event_conflicts:
            conflicts = sorted(indicator_conflicts | event_conflicts)
            raise ValueError(f"Registered module '{module}' reuses custom definition name(s): {', '.join(conflicts)}")
        indicators.update(custom_indicators)
        events.update(custom_events)
    builtin_conflicts = (set(ressources.dictionary_indic).intersection(indicators) |
                         set(ressources.dictionary_event).intersection(events))
    if builtin_conflicts:
        raise ValueError(f"Custom definitions cannot replace built-ins: {', '.join(sorted(builtin_conflicts))}")
    ressources.dictionary_indic = {**ressources.dictionary_indic, **indicators}
    ressources.dictionary_event = {**ressources.dictionary_event, **events}
    return indicators, events

def create_custom_indicators_file(file_name):

    if not file_name.endswith(".py"):
        file_name = f"{file_name}.py"

    # Custom code belongs to the user's working directory, never the installed
    # site-packages directory.
    CUSTOM_FILE = Path(file_name).expanduser()
    if not CUSTOM_FILE.is_absolute():
        CUSTOM_FILE = Path.cwd() / CUSTOM_FILE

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
    try:
        _, _, p = load_custom_module(module_path, indicators_dict_name, events_dict_name)
    except Exception as e:
        return False, f"custom module validation failed: {e}"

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
        # Path metadata makes restoration deterministic after reopening a DB.
        columns = [row[1] for row in cur.execute("PRAGMA table_info(database_metadata)")]
        if "custom_module_path" not in columns:
            cur.execute("ALTER TABLE database_metadata ADD COLUMN custom_module_path TEXT")
        cur.execute("""CREATE TABLE IF NOT EXISTS custom_modules(
            module_path TEXT PRIMARY KEY, module_name TEXT NOT NULL,
            indicators_dict_name TEXT, events_dict_name TEXT,
            registered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        cur.execute("""INSERT INTO custom_modules(module_path, module_name, indicators_dict_name, events_dict_name)
                       VALUES (?, ?, ?, ?)
                       ON CONFLICT(module_path) DO UPDATE SET
                         module_name=excluded.module_name,
                         indicators_dict_name=excluded.indicators_dict_name,
                         events_dict_name=excluded.events_dict_name""",
                    (str(p), module_name, indicators_dict_name, events_dict_name))
        # Keep the legacy fields populated for old Market Lab versions. They
        # represent only the most recently registered module.
        cur.execute("UPDATE database_metadata SET custom_module = ?, custom_module_path = ?, custom_events_dict_name = ?, custom_indicators_dict_name = ? WHERE for_marketlab = 1", (module_name, str(p), events_dict_name, indicators_dict_name))
        if cur.rowcount == 0:
            cur.execute("INSERT OR REPLACE INTO database_metadata (custom_module, custom_module_path, custom_events_dict_name, custom_indicators_dict_name, for_marketlab) VALUES (?, ?, ?, ?, 1)", (module_name, str(p), events_dict_name, indicators_dict_name))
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

            # The command has no active desktop resource object to mutate.
            # Registration is durable; the normal desktop startup/reload flow
            # loads it into the correct active resource set.
            questionary.print("Module registered successfully. Reopen or reload the database to use it.")
            return True, ''

        except Exception as e:
            retry = questionary.confirm(f"Unexpected error: {e}\nTry again?").ask()
            if retry:
                continue
            return False, str(e)
