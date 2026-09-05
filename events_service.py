import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from database import *

def ganeral_event_application(*args: list, 
                              active_database: MarketLabDataBase, 
                              name: str, 
                              f: function, 
                              window: int, 
                              parameters: list):

    if column_exists(active_database.cursor, "status", name) is True:
        try:
            active_database.drop_column(name, "status")
            active_database.delete_values("events_metadata", "event_name", name)
        except sqlite3.OperationalError:
            pass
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

    for i in range(len(window_opentime)):
        
        for n in range(len(window_values)):
            data.append(window_values[n][i])

        if args:
            pos, neg = f(data, window_opentime[i], args)
        else:
            pos, neg = f(data, window_opentime[i])

        pos = list(pos)
        neg = list(neg)

        results += [(pos[1], float(i)) for i in pos[0]]
        results += [(neg[1], float(i)) for i in neg[0]]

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
  
