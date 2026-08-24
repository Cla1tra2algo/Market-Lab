import questionary
from database import *
from validation_of_user_entries import *
import applications as app
from display import *
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def general_application(active_database: MarketLabDataBase, name, function, window, parameters):

    #last_timestamp = active_database.get_last_timestamp()

    window = int(window)
    cursor = active_database.cursor

    if active_database.column_exists("candles", name) is False:
        active_database.add_column(name, "candles")
    else:
        active_database.drop_column(name, "candles")
        active_database.database_commit()
        active_database.add_column(name, "candles")

    active_database.database_commit()

    cursor.connection.commit()
    
    rows = np.array([])
    mat = []

    for i in range(len(parameters)):
        data = None
        data = active_database.get_data(table="candles", column=parameters[i])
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

        func_return = str(function(data_s))

        if func_return != "None":
            results.append((float(func_return), open_times[window+i - 1]))


        if type(data_s[-1]) != str :
            data_s = np.append(data_s, func_return)
        else:
            data_s[-1] = func_return
        
        print(
            f"computed {name} : {100*(i+1)/(total-window+1):.1f} %                                   ",
            end="\r"
        )
    json_para = js.dumps(parameters)
    data_for_h = active_database.build_data_for_hash(parameters, window, function)

    active_database.add_calculated_indicator(results=results, 
                                             name=name, 
                                             json_para=json_para, 
                                             function_name=function.__name__,
                                             data_for_h=data_for_h)

def window_series(config, err_color):
    while True :
        window_start = questionary.text("Start of the series:", style=config).ask()
        try:
            window_start = int(window_start)
            break
        except ValueError:
            print(""*80, end="\r")
            print("")
            questionary.print("❌ You must enter an integer greater than 0", style=err_color)
    window_series = (window_start, None, None)

    while True :
        window_end = questionary.text("End of the series:", style=config).ask()
        try:
            window_end = int(window_end)
            if window_end > window_start:
                break
            else:
                questionary.print(f"❌ You must enter a value greater than the start of the serie (currantly {window_start})")
        except ValueError:
            print(""*80, end="\r")
            print("")
            questionary.print("❌ You must enter an integer greater than 0", style=err_color)

    window_series = (window_start, window_end, None)

    while True :
        window_step = questionary.text("Step of the series:", style=config).ask()
        try:
            window_step = int(window_step)
            break
        except ValueError:
            print(""*80, end="\r")
            print("")
            questionary.print("❌ You must enter an integer greater than 0", style=err_color)

        window_series = (window_start, window_end, window_step)

    return window_series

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
                   indic_function: function):
    
    t = ressources.get_indicator_type(name)

    start = window_series[0]
    end = window_series[1]
    step = window_series[2]

    if t == "general_app":
        for i in range(start, end, step):
            if name_series[i][1] is False:
                continue
            else:
                general_application(active_database=active_database, name=name_series[i], function=indic_function, window=i, parameters=parameters)

    else:
        cursor = active_database.cursor
        for i in range(start, end, step):
            if name_series[i][1] is False:
                continue
            else: 
                parameters[i] = i 
                indic_function(cursor, parameters, name[i])
