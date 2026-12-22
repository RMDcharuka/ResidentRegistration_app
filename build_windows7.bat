@echo off
REM ===========================================================================
REM  Official Residence Management System - Windows 7 build script
REM  Produces: dist\OfficialResidenceManager.exe  (single file, windowed)
REM
REM  Requirements on the build machine:
REM    * Windows 7 SP1 (or newer) with UCRT update KB2999226 + KB2533623
REM    * Python 3.8.10 (32-bit recommended: "Windows x86 executable installer")
REM      with the optional "tcl/tk and IDLE" feature enabled
REM    * PyInstaller 5.13.2 (the last line supporting Python 3.8 / Windows 7)
REM ===========================================================================
setlocal
cd /d "%~dp0"

REM Prefer the 32-bit Python 3.8 launcher entry, then "py -3.8", then "python".
REM (No parenthesised blocks here: %PY% is expanded at parse time inside them.)
set "PY=py -3.8-32"
%PY% --version >nul 2>&1
if not errorlevel 1 goto :have_python
set "PY=py -3.8"
%PY% --version >nul 2>&1
if not errorlevel 1 goto :have_python
set "PY=python"
%PY% --version >nul 2>&1
if not errorlevel 1 goto :have_python
echo [ERROR] Python 3.8 was not found. Install Python 3.8.10 and try again.
pause
exit /b 1

:have_python
echo Using interpreter:
%PY% --version
echo.

echo Checking Tkinter availability ...
%PY% -c "import tkinter" >nul 2>&1
if errorlevel 1 goto :no_tkinter
echo Tkinter found.

echo [1/3] Installing pinned build tooling ...
%PY% -m pip install --upgrade "pip==24.0" "setuptools<70" "wheel"
if errorlevel 1 goto :failed

echo.
echo [2/3] Installing PyInstaller 5.13.2 ...
%PY% -m pip install "pyinstaller==5.13.2"
if errorlevel 1 goto :failed

echo.
echo [3/3] Building OfficialResidenceManager.exe ...
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed ^
    --hidden-import tkinter --hidden-import tkinter.ttk ^
    --hidden-import tkinter.font ^
    --name OfficialResidenceManager app.py
if errorlevel 1 goto :failed
if not exist "dist\OfficialResidenceManager.exe" goto :failed

echo.
echo ===========================================================================
echo  BUILD SUCCESSFUL
echo  Executable: %CD%\dist\OfficialResidenceManager.exe
echo.
echo  Copy the .exe to a WRITABLE folder on the target Windows 7 PC
echo  (for example C:\Users\user\ResidenceManager or D:\ResidenceManager).
echo  Do NOT use C:\Program Files - the database, log and reports are created
echo  next to the .exe on first run.
echo ===========================================================================
pause
exit /b 0

:no_tkinter
echo.
echo [ERROR] This Python installation does not include Tkinter.
echo         The .exe cannot run without it.
echo         Re-run the Python installer, choose Modify, tick
echo         "tcl/tk and IDLE", finish the installer, then run this script again.
pause
exit /b 1

:failed
echo.
echo [ERROR] Build failed. Check the messages above (make sure you are using
echo         Python 3.8.x and that you have an internet connection for pip).
pause
exit /b 1
