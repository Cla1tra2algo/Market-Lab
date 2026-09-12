"""Compatibility import for the supported indicator calculation service.

New code should import :mod:`indicators_service` directly.
"""
from indicators_service import (general_application, general_application_update,
                                compute_series, defining_name_series)

__all__ = ["general_application", "general_application_update", "compute_series", "defining_name_series"]
