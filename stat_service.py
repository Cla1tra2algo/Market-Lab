import numpy as np
import matplotlib.pyplot as plt
from database import *


def stat_onevar(active_database: MarketLabDataBase, status, data, inter):

    cursor = active_database.cursor

    total_computed = 0

    print("\r" + " " * 80, end="\r")

    stat_table = []

    # Récupération de toutes les valeurs

    values = active_database.get_data_notnull("candles", data)
    values = np.array(values)

    bornes = np.quantile(values, np.linspace(0, 1, inter + 1))

    borne_list = []

    for i in range(inter):

        borne_min = bornes[i]
        borne_max = bornes[i + 1]

        borne_list.append((float(borne_min), float(borne_max)))

        # Nombre de bougies
        nb_candles = active_database.count_between_ab("candles", data, borne_min, borne_max)

        # Nombre de pics
        nb_state_1 = active_database.count_between_ab_with_status(data, 
                                                                borne_min, 
                                                                borne_max, 
                                                                status, ">")

        # Nombre de creux
        nb_state_2 = active_database.count_between_ab_with_status(data, 
                                                                  borne_min, 
                                                                  borne_max, 
                                                                  status, "<") 

        stat_table.append([
            i,
            nb_state_1 * 100 / nb_candles if nb_candles else 0,
            nb_state_2 * 100 / nb_candles if nb_candles else 0,
            nb_candles
        ])

        total_computed += 1
        print(
            f"Computed Stat : {total_computed*100 / inter} %",
            end="\r"
        )

    # Affichage
    x = [ligne[0] for ligne in stat_table]
    y_peaks = [ligne[1] for ligne in stat_table]
    y_low = [ligne[2] for ligne in stat_table]

    print(borne_list)

    plt.plot(x, y_low, marker="o")
    plt.plot(x, y_peaks, color="red", marker="o")

    plt.xlabel(f"Quantile {data}")
    plt.ylabel("Probabilité de pic (%)")
    plt.grid(True)
    plt.show()

    return stat_table


def stat_twovar(active_database: MarketLabDataBase, status, data_1, data_2, inter_1, inter_2):


    print("\r" + " " * 80, end="\r")

    values_1 = active_database.get_data_notnull("candles", data_1)
    values_2 = active_database.get_data_notnull("candles", data_2)
    
    bornes_1 = np.quantile(values_1, np.linspace(0, 1, inter_1 + 1))
    bornes_2 = np.quantile(values_2, np.linspace(0, 1, inter_2 + 1))

    stat_table = []

    total_computed = 0

    for i in range(inter_1):

        stat_table.append([])

        borne_min_2 = bornes_2[i]
        borne_max_2 = bornes_2[i + 1]

        for n in range(inter_2):

            borne_min_1 = bornes_1[n]
            borne_max_1 = bornes_1[n + 1]

            nb_peaks = active_database.count_between_ab_cd_with_status(values_1, values_2, 
                                                                       borne_min_1, borne_max_1,
                                                                       borne_min_2, borne_max_2,
                                                                       status,
                                                                       comarator_to_zero=">")

            nb_lows = active_database.count_between_ab_cd_with_status(values_1, values_2, 
                                                                       borne_min_1, borne_max_1,
                                                                       borne_min_2, borne_max_2,
                                                                       status,
                                                                       comarator_to_zero=">")

            
            nb_candles = active_database.count_between_ab_cd(values_1, values_2, 
                                                             borne_min_1, borne_max_1,
                                                             borne_min_2, borne_max_2)
            
            stat_table[i].append(nb_peaks * 100 / nb_candles if nb_candles else 0)

            total_computed += 1

            print(
            f"Computed Stat : {round((total_computed*100/inter_1*inter_2), 1)} %   ",
            end="\r"
        )

    heatmap = np.array(stat_table)

    plt.imshow(
        heatmap,
        origin="lower",
        cmap="viridis",
        aspect="auto"
    )

    plt.colorbar(label=f"Probability of {status}")

    plt.xlabel(f"{data_1}")
    plt.ylabel(f"{data_2}")

    plt.show()

  
