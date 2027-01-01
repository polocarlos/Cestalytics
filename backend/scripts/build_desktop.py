"""Crea el programa de Windows en backend/dist/Cestalytics.

Antes hay que compilar la web, con «npm run build» en frontend/. Uso, en Windows:

    uv run --group desktop python -m scripts.build_desktop 1.0.0
"""

import argparse
from pathlib import Path

import PyInstaller.__main__

BACKEND = Path(__file__).parents[1]
REPOSITORY = BACKEND.parent
WEB = REPOSITORY / "frontend" / "dist"
ICON = REPOSITORY / "instalacion" / "windows" / "cestalytics.ico"
WORK = BACKEND / "build"
DIST = BACKEND / "dist"

# Windows marca los ficheros de un .zip descargado, y .NET se niega a cargar bibliotecas marcadas.
# Las necesita la ventana del programa, así que hay que permitirlo de forma expresa.
NET_CONFIG = """<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <runtime>
    <loadFromRemoteSources enabled="true" />
  </runtime>
</configuration>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", nargs="?", default="desarrollo")
    version: str = parser.parse_args().version

    if not (WEB / "index.html").exists():
        raise SystemExit("Falta la web compilada: ejecuta «npm run build» en frontend/.")

    WORK.mkdir(exist_ok=True)
    version_file = WORK / "version.txt"
    version_file.write_text(version, encoding="utf-8")

    PyInstaller.__main__.run(
        [
            str(BACKEND / "app" / "desktop" / "main.py"),
            "--name=Cestalytics",
            "--noconfirm",
            "--clean",
            # Una carpeta arranca antes que un solo fichero, que se descomprime cada vez,
            # y los antivirus desconfían menos.
            "--onedir",
            "--windowed",
            f"--icon={ICON}",
            f"--paths={BACKEND}",
            f"--distpath={DIST}",
            f"--workpath={WORK}",
            f"--specpath={WORK}",
            # Lo que se carga por su nombre y PyInstaller no puede descubrir solo.
            "--collect-submodules=app",
            "--collect-submodules=uvicorn",
            "--collect-data=pdfminer",
            "--collect-all=alembic",
            # Las migraciones, el IPC, las categorías y los datos de la demo.
            f"--add-data={BACKEND / 'app'};app",
            f"--add-data={WEB};static",
            f"--add-data={ICON};.",
            f"--add-data={version_file};.",
        ]
    )
    (DIST / "Cestalytics" / "Cestalytics.exe.config").write_text(NET_CONFIG, encoding="utf-8")


if __name__ == "__main__":
    main()
