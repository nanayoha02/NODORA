@echo off
REM Instala NODORA como app (Escritorio + menu Inicio + Aplicaciones instaladas). Requiere haber ejecutado build_exe.bat
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar_nodora.ps1"
pause
