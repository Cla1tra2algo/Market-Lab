from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location
from database import *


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

def import_custom_indic(ressources: MarketLabRessources, custom_file, custom_indic, base_indic):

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

    custom_indicator_dict = getattr(module, indicator_dict, {})

    return custom_indicator_dict

def create_custom_indicators_file(file_name):

    CUSTOM_FILE = Path(__file__).resolve().parent / file_name

    if CUSTOM_FILE.exists():
        return True, ""

    CUSTOM_FILE.write_text(CUSTOM_TEMPLATE, encoding="utf-8")

    return True, f"{file_name} created! Open your code editor to start building your own indicators and events (for more details: https://github.com/Cla1tra2algo/Market-Lab.git)"
