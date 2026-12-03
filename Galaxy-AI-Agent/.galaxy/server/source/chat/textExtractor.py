def extractTextFromContent(content) -> str:

    """
        Extracts readable text from LangChain message content.

        LangChain can return AIMessageChunk.content as either:

            str
                "Hello, how are you?"

        or:

            list[dict]
                [
                    {
                        "type": "text",
                        "text": "Hello, how are you?",
                        "index": 0
                    }
                ]

        This function normalizes both formats into a plain string.
    """

    if isinstance(content, str):

        return content

    if isinstance(content, list):

        textParts: list[str] = []

        for block in content:

            if not isinstance(block, dict):

                continue

            if block.get("type") != "text":

                continue

            text = block.get("text", "")

            if isinstance(text, str) and text:

                textParts.append(text)

        return "".join(textParts)

    return ""