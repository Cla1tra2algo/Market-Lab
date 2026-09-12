"""Legacy import compatibility for statistics.

Use :mod:`stat_service` in new code.
"""
from stat_service import stat_onevar, stat_twovar

__all__ = ["stat_onevar", "stat_twovar"]
