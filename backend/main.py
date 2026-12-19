"""AU Vaani API + static front end.

Run from the project root:
    python -m uvicorn backend.main:app --reload --port 8000
Then open http://localhost:8000 (call simulator) and http://localhost:8000/dashboard (audit dashboard).
"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import llm
from .audit import Audit
from .config import FRONTEND_DIR
from .dialogue import Engine
from .kb import KnowledgeBase
from .mock_bank import MockBank

app = FastAPI(title="AU Vaani: multilingual inbound voice agent (prototype)", version="0.1.0")
bank = MockBank()
audit = Audit()
kb = KnowledgeBase()
engine = Engine(bank, audit, kb)


class StartCall(BaseModel):
    caller_number: str = ""


class Say(BaseModel):
    text: str


class Keypad(BaseModel):
    digits: str


class Toggle(BaseModel):
    on: bool


def _session(call_id):
    if call_id not in engine.sessions:
        raise HTTPException(404, "Unknown call")
    return call_id


@app.get("/")
def call_page():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/dashboard")
def dashboard_page():
    return FileResponse(FRONTEND_DIR / "dashboard.html")


@app.get("/api/health")
def health():
    return {"ok": True, "data_source": bank.source, "kb_sections": len(kb.chunks), "rate_rows": len(kb.rates),
            "llm": llm.available(), "llm_provider": llm.config.LLM_PROVIDER or None, "llm_usage": llm.USAGE, "bank_outage": bank.outage, "simulated_bank": True}


@app.get("/api/demo/callers")
def demo_callers():
    """Synthetic callers for the demo picker. The Customer ID hint is a presenter convenience only."""
    return bank.demo_callers()


@app.post("/api/call/start")
def start_call(body: StartCall):
    return engine.start_call(body.caller_number)


@app.post("/api/call/{call_id}/say")
def say(call_id: str, body: Say):
    return engine.handle_text(_session(call_id), body.text[:500])


@app.post("/api/call/{call_id}/keypad")
def keypad(call_id: str, body: Keypad):
    return engine.handle_dtmf(_session(call_id), body.digits[:16])


@app.post("/api/call/{call_id}/barge-in")
def barge_in(call_id: str):
    return {"events": engine.barge_in(_session(call_id))}


@app.post("/api/call/{call_id}/end")
def end_call(call_id: str):
    return {"state": engine.end_call(_session(call_id))}


@app.get("/api/calls")
def calls():
    return audit.list_calls()


@app.get("/api/calls/{call_id}")
def call_detail(call_id: str):
    data = audit.get_call(call_id)
    if not data["call"]:
        raise HTTPException(404, "Unknown call")
    return data


@app.get("/api/stats")
def stats():
    return audit.stats()


@app.post("/api/admin/outage")
def outage(body: Toggle):
    bank.outage = body.on
    return {"bank_outage": bank.outage}


@app.post("/api/admin/reset")
def reset(clear_audit: bool = False):
    bank.reset()
    kb.reload()
    if clear_audit:
        audit.clear()
    return {"ok": True, "data_source": bank.source}


app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
