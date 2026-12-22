# Agent Architecture & LLM Providers

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

This document explains the internal mechanics of the Galaxy AI agent runtime, prompt orchestration, multi-provider LLM abstraction, dynamic model switching, automatic rate-limit recovery, and dual-database memory persistence.

---

## 1. Agent Engine & ReAct Loop

Galaxy AI uses LangChain's `create_agent` framework located in `source/agent/createNewAgent.py`:

```python
def createNewAgent(llmProviderModel):
    agent = create_agent(
        model = llmProviderModel,
        system_prompt = systemPrompt.prompt,
        tools = AGENT_TOOLS
    )
    return agent
```

### Execution Lifecycle

1. **Prompt Ingestion**: A user message arrives via the terminal input (`main.py` / `agentChat.py`) or the WebSocket endpoint (`/ws/assistant`).
2. **Context Assembly**: Historic messages are loaded from `memory.db` and converted into LangChain message primitives (`HumanMessage`, `AIMessageChunk`).
3. **Inference & Reasoning**: The agent invokes `agent.astream({"messages": messages}, stream_mode="messages")`.
4. **Tool Dispatching**: When the model decides to call any of the **61 registered tools**:
   - LangChain generates a `ToolMessage` with the tool name and arguments.
   - If the tool requires permission (`commands_executor`), the `PermissionManager` pauses the stream and requests user approval.
   - The tool executes and its return payload is fed back into the reasoning loop.
5. **Visible activity and response streaming**: The desktop shows Thinking during inference, labels active tools by task (such as Searching the web or Searching local documents), shows returned web-source host badges, and changes to Writing while response text streams. The CLI shows Thinking, task-specific tool activity, and Reviewing results. Ctrl+C in the CLI or the desktop Stop control interrupts the current response; completed turns are saved to chat history.

---

## 2. Multi-Provider LLM System

Galaxy AI implements provider and model abstraction in `source/provider/llmProviders.py` and `source/provider/models.py`.

```mermaid
graph LR
    Agent[Galaxy AI Agent Runtime] --> ProviderSwitch[llmProviders]
    ProviderSwitch --> Gemini[Google Gemini<br/>configured model IDs (default provider)]
    ProviderSwitch --> Ollama[Local Ollama<br/>qwen3:8b]
    ProviderSwitch --> Mistral[Mistral AI<br/>mistral-small-latest]
    ProviderSwitch --> OpenAI[OpenAI<br/>configured model list]
    ProviderSwitch --> Compatible[Groq / DeepSeek<br/>OpenAI-compatible APIs]
```

### Supported Providers & Models Dictionary

Model definitions in `source/provider/models.py` are structured by provider:

```python
models = {
    "Gemini": [
        "gemini-3.5-flash",
        "gemini-3.6-flash",
        "gemini-3.8-flash",
    ],
    "Mistral": [
        "mistral-small-latest"
    ],
    "Ollama": [
        "qwen3:8b"
    ],
    "OpenAI": [
        "gpt-6-luna"
    ],
    "Groq": [],
    "DeepSeek": [],
}
```

| Provider | Library Class | Supported Models | Configuration Required |
|---|---|---|---|
| **Google Gemini** | `ChatGoogleGenerativeAI` | `gemini-3.5-flash`<br/>`gemini-3.6-flash`<br/>`gemini-3.8-flash` *(Default when `GOOGLE_API_KEY` is set)* | `GOOGLE_API_KEY` in `.env` ([Get / Copy Key](https://aistudio.google.com/app/apikey)) |
| **Local Ollama** | `ChatOllama` | `qwen3:8b` | Local Ollama daemon running on default port (`11434`) ([Download](https://ollama.com/download)) |
| **Mistral AI** | `ChatMistralAI` | `mistral-small-latest` | `MISTRAL_API_KEY` in `.env` ([Get / Copy Key](https://console.mistral.ai/api-keys/)) |
| **OpenAI** | `ChatOpenAI` | Configured by `GALAXY_OPENAI_MODELS` (default `gpt-6-luna`). Models listed in `GALAXY_OPENAI_MODELS_WITHOUT_TEMPERATURE` omit the sampling parameter. | `OPENAI_API_KEY` in `.env` ([Create API Key](https://platform.openai.com/api-keys)); install backend requirements |
| **Groq** | `ChatOpenAI` compatibility client | Discovered from the authenticated Groq model endpoint; no changing catalog is hard-coded. | Optional `GROQ_API_KEY` ([Get a key](https://console.groq.com/keys)); existing `langchain-openai` dependency |
| **DeepSeek** | `ChatOpenAI` compatibility client | Discovered from the authenticated DeepSeek model endpoint; no changing catalog is hard-coded. | Optional `DEEPSEEK_API_KEY` ([Get a key](https://platform.deepseek.com/api_keys)); existing `langchain-openai` dependency |

---

## 3. Dynamic Model Switching & Rate-Limit Recovery

Galaxy AI allows switching models and providers on the fly without stopping the agent or server.

`GET /settings/provider-readiness` reports whether provider credentials/packages are configured and checks locally installed Ollama models. It does not make live hosted-provider API calls, so a configured cloud provider still needs a successful request to confirm account access/quota.

### A. Terminal Interactive Model Switcher (`/change-model` or `/model`)
Users can switch active providers and models at any point in the CLI chat by typing `/change-model` or `/model`. The command handler lives under `source/terminal/cli/commands/changeModel.py` and opens the model selection flow:
1. Displays current active provider and model in a Rich panel.
2. Loads the shared backend model catalog: configured fallback IDs plus account-visible models discovered for Gemini, Ollama, Mistral, OpenAI, Groq, and DeepSeek.
3. Prompts the user to choose from those provider/model pairs via `questionary`; if discovery fails, configured models remain selectable.
4. Hot-swaps the underlying model and updates the prompt status header.

The `/providers` command uses that same catalog and displays provider discovery readiness alongside the available and active models.

### B. Automatic Quota & Rate-Limit Recovery (`isModelLimitError`)
If an active model exhausts its API quota (HTTP 429, `ResourceExhausted`, `TooManyRequests`, `quota exceeded`, `model capacity`), `isModelLimitError()` intercepts the exception:
- **CLI Chat**: Pauses stream, displays a rate-limit alert, and automatically presents the interactive model change dialog so the user can switch to Ollama, Mistral, or a secondary Gemini model without losing conversation context.
- **WebSocket Streaming**: Transmits a structured error event:
  ```json
  {
    "type": "error",
    "payload": {
      "code": "MODEL_LIMIT_REACHED",
      "message": "Model limit reached. Please switch to another model."
    }
  }
  ```

### C. REST API Dynamic Switching
- **Switch Provider & Model**: `PATCH /settings/change-agent-provider` or `PATCH /settings/change-agent-model`
  ```json
  {
    "provider": "Gemini",
    "model": "gemini-3.8-flash"
  }
  ```
- **Tune Temperature**: `PATCH /settings/change-agent-temperature`
  ```json
  {
    "temperature": 0.3
  }
  ```

---

## 4. Dual Memory Architecture

1. **Continuous Memory (`memory.db`)**:
   - Location: `databases/memory.db` under the active runtime root
   - Managed by `source/memory/agentMemory.py`.
   - Used by the interactive CLI agent. Automatically loads prior conversation context on startup so you can resume where you left off.
2. **Session Memory (`chats.db`)**:
   - Location: `databases/chats.db` under the active runtime root
   - Managed by `source/memory/chatHistoryMemory.py`.
   - Used by REST and WebSocket clients for multi-tab conversation threads with titles, message timestamps, and cascading deletion.

---

## 🔗 Cross-Document Reference
- [Architecture Guide](architecture.md) — System-wide component structure
- [Tools Reference](tools.md) — Detailed catalog of all 61 agent tools
- [API Reference](api.md) — Endpoints for model and provider switching
- [Configuration Guide](configuration.md) — API keys and database parameters
