import importlib.util
import pytest
from fastapi.testclient import TestClient
from incidentlens.scenarios import all_incidents, get_incident
from incidentlens.agent import Investigator, policy_check
from incidentlens.providers import Diagnosis, Decision
from incidentlens.tools import read_tool
from incidentlens.store import Store
from incidentlens.api import create_app

@pytest.mark.parametrize('iid',list(all_incidents()))
def test_demo_cases(iid):
    r=Investigator().investigate(iid)
    i=get_incident(iid)
    assert r['diagnosis']['cause']==i.gold
    assert r['supported'] and r['action']==i.action
    assert 2<=r['tool_calls']<=5
    assert len(r['diagnosis']['evidence_ids'])>=2
    assert r['status']=='awaiting_approval'

def test_baselines():
    assert not Investigator().investigate('INC-001','raw')['supported']
    assert Investigator().investigate('INC-001','single')['supported']
    assert Investigator().investigate('INC-001','single')['action'] is None

def test_forged_citation_and_wrong_scope():
    r=Investigator().investigate('INC-001')
    d=Diagnosis(cause=r['diagnosis']['cause'],evidence_ids=['made-up'],rationale='bad')
    assert not policy_check(d,r['evidence'],r['service'])
    d.evidence_ids=[x['id'] for x in r['evidence'] if x['scope']=='other-service']
    assert not policy_check(d,r['evidence'],r['service'])

def test_tool_allowlist():
    with pytest.raises(ValueError): read_tool('INC-004','delete_database')
    with pytest.raises(ValueError): read_tool('INC-999','logs')

def test_no_extra_model_fields():
    with pytest.raises(ValueError): Decision.model_validate({'tool':'logs','execute':'delete_database'})
    with pytest.raises(ValueError): Decision.model_validate({'tool':'shell'})

def test_persistence_and_idempotency(tmp_path):
    s=Store(tmp_path/'runs.db');r=s.save(Investigator().investigate('INC-001'))
    assert Store(tmp_path/'runs.db').get(r['run_id'])==r
    approved=s.decide(r['run_id'],True)
    assert approved['status']=='recovered' and approved['verification']['simulated']
    assert s.decide(r['run_id'],True)==approved
    with pytest.raises(ValueError): s.decide(r['run_id'],False)

def test_rejection(tmp_path):
    s=Store(tmp_path/'runs.db');r=s.save(Investigator().investigate('INC-001'))
    rejected=s.decide(r['run_id'],False)
    assert rejected['status']=='rejected' and 'verification' not in rejected

def test_api(tmp_path,monkeypatch):
    monkeypatch.setenv('INCIDENTLENS_ANALYST_KEY','test-analyst');monkeypatch.setenv('INCIDENTLENS_OPERATOR_KEY','test-operator')
    c=TestClient(create_app(tmp_path/'api.db'));a={'X-API-Key':'test-analyst'};o={'X-API-Key':'test-operator'}
    assert c.get('/').status_code==200
    assert c.get('/incidents').status_code==401
    inc=c.get('/incidents',headers=a).json();assert len(inc)==40 and 'gold' not in inc[0]
    assert c.post('/runs',headers=a,json={'incident_id':'INC-999'}).status_code==400
    r=c.post('/runs',headers=a,json={'incident_id':'INC-004'});assert r.status_code==201
    path='/runs/'+r.json()['run_id']+'/approval'
    assert c.post(path,headers=a,json={'approve':True}).status_code==403
    assert c.post(path,headers=o,json={'approve':'yes'}).status_code==422
    assert c.post(path,headers=o,json={'approve':True}).json()['status']=='recovered'

@pytest.mark.skipif(importlib.util.find_spec('langgraph') is None,reason='optional LangGraph not installed')
def test_langgraph():
    assert Investigator(engine='langgraph').investigate('INC-003')['supported']

def test_conflicting_independent_evidence():
    from incidentlens.scenarios import CATALOG
    r=Investigator().investigate('INC-001')
    _,log,metric,*_=CATALOG['memory_pressure']
    extra=[{'id':'conflict:1','scope':r['service'],'source':'logs','text':log}, {'id':'conflict:2','scope':r['service'],'source':'metrics','text':metric}]
    assert not policy_check(Diagnosis.model_validate(r['diagnosis']),r['evidence']+extra,r['service'])

def test_model_driven_workflow_without_network(monkeypatch):
    """Exercise role transitions with a fake structured model; not an LLM benchmark."""
    from incidentlens.providers import Review
    class FakeModel:
        calls=0;tokens=0
        def ask(self,role,context,schema):
            self.calls+=1
            if schema is Decision:
                return Decision(tool=next((t for t in ['logs','metrics','traces'] if t in context['available']), 'finish'))
            if schema is Diagnosis:
                return Diagnosis(cause='db_pool_exhaustion',evidence_ids=[e['id'] for e in context['evidence'] if e['scope']=='orders' and e['id'].endswith(':primary')],rationale='test diagnosis')
            return Review(supported=True,reason='test review')
    monkeypatch.setattr('incidentlens.agent.Ollama',FakeModel)
    r=Investigator('ollama').investigate('INC-001')
    assert r['supported'] and r['model_calls']==6 and any(t['stage']=='reviewer' for t in r['trace'])

def test_model_cannot_approve_with_forged_evidence(monkeypatch):
    from incidentlens.providers import Review
    class FakeModel:
        calls=0;tokens=0
        def ask(self,role,context,schema):
            self.calls+=1
            if schema is Decision: return Decision(tool='finish')
            if schema is Diagnosis: return Diagnosis(cause='db_pool_exhaustion',evidence_ids=['invented'],rationale='test')
            return Review(supported=True,reason='test')
    monkeypatch.setattr('incidentlens.agent.Ollama',FakeModel)
    r=Investigator('ollama').investigate('INC-001')
    assert r['status']=='needs_review' and r['action'] is None
