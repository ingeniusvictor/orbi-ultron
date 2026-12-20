@echo off
rem Opens ORBI in its own window and starts the local background assistant.
cd /d "%~dp0"
start "" ".venv\Scripts\pythonw.exe" -m ultron.ultron_desktop --open
