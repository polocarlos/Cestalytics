@echo off
rem Arranca Cestalytics y la abre en el navegador.
rem Sin acentos: Windows puede leer mal los ficheros .cmd que los llevan.
title Cestalytics
cd /d "%~dp0"

where docker >nul 2>nul
if errorlevel 1 (
  echo No se encuentra Docker. Instala Docker Desktop y vuelve a intentarlo:
  echo https://www.docker.com/products/docker-desktop/
  goto error
)

docker info >nul 2>nul
if not errorlevel 1 goto start

echo Abriendo Docker Desktop. Puede tardar un par de minutos...
if exist "%ProgramFiles%\Docker\Docker\Docker Desktop.exe" start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
set /a attempts=0

:wait
timeout /t 3 /nobreak >nul
docker info >nul 2>nul
if not errorlevel 1 goto start
set /a attempts+=1
if %attempts% lss 60 goto wait
echo Docker no ha respondido. Abre Docker Desktop a mano y vuelve a intentarlo.
goto error

:start
echo Arrancando Cestalytics. La primera vez se descarga y tarda un poco...
docker compose up --detach --no-build --wait
if errorlevel 1 (
  echo No se ha podido arrancar. Consulta los problemas frecuentes:
  echo https://github.com/polocarlos/Cestalytics/blob/main/docs/instalacion.md
  goto error
)
start "" http://localhost:8080
exit /b 0

:error
echo.
pause
exit /b 1
