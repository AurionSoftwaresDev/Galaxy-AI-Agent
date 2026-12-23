"""WebSocket transport for streamed assistant turns and desktop approvals."""

import asyncio
import ipaddress
import re
from urllib.parse import urlparse

import httpx
from fastapi import WebSocket, WebSocketDisconnect
from langchain.messages import AIMessageChunk, ToolMessage

from source.agent.agent import getAgent, getCurrentProviderAndModel
from source.memory.agentMemory import (
    loadMessagesFromAgentMemory,
    saveMessagesInAgentMemory,
)
from source.memory.chatHistoryMemory import loadChat, saveMessage
from source.security.localApiAuth import has_valid_local_api_token
from source.security.requestLimiter import allow_request, principal_id
from source.security.permissionBridge import (
    WebSocketPermissionBroker,
    set_active_permission_broker,
)
from source.terminal.ui.modelChangeDialog import isModelLimitError
from source.tools.features.imageGeneration import extract_image_ids
from source.utils.logger import logger

_AGENT_TURN_LOCK = asyncio.Lock()
_MAX_CONTEXT_MESSAGES = 40
_MAX_PROMPT_LENGTH = 20_000


def _local_origin(
    origin : str | None,
) -> bool:

    if not origin:

        return True  # Native desktop clients may omit Origin.

    parsed = urlparse(
        origin,
    )

    return parsed.scheme in {
        "http",
        "https",
    } and parsed.hostname in {
        "localhost",
        "127.0.0.1",
        "::1",
    }


def _chat_context(
    chat_id : int | None,
    prompt : str,
) -> list[
    dict[
        str,
        str
    ]
]:

    if chat_id is None:

        history = loadMessagesFromAgentMemory(
            messageLimit = _MAX_CONTEXT_MESSAGES,
        )

        return [{
            "role" : item["role"],
            "content" : item["content"],
        } for item in history]

    chat = loadChat(
        chatId = chat_id,
        messageLimit = _MAX_CONTEXT_MESSAGES,
    )

    if chat is None:

        raise ValueError(
            "The requested chat does not exist.",
        )

    messages = [{
        "role" : item["role"],
        "content" : item["content"],
    } for item in chat["messages"]]

    if not messages or messages[-1]["role"] != "user" or messages[-1]["content"] != prompt:

        saveMessage(
            chatId = chat_id,
            role = "user",
            content = prompt,
        )

        messages.append(
            {
                "role" : "user",
                "content" : prompt,
            },
        )

    return messages


def _validated_prompt(
    data : dict,
) -> tuple[
    str,
    int | None
] | None:

    prompt = data.get(
        "content",
        "",
    )

    if not isinstance(
        prompt,
        str,
    ) or not prompt.strip():

        return None

    prompt = prompt.strip()

    if len(
        prompt,
    ) > _MAX_PROMPT_LENGTH:

        raise ValueError(
            "Prompt is too long.",
        )

    chat_id = data.get(
        "chat_id",
    )

    if chat_id is not None and (
        not isinstance(
            chat_id,
            int,
        ) or
        chat_id < 1
    ):

        raise ValueError(
            "Invalid chat_id.",
        )

    return prompt, chat_id


async def _send_error(
    broker : WebSocketPermissionBroker,
    message : str,
    code : str | None = None,
) -> None:

    payload = {
        "message" : message,
    }

    if code:

        payload["code"] = code

    await broker.send_json(
        payload = {
            "type" : "error",
            "payload" : payload,
        },
    )


async def _stream_turn(
    messages : list[
        dict[
            str,
            str
        ]
    ],
    broker : WebSocketPermissionBroker,
    interrupt_event : asyncio.Event,
) -> tuple[
    str,
    list[str],
    bool
]:

    answer_parts : list[str] = []

    image_ids : list[str] = []

    reported_tool_names : set[str] = set()

    async for token, _metadata in getAgent().astream(
        {
            "messages" : messages,
        },
        stream_mode = "messages",
    ):

        if interrupt_event.is_set():

            break

        if isinstance(
            token,
            ToolMessage,
        ):
            
            source_domains = (
                _extract_source_domains(
                    token.content,
                )
                if token.name in {
                    "deep_search",
                    "fetching_news",
                } else []
            )

            await broker.send_json(
                payload = {
                    "type" : "tool_activity",
                    "payload" : {
                        "tool_name" : token.name or "tool",
                        "status" : "completed",
                        "source_domains" : source_domains,
                    },
                },
            )

            image_ids.extend(
                extract_image_ids(
                    value = token.content,
                ),
            )

            continue

        if not isinstance(
            token,
            AIMessageChunk,
        ):

            continue

        await _send_tool_start_events(
            token,
            reported_tool_names,
            broker,
        )

        for text in _text_chunks(
            token.content,
        ):

            answer_parts.append(
                text,
            )

            await broker.send_json(
                payload = {
                    "type" : "text_delta",
                    "payload" : {
                        "content" : text,
                    },
                },
            )

    return "".join(
        answer_parts,
    ), image_ids, interrupt_event.is_set()


def _extract_source_domains(
    content,
) -> list[str]:
    
    """Return a few safe hostnames from a tool result for UI source badges."""
    
    if isinstance(
        content,
        str,
    ):
        
        text = content
    
    elif isinstance(
        content,
        list,
    ):
        
        text = " ".join(
            block.get(
            "text",
            "",
        ) for block in content
            if isinstance(
            block,
            dict,
        ) and isinstance(
            block.get(
                "text",
            ),
            str,
        ))
    
    else:
        
        return []

    domains = []
    
    for raw_url in re.findall(
        r"https?://[^\s\"'<>]+",
        text,
    ):
        
        try:
            
            hostname = (
                urlparse(
                    raw_url.rstrip(
                        ".,;)]}",
                    ),
                ).hostname or
                ""
            ).lower().rstrip(
                ".",
            )
        
        except ValueError:
            
            continue
        
        try:
            
            ipaddress.ip_address(
                hostname,
            )
            
            continue
        
        except ValueError:
            
            pass
        
        if (
            "." in hostname and
            hostname not in {
                "localhost",
                "localhost.localdomain",
            } and
            re.fullmatch(
                r"[a-z0-9.-]{1,253}",
                hostname,
            ) and
            hostname not in domains
        ):
            
            domains.append(
                hostname,
            )
        
        if len(
            domains,
        ) == 6:
            
            break
    
    return domains


async def _send_tool_start_events(
    token : AIMessageChunk,
    reported_names : set[str],
    broker : WebSocketPermissionBroker,
) -> None:

    for chunk in token.tool_call_chunks:

        name = chunk.get(
            "name",
        )

        if not name or name in reported_names:

            continue

        reported_names.add(
            name,
        )

        await broker.send_json(
            payload = {
                "type" : "tool_activity",
                "payload" : {
                    "tool_name" : name,
                    "status" : "running",
                },
            },
        )


def _text_chunks(
    content,
) -> list[str]:

    if isinstance(
        content,
        str,
    ):

        return [
            content,
        ] if content else []

    if not isinstance(
        content,
        list,
    ):

        return []

    return [
        block["text"] for block in content if isinstance(
        block,
        dict,
    )
        and block.get(
        "type",
    ) == "text" and isinstance(
        block.get(
            "text",
        ),
        str,
    ) and block["text"]
    ]


async def _finish_interrupted_turn(
    broker : WebSocketPermissionBroker,
) -> None:

    await broker.send_json(
        payload = {
            "type" : "state_change",
            "payload" : {
                "state" : "interrupted",
            },
        },
    )

    await broker.send_json(
        payload = {
            "type" : "done",
            "payload" : {},
        },
    )


async def _send_generated_images(
    answer : str,
    image_ids : list[str],
    broker : WebSocketPermissionBroker,
) -> str:

    for image_id in dict.fromkeys(
        image_ids,
    ):

        marker = f"[[GALAXY_IMAGE : {image_id}]]"

        if marker not in answer:

            answer += f"\n{marker}"

        await broker.send_json(
            payload = {
                "type" : "image_result",
                "payload" : {
                    "image_id" : image_id,
                },
            },
        )

    return answer


def _save_turn(
    chat_id : int | None,
    prompt : str,
    answer : str,
) -> None:

    if chat_id is None:

        saveMessagesInAgentMemory(
            role = "user",
            content = prompt,
        )

        saveMessagesInAgentMemory(
            role = "assistant",
            content = answer,
        )

    elif answer:

        saveMessage(
            chatId = chat_id,
            role = "assistant",
            content = answer,
        )


async def _process_turn(
    data : dict,
    broker : WebSocketPermissionBroker,
    interrupt_event : asyncio.Event,
) -> None:

    try:

        validated = _validated_prompt(
            data,
        )

    except ValueError as error:

        await _send_error(
            broker,
            str(
                error,
            ),
        )

        return

    if validated is None:

        return

    prompt, chat_id = validated

    client_host = broker.websocket.client.host if broker.websocket.client else "unknown-local-client"
    identity = principal_id(
        broker.websocket.headers.get("authorization"),
        client_host,
    )
    allowed, retry_after = allow_request(
        identity,
        "agent-turn",
        12,
    )
    if not allowed:
        await broker.send_json(
            {
                "type" : "error",
                "payload" : {
                    "message": "Galaxy request limit reached. Please wait and try again.",
                    "code" : "RATE_LIMITED",
                    "retry_after_seconds" : retry_after,
                },
            },
        )
        return

    async with _AGENT_TURN_LOCK:

        interrupt_event.clear()

        set_active_permission_broker(
            broker = broker,
        )

        try:

            await _run_agent_turn(
                prompt,
                chat_id,
                broker,
                interrupt_event,
            )

        except ValueError as error:

            await _send_error(
                broker,
                str(
                    error,
                ),
            )

        except Exception as error:

            logger.exception(
                "Could not prepare agent turn: %s",
                error,
            )

            await _send_error(
                broker,
                "Could not prepare this agent turn.",
                "AGENT_ERROR",
            )

        finally:

            set_active_permission_broker(
                broker = None,
            )


async def _run_agent_turn(
    prompt : str,
    chat_id : int | None,
    broker : WebSocketPermissionBroker,
    interrupt_event : asyncio.Event,
) -> None:

    messages = _chat_context(
        chat_id,
        prompt,
    )

    if chat_id is None:

        messages.append(
            {
                "role" : "user",
                "content" : prompt,
            },
        )

    await broker.send_json(
        payload = {
            "type" : "state_change",
            "payload" : {
                "state" : "thinking",
            },
        },
    )

    try:

        answer, image_ids, interrupted = await _stream_turn(
            messages,
            broker,
            interrupt_event,
        )

        if interrupted:

            await _finish_interrupted_turn(
                broker,
            )

            return

        answer = await _send_generated_images(
            answer,
            image_ids,
            broker,
        )

        _save_turn(
            chat_id,
            prompt,
            answer,
        )

        await broker.send_json(
            payload = {
                "type" : "state_change",
                "payload" : {
                    "state" : "completed",
                },
            },
        )

        await broker.send_json(
            payload = {
                "type" : "done",
                "payload" : {},
            },
        )

    except Exception as error:
        
        if isModelLimitError(
            error,
        ):
            
            logger.error(
                "WebSocket model limit reached: %s",
                error,
            )
            
            message = "Model limit reached. Please switch to another model."
            
            code = "MODEL_LIMIT_REACHED"
        
        elif isinstance(
            error,
            httpx.ConnectError,
        ):
            
            provider_name, _, _ = getCurrentProviderAndModel()
            
            logger.error(
                "WebSocket could not connect to the %s model provider.",
                provider_name,
            )
            
            if provider_name == "Ollama":
                
                message = ("Could not connect to Ollama. Start Ollama and check its "
                           "configured address, or select another provider, then retry.")
            
            else:
                
                message = (f"Could not connect to the {provider_name} model provider. "
                           "Check its network connection, then retry or select another provider.")
            
            code = "PROVIDER_CONNECTION_ERROR"
        
        else:
            
            logger.exception(
                "WebSocket agent turn failed: %s",
                error,
            )
            
            message = "AI Agent failed to generate a response."
            
            code = "AGENT_ERROR"

        await _send_error(
            broker,
            message,
            code,
        )


async def _receive_messages(
    websocket : WebSocket,
    broker : WebSocketPermissionBroker,
    queue : asyncio.Queue[dict | None],
    interrupt_event : asyncio.Event,
) -> None:

    try:

        while True:

            data = await websocket.receive_json()

            client_host = websocket.client.host if websocket.client else "unknown-local-client"
            identity = principal_id(
                websocket.headers.get("authorization"),
                client_host,
            )
            allowed, _retry_after = allow_request(
                identity,
                "websocket-message",
                120,
            )
            if not allowed:
                await queue.put(None)
                await websocket.close(
                    code = 1013,
                    reason = "Galaxy request limit reached",
                )
                return

            if not isinstance(
                data,
                dict,
            ):

                continue

            if data.get(
                "type",
            ) == "permission_response":

                payload = data.get(
                    "payload",
                )

                if isinstance(
                    payload,
                    dict,
                ):

                    broker.resolve(
                        payload,
                    )

                continue

            if data.get(
                "type",
            ) == "interrupt":

                interrupt_event.set()

                continue

            await queue.put(
                data,
            )

    except WebSocketDisconnect:

        await queue.put(
            None,
        )

    finally:

        broker.close()


async def agentWebSocketController(
    webSocket : WebSocket,
) -> None:

    if not has_valid_local_api_token(
        webSocket.headers.get("authorization"),
    ):

        await webSocket.close(
            code = 1008,
            reason = "Local API authentication required",
        )

        return

    if not _local_origin(
        webSocket.headers.get(
            "origin",
        ),
    ):

        await webSocket.close(
            code = 1008,
            reason = "Untrusted browser origin",
        )

        return

    await webSocket.accept()

    logger.info(
        "WebSocket client connected",
    )

    broker = WebSocketPermissionBroker(
        websocket = webSocket,
    )

    incoming : asyncio.Queue[dict | None] = asyncio.Queue()

    interrupt_event = asyncio.Event()

    receiver = asyncio.create_task(
        _receive_messages(
            webSocket,
            broker,
            incoming,
            interrupt_event,
        ),
    )

    try:

        while True:

            data = await incoming.get()

            if data is None:

                break

            await _process_turn(
                data,
                broker,
                interrupt_event,
            )

    except WebSocketDisconnect:

        logger.info(
            "WebSocket client disconnected",
        )

    finally:

        set_active_permission_broker(
            broker = None,
        )

        broker.close()

        receiver.cancel()

        await asyncio.gather(
            receiver,
            return_exceptions = True,
        )
