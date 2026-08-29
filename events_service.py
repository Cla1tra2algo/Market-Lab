import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from database import *

def ganeral_event_application(active_database: MarketLabDataBase, 
                              name: str, 
                              function: function, 
                              window: int, 
                              parameters: list,
                              args: list,
                              event_return: str,
                              event_window):

    

    nb = active_database.count("candles", "open_times")
    cursor = active_database.cursor

    if active_database.column_exists("candles", name) is False:
        active_database.add_column(name, "status")

    else:
        active_database.drop_column(name, "status")
        active_database.add_column(name, "status")

    active_database.database_commit()
    
    rows = []

    for i in range(len(parameters)):
        data_list = active_database.get_data("candles", parameters[i])
        rows.append([r[0] for r in data_list])

    nb_category_of_values = len(rows)
    open_times = active_database.get_open_times()

    windows_list = []

    for i in range(len(rows)):
        windows_list.append(np.array(sliding_window_view(rows[i], window)))

    window_opentimes = np.array(sliding_window_view(open_times, window))

    status = [0] * nb
    for i in range(len(windows_list[0])):
        values_list = []
        for n in range(nb_category_of_values):
            
            values_list.append(windows_list[n][i])

        rep = function(list(values_list), list(window_opentimes[i]), open_times)
 
        for n in range(len(rep)):
            for j in range(len(rep[n][0])):
                status[rep[n][0][j]] = rep[n][1]

    cursor.connection.commit()

    results = list(zip(status, open_times))
    json_para = js.dumps(parameters)

    active_database.add_calculated_event(results=results, 
                                         name=name, 
                                         function_name=function.__name__, 
                                         json_para=json_para)



    for i in range(len(parameters)):
        data_list = active_database.get_data("candles", parameters[i])
        rows.append([r[0] for r in data_list])

    data_for_h = active_database.build_data_for_hash(parameters, window, function, args)

    if event_window is False:
        if event_return == "index":
            pos, neg = function(list(values_list), list(window_opentimes), open_times)
            corresponding_opentime = pos[0]
            results =[(1, i for i in corresponding_opentime)]
            active_database.add_calculated_event(results, name, json_para, function_name=function.__name__, data_for_h=data_for_h)

            corresponding_opentime = neg[0]
            results = [(-1, i for i in corresponding_opentime)]
            active_database.add_calculated_event(results=results, name=name, json_para=json_para, function_name=function.__name__, data_for_h=data_for_h)