from collections.abc import Callable

from source.terminal.cli.commands.changeModel import changeModel
from source.terminal.cli.commands.cleanUpLogs import cleanUpLogs
from source.terminal.cli.commands.clear import clear
from source.terminal.cli.commands.downloadMapLibre import downloadMapLibre
from source.terminal.cli.commands.environmentKeys import environmentKeys
from source.terminal.cli.commands.exit import exit
from source.terminal.cli.commands.help import help
from source.terminal.cli.commands.provider import provider
from source.terminal.cli.commands.startServer import startAgentServer
from source.terminal.cli.commands.status import status
from source.terminal.cli.commands.terminateServer import terminateServer
from source.terminal.cli.commands.tools import tools
from source.terminal.cli.commands.version import version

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
    "/run-server": startAgentServer,
    "/cleanup-logs": cleanUpLogs,
    "/download-maplibre": downloadMapLibre,
    "/maplibre": downloadMapLibre,
    "/env-keys": environmentKeys,
    "/env-key": environmentKeys,
    "/keys": environmentKeys,
}
