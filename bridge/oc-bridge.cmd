@echo off
rem OpenCloning bridge launcher for UGENE.
rem Portable: resolves the bundled Python runtime relative to this script.
setlocal
set "HERE=%~dp0"
set "PY=%HERE%..\runtime\python\python.exe"
if not exist "%PY%" (
  echo [oc-bridge] bundled Python not found: "%PY%" 1>&2
  exit /b 9009
)
"%PY%" "%HERE%opencloning_bridge.py" %*
