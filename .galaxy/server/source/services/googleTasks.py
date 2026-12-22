"""Google Tasks REST connector using the shared local Google Workspace OAuth grant."""

import json
from datetime import date, datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from source.config.serviceUrls import GOOGLE_OAUTH_TOKEN_URL, GOOGLE_TASKS_API_BASE_URL
from source.config.toolConfigurations.googleCalendarConfig import (
    GOOGLE_CALENDAR_CLIENT_ID,
    GOOGLE_CALENDAR_CLIENT_SECRET,
    GOOGLE_CALENDAR_REFRESH_TOKEN,
)
from source.config.toolConfigurations.googleTasksConfig import (
    GOOGLE_TASKS_MAX_NOTES_LENGTH,
    GOOGLE_TASKS_MAX_RESPONSE_BYTES,
    GOOGLE_TASKS_MAX_RESULTS,
    GOOGLE_TASKS_MAX_TITLE_LENGTH,
    GOOGLE_TASKS_TIMEOUT_SECONDS,
)
from source.utils.logger import logger


def _json(
    success : bool,
    status : str,
    **data,
) -> str:
    
    return json.dumps(
        {
            "success" : success,
            "status" : status,
            **data,
        },
        ensure_ascii = False,
        indent = 2,
    )


def _configured() -> bool:
    
    return bool(
        GOOGLE_CALENDAR_CLIENT_ID and GOOGLE_CALENDAR_CLIENT_SECRET
                and GOOGLE_CALENDAR_REFRESH_TOKEN,
    )


def _access_token() -> str:
    
    request = Request(
        GOOGLE_OAUTH_TOKEN_URL,
        data = urlencode(
            {
                "client_id" : GOOGLE_CALENDAR_CLIENT_ID,
                "client_secret" : GOOGLE_CALENDAR_CLIENT_SECRET,
                "refresh_token" : GOOGLE_CALENDAR_REFRESH_TOKEN,
                "grant_type" : "refresh_token",
            },
        ).encode(
            "utf-8",
        ),
        headers = {
            "Content-Type" : "application/x-www-form-urlencoded",
        },
        method = "POST",
    )
    
    with urlopen(
        request,
        timeout = GOOGLE_TASKS_TIMEOUT_SECONDS,
    ) as response:
        
        raw = response.read(
            32_001,
        )
    
    if len(
        raw,
    ) > 32_000:
        
        raise ValueError(
            "Google OAuth response exceeded the configured size limit.",
        )
    
    payload = json.loads(
        raw.decode(
            "utf-8",
        ),
    )
    
    token = payload.get(
        "access_token",
    ) if isinstance(
        payload,
        dict,
    ) else None
    
    if not isinstance(
        token,
        str,
    ) or not token:
        
        raise RuntimeError(
            "Google OAuth did not return an access token.",
        )
    
    return token


def _read_json(
    response,
) -> dict:
    
    raw = response.read(
        GOOGLE_TASKS_MAX_RESPONSE_BYTES + 1,
    )
    
    if len(
        raw,
    ) > GOOGLE_TASKS_MAX_RESPONSE_BYTES:
        
        raise ValueError(
            "Google Tasks response exceeded the configured size limit.",
        )
    
    if not raw:
        
        return {}
    
    payload = json.loads(
        raw.decode(
            "utf-8",
        ),
    )
    
    if not isinstance(
        payload,
        dict,
    ):
        
        raise ValueError(
            "Google Tasks returned an invalid response.",
        )
    
    return payload


def _call(
    method : str,
    url : str,
    payload : dict | None = None,
) -> dict:
    
    data = json.dumps(
        payload,
        ensure_ascii = False,
    ).encode(
        "utf-8",
    ) if payload is not None else None
    
    request = Request(
        url,
        data = data,
        headers = {
            "Authorization" : f"Bearer {_access_token()}",
            "Accept" : "application/json",
            **(
                {
                    "Content-Type" : "application/json",
                }
                if data is not None else {}
            ),
        },
        method = method,
    )
    
    try:
        
        with urlopen(
            request,
            timeout = GOOGLE_TASKS_TIMEOUT_SECONDS,
        ) as response:
            
            return _read_json(
                response,
            )
    
    except HTTPError as error:
        
        if error.code == 401:
            
            message = "Google OAuth credentials are invalid or expired."
        
        elif error.code == 403:
            
            message = "Google Tasks access is not granted. Re-run the local Google Workspace OAuth setup with Tasks access, and check that the Google Tasks API is enabled."
        
        elif error.code == 404:
            
            message = "The requested Google task list or task was not found."
        
        elif error.code == 429:
            
            message = "Google Tasks rate limit reached; try again later."
        
        else:
            
            message = f"Google Tasks returned HTTP {error.code}."
        
        raise RuntimeError(
            message,
        ) from error
    
    except URLError as error:
        
        raise RuntimeError(
            "Could not connect to Google Tasks.",
        ) from error


def _task_list_path(
    task_list_id : str,
) -> str:
    
    return f"{GOOGLE_TASKS_API_BASE_URL}/lists/{quote(task_list_id, safe = '@')}"


def _task_path(
    task_list_id : str,
    task_id : str,
) -> str:
    
    return f"{_task_list_path(task_list_id)}/tasks/{quote(task_id, safe = '')}"


def _due_timestamp(
    value : str,
) -> str:
    
    raw = value.strip()
    
    if not raw:
        
        return ""
    
    try:
        
        if "T" not in raw and " " not in raw:
            
            parsed_date = date.fromisoformat(
                raw,
            )
            
            parsed = datetime.combine(
                parsed_date,
                datetime.min.time(),
                tzinfo = timezone.utc,
            )
        
        else:
            
            parsed = datetime.fromisoformat(
                raw.replace(
                    "Z",
                    "+00:00",
                ),
            )
            
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                
                raise ValueError(
                    "Date-time due values must include a timezone offset.",
                )
            
            parsed = datetime.combine(
                parsed.date(),
                datetime.min.time(),
                tzinfo = timezone.utc,
            )
        
        return parsed.isoformat(
            timespec = "milliseconds",
        ).replace(
            "+00:00",
            "Z",
        )
    
    except ValueError as error:
        
        raise ValueError(
            "Due date must be YYYY-MM-DD or a timezone-aware ISO date-time.",
        ) from error


def list_google_task_lists(
    limit : int = 20,
) -> str:
    
    if not _configured():
        
        return _json(
            False,
            "not_configured",
            required_environment = [
                "GOOGLE_CALENDAR_CLIENT_ID",
                "GOOGLE_CALENDAR_CLIENT_SECRET",
                "GOOGLE_CALENDAR_REFRESH_TOKEN",
            ],
        )
    
    limit = max(
        1,
        min(
            int(
                limit,
            ),
            50,
        ),
    )
    
    params = urlencode(
        {
            "maxResults" : str(
                limit,
            ),
            "fields" : "items(id,title,updated),nextPageToken",
        },
    )
    
    url = f"{GOOGLE_TASKS_API_BASE_URL}/users/@me/lists?{params}"
    
    try:
        
        result = _call(
            "GET",
            url,
        )
        
        lists = result.get(
            "items",
            [],
        )
        
        if not isinstance(
            lists,
            list,
        ):
            
            return _json(
                False,
                "invalid_response",
                error = "Google Tasks returned an invalid task-list collection.",
            )
        
        return _json(
            True,
            "listed",
            task_lists = lists[:limit],
            count = min(
                len(
                    lists,
                ),
                limit,
            ),
            has_more = bool(
                result.get(
                    "nextPageToken",
                ),
            ),
        )
    
    except (HTTPError, OSError, RuntimeError, ValueError, json.JSONDecodeError) as error:
        
        logger.warning(
            "Google Tasks list request failed: %s",
            type(
                error,
            ).__name__,
        )
        
        return _json(
            False,
            "request_failed",
            error = str(
                error,
            ),
        )


def list_google_tasks(
    task_list_id : str = "@default",
    include_completed : bool = False,
    limit : int = 25,
) -> str:
    
    if not _configured():
        
        return _json(
            False,
            "not_configured",
            required_environment = [
                "GOOGLE_CALENDAR_CLIENT_ID",
                "GOOGLE_CALENDAR_CLIENT_SECRET",
                "GOOGLE_CALENDAR_REFRESH_TOKEN",
            ],
        )
    
    if not task_list_id.strip() or len(
        task_list_id,
    ) > 200 or any(character in task_list_id
                                                                  for character in "\r\n"):
        
        return _json(
            False,
            "invalid_task_list_id",
            error = "task_list_id must be a valid Google task-list ID.",
        )
    
    limit = max(
        1,
        min(
            int(
                limit,
            ),
            GOOGLE_TASKS_MAX_RESULTS,
        ),
    )
    
    params = urlencode(
        {
            "maxResults" : str(
                limit,
            ),
            "showCompleted" : str(
                include_completed,
            ).lower(),
            "showHidden" : str(
                include_completed,
            ).lower(),
            "showDeleted" : "false",
            "fields" : "items(id,title,notes,due,status,completed,updated,webViewLink),nextPageToken",
        },
    )
    
    url = f"{_task_list_path(task_list_id)}/tasks?{params}"
    
    try:
        
        result = _call(
            "GET",
            url,
        )
        
        tasks = result.get(
            "items",
            [],
        )
        
        if not isinstance(
            tasks,
            list,
        ):
            
            return _json(
                False,
                "invalid_response",
                error = "Google Tasks returned an invalid task collection.",
            )
        
        return _json(
            True,
            "listed",
            task_list_id = task_list_id,
            tasks = tasks[:limit],
            count = min(
                len(
                    tasks,
                ),
                limit,
            ),
            has_more = bool(
                result.get(
                    "nextPageToken",
                ),
            ),
        )
    
    except (HTTPError, OSError, RuntimeError, ValueError, json.JSONDecodeError) as error:
        
        logger.warning(
            "Google Tasks list request failed: %s",
            type(
                error,
            ).__name__,
        )
        
        return _json(
            False,
            "request_failed",
            error = str(
                error,
            ),
        )


def create_google_task(
    title : str,
    notes : str = "",
    due_date : str = "",
    task_list_id : str = "@default",
) -> str:
    
    clean_title = " ".join(
        title.split(),
    )
    
    clean_notes = notes.strip()
    
    if not clean_title or len(
        clean_title,
    ) > GOOGLE_TASKS_MAX_TITLE_LENGTH:
        
        return _json(
            False,
            "invalid_title",
            error = "Task title must contain 1 to 200 characters.",
        )
    
    if len(
        clean_notes,
    ) > GOOGLE_TASKS_MAX_NOTES_LENGTH:
        
        return _json(
            False,
            "notes_too_long",
            error = "Task notes exceed 1,000 characters.",
        )
    
    if not task_list_id.strip() or len(
        task_list_id,
    ) > 200 or any(character in task_list_id
                                                                  for character in "\r\n"):
        
        return _json(
            False,
            "invalid_task_list_id",
            error = "task_list_id must be a valid Google task-list ID.",
        )
    
    try:
        
        payload = {
            "title" : clean_title,
        }
        
        if clean_notes:
            
            payload["notes"] = clean_notes
        
        if due_date.strip():
            
            payload["due"] = _due_timestamp(
                due_date,
            )
        
        task = _call(
            "POST",
            f"{_task_list_path(task_list_id)}/tasks",
            payload,
        )
        
        return _json(
            True,
            "created",
            task = task,
            task_list_id = task_list_id,
        )
    
    except (HTTPError, OSError, RuntimeError, ValueError, json.JSONDecodeError) as error:
        
        logger.warning(
            "Google Tasks create request failed: %s",
            type(
                error,
            ).__name__,
        )
        
        return _json(
            False,
            "create_failed",
            error = str(
                error,
            ),
        )


def update_google_task(
    task_id : str,
    task_list_id : str = "@default",
    title : str | None = None,
    notes : str | None = None,
    due_date : str | None = None,
) -> str:
    
    if not task_id.strip() or len(
        task_id,
    ) > 200 or any(character in task_id
                                                        for character in "\r\n"):
        
        return _json(
            False,
            "invalid_task_id",
            error = "task_id must be a valid Google task ID.",
        )
    
    if not task_list_id.strip() or len(
        task_list_id,
    ) > 200 or any(character in task_list_id
                                                                  for character in "\r\n"):
        
        return _json(
            False,
            "invalid_task_list_id",
            error = "task_list_id must be a valid Google task-list ID.",
        )
    
    payload : dict[
        str,
        object
    ] = {}
    
    if title is not None:
        
        clean_title = " ".join(
            title.split(),
        )
        
        if not clean_title or len(
            clean_title,
        ) > GOOGLE_TASKS_MAX_TITLE_LENGTH:
            
            return _json(
                False,
                "invalid_title",
                error = "Task title must contain 1 to 200 characters.",
            )
        
        payload["title"] = clean_title
    
    if notes is not None:
        
        clean_notes = notes.strip()
        
        if len(
            clean_notes,
        ) > GOOGLE_TASKS_MAX_NOTES_LENGTH:
            
            return _json(
                False,
                "notes_too_long",
                error = "Task notes exceed 1,000 characters.",
            )
        
        payload["notes"] = clean_notes
    
    if due_date is not None:
        
        try:
            
            payload["due"] = _due_timestamp(
                due_date,
            ) if due_date.strip() else None
        
        except ValueError as error:
            
            return _json(
                False,
                "invalid_due_date",
                error = str(
                    error,
                ),
            )
    
    if not payload:
        
        return _json(
            False,
            "no_changes",
            error = "Provide at least one field to update.",
        )
    
    try:
        
        task = _call(
            "PATCH",
            _task_path(
                task_list_id,
                task_id,
            ),
            payload,
        )
        
        return _json(
            True,
            "updated",
            task = task,
            task_list_id = task_list_id,
        )
    
    except (HTTPError, OSError, RuntimeError, ValueError, json.JSONDecodeError) as error:
        
        logger.warning(
            "Google Tasks update request failed: %s",
            type(
                error,
            ).__name__,
        )
        
        return _json(
            False,
            "update_failed",
            error = str(
                error,
            ),
        )


def set_google_task_status(
    task_id : str,
    task_list_id : str = "@default",
    completed : bool = True,
) -> str:
    
    if not task_id.strip() or len(
        task_id,
    ) > 200 or any(character in task_id
                                                        for character in "\r\n"):
        
        return _json(
            False,
            "invalid_task_id",
            error = "task_id must be a valid Google task ID.",
        )
    
    if not task_list_id.strip() or len(
        task_list_id,
    ) > 200 or any(character in task_list_id
                                                                  for character in "\r\n"):
        
        return _json(
            False,
            "invalid_task_list_id",
            error = "task_list_id must be a valid Google task-list ID.",
        )
    
    payload : dict[
        str,
        object
    ] = {
        "status" : "completed" if completed else "needsAction",
    }
    
    payload["completed"] = datetime.now(
        timezone.utc,
    ).isoformat(
        timespec = "milliseconds",
    ).replace(
        "+00:00",
        "Z",
    ) if completed else None
    
    try:
        
        task = _call(
            "PATCH",
            _task_path(
                task_list_id,
                task_id,
            ),
            payload,
        )
        
        return _json(
            True,
            "completed" if completed else "reopened",
            task = task,
            task_list_id = task_list_id,
        )
    
    except (HTTPError, OSError, RuntimeError, ValueError, json.JSONDecodeError) as error:
        
        logger.warning(
            "Google Tasks status request failed: %s",
            type(
                error,
            ).__name__,
        )
        
        return _json(
            False,
            "status_change_failed",
            error = str(
                error,
            ),
        )


def delete_google_task(
    task_id : str,
    task_list_id : str = "@default",
) -> str:
    
    if not task_id.strip() or len(
        task_id,
    ) > 200 or any(character in task_id
                                                        for character in "\r\n"):
        
        return _json(
            False,
            "invalid_task_id",
            error = "task_id must be a valid Google task ID.",
        )
    
    if not task_list_id.strip() or len(
        task_list_id,
    ) > 200 or any(character in task_list_id
                                                                  for character in "\r\n"):
        
        return _json(
            False,
            "invalid_task_list_id",
            error = "task_list_id must be a valid Google task-list ID.",
        )
    
    try:
        
        _call(
            "DELETE",
            _task_path(
                task_list_id,
                task_id,
            ),
        )
        
        return _json(
            True,
            "deleted",
            task_id = task_id,
            task_list_id = task_list_id,
        )
    
    except (HTTPError, OSError, RuntimeError, ValueError, json.JSONDecodeError) as error:
        
        logger.warning(
            "Google Tasks delete request failed: %s",
            type(
                error,
            ).__name__,
        )
        
        return _json(
            False,
            "delete_failed",
            error = str(
                error,
            ),
        )
