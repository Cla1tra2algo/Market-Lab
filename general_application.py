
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
                        indicator_return, 
                        indicator_name, 
                        *args):

    #last_timestamp = active_database.get_last_timestamp()

    window = int(window)
    cursor = active_database.cursor

    if active_database.column_exists("candles", name) is False:
        active_database.add_column(name, "candles")
    else:
        active_database.drop_column(name, "candles")
        active_database.delete_values("indicator_metadata", name, "indicator_name")
        active_database.database_commit()
        active_database.add_column(name, "candles")

    active_database.database_commit()

    cursor.connection.commit()
    
    rows = np.array([])
    mat = []

    for i in range(len(parameters)):    # Data extraction from the sqlite database
        data = None
        data = active_database.get_data_by_open_time(table="candles", column=parameters[i])
        data = np.array(data)
        mat.append(data)

    rows = np.array(mat)

    open_times = active_database.get_open_times()
    total = len(open_times)

    results = []

    windows_array = []

    for r in range(len(parameters)):    # windows calculation
        windows_list = np.array(sliding_window_view(rows[r], window)) 
        windows_array.append(windows_list) 

    windows_array = np.array(windows_array)

    for i in range(len(windows_array[0])):      # the loop that run your indicator

        data_s = []

        for n in range(len(windows_array)): 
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
    data_for_h = active_database.build_data_for_hash(parameters, window, function, args)

    json_args = js.dumps(args) if args else js.dumps([])
    active_database.add_calculated_indicator(results=results,
                                             name=name,
                                             json_para=json_para,
                                             function_name=function.__name__,
                                             data_for_h=data_for_h,
                                             json_args=json_args,
                                             window=window)
