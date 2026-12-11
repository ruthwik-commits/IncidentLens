"""SQLite run history and atomic, idempotent approval of sandbox actions."""
import json, sqlite3, uuid, os
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from .scenarios import get_incident, CATALOG

def now():
    return datetime.now(timezone.utc).isoformat()

class Store:
    def __init__(self, path=None):
        self.path = Path(path or os.getenv("INCIDENTLENS_DB", "data/runs.db"))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as c:
            c.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, body TEXT NOT NULL)")
    @contextmanager
    def connect(self):
        c = sqlite3.connect(self.path, timeout=10)
        try:
            with c:
                yield c
        finally:
            c.close()
    def save(self, result):
        r={**result,"run_id":str(uuid.uuid4()),"created_at":now()}
        with self.connect() as c:
            c.execute("INSERT INTO runs VALUES (?,?)", (r["run_id"],json.dumps(r)))
        return r
    def get(self, rid):
        with self.connect() as c:
            row=c.execute("SELECT body FROM runs WHERE id=?",(rid,)).fetchone()
        if row is None: raise KeyError(rid)
        return json.loads(row[0])
    def list(self):
        with self.connect() as c:
            rows=c.execute("SELECT body FROM runs ORDER BY rowid DESC LIMIT 100").fetchall()
        return [json.loads(r[0]) for r in rows]
    def decide(self, rid, approve):
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            row=c.execute("SELECT body FROM runs WHERE id=?",(rid,)).fetchone()
            if not row: raise KeyError(rid)
            r=json.loads(row[0])
            if r["status"] != "awaiting_approval":
                if r.get("approval",{}).get("approved") is approve: return r
                raise ValueError("run is not awaiting approval")
            r["approval"]={"approved":approve,"at":now(),"role":"operator"}
            if not approve:
                r["status"]="rejected"
            else:
                # Sandbox transition only. The model cannot invoke this path.
                fixture=get_incident(r["incident_id"])
                action=r["action"]
                if action not in {x[-1] for x in CATALOG.values()}:
                    raise ValueError("action not allowlisted")
                # Simulated system responds to correct recovery action. No shell or external resource.
                recovered=action==fixture.action
                r["verification"]={"simulated":True,"action":action,"before":"degraded","after":"healthy" if recovered else "degraded","recovered":recovered}
                r["status"]="recovered" if recovered else "recovery_failed"
            r["trace"].append({"stage":"approval","approved":approve,"status":r["status"]})
            c.execute("UPDATE runs SET body=? WHERE id=?",(json.dumps(r),rid))
            return r
