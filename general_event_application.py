import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from database import *

def ganeral_event_application(active_database: MarketLabDataBase, 
                              name: str, 
                              f: function, 
                              window: int, 
                              parameters: list,
                              args: list,
                              event_return):

    if column_exists(active_database.cursor, "status", name) is True:
        active_database.drop_column(name, "status")
        active_database.delete_values("events_metadata", "event_name", name)
        active_database.add_column(name, "status", "TEXT")

    else:
        active_database.add_column(name, "status", "TEXT")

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
    data = []

    if event_return == "index":
        for i in range(len(window_opentime)):
            
            for n in range(len(window_values)):
                data.append(window_values[n][i])

            if args:
                pos, neg = f(data, window_opentime[i], args)
            else:
                pos, neg = f(data, window_opentime[i])

            results += [(pos[1], i) for i in pos[0]]
            results += [(neg[-1], i) for i in neg[0]]

    else:
        for i in range(len(window_opentime)):
            
            for n in range(len(window_values)):
                data.append(window_values[n][i])

            if args:
                results = f(data, window_opentime[i], args)
            else:
                results = f(data, window_opentime[i])


    json_para = js.dumps(parameters)

    if not args:
        args = [0]
    data_for_h = active_database.build_data_for_hash(parameters, window, f, args)


    json_args = js.dumps(args) if args else js.dumps([])
    active_database.add_calculated_event(results=results,
                                         name=name,
                                         json_para=json_para,
                                         function_name=f.__name__,
                                         data_for_h=data_for_h,
                                         json_args=json_args,
                                         window=window)

    return results
