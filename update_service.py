from database import *
from data_extraction_service import *
from datetime import *
from indicators_service import *
from events_service import *


def update_candles(active_database: MarketLabDataBase):

    last_timestamp = active_database.get_last_timestamp()
    today_timestamp = datetime.datetime.today().timestamp()
    today_timestamp = today_timestamp * 1000
    today_timestamp = int(today_timestamp)

    extraction_binance(active_database, last_timestamp, today_timestamp)

def update_indic(active_database: MarketLabDataBase, ressources: MarketLabRessources, last_timestamps: list):

    root_list = ["close", "high", 
                 "low", "open", 
                 "open_time", 
                 "close_time", "volume", 
                 "quote_asset_vol", 
                 "number_of_trades", 
                 "taker_buy_base_asset_volume", 
                 "taker_buy_quote_asset_volume"]


    indic_list = active_database.get_columns("candles")

    for i in root_list:
        if i in indic_list:
            indic_list.remove(i)

    for name in indic_list:
        function_name, parameters, args, w = active_database.get_indicator_metadata(name)
        int_w = w if type(w) == int else None 
        count = active_database.count_new_data("candles", name, int_w)
        if not count:
            count = active_database.count("candles", "open_time") 
        indicator_name = ressources.get_indicator_name_with_function(function_name)
        f = ressources.get_indicator_function(indicator_name)
        indic_return = ressources.get_indicator_return(indicator_name)
        if args and args != ["0"]:
            general_application_update(active_database, 
                                       name,
                                       f, 
                                       w, 
                                       parameters, 
                                       indic_return,
                                       indicator_name,
                                       count,
                                       *args)
        else:
            general_application_update(active_database, name, 
                                    function=f, 
                                    window=w, 
                                    parameters=parameters, 
                                    indicator_return=indic_return,
                                    nb=count,
                                    indicator_name=indicator_name)


def update_event(active_database: MarketLabDataBase, ressources: MarketLabRessources):
    event_list = active_database.get_columns("status")
    if "open_time" in event_list:
        event_list.remove("open_time")

    for name in event_list:
        print(name)
        function_name, parameters, args, w, name = active_database.get_events_metadata(name)
        int_w = w if type(w) == int else None
        count = active_database.count_new_data("status", name, int_w)
        if not count:
            count = active_database.count("status", "open_time")

        event_name = ressources.get_event_name_with_function(function_name)
        f = ressources.get_event_function(event_name)
        event_return = ressources.get_event_return(event_name)
        if args and args != ["0"]:
            general_event_application_update(active_database=active_database, name=name, 
                                    function=f, 
                                    window=w, 
                                    parameters=parameters, 
                                    indicator_return=event_return,
                                    indicator_name=event_name,
                                    nb=count,
                                    *args)
        else:
            general_event_application_update(active_database, name, 
                                    function=f, 
                                    window=w, 
                                    parameters=parameters, 
                                    indicator_return=event_return,
                                    nb=count,
                                    indicator_name=event_name)
