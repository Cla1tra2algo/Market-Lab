from math import *
import numpy as np
from scipy.signal import find_peaks
from scipy.signal import savgol_filter
import json as js
import numpy as np

hash_open_time =                    '74c0b56f1e8733025125b4a8b241623c4bc8c074337c3a0fe15e6401997a445b'
hash_open =                         'd8fb63150989e91f040401cef597f115bf5069030f01d04807426fff2a671889'
hash_high =                         '4d103f58da6cf588dbbb42ea49a83944260ef1843780cb13482ba969c6afe04a'
hash_low =                          '3a15e3347d8b27f6f3ec5254b7eb7dc342a4267c4e3ef39a55f7f6e18e43ce54'
hash_close =                        '30cc8c118b30f8fa7be6e2d10ad5cb8a8dbeb8388ab3d12374b46906dfcb7b45'
hash_volume =                       '811d687746716865477bcdd92a0be1d6443007336d05b0064081c359d3ece467'
hash_close_time =                   '9c6ac736db519764d87a3eeaa2887b4b225173529f6caf4245e75f678899a007'
hash_quote_asset_vol =              '91fd573cc6283645b0b38441835930dc4055f821b9a24b107ebdd4c5a8e7cdd5'
hash_number_of_trades =             '75081fc25263867a798c973403356d8f6f34e828e87aa389625f25c60ba3f491'
hash_taker_buy_base_asset_volume =  'd2edd23291eb49e9d33ee6f8b0243c7a698eae24b738253f03095cd4ffd7cfb1'
hash_taker_buy_quote_asset_volume = '406bf08af2b1f2bf3876b8216d203c9066af9d323d7442380fe0a301fd87c454'

def _isint(value):
    try:
        int(value)
        return True
    except ValueError:
        return False

def _isfloat(value):
    try:
        float(value)
        return True
    except ValueError:
        return False



def vwema(data):
    sum  = 0.
    sumv = 0.
    sump = 0.

    vol = data[0]
    price = data[1]
    power = 1.5

    for i in range(vol.size):
        sumv += vol[i] 

    if sumv == 0:
        return None

    for i in range(len(vol)):
        sump += vol[i]**power

    sump = sump/sumv

    for i in range(len(vol)) : 
        w = vol[i]**power / sumv #calcul de la taille du vol par rapport a sumv
        sum += price[i]*w    # plus la taille du vol est grande plus le poid dans la moyenne est important 

    result = sum/sump
    d = price[-1] - result

    return d 

def correlation(data):
    x = data[0]
    y = data[1]
    moy_x = sum(x)/len(x)
    moy_y = sum(y)/len(y)

    sig_x = 0.
    for i in range(len(x)) :
        sig_x += (x[i] - moy_x)**2

    sig_x /= len(x)
    sig_x = sqrt(sig_x)

    sig_y = 0.
    for i in range(len(y)) :
        sig_y += (y[i] - moy_y)**2

    sig_y /= len(y)
    sig_y = sqrt(sig_y)

    conv = 0.
    
    for i in range(len(x)):
        conv += (x[i] - moy_x) * (y[i] - moy_y)

    conv /= len(x)

    if sig_x*sig_y == 0:
        return 1

    else:
        r = conv / (sig_x*sig_y)
        return r

def column_exists(cursor, table, column):
    cursor.execute(f"PRAGMA table_info({table})")
    return column in {row[1] for row in cursor.fetchall()}

def peaks_data(cursor, prominence_para):

    rows = cursor.execute("""
        SELECT open_time, vwema_savgol
        FROM candles 
        WHERE vwema_savgol IS NOT NULL
        ORDER BY open_time"""
    ).fetchall()

    open_times = [row[0] for row in rows]
    values = np.array([row[1] for row in rows], dtype=float)

    peaks_table, peaks_properties = find_peaks(values, prominence=prominence_para, 
                             height=(None, None), 
                             distance=(None, None), 
                             width=(None, None),
                             wlen=(None, None), 
                             rel_height=(None, None),
                             plateau_size=(None, None)
                            )

    lows_table, lows_properties = find_peaks(values, prominence=prominence_para, 
                             height=(None, None), 
                             distance=(None, None), 
                             plateau_size=(None, None)
                            )

    # Création de la liste des statuts
    statut = [0] * len(open_times)

    peak_height   = [0.0] * len(values)

    prominence    = [0.0] * len(values)
    left_base     = [0] * len(values)
    right_base    = [0] * len(values)

    width         = [0.0] * len(values)
    width_height  = [0.0] * len(values)
    left_ip       = [0.0] * len(values)
    right_ip      = [0.0] * len(values)

    plateau_size  = [0] * len(values)
    left_edge     = [0] * len(values)
    right_edge    = [0] * len(values)

    # Marquage des maxima

    for i, index in enumerate(peaks_table):

        statut[index] = 100

        peak_height[index]  = peaks_properties["peak_heights"][i]

        prominence[index]   = peaks_properties["prominences"][i]
        left_base[index]    = peaks_properties["left_bases"][i]
        right_base[index]   = peaks_properties["right_bases"][i]

        width[index]        = peaks_properties["widths"][i]
        width_height[index] = peaks_properties["width_heights"][i]
        left_ip[index]      = peaks_properties["left_ips"][i]
        right_ip[index]     = peaks_properties["right_ips"][i]

        plateau_size[index] = peaks_properties["plateau_sizes"][i]
        left_edge[index]    = peaks_properties["left_edges"][i]
        right_edge[index]   = peaks_properties["right_edges"][i]

    # Marquage des minima

    for i, index in enumerate(lows_table):

        statut[index] = -100

        peak_height[index]  = - lows_properties["peak_heights"][i]
        prominence[index]   = lows_properties["prominences"][i]
        left_base[index]    = lows_properties["left_bases"][i]
        right_base[index]   = lows_properties["right_bases"][i]

        width[index]        = lows_properties["widths"][i]
        width_height[index] = lows_properties["width_heights"][i]
        left_ip[index]      = lows_properties["left_ips"][i]
        right_ip[index]     = lows_properties["right_ips"][i]

        plateau_size[index] = lows_properties["plateau_sizes"][i]
        left_edge[index]    = lows_properties["left_edges"][i]
        right_edge[index]   = lows_properties["right_edges"][i]

    # Vérification de cohérence
    assert len(statut) == len(open_times), \
        "Le nombre de statuts ne correspond pas au nombre de bougies."
    

    # Préparation des données

    columns = {
        "statut": "INTEGER",
        "peak_height": "REAL",
        "prominence": "REAL",
        "left_base": "INTEGER",
        "right_base": "INTEGER",
        "width": "REAL",
        "width_height": "REAL",
        "left_ip": "REAL",
        "right_ip": "REAL",
        "plateau_size": "INTEGER",
        "left_edge": "INTEGER",
        "right_edge": "INTEGER",
    }

    cursor.execute("PRAGMA table_info(candles)")
    existing_columns = {row[1] for row in cursor.fetchall()}

    for name, sql_type in columns.items():
        if name not in existing_columns:
            cursor.execute(f"""
            ALTER TABLE candles
            ADD COLUMN {name} {sql_type}
            """)

    data = list(zip(
    statut,
    peak_height,
    prominence,
    left_base,
    right_base,
    width,
    width_height,
    left_ip,
    right_ip,
    plateau_size,
    left_edge,
    right_edge,
    open_times
    ))

    cursor.executemany("""
    UPDATE candles
    SET
        statut = ?,
        peak_height = ?,
        prominence = ?,
        left_base = ?,
        right_base = ?,
        width = ?,
        width_height = ?,
        left_ip = ?,
        right_ip = ?,
        plateau_size = ?,
        left_edge = ?,
        right_edge = ?
    WHERE open_time = ?
    """, data)

    cursor.connection.commit()

def sma(data):

    if None in data[0]:
        return None

    return sum(data[0])/len(data[0])

def ema(data):
    close = data[0]
    period = len(close)
    k = 2/(period + 1)


    if type(data[-1]) != str :
        ema_st = sum(close) / period
        return ema_st
    else :
        previous_ema = float(data[-1])

        ema = close[-1]*k + previous_ema * (1-k)
        return ema

def wma(data):
    open = data[0]

    if None in data[0]:
        return None

    n = len(open)
    weights = np.arange(1, n + 1)
    return np.sum(open * weights) / np.sum(weights)

def vwma(data):
    open = data[0]
    volume = data[1]

    if None in volume or None in open:
        return None

    if sum(volume) == 0:
        return None

    return sum(open*volume)/sum(volume)

def amplitude(data):

    if data[0][-1] != None and data[1][-1] != None :
        ampl = data[0][-1] - data[1][-1]
        return abs(ampl)

    else:
        return None

def atr(data):
    close = data[0]
    high = data[1]
    low = data[2]

    period = len(high)

    tr_list = []

    if  type(data[-1]) != str: 
        for i in range(period):
            tr = max(
                high[i] - low[i],
                abs(high[i] - close[i]),
                abs(low[i] - close[i])
            )
            tr_list.append(tr)
            
        previous_atr = sum(tr_list)/period
        return previous_atr

    else:
        previous_atr = float(data[-1])
            
        tr = max(
                    high[-1] - low[-1],
                    abs(high[-1] - open[-2]),
                    abs(low[-1]  - open[-2])
                )
        atr = ((previous_atr * (period - 1)) + tr) / period
        return atr

def relative(data):
    if data[1][-1] == None or data[0][-1] == None:
        return None

    elif data[1][-1] == 0 or data[0][-1] == 0:
        return None
    
    else : 
        return data[0][-1]/data[1][-1]

def relative_gap(data):
    if data[1][-1] is None or data[0][-1] is None or data[1][-1] == 0:
        return None
    else : 
        return (data[0][-1] - data[1][-1])/data[1][-1]
        
def return_(data):
    start = data[0][0]
    end = data[0][-1]

    if end is None or start is None:
        return None

    return (end-start)/start

def log_return(data):
    start = data[0][0]
    end = data[0][-1]

    if start is None:
        return None
    if start == 0:
        return None

    if end is None:
        return None
    if end == 0:
        return None

    r = log(end/start)
    return r 

def slope(data):
    if None in data[0]:
        return None
    return (data[0][-1] - data[0][0]) / len(data[0])

def linear_slope(data):
    points = data[0]
    period = len(data[0])

    points.remove(None)

    x = np.arange(period)
    slope = np.polyfit(x, points, 1)[0]

    return slope

def close_position(data):
    close = data[0][-1]
    high = data[1][-1]
    low = data[2][-1]

    if None in (close, high, low):
        return None

    if high-low == 0:
        return 0

    position = (close-low)/(high-low)

    return position

def std_dev(data):
    if None in data[0]:
        return None
    return np.std(data[0])

def zscore(data):

    values = data[0][-1] 
    moy    = data[1][-1]
    sigma  = data[2][-1]

    if moy is None or values is None or sigma is None:
        return None

    var = values - moy

    if sigma == 0:
        return 0

    z = var/sigma

    return z

def log_(data):
    return log(data[0][-1])

def bol_band_up(data):
    sma = data[0][-1]
    dev = data[1][-1]

    if sma is None:
        return None

    if dev is not None :
        return sma + 2*dev

    else:
        return None

def bol_band_down(data):
    sma = data[0][-1]
    dev = data[1][-1]

    if sma is None:
        return None

    if dev is not None :
        return sma - 2*dev

    else:
        return None

def avg_gain(data):

    close = data[0]
    previous_data = data[-1]
    period = len(close) 

    moy_gain = 0

    if period == 1:
        return None

    for i in range(len(close)-1):
        delta = close[i+1] - close[i]
        gain = max(delta, 0)

        moy_gain += gain

    moy_gain = (moy_gain)/period

    if type(previous_data) != str :
        return moy_gain

    else:
        return (previous_data*(period-1)+(moy_gain*period))/period

def avg_loss(data):

    close = data[0]
    previous_data = data[-1]
    period = len(close)

    moy_loss = 0

    if period == 1:
        return None

    for i in range(len(close)-1):
        delta = close[i+1] - close[i]
        loss = max(-delta, 0)

        moy_loss += loss

    moy_loss = (moy_loss)/period

    if type(previous_data) != str:
        return moy_loss

    else:
        return (previous_data*(period-1)+(moy_loss*period))/period

def rsi(data):
    avg_gain = data[0][-1]
    avg_loss = data[1][-1]

    if avg_gain is None or avg_loss is None:
        return None

    if avg_loss == 0:
        rsi = 100
        return rsi

    rs = avg_gain/avg_loss
    rsi = 100 - (100/(1+rs))

    return rsi

def stochastic(data):

    close = data[0][-1]
    high  = data[1]
    low   = data[2]

    if None in close or None in high or None in low:
        return None

    high = max(high)
    low  = min(low)

    if high - low == 0:
        return None

    k = 100 * (close-low)/(high-low)

    return k 

def tp(data):
    close = data[0][-1]
    high = data[1][-1]
    low = data[2][-1]

    if None in (close, high, low):
        return None

    tp = (close + low + high) / 3

    return tp

def cci(data):
    tp_ = data[0]
    sma_tp = sum(tp_)/len(tp_)

    if None in tp_ :
        return None

    period = len(tp_)

    md = 0

    for i in range(period):
        md += abs(tp_[i] - sma_tp)

    md = md/period

    if md == 0:
        return None

    cci = (tp_[-1] - sma_tp) / (0.015 * md)

    return cci

def roc(data):
    close = data[0]

    if None in data[0]:
        return None
    
    roc = (close[-1]-close[0])*100 / close[0]

    return roc

def william(data):
    close = data[0][-1]
    high = data[1][-1]
    low = data[2][-1]

    if None in (close, high, low):
        return None

    if high-low == 0:
        return None

    wil = (high - close)*-100 / (high-low)
    
    return wil

def filter_savgol(parameters, args):

    window_length = int(args[0][0])
    polyorder = int(args[0][1])

    data = parameters[0]

    if window_length%2 == 0:
        window_length += 1

    none_index = np.where(data == None)
    none_index = none_index[0]

    data = np.array([x for x in list(data) if x is not None])

    filtered = savgol_filter(
        data,
        window_length=window_length,
        polyorder=polyorder
    )

    filtered = np.insert(filtered, list(none_index), None)

    return filtered

# Functions exposed by the terminal indicator interface.
# Each value is: (calculation function, number of data series, recommended columns).
# Database helpers such as ``column_exists`` and ``peaks_data`` are deliberately
# excluded: they do not calculate an indicator from candle columns.


INDICATOR_DICT = {
    "vwema":       {"name" : "vwema",
            "nb" : 1,
            "r" : [("close", 
                "Select a value to apply vwema: ", 
                lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
            "f" : vwema,
            "t" : "general_app",
            "fp" : [("volume", 1, hash_volume)],
            "w" : (True, None),
            "return": "single"},

    "correlation": {"name" : "correlation",
                    "nb" : 2,
                    "r" : [("close", 
                            "Select a fisrt value to apply correlation: ", 
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list")),
                            ("volume", 
                             "Select a second value to apply correlation: ",
                             lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : correlation,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (False, 1),
                    "return": "single"},

    "sma":         {"name" : "sma",
                    "nb" : 1,
                    "r" : [("close",
                            "Select a value to apply sma",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : sma,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (True, None),
                    "return": "single"},

    "ema":         {"name" : "ema",
                    "nb" : 1,
                    "r" : [("close",
                            "Select a value to apply ema: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : ema,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (True, None),
                    "return": "single"},

    "wma":         {"name" : "wma",
                    "nb" : 1,
                    "r" : [("close",
                            "Select a value to apply wma: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : wma,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (True, None),
                    "return": "single"},

    "vwma":        {"name" : "vwma",
                    "nb" : 1,
                    "r" : [("close",
                            "Select a value to apply vwma: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : vwma,
                    "t" : "general_app",
                    "fp" : [("volume", 1, hash_volume)],
                    "w" : (True, None),
                    "return": "single"},

    "amplitude":   {"name" : "amplitude",
                    "nb" : 2,
                    "r" : [("close",
                            "Select a first value to apply amplitude: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list")),
                            ("open", "Select a second value to apply amplitude: ")],
                    "f" : amplitude,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (False, 1),
                    "return": "single"},

    "atr":         {"name" : "atr",
                    "nb" : 3,
                    "r" : [("close",
                            "Select a first value to apply atr",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list")),
                            ("high",
                            "Select a second value to apply atr",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list")),
                            ("close",
                            "Select a third value to apply atr",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : atr,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (True, None),
                    "return": "single"},

    "relative":    {"name" : "relative",
                    "nb" : 2,
                    "r" : [("close",
                            "Select a first value to apply relative: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list")),
                            ("open", 
                             "Select a second value to apply relative: ", 
                             lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : relative,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (False, 1),
                    "return": "single"},

    "relative_gap": {"name" : "relative_gap",
                    "nb" : 2,
                    "r" : [("close",
                            "Select a first value to apply relative_gap: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list")),
                            ("open", 
                             "Select a second value to apply relative_gap: ", 
                             lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : relative_gap,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (False, 1),
                    "return": "single"},

    "return_":     {"name" : "return",
                    "nb" : 2,
                    "r" : [("close",
                            "Select a first value to apply return: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list")),
                            ("open", 
                             "Select a second value to apply relative: ", 
                             lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : return_,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (False, 1),
                    "return": "single"},

    "log_return":  {"name" : "log_return",
                    "nb" : 1,
                    "r" : [("close",
                            "Select a first value to apply log_return: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : log_return,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (False, 1),
                    "return": "single"},

    "slope":       {"name" : "slope",
                    "nb" : 1,
                    "r" : [("close",
                            "Select a first value to apply slope: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : relative,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (True, None),
                    "return": "single"},

    "linear_slope": {"name" : "linear_slope",
                    "nb" : 1,
                    "r" : [("close",
                            "Select a first value to apply linear_slope: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : linear_slope,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (False, 1),
                    "return": "single"},
                    
    "close_position": {"name" : "close_position",
                    "nb" : 0,
                    "r" : [],
                    "f" : close_position,
                    "t" : "general_app",
                    "fp" : [("close", 0, hash_close), ("high", 1, hash_high), ("low", 2, hash_low)],
                    "w" : (False, 1),
                    "return": "single"},

    "std_dev":     {"name" : "std_dev",
                    "nb" : 1,
                    "r" : [("close",
                            "Select a first value to apply std_dev: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : std_dev,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (False, 1),
                    "return": "single"},

    "zscore":      {"name" : "zscore",
                    "nb" : 1,
                    "r" : [("close",
                            "Select a value to apply zscore: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : zscore,
                    "t" : "general_app",
                    "fp" : [("sma", 1, None), ("std_dev", 2, None)],
                    "w" : (False, 1),
                    "return": "single"},

    "log":        {"name" : "log",
                    "nb" : 1,
                    "r" : [("close",
                            "Select a first value to apply log: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : log_.__name__,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (False, 1),
                    "return": "single"},

    "bol_band_up": {"name" : "bol_band_up",
                    "nb" : 0,
                    "r" : [],
                    "f" : bol_band_up,
                    "t" : "general_app",
                    "fp" : [("sma", 0, None), ("std_dev", 1, None)],
                    "w" : (False, 1),
                    "return": "single"},

    "bol_band_down": {"name" : "bol_band_down",
                    "nb" : 0,
                    "r" : [],
                    "f" : bol_band_down,
                    "t" : "general_app",
                    "fp" : [("sma", 0, None), ("std_dev", 1, None)],
                    "w" : (False, 1),
                    "return": "single"},

    "avg_gain":    {"name" : "avg_gain",
                    "nb" : 1,
                    "r" : [("close",
                            "Select a first value to apply avg_gain: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : avg_gain,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (False, 1),
                    "return": "single"},

    "avg_loss":    {"name" : "avg_loss",
                    "nb" : 1,
                    "r" : [("close",
                            "Select a first value to apply avg_loss: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : avg_loss,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (False, 1),
                    "return": "single"},

    "rsi":         {"name"  : "rsi",
                    "nb"    : 0,
                    "r"     : [],
                    "f"     : rsi,
                    "t"     : "general_app",
                    "fp"    : [("avg_gain", 0, ), ("avg_loss", 1)],
                    "w" : (False, 1),
                    "return": "single"},

    "stochastic":  {"name"  : "avg_loss",
                    "nb"    : 0,
                    "r"     : [],
                    "f"     : stochastic,
                    "t"     : "general_app",
                    "fp"    : [("close", 0, hash_close), ("high", 1, hash_high), ("low", 3, hash_low)],
                    "w" : (False, 1),
                    "return": "single"},

    "tp":          {"name"  : "avg_loss",
                    "nb"    : 0,
                    "r"     : [],
                    "f"     : tp,
                    "t"     : "general_app",
                    "fp"    : [("close", 0, hash_close), ("high", 1, hash_high), ("low", 2, hash_low)],
                    "w" : (False, 1),
                    "return": "single"},
                    
    "cci":         {"name" : "cci",
                    "nb" : 0,
                    "r" : [],
                    "f" : cci,
                    "t" : "general_app",
                    "fp" : [("tp", 0, None)],
                    "w" : (False, 1),
                    "return": "single"},

    "roc":         {"name" : "roc",
                    "nb" : 1,
                    "r" : [("close",
                            "Select a first value to apply roc: ",
                            lambda x, para_list: (True, None) if x in para_list else (False, "❌ You must select a value from the list"))],
                    "f" : roc,
                    "t" : "general_app",
                    "fp" : [],
                    "w" : (False, 1),
                    "return": "single"},

    "william":     {"name" : "william",
                    "nb" : 0,
                    "r" : [],
                    "f" : william,
                    "t" : "general_app",
                    "fp" : [("close", 0, hash_close), ("high", 2, hash_high), ("open", 3, hash_open)],
                    "w" : (False, 1),
                    "return": "single"},

        "filter_savgol": {"name" : "filter_savgol",
                      "r" : [("close", 
                              "Select a column to filter: ", 
                              lambda x, parameter_list: (True, None) if x in parameter_list else (False, f"❌ The parameter must be one of the following: {parameter_list}"))],
                      "f" : filter_savgol,
                      "t" : "general_app",
                      "fp" : [],
                  "w" : (False, "all"),
                  "return": "all",
                  "args" : [("window", 
                                "Window length: ", 
                                lambda x: (True, None) if _isint(x) is True and int(x) % 2 == 1 else (False, "❌ Window length must be an odd integer.")), 
                                ("polynomial order", 
                                "Polynomial order: ", 
                                lambda x: (True, None) if _isint(x) is True else (False, "❌ Polynomial order must be an integer."))]}
}

