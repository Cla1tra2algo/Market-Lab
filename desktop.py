import math_formula as mf
import event as ev
import data_extraction_service as de
from datetime import *
import questionary 
from commands import *
from questionary import *

from indicators_service import *

from validation_of_user_entries import *



active_database = None


def main():
    global active_database
    global pointer
    global logo
    global copy
    global logo_color
    global questions_color
    global answers_color
    global err_color
    global active_file
    global indications_color
    global heading_color
    global style
    global base_indicator_dict
    global custom_indicator_dict
    global indicator_dict
    global base_event_dict
    global custom_event_dict
    global event_dict
    global INDICATOR_LIST
    global values_list
    global history
    global ressources

    start = datetime.datetime(2017, 8, 17)             # limites temporelles de l'exctraction des donnés 
    timestamp = int(start.timestamp() * 1000)
    pointer = "▶︎"
    logo = """ 
        ╔═╦╦╗╔═╗╦═╗╦╔═╔═╗╔╦╦═══════════╗ 
        ║ ║║║╠═╣╠╦╝╠╩╗║╣  ║  ╦  ╔═╗╔╗  ║   
        ║ ╩ ╩╩ ╩╩╚═╩ ╩╚═╝ ╩  ║  ╠═╣╠╩╗ ║ 
        ╚════════════════════╩═╝╩ ╩╚═╩═╝ 
    """

    copy = None

    logo_color = "fg:pink"
    questions_color = "fg:blue"
    answers_color = "fg:orange"
    err_color = "fg:red"
    active_file = "fg:yellow"
    indications_color = "fg:green"
    heading_color = "fg:cyan"

    style = questionary.Style([("question", questions_color), ("answer", answers_color)])

    base_indicator_dict = mf.INDICATOR_DICT
    custom_indicator_dict = {}
    indicator_dict = dict(base_indicator_dict)

    base_event_dict = ev.base_event_dict
    custom_event_dict = {}
    event_dict = dict(base_event_dict)

    INDICATOR_LIST = list(indicator_dict.keys())
    values_list = []
    questionary.print(logo, style=logo_color)
    print("")

    active_database, ressources = data_base(pointer, logo, config=style, err_color=err_color, indic_dict=base_indicator_dict, event_dict=base_event_dict)
    active_database.database_commit()

    ressources.add_multiple_indicators(mf.INDICATOR_DICT, {})
    try:
        custom_indicator_dict, custom_event_dict = load_registered_custom_modules(active_database, ressources)
        indicator_dict = ressources.dictionary_indic
        event_dict = ressources.dictionary_event
    except ValueError as error:
        questionary.print(f"⚠️ {error}", style=err_color)

    history = []

    def run_safely(action, *args, **kwargs):
        return action(*args, **kwargs)

    while True:
        command = questionary.select("Actions : ", 
                                    choices = [
                                    "💾 Download Data",
                                    "🔄 Update Data",
                                    "📈 Calculate Indicators",
                                    "📊 Calculate Statistics",
                                    "🎉 Calculate Events",
                                    "✏️  Plot",
                                    "📘 History",
                                    "⚙️  Settings",
                                    "👀 Take a Look",
                                    "🚪 Exit"], pointer=pointer, style=style).ask()

        print(""*80, end="\r")

        if command == "💾 Download Data":
            while True:
                run_safely(download_data, active_database, history, config=style, pointer=pointer, err_color=err_color, indications_color=indications_color)
                res = skip(pointer, config=style, action="💾 Download Data")
                turn_page(active_database, logo, logo_color, active_color=active_file)
                if res is True:
                    break

        if command == "🔄 Update Data":
            choice = questionary.select("Update mode:", choices=["Complete update", "Cancel"], pointer=pointer, style=style).ask()
            if choice == "Cancel":
                continue
            if choice == "Complete update":
                update_data(active_database, ressources)
                questionary.print("Update finished.", style=indications_color)

        if command == "📈 Calculate Indicators":
            while True:
                run_safely(calculate_indic, 
                                ressources=ressources,
                                active_database=active_database,
                                history=history,
                                pointer=pointer,
                                err_color=err_color, 
                                config=style, 
                                indications_color=indications_color)
                
                res = skip(pointer, config=style, action="📈 Calculate Indicators")
                turn_page(active_database, logo, logo_color, active_color=active_file)
                if res is True:
                    break
            
        if command == "📊 Calculate Statistics":
            run_safely(calculate_stats, active_database, pointer, config=style, indications_color=indications_color, err_color=err_color)

        if command == "🎉 Calculate Events":
            while True :
                run_safely(calculate_event, 
                           active_database=active_database, 
                           ressources=ressources, 
                           err_color=err_color, 
                           config=style, 
                           indications_color=indications_color,
                           pointer=pointer)

                res = skip(pointer, config=style, action="🎉 Calculate Events")
                turn_page(active_database, logo, logo_color, active_color=active_file)
                if res:
                    break
            
        if command == "✏️  Plot":
            while True :
                run_safely(plot_indic, active_database, err_color=err_color, pointer=pointer, config=style, indications_color=indications_color)
                res = skip(pointer, config=style, action="✏️  Plot")
                turn_page(active_database, logo, logo_color, active_color=active_file)
                if res is True:
                    break
            
        if command == "📘 History":
            while True:
                action_history(history, heading_color=heading_color)
                res = skip(pointer, config=style, action="📘 History")
                turn_page(active_database, logo, logo_color, active_color=active_file)
                if res is True:
                    break

        if command == "⚙️  Settings":
            while True:
                res = questionary.select("Actions: ", ["🧩 Manage Custom Indicators and Events", "🗑️  Delete a Column", "🎨 Theme", "📁 Open or Create a Database"], pointer=pointer, style=style).ask()

                if res == "🎨 Theme":
                    while True:
                        pointer, logo_color, questions_color, answers_color, err_color, active_file, indications_color, heading_color = theme(
                            pointer,
                            logo_color,
                            questions_color,
                            answers_color,
                            err_color,
                            active_file,
                            config=style,
                            indications_color=indications_color,
                            heading_color=heading_color
                        )
                        style = questionary.Style([
                            ("question", questions_color),
                            ("answer", answers_color),
                        ])
                        res = skip(pointer, style, "🎨 Theme")
                        turn_page(active_database, logo, logo_color, active_color=active_file)

                        if res:
                            break

                if res == "🧩 Manage Custom Indicators and Events":
                    while True:
                        custom_registries = run_safely(
                        manage_custom_indicators_and_events,
                        active_database=active_database,
                        ressources=ressources,
                        pointer=pointer,
                        err_color=err_color,
                        custom_indicator_dict=custom_indicator_dict,
                        custom_event_dict=custom_event_dict,
                        config=style,
                        indications_color=indications_color
                        )
                        if custom_registries is not None:
                            loaded_indicators, loaded_events = custom_registries
                            custom_indicator_dict = {**custom_indicator_dict, **loaded_indicators}
                            custom_event_dict = {**custom_event_dict, **loaded_events}
                            merged_indicators = run_safely(
                                merge_registries,
                                base_indicator_dict,
                                custom_indicator_dict,
                                "indicator_dict",
                            )
                            merged_events = run_safely(
                                merge_registries,
                                base_event_dict,
                                custom_event_dict,
                                "event_dict",
                            )
                            if merged_indicators is not None and merged_events is not None:
                                indicator_dict = merged_indicators
                                event_dict = merged_events
                                ressources.dictionary_indic = indicator_dict
                                ressources.dictionary_event = event_dict
                                INDICATOR_LIST = list(indicator_dict.keys())

                            res = skip(pointer, config=style, action="🧩 Manage Custom Indicators and Events")
                            turn_page(active_database, logo, logo_color, active_color=active_file)
                            if res:
                                break

                if res == "🗑️  Delete a Column":
                    while True:
                        run_safely(delete_col, active_database=active_database, history=history, pointer=pointer, config=style, err_color=err_color, indications_color=indications_color)
                        active_database.database_commit()
                        res = skip(pointer, config=style, action="🗑️  Delete a Column")
                        turn_page(active_database, logo, logo_color, active_color=active_file)
                        if res is True:
                            break

                if res == "📁 Open or Create a Database":
                    while True:
                        active_database.database_commit()
                        active_database.close_database()

                        active_database, ressources = data_base(
                            pointer, logo, err_color=err_color, config=style,
                            indic_dict=base_indicator_dict,
                            event_dict=base_event_dict
                        )
                        try:
                            custom_indicator_dict, custom_event_dict = load_registered_custom_modules(active_database, ressources)
                            indicator_dict = ressources.dictionary_indic
                            event_dict = ressources.dictionary_event
                        except ValueError as error:
                            questionary.print(f"⚠️ {error}", style=err_color)

                        res = skip(pointer, config=style, action="📁 Open or Create a Database")
                        turn_page(active_database, logo, logo_color, active_color=active_file)
                        if res:
                            break

                echap = skip(pointer, config=style, action="⚙️  Settings")
                turn_page(active_database, logo, logo_color, active_color=active_file)
                if echap is True:
                    break

        if command == "👀 Take a Look":
            while True:
                res = take_look(active_database=active_database, ressources=ressources, config=style, indications_color=indications_color, pointer=pointer, err_color=err_color)
                if res is not None:
                    copy = res

                echap = skip(pointer, config=style, action="👀 Take a Look")
                turn_page(active_database, logo, logo_color, active_color=active_file)
                if echap is True:
                    break

        if command == "🚪 Exit":
            rep = yes_no("Do you really want to exit Market Lab?", pointer, config=style)

            if rep == "Yes":
                active_database.database_commit()
                active_database.close_database()
                questionary.print("Leaving MARKET LAB", style="fg:red")
                break

            else:
                print(""*80, end="\r")


if __name__ == "__main__":
    main()
