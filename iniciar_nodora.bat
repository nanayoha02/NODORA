@echo off
REM Inicia NODORA con el Python instalado (sin .exe): util si una directiva de Windows
REM (Device Guard / Control de aplicaciones) bloquea ejecutables nuevos.
cd /d "%~dp0"
python -c "import PySide6, pypsrp" 2>nul || python -m pip install -r requirements.txt
start "" pythonw -m nodora
