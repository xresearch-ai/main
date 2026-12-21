import logging
from collections.abc import Callable
from time import perf_counter

from starlette.concurrency import run_in_threadpool
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.repositories.metrics_repository import MetricsRepository

logger = logging.getLogger(__name__)

_METRICS_ATTR = "_metrics_enabled"


def app_metrics[Handler: Callable[..., object]](handler: Handler) -> Handler:
    setattr(handler, _METRICS_ATTR, True)
    return handler


class MetricsMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started = perf_counter()
        status_code: int | None = None
        duration_ms: float | None = None

        async def send_with_metrics(message: Message) -> None:
            nonlocal status_code, duration_ms

            await send(message)

            if message["type"] == "http.response.start":
                status_code = message["status"]
            elif message["type"] == "http.response.body" and not message.get("more_body"):
                duration_ms = (perf_counter() - started) * 1000

        try:
            await self.app(scope, receive, send_with_metrics)
        finally:
            route = scope.get("route")
            if (
                route is not None
                and getattr(route.endpoint, _METRICS_ATTR, False)
                and scope["method"] in route.methods
                and status_code is not None
                and duration_ms is not None
            ):
                await run_in_threadpool(
                    self._write_metric, scope, route.path, status_code, duration_ms
                )

    @staticmethod
    def _write_metric(scope: Scope, endpoint: str, status_code: int, duration_ms: float) -> None:
        method = scope["method"]
        try:
            factory = scope["app"].state.session_factory
            if factory is None:
                logger.warning("Database unavailable for store metrics: %s %s", method, endpoint)
                return

            with factory() as session:
                MetricsRepository(session).record(method, endpoint, status_code, duration_ms)
        except Exception:
            logger.warning("Failed to save metrics for %s %s", method, endpoint)
