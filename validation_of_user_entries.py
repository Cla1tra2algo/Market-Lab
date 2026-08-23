import database
import questionary
import re
import sqlite3
import datetime

def column_exists(cursor, table, column):
    cursor.execute(f"PRAGMA table_info({table})")
    return column in {row[1] for row in cursor.fetchall()}

def validate_identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value) is not None

def validate_name(active_database, name, table):

    if name in active_database.get_columns(table):
        return False, "❌ This name is already associeted with an indicator"
    
    elif validate_identifier is False:
        return False, "❌ Choose a name that contain only letters, numbers and underscores, without spaces or special symbols."

    else:
        return True, None

def validate_is_int(x):
    try:
        int(x)
        return True
    except ValueError:
        return False, "❌ You Must enter only intergers"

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
        return False, "not .db"

    cursor = conn.cursor()
    rows = cursor.execute("""SELECT name FROM sqlite_master WHERE type = 'table';""")
    tables = [r[0] for r in rows]

    if "database_metadata" in tables:
        print("test database")

        if column_exists(cursor, "database_metadata", "for_marketlab"):
            return True, "good"
        else:
            False, "no for_marketlab"
    else: 
        return False, "no database metadata"

def validate_window(x, w):
    if x > w:
        return True, f"❌ Not enough candles for a window of {w}. Choose a window size smaller than {x}."
    elif validate_is_int(w) is False:
        return False, "❌ You must enter an integer greater than 0"
    elif w <= 0:
        return False, "❌ You must enter an integer greater than 0"
    else:
        return False, None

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
        return False, "❌ You Must enter only intergers"

    try:
        start_timestamp = datetime(year, month, day)
        start_timestamp = start_timestamp.timestamp() * 1000

    except ValueError as e:
        return False, f"❌ The date you choose is invalid: {e}."
        
    if start_timestamp > datetime.today().timestamp() * 1000:
        return False, f"❌ You must choose a past date (today's date is: {database.today()})"

    else: 
        return True, start_timestamp

def validate_parameter(para_list, para, name: str):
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

