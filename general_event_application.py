"""Compatibility import for the supported event calculation service."""
from events_service import ganeral_event_application, general_event_application_update

general_event_application = ganeral_event_application

__all__ = ["ganeral_event_application", "general_event_application", "general_event_application_update"]
