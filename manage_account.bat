@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
python "%SCRIPT_DIR%scripts\manage_firebase_account.py" %*
endlocal
