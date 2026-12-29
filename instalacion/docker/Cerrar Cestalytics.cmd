@echo off
rem Detiene Cestalytics. Los datos se conservan.
rem Sin acentos: Windows puede leer mal los ficheros .cmd que los llevan.
title Cestalytics
cd /d "%~dp0"

docker compose stop
if errorlevel 1 (
  echo No se ha podido cerrar. Comprueba que Docker Desktop funciona.
  pause
  exit /b 1
)
