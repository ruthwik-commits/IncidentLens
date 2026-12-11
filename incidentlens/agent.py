"""Bounded adaptive investigation, independent review, deterministic policy gate."""
from time import perf_counter
from typing import TypedDict
from .scenarios import CATALOG, TOOLS, get_incident
from .tools import read_tool
from .providers import Ollama, Decision, Diagnosis, Review


def matches(evidence, service):
    found = {}
    for cause, (_, log, metric, trace, _, _) in CATALOG.items():
        signatures = dict(zip(("logs", "metrics", "traces"), (log, metric, trace)))
        found[cause] = [e["id"] for e in evidence if e["scope"] == service and e["source"] in signatures and e["text"] == signatures[e["source"]]]
    return found


def rule_diagnose(evidence, service):
    found = matches(evidence, service)
    ranked = sorted(found, key=lambda c: len(found[c]), reverse=True)
    c = ranked[0]
    if not found[c] or len(found[c]) == len(found[ranked[1]]):
        return Diagnosis(cause="unknown", evidence_ids=[], rationale="Insufficient or conflicting observations")
    return Diagnosis(cause=c, evidence_ids=found[c], rationale="Matched independent telemetry signatures against the diagnostic catalog.")


def policy_check(diagnosis, evidence, service):
    """Conservative sandbox policy: two independent matching signals, no invented citations."""
    ids = set(diagnosis.evidence_ids)
    actual = {e["id"]: e for e in evidence}
    if not ids or not ids <= actual.keys():
        return False
    if diagnosis.cause not in CATALOG:
        return False
    found = matches(evidence, service)
    # A competing supported hypothesis requires human review, not automatic recovery.
    if any(c != diagnosis.cause and len(v) >= 2 for c, v in found.items()):
        return False
    if not ids <= set(found[diagnosis.cause]):
        return False
    return len({actual[i]["source"] for i in ids}) >= 2

class State(TypedDict):
    incident_id: str
    service: str
    alert: str
    evidence: list[dict]
    used: list[str]
    trace: list[dict]
    next_tool: str

class Investigator:
    def __init__(self, mode="demo", engine="native"):
        if mode not in ("demo", "ollama") or engine not in ("native", "langgraph"):
            raise ValueError("invalid mode or engine")
        self.model = Ollama() if mode == "ollama" else None
        self.mode, self.engine = mode, engine

    def plan(self, s: State):
        available = [t for t in TOOLS if t not in s["used"]]
        if not available:
            choice = "finish"
        elif self.model:
            d = self.model.ask("planner: select one unused diagnostic tool or finish when evidence is sufficient", {"alert":s["alert"],"service":s["service"],"available":available,"evidence":s["evidence"]}, Decision)
            choice = d.tool
            if choice not in available + ["finish"]:
                raise ValueError("planner selected unavailable tool")
            # Enforce collection before review; model cannot bypass safety.
            if choice == "finish" and len(s["used"]) < 2:
                choice = available[0]
        else:
            d = rule_diagnose(s["evidence"], s["service"])
            enough = policy_check(d, s["evidence"], s["service"])
            if enough and "runbooks" not in s["used"]:
                choice = "runbooks"
            elif enough:
                choice = "finish"
            else:
                choice = available[0]
        return {**s, "next_tool":choice, "trace":s["trace"]+[{"stage":"planner","decision":choice}]}

    def observe(self, s: State):
        t = s["next_tool"]
        query = " ".join(e["text"] for e in s["evidence"] if e["scope"] == s["service"])
        started = perf_counter()
        rows = read_tool(s["incident_id"], t, query)
        return {**s,"used":s["used"]+[t],"evidence":s["evidence"]+rows,"trace":s["trace"]+[{"stage":"tool","tool":t,"count":len(rows),"duration_ms":round((perf_counter()-started)*1000,3)}]}

    def collect(self, s: State, strategy):
        if strategy == "raw":
            return self.observe({**s,"next_tool":"logs"})
        if strategy == "single":
            # A bounded single analyst with a fixed three-source collection plan.
            for t in ("logs", "metrics", "traces"):
                s = self.observe({**s,"next_tool":t})
            return s
        if self.engine == "langgraph":
            from langgraph.graph import StateGraph, START, END
            g = StateGraph(State)
            g.add_node("plan", self.plan); g.add_node("observe", self.observe)
            g.add_edge(START,"plan"); g.add_conditional_edges("plan", lambda x: "done" if x["next_tool"] == "finish" else "read", {"done":END,"read":"observe"}); g.add_edge("observe","plan")
            return g.compile().invoke(s, config={"recursion_limit":20})
        for _ in range(len(TOOLS)+1):
            s = self.plan(s)
            if s["next_tool"] == "finish":
                return s
            s = self.observe(s)
        raise RuntimeError("planner exhausted budget")

    def investigate(self, iid: str, strategy="multi"):
        if strategy not in ("raw","single","multi"):
            raise ValueError("invalid strategy")
        started=perf_counter(); incident=get_incident(iid)
        s: State = {"incident_id":iid,"service":incident.service,"alert":incident.alert,"evidence":[],"used":[],"trace":[],"next_tool":""}
        s = self.collect(s,strategy)
        context = {"service":s["service"],"alert":s["alert"],"evidence":s["evidence"]}
        d = self.model.ask("analyst: identify root cause and cite exact observation IDs", context, Diagnosis) if self.model else rule_diagnose(s["evidence"],s["service"])
        trace=s["trace"]+[{"stage":"analyst","cause":d.cause}]
        supported=policy_check(d,s["evidence"],s["service"])
        if strategy == "multi" and self.model:
            review=self.model.ask("reviewer: independently challenge the diagnosis; require two matching independent telemetry sources", {**context,"diagnosis":d.model_dump()}, Review)
            supported = supported and review.supported
            trace.append({"stage":"reviewer","supported":review.supported,"reason":review.reason})
        trace.append({"stage":"policy","supported":supported})
        # Only the multi-role workflow can propose a simulated action. Never accept an action from model text.
        action = CATALOG[d.cause][-1] if supported and strategy=="multi" else None
        return {"incident_id":iid,"service":s["service"],"alert":s["alert"],"mode":self.mode,"engine":self.engine,"strategy":strategy,"diagnosis":d.model_dump(),"supported":supported,"action":action,"status":"awaiting_approval" if action else "diagnosed" if supported else "needs_review","evidence":s["evidence"],"trace":trace,"tool_calls":len(s["used"]),"model_calls":self.model.calls if self.model else 0,"tokens":self.model.tokens if self.model else 0,"latency_ms":round((perf_counter()-started)*1000,3)}
