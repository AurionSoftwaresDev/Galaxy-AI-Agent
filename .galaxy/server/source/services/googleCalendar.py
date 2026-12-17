"""Read-only Google Calendar API connector using OAuth refresh credentials."""

import json
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from source.config.serviceUrls import (
    GOOGLE_CALENDAR_API_BASE_URL,
    GOOGLE_OAUTH_TOKEN_URL,
)
from source.config.toolConfigurations.googleCalendarConfig import (
    GOOGLE_CALENDAR_CLIENT_ID,
    GOOGLE_CALENDAR_CLIENT_SECRET,
    GOOGLE_CALENDAR_MAX_RANGE_DAYS,
    GOOGLE_CALENDAR_MAX_RESPONSE_BYTES,
    GOOGLE_CALENDAR_MAX_RESULTS,
    GOOGLE_CALENDAR_REFRESH_TOKEN,
    GOOGLE_CALENDAR_TIMEOUT_SECONDS,
)
from source.utils.logger import logger


def _json(success : bool, status : str, **data) -> str:
    
    return json.dumps({"success" : success, "status" : status, **data}, ensure_ascii = False, indent = 2)


def _parse_rfc3339(value : str, label : str) -> datetime:
    
    try:
        
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    
    except (TypeError, ValueError) as exception:
        
        raise ValueError(f"{label} must be an RFC3339 date-time.") from exception
    
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        
        raise ValueError(f"{label} must include a timezone offset.")
    
    return parsed


def _read_json(response, max_bytes : int) -> dict:
    
    raw = response.read(max_bytes + 1)
    
    if len(raw) > max_bytes:
        
        raise ValueError("Google API response exceeded the configured size limit.")
    
    result = json.loads(raw.decode("utf-8"))
    
    if not isinstance(result, dict):
        
        raise ValueError("Google API returned an invalid JSON object.")
    
    return result


def _access_token() -> str:
    
    token_request = Request(
        GOOGLE_OAUTH_TOKEN_URL,
        data = urlencode(
            {
                "client_id" : GOOGLE_CALENDAR_CLIENT_ID,
                "client_secret" : GOOGLE_CALENDAR_CLIENT_SECRET,
                "refresh_token" : GOOGLE_CALENDAR_REFRESH_TOKEN,
                "grant_type" : "refresh_token",
            }
        ).encode("utf-8"),
        headers = {"Content-Type" : "application/x-www-form-urlencoded"},
        method = "POST",
    )
    
    with urlopen(token_request, timeout = GOOGLE_CALENDAR_TIMEOUT_SECONDS) as response:
        
        token_data = _read_json(response, 32_000)
    
    token = token_data.get("access_token")
    
    if not isinstance(token, str) or not token:
        
        raise ValueError("OAuth refresh did not return an access token.")
    
    return token


def search_calendar_events(
    time_min : str | None = None,
    time_max : str | None = None,
    query : str | None = None,
    calendar_id : str = "primary",
    limit : int = 25,
) -> str:
    
    if not all(
        (GOOGLE_CALENDAR_CLIENT_ID,
         GOOGLE_CALENDAR_CLIENT_SECRET,
         GOOGLE_CALENDAR_REFRESH_TOKEN)
    ):
        
        return _json(
            False,
            "not_configured",
            required_environment = [
                "GOOGLE_CALENDAR_CLIENT_ID",
                "GOOGLE_CALENDAR_CLIENT_SECRET",
                "GOOGLE_CALENDAR_REFRESH_TOKEN"
            ]
        )
    
    if not calendar_id.strip() or len(calendar_id) > 200 or any(
        character in calendar_id for character in "\r\n"
    ):
        
        return _json(False, "invalid_calendar_id", error = "calendar_id must be a valid calendar ID.")

    now = datetime.now(timezone.utc)
    
    try:
        
        start = _parse_rfc3339(time_min, "time_min") if time_min else now
        
        end = _parse_rfc3339(time_max, "time_max") if time_max else now + timedelta(days = 7)
        
        if end <= start:
            
            return _json(False, "invalid_time_range", error = "time_max must be after time_min.")
        
        if end - start > timedelta(days = GOOGLE_CALENDAR_MAX_RANGE_DAYS):
            
            return _json(False, "range_too_large", maximum_days = GOOGLE_CALENDAR_MAX_RANGE_DAYS)
    
    except ValueError as exception:
        
        return _json(False, "invalid_time_range", error = str(exception))

    limit = max(1, min(int(limit), GOOGLE_CALENDAR_MAX_RESULTS))
    
    params = {
        "timeMin" : start.isoformat(),
        "timeMax" : end.isoformat(),
        "singleEvents" : "true",
        "orderBy" : "startTime",
        "maxResults" : str(limit),
        "fields" : "items(id,summary,description,start,end,location,organizer(displayName,email),status),nextPageToken",
    }
    
    if query and query.strip():
        
        params["q"] = query.strip()[:200]
    
    url = (
        GOOGLE_CALENDAR_API_BASE_URL + "/calendars/" + quote(calendar_id,
                                                             safe = "") + "/events?" +
        urlencode(params)
    )
    
    try:
        
        request = Request(url, headers = {"Authorization" : "Bearer " + _access_token()})
        
        with urlopen(request, timeout = GOOGLE_CALENDAR_TIMEOUT_SECONDS) as response:
            
            result = _read_json(response, GOOGLE_CALENDAR_MAX_RESPONSE_BYTES)
        
        items = result.get("items", [])
        
        if not isinstance(items, list):
            
            return _json(
                False,
                "invalid_response",
                error = "Calendar API returned an invalid event list."
            )
        
        events = []
        
        for item in items[:limit]:
            
            if not isinstance(item, dict):
                
                continue
            
            organizer = item.get("organizer") or {}
            
            events.append(
                {
                    "id" : item.get("id",
                                   ""),
                    "summary" : str(item.get("summary",
                                            ""))[:500],
                    "description" : str(item.get("description",
                                                ""))[:1_000],
                    "start" : item.get("start",
                                      {}),
                    "end" : item.get("end",
                                    {}),
                    "location" : str(item.get("location",
                                             ""))[:500],
                    "organizer" : {
                        "name" : str(organizer.get("displayName",
                                                  ""))[:200],
                        "email" : str(organizer.get("email",
                                                   ""))[:200],
                    },
                    "status" : item.get("status",
                                       ""),
                }
            )
        
        return _json(
            True,
            "listed",
            count = len(events),
            events = events,
            next_page_available = bool(result.get("nextPageToken"))
        )
    
    except HTTPError as exception:
        
        status = "authentication_error" if exception.code in {401, 403} else "calendar_api_error"
        
        logger.warning("Google Calendar API request failed with HTTP status %s", exception.code)
        
        return _json(False, status, http_status = exception.code)
    
    except (URLError, TimeoutError, OSError):
        
        logger.warning("Google Calendar API connection failed")
        
        return _json(False, "connection_error", error = "Could not connect to Google Calendar.")
    
    except Exception as exception:
        
        logger.exception("Google Calendar query failed")
        
        return _json(False, "unexpected_error", error = type(exception).__name__)
