import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from database import *
from validation_of_user_entries import require_valid_window


def _resolve_event_window(window, available: int, event_name: str) -> int:
    """Resolve legacy ``'all'`` metadata and validate any stored window."""
    if isinstance(window, str) and window.strip().lower() == "all":
        return require_valid_window(available, available, f"Event '{event_name}'")
    return require_valid_window(window, available, f"Event '{event_name}'")

def general_event_application(*args: list, 
                              active_database: MarketLabDataBase, 
                              name: str, 
                              f: function, 
                              window, 
                              parameters: list):

    opentimes_list = active_database.get_open_times()
    raw_values = [active_database.get_data_by_open_time("candles", parameter)
                  for parameter in parameters]
    if any(len(values) != len(opentimes_list) for values in raw_values):
        raise ValueError(f"Event '{name}': input series are not aligned with candle timestamps.")

    # Indicators often begin with NULL values until their own rolling window is
    # available. A whole-series event must use the common valid range, rather
    # than total candle count, otherwise NumPy receives a window larger than an
    # indicator's actual usable input.
    valid_indexes = [index for index, row in enumerate(zip(*raw_values)) if all(value is not None for value in row)]
    if not valid_indexes:
        raise ValueError(f"Event '{name}': the selected parameter(s) have no common calculated values.")
    opentimes_list = [opentimes_list[index] for index in valid_indexes]
    values_list = [[values[index] for index in valid_indexes] for values in raw_values]

    nb_window = _resolve_event_window(window, len(opentimes_list), name)
    # Persist the resolved integer, replacing old metadata that stored 'all'.
    window = nb_window

    # Do not discard an existing result until all input checks above pass.
    if active_database.column_exists("status", name):
        active_database.drop_column(name, "status")
    if not active_database.column_exists("status", name):
        active_database.add_column(name, "status", "REAL")

    window_values = []
    for i in range(len(values_list)):
        w = np.array(sliding_window_view(values_list[i], window_shape=nb_window))
        window_values.append(w)

    window_opentime = np.array(sliding_window_view(opentimes_list, window_shape=nb_window))

    results = []

    for i in range(len(window_opentime)):
        data = []
        for n in range(len(window_values)):
            data.append(window_values[n][i])

        if args:
            pos, neg = f(data, window_opentime[i], args)
        else:
            pos, neg = f(data, window_opentime[i])

        pos = list(pos)
        neg = list(neg)

        # Event functions return candle open times. Persist those times, not the
        # rolling-window index, so markers align with the corresponding candle.
        results += [(pos[1], int(open_time)) for open_time in pos[0]]
        results += [(neg[1], int(open_time)) for open_time in neg[0]]

    json_para = js.dumps(parameters)

    if not args:
        args = ["0"]

    json_args = js.dumps(args)
    data_for_h = active_database.build_data_for_hash(parameters, window, f, args)


    active_database.add_calculated_event(results=results,
                                         name=name, 
                                         json_para=json_para, 
                                         function_name=f.__name__, 
                                         data_for_h=data_for_h,
                                         json_args=json_args,
                                         window=window)

    return results
  
