import sqlite3
import matplotlib.pyplot as plt
import numpy as np
import math_formula as mf
from database import *


def plot(active_database: MarketLabDataBase, values, status):

    values_list = []
    nb = len(values)

    for i in range(nb):
        values_list.append(active_database.get_data_by_open_time("candles", values[i]))

   
    open_times = active_database.get_open_times()

    if not open_times:
        raise ValueError("There is no data to plot.")

    if status is not None:
        status_list = active_database.get_data("status", status)

        for i, current_status in enumerate(status_list[:len(open_times)]):
            value = values_list[0][i]
            if current_status is None or value is None:
                continue
            if float(current_status) > 0:
                plt.scatter(x=i, y=value, marker="^", c="red", s=50, alpha=0.5)
            elif float(current_status) < 0:
                plt.scatter(x=i, y=value, marker="v", c="blue", s=50, alpha=0.5)

    for i in range(nb):
        plt.plot(np.array(values_list[i]), label=values[i])

    plt.legend()
    plt.grid(True)
    plt.show()
