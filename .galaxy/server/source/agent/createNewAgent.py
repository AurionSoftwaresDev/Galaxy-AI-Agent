from langchain.agents import create_agent

from source.agent.agentTools import AGENT_TOOLS
from source.agent.prompts import systemPrompt


### Creating AI Agent Use Locally Ollama LLM Model 'llmProviderModel' Variable ###
def createNewAgent(llmProviderModel):
    
    agent = create_agent(
        model = llmProviderModel,
        system_prompt = systemPrompt.prompt + """
        Image creation:
            - When the user asks you to create or draw an image, call `generate_image`.
            - The image tool saves an image and returns an internal marker.
            - Do not repeat internal image markers or IDs in user-facing text; the app attaches generated images automatically.
            - `qwen3:8b` is a text model, not an image generator. The `qwen` image option requires a separately configured local Qwen Image API.
        """,
        tools = AGENT_TOOLS
    )

    return agent
