# LLM Provider Management

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

For route payloads and response contracts, see the [API guide](api.md#7-provider-settings-endpoints-settings). Credential setup is in the [Configuration guide](configuration.md#1-environment-variables-env); desktop navigation is summarized in the [Desktop UI guide](desktop-ui.md).


## Desktop flow

LLM provider management is available from the **LLM Providers** sidebar page. The page reads provider names from `GET /settings/avaliable-providers`, configured model IDs from `GET /settings/avaliable-models`, then account-visible model IDs from `GET /settings/discover-models`. Selecting a model calls `PATCH /settings/change-agent-provider`; the backend validates that the model is configured or currently listed by that provider before switching. The desktop loads provider names and grouped model choices independently, then merges them, so a provider with an empty configured model list can still appear while its account models are discovered.

The account model picker opens a searchable, alphabetically sorted list, so a long provider list does not require scrolling through every option. Above the provider cards, one shared catalog lists models from all providers. It sorts free, paid, then unpriced, with provider and model names sorted inside each group. Search by provider, display name, model ID, or listed status and filter by **Free**, **Paid**, **Provider status**, or **No price data**. Badges show the public pricing class, published context/output token caps, and exact provider-listed status when present. Account-visible catalog rows can stage a model for that provider; public-only rows are informational. This metadata is refreshed from [Models.dev](https://models.dev/providers/inference/) and is reference-only: a public listing does not mean the current account has access. **No price data** means the public source has no token price for that entry. Search updates are lightly debounced so typing does not repeatedly rebuild every provider card.

Provider APIs do not consistently report account-specific quota exhaustion or remaining rate limits for each model. The catalog therefore does not claim that a model is currently rate-limit-ready; token context/output caps and provider-listed statuses are shown separately from the provider connection/access state.

Provider cards and model controls adapt to narrow window widths: the model picker and selection action stack when there is not enough horizontal room. Environment credential rows keep their action controls aligned and spaced while the secret name takes the remaining width.

General desktop settings remain in the Settings workspace. **Appearance** contains Style Studio and its live theme controls. Settings uses a near full-window layout so the existing keyboard, voice, backend and appearance controls fit more comfortably.

## Providers

Existing defaults and selection order are preserved: Gemini, Mistral, OpenAI, then local Ollama. Groq and DeepSeek are optional OpenAI-compatible hosted providers; they use the existing `langchain-openai` dependency and do not add another provider package. Their model IDs are fetched from each provider's authenticated model-list endpoint and are not hard-coded as a changing catalog.

Add optional credentials in the desktop Environment page or `/env-keys set`; managed values are encrypted in the local credentials database. `.env` remains supported for legacy/manual setups:

```dotenv
GROQ_API_KEY=
DEEPSEEK_API_KEY=
```

The desktop does not return or store these cloud keys. Leave them empty to keep the providers listed but unavailable for account discovery and switching.

## Local Ollama model downloads

The LLM Providers page starts a download only after the user enters a model ID and presses **Download**. The backend posts that ID to the configured local Ollama `/api/pull` API, reads its streamed progress, and exposes an in-memory job status:

- `POST /settings/ollama/models/pull` with `{"model":"llama3.2:1b"}` returns a job ID.
- `GET /settings/ollama/models/pull/{job_id}` returns state, progress percentage when available, and status text.

The name is length- and character-validated and sent only to the configured Ollama host. Downloads consume local disk space and network bandwidth. On completion, the desktop refreshes the installed-model list. Jobs are currently in memory and are lost if the server restarts; a restarted download can be requested again and Ollama resumes supported partial pulls.

Ollama documents `/api/pull` as a streaming download endpoint; Groq documents its OpenAI-compatible base URL and model listing API; DeepSeek provides an OpenAI-format API and `/models` listing. See [Ollama pull API](https://github.com/ollama/ollama/blob/main/docs/api.md), [Groq compatibility](https://console.groq.com/docs/openai), [Groq model list](https://console.groq.com/docs/models), and [DeepSeek model list](https://api-docs.deepseek.com/api/list-models/).

## Limitations

- Account model discovery requires the backend to reach the provider and a valid key. Configured models remain available as fallback choices when discovery is unavailable.
- Provider availability does not guarantee that every listed model supports the agent's tool-calling requirements.
- The Ollama download status is kept in server memory, not persisted in the database.
- This change does not install the Ollama runtime itself; install and run Ollama separately before pulling a model.
