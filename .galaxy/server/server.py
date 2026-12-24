import asyncio
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from source.gui.guiDispatcher import bootstrap_gui, pump_gui_events
from source.routers.allRoutes import rootRouter
from source.security.localApiAuth import has_valid_local_api_token
from source.security.requestLimiter import allow_request, principal_id
from source.utils.logger import server_logger


@asynccontextmanager
async def application_lifespan(
    _app : FastAPI,
):
    
    from source.tools.features.scheduledWorkflowRunner import run_scheduled_workflows

    bootstrap_gui()

    async def pump_desktop_events() -> None:
        while True:
            pump_gui_events()
            await asyncio.sleep(0.02)

    gui_pump_task = asyncio.create_task(pump_desktop_events())
    scheduled_workflow_task = asyncio.create_task(
        run_scheduled_workflows(),
    )
    
    try:
        
        yield
    
    finally:
        
        scheduled_workflow_task.cancel()
        gui_pump_task.cancel()
        
        await asyncio.gather(
            scheduled_workflow_task,
            gui_pump_task,
            return_exceptions = True,
        )


agentServer = FastAPI(
    lifespan = application_lifespan,
)

agentServer.include_router(
    router = rootRouter,
)


# Logger Middleware
@agentServer.middleware(
    middleware_type = "http",
)
async def serverLogger(
    request : Request,
    next_call,
):

    authorization = request.headers.get(
        "authorization",
    )
    
    authenticated = has_valid_local_api_token(
        authorization,
    )
    
    client_host = request.client.host if request.client else "unknown-local-client"
    
    identity = principal_id(
        authorization if authenticated else None,
        client_host,
    )
    
    if authenticated:
        
        path = request.url.path
        
        if path == "/agent/generate":
            
            bucket, limit = "agent-turn", 12
        
        elif path in {
            "/settings/discover-models",
            "/settings/ollama/models/pull",
        }:
            
            bucket, limit = "provider-operations", 12
        
        else:
            
            bucket, limit = "http", 120
    
    else:
        
        bucket = "unauthenticated"
        
        limit = 20
    
    allowed, retry_after = allow_request(
        identity,
        bucket,
        limit,
    )
    
    if not allowed:
        
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code = 429,
            headers = {
                "Retry-After" : str(
                    retry_after,
                ),
            },
            content = {
                "detail" : "Galaxy request limit reached. Please wait and try again.",
                "retry_after_seconds" : retry_after,
            },
        )

    if not authenticated:
        
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code = 401,
            content = {
                "detail" : "Local API authentication required.",
            },
        )

    request_id = str(
        object = uuid.uuid4(),
    )

    start_request_timer = time.perf_counter()

    try:

        response = await next_call(
            request,
        )

    except Exception:

        server_logger.exception(
            "request_id=%s method=%s path=%s status=500",
            request_id,
            request.method,
            request.url.path,
        )
        
        raise

    total_duration_of_this_request = (time.perf_counter() - start_request_timer) * 1000

    response.headers["X-Request-ID"] = request_id

    server_logger.info(
        "request_id=%s method=%s path=%s status=%s duration_ms=%.2f",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        total_duration_of_this_request,
    )

    return response
