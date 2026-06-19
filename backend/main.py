"""
main.py  –  FastAPI application
Serves:
  • POST /webhook          – RetellAI call events
  • WS   /llm-websocket/{call_id} – RetellAI Custom LLM endpoint
  • GET  /api/products     – product list for the dashboard
  • GET  /api/stats        – summary stats for the dashboard
  • GET  /api/call-logs    – in-memory call log list
  • Static files from  dashboard/
"""
import json
import os
import sys
import time
import asyncio
from datetime import datetime
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
import uvicorn
from dotenv import load_dotenv

# ------------------------------------------------------------------ #
# Bootstrap                                                            #
# ------------------------------------------------------------------ #
load_dotenv()

# Make sure we can import sibling modules whether running from project
# root or from the backend/ directory.
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from backend.excel_reader import ExcelReader
from backend.llm_handler import LLMHandler

app = FastAPI(title="RetellAI Product Voice Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------------------------------------------------------------ #
# Singletons                                                           #
# ------------------------------------------------------------------ #
excel_reader = ExcelReader("data/products.xlsx")
llm_handler  = LLMHandler(excel_reader)

# In-memory call log (reset on restart)
call_logs: list[dict[str, Any]] = []

# ------------------------------------------------------------------ #
# REST endpoints                                                       #
# ------------------------------------------------------------------ #
@app.get("/api/products")
async def get_products():
    return excel_reader.get_all_data()


@app.get("/api/stats")
async def get_stats():
    return excel_reader.get_stats()


@app.get("/api/call-logs")
async def get_call_logs():
    return list(reversed(call_logs))


@app.post("/api/reload-data")
async def reload_data():
    """Hot-reload the Excel file without restarting the server."""
    excel_reader.reload()
    return {"status": "reloaded", "total": len(excel_reader.get_all_data())}


# ------------------------------------------------------------------ #
# RetellAI Webhook  (POST /webhook)                                    #
# ------------------------------------------------------------------ #
@app.post("/webhook")
async def retell_webhook(request: Request):
    """Receives call lifecycle events from RetellAI."""
    body = await request.json()
    event    = body.get("event", "")
    call_obj = body.get("data", {})
    call_id  = call_obj.get("call_id", "unknown")

    if event == "call_started":
        call_logs.append({
            "call_id":   call_id,
            "status":    "active",
            "started_at": datetime.utcnow().isoformat() + "Z",
            "ended_at":   None,
            "duration":   None,
            "transcript": [],
        })

    elif event == "call_ended":
        for log in call_logs:
            if log["call_id"] == call_id:
                log["status"]    = "ended"
                log["ended_at"]  = datetime.utcnow().isoformat() + "Z"
                transcript = call_obj.get("transcript", [])
                log["transcript"] = transcript
                break

    elif event == "call_analyzed":
        pass  # could store sentiment / summary here

    return JSONResponse({"status": "ok"})


# ------------------------------------------------------------------ #
# RetellAI Custom LLM  (WebSocket /llm-websocket/{call_id})           #
# ------------------------------------------------------------------ #
@app.websocket("/llm-websocket/{call_id}")
async def llm_websocket(websocket: WebSocket, call_id: str):
    await websocket.accept()
    print(f"[WS] Connected  call_id={call_id}")

    # Record call start
    call_logs.append({
        "call_id":    call_id,
        "status":     "active",
        "started_at": datetime.utcnow().isoformat() + "Z",
        "ended_at":   None,
        "duration":   None,
        "transcript": [],
    })
    start_ts = time.time()

    # Opening greeting — sent immediately so the caller hears something
    await websocket.send_text(json.dumps({
        "response_id":      0,
        "content":          "Hello! Welcome to our product store. I'm your voice assistant. I can help you with product prices, availability, and specifications. What would you like to know today?",
        "content_complete": True,
        "end_call":         False,
    }))

    try:
        while True:
            raw  = await asyncio.wait_for(websocket.receive_text(), timeout=300)
            data = json.loads(raw)
            interaction = data.get("interaction_type", "")

            if interaction == "ping_pong":
                # Keep-alive
                await websocket.send_text(json.dumps({"response_type": "pong"}))
                continue

            if interaction in ("response_required", "reminder_required"):
                response_id = data.get("response_id", 0)
                transcript  = data.get("transcript", [])

                # Extract latest user utterance
                user_msg = ""
                for turn in reversed(transcript):
                    if turn.get("role") == "user":
                        user_msg = turn.get("content", "")
                        break

                print(f"[LLM] user='{user_msg}'")
                response = await llm_handler.get_response(user_msg, transcript)
                print(f"[LLM] agent='{response[:80]}...'")

                await websocket.send_text(json.dumps({
                    "response_id":      response_id,
                    "content":          response,
                    "content_complete": True,
                    "end_call":         False,
                }))

    except (WebSocketDisconnect, asyncio.TimeoutError):
        pass
    except Exception as exc:
        print(f"[WS] Error: {exc}")
    finally:
        duration = int(time.time() - start_ts)
        for log in call_logs:
            if log["call_id"] == call_id:
                log["status"]   = "ended"
                log["ended_at"] = datetime.utcnow().isoformat() + "Z"
                log["duration"] = duration
                break
        print(f"[WS] Disconnected  call_id={call_id}  duration={duration}s")


# ------------------------------------------------------------------ #
# Static dashboard                                                     #
# ------------------------------------------------------------------ #
DASHBOARD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "dashboard")

@app.get("/")
async def serve_dashboard():
    return FileResponse(os.path.join(DASHBOARD_DIR, "index.html"))

@app.get("/style.css")
async def serve_css():
    return FileResponse(os.path.join(DASHBOARD_DIR, "style.css"))

@app.get("/app.js")
async def serve_js():
    return FileResponse(os.path.join(DASHBOARD_DIR, "app.js"))


# ------------------------------------------------------------------ #
# Entry-point                                                          #
# ------------------------------------------------------------------ #
if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
