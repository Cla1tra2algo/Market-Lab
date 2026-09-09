from database import *
from data_extraction_service import *
from datetime import *
from indicators_service import *

def update_candles(active_database: MarketLabDataBase):

    print("Binance")

    last_timestamp = active_database.get_last_timestamp()
    today_timestamp = datetime.datetime.today().timestamp()
    today_timestamp = today_timestamp * 1000
    today_timestamp = int(today_timestamp)

    print(last_timestamp + 1)
    print(today_timestamp)

    extraction_binance(active_database, last_timestamp, today_timestamp)

    print("Extraction Done")

def update_indic(active_database: MarketLabDataBase, ressources: MarketLabRessources):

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
            general_application_update(active_database=active_database, name=name, 
                                    function=f, 
                                    window=w, 
                                    parameters=parameters, 
                                    indicator_return=indic_return,
                                    indicator_name=indicator_name,
                                    nb=count,
                                    *args)
        else:
            general_application_update(active_database, name, 
                                    function=f, 
                                    window=w, 
                                    parameters=parameters, 
                                    indicator_return=indic_return,
                                    nb=count,
                                    indicator_name=indicator_name)

    