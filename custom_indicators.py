"""Personal Market Lab indicators and events.

Only load code that you wrote or trust: this file is executed by Market Lab.
"""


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
