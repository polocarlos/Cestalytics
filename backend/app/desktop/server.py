"""Servidor web del programa de Windows. Solo responde a este ordenador."""

import json
import os
import socket
import sys
import threading
import time
import urllib.request
from collections.abc import Callable
from pathlib import Path

import uvicorn
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route
from starlette.types import ASGIApp, Receive, Scope, Send

from app.main import create_app
from app.settings import Settings

HOST = "127.0.0.1"
# Distinto del de Docker, para poder tener las dos a la vez y pasar los datos. Las pruebas
# usan otro, para no chocar con una Cestalytics que ya esté abierta.
PORT = int(os.environ.get("CESTALYTICS_PORT", "8421"))
URL = f"http://{HOST}:{PORT}"

SHOW_PATH = "/mostrar"
SHOW_HEADER = "X-Cestalytics"
SHOW_TIMEOUT_SECONDS = 5.0

SHUTDOWN_TIMEOUT_SECONDS = 10.0


class LocalServer:
    """El servidor web, en un hilo: el principal lo necesita la ventana."""

    def __init__(self, data_dir: Path, listener: socket.socket) -> None:
        # Qué hacer cuando se abre Cestalytics por segunda vez.
        self.on_show_request: Callable[[], None] = lambda: None

        bundle_dir = get_bundle_dir()
        version_file = bundle_dir / "version.txt"
        if version_file.exists():
            os.environ["CESTALYTICS_VERSION"] = version_file.read_text(encoding="utf-8").strip()

        static_dir = bundle_dir / "static"
        settings = Settings(
            database_path=data_dir / "cestalytics.db",
            static_dir=static_dir if static_dir.exists() else None,
        )
        app = create_app(settings)
        # Va la primera porque la web, en "/", captura cualquier ruta que no sea de la API.
        app.router.routes.insert(0, Route(SHOW_PATH, self._show, methods=["POST"]))
        self._import_monitor = ImportMonitor(app)

        config = uvicorn.Config(
            self._import_monitor,
            # Sin consola, la configuración de registro de uvicorn falla.
            log_config=None,
            timeout_graceful_shutdown=3,
        )
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(
            target=self._server.run, kwargs={"sockets": [listener]}, daemon=True
        )

    @property
    def is_running(self) -> bool:
        return self._thread.is_alive()

    @property
    def is_importing(self) -> bool:
        return self._import_monitor.is_importing

    def start(self) -> None:
        """Arranca y espera a que responda. Antes puede tener que actualizar los datos."""
        self._thread.start()
        while not self._server.started:
            if not self.is_running:
                raise RuntimeError("El servidor no ha podido arrancar.")
            time.sleep(0.02)

    def stop(self) -> None:
        self._server.should_exit = True
        self._thread.join(SHUTDOWN_TIMEOUT_SECONDS)

    def _show(self, request: Request) -> Response:
        """Cestalytics se ha abierto otra vez y pide que se muestre la que ya estaba abierta."""
        # Los navegadores no dejan que otra web envíe esta cabecera sin permiso.
        if SHOW_HEADER not in request.headers:
            return Response(status_code=403)
        self.on_show_request()
        return Response(status_code=204)


class ImportMonitor:
    """Sabe si se están importando tickets, para avisar antes de cerrar."""

    def __init__(self, app: ASGIApp) -> None:
        self._app = app
        self._active_imports = 0

    @property
    def is_importing(self) -> bool:
        return self._active_imports > 0

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if not _is_import(scope):
            await self._app(scope, receive, send)
            return
        self._active_imports += 1
        try:
            await self._app(scope, receive, send)
        finally:
            self._active_imports -= 1


def _is_import(scope: Scope) -> bool:
    # La demo también importa tickets: «/demo-api/imports».
    return (
        scope["type"] == "http"
        and scope["method"] == "POST"
        and str(scope["path"]).endswith("/imports")
    )


def get_bundle_dir() -> Path:
    """Carpeta donde PyInstaller deja la web, el icono y el número de versión."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).parent))


def claim_port(port: int) -> socket.socket | None:
    """Reserva el puerto, o devuelve None si ya está ocupado."""
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        listener.bind((HOST, port))
    except OSError:
        listener.close()
        return None
    return listener


def is_cestalytics(url: str) -> bool:
    """Comprueba que quien responde en esa dirección es Cestalytics."""
    try:
        with urllib.request.urlopen(f"{url}/api/health", timeout=2) as response:
            health = json.load(response)
    except OSError, ValueError:
        return False
    return isinstance(health, dict) and health.get("status") == "ok"


def ask_to_show(url: str) -> None:
    """Pide a la Cestalytics que ya está abierta que se ponga delante."""
    request = urllib.request.Request(url + SHOW_PATH, method="POST", headers={SHOW_HEADER: "1"})
    urllib.request.urlopen(request, timeout=SHOW_TIMEOUT_SECONDS).close()
