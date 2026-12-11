"""Local-first REST API and static incident investigation dashboard."""
import os, secrets
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict
from .scenarios import all_incidents
from .agent import Investigator
from .store import Store

class RunRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    incident_id: str
    mode: Literal["demo","ollama"]="demo"
    engine: Literal["native","langgraph"]="native"
class Approval(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    approve: bool

def create_app(db=None):
    app=FastAPI(title="IncidentLens",version="0.1.0")
    store=Store(db)
    reader=os.getenv("INCIDENTLENS_ANALYST_KEY","local-analyst")
    operator=os.getenv("INCIDENTLENS_OPERATOR_KEY","local-operator")
    def read_auth(x_api_key: str=Header(default="")):
        if not any(secrets.compare_digest(x_api_key,k) for k in (reader,operator)):
            raise HTTPException(401,"analyst or operator key required")
    def op_auth(x_api_key: str=Header(default="")):
        if not secrets.compare_digest(x_api_key,operator): raise HTTPException(403,"operator key required")
    @app.get("/",response_class=HTMLResponse)
    def index(): return Path(__file__).with_name("dashboard.html").read_text()
    @app.get("/health")
    def health(): return {"status":"ok","sandbox":True}
    @app.get("/incidents",dependencies=[Depends(read_auth)])
    def incidents(): return [{"id":i.id,"service":i.service,"alert":i.alert} for i in all_incidents().values()]
    @app.post("/runs",dependencies=[Depends(read_auth)],status_code=201)
    def run(req: RunRequest):
        try: return store.save(Investigator(req.mode,req.engine).investigate(req.incident_id))
        except ValueError as exc: raise HTTPException(400,str(exc)) from exc
        except (RuntimeError,ImportError) as exc: raise HTTPException(503,str(exc)) from exc
    @app.get("/runs",dependencies=[Depends(read_auth)])
    def runs(): return store.list()
    @app.get("/runs/{rid}",dependencies=[Depends(read_auth)])
    def get(rid: str):
        try: return store.get(rid)
        except KeyError: raise HTTPException(404,"run not found")
    @app.post("/runs/{rid}/approval",dependencies=[Depends(op_auth)])
    def decide(rid: str,body: Approval):
        try: return store.decide(rid,body.approve)
        except KeyError: raise HTTPException(404,"run not found")
        except ValueError as exc: raise HTTPException(409,str(exc)) from exc
    return app

app=create_app()
