@echo off
rem Descarga la version mas reciente. Los datos se conservan.
rem Sin acentos: Windows puede leer mal los ficheros .cmd que los llevan.
title Cestalytics
cd /d "%~dp0"

echo Buscando una version nueva...
docker compose pull
if errorlevel 1 (
  echo No se ha podido descargar. Revisa Internet y que Docker Desktop funciona.
  pause
  exit /b 1
)
call "Abrir Cestalytics.cmd"
