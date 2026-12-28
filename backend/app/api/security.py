"""Protección frente a otras webs abiertas en el mismo navegador."""

from urllib.parse import urlsplit

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

# La app es local y no tiene contraseña: solo se atiende a este ordenador.
LOCAL_HOSTS = ("localhost", "127.0.0.1")
READ_ONLY_METHODS = {"GET", "HEAD", "OPTIONS"}


class LocalOriginMiddleware:
    """Rechaza los cambios pedidos desde una página que no sea la propia app.

    El navegador añade la cabecera Origin a esas peticiones. Las herramientas de
    línea de órdenes no la envían, y se permiten.
    """

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] not in READ_ONLY_METHODS:
            origin = Headers(scope=scope).get("origin")
            if origin is not None and not _is_local(origin):
                response = JSONResponse({"detail": "Origen no permitido."}, status_code=403)
                await response(scope, receive, send)
                return
        await self._app(scope, receive, send)


def _is_local(origin: str) -> bool:
    try:
        return urlsplit(origin).hostname in LOCAL_HOSTS
    except ValueError:
        return False
