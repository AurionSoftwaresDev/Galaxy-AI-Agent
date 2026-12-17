import asyncio
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from source.routers.allRoutes import rootRouter
from source.utils.logger import server_logger


@asynccontextmanager
async def application_lifespan(_app: FastAPI):
    from source.tools.features.scheduledWorkflowRunner import run_scheduled_workflows

    scheduled_workflow_task = asyncio.create_task(run_scheduled_workflows())
    try:
        yield
    finally:
        scheduled_workflow_task.cancel()
        await asyncio.gather(scheduled_workflow_task, return_exceptions=True)


agentServer = FastAPI(lifespan=application_lifespan)

agentServer.include_router(
    router = rootRouter
)

# Logger Middleware
@agentServer.middleware(middleware_type = "http")
async def serverLogger(request: Request, next_call):

    request_id = str(object = uuid.uuid4())

    start_request_timer = time.perf_counter()

    try:

        response = await next_call(request)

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
        total_duration_of_this_request
    )

    return response
