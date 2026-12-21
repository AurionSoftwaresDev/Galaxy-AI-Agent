from fastapi import APIRouter

from source.controllers.serverControllers.terminateServer import terminateServer

agentServerTerminaterRouter = APIRouter()

agentServerTerminaterRouter.add_api_route(
    path = "/disconnect",
    endpoint = terminateServer,
    methods = ["GET"],
)

agentServerTerminaterRouter.add_api_route(
    path = "/desktop/disconnect",
    endpoint = terminateServer,
    methods = ["GET", "POST"],
)