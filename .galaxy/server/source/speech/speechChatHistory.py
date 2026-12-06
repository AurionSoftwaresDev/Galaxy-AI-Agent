"""
    Saves approved speech turns through the project's existing Chat History
    functions (source/memory/chatHistoryMemory.py) - the same ones the
    /chats API uses. No new storage is created here.
"""

import sqlite3
from datetime import datetime

from source.memory.chatHistoryMemory import createNewChat, saveMessage
from source.utils.logger import logger


class SpeechChatHistory:

    def __init__(self) -> None:

        self.chatId : int | None = None

    def _ensureChat(self) -> int | None:

        if self.chatId is not None:

            return self.chatId

        baseTitle : str = f"Voice Chat {datetime.now():%Y-%m-%d %H:%M}"

        title : str = baseTitle

        counter : int = 1

        while True:

            try:

                self.chatId = createNewChat(title = title)

                return self.chatId

            except sqlite3.IntegrityError:

                title = f"{ baseTitle } { counter }"

                counter += 1

    def saveTurn(self, userText : str, assistantText : str) -> bool:

        """ Returns True when the turn is stored in Chat History. Never raises. """

        try:

            chatId : int | None = self._ensureChat()

            if chatId is None:

                return False

            saveMessage(chatId = chatId, role = "user", content = userText)

            if assistantText.strip():

                saveMessage(chatId = chatId, role = "assistant", content = assistantText)

            return True

        except sqlite3.Error as exception:

            logger.warning(f"Could not save speech turn in Chat History: { exception }")

            return False