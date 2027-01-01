"""Prueba el programa de Windows como lo usaría una persona, con datos de ejemplo.

Usa una carpeta de datos temporal: no toca la del usuario. Uso, en Windows:

    uv run python -m scripts.check_desktop dist/Cestalytics/Cestalytics.exe

Si tienes Cestalytics abierta, define CESTALYTICS_PORT con otro puerto.
"""

import ctypes
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import urllib.request
from collections.abc import Callable
from ctypes import wintypes
from pathlib import Path
from typing import NoReturn

import httpx2

from app.desktop.dialogs import TITLE
from app.desktop.server import PORT, URL, claim_port, is_cestalytics

# Con esta línea, mypy no revisa el resto en Linux, donde no existen las funciones de Windows.
assert sys.platform == "win32"

EXAMPLES = Path(__file__).parents[2] / "frontend" / "public" / "ejemplos"
TIMEOUT_SECONDS = 60.0

# WebView2 publica aquí qué páginas muestra la ventana del programa.
DEBUG_PORT = 9431

# Lo que añade Windows a los ficheros que se descargan de Internet.
DOWNLOADED_MARK = "[ZoneTransfer]\nZoneId=3\n"

# Constante de la API de Windows.
SW_MINIMIZE = 6


def main() -> None:
    program = Path(sys.argv[1]).resolve()
    listener = claim_port(PORT)
    if listener is None:
        fail(f"el puerto {PORT} está ocupado. Si tienes Cestalytics abierta, ciérrala.")
    listener.close()

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        work_dir = Path(folder)
        environment = os.environ | {
            "LOCALAPPDATA": str(work_dir),
            "CESTALYTICS_DEBUG_PORT": str(DEBUG_PORT),
        }
        try:
            downloaded_program = copy_as_downloaded(program, work_dir / "descarga")
            check_program(downloaded_program, environment)
            check_browser_fallback(downloaded_program, environment, work_dir / "navegador.html")
            check_sudden_end(downloaded_program, environment)
        except Exception:
            log = work_dir / "Cestalytics" / "errores.log"
            details = log.read_text(encoding="utf-8") if log.exists() else "sin fichero de errores"
            fail(f"{traceback.format_exc()}\n{details}")


def copy_as_downloaded(program: Path, folder: Path) -> Path:
    """Copia el programa y marca sus ficheros como hace Windows al descomprimir una descarga."""
    shutil.copytree(program.parent, folder)
    for path in folder.rglob("*"):
        if path.is_file():
            Path(f"{path}:Zone.Identifier").write_text(DOWNLOADED_MARK, encoding="ascii")
    return folder / program.name


def check_program(program: Path, environment: dict[str, str]) -> None:
    process = open_program(program, environment)
    try:
        check_window()
        receipts = import_examples()
        check_backup()
        check_demo()
        check_second_instance(program, environment, process)
    finally:
        close_program(process)

    process = open_program(program, environment)
    try:
        check(count_receipts() == receipts, "conserva los tickets al volver a abrirse")
    finally:
        close_program(process)


def check_browser_fallback(program: Path, environment: dict[str, str], page: Path) -> None:
    """Sin ventana propia, abre el navegador. Aquí lo sustituye curl, que guarda la página."""
    fake_browser = f'curl.exe --silent --output "{page.as_posix()}" %s'
    process = open_program(program, environment | {"BROWSER": fake_browser}, "--navegador")
    try:
        wait_until(page.exists, "abre la web en el navegador si falta WebView2")
        check("Cestalytics" in page.read_text(encoding="utf-8"), "el navegador recibe la web")
    finally:
        close_program(process)


def check_sudden_end(program: Path, environment: dict[str, str]) -> None:
    """Si el programa termina de golpe, su carpeta debe quedar libre para poder actualizarlo."""
    process = open_program(program, environment)
    import_examples()
    process.kill()
    process.wait()

    def can_be_replaced() -> bool:
        try:
            program.parent.rename(program.parent.with_name("version-anterior"))
        except PermissionError:
            return False
        return True

    wait_until(can_be_replaced, "no deja procesos sueltos si termina de golpe")


def fail(reason: str) -> NoReturn:
    # Con este formato, GitHub muestra el motivo en la página del flujo.
    print("::error::" + reason.replace("\n", "%0A"))
    raise SystemExit(1)


def check(condition: bool, description: str) -> None:
    if not condition:
        raise RuntimeError(f"No cumple: {description}")
    print(f"Bien: {description}")


def wait_until(condition: Callable[[], bool], description: str) -> None:
    deadline = time.monotonic() + TIMEOUT_SECONDS
    is_met = condition()
    while not is_met and time.monotonic() < deadline:
        time.sleep(0.2)
        is_met = condition()
    check(is_met, description)


def open_program(
    program: Path, environment: dict[str, str], *arguments: str
) -> subprocess.Popen[bytes]:
    process = subprocess.Popen([program, *arguments], env=environment)
    deadline = time.monotonic() + TIMEOUT_SECONDS
    # La web responde un poco antes de que aparezca la ventana.
    while not (is_cestalytics(URL) and find_window(process)):
        if process.poll() is not None or time.monotonic() > deadline:
            process.kill()
            raise RuntimeError(f"El programa no se abre o no responde en el puerto {PORT}.")
        time.sleep(0.2)
    return process


def close_program(process: subprocess.Popen[bytes]) -> None:
    """Sin «/F», taskkill cierra la ventana igual que el botón de la esquina."""
    subprocess.run(["taskkill", "/PID", str(process.pid)], check=True, capture_output=True)
    try:
        exit_code = process.wait(timeout=20)
    except subprocess.TimeoutExpired:
        process.kill()
        raise RuntimeError("El programa no se cierra.") from None
    check(exit_code == 0, "termina sin errores")


def find_window(process: subprocess.Popen[bytes]) -> int | None:
    """Busca la ventana del programa. Puede haber otra Cestalytics abierta, que no se toca."""
    user32 = ctypes.windll.user32
    window: int | None = user32.FindWindowExW(None, None, None, TITLE)
    while window:
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value == process.pid and user32.IsWindowVisible(window):
            return window
        window = user32.FindWindowExW(None, window, None, TITLE)
    return None


def check_window() -> None:
    """Comprueba que la web se ve en la ventana del programa y no en el navegador."""
    wait_until(lambda: f"{URL}/" in list_window_pages(), "muestra la web en su propia ventana")


def list_window_pages() -> list[str]:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{DEBUG_PORT}/json", timeout=2) as pages:
            # La dirección puede llevar la pantalla al final: «/#/tickets».
            return [page["url"].partition("#")[0] for page in json.load(pages)]
    except OSError:
        return []


def import_examples() -> int:
    for path in sorted(EXAMPLES.glob("*.pdf")):
        files = {"files": (path.name, path.read_bytes(), "application/pdf")}
        response = httpx2.post(f"{URL}/api/imports", files=files, timeout=TIMEOUT_SECONDS)
        check(response.json()[0]["receipt"] is not None, f"lee {path.name}")
    receipts = count_receipts()
    check(receipts > 0, "guarda los tickets")
    return receipts


def count_receipts() -> int:
    return len(httpx2.get(f"{URL}/api/receipts").json())


def check_backup() -> None:
    backup = httpx2.get(f"{URL}/api/backup")
    check(backup.content.startswith(b"SQLite format 3"), "crea una copia de seguridad")
    files = {"file": ("copia.db", backup.content)}
    restored = httpx2.post(f"{URL}/api/backup", files=files, timeout=TIMEOUT_SECONDS)
    check(restored.status_code == 204, "recupera la copia")


def check_demo() -> None:
    response = httpx2.post(f"{URL}/demo-api/reload", timeout=TIMEOUT_SECONDS)
    check(response.status_code == 204, "carga los datos de ejemplo")


def check_second_instance(
    program: Path, environment: dict[str, str], first: subprocess.Popen[bytes]
) -> None:
    user32 = ctypes.windll.user32
    window = find_window(first)
    user32.ShowWindow(window, SW_MINIMIZE)
    check(bool(user32.IsIconic(window)), "se puede minimizar")

    second = subprocess.run([program], env=environment, timeout=TIMEOUT_SECONDS)
    check(second.returncode == 0 and is_cestalytics(URL), "no se abre dos veces")
    wait_until(lambda: not user32.IsIconic(window), "la segunda vez muestra la que ya está abierta")


if __name__ == "__main__":
    main()
