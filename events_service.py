import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from database import *
from validation_of_user_entries import require_valid_window

def ganeral_event_application(*args: list, 
                              active_database: MarketLabDataBase, 
                              name: str, 
                              f: function, 
                              window: int, 
                              parameters: list):

    window = require_valid_window(
        window, active_database.count("candles", "open_time"), f"Event '{name}'"
    )

    if column_exists(active_database.cursor, "status", name) is True:
        try:
            active_database.drop_column(name, "status")
            active_database.delete_values("events_metadata", "event_name", name)
        except sqlite3.OperationalError:
            pass
        active_database.add_column(name, "status", "REAL")


    else:
        active_database.add_column(name, "status", "REAL")

    opentimes_list = active_database.get_open_times()


    values_list = []
    for i in parameters:
        row = active_database.get_data_by_open_time("candles", i)
        values_list.append(row)

    window_values = []
    for i in range(len(values_list)):
        w = np.array(sliding_window_view(values_list[i], window_shape=window))
        window_values.append(w)

    window_opentime = np.array(sliding_window_view(opentimes_list, window_shape=window))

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
  


def general_event_application_update(active_database: MarketLabDataBase, 
                        name, 
                        function, 
                        window, 
                        parameters, 
                        indicator_return, 
                        indicator_name,
                        nb,
                        *args):


    if isinstance(window, str) and window.upper() == "ALL":
        window = active_database.count("candles", "open_time")
    window = require_valid_window(
        window, active_database.count("candles", "open_time"), f"Event '{name}' update"
    )

    rows = np.array([])
    mat = []

    for i in parameters:
        data = None
        data = active_database.get_data_by_open_time("candles", i)
        data = data[-(nb+window-1):]
        data = np.array(data)
        mat.append(data)

    rows = np.array(mat)

    open_times = active_database.get_open_times()
    open_times = open_times[-(nb+window-1):]

    total = len(open_times)
    
    results = []

    windows_array = []

    for r in range(len(parameters)): # Calcul des fenetres pour tous les parametres
        windows_list = np.array(sliding_window_view(rows[r], window)) # contient toutes les fenetres
        windows_array.append(windows_list) 

    opentimes_window = np.array(sliding_window_view(open_times, window))

    windows_array = np.array(windows_array)

    for i in range(len(windows_array[0])):  #boucle pour faire passer toutes les fenetres

        data_s = []

        for n in range(len(windows_array)): #boucle pour prendre toutes les fenetres[i] de tous les params
            data_s.append(windows_array[n][i])

        data_s = np.array(data_s)

        if not args:
            pos, neg = function(data_s, opentimes_window[i])
        if args:
            pos, neg = function(data_s, opentimes_window[i], args)

        neg = list(neg)

        results += [(pos[1], int(open_time)) for open_time in pos[0]]
        results += [(neg[1], int(open_time)) for open_time in neg[0]]

    active_database.add_update_event(name, results)

    return results
