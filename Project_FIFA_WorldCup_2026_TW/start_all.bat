@echo off
chcp 65001 > nul
cd /d "C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW"

:: Telegram bot credentials (must be set for notifications to work)
set TELEGRAM_BOT_TOKEN=8237046348:AAFQuJavHmL_dWu_ot3hciym6UiP7_UTneA
set TELEGRAM_CHAT_ID=8257517978

:: Daily summary notifications (1 = on, 0 = off)
set DAILY_PRE_NOTIFY=1
set DAILY_POST_NOTIFY=1

:: ── Stop any existing processes to avoid duplicates ──────────────────────────
python -c "import os, signal, psutil; [os.kill(p.info['pid'], signal.SIGTERM) for p in psutil.process_iter(['pid','cmdline']) for cmd in (' '.join(p.info['cmdline'] or []),) if 'engine/server.py' in cmd or 'engine/scheduler.py' in cmd or 'engine/api_server.py' in cmd if p.info['pid'] != os.getpid()]" 2>nul

:: Also release ports 8765 and 8766 as a fallback
python -c "import os, signal, psutil; [os.kill(c.pid, signal.SIGTERM) for c in psutil.net_connections(kind='inet') if c.laddr.port in (8765, 8766) and c.status == psutil.CONN_LISTEN]" 2>nul

timeout /t 2 /nobreak > nul

:: ── Start Dashboard Server ─────────────────────────────────────────────────────
echo Starting World Cup 2026 Dashboard Server...
start "WC2026 Server" /MIN python engine/server.py

timeout /t 2 /nobreak > nul

:: ── Start API Server ───────────────────────────────────────────────────────────
echo Starting API Server on port 8766...
start "WC2026 API Server" /MIN python engine/api_server.py --port 8766

timeout /t 2 /nobreak > nul

:: ── Start Time-Correction Scheduler ─────────────────────────────────────────
echo Starting Time-Correction Scheduler...
start "WC2026 Scheduler" /MIN python engine/scheduler.py

:: ── Optional: trigger an initial prediction rebuild on startup ────────────────
:: Uncomment the following line to rebuild all predictions when the server first starts:
:: timeout /t 5 /nobreak > nul
:: echo [Startup] Triggering initial prediction rebuild...
:: curl -s -X POST http://localhost:8766/api/rebuild_predictions > nul 2>&1

echo.
echo Dashboard:  http://localhost:8765/index.html
echo SSE stream: http://localhost:8765/update-stream
echo Status API: http://localhost:8765/api/status
echo API Server:  http://localhost:8766/api/status
echo.
echo To stop everything, run stop_all.bat (stops server + api_server + scheduler).
echo.
pause
