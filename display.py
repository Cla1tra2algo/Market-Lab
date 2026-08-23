import questionary
import os
from rich.console import Console
from database import *


DISPLAY_WIDTH = 100


def clear_display_line():
    print(f"\r{' ' * DISPLAY_WIDTH}", end="\r")


def display_blank_lines(count=1):
    for _ in range(count):
        print("")


def display_title(title, style="fg:blue"):
    clear_display_line()
    display_blank_lines(1)
    questionary.print(title, style=style)
    display_blank_lines(1)


def display_heading(title, style=None):
    heading_style = style or "fg:blue"
    display_title(title, heading_style)


def display_info(message, style="fg:lightblue"):
    questionary.print(message, style=style)


def display_success(message, style="fg:green"):
    questionary.print(message, style=style)


def display_warning(message, style="fg:yellow"):
    questionary.print(message, style=style)


def display_error(message, style="fg:red"):
    clear_display_line()
    questionary.print(f"❌ {message}", style=style)

def display_parameters(parameters, color):

    for i in range(len(parameters)):
        val = parameters[i]
        val = str(val)
        if (i+1)%3 != 0:
            if len(str(val)) > 25:
                x = len(str(val)) - 25
                val = str(val)[:-x-3] + "..."
                questionary.print(f"{val}" + " " * 5, end="", style=color)

            else:
                questionary.print(f"{val}" + " " * (30-(len(val))), end="", style=color)

        else:
            questionary.print(f"{val}" + " " * 15, style=color)

    print("")


def turn_page(active_database: MarketLabDataBase, logo, logo_color, active_color):

    symbol = active_database.get_symbol()
    interval = active_database.get_timeframe()

    console = Console()
    console.clear()
    display_blank_lines(1)
    questionary.print(logo, style=logo_color)
    display_blank_lines(1)
    questionary.print(f"Working on {symbol} — {interval}", style=active_color)
    display_blank_lines(1)


