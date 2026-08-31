import questionary

import event as ev

from pathlib import Path
import os
import re
import shlex
import subprocess
from collections.abc import Mapping

from importlib.util import module_from_spec, spec_from_file_location
from inspect import signature

from validation_of_user_entries import *
from validation_of_user_entries import validate_identifier as _validate_identifier


def _identifier_is_valid(value):
    try:
        return bool(_validate_identifier(value))
    except Exception:
        return False

from datetime import *

from database import *
from data_extraction_service import *
from display import *

from indicators_service import *
from events_service import *
from stat_service import *
from graph_plot_service import *
from manage_custom_indic_event_service import *

import json as js

DISPLAY_WIDTH = 100

BINANCE_TIMEFRAMES = [
    "1s",
    "1m",
    "3m",
    "5m",
    "15m",
    "30m",
    "1h",
    "2h",
    "4h",
    "6h",
    "8h",
    "12h",
    "1d",
    "3d",
    "1w",
    "1M",
]


logo = """ 
    ╔╦╗╔═╗╦═╗╦╔═╔═╗╔╦╦═══════════╗
    ║║║╠═╣╠╦╝╠╩╗║╣  ║   ╦  ╔═╗╔╗         
    ╩ ╩╩ ╩╩╚═╩ ╩╚═╝ ╩   ║  ╠═╣╠╩╗   
  ╚═════════════════════╩═╝╩ ╩╚═╝    """


CUSTOM_FILE = Path(__file__).resolve().parent / "custom_indicators.py"

tables_list = ("candles", "status", "indicators_metadata")

def _open_in_editor(path, err_color):
    editor = os.environ.get("EDITOR")
    if not editor:
        questionary.print(f"Open this file in your code editor: {path}", style="fg:blue")
        return

    try:
        subprocess.Popen(shlex.split(editor) + [str(path)])
    except (OSError, ValueError) as error:
        questionary.print(f"❌ Unable to open the editor: {error}", style=err_color)
        questionary.print(f"Open this file manually: {path}", style="fg:blue")



def _validate_custom_registry(registry, registry_name, expected_function_parameters):
    if not isinstance(registry, dict):
        raise ValueError(f"{registry_name} must be a dictionary.")

    for name, definition in registry.items():
        if not _identifier_is_valid(name):
            raise ValueError(f"Invalid {registry_name} name: {name!r}.")
        if not isinstance(definition, tuple) or len(definition) != 3:
            raise ValueError(f"{name!r} must be a tuple: (function, parameter_count, recommendations).")
        function, parameter_count, recommendations = definition
        if not callable(function) or not isinstance(parameter_count, int) or parameter_count < 1:
            raise ValueError(f"Invalid definition for {name!r}.")
        if not isinstance(recommendations, list) or not all(isinstance(item, str) for item in recommendations):
            raise ValueError(f"Recommendations for {name!r} must be a list of strings.")
        if len(recommendations) != parameter_count:
            raise ValueError(f"{name!r} expects {parameter_count} recommendations.")
        try:
            signature(function).bind(*([None] * expected_function_parameters))
        except TypeError as error:
            raise ValueError(
                f"{name!r} must accept {expected_function_parameters} argument(s)."
            ) from error

def merge_registries(base_registry, custom_registry, registry_name):
    """Merge built-in and custom registries after validating their structure."""
    if not isinstance(base_registry, Mapping) or not isinstance(custom_registry, Mapping):
        raise ValueError(f"{registry_name} must be a dictionary.")
    return {**base_registry, **custom_registry}



def checking_file(chemin, err_color):

    path = Path(chemin).expanduser()

    if not path.exists():

        return False

    if not path.is_file():

        return False

    if path.suffix.lower() != ".db":

        return False

    return True


def skip(pointer, config, action):
    res = questionary.select("Return to the main menu?", choices=["Back to the main menu", f"Stay in {action}"], pointer=pointer, style=config).ask()
    if res == "Back to the main menu":
        clear_display_line()
        return True
    else:
        return False

def yes_no(question, pointer, config):
    rep = questionary.select(question, ["No", "Yes"], pointer=pointer, style=config).ask()
    return rep


def _quote_identifier(value):
    if not _identifier_is_valid(value):
        raise ValueError("Invalid database identifier.")
    return f'"{value}"'

def _database_details(path):
    stem = Path(path).stem
    parts = stem.split("_")
    if len(parts) < 3 or parts[0] != "data" or parts[2] not in BINANCE_TIMEFRAMES:
        raise ValueError("The database name must follow data_SYMBOL_TIMEFRAME.db.")
    return parts[1], parts[2]






 
    
         

    
def settings(pointer, logo_color, questions_color, answers_color, err_color, active_color, config, indications_color, heading_color):
    color_list = [
            "black",
            "red",
            "green",
            "yellow",
            "blue",
            "magenta",
            "cyan",
            "white",
            "brightblack",
            "brightred",
            "brightgreen",
            "brightyellow",
            "brightblue",
            "brightmagenta",
            "brightcyan",
            "brightwhite"
            ]

    display_title("⚙️ Settings", "fg:blue")    

    setting = questionary.select("What would you like to change?", choices=["Colors", "Pointer"], pointer=pointer, style=config).ask()

    if setting == "Pointer":
        pointer = questionary.select("Choose a pointer:", choices=["▶︎", "❯", "➜", "→"], pointer=pointer, style=config).ask()
    else:
        labels = {
            "Logo": "logo_color",
            "Questions": "questions_color",
            "Answers": "answers_color",
            "Errors": "err_color",
            "Active database": "active_color",
            "Indications": "indications_color",
            "Heading": "heading_color"
        }
        label = questionary.select("Choose an element:", choices=list(labels), pointer=pointer, style=config).ask()
        color = questionary.select("Choose a color:", choices=color_list, pointer=pointer, style=config).ask()
        color = f"fg:{color}"
        if labels[label] == "logo_color":
            logo_color = color
        elif labels[label] == "questions_color":
            questions_color = color
        elif labels[label] == "answers_color":
            answers_color = color
        elif labels[label] == "err_color":
            err_color = color
        elif labels[label] == "active_color":
            active_color = color
        elif labels[label] == "indications_color":
            indications_color = color
        else:
            heading_color = color

    return pointer, logo_color, questions_color, answers_color, err_color, active_color, indications_color, heading_color
















def window_selection(active_database: MarketLabDataBase, config, err_color, root_name, window_bool: bool, window_value):
    x = active_database.get_open_times()
    x = len(x)

    if window_bool is False:
        if window_value == "all":
            window = x
            return window, root_name
        else: 
            window = window_value
            return window, root_name

    else:
        while True:

            window = questionary.text("Window size (enter 'ALL' to choose a window size equal to the number of data):", style=config).ask()

            if window.upper() == "ALL":
                window = x
                break

            validation, err = validate_window(x, window)
            if validation is True:
                window = int(window)
                break

            else:
                questionary.print(f"{err}", style=err_color)

    if window > 1 or window != x:
        name = root_name + "_" + str(window)
    else:
        name = root_name

    return window, name

def redefine_name(active_database: MarketLabDataBase, name, config, err_color, pointer):
    og_name = name

    res = questionary.select(f"Do you want to rename {name}?", 
                        choices=[f"Rename {name}", f"Replace the actual {name}", f"Do not calculate {name}"], 
                        style=config,
                        pointer=pointer).ask()
    
    if res == f"Rename {name}":
        while True:
            name = questionary.text(f"Redefine {name} (actual: {name})", default=name, style=config).ask()
            if og_name == name:
                questionary.print(f"❌ You must choose another name (actual name: {name})", style=err_color)

            validation, err = validate_name(active_database=active_database, name=name, table="candles")

            if validation is False:
                questionary.print(f"{err}", style=err_color)
            else:
                break
        return True, False, name

    elif res == f"Replace the actual {name}":
        return False, True, name
    else:
        return None, None, None


# DATABASE

def data_base(pointer, logo, config, err_color, indic_dict, event_dict):

    rep = questionary.select("Would you like to create or open a database?", 
                             choices=["Create a database", "Open a database"], 
                             pointer=pointer, style=config).ask()

    if rep == "Open a database":

        while True:
            file = questionary.path("Database file (.db): ", default="marketlab_database_", style=config).ask()
            validation, err = validate_is_marketlab_database(file)
            if validation is False:
                questionary.print(f"{err}", style=err_color)
            elif validation is True:
                break


        selected_database = MarketLabDataBase(name=file)
        ressources_database = MarketLabRessources(indic_dict, event_dict)

        return selected_database, ressources_database

    if rep == "Create a database":

        while True :
            symbol = input("Symbol (e.g. BTC or BTCUSDT): ").strip().upper()

            if symbol == "":
                print(""*80, end="\r")
                print("")
                questionary.print("❌ Enter a symbol, for example BTC.", style=err_color)
                continue
            else:
                break
                
        
        while True :
            
            interval = questionary.autocomplete("Timeframe:", choices=BINANCE_TIMEFRAMES, style=config).ask()
            
            if interval in BINANCE_TIMEFRAMES :
                break

            else:
                print(""*80, end="\r")
                print("")
                questionary.print("❌ Select a timeframe from the list.", style=err_color)
            
        print(""*80, end="\r")
        print(""*80, end="\r")
        print(""*80, end="\r")

        if not re.fullmatch(r"[A-Z0-9]+", symbol):
            questionary.print("❌ The symbol may contain only letters and numbers.", style=err_color)
            return data_base(pointer, logo, config, err_color)
        if not symbol.endswith("USDT"):
            symbol += "USDT"

        name = "marketlab_database" + "_" + str(symbol) + "_" + str(interval)

        symbol = str(symbol)

        new_database = MarketLabDataBase(name=name)
        new_database.create_database(symbol=symbol, timeframe=interval)
        new_database.database_commit()

        ressources_database = MarketLabRessources(dictionary_indic=indic_dict, dictionary_event=event_dict)
        
        return new_database, ressources_database


# DOWNLOAD DATA

def select_start_date(active_database:MarketLabDataBase, config):

    while True:
        start = questionary.form(year=questionary.text("Year: ", style=config),
                                month=questionary.text("Month: ", style=config),
                                day=questionary.text("Day: ", style=config)).ask()

        if start["year"].upper() == "LAST":
            start_timestamp = active_database.get_last_timestamp() 
            return int(start_timestamp * 1000)

        else: 
            validation, err = validate_date(start)

            if validation is False:
                questionary.print(f"{err}")
            
            else:
                return int(err)

def select_end_date(start_date, config, err_color):

    while True:
        start = questionary.form(year=questionary.text("Year: ", style=config),
                                month=questionary.text("Month: ", style=config),
                                day=questionary.text("Day: ", style=config)).ask()

        if start["year"].upper() == "TODAY":
            end_timestamp = datetime.datetime.today().timestamp()
            return int(end_timestamp*1000)

        else: 
            validation, err = validate_date(start)

            if validation is False:
                questionary.print(f"{err}")
        
            elif err > start_date:
                start_date = start_date / 1000
                questionary.print(f"❌ You must choose a date after the {datetime.datetime.fromtimestamp(start_date)}", style=err_color)
            
            else:
                return int(err)

def download_data(active_database: MarketLabDataBase, history, config, pointer, indications_color, err_color):

    display_title("💾 Download Data")

    symbol = active_database.get_symbol()
    timeframe = active_database.get_timeframe()

    res = questionary.select(f"Do you want to download all the history of {symbol} {timeframe} ?", 
                             choices=["Select a precise date", "Download all the history"], 
                             style=config, pointer=pointer).ask()

    if res == "Select a precise date":
        questionary.print("Define a start date (enter 'LAST' for select the last date): ", style=indications_color)
        start_timestamp = select_start_date(active_database=active_database, 
                                            config=config)

        questionary.print("Select an end date (enter 'TODAY' for select the today date): ", style=indications_color)
        end_timestamp = select_end_date(start_date=start_timestamp, 
                                        config=config,
                                        err_color=err_color)

    else:
        start_timestamp = datetime.datetime(2017, 8, 17)
        start_timestamp = start_timestamp.timestamp() * 1000

        end_timestamp = datetime.datetime.today()
        end_timestamp = end_timestamp.timestamp() * 1000
        end_timestamp = int(end_timestamp)

    extraction_binance(active_database=active_database,
                        start_timestamp=start_timestamp, 
                        end_timestamp=end_timestamp)

    active_database.database_commit()
    
    questionary.print("Data downloaded.                          ", style=indications_color)
    
    history.append(f"{active_database.get_symbol()} {active_database.get_timeframe()} Downloaded ") 


# CALCULATE INDICATOR

def indicator_selection(indicator_list, err_color, config):
    while True : 
        name = questionary.autocomplete("Select an indicator: ", choices=indicator_list, style=config).ask()

        if name == "":
            print(""*80, end="\r")
            print("")
            questionary.print("❌ Select an indicator.", style=err_color)

        elif name in indicator_list:
            break

        else: 
            print(""*80, end="\r")
            print("")
            questionary.print("❌ This function does not exist. Select a function from the list", style=err_color)

    return name

def forced_parameter_selection(active_database:MarketLabDataBase, existing_parameters: list, forced_parameter):
    forced_options = []

    for i in range(len(existing_parameters)):
        if forced_parameter in existing_parameters[i]:
            forced_options.append(existing_parameters[i])

    if "open_time" in forced_options:
        forced_options.remove("open_time")

    if "close_time" in forced_options:
        forced_options.remove("close_time")

    return forced_options

def args_selection(args: list, args_prompt: list, args_verif: list, config, err_color):
    args_list = []
    for i in range(len(args)):
        while True:
            parameter = questionary.text(f"{args_prompt[i]}", style=config).ask()
            verification, err = args_verif[i](parameter)
            if verification is True:
                args_list.append(parameter)
                break
            else:
                questionary.print(f"{err}", style=err_color)

    return args_list

def indicator_parameters_genapp(active_database: MarketLabDataBase, nb_para, 
                                existing_parameters, prompt: list, 
                                config, err_color, fp, 
                                fp_index, indications_color, 
                                fp_h: list, h_list,
                                prompt_verif: list,
                                args: list,
                                args_prompt: list,
                                args_verif: list):

    parameters = []

    if nb_para > 0:
        display_parameters(existing_parameters, indications_color)

    for i in range(nb_para):
        while True:
            parameter = questionary.autocomplete(f"{prompt[i]}", choices=existing_parameters, style=config).ask()
            verification = prompt_verif[i](parameter, existing_parameters)
            if verification[0] is False:
                questionary.print(f"{verification[1]}", style=err_color)
            else:
                break
        parameters.append(parameter)


    if fp:
        for i in range(len(fp)):
            forced_options = forced_parameter_selection(active_database, existing_parameters, fp[i])
            if fp_h[i] is not None:
                if fp_h[i] in h_list:
                    parameter = active_database.get_data_where_col_equal_b("indicator_name", "indicators_metadata", "hash", fp_h[i])
    
                else:
                    questionary.print(f"❌ You must have {fp[i]} data in your MarketLab database")
                    return None

            elif not forced_options:
                questionary.print(f"❌ You must have {fp[i]} data in your MarketLab database")
                return None

            elif len(forced_options) == 1:
                parameter = forced_options[0]

            else:
                display_parameters(forced_options, indications_color)
                while True:
                    parameter = questionary.autocomplete(f"Choose a {fp[i]}", choices=forced_options, style=config).ask()
                    if parameters not in forced_options:
                        questionary.print(f"❌ Select a parameter from the list.")
                    else:
                        break
            parameters.insert(fp_index[i], parameter)

    if args:
        args_list = args_selection(args, args_prompt=args_prompt, args_verif=args_verif, config=config, err_color=err_color)
    else: 
        args_list = 0
    
    return parameters, args_list

def indicator_parameters_custom_indic(nb_parameters: int, 
                            recommended_para: list, 
                            prompt: list, 
                            existing_parameters: list,
                            prompt_verification, 
                            config, 
                            indications_color,
                            err_color) -> list: 

    parameters = []

    nb = nb_parameters           # nb of parameters 
    rp = recommended_para        # recommended paramters

    for i in range(nb):
        while True:
            parameter = questionary.text(f"{prompt[i]}", style=config).ask()

            verification = prompt_verification[i](parameter, parameter_list=existing_parameters)

            if verification[0] is True:
                parameters.append(parameter)
                break
            else:
                questionary.print(f"{verification[1]}", style=err_color)

    questionary.print(f"Selected parameters: {parameters}", style=indications_color)

    return parameters

def window_series(config, err_color):
    window_series = (None, None, None)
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


def name_series(active_database: MarketLabDataBase, root_name, window_series, err_color, config, pointer):

    names = defining_name_series(active_database=active_database,
                                root_name=root_name,
                                window_series=window_series)

    names_list  = [r[0] for r in names]
    validations = [r[1] for r in names]
    errs        = [r[2] for r in names]

    names_validation =[]

    for i in range(len(names_list)):
        if validations[i] is True:
            names_validation.append((names_list[i], validations[i]))
        else:
            questionary.print(f"{errs[i]}", style=err_color)
            rename, replace, name = redefine_name(active_database=active_database, name=names_list[i], config=config, err_color=err_color, pointer=pointer)

            if rename is True :
                names_validation.append((name, True))
            elif replace is True:
                try:
                    active_database.drop_column(name, "candles")
                    active_database.delete_values("indicators_metadata", names_list[i], "indicator_name")
                except sqlite3.OperationalError:
                    pass
                names_validation.append((name, True))

            else: 
                names_validation.append((None, False))
    return names_validation

def search_for_indic_hash(active_database: MarketLabDataBase, h, h_list, config, indications_color, name, pointer):
    if h in h_list:
        n = active_database.get_name_corres_to_indic_hash(h=h)
        questionary.print(f"{n} already uses the exact same parameters you choose.", style=indications_color)
        choices=[f"Replace {n}", f"Cancel {name} calculation", f"Calculate {name} anyway"]
        res = questionary.select(f"Do you want to replace {n} ?", choices=choices, pointer=pointer, style=config).ask()

        if res == choices[0]:
            return True, True, n
        elif res == choices[2]:
            return True, False, None
        else:
            return False, False, False

    else:
        return None, None, None

def append_parameters_to_name(parameters, root_name):
    for i in parameters:
        root_name += "_"+i
    return root_name

def calculate_indic(active_database: MarketLabDataBase, 
                    ressources: MarketLabRessources, 
                    history, pointer, config, err_color, indications_color):

    display_title("📈 Calculate indicators", style="fg:blue")

    symbol              = active_database.get_symbol()
    timeframe           = active_database.get_timeframe()
    conn                = active_database.conn
    existing_parameters = active_database.get_columns("candles")
    existing_parameters.remove("open_time")
    existing_parameters.remove("close_time")

    h_list         = active_database.get_data("indicators_metadata", "hash")

    indicator_list = ressources.get_indicator_list()


# INDICATOR SELECTION  ------------------

    display_parameters(indicator_list, color=indications_color)

    name = indicator_selection(indicator_list=indicator_list, 
                               err_color=err_color, 
                               config=config)
    name_copy = name

    function_type    = ressources.get_indicator_type(name)
    recommended_para = ressources.get_indicator_recommended_parameters(name)
    prompt           = ressources.get_indicator_prompt(name)
    verifications    = ressources.get_indicator_prompt_verification(name)
    nb_para          = ressources.get_indicator_nb_parameters(name)
    f                = ressources.get_indicator_function(name)
    fp               = ressources.get_indicator_forced_parameters(name)
    index_fp         = ressources.get_indicator_index_forced_parameter(name)
    fp_h             = ressources.get_indicator_hash_fp(name)

    window_bool = ressources.get_indicator_window_bool(name)
    window_value = ressources.get_indicator_window_value(name)
    if window_value == "all":
        window_value = active_database.count("candles", "open_time")

    indicator_args = ressources.get_indicator_args(name)
    indicator_args_prompt = ressources.get_indicator_args_prompt(name)
    indicator_args_verification = ressources.get_indicator_args_verification(name)
    indicator_return = ressources.get_indicator_return(name)

# PARAMETERS SELECTION  --------

    # GENERAL APP --------------
    if function_type == "general_app":
        parameters, args_list = indicator_parameters_genapp(nb_para=nb_para, 
                                       existing_parameters=existing_parameters, 
                                       config=config, 
                                       err_color=err_color,
                                       prompt=prompt, fp=fp,
                                       fp_index=index_fp, 
                                       indications_color=indications_color,
                                       fp_h=fp_h,
                                       h_list=h_list,
                                       active_database=active_database,
                                       prompt_verif=verifications,
                                       args=indicator_args,
                                       args_prompt=indicator_args_prompt,
                                       args_verif=indicator_args_verification)
        if parameters is None:
            return None

        if args_list == 0:
            args_list = None
    
    # CUSTOM -------------------
    elif function_type == "custom":
        parameters = indicator_parameters_custom_indic(nb_parameters=nb_para, 
                                             recommended_para=recommended_para, 
                                             prompt=prompt, 
                                             existing_parameters=existing_parameters,
                                             prompt_verification=verifications,
                                             config=config,
                                             indications_color=indications_color,
                                             err_color=err_color)


# NAME DEFINITION --------------
    root_name = name
    after_name = questionary.select("Do you want append selected parameters to the indicator name?", 
                                    choices=["Append selected parameters to the indicator name",
                                             "Do not append selected parameters to the indicator name"],
                                             style=config, pointer=pointer).ask()
    
    if after_name == "Append selected parameters to the indicator name":
        root_name = append_parameters_to_name(parameters, root_name)
    questionary.print(root_name, style=indications_color)

# ------------------------------

    if window_bool is False:
        if args_list is None or args_list == 0:
            values = general_application(active_database, root_name, f, window_value, parameters, indicator_return)
        else:
            values = general_application(active_database, root_name, f, window_value, parameters, indicator_return, args_list)
        return values

    res_serie = questionary.select("Do you want to compute a series of indicators with different window sizes?", ["Single indicator", "Series of indicators"], pointer=pointer, style=config).ask()

#   SINGLE INDICATOR -----------

    if res_serie == "Single indicator":

        # GENERAL APP

        if function_type == "general_app":

            window, root_name = window_selection(active_database=active_database, 
                                                 root_name=root_name, 
                                                 config=config, 
                                                 err_color=err_color, 
                                                 window_value=window_value, 
                                                 window_bool=window_bool)

            while True:
                validation, err = validate_name(active_database=active_database, name=root_name, table="candles")
                if validation is True:
                    break
                else:
                    questionary.print(f"{err}", style=err_color)
                    rename, replace, root_name = redefine_name(active_database=active_database, 
                                  name=root_name, 
                                  config=config, 
                                  err_color=err_color,
                                  pointer=pointer)

                    if replace is True:
                        active_database.drop_column(root_name, "candles")
                        active_database.delete_values("indicators_metadata", root_name, "indicator_name")
                        break

                    if rename is True:
                        break

                    if root_name is None:
                        return None

            data_for_h = active_database.build_data_for_hash(parameters, window, f, indicator_args)
            h = active_database.calculate_hash(data_for_h)
            hash_list = active_database.get_hash_indic()

            calculate, replace, n = search_for_indic_hash(active_database=active_database, 
                                                  h=h, 
                                                  h_list=hash_list,
                                                  config=config,
                                                  name=root_name,
                                                  indications_color=indications_color,
                                                  pointer=pointer)

            if calculate is False:
                return 
            
            elif replace is True:
                try:
                    active_database.drop_column(n, "candles")
                except sqlite3.OperationalError:
                    pass
                active_database.delete_values("indicators_metadata", n, value="indicator_name")

            if args_list is None or args_list == 0:
                values = general_application(active_database, root_name, f, window, parameters, indicator_return)
            else:
                values = general_application(active_database, root_name, f, window, parameters, indicator_return, args_list)
            return values
        
        # CUSTOM
        else: 
            root_name = validate_name(active_database, name=root_name, table="candles")
            if not root_name:
                return None

            data_for_h = active_database.build_data_for_hash(parameters, 0, f, args_list)
            h = active_database.calculate_hash(data_for_h)
            hash_list = active_database.get_data("indicators_metadata", "hash")

            calculate, remplace, n = search_for_indic_hash(active_database=active_database, 
                                                  h=h, 
                                                  h_list=hash_list,
                                                  config=config,
                                                  name=root_name,
                                                  pointer=pointer,
                                                  indications_color=indications_color)
            if calculate is False:
                return 
            elif remplace is True:
                try:
                    active_database.drop_column(n, "candles")
                except sqlite3.OperationalError:
                    pass
                active_database.delete_values("indicators_metadata", n, )

            if root_name is None:
                return None

            f(active_database.cursor, parameters, root_name)
        

# SERIES OF INDICATOR --------------------

    if res_serie == "Series of indicators":

        # GENERAL APP -----------------------

        if function_type == "general_app":

            series = window_series(err_color=err_color, config=config)

            name_series_ = name_series(active_database=active_database, 
                                        root_name=root_name, 
                                        window_series=series, 
                                        err_color=err_color, 
                                        config=config,
                                        pointer=pointer)

            if args_list:
                compute_series(active_database=active_database,
                            ressources=ressources,
                            name=name_copy,
                            name_series=name_series_,
                            window_series=series,
                            parameters=parameters,
                            indic_function=f,
                            index=None,
                            indicator_return=indicator_return,
                            args=args_list)
            else:
                compute_series(active_database=active_database,
                            ressources=ressources,
                            name=name_copy,
                            name_series=name_series_,
                            window_series=series,
                            parameters=parameters,
                            indic_function=f,
                            index=None,
                            indicator_return=indicator_return)                

        # CUSTOM ----------------------

        else:

            choices = recommended_para

            serie_on_parameter  = questionary.select("On which parameter do you what to apply the serie ?", 
                               choices=choices, 
                               pointer=pointer, 
                               style=config).ask()

            index_serie_on_para = choices.index(serie_on_parameter)
    
            series = window_series(err_color=err_color, config=config)

            print(f"{root_name}")

            compute_series(active_database=active_database,
                            ressources=ressources,
                            name=name_copy,
                            name_series=name_series_,
                            window_series=series,
                            parameters=parameters,
                            indic_function=f,
                            index=index_serie_on_para)

    conn.commit()
    history.append(f"Serie {root_name} {window_series} {parameters} Calculated on {symbol} {timeframe}")


# CALCULATE EVENT

def event_selection(event_list, err_color, config):
    while True : 
        name = questionary.autocomplete("Select an event: ", choices=event_list, style=config).ask()

        if name == "":
            print(""*80, end="\r")
            print("")
            questionary.print("❌ Select an event.", style=err_color)

        elif name in event_list:
            break

        else: 
            print(""*80, end="\r")
            print("")
            questionary.print("❌ This event does not exist. Select an event from the list", style=err_color)

    return name

def event_parameters_genapp(nb_para: int, existing_parameters: list, config, err_color, prompts, verifications):

    parameters = []

    for i in range(nb_para):
        while True:
            parameter = questionary.autocomplete(f"{prompts[i]}", choices=existing_parameters, style=config).ask()
            validation, err = verifications[i](parameter, existing_parameters)
            if validation is True:
                break
            else:
                questionary.print(err, style=err_color)

        parameters.append(parameter)

    return parameters

def event_paramters_custom(prompt: list, prompt_verification:list, nb_para: int, config, existing_para: list):
    parameters = []
    for i in range(nb_para):
        while True:
            parameter = questionary.text(f"{prompt[i]}", style=config).ask()
            if prompt_verification[i](parameter, existing_para) is True:
                parameters.append(parameter)
                break

def event_arg(args, args_verification, args_prompt, config, err_color):
    args_list = []

    for i in range(len(args)):
        while True:
            arg = questionary.text(args_prompt[i], style=config).ask()
            validation, err = args_verification[i](arg)
            if validation is True:
                break
            else:
                questionary.print(err, style=err_color)
        args_list.append(arg)

    return args_list

def search_for_event_hash(active_database: MarketLabDataBase, h, h_list, config, indications_color, name, pointer):
    if h in h_list:
        n = active_database.get_name_corres_to_event_hash(h=h)
        questionary.print(f"{n} already uses the exact same parameters you choose.", style=indications_color)
        choices=[f"Replace {n}", f"Cancel {name} calculation", f"Calculate {name} anyway"]
        res = questionary.select(f"Do you want to replace {n} ?", choices=choices, pointer=pointer, style=config).ask()

        if res == choices[0]:
            return True, True, n
        elif res == choices[2]:
            return True, False, None
        else:
            return False, False, False

    else:
        return None, None, None

def calculate_event(active_database: MarketLabDataBase, 
                    ressources: MarketLabRessources, 
                    err_color, config, indications_color,
                    pointer):

    display_title("🎉 Calculate Events", style="fg:blue")

    cursor              = active_database.cursor
    existing_parameters = active_database.get_columns("candles")
    existing_parameters.remove("open_time")
    event_list = ressources.get_event_list()

    
# EVENT SELECTION

    display_parameters(event_list, indications_color)
    root_name = event_selection(event_list=event_list, err_color=err_color, config=config)

    function_type       = ressources.get_event_type(root_name)
    nb_parameters       = ressources.get_event_nb_parameters(root_name)
    event_prompt        = ressources.get_event_prompt(root_name)
    prompt_verification = ressources.get_event_prompt_verification(root_name)
    f                   = ressources.get_event_function(root_name)
    fp = ressources.get_event_forced_parameters(root_name)
    fp_index = ressources.get_event_index_forced_parameter(root_name)
    window_bool = ressources.get_event_window_bool(root_name)
    window_val = ressources.get_event_window_value(root_name)

    args = ressources.get_event_args(root_name)
    args_prompt = ressources.get_event_args_prompt(root_name)
    args_verifications = ressources.get_event_args_verif(root_name)
    event_return = ressources.get_event_return(root_name)

# CUSTOM EVENTS

    if function_type == "custom":

        parameters = []
        for i in range(nb_parameters):
            while True:
                parameter = questionary.text(f"{event_prompt[i]}", style=config).ask()

                if prompt_verification[i](parameter, parameter_list=existing_parameters) is True:
                    parameters.append(parameter)
                    break


        after_name = questionary.select("Do you want append selected parameters to the indicator name?", 
                                        choices=["Append selected parameters to the indicator name",
                                                "Do not append selected parameters to the indicator name"],
                                                style=config).ask()
        if after_name == "Append selected parameters to the indicator name":
            for i in range(len(parameters)):
                root_name += "_"+str(parameters[i])

        validation, root_name = redefine_name(active_database=active_database, 
                        name=root_name, 
                        config=config, 
                        err_color=err_color)

        questionary.print(f"Event name: {root_name}")

        
        if root_name:
            para_dict = js.dumps(parameters)
            data_for_h =  para_dict | {"f" : f.__name__}
            h = active_database.calculate_hash(data_for_h)
            hash_list = active_database.get_data("events_metadata", "hash")

            calculate, remplace, n = search_for_indic_hash(active_database=active_database, 
                                                  h=h, 
                                                  h_list=hash_list,
                                                  type="event",
                                                  name=root_name)

            if calculate is False:
                return 
            elif remplace is True:
                try:
                    active_database.drop_column(n, "candles")
                except sqlite3.OperationalError:
                    pass
                active_database.delete_values("event_metadata", n, value="indicator_name")

            f(cursor, parameters, root_name)
            cursor.connection.commit()

            questionary.print("Event calculated.")
        else: 
            return


# GENERAL APPLICATION
    
    elif function_type == "general_app":

    # PARAMETERS SELECTION
        display_parameters(existing_parameters, color=indications_color)

        parameters = event_parameters_genapp(nb_para=nb_parameters, 
                                             existing_parameters=existing_parameters, 
                                             config=config, 
                                             err_color=err_color,
                                             prompts=event_prompt,
                                             verifications=prompt_verification)

        questionary.print(f"Selected parameters: {parameters}", style="fg:lightblue")
        
        # ARGS
        if args:
            args_list = event_arg(args, args_verifications, args_prompt, config, err_color)

    # NAME
        after_name = questionary.select("Do you want append selected parameters to the indicator name?", 
                                        choices=["Append selected parameters to the indicator name",
                                                "Do not append selected parameters to the indicator name"],
                                                style=config).ask()
        if after_name == "Append selected parameters to the indicator name":
            for i in range(len(parameters)):
                root_name += "_"+str(parameters[i])

# WINDOW SELECTION

        
        window, root_name = window_selection(active_database=active_database, 
                                             config=config, 
                                             err_color=err_color, 
                                             root_name=root_name, 
                                             window_bool=window_bool, 
                                             window_value=window_val)

        validation, err = validate_name(active_database=active_database, name=root_name, table="status")

        if validation is False:
            questionary.print(f"{err}", style=err_color)
            validation, root_name = redefine_name(active_database=active_database, 
                            name=root_name, 
                            config=config, 
                            err_color=err_color)
        if root_name:
            data_for_h = active_database.build_data_for_hash(parameters, window, f, args_list)
            h = active_database.calculate_hash(data_for_h)
            hash_list = active_database.get_data("events_metadata", "hash")



            calculate, remplace, n = search_for_indic_hash(active_database=active_database, 
                                                  h=h, 
                                                  h_list=hash_list,
                                                  name=root_name,
                                                  config=config, 
                                                  indications_color=indications_color, 
                                                  pointer=pointer)

            if calculate is False:
                return 
            elif remplace is True:
                try:
                    active_database.drop_column(n, "candles")
                except sqlite3.OperationalError:
                    pass
                active_database.delete_values("event_metadata", n, value="event_name")

            ganeral_event_application(active_database=active_database, 
                                      name=root_name, 
                                      f=f, 
                                      window=window, 
                                      parameters=parameters,
                                      args=args_list,
                                      event_return=event_return)
            
            questionary.print(f"{root_name} calculated.", style=indications_color)

        else:
            return


# CALCULATE STATISTICS

def number_of_quantiles_interval(nb_of_candles, config, err_color):

    while True:
        x_axis = int(questionary.text("Number of quantile intervals: ", style=config).ask())
        validation, err = validate_quantile(x=nb_of_candles, w=x_axis)

        if validation is True:
            break
        else:
            questionary.print(f"{err}", style=err_color)

    return x_axis

def select_parameter(existing_para, config, err_color, index):
    while True:
        if index == 1:
            parameter = questionary.autocomplete("Select a first parameter: ", choices=existing_para, style=config).ask()
        if index == 2:
            parameter = questionary.autocomplete("Select a first parameter: ", choices=existing_para, style=config).ask()
        if parameter not in existing_para:
            questionary.print("❌ Select a parameter from the list.", style=err_color)      
        else:
            break
    
    return parameter

def select_status(existing_status, config, err_color):
    while True:
        status = questionary.autocomplete("Select a status:", choices=existing_status, style=config).ask()
        if status not in existing_status:
            questionary.print("❌ Select a status from the list.", style=err_color)
        else:   
            break
    return status
    
def calculate_stats(active_database: MarketLabDataBase, pointer, config, indications_color, err_color):

    display_title("📊 Calculate Statistics", style="fg:blue")

    existing_parameters = active_database.get_columns("candles")
    existing_parameters = existing_parameters.remove("open_time")

    existing_status = active_database.get_columns("status")
    existing_status = existing_status.remove("open_time")

    nb_of_candles = len(active_database.get_open_times())

    rep = questionary.select("Choose a chart type: ", choices=["Classic chart", "Heat map"], pointer=pointer, style=config).ask()

    if not existing_status:
        questionary.print("❌ Create an event before calculating statistics.", style="fg:red")
        return

    
    if rep == "classic_chart":
        x_axis = number_of_quantiles_interval(nb_of_candles, config, err_color)
        display_parameters(existing_parameters, color=indications_color)
        parameter = select_parameter(existing_parameters, config, err_color)

        display_parameters(existing_status, color=indications_color)
        status = select_status(existing_status)

        stat_onevar(active_database=active_database, 
                    status=status, 
                    data=parameter, 
                    inter=x_axis)
        return 
    
    else:
        x_axis = number_of_quantiles_interval(nb_of_candles, config, err_color)
        y_axis = number_of_quantiles_interval(nb_of_candles, config, err_color)  

        display_parameters(existing_parameters, color=indications_color)
        parameter_1 = select_parameter(existing_parameters, config, err_color, 1)
        parameter_2 = select_parameter(existing_parameters, config, err_color, 2)

        display_parameters(existing_status, color=indications_color)
        status = select_status(existing_status)

        stat_twovar(active_database=active_database, 
                    status=status, 
                    data_1=parameter_1, 
                    data_2=parameter_2, 
                    inter_1=x_axis, 
                    inter_2=y_axis)
        return 


# PLOT

def select_indicator(calculated_indicator, config, err_color, pointer, indications_color) -> list:
    values = []
    while True:
        choice = questionary.autocomplete("Select an indicator to plot:", 
                                          choices=calculated_indicator, style=config
                                          ).ask()
        if not choice in calculated_indicator:
            questionary.print("❌ Select an indicator from the list.", 
                              style=err_color)
        else:
            values.append(choice)
            rep = questionary.select("Do you want to plot another indicator?", 
                                     ["Plot another indicator", "No"],
                                     pointer=pointer, style=config).ask()
            if rep == "No":
                questionary.print(f"Indicators to plot: {values}", style=indications_color)
                break
    return values

def select_status(existing_status, config, err_color):
    while True:
        status = questionary.autocomplete("Select a status: ", choices=existing_status, style=config).ask()
        
        if status not in existing_status:
            questionary.print("❌ Select a status from the list.", style=err_color)
        else:
            break
    return status

def plot_indic(active_database: MarketLabDataBase, err_color, pointer, config, indications_color):

    display_title("✏️  Plot", style="fg:blue")

    existing_values = active_database.get_columns("candles")
    existing_status = active_database.get_columns("status")
    existing_status.remove("open_time")


    
    display_parameters(existing_values, color=indications_color)

    values = select_indicator(calculated_indicator=existing_values, 
                              config=config, 
                              err_color=err_color, 
                              pointer=pointer, 
                              indications_color=indications_color)

   
    rep = questionary.select("Do you want to plot a status?", choices=["Plot a status", "No"], pointer=pointer, style=config).ask()

    if rep == "Plot a status":
        display_parameters(existing_status, color=indications_color)

        if not existing_status:
            questionary.print("No status is available yet.", style=err_color)
            status = None
        else:
            status = select_status(existing_status, config, err_color)

    else:
        status = None

    questionary.print("Plotting… (close the graph window to continue)", style=indications_color)

    plot(active_database=active_database, values=values, status=status)


# SETTING

# THEME
def theme(pointer, logo_color, questions_color, answers_color, err_color, active_color, config, indications_color, heading_color):
    color_list = [
            "black",
            "red",
            "green",
            "yellow",
            "blue",
            "magenta",
            "cyan",
            "white",
            "brightblack",
            "brightred",
            "brightgreen",
            "brightyellow",
            "brightblue",
            "brightmagenta",
            "brightcyan",
            "brightwhite"
            ]
    
    print(""*80, end="\r")
    print("⚙️ Settings")
    print("")

    setting = questionary.select("What would you like to change?", choices=["Colors", "Pointer"], pointer=pointer, style=config).ask()

    if setting == "Pointer":
        pointer = questionary.select("Choose a pointer:", choices=["▶︎", "❯", "➜", "→"], pointer=pointer, style=config).ask()
    else:
        labels = {
            "Logo": "logo_color",
            "Questions": "questions_color",
            "Answers": "answers_color",
            "Errors": "err_color",
            "Active database": "active_color",
            "Indications": "indications_color",
            "Heading": "heading_color"
        }
        label = questionary.select("Choose an element:", choices=list(labels), pointer=pointer, style=config).ask()
        color = questionary.select("Choose a color:", choices=color_list, pointer=pointer, style=config).ask()
        color = f"fg:{color}"
        if labels[label] == "logo_color":
            logo_color = color
        elif labels[label] == "questions_color":
            questions_color = color
        elif labels[label] == "answers_color":
            answers_color = color
        elif labels[label] == "err_color":
            err_color = color
        elif labels[label] == "active_color":
            active_color = color
        elif labels[label] == "indications_color":
            indications_color = color
        else:
            heading_color = color

    return pointer, logo_color, questions_color, answers_color, err_color, active_color, indications_color, heading_color

# DELETE COLUMN
def delete_col(active_database: MarketLabDataBase, history, pointer, config, err_color, indications_color):

    display_title("🗑️  Delete a Column", "fg:blue")

    symbol = active_database.get_symbol()
    timeframe = active_database.get_timeframe()

    target = questionary.select("What would you like to delete?", ["An indicator", "A status"], pointer=pointer, style=config).ask()

    if target == "An indicator":
        existing_parameters = active_database.get_columns("candles")
        existing_parameters.remove("open_time")
        existing_parameters.remove("close_time")
        if not existing_parameters:
            questionary.print("No indicator can be deleted.", style="fg:yellow")
            return history

        while True:
            display_parameters(existing_parameters, indications_color)
            name = questionary.autocomplete("Select an indicator:", choices=existing_parameters, style=config).ask()

            if name not in existing_parameters:
                questionary.print("❌ Select a indicator from the list.", style=err_color)
            else:
                break

            
        rep = yes_no(f'Permanently delete "{name}"?', pointer, config)

        if rep == "Yes":
            try:
                active_database.drop_column(name, "candles")
            except sqlite3.OperationalError:
                pass
            active_database.delete_values("indicators_metadata", name, "indicator_name")
            history.append(f"{name} deleted in {symbol} {timeframe}.")


    if target == "A status":
        existing_parameters = active_database.get_columns("status")
        existing_parameters.remove("open_time")
        if not existing_parameters:
            questionary.print("No status can be deleted.", style="fg:yellow")
            return history

        while True:

            display_parameters(existing_parameters, indications_color)
            name = questionary.autocomplete("Select a status:", choices=existing_parameters, style=config).ask()

            if name not in existing_parameters:
                questionary.print("❌ Select a status from the list.", style=err_color)
            else:
                break

        if name in existing_parameters:
            rep = yes_no(f'Permanently delete "{name}"?', pointer, config)

            if rep == "Yes":
                try:
                    active_database.drop_column(name, "status")
                except sqlite3.OperationalError:
                    pass
                active_database.delete_values("events_metadata", name, "event_name")
                history.append(f"{name} deleted in {symbol} {timeframe}.")
    return history


# MANAGE CUSTOM INDIC

def load_custom_indicators_and_events(active_database: MarketLabDataBase, 
                                      err_color, 
                                      file,
                                      root_indic_dict, 
                                      dict_indic_name,
                                      root_event_dict,
                                      dict_event_name,
                                      config):
    model = {"name" : str,
             "nb" : int,
             "f" : function,
             "t" : str,
             "w" : tuple,
             "return" : str}

    while True:
        validation, err = validate_custom_file(file)
        if validation is False:
            questionary.print(f"{err}", style=err_color)
        else:
            file, CUSTOM_FILE = validation, err
            break

    CUSTOM_FILE = Path(__file__).resolve().parent / file

    spec = spec_from_file_location(file, CUSTOM_FILE)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)

# IMPORT INDICATORS
    while True:
        validation, err = validate_custom_dict_name(dict_name=dict_indic_name)
        if validation is True:
            break
        else:
            questionary.print(f"{err}")
            choices = ["Try to import indicators with another dictionary name", "Cancel indicators importation and try events"]
            res = questionary.select("Cancel the custom indicators importation and try to import custom events?", choices=choices, style=config).ask()

            if res == choices[0]:
                dict_indic_name = questionary.text("Choose another dictionary name and try to import custom indicators.", style=config).ask()
            else:
                break

    custom_indic_dict = import_custom_indic(custom_file=file, indicator_dict=dict_indic_name)

    if validation is True:
        validation, err_1, err_2 = validate_custom_dict_form(custom_indic_dict, model)

        if validation is True:
            new_indic_dict = custom_indic_dict
        else: 
            for i in err_1:
                questionary.print(f"{i}", style=err_color)
            for i in err_2:
                questionary.print(f"{i}", style=err_color)
            new_indic_dict = root_indic_dict

    else:
        new_indic_dict = None

# IMPORT EVENTS
    while True:
        validation, err = validate_custom_dict_name(dict_name=dict_indic_name)
        if validation is True:
            break
        else:
            questionary.print(f"{err}")
            choices = ["Try to import events with another dictionary name", "Cancel events importation"]
            res = questionary.select("Cancel the custom events importation?", choices=choices, style=config).ask()

            if res == choices[0]:
                while True:
                    dict_indic_name = questionary.text("Choose another dictionary name and try to import custom indicators.", style=config).ask()
                    validation, err = validate_name(active_database=active_database)
                    if validation is True:
                        break
                    else:
                        questionary.print(f"{err}", style=err_color)
            else:
                break

    custom_event_dict = import_custom_indic(custom_file=file, indicator_dict=dict_indic_name)

    if validation is True:
        validation, err_1, err_2 = validate_custom_dict_form(custom_indic_dict, model)

        if validation is True:
            new_event_dict = custom_event_dict
        else: 
            for i in err_1:
                questionary.print(f"{i}", style=err_color)
            for i in err_2:
                questionary.print(f"{i}", style=err_color)
            new_event_dict = root_event_dict
    else:
        new_event_dict = None

    if new_event_dict is None and new_indic_dict is None:
        return None

    return new_indic_dict, new_event_dict


def manage_custom_indicators_and_events(active_database: MarketLabDataBase, 
                                        ressources: MarketLabRessources,
                                        pointer, err_color, 
                                        custom_indicator_dict, 
                                        custom_event_dict, 
                                        config, indications_color):

    root_indic_dict = ressources.dictionary_indic
    root_event_dict = ressources.dictionary_event
    
    rep = questionary.select("Actions : ", ["Create custom_indicators.py", 
                                            "List available custom indicators and events",
                                            "Register custom module",
                                            "Reload custom indicators",
                                            "Back to main menu"], pointer=pointer, style=config).ask()

    if rep == "Create custom_indicators.py":
        while True:
            file_name = questionary.text("Choose a name for your custom indicators and events file: ", default="marketlab_custom_indicators_event").ask()
            validation, err = validate_identifier(file_name)
            if validation is True:
                break
            else:
                questionary.print(f"{err}", style=err_color)

        validation, info = create_custom_indicators_file(file_name=file_name)
        questionary.print(f"{info}", style=indications_color)
        return None

    if rep == "List available custom indicators and events":
        indicators_list = list(custom_indicator_dict.keys())
        event_list = list(custom_event_dict.keys())

        questionary.print(f"Indicators dictionary: {indicators_list}", style="fg:lightblue")
        questionary.print(f"Events dictionary: {event_list}", style="fg:lightblue")

    if rep == "Reload custom indicators":
        while True:
            file = questionary.path("Database file (.db): ", default="marketlab_database_", style=config).ask()
            validation, err = validate_custom_file(file)
            if validation is True:
                break
            else:
                questionary.print(f"{err}", style=err_color)

        registries = load_custom_indicators_and_events(active_database=active_database,
                                                       file=file, 
                                                       root_indic_dict=root_indic_dict,
                                                       root_event_dict=root_event_dict,
                                                       dict_indic_name="indicator_dict",
                                                       dict_event_name="event_dict")
        if registries is None:
            return None
        custom_indicator_dict, custom_event_dict = registries
        if custom_indicator_dict is not None:
            questionary.print(f"{len(custom_indicator_dict)} custom indicator(s) loaded.", style=indications_color)
        else:
            questionary.print("No indicators have been loaded")
        if custom_event_dict is not None:
            questionary.print(f"{len(custom_event_dict)} custom event(s) loaded.", style=indications_color)
        else:
            questionary.print("No events have been loaded.", style=indications_color)

        res = questionary.select("", ["Ok"], pointer=pointer, style=config).ask()

        return custom_indicator_dict, custom_event_dict

    if rep == "Register custom module":
        while True:
            file = questionary.path("Module file (.py): ", default=str(CUSTOM_FILE.name), style=config).ask()
            validation, err = validate_custom_file(file)
            if validation is True:
                break
            else:
                questionary.print(f"{err}", style=err_color)

        indic_name = questionary.text("Indicators dict name (leave empty to skip): ", default="indicator_dict", style=config).ask()
        event_name = questionary.text("Events dict name (leave empty to skip): ", default="event_dict", style=config).ask()

        if indic_name == "":
            indic_name = None
        if event_name == "":
            event_name = None

        ok, msg = register_custom_module(active_database, file, indicators_dict_name=indic_name, events_dict_name=event_name)
        if not ok:
            questionary.print(f"Registration failed: {msg}", style=err_color)
            retry = questionary.confirm("Try again?").ask()
            if retry:
                return None
            else:
                return None

        # Import the dicts into runtime
        if indic_name:
            custom_indicator_dict = import_custom_indic(file, indic_name)
        if event_name:
            custom_event_dict = import_custom_indic(file, event_name)

        questionary.print("Module registered and synced.", style="fg:green")
        return custom_indicator_dict, custom_event_dict

    return None
# TAKE LOOK 

def take_look(active_database: MarketLabDataBase, ressources: MarketLabRessources,config, indications_color, pointer, err_color):
    display_title("👀 Inspect Data", "fg:blue")

    cursor = active_database.cursor
    indicator_dict = ressources.get_indicator_list()

    look = questionary.select("What would you like to inspect?", ["Indicators", "Status", "Available indicators functions", "Available events functions"], pointer=pointer, style=config).ask()
    
    if look == "Indicators":
        existing_para = active_database.get_columns("candles")
        display_parameters(existing_para, indications_color)

        while True:
            copy = questionary.autocomplete("Indicators:", choices=existing_para, style=config).ask()
            validation, err = validate_parameter(existing_para, copy, None)
            if validation is True:
                break
            else:
                questionary.print(f"{err}", style=err_color)

        nb = active_database.count_disctinc("candles", copy)    

        rows = active_database.get_data("candles", copy)
        last_values = rows[-12:]

        start_time = active_database.get_first_timestamp("candles", copy)
        end_time = active_database.get_last_calculated_timestamp("candles", copy)     

        h = active_database.get_data_where_col_equal_b("hash", "indicators_metadata", "indicator_name", copy)

        start_timestamp = start_time/1000
        end_timestamp = end_time/1000

        start_date = datetime.datetime.fromtimestamp(start_timestamp)
        end_date = datetime.datetime.fromtimestamp(end_timestamp)

        questionary.print(f"Calculated over {nb} candles", style=indications_color)
        questionary.print(f"From the {start_date} "\
                          f"to the {end_date}.")
        questionary.print("Last values:", style=indications_color)

        display_parameters(last_values, indications_color)

        questionary.print(f"Hash: {h}", style=indications_color)

    if look == "Available indicators functions":

        function_list = ressources.get_indicator_list()
        display_parameters(function_list, indications_color)
        while True:
            copy = questionary.autocomplete("Select an indicator function:", choices=function_list, pointer=pointer, style=config).ask()
            validation, err = validate_parameter(function_list, copy, name="a indicator function")
            if validation is False:
                questionary.print(f"{err}", style=err_color)
            else: 
                break

        f = ressources.get_indicator_function(copy).__name__
        nb = ressources.get_indicator_nb_parameters(copy)
        r = ressources.get_event_recommended_parameters(copy)
        prompt = ressources.get_indicator_prompt(copy)

        questionary.print(f"Function: {f}", style=indications_color)
        questionary.print(f"Number of parameters: {nb}", style=indications_color)
        questionary.print(f"Recommended papameters: {r}", style=indications_color)
        questionary.print(f"Prompt: {prompt}", style=indications_color)

    if look == "Available events functions":

        function_list = ressources.get_event_dict().keys()
        display_parameters(function_list, indications_color)
        while True:
            copy = questionary.autocomplete("Select an event function: ", choices=function_list, pointer=pointer, style=config).ask()
            validation, err = validate_parameter(function_list, copy, name="an event function")
            if validation is False:
                questionary.print(f"{err}", style=err_color)
            else: 
                break

        f = ressources.get_indicator_function(copy).__name__
        nb = ressources.get_indicator_nb_parameters(copy)
        r = ressources.get_event_recommended_parameters(copy)
        prompt = ressources.get_indicator_prompt(copy)

        questionary.print(f"Function: {f}", style=indications_color)
        questionary.print(f"Number of parameters: {nb}", style=indications_color)
        questionary.print(f"Recommended papameters: {r}", style=indications_color)
        questionary.print(f"Prompt: {prompt}", style=indications_color)

    if look == "Status":

        status_dict = active_database.get_columns("status")#.remove("open_time")
        status_dict.remove("open_time")

        copy = questionary.select("Status:", choices=status_dict, pointer=pointer, style=config).ask()
        nb = active_database.count_disctinc("status", copy)
        
        rows = active_database.get_data("status", copy)
        
        last_values = rows[-8:]

        start_time = active_database.get_first_timestamp("status", copy)
        end_time = active_database.get_last_timestamp()     

        start_timestamp = start_time/1000
        end_timestamp = end_time/1000

        start_date = datetime.fromtimestamp(start_timestamp)
        end_date = datetime.fromtimestamp(end_timestamp)
        
        questionary.print(f"Calculated over {nb} candles", style=indications_color)
        questionary.print("Last values:", style=indications_color)
        
    return None


# HISTORY 

def action_history(history, heading_color="fg:cyan"):

    display_heading("📖 History", style=heading_color)

    if len(history) == 0:
        print("The action history is empty.")

    else:
        for i in range(len(history)):
            print(history[i])



