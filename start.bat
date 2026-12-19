@echo off
cd /d "%~dp0"
title Aegis-Prime: Sovereign Intelligence Mesh Launcher
echo ==============================================================================
echo   AEGIS-PRIME: DUAL-SHIELD POST-QUANTUM MESH & AGENT LAUNCHER
echo ==============================================================================
echo.

:: 1. Ensure Node, NPM, and Python are in PATH
set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python312\Scripts;%LOCALAPPDATA%\Programs\Ollama;%APPDATA%\npm;%LOCALAPPDATA%\Author Software\nvm\.nodejs;%LOCALAPPDATA%\Author Software\nvm;%PATH%"

:: 2. Check Ollama Local LLM Engine (Port 11434)
echo [1/7] Probing Ollama LLM Engine (Port 11434)...
curl.exe --connect-timeout 2 -s http://127.0.0.1:11434/api/tags >nul 2>&1
if %errorlevel% neq 0 (
    echo       Starting Ollama service in background...
    start "Ollama Engine" /min cmd /c "ollama serve"
) else (
    echo       [OK] Ollama is active on port 11434.
)

:: 3. Check OmniRoute Neural Gateway (Port 20128)
echo [2/7] Probing OmniRoute Neural Gateway (Port 20128)...
curl.exe --connect-timeout 2 -s http://127.0.0.1:20128/health >nul 2>&1
if %errorlevel% neq 0 (
    echo       Starting OmniRoute Gateway on Port 20128...
    start "OmniRoute Gateway" /min cmd /c "omniroute.cmd"
) else (
    echo       [OK] OmniRoute is active on port 20128.
)

:: 4. Check Cypher-Shield PQC Engine (Port 9200)
echo [3/7] Probing Cypher-Shield PQC Engine (Port 9200)...
curl.exe --connect-timeout 2 -s http://127.0.0.1:9200/health >nul 2>&1
if %errorlevel% neq 0 (
    echo       Starting Cypher-Shield PQC Service on Port 9200...
    start "Cypher-Shield PQC (9200)" /min cmd /c "cd /d "%~dp0cypher-shield\server" && python main.py --port 9200"
) else (
    echo       [OK] Cypher-Shield is active on port 9200.
)

:: 5. Check Zenith-Mesh Substrate PoA Node (Port 9944)
echo [4/7] Probing Zenith-Mesh Substrate Node (Port 9944)...
curl.exe --connect-timeout 2 -s http://127.0.0.1:9944/health >nul 2>&1
if %errorlevel% neq 0 (
    echo       Starting Zenith-Mesh Substrate PoA Node on Port 9944...
    start "Zenith-Mesh PoA (9944)" /min cmd /c "cd /d "%~dp0zenith-mesh\server" && python substrate_server.py --port 9944"
) else (
    echo       [OK] Zenith-Mesh is active on port 9944.
)

:: 6. Check Synapse Microkernel Dispatcher Gateway (Port 9300)
echo [5/7] Probing Synapse Gateway (Port 9300)...
curl.exe --connect-timeout 2 -s http://127.0.0.1:9300/health >nul 2>&1
if %errorlevel% neq 0 (
    echo       Starting Synapse Dispatcher Gateway on Port 9300...
    start "Synapse Dispatcher (9300)" /min cmd /c "cd /d "%~dp0zenith-mesh\server" && python synapse_gateway.py --port 9300"
) else (
    echo       [OK] Synapse Gateway is active on port 9300.
)

:: 7. Check QuantumShield AI Autonomous Agent (Port 8000)
echo [6/7] Probing QuantumShield AI Autonomous Agent (Port 8000)...
curl.exe --connect-timeout 2 -s http://127.0.0.1:8000/health >nul 2>&1
if %errorlevel% neq 0 (
    echo       Starting QuantumShield AI Security Platform on Port 8000...
    start "QuantumShield AI (8000)" /min cmd /c "cd /d "%~dp0ai-autonomous-agent\quantumshield-ai\backend" && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"
) else (
    echo       [OK] QuantumShield AI is active on port 8000.
)

:: Brief pause for services to warm up
ping -n 3 127.0.0.1 >nul

echo [7/7] Launching Synapse-OS Sovereign Web Workspace...
echo.
echo ==============================================================================
echo   ALL AEGIS-PRIME SYSTEMS INITIALIZED & RUNNING!
echo ==============================================================================
echo   - Web Workspace (Synapse-OS)   : http://localhost:8443
echo   - Cypher-Shield PQC Engine     : http://127.0.0.1:9200
echo   - Zenith Substrate RPC Node    : http://127.0.0.1:9944
echo   - Synapse Microkernel Bus      : http://127.0.0.1:9300
echo   - QuantumShield AI Backend     : http://127.0.0.1:8000
echo   - OmniRoute Neural Gateway     : http://127.0.0.1:20128
==============================================================================
echo.

:: Automatically open default browser to workstation after brief delay
start "" /b cmd /c "ping -n 3 127.0.0.1 >nul && start http://localhost:8443"

npm run dev
