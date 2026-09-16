"""Deprecated compatibility facade for Market Lab calculation services."""
from indicators_service import general_application, general_application_update
from events_service import general_event_application

__all__ = ["general_application", "general_application_update",
           "general_event_application", "general_event_application_update"]
