"""Installed console entry point for the Market Lab desktop application."""
from runpy import run_module


def main() -> None:
    # ``desktop`` is included as a distributable top-level module for backwards
    # compatibility with existing users who run ``python desktop.py``.
    run_module("desktop", run_name="__main__")
