"""Cestalytics como programa de Windows, sin Docker.

Arranca el servidor dentro del propio programa y muestra una ventana pequeña para
abrir la web y para cerrarla. PyInstaller lo empaqueta: ver scripts/build_desktop.py.
"""

import argparse
import json
import logging
import multiprocessing
import os
import socket
import sys
import threading
import time
import tkinter as tk
import urllib.request
import webbrowser
from pathlib import Path
from tkinter import messagebox, ttk

import uvicorn

from app.main import create_app
from app.settings import Settings

HOST = "127.0.0.1"
# Distinto del de Docker, para poder tener las dos a la vez y pasar los datos.
PORT = 8421
URL = f"http://{HOST}:{PORT}"

STARTUP_TIMEOUT_SECONDS = 30.0
SHUTDOWN_TIMEOUT_SECONDS = 10.0
POLL_MILLISECONDS = 100


def main() -> None:
    # Imprescindible en un ejecutable: los PDF se leen en un proceso aparte.
    multiprocessing.freeze_support()
    parser = argparse.ArgumentParser(prog="Cestalytics")
    parser.add_argument("--no-browser", action="store_true", help="No abre el navegador.")
    open_browser = not parser.parse_args().no_browser

    data_dir = get_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)

    # Solo un programa puede ocupar el puerto: así no se abre dos veces.
    listener = claim_port(PORT)
    if listener is None:
        show_running_instance(open_browser)
        return

    # No hay consola donde escribir los errores. Se guardan los de la última vez.
    log_path = data_dir / "errores.log"
    logging.basicConfig(filename=log_path, filemode="w", encoding="utf-8", level=logging.WARNING)
    try:
        server = LocalServer(data_dir, listener)
        server.start()
        StatusWindow(server, open_browser).run()
        server.stop()
    except Exception:
        logging.exception("Error inesperado")
        show_error(f"Ha ocurrido un error. El motivo está en este fichero:\n\n{log_path}")
        sys.exit(1)


def get_data_dir() -> Path:
    """Carpeta del usuario. Está fuera de la del programa para no perderla al actualizar."""
    base = os.environ.get("LOCALAPPDATA")
    return (Path(base) if base else Path.home()) / "Cestalytics"


def get_bundle_dir() -> Path:
    """Carpeta donde PyInstaller deja la web y el número de versión."""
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
    try:
        with urllib.request.urlopen(f"{url}/api/health", timeout=2) as response:
            health = json.load(response)
    except OSError, ValueError:
        return False
    return isinstance(health, dict) and health.get("status") == "ok"


def show_running_instance(open_browser: bool) -> None:
    """El puerto está ocupado: normalmente, porque Cestalytics ya está abierta."""
    deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if is_cestalytics(URL):
            if open_browser:
                webbrowser.open(URL)
            return
        time.sleep(0.5)
    show_error(f"Otro programa está usando el puerto {PORT}. Ciérralo y vuelve a intentarlo.")


def show_error(message: str) -> None:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("Cestalytics", message, parent=root)
    root.destroy()


class LocalServer:
    """El servidor web, en un hilo: el principal lo necesita la ventana."""

    def __init__(self, data_dir: Path, listener: socket.socket) -> None:
        bundle_dir = get_bundle_dir()
        version_file = bundle_dir / "version.txt"
        if version_file.exists():
            os.environ["CESTALYTICS_VERSION"] = version_file.read_text(encoding="utf-8").strip()

        static_dir = bundle_dir / "static"
        settings = Settings(
            database_path=data_dir / "cestalytics.db",
            static_dir=static_dir if static_dir.exists() else None,
        )
        config = uvicorn.Config(
            create_app(settings),
            # Sin consola, la configuración de registro de uvicorn falla.
            log_config=None,
            timeout_graceful_shutdown=3,
        )
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(
            target=self._server.run, kwargs={"sockets": [listener]}, daemon=True
        )

    @property
    def is_ready(self) -> bool:
        return self._server.started

    @property
    def is_running(self) -> bool:
        return self._thread.is_alive()

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._server.should_exit = True
        self._thread.join(SHUTDOWN_TIMEOUT_SECONDS)


class StatusWindow:
    """Ventana que indica que Cestalytics está en marcha. Al cerrarla, se detiene."""

    def __init__(self, server: LocalServer, open_browser: bool) -> None:
        self._server = server
        self._open_browser = open_browser

        use_sharp_text()
        self._root = tk.Tk()
        self._root.title("Cestalytics")
        self._root.resizable(False, False)
        icon = get_bundle_dir() / "cestalytics.ico"
        if icon.exists():
            self._root.iconbitmap(icon)  # type: ignore[no-untyped-call]

        frame = ttk.Frame(self._root, padding=24)
        frame.grid()
        self._status = ttk.Label(frame, text="Abriendo Cestalytics…", font=("Segoe UI", 12))
        self._status.grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(
            frame,
            text="Se usa desde el navegador. Deja esta ventana abierta\n"
            "mientras la uses. Si la cierras, Cestalytics se detiene.",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 20))
        self._open_button = ttk.Button(
            frame, text="Abrir en el navegador", command=open_web, state="disabled"
        )
        self._open_button.grid(row=2, column=0, sticky="w")
        ttk.Button(frame, text="Cerrar Cestalytics", command=self._root.destroy).grid(
            row=2, column=1, sticky="e"
        )

    def run(self) -> None:
        """Muestra la ventana hasta que se cierre."""
        self._wait_for_server()
        self._root.mainloop()

    def _wait_for_server(self) -> None:
        if self._server.is_ready:
            self._status.configure(text="Cestalytics está en marcha")
            self._open_button.configure(state="normal")
            if self._open_browser:
                open_web()
        elif self._server.is_running:
            self._root.after(POLL_MILLISECONDS, self._wait_for_server)
        else:
            messagebox.showerror(
                "Cestalytics",
                "No se ha podido abrir. El motivo está en este fichero:\n\n"
                f"{get_data_dir() / 'errores.log'}",
                parent=self._root,
            )
            self._root.destroy()


def open_web() -> None:
    webbrowser.open(URL)


def use_sharp_text() -> None:
    """Sin esto, Windows amplía la ventana y el texto se ve borroso."""
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)


if __name__ == "__main__":
    main()
