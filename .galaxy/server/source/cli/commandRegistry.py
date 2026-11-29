from collections.abc import Callable

from source.cli.commands.changeModel import changeModel
from source.cli.commands.cleanUpLogs import cleanUpLogs
from source.cli.commands.clear import clear
from source.cli.commands.exit import exit
from source.cli.commands.help import help
from source.cli.commands.provider import provider
from source.cli.commands.startServer import startAgentServer
from source.cli.commands.status import status
from source.cli.commands.terminateServer import terminateServer
from source.cli.commands.tools import tools
from source.cli.commands.version import version

COMMAND_REGISTRY : dict[str, Callable] = {
    "/help": help,
    "/status": status,
    "/tools": tools,
    "/version": version,
    "/exit": exit,
    "/clear": clear,
    "/providers": provider,
    "/change-model": changeModel,
    "/model": changeModel,
    "/terminate-server": terminateServer,
    "/start-server": startAgentServer,
    "/cleanup-logs": cleanUpLogs
}
