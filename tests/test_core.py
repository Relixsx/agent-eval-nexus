from collections import Counter
import pytest
from fastapi.testclient import TestClient
from nexus.tasks import TASKS,score
from nexus.tools import calculate,invoke
from nexus.runtime import Runtime,ARCH
from nexus.provider import Reply,Provider
from nexus.routing import choose,LearnedRouter
from nexus.api import app
class Scripted:
    model='TEST_DOUBLE_NOT_LLM'
    def __init__(self,*replies): self.replies=iter(replies)
    def call(self,*args): return Reply(next(self.replies),10,5)
T=TASKS['math-0-0']
def test_dataset():
    assert len(TASKS)==120; assert len({t.family for t in TASKS.values()})==24
    assert Counter(t.split for t in TASKS.values())=={'development':60,'validation':30,'heldout':30}
    for family in {t.family for t in TASKS.values()}: assert len({t.split for t in TASKS.values() if t.family==family})==1
    assert all('expected' not in t.public() for t in TASKS.values())
@pytest.mark.parametrize('expr',['__import__("os")','2**100','[1]','1/0','2**(-1/2)+1j','10**8**8'])
def test_reject(expr):
    with pytest.raises(Exception): calculate(expr)
def test_tools():
    assert calculate('7*2+3')==17
    with pytest.raises(ValueError): invoke(T,'retrieve',{'query':''})
    with pytest.raises(ValueError): invoke(T,'calculate',{'expression':'1','extra':1})
def test_scoring():
    assert score(T,17) and not score(T,True) and not score(T,'17') and not score(T,float('nan'))
@pytest.mark.parametrize('arch,seq',[
 ('direct',[{'answer':17}]),('single',[{'tool':'calculate','args':{'expression':'7*2+3'}},{'answer':17}]),('planner',[{'plan':['calculate']},{'answer':17}]),('verifier',[{'answer':16},{'answer':17}]),('supervisor',[{'plan':['calculate']},{'answer':17},{'answer':17}]),('collaborative',[{'answer':17},{'answer':16},{'answer':17}]),('adaptive',[{'answer':17}])])
def test_architectures(arch,seq):
    r=Runtime(Scripted(*seq),T).run(arch); assert r['success']; assert r['calls']==len(seq); assert r['model']=='TEST_DOUBLE_NOT_LLM'
def test_recovery():
    act={'tool':'calculate','args':{'expression':'7*2+3'}}; r=Runtime(Scripted(act,act,{'answer':17}),T,failure=True).run('single'); assert r['success'] and r['failure_injected']; assert r['tool_calls']==2

def test_budget():
    r=Runtime(Scripted({'answer':17}),T,max_calls=1).run('verifier'); assert r['status']=='budget_exhausted' and not r['success']
def test_provider_error():
    r=Runtime(Scripted(),T).run('direct'); assert r['status']=='provider_error' and not r['success']
def test_routes():
    assert choose(T)[0]=='single'; assert choose(T,'fixed')[0]=='direct'
    with pytest.raises(ValueError): LearnedRouter().fit([],TASKS)
def test_api(monkeypatch):
    monkeypatch.delenv('NEXUS_ENABLE_LIVE',raising=False); c=TestClient(app); assert c.get('/').status_code==200; assert c.get('/health').json()['live_enabled'] is False; assert c.get('/api/results').json()['runs']==0
    tasks=c.get('/api/tasks').json(); assert len(tasks)==12 and 'expected' not in tasks[0]; assert c.post('/api/run',json={'task_id':tasks[0]['id']}).status_code==503; assert c.post('/api/run',json={'task_id':'bad'}).status_code==404

def test_all_tool_expected():
    for t in TASKS.values():
        f=int(t.family.rsplit('-',1)[-1]);
        if t.category=='math': actual=calculate(t.prompt.split('Calculate ')[1].split('. Return')[0])
        elif t.category=='statistics': actual=invoke(t,'statistic',{'operation':['sum','mean','max','range'][f]})
        elif t.category=='planning': actual=invoke(t,'plan',{})
        elif t.category=='transform': actual=invoke(t,'transform',{'operation':['ascending','descending','above','below'][f]})
        else: continue
        assert score(t,actual)
