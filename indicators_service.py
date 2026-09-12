
from database import *
from validation_of_user_entries import *
from display import *
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def general_application(active_database: MarketLabDataBase, 
                        name, 
                        function, 
                        window, 
                        parameters, 
                        indicator_return, indicator_name, *args):

    if isinstance(window, str) and window.upper() == "ALL":
        window = active_database.count("candles", "open_time")

    window = require_valid_window(
        window, active_database.count("candles", "open_time"), f"Indicator '{name}'"
    )

    last_timestamp = active_database.get_last_timestamp()
    cursor = active_database.cursor

    exists = active_database.column_exists("candles", name)

    if exists is False:
        active_database.add_column(name, "candles")
    elif exists and active_database.get_data_where_col_equal_b(name, "candles", "open_time", last_timestamp) is not None:
        active_database.drop_column(name, "candles")
        active_database.delete_values("indicator_metadata", name, "indicator_name")
        active_database.database_commit()
        active_database.add_column(name, "candles")

    active_database.database_commit()

    cursor.connection.commit()
    
    rows = np.array([])
    mat = []

    for i in range(len(parameters)):
        data = None
        data = active_database.get_data_by_open_time(table="candles", column=parameters[i])
        data = np.array(data)
        mat.append(data)

    rows = np.array(mat)

    open_times = active_database.get_open_times()
    total = len(open_times)

    results = []

    windows_array = []

    for r in range(len(parameters)): # Calcul des fenetres pour tous les parametres
        windows_list = np.array(sliding_window_view(rows[r], window)) # contient toutes les fenetres
        windows_array.append(windows_list) 

    windows_array = np.array(windows_array)

    for i in range(len(windows_array[0])):  #boucle pour faire passer toutes les fenetres

        data_s = []

        for n in range(len(windows_array)): #boucle pour prendre toutes les fenetres[i] de tous les params
            data_s.append(windows_array[n][i])

        data_s = np.array(data_s)

        if not args:
            func_return = function(data_s)
        if args:
            func_return = function(data_s, args)

        if indicator_return == "all":
            results = [(func_return[i], open_times[i]) for i in range(len(func_return))]
            break

        else:
            results.append((func_return, open_times[window+i - 1]))

        if type(data_s[-1]) != str :
            data_s = np.append(data_s, func_return)
        else:
            data_s[-1] = str(func_return)
        
        print(
            f"computed {name} : {100*(i+1)/(total-window+1):.1f} %                                   ",
            end="\r"
        )
    json_para = js.dumps(parameters)

    if not args:
        args = ["0"]

    json_args = js.dumps(args)
    data_for_h = active_database.build_data_for_hash(parameters, window, function, args)

    active_database.add_calculated_indicator(results=results, 
                                             name=name, 
                                             json_para=json_para, 
                                             function_name=indicator_name,
                                             data_for_h=data_for_h,
                                             json_args=json_args,
                                             window=window)


def general_application_update(active_database: MarketLabDataBase, 
                        name, 
                        function, 
                        window, 
                        parameters, 
                        indicator_return, 
                        indicator_name,
                        nb,
                        *args):
    # A full-series function (for example Savitzky-Golay) is not appendable:
    # every output can change when a candle is appended. Recompute it exactly.
    if indicator_return == "all":
        return general_application(active_database, name, function, window, parameters,
                                   indicator_return, indicator_name, *args)
    if isinstance(window, str) and window.upper() == "ALL":
        window = active_database.count("candles", "open_time")

    window = require_valid_window(
        window, active_database.count("candles", "open_time"), f"Indicator '{name}' update"
    )

    rows = np.array([])
    mat = []

    estimated_new_data = active_database.get_data_where_col_IN("open_time", name, "candles")
    nb_estimated_new_data = len(estimated_new_data)
    if nb_estimated_new_data == 0:
        return []

    # A new output still needs the preceding window - 1 candles as context.
    required_rows = nb_estimated_new_data + window - 1

    for i in parameters:
        data = None
        data = active_database.get_data_by_open_time("candles", i)
        data = data[-required_rows:]
        data = np.array(data)
        mat.append(data)

    rows = np.array(mat)

    open_times = active_database.get_open_times()
    open_times = open_times[-required_rows:]

    total = len(open_times)
    
    results = []

    windows_array = []

    for r in range(len(parameters)): # Calcul des fenetres pour tous les parametres
        windows_list = np.array(sliding_window_view(rows[r], window)) # contient toutes les fenetres
        windows_array.append(windows_list) 

    windows_array = np.array(windows_array)

    for i in range(len(windows_array[0])):  #boucle pour faire passer toutes les fenetres

        data_s = []

        for n in range(len(windows_array)): #boucle pour prendre toutes les fenetres[i] de tous les params
            data_s.append(windows_array[n][i])

        data_s = np.array(data_s)

        if not args:
            func_return = function(data_s)
        if args:
            func_return = function(data_s, args)

        if indicator_return == "all":
            results = [(func_return[i], open_times[i]) for i in range(len(func_return))]
            break

        else:
            results.append((func_return, open_times[window + i - 1]))
    
        if type(data_s[-1]) != str :
            data_s = np.append(data_s, func_return)
        else:
            data_s[-1] = str(func_return)
        
        print(
            f"computed {name} : {100*(i+1)/(total-window+1):.1f} %                                   ",
            end="\r"
        )
    json_para = js.dumps(parameters)

    if not args:
        args = ["0"]

    active_database.add_update_indicator(results=results, 
                                             name=name)






def defining_name_series(active_database: MarketLabDataBase, root_name: str, window_series: tuple):
    name_series = []
    for i in range(window_series[0], window_series[1], window_series[2]):
        name = root_name
        name += f"_{i}"
        validation, err = validate_name(active_database=active_database, 
                                        name=name, 
                                        table="candles")
        name_series.append((name, validation, err))
    return name_series

def compute_series(active_database: MarketLabDataBase, 
                   ressources: MarketLabRessources, 
                   name: str, 
                   name_series: list, 
                   window_series: tuple, 
                   parameters: list,
                   indic_function: function,
                   index: int,
                   indicator_return: str,
                   *args):
    
    start = window_series[0]
    end = window_series[1]
    step = window_series[2]

    count = 0

    for i in range(start, end, step):
        if name_series[count][1] is False:
            count += 1
            continue
        else:
            general_application(active_database=active_database, 
                                name=name_series[count][0], 
                                function=indic_function, 
                                window=i, 
                                parameters=parameters,
                                indicator_return=indicator_return,
                                indicator_name=name,
                                *args)
        count += 1
