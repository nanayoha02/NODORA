@echo off
REM Genera dist\NODORA\NODORA.exe (requiere Python 3.10+ de 64 bits y conexion para instalar paquetes)
REM Usa "python -m ..." en lugar de pip.exe/pyinstaller.exe: algunas directivas (Device Guard) bloquean esos .exe.
setlocal
cd /d "%~dp0"
if not exist .venv ( py -3 -m venv .venv || goto :err )
set "PY=%~dp0.venv\Scripts\python.exe"
"%PY%" -m pip install --upgrade pip || goto :err
"%PY%" -m pip install -r requirements-dev.txt || goto :err
"%PY%" tools\make_assets.py || goto :err
"%PY%" -m PyInstaller --noconfirm --clean --windowed --name NODORA --icon assets\nodora.ico --collect-submodules pypsrp --collect-submodules spnego --add-data "assets;assets" main.py || goto :err
echo.
echo Listo: dist\NODORA\NODORA.exe
exit /b 0
:err
echo ERROR: revise los mensajes anteriores.
echo Si Windows bloquea el programa (Device Guard), use la instalacion con Python: ver docs\laboratorio_psrp.md
exit /b 1
