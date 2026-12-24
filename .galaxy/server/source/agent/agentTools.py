from langchain_core.tools import BaseTool, StructuredTool

from source.tools.actionHistoryTools import listToolActionHistoryTool
from source.tools.BrowserTool import (
    close_own_galaxy_custom_browser_tool,
    listGalaxyBrowserTabsTool,
    open_own_galaxy_custom_browser_tool,
    openDefaultBrowserTool,
    readGalaxyBrowserPageTool,
    selectGalaxyBrowserTabTool,
)
from source.tools.commandsExecutorTool import commandsExecutorTool
from source.tools.conversationHistoryTools import searchConversationHistoryTool
from source.tools.datetimeFetchingTool import fetchCurrentDateTimeTool
from source.tools.deepSearchTool import deepSearchTool
from source.tools.desktopControlTools import (
    desktopClickTool,
    desktopHotkeyTool,
    desktopScrollTool,
)
from source.tools.documentSearchTools import searchLocalDocumentsTool
from source.tools.fileSystem.archive.archiveCompressorTool import archiveCompressorTool
from source.tools.fileSystem.archive.archiveExtractorTool import archiveExtractorTool
from source.tools.fileSystem.buildFileSystemTreeTool import buildFileSystemTreeTool
from source.tools.fileSystem.createFileTool import createFileTool
from source.tools.fileSystem.createFolderTool import createFolderTool
from source.tools.fileSystem.deleteFileTool import deleteFileTool
from source.tools.fileSystem.deleteFolderTool import deleteFolderTool
from source.tools.fileSystem.moveFileSystemItemTool import moveFileSystemItemTool
from source.tools.fileSystem.readFileTool import readFileTool
from source.tools.fileSystem.undoFileSystemMoveTool import undoFileSystemMoveTool
from source.tools.googleCalendarTools import searchCalendarEventsTool
from source.tools.googleTasksTools import (
    createGoogleTaskTool,
    deleteGoogleTaskTool,
    listGoogleTaskListsTool,
    listGoogleTasksTool,
    setGoogleTaskStatusTool,
    updateGoogleTaskTool,
)
from source.tools.imageGenerationTool import generateImageTool
from source.tools.imapConnectorTools import listRecentEmailsTool
from source.tools.inspectUserSystemTool import inspectUserSystemTool
from source.tools.launchDesktopApplicationTool import launchApplicationTool
from source.tools.localProductivityTools import (
    addToolWorkflowStepTool,
    createRunbookTool,
    deleteToolWorkflowTool,
    getHealthSummaryTool,
    getRunbookDryRunTool,
    getWorkflowReplayPlanTool,
    listRunbooksTool,
    listToolWorkflowsTool,
    logHealthReadingTool,
    startToolWorkflowTool,
    stopToolWorkflowRecordingTool,
    verifyRecentActionsTool,
    youtubeSearchTool,
)
from source.tools.mapTools import (
    addMarkerOnCoordinateTool,
    calculateCoordinateDistanceTool,
    changeMapCameraTool,
    changeMapModeTool,
    changeMapThemeTool,
    clearMapMarkersTool,
    flyToLocationTool,
    getMapStateTool,
    listMapMarkersTool,
    openMapTool,
    removeMapMarkerTool,
)
from source.tools.mcpTools import (
    callMCPTool,
    discoverMCPToolsTool,
    listMCPServersTool,
)
from source.tools.personalMemoryTools import (
    forgetMemoryTool,
    listMemoryTool,
    rememberMemoryTool,
    searchMemoryTool,
)
from source.tools.personalTaskTools import (
    createPersonalTaskTool,
    deletePersonalTaskTool,
    listPersonalTasksTool,
    setPersonalTaskStatusTool,
    updatePersonalTaskTool,
)
from source.tools.scheduledWorkflowTools import (
    cancelScheduledWorkflowTool,
    createScheduledWorkflowTool,
    listScheduledWorkflowRunsTool,
    listScheduledWorkflowsTool,
    pauseScheduledWorkflowTool,
    resumeScheduledWorkflowTool,
)
from source.tools.sendEmaillTool import sendEmailTool
from source.tools.TypingTool import typingTool
from source.tools.weatherTravelTools import (
    estimateRouteTool,
    getLiveTrafficTool,
    getWeatherAndAirQualityTool,
)
from source.tools.webSearchTool import webSearchTool

AGENT_TOOLS : list[BaseTool | StructuredTool] = [
    fetchCurrentDateTimeTool,
    webSearchTool,
    deepSearchTool,
    searchLocalDocumentsTool,
    generateImageTool,
    sendEmailTool,
    typingTool,
    desktopClickTool,
    desktopScrollTool,
    desktopHotkeyTool,
    inspectUserSystemTool,

    createFolderTool,
    deleteFolderTool,
    createFileTool,
    readFileTool,
    deleteFileTool,
    moveFileSystemItemTool,
    undoFileSystemMoveTool,
    buildFileSystemTreeTool,
    archiveCompressorTool,
    archiveExtractorTool,
    
    launchApplicationTool,
    commandsExecutorTool,

    openMapTool,
    flyToLocationTool,
    addMarkerOnCoordinateTool,
    calculateCoordinateDistanceTool,
    changeMapModeTool,
    changeMapThemeTool,
    changeMapCameraTool,
    getMapStateTool,
    listMapMarkersTool,
    removeMapMarkerTool,
    clearMapMarkersTool,

    open_own_galaxy_custom_browser_tool,
    close_own_galaxy_custom_browser_tool,
    openDefaultBrowserTool,
    listGalaxyBrowserTabsTool,
    selectGalaxyBrowserTabTool,
    readGalaxyBrowserPageTool,
    listMCPServersTool,
    discoverMCPToolsTool,
    callMCPTool,
    rememberMemoryTool,
    searchMemoryTool,
    listMemoryTool,
    forgetMemoryTool,
    createScheduledWorkflowTool,
    listScheduledWorkflowsTool,
    pauseScheduledWorkflowTool,
    resumeScheduledWorkflowTool,
    cancelScheduledWorkflowTool,
    listScheduledWorkflowRunsTool,
    listToolActionHistoryTool,
    listRecentEmailsTool,
    searchCalendarEventsTool,
    listGoogleTaskListsTool,
    listGoogleTasksTool,
    createGoogleTaskTool,
    updateGoogleTaskTool,
    setGoogleTaskStatusTool,
    deleteGoogleTaskTool,
    createPersonalTaskTool,
    listPersonalTasksTool,
    updatePersonalTaskTool,
    setPersonalTaskStatusTool,
    deletePersonalTaskTool,
    searchConversationHistoryTool,
    getWeatherAndAirQualityTool,
    estimateRouteTool,
    getLiveTrafficTool,
    startToolWorkflowTool,
    addToolWorkflowStepTool,
    stopToolWorkflowRecordingTool,
    listToolWorkflowsTool,
    getWorkflowReplayPlanTool,
    deleteToolWorkflowTool,
    youtubeSearchTool,
    verifyRecentActionsTool,
    logHealthReadingTool,
    getHealthSummaryTool,
    createRunbookTool,
    listRunbooksTool,
    getRunbookDryRunTool,
]
