import asyncio
from urllib.parse import urlparse

from fastapi import WebSocket, WebSocketDisconnect
from langchain.messages import AIMessageChunk, ToolMessage

from source.agent.agent import getAgent
from source.memory.agentMemory import (
    loadMessagesFromAgentMemory,
    saveMessagesInAgentMemory,
)
from source.memory.chatHistoryMemory import loadChat, saveMessage
from source.security.permissionBridge import (
    WebSocketPermissionBroker,
    set_active_permission_broker,
)
from source.terminal.ui.modelChangeDialog import isModelLimitError
from source.tools.features.imageGeneration import extract_image_ids
from source.utils.logger import logger

_AGENT_TURN_LOCK : asyncio.Lock = asyncio.Lock()
_MAX_CONTEXT_MESSAGES = 40
_MAX_PROMPT_LENGTH = 20_000


def _local_origin(origin : str | None) -> bool:

    if not origin:

        return True  # Native desktop clients may omit Origin.

    parsed = urlparse(url = origin)

    return parsed.scheme in {"http", "https"} and parsed.hostname in {
        "localhost",
        "127.0.0.1",
        "::1",
    }


def _chat_context(chat_id : int | None, prompt : str) -> list[dict[str, str]]:

    if chat_id is None:

        history = loadMessagesFromAgentMemory(messageLimit = _MAX_CONTEXT_MESSAGES)

        return [{"role" : item["role"], "content" : item["content"]} for item in history]

    chat = loadChat(chatId = chat_id, messageLimit = _MAX_CONTEXT_MESSAGES)

    if chat is None:

        raise ValueError("The requested chat does not exist.")

    history = chat["messages"]

    messages = [{"role" : item["role"], "content" : item["content"]} for item in history]

    if (not messages or messages[-1]["role"] != "user" or messages[-1]["content"] != prompt):

        saveMessage(chatId = chat_id, role = "user", content = prompt)

        messages.append({"role" : "user", "content" : prompt})

    return messages


async def _receive_messages(
    websocket : WebSocket,
    broker : WebSocketPermissionBroker,
    queue : asyncio.Queue[dict | None],
) -> None:

    try:

        while True:

            data = await websocket.receive_json()

            if not isinstance(data, dict):

                continue

            if data.get("type") == "permission_response":

                payload = data.get("payload")

                if isinstance(payload, dict):

                    broker.resolve(payload)

                continue

            await queue.put(item = data)

    except WebSocketDisconnect:

        await queue.put(None)

    finally:

        broker.close()


async def agentWebSocketController(webSocket : WebSocket) -> None:

    if not _local_origin(origin = webSocket.headers.get("origin")):

        await webSocket.close(code = 1008, reason = "Untrusted browser origin")

        return

    await webSocket.accept()

    logger.info("WebSocket client connected")

    broker = WebSocketPermissionBroker(websocket = webSocket)

    incoming : asyncio.Queue[dict | None] = asyncio.Queue()

    receiver = asyncio.create_task(
        coro = _receive_messages(websocket = webSocket, broker = broker, queue = incoming))

    try:

        while True:

            data = await incoming.get()

            if data is None:

                break

            prompt = data.get("content", "")

            if not isinstance(prompt, str) or not prompt.strip():

                continue

            prompt = prompt.strip()

            if len(prompt) > _MAX_PROMPT_LENGTH:

                await broker.send_json(payload = {
                    "type" : "error",
                    "payload" : {
                        "message" : "Prompt is too long."
                    },
                })

                continue

            chat_id = data.get("chat_id")

            if chat_id is not None and (not isinstance(chat_id, int) or chat_id < 1):

                await broker.send_json(payload = {
                    "type" : "error",
                    "payload" : {
                        "message" : "Invalid chat_id."
                    },
                })

                continue

            async with _AGENT_TURN_LOCK:

                set_active_permission_broker(broker = broker)

                try:

                    messages = _chat_context(chat_id = chat_id, prompt = prompt)

                    if chat_id is None:

                        messages.append({"role" : "user", "content" : prompt})

                    await broker.send_json(payload = {
                        "type" : "state_change",
                        "payload" : {
                            "state" : "thinking"
                        },
                    })

                    answer_parts : list[str] = []
                    generated_image_ids : list[str] = []

                    try:

                        async for token, _metadata in getAgent().astream({"messages" : messages},
                                                                         stream_mode = "messages"):

                            if isinstance(token, ToolMessage):

                                # Tool results carry generated-image IDs separately from visible text.
                                generated_image_ids.extend(extract_image_ids(value = token.content))

                                continue

                            if not isinstance(token, AIMessageChunk):

                                continue

                            content = token.content

                            chunks = ([content] if isinstance(content, str) else ([
                                block.get("text", "") for block in content
                                if isinstance(block, dict) and block.get("type") == "text"
                            ] if isinstance(content, list) else []))

                            for chunk in chunks:

                                if chunk:

                                    answer_parts.append(chunk)

                                    await broker.send_json(payload = {
                                        "type" : "text_delta",
                                        "payload" : {
                                            "content" : chunk
                                        },
                                    })

                        answer = "".join(answer_parts)

                        for image_id in dict.fromkeys(generated_image_ids):

                            marker = f"[[GALAXY_IMAGE : {image_id}]]"

                            if marker not in answer:

                                # Store the marker for chat history while sending a typed image event to Flutter.
                                answer += f"\n{marker}"

                            await broker.send_json(payload = {
                                "type" : "image_result",
                                "payload" : {
                                    "image_id" : image_id
                                },
                            })

                        if chat_id is None:

                            saveMessagesInAgentMemory(role = "user", content = prompt)

                            saveMessagesInAgentMemory(role = "assistant", content = answer)

                        elif answer:

                            saveMessage(chatId = chat_id, role = "assistant", content = answer)

                        await broker.send_json(payload = {
                            "type" : "state_change",
                            "payload" : {
                                "state" : "completed"
                            },
                        })
                        await broker.send_json(payload = {"type" : "done", "payload" : {}})

                    except Exception as error:

                        logger.exception("WebSocket agent turn failed: %s", error)
                        await broker.send_json(payload = {
                            "type" : "state_change",
                            "payload" : {
                                "state" : "error"
                            },
                        })
                        await broker.send_json(
                            payload = {
                                "type" : "error",
                                "payload" : {
                                    "code" : ("MODEL_LIMIT_REACHED"
                                             if isModelLimitError(error) else "AGENT_ERROR"),
                                    "message" : (
                                        "Model limit reached. Please switch to another model."
                                        if isModelLimitError(
                                            error) else "AI Agent failed to generate a response."),
                                },
                            })

                except ValueError as error:

                    await broker.send_json(payload = {
                        "type" : "error",
                        "payload" : {
                            "message" : str(error)
                        }
                    })
                except Exception as error:

                    logger.exception("Could not prepare agent turn: %s", error)
                    await broker.send_json({
                        "type" : "error",
                        "payload" : {
                            "code" : "AGENT_ERROR",
                            "message" : "Could not prepare this agent turn.",
                        },
                    })
                finally:

                    set_active_permission_broker(broker = None)

    except WebSocketDisconnect:

        logger.info("WebSocket client disconnected")
        
    finally:

        set_active_permission_broker(broker = None)

        broker.close()
        receiver.cancel()
        
        await asyncio.gather(receiver, return_exceptions = True)
