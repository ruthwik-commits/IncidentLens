import argparse,json
from .agent import Investigator
from .store import Store

def main():
    p=argparse.ArgumentParser(description="Investigate a synthetic incident and persist the run.")
    p.add_argument("incident",nargs="?",default="INC-001");p.add_argument("--mode",choices=["demo","ollama"],default="demo");p.add_argument("--engine",choices=["native","langgraph"],default="native");a=p.parse_args()
    print(json.dumps(Store().save(Investigator(a.mode,a.engine).investigate(a.incident)),indent=2))
if __name__=="__main__": main()
