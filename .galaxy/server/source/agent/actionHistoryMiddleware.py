"""Non-blocking LangChain middleware that records redacted tool-call history."""

import json
import time
from datetime import datetime, timezone

from langchain.agents.middleware import AgentMiddleware

from source.memory.toolActionHistory import record_tool_action
from source.utils.logger import logger


def _tool_details(
    request,
) -> tuple[
    str,
    dict,
    str
]:

    call = getattr(
        request,
        "tool_call",
        {},
    ) or {}

    tool_name = str(
        call.get(
            "name",
        ) or getattr(
            getattr(
                request,
                "tool",
                None,
            ),
            "name",
            "unknown_tool",
        ),
    )

    arguments = call.get(
        "args",
        {},
    )

    return tool_name, arguments if isinstance(
        arguments,
        dict,
    ) else {
        "value" : arguments,
    }, datetime.now(
        timezone.utc,
    ).isoformat(
        timespec = "milliseconds",
    )


def _response_status(
    response,
) -> str:

    if getattr(
        response,
        "status",
        None,
    ) == "error":

        return "error"

    content = getattr(
        response,
        "content",
        None,
    )

    if isinstance(
        content,
        str,
    ):

        try:

            parsed = json.loads(
                content,
            )

            if isinstance(
                parsed,
                dict,
            ) and parsed.get(
                "success",
            ) is False:

                return "failed"

        except (TypeError, ValueError):

            pass

    return "success"


def _save(
    tool_name : str,
    arguments : dict,
    status : str,
    started_at : str,
    started_clock : float,
    error : str = "",
) -> None:

    try:

        record_tool_action(
            tool_name = tool_name,
            arguments = arguments,
            status = status,
            started_at = started_at,
            duration_ms = (time.perf_counter() - started_clock) * 1000,
            error_summary = error,
        )

    except Exception:

        # Auditing must never turn a completed tool call into an agent failure.
        logger.exception(
            "Could not persist tool action history",
        )


class ActionHistoryMiddleware(AgentMiddleware):

    def wrap_tool_call(
        self,
        request,
        handler,
    ):

        tool_name, arguments, started_at = _tool_details(
            request,
        )

        started_clock = time.perf_counter()

        try:

            response = handler(
                request,
            )

        except Exception as exception:

            _save(
                tool_name,
                arguments,
                "error",
                started_at,
                started_clock,
                type(
                    exception,
                ).__name__,
            )

            raise

        _save(
            tool_name,
            arguments,
            _response_status(
                response,
            ),
            started_at,
            started_clock,
        )

        return response

    async def awrap_tool_call(
        self,
        request,
        handler,
    ):

        tool_name, arguments, started_at = _tool_details(
            request,
        )

        started_clock = time.perf_counter()

        try:

            response = await handler(
                request,
            )

        except Exception as exception:

            _save(
                tool_name,
                arguments,
                "error",
                started_at,
                started_clock,
                type(
                    exception,
                ).__name__,
            )

            raise

        _save(
            tool_name,
            arguments,
            _response_status(
                response,
            ),
            started_at,
            started_clock,
        )

        return response
