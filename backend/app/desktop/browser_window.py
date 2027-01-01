"""Reserva para los equipos sin WebView2: la web se abre en el navegador.

Una ventana pequeña indica que Cestalytics está en marcha. Al cerrarla, se detiene.
"""

import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import ttk

from app.desktop.dialogs import TITLE, confirm_closing
from app.desktop.server import URL, LocalServer


def run(server: LocalServer, icon: Path) -> None:
    """Abre el navegador y espera hasta que se cierre la ventana."""
    root = tk.Tk()
    root.title(TITLE)
    root.resizable(False, False)
    if icon.exists():
        root.iconbitmap(icon)  # type: ignore[no-untyped-call]

    def close() -> None:
        window_handle = int(root.wm_frame(), 16)
        if not server.is_importing or confirm_closing(window_handle):
            root.destroy()

    frame = ttk.Frame(root, padding=24)
    frame.grid()
    title = ttk.Label(frame, text="Cestalytics está en marcha", font=("Segoe UI", 12))
    title.grid(row=0, column=0, columnspan=2, sticky="w")
    explanation = ttk.Label(
        frame,
        text="Se usa desde el navegador. Deja esta ventana abierta\n"
        "mientras la uses. Si la cierras, Cestalytics se detiene.",
    )
    explanation.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 20))
    open_button = ttk.Button(frame, text="Abrir en el navegador", command=open_web)
    open_button.grid(row=2, column=0, sticky="w")
    close_button = ttk.Button(frame, text="Cerrar Cestalytics", command=close)
    close_button.grid(row=2, column=1, sticky="e")

    root.protocol("WM_DELETE_WINDOW", close)
    open_web()
    root.mainloop()


def open_web() -> None:
    webbrowser.open(URL)
