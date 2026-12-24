@echo off
cd /d %~dp0

if not exist .env (
    echo [ANORA] .env file missing. Copy .env.example to .env and add your Pushbullet token.
    pause
    exit /b 1
)

if not exist community.db python database_setup.py

start "ANORA server" python sensor_server.py
start "ANORA portal" python -m streamlit run anora_portal.py

REM Optional: expose the server to the phone app
REM start "ngrok" ngrok http 5000
