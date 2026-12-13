@echo off
setlocal
set "CONSOLELANG_SOURCE=%~dp0..\source\consolelang_gui.py"
if not exist "%CONSOLELANG_SOURCE%" goto missing_source
cd /d "%USERPROFILE%"
if defined CONSOLELANG_PYTHON goto configured_python
where py >nul 2>nul
if errorlevel 1 goto default_python
py -3 -c "import sys,tkinter; assert sys.version_info >= (3,10); assert tkinter.TkVersion >= 8.6" >nul 2>nul
if errorlevel 1 goto default_python
py -3 "%CONSOLELANG_SOURCE%"
set "CONSOLELANG_EXIT=%ERRORLEVEL%"
goto finish
:default_python
python -c "import sys,tkinter; assert sys.version_info >= (3,10); assert tkinter.TkVersion >= 8.6" >nul 2>nul
if errorlevel 1 goto missing_python
python "%CONSOLELANG_SOURCE%"
set "CONSOLELANG_EXIT=%ERRORLEVEL%"
goto finish
:configured_python
"%CONSOLELANG_PYTHON%" -c "import sys,tkinter; assert sys.version_info >= (3,10); assert tkinter.TkVersion >= 8.6" >nul 2>nul
if errorlevel 1 goto missing_python
"%CONSOLELANG_PYTHON%" "%CONSOLELANG_SOURCE%"
set "CONSOLELANG_EXIT=%ERRORLEVEL%"
goto finish
:missing_source
echo Missing ..\source\consolelang_gui.py. Keep the release folders together.
set "CONSOLELANG_EXIT=1"
goto finish
:missing_python
echo Python 3.10+ with Tcl/Tk is required. Install Python and include Tcl/Tk support.
echo You can set CONSOLELANG_PYTHON to the full path of a compatible python.exe.
set "CONSOLELANG_EXIT=1"
:finish
if not "%CONSOLELANG_EXIT%"=="0" pause
exit /b %CONSOLELANG_EXIT%
