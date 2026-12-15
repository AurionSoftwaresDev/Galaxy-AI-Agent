from fastapi import Response, status
from langchain.messages import HumanMessage

from source.agent.agent import getAgent
from source.controllers.serverControllers.agentWebSocketController import (
    _AGENT_TURN_LOCK,
    _MAX_CONTEXT_MESSAGES,
)
from source.memory.agentMemory import (
    loadMessagesFromAgentMemory,
    saveMessagesInAgentMemory,
)
from source.memory.chatHistoryMemory import loadChat, saveMessage
from source.models.serverModels.agentRequestModel import AgentRequestModel
from source.tools.features.imageGeneration import (
    IMAGE_MARKER_PATTERN,
    extract_image_ids,
)


async def agentRequestResponse(
    userRequest : AgentRequestModel, 
    response : Response
) -> str | dict[str, str | int]:

    userPrompt = userRequest.prompt

    if not userPrompt.strip():

        response.status_code = status.HTTP_400_BAD_REQUEST

        return {
            "Status": 400,
            "Error": "Prompt Is Empty"
        }

    if len(userPrompt) > 20_000:

        response.status_code = status.HTTP_413_REQUEST_ENTITY_TOO_LARGE

        return {"Status": 413, "Error": "Prompt is too long."}

    async with _AGENT_TURN_LOCK:

        if userRequest.chat_id is not None:

            chat = loadChat(
                chatId = userRequest.chat_id,
                messageLimit = _MAX_CONTEXT_MESSAGES,
            )

            if chat is None:

                response.status_code = status.HTTP_404_NOT_FOUND

                return {"Status": 404, "Error": "The requested chat does not exist."}

            history = chat["messages"]

            messages = [{"role": item["role"], "content": item["content"]} for item in history]

            if not messages or messages[-1]["role"] != "user" or messages[-1]["content"] != userPrompt:

                saveMessage(chatId = userRequest.chat_id, role = "user", content = userPrompt)

                messages.append({"role": "user", "content": userPrompt})
        else:

            oldHistory = loadMessagesFromAgentMemory(messageLimit = _MAX_CONTEXT_MESSAGES)
            
            messages = [
                {"role": item["role"], "content": item["content"]}
                for item in oldHistory
            ]
            messages.append(HumanMessage(content = userPrompt))

        agentResponse = await getAgent().ainvoke({"messages": messages})

        finalAgentResponse = agentResponse["messages"][-1].content
        # Only inspect this turn's new messages so old image references are not replayed.
        image_ids = list(dict.fromkeys(
            image_id
            for message in agentResponse["messages"][len(messages):]
            for image_id in extract_image_ids(getattr(message, "content", ""))
        ))
        for image_id in image_ids:

            marker = f"[[GALAXY_IMAGE:{image_id}]]"
            if marker not in finalAgentResponse:

                finalAgentResponse += f"\n{marker}"

        response_text = IMAGE_MARKER_PATTERN.sub("", finalAgentResponse).strip()

        if userRequest.chat_id is None:

            saveMessagesInAgentMemory("user", userPrompt)

            saveMessagesInAgentMemory("assistant", finalAgentResponse)

        elif finalAgentResponse:
            
            saveMessage(chatId=userRequest.chat_id, role="assistant", content=finalAgentResponse)

    response.status_code = status.HTTP_201_CREATED

    return {
        "status": 201,
        "response": response_text,
        "images": image_ids,
    }
