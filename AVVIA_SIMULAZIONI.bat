@echo off
setlocal
cd /d "%~dp0"

set "VENV_PY=%~dp0.venv\Scripts\python.exe"
set "VENV_PYW=%~dp0.venv\Scripts\pythonw.exe"

if exist "%VENV_PY%" goto check_modules

where py >nul 2>nul
if errorlevel 1 goto use_python
py -3 -c "import sys; raise SystemExit(sys.version_info < (3, 9))" >nul 2>nul
if errorlevel 1 goto use_python
echo Preparo l'ambiente Python locale...
py -3 -m venv "%~dp0.venv"
if errorlevel 1 goto setup_error
goto check_modules

:use_python
where python >nul 2>nul
if errorlevel 1 goto no_python
python --version >nul 2>nul
if errorlevel 1 goto no_python
python -c "import sys; raise SystemExit(sys.version_info < (3, 9))" >nul 2>nul
if errorlevel 1 goto old_python
echo Preparo l'ambiente Python locale...
python -m venv "%~dp0.venv"
if errorlevel 1 goto setup_error

:check_modules
"%VENV_PY%" -c "import sys; raise SystemExit(sys.version_info < (3, 9))" >nul 2>nul
if errorlevel 1 goto old_python
"%VENV_PY%" -c "import tkinter" >nul 2>nul
if errorlevel 1 goto no_tkinter
"%VENV_PY%" -c "import numpy, cv2" >nul 2>nul
if errorlevel 1 (
    echo Installo le dipendenze del simulatore. Serve una connessione Internet...
    "%VENV_PY%" -m pip install -r requirements.txt
    if errorlevel 1 goto dependency_error
)

if not exist "%VENV_PYW%" goto no_pythonw
start "" "%VENV_PYW%" "%~dp0avvia_simulazioni.py"
exit /b 0

:no_python
echo Python 3 non trovato. Installa Python 3 e seleziona l'opzione per aggiungerlo al PATH.
goto failed

:old_python
echo Serve Python 3.9 o successivo. Installa una versione recente di Python e riprova.
goto failed

:no_tkinter
echo Tkinter non e' disponibile in questa installazione Python. Reinstalla Python includendo Tcl/Tk.
goto failed

:no_pythonw
echo Non trovo pythonw.exe nell'ambiente virtuale. Verifica l'installazione di Python.
goto failed

:dependency_error
echo Installazione delle dipendenze non riuscita. Controlla la connessione Internet e riprova.
goto failed

:setup_error
echo Non sono riuscito a creare l'ambiente Python .venv.
goto failed

:failed
pause
exit /b 1

