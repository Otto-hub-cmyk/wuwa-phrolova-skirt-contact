@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
echo Suxian H7 - local builder for the original white dress v2
echo This launcher uses a local virtual environment. No administrator access needed.
if exist ".venv\Scripts\python.exe" goto install
where py >nul 2>&1
if errorlevel 1 goto python
py -3 -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
if errorlevel 1 goto python
py -3 -m venv .venv
if errorlevel 1 goto failed
goto install
:python
python -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
if errorlevel 1 goto missing
python -m venv .venv
if errorlevel 1 goto failed
:install
".venv\Scripts\python.exe" -m pip --disable-pip-version-check install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -B tools\wizard.py
if errorlevel 1 goto failed
popd
exit /b 0
:missing
echo Please install 64-bit Python 3.13 with Tcl/Tk from python.org.
:failed
echo No game or wardrobe files have been changed. See docs/INSTALL.md.
pause
popd
exit /b 1
