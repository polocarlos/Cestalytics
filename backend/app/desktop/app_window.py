"""Ventana propia de Cestalytics. Muestra la web con WebView2, el motor de Edge que trae Windows.

Este fichero solo se carga en Windows: es el único que necesita pywebview.
"""

import ctypes
import os
import sys
from ctypes import wintypes
from pathlib import Path
from typing import Any, NamedTuple

import webview
from webview.platforms import winforms

from app.desktop.dialogs import TITLE, confirm_closing
from app.desktop.server import URL, LocalServer

# Con esta línea, mypy no revisa el resto en Linux, donde no existen las funciones de Windows.
assert sys.platform == "win32"

BACKGROUND = "#f3f5f8"  # el fondo de la web, para que no haya un destello al abrir
# Se reducen si no caben en la pantalla.
PREFERRED_WIDTH = 1280
PREFERRED_HEIGHT = 860
# Una segunda apertura puede llegar justo antes de que aparezca la ventana.
SHOWN_TIMEOUT_SECONDS = 3.0

# Constantes de la API de Windows.
SW_RESTORE = 9
SPI_GETWORKAREA = 0x30
STANDARD_DPI = 96


def is_available() -> bool:
    """Windows 11 trae WebView2. En algún Windows 10 puede faltar."""
    return bool(winforms.is_chromium)


class WindowArea(NamedTuple):
    width: int
    height: int
    x: int
    y: int


def get_window_area() -> WindowArea:
    """Centra la ventana en la pantalla principal, sin tapar la barra de tareas."""
    screen = wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(screen), 0)
    # Windows da píxeles reales, y pywebview espera los que habría sin ampliar la pantalla.
    scale = ctypes.windll.user32.GetDpiForSystem() / STANDARD_DPI
    screen_width = (screen.right - screen.left) / scale
    screen_height = (screen.bottom - screen.top) / scale

    width = min(PREFERRED_WIDTH, screen_width)
    height = min(PREFERRED_HEIGHT, screen_height)
    return WindowArea(
        width=int(width),
        height=int(height),
        x=int(screen.left / scale + (screen_width - width) / 2),
        y=int(screen.top / scale + (screen_height - height) / 2),
    )


class AppWindow:
    def __init__(self, server: LocalServer) -> None:
        self._server = server
        webview.settings["ALLOW_DOWNLOADS"] = True
        # Solo para las pruebas: permite comprobar desde fuera qué página muestra la ventana.
        if debug_port := os.environ.get("CESTALYTICS_DEBUG_PORT"):
            webview.settings["REMOTE_DEBUGGING_PORT"] = int(debug_port)
        area = get_window_area()
        self._window = webview.create_window(
            TITLE,
            URL,
            width=area.width,
            height=area.height,
            x=area.x,
            y=area.y,
            min_size=(380, 560),
            background_color=BACKGROUND,
            # Permite seleccionar y copiar el texto, como en el navegador.
            text_select=True,
        )
        self._window.events.before_show += self._prepare_browser
        self._window.events.closing += self._can_close

    def run(self, browser_data_dir: Path) -> None:
        """Muestra la ventana hasta que se cierre."""
        webview.start(
            private_mode=False,
            storage_path=str(browser_data_dir),
            localization={"windows.fileFilter.allFiles": "Todos los archivos"},
        )

    def show(self) -> None:
        """Pone la ventana delante, aunque esté minimizada."""
        self._window.events.shown.wait(SHOWN_TIMEOUT_SECONDS)
        # Solo si está minimizada: a una ventana maximizada le quitaría el tamaño.
        if ctypes.windll.user32.IsIconic(self._handle):
            ctypes.windll.user32.ShowWindow(self._handle, SW_RESTORE)
        ctypes.windll.user32.SetForegroundWindow(self._handle)

    @property
    def _handle(self) -> int:
        handle: int = self._window.native.Handle.ToInt64()
        return handle

    def _prepare_browser(self) -> None:
        # pywebview desactiva lo que se activa aquí, así que hay que hacerlo después que él.
        browser = self._window.native.webview
        browser.CoreWebView2InitializationCompleted += self._enable_browser_features

    def _enable_browser_features(self, browser: Any, event: Any) -> None:  # noqa: ANN401
        """Activa lo que se usaba en el navegador: volver atrás, buscar, imprimir y el menú."""
        if event.IsSuccess:
            settings = browser.CoreWebView2.Settings
            settings.AreBrowserAcceleratorKeysEnabled = True
            settings.AreDefaultContextMenusEnabled = True

    def _can_close(self) -> bool:
        """Los tickets que falten por importar se perderían: antes de cerrar, pregunta."""
        return not self._server.is_importing or confirm_closing(self._handle)
