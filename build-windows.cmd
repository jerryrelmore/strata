@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    py -3.12 -m venv .venv || goto :failed
)
.venv\Scripts\python.exe -m pip install -r requirements-build.txt || goto :failed
.venv\Scripts\python.exe -m unittest discover -s tests || goto :failed
.venv\Scripts\python.exe build_native.py --smoke %* || goto :failed
echo Build complete. Find the ZIP in releases.
exit /b 0
:failed
echo Build failed. See the error above.
exit /b 1
