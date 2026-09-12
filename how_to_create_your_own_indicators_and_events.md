# Create custom indicators and events

This guide describes the extension interface used by the current Market Lab code. A custom module is ordinary Python code containing an `indicator_dict`, an `event_dict`, or both. Market Lab imports and executes that file, then exposes its registered entries in the interactive menus.

> **Security note:** importing a custom module executes it with your user permissions. Only register code you wrote or have inspected.

## Quick path

1. Start Market Lab with `python desktop.py` and create or open a database.
2. Go to **Settings → Manage Custom Indicators and Events → Create custom_indicators.py**.
3. Give the generated file a Python filename, for example `my_marketlab_rules.py`. Market Lab adds `.py` when it is omitted.
4. Add functions and their registry entries as shown below.
5. Choose **Register custom module**, select the file, and keep the default registry names (`indicator_dict` and `event_dict`) unless you deliberately used different names.
6. Return to the main menu. Your definitions are available in **Calculate Indicators** and **Calculate Events**.

The registration workflow validates the registry shape and stores the module name and registry names in the active database. It also tries to create a timestamped backup of a file-backed database before changing that metadata.

## The mental model

Market Lab stores each candle series in the `candles` table. For an indicator with a window of `3` and the columns `close` and `volume`, the calculation engine calls the function once per rolling window:

```text
data = [
    [close[t-2],  close[t-1],  close[t]],
    [volume[t-2], volume[t-1], volume[t]],
]
```

`data` is a NumPy array. The first selected column is `data[0]`, the second is `data[1]`, and `data[n][-1]` is the latest value in that window. A `"single"` indicator returns one value for the final candle of each window. An event receives the same `data`, plus the matching window of `open_time` values.

All input columns must already exist in `candles`. That includes built-in candle fields and indicators you calculated earlier.

## Custom indicators

### A complete minimal indicator

```python
def median_price(data):
    """Midpoint of the latest high and low values in the current window."""
    high = data[0]
    low = data[1]
    return (high[-1] + low[-1]) / 2


indicator_dict = {
    "median_price": {
        "name": "median_price",
        "nb": 0,
        "r": [],
        "f": median_price,
        "fp": [
            ("high", 0, "4d103f58da6cf588dbbb42ea49a83944260ef1843780cb13482ba969c6afe04a"),
            ("low", 1, "3a15e3347d8b27f6f3ec5254b7eb7dc342a4267c4e3ef39a55f7f6e18e43ce54"),
        ],
        "w": (False, 1),
        "return": "single",
    },
}
```

This definition has no user-selected inputs (`nb` is `0`), because `high` and `low` are forced into positions `0` and `1`. It runs with a one-candle window and returns a value for every candle.

### Let the user choose a column and a window

```python
def latest_change(data):
    series = data[0]
    if len(series) < 2 or series[-2] == 0:
        return None
    return (series[-1] - series[-2]) / series[-2]


indicator_dict = {
    "latest_change": {
        "name": "latest_change",
        "nb": 1,
        "r": [
            (
                "series",
                "Choose a series:",
                lambda value, available: (
                    (True, None)
                    if value in available
                    else (False, "Choose a column shown in the list.")
                ),
            ),
        ],
        "f": latest_change,
        "fp": [],
        "w": (True, None),
        "return": "single",
    },
}
```

`"w": (True, None)` asks the user for a valid window. A window size of at least `2` is appropriate for this particular formula. The application records the result in a new `candles` column and records calculation metadata.

### Registry keys for indicators

| Key | Required | Meaning |
| --- | --- | --- |
| `name` | Yes | Display/function name saved in metadata. Keep it stable after calculating a column, so updates can find the function. |
| `nb` | Yes | Number of user-selected parameters. In the current UI this should match `len(r)`. |
| `r` | Yes | List of user-selectable parameter descriptors. Each descriptor is `(label, prompt, validator)`. The validator receives `(value, available_columns)` and returns `(is_valid, error_message)`. |
| `f` | Yes | Callable indicator function. A string function name is accepted on import, but a callable is clearer and safer. |
| `fp` | Yes | Forced parameters: `(column_name, insertion_index, expected_hash)`. Use `[]` when there are none. The hash protects against selecting a different derived column; root-field hashes are listed below. |
| `w` | Yes | `(ask_user, value)`. Use `(True, None)` for a user-selected window; `(False, integer)` for a fixed window; `(False, "all")` to pass the whole data set. |
| `return` | Yes | `"single"` for a value per rolling window, or `"all"` for a full output series. |
| `args` | No | Extra prompts: `(label, prompt, validator)` entries. The function receives the submitted values as its second argument. |

For a `"single"` indicator, return a numeric value or `None`. Handle missing values and divide-by-zero conditions in your own function. The engine does not validate the return type.

### Full-series indicators

A `"all"` indicator is called once, then must return a sequence with one value per candle. Its usual configuration is `"w": (False, "all")`.

```python
import numpy as np


def demean(data):
    values = np.asarray(data[0], dtype=float)
    return values - np.nanmean(values)


indicator_dict = {
    "demean": {
        "name": "demean",
        "nb": 1,
        "r": [("series", "Choose a series:", lambda value, available: (value in available, "Unknown column"))],
        "f": demean,
        "fp": [],
        "w": (False, "all"),
        "return": "all",
    },
}
```

Avoid returning a shorter sequence: the engine maps full-series results to candle times by position.

### Extra arguments

Use `args` for values that are not database columns. For example:

```python
def scaled_last_value(data, args):
    factor = float(args[0])
    return data[0][-1] * factor


"args": [
    ("factor", "Scale factor:", lambda value: (True, None) if _is_float(value) else (False, "Enter a number.")),
]
```

Define the validator in the same module. Arguments arrive as strings, so convert them inside the calculation function.

## Custom events

An event labels candle times rather than returning a new numerical series. The generic event engine expects a function with this signature:

```python
def my_event(data, window_open_times):
    return (positive_open_times, positive_value), (negative_open_times, negative_value)
```

With extra arguments, use `def my_event(data, window_open_times, args): ...`. `positive_open_times` and `negative_open_times` are iterables of values drawn from `window_open_times`; the accompanying values are conventionally `1` and `-1`.

### Example: detect a crossover

```python
def crosses(data, window_open_times):
    left, right = data[0], data[1]
    if len(left) < 2 or any(value is None for value in (left[-2], left[-1], right[-2], right[-1])):
        return ([], 1), ([], -1)

    if left[-2] <= right[-2] and left[-1] > right[-1]:
        return ([window_open_times[-1]], 1), ([], -1)
    if left[-2] >= right[-2] and left[-1] < right[-1]:
        return ([], 1), ([window_open_times[-1]], -1)
    return ([], 1), ([], -1)


event_dict = {
    "crosses": {
        "name": "crosses",
        "nb": 2,
        "r": [
            ("left", "First series:", lambda value, available: (value in available, "Choose a listed column.")),
            ("right", "Second series:", lambda value, available: (value in available, "Choose a listed column.")),
        ],
        "f": crosses,
        "t": "general_app",
        "fp": [],
        "w": (True, None),
        "return": "index",
    },
}
```

### Registry keys for events

Use the same keys as an indicator, plus `t`. For the current generic event interface, set `t` to `"general_app"`, use `"return": "index"`, and use `"fp": []`. The interactive event parameter selector currently supports user-selected inputs through `r`; it does not insert event `fp` entries, so do not rely on forced event parameters.

The event calculator writes status values to the `status` table. Positive values are displayed as upward red plot markers; negative values as downward blue markers.

## Root-field hashes

Use these only in indicator `fp` descriptors when you need to require one of the original Binance fields.

| Field | Hash |
| --- | --- |
| `open_time` | `74c0b56f1e8733025125b4a8b241623c4bc8c074337c3a0fe15e6401997a445b` |
| `open` | `d8fb63150989e91f040401cef597f115bf5069030f01d04807426fff2a671889` |
| `high` | `4d103f58da6cf588dbbb42ea49a83944260ef1843780cb13482ba969c6afe04a` |
| `low` | `3a15e3347d8b27f6f3ec5254b7eb7dc342a4267c4e3ef39a55f7f6e18e43ce54` |
| `close` | `30cc8c118b30f8fa7be6e2d10ad5cb8a8dbeb8388ab3d12374b46906dfcb7b45` |
| `volume` | `811d687746716865477bcdd92a0be1d6443007336d05b0064081c359d3ece467` |
| `close_time` | `9c6ac736db519764d87a3eeaa2887b4b225173529f6caf4245e75f678899a007` |
| `quote_asset_vol` | `91fd573cc6283645b0b38441835930dc4055f821b9a24b107ebdd4c5a8e7cdd5` |
| `number_of_trades` | `75081fc25263867a798c973403356d8f6f34e828e87aa389625f25c60ba3f491` |
| `taker_buy_base_asset_volume` | `d2edd23291eb49e9d33ee6f8b0243c7a698eae24b738253f03095cd4ffd7cfb1` |
| `taker_buy_quote_asset_volume` | `406bf08af2b1f2bf3876b8216d203c9066af9d323d7442380fe0a301fd87c454` |

## Practical checklist

- Keep the registry names as `indicator_dict` and `event_dict`, or enter the custom names during registration.
- Ensure every registry key is a unique, valid Python-style identifier: letters, numbers, and underscores, without a leading number.
- Put each function in the same module as its registry entry.
- Make the number of descriptors in `r` match `nb`.
- Calculate prerequisite indicators before selecting them as an input column.
- Give calculated columns distinct names when you want to retain prior experiments.
- Test imports before opening the UI: `python -c "import my_marketlab_rules"`.
- Run `python test_smoke.py` after changing the bundled `custom_indicators.py` example.

## Current implementation details

The extension layer is under active refactoring. It accepts a legacy tuple form on import, but that form supplies defaults intended for backward compatibility and is not suitable for new event definitions. Use the canonical dictionary form in this guide.

For the most reliable custom workflow, prefer single-value indicators and event windows that evaluate the newest observation, as in the examples above. This matches the rolling calculation path used by the interactive application.
