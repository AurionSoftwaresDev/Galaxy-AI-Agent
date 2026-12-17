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

agentSettingsRouter = APIRouter()

agentSettingsRouter.get(path = "/avaliable-providers") (

    getAvaliabeProviders
)

agentSettingsRouter.get(path = "/avaliable-models") (
    
    getAvaliableLLMModels
)

agentSettingsRouter.get(path="/provider-readiness")(
    getProviderReadiness
)

agentSettingsRouter.get(path="/discover-models")(
    discoverProviderModels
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
