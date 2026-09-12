from database import *
import re
import sqlite3
import datetime

from pathlib import *
from importlib.util import module_from_spec, spec_from_file_location

def column_exists(cursor, table, column):
    cursor.execute(f"PRAGMA table_info({table})")
    return column in {row[1] for row in cursor.fetchall()}

def validate_identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value) is not None

def validate_name(active_database: MarketLabDataBase, name: str, table: str):
    existing = active_database.get_columns(table)
    if name in existing:
        return False, "❌ This name is already associated with an indicator."
    
    elif not validate_identifier(name):
        return False, "❌ Choose a name that contain only letters, numbers and underscores, without spaces or special symbols."

    else:
        return True, None

def validate_is_int(x):
    try:
        int(x)
        return True
    except ValueError:
        return False, "❌ Enter an integer."

def validate_is_str(x):
    try:
        str(x)
        return True
    except ValueError:
        return False

def validate_is_float(x):
    try:
        float(x)
        return True
    except ValueError:
        return False

def validate_is_marketlab_database(x):
    try:
        conn = sqlite3.connect(x)

    except sqlite3.DatabaseError:
        return False, "❌ You must choose a file with a .db extension"

    cursor = conn.cursor()
    rows = cursor.execute("""SELECT name FROM sqlite_master WHERE type = 'table';""")
    tables = [r[0] for r in rows]

    if "database_metadata" in tables:
        if column_exists(cursor, "database_metadata", "for_marketlab"):
            return True, "good"
        else:
            False, "❌ This database does not contain the right metadata to be used with MarketLab"
    else: 
        return False, "❌ This database does not contain the right metadata to be used with MarketLab"

def validate_window(x, w):
    try:
        window = int(w)
    except (TypeError, ValueError):
        return False, "❌ You must enter an integer greater than 0"
    if window <= 0:
        return False, "❌ You must enter an integer greater than 0"
    if window > x:
        return False, f"❌ Not enough candles for a window of {window}. Download more data or choose a window no larger than {x}."
    return True, None


def require_valid_window(window, available_candles: int, calculation: str) -> int:
    """Return a usable window or raise a clear error before NumPy is called."""
    try:
        window = int(window)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{calculation}: window must be a positive integer.") from error

    if window <= 0:
        raise ValueError(f"{calculation}: window must be greater than zero.")
    if available_candles == 0:
        raise ValueError(f"{calculation}: no candles are available. Download data first.")
    if window > available_candles:
        raise ValueError(
            f"{calculation}: window size {window} exceeds the {available_candles} available candle(s). "
            "Download more data or choose a smaller window."
        )
    return window

def validate_quantile(x, w):
    if x > w:
        return True, f"❌ Not enough candles for an axis of {w} quantiles. Choose a number of quantiles smaller than {x}."
    elif validate_is_int(w) is False:
        return False, "❌ You must enter an integer greater than 0"
    elif w <= 0:
        return False, "❌ You must enter an integer greater than 0"
    else:
        return False, None

def validate_date(date: dict):

    try:
        year = int(date["year"])
        month = int(date["month"])
        day = int(date["day"])

    except ValueError:
        return False, "❌ Enter an integer."

    try:
        start_timestamp = datetime.datetime(year, month, day)
        start_timestamp = start_timestamp.timestamp() * 1000

    except ValueError as e:
        return False, f"❌ The date you choose is invalid: {e}."
        
    if start_timestamp > datetime.datetime.today().timestamp() * 1000:
        return False, f"❌ You must choose a past date (today's date is: {datetime.datetime.today()})"

    else: 
        return True, start_timestamp

def validate_parameter(para_list, para, name):
    if para in para_list:
        return True, None
    else: 
        return False, "❌ Select {name} in the list."

def validate_marketlad_database(file):

    try:
        conn = sqlite3.connect(file)

    except sqlite3.DatabaseError:
        return False

    cursor = conn.cursor()

    rows = cursor.execute("""SELECT name FROM sqlite_master WHERE type = 'table';""")
    tables = [r[0] for r in rows]

    if "database_metadata" in tables:

        if column_exists(cursor, "database_metadata", "for_marketlab") is True:
            return True
        else:
            False
    else: 
        return False

def validate_custom_file(file: str):
    CUSTOM_FILE = Path(file).expanduser()
    if not CUSTOM_FILE.is_absolute():
        CUSTOM_FILE = Path.cwd() / CUSTOM_FILE
    if not CUSTOM_FILE.exists():
        return False, "❌ This file does not exists"
    elif CUSTOM_FILE.suffix.lower() != ".py":
        return False, "❌ You must enter a python file (.py)."
    else:
        return True, CUSTOM_FILE

def validate_custom_dict_form(custom_dict: dict, model: dict, custom_file):

    try:
        custom_dict = dict(custom_dict)
        keys_list = custom_dict.keys()
    except ValueError:
        return False, [f"❌ {custom_dict} is not a python dictionary."], None

    if not keys_list:
        return False, [f"❌ {custom_dict} is empty"], None

    else:
        must_have = model.keys()
        missing_list = []
        values_err_list = []
        for i in keys_list:
            for n in must_have:
                try:
                    custom_dict[i][n]
                except IndexError:
                    missing_list.append(f"❌ {i} does not have a '{n}' key.")
                    continue

                if custom_dict[i][n] is model[n]:
                    continue
                else:
                    values_err_list.append(f"❌ The value(s) of {custom_dict[i][n]} must be {model[i]}.")

        if len(missing_list) >= 1:
            if len(values_err_list) >= 1:
                return False, missing_list, values_err_list
            else: 
                return False, missing_list, None
        else: 
            return True, None, None

def validate_custom_dict_name(dict_name, file, module):
    try:
        dict_name = getattr(module, dict_name, {})
        return True, None
    except :
        return False, f"❌ {dict_name} does not exists in {file}."
        
