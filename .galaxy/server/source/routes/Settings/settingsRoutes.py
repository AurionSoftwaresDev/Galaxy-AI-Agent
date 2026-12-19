from fastapi import APIRouter

from source.controllers.serverControllers.Settings.changeAgentProvider import (
    changeAgentProvider,
)
from source.controllers.serverControllers.Settings.changeAgentTemperature import (
    changeAgentTemperature,
)
from source.controllers.serverControllers.Settings.discoverProviderModels import (
    discoverProviderModels,
)
from source.controllers.serverControllers.Settings.getModels import (
    getAvaliableLLMModels,
)
from source.controllers.serverControllers.Settings.getProviderReadiness import (
    getProviderReadiness,
)
from source.controllers.serverControllers.Settings.getProvidersController import (
    getAvaliabeProviders,
)
from source.controllers.serverControllers.Settings.ollamaModelPull import (
    getOllamaModelPull,
    startOllamaModelPull,
)

agentSettingsRouter = APIRouter()

agentSettingsRouter.get(path = "/avaliable-providers") (
    getAvaliabeProviders
)

agentSettingsRouter.get(path = "/avaliable-models") (
    getAvaliableLLMModels
)

agentSettingsRouter.get(path = "/provider-readiness") (
    getProviderReadiness
)

agentSettingsRouter.get(path = "/discover-models") (
    discoverProviderModels
)

agentSettingsRouter.post(path = "/ollama/models/pull", status_code = 202) (
    startOllamaModelPull
)

agentSettingsRouter.get(path = "/ollama/models/pull/{job_id}") (
    getOllamaModelPull
)

agentSettingsRouter.patch(path = "/change-agent-temperature") (
    changeAgentTemperature
)

agentSettingsRouter.patch(path = "/change-agent-provider") (
    changeAgentProvider
)

agentSettingsRouter.patch(path = "/change-agent-model") (
    changeAgentProvider
)
