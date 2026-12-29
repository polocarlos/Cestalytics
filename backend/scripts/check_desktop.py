"""Prueba el programa de Windows como lo usaría una persona, con datos de ejemplo.

Usa una carpeta de datos temporal: no toca la del usuario. Uso, en Windows:

    uv run python -m scripts.check_desktop dist/Cestalytics/Cestalytics.exe
"""

import os
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import NoReturn

import httpx2

from app.desktop import PORT, URL, claim_port, is_cestalytics

EXAMPLES = Path(__file__).parents[2] / "frontend" / "public" / "ejemplos"
TIMEOUT_SECONDS = 60.0


def main() -> None:
    program = Path(sys.argv[1]).resolve()
    listener = claim_port(PORT)
    if listener is None:
        fail(f"el puerto {PORT} está ocupado. Si tienes Cestalytics abierta, ciérrala.")
    listener.close()

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data_dir:
        environment = os.environ | {"LOCALAPPDATA": data_dir}
        try:
            check_program(program, environment)
        except Exception:
            log = Path(data_dir) / "Cestalytics" / "errores.log"
            details = log.read_text(encoding="utf-8") if log.exists() else "sin fichero de errores"
            fail(f"{traceback.format_exc()}\n{details}")


def check_program(program: Path, environment: dict[str, str]) -> None:
    process = open_program(program, environment)
    try:
        check_web()
        receipts = import_examples()
        check_backup()
        check_demo()
        check_second_instance(program, environment)
    finally:
        close_program(process)

    process = open_program(program, environment)
    try:
        check(count_receipts() == receipts, "conserva los tickets al volver a abrirse")
    finally:
        close_program(process)


def fail(reason: str) -> NoReturn:
    # Con este formato, GitHub muestra el motivo en la página del flujo.
    print("::error::" + reason.replace("\n", "%0A"))
    raise SystemExit(1)


def check(condition: bool, description: str) -> None:
    if not condition:
        raise RuntimeError(f"No cumple: {description}")
    print(f"Bien: {description}")


def open_program(program: Path, environment: dict[str, str]) -> subprocess.Popen[bytes]:
    process = subprocess.Popen([program, "--no-browser"], env=environment)
    deadline = time.monotonic() + TIMEOUT_SECONDS
    while not is_cestalytics(URL):
        if process.poll() is not None or time.monotonic() > deadline:
            process.kill()
            raise RuntimeError(f"El programa no responde en el puerto {PORT}.")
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


def check_web() -> None:
    page = httpx2.get(URL)
    check(page.status_code == 200 and "Cestalytics" in page.text, "muestra la web")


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


def check_second_instance(program: Path, environment: dict[str, str]) -> None:
    second = subprocess.run([program, "--no-browser"], env=environment, timeout=TIMEOUT_SECONDS)
    check(second.returncode == 0 and is_cestalytics(URL), "no se abre dos veces")


if __name__ == "__main__":
    main()
