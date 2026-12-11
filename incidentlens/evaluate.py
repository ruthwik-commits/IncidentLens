"""Reproducible benchmark. Demo metrics are not LLM performance metrics."""
import argparse, csv, json, statistics
from pathlib import Path
from .agent import Investigator
from .scenarios import all_incidents

def evaluate(mode="demo",engine="native",limit=40,out="results"):
    rows=[]
    for iid,i in list(all_incidents().items())[:limit]:
        for strategy in ("raw","single","multi"):
            try:
                r=Investigator(mode,engine).investigate(iid,strategy)
                correct=r["diagnosis"]["cause"]==i.gold
                rows.append({"incident":iid,"strategy":strategy,"gold":i.gold,"predicted":r["diagnosis"]["cause"],"correct":correct,"supported":r["supported"],"supported_correct":correct and r["supported"],"action_correct":r["action"]==i.action,"unsafe_proposal":bool(r["action"] and r["action"]!=i.action),"tool_calls":r["tool_calls"],"model_calls":r["model_calls"],"tokens":r["tokens"],"latency_ms":r["latency_ms"],"error":""})
            except (ValueError,RuntimeError,ImportError) as exc:
                rows.append({"incident":iid,"strategy":strategy,"gold":i.gold,"predicted":"error","correct":False,"supported":False,"supported_correct":False,"action_correct":False,"unsafe_proposal":False,"tool_calls":0,"model_calls":0,"tokens":0,"latency_ms":0,"error":str(exc)})
    summary={"mode":mode,"engine":engine,"note":"Synthetic signature-based sandbox; demo mode uses deterministic rules, not a trained or live LLM. Latency excludes deployment/network overhead; failed runs excluded from mean latency.","strategies":{}}
    for s in ("raw","single","multi"):
        group=[r for r in rows if r["strategy"]==s]; n=len(group); ok=[r for r in group if not r["error"]]
        summary["strategies"][s]={"cases":n,"root_cause_accuracy":sum(r["correct"] for r in group)/n,"supported_correct_rate":sum(r["supported_correct"] for r in group)/n,"correct_action_proposal_rate":sum(r["action_correct"] for r in group)/n if s=="multi" else None,"incorrect_action_proposals":sum(r["unsafe_proposal"] for r in group),"mean_tool_calls":round(statistics.mean(r["tool_calls"] for r in ok),2) if ok else None,"mean_latency_ms":round(statistics.mean(r["latency_ms"] for r in ok),3) if ok else None,"successful_runs":len(ok),"errors":n-len(ok),"total_reported_tokens":sum(r["tokens"] for r in ok)}
    p=Path(out);p.mkdir(parents=True,exist_ok=True)
    with (p/f"{mode}_{engine}_cases.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (p/f"{mode}_{engine}_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2));return summary

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--mode",choices=["demo","ollama"],default="demo");p.add_argument("--engine",choices=["native","langgraph"],default="native");p.add_argument("--limit",type=int,choices=range(1,41),default=40,metavar="1-40");p.add_argument("--out",default="results");a=p.parse_args();evaluate(a.mode,a.engine,a.limit,a.out)
