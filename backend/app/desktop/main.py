"""Arranque del programa de Windows.

Pone en marcha el servidor dentro del propio programa y muestra la web en su ventana. Si
falta WebView2, usa el navegador. PyInstaller lo empaqueta: ver scripts/build_desktop.py.
"""

import argparse
import logging
import multiprocessing
import os
import socket
import sys
import time
import urllib.error
from pathlib import Path
from typing import NoReturn

from app.desktop import browser_window
from app.desktop.dialogs import show_error, use_sharp_text
from app.desktop.server import (
    PORT,
    URL,
    LocalServer,
    ask_to_show,
    claim_port,
    get_bundle_dir,
    is_cestalytics,
)

PORT_TIMEOUT_SECONDS = 30.0

# Constante de la API de Windows.
ANY_PROCESS = -1


def main() -> None:
    # Imprescindible en un ejecutable: los PDF se leen en un proceso aparte.
    multiprocessing.freeze_support()
    parser = argparse.ArgumentParser(prog="Cestalytics")
    parser.add_argument(
        "--navegador", action="store_true", help="Usa el navegador en lugar de la ventana propia."
    )
    use_browser: bool = parser.parse_args().navegador
    use_sharp_text()

    listener = claim_port_or_show_running()
    if listener is None:
        return

    # No hay consola donde escribir los errores. Se guardan los de la última vez.
    data_dir = get_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    log_path = data_dir / "errores.log"
    logging.basicConfig(filename=log_path, filemode="w", encoding="utf-8", level=logging.WARNING)
    try:
        run(data_dir, listener, use_browser)
    except Exception:
        logging.exception("Error inesperado")
        show_error(f"Ha ocurrido un error. El motivo está en este fichero:\n\n{log_path}")
        end_process(1)
    end_process(0)


def run(data_dir: Path, listener: socket.socket, use_browser: bool) -> None:
    """Muestra Cestalytics hasta que se cierre su ventana."""
    server = LocalServer(data_dir, listener)
    server.start()
    if use_browser or not run_app_window(server, data_dir):
        server.on_show_request = browser_window.open_web
        browser_window.run(server, get_bundle_dir() / "cestalytics.ico")
    server.stop()


def run_app_window(server: LocalServer, data_dir: Path) -> bool:
    """Muestra la ventana propia hasta que se cierre. Devuelve False si este equipo no puede."""
    if sys.platform != "win32":
        return False
    try:
        from app.desktop import app_window
    except Exception:
        logging.exception("No se puede usar la ventana propia")
        return False
    if not app_window.is_available():
        logging.warning("Falta WebView2: se usa el navegador")
        return False

    window = app_window.AppWindow(server)
    server.on_show_request = window.show
    window.run(data_dir / "WebView2")
    return True


def end_process(exit_code: int) -> NoReturn:
    """Termina en el acto. Al llamarla, el servidor ya se ha detenido.

    Con un cierre normal, .NET retiene el programa varios segundos después de desaparecer la
    ventana, y a veces termina con un error.
    """
    logging.shutdown()
    os._exit(exit_code)


def get_data_dir() -> Path:
    """Carpeta del usuario. Está fuera de la del programa para no perderla al actualizar."""
    base = os.environ.get("LOCALAPPDATA")
    return (Path(base) if base else Path.home()) / "Cestalytics"


def claim_port_or_show_running() -> socket.socket | None:
    """Reserva el puerto. Si Cestalytics ya está abierta, la muestra y devuelve None.

    Solo un programa puede ocupar el puerto: así no se abre dos veces. Se intenta durante un
    rato porque la otra puede estar arrancando, o terminando de cerrarse.
    """
    deadline = time.monotonic() + PORT_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        listener = claim_port(PORT)
        if listener is not None:
            return listener
        if is_cestalytics(URL) and show_running_instance():
            return None
        time.sleep(0.5)
    show_error(f"Otro programa está usando el puerto {PORT}. Ciérralo y vuelve a intentarlo.")
    return None


def show_running_instance() -> bool:
    """Pide a la Cestalytics abierta que se muestre. Devuelve False si no contesta."""
    allow_others_to_come_forward()
    try:
        ask_to_show(URL)
    except urllib.error.HTTPError:
        # La versión 1.0.0 no entiende esta petición.
        show_error("Hay abierta una versión anterior de Cestalytics. Ciérrala primero.")
    except OSError:
        return False
    return True


def allow_others_to_come_forward() -> None:
    """Windows solo deja ponerse delante a quien reciba permiso del programa recién abierto."""
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.AllowSetForegroundWindow(ANY_PROCESS)


if __name__ == "__main__":
    main()
