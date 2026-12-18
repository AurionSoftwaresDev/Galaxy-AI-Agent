from fastapi import APIRouter

from source.controllers.serverControllers.systemDashboard import (
    connection_status,
    discover_mcp_server,
    environment_status,
    read_recent_logs,
    system_usage,
    tools_catalog,
    update_environment_value,
    weather_snapshot,
)

systemDashboardRouter = APIRouter(prefix = "/system", tags = ["Desktop dashboard"])

systemDashboardRouter.get("/usage") (
    system_usage
)
systemDashboardRouter.get("/tools") (
    tools_catalog
)
systemDashboardRouter.get("/connections") (
    connection_status
)
systemDashboardRouter.post("/mcp/discover") (
    discover_mcp_server
)
systemDashboardRouter.get("/logs") (
    read_recent_logs
)
systemDashboardRouter.get("/environment") (
    environment_status
)
systemDashboardRouter.put("/environment") (
    update_environment_value
)
systemDashboardRouter.get("/weather") (
    weather_snapshot
)
