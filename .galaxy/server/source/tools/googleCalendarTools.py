"""LangChain declaration for read-only Google Calendar lookup."""

import json

from langchain_core.tools import StructuredTool

from source.models.toolModels.googleCalendarModels import SearchCalendarEventsModel
from source.security.permissionManager import PermissionManager
from source.services.googleCalendar import search_calendar_events


def search_calendar_events_with_approval(
    time_min : str | None = None,
    time_max : str | None = None,
    query : str | None = None,
    calendar_id : str = "primary",
    limit : int = 25,
) -> str:
    
    try:
        
        permission = PermissionManager(
            data = {
                "tool_name" : "search_calendar_events",
                "title" : "Read calendar event details",
                "details" : f"Calendar={calendar_id}; range={time_min or 'now'} to {time_max or 'next 7 days'}; limit={limit}.",
            }
        ).askPermission()
        
        if permission is not True:
            
            return '{"success": false, "status": "approval_denied"}'
        
        return search_calendar_events(time_min, time_max, query, calendar_id, limit)
    except Exception as exception:
        
        return json.dumps(
            obj = {
                "success" : False,
                "status" : "approval_error",
                "error" : type(exception).__name__
            }
        )


searchCalendarEventsTool : StructuredTool = StructuredTool.from_function(
    func = search_calendar_events_with_approval,
    name = "search_calendar_events",
    description = "Search Google Calendar events in a timezone-aware date range. Requires the optional read-only Google Calendar OAuth configuration and user approval on every request. This tool cannot create, edit, or delete events.",
    args_schema = SearchCalendarEventsModel,
)
