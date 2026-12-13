"""Synthetic, family-grouped benchmark. No external dataset or network access."""
from dataclasses import dataclass, asdict
from collections import Counter
import math
@dataclass(frozen=True)
class Task:
    id: str; category: str; family: str; split: str; difficulty: str; prompt: str; data: dict; tools: tuple; expected: object
    def public(self):
        d=asdict(self); d.pop('expected'); return d

def generate():
    tasks=[]
    for cat in ('math','statistics','retrieval','documents','planning','transform'):
        for f,split in enumerate(('development','development','validation','heldout')):
            for i in range(5):
                n=7+f*11+i*3; k=2+i; family=f'{cat}-{f}'
                if cat=='math':
                    expr=[f'{n}*{k}+3',f'({n}+{k})**2',f'{n}*{n}-{k}*{k}',f'({n}*{k}+{k})/{k}'][f]
                    ans=[n*k+3,(n+k)**2,n*n-k*k,n+1][f]; prompt=f'Calculate {expr}. Return the numerical result.'; data={}; tools=('calculate',)
                elif cat=='statistics':
                    vals=[n,n+k,n+k*2,n+k*5]; op=['sum','mean','max','range'][f]; ans=[sum(vals),sum(vals)/len(vals),max(vals),max(vals)-min(vals)][f]; prompt=f'Compute the {op} of the supplied values.'; data={'values':vals}; tools=('statistic',)
                elif cat=='retrieval':
                    keys=['capacity','voltage','duration','inventory']; key=keys[f]; docs=[{'id':'A','text':f'{key} for unit R is {n}.'},{'id':'B','text':f'{key} for unit S is {n+k}.'},{'id':'C','text':'Maintenance scheduled.'}]; ans=n; prompt=f'Find the {key} of unit R. Return only its numerical value.'; data={'documents':docs}; tools=('retrieve',)
                elif cat=='documents':
                    a,b=n,n+k; docs=[{'id':'A','text':f'Initial stock: {a}.'},{'id':'B','text':f'New delivery: {b}.'},{'id':'C','text':f'Reserved stock: {k}.'}]; ans=[a+b,a+b-k,b-a,2*a+b][f]; prompt=['Return total stock before reservations.','Return available stock after reservations.','Return delivery minus initial stock.','Return twice initial stock plus delivery.'][f]; data={'documents':docs}; tools=('retrieve','calculate')
                elif cat=='planning':
                    jobs=[{'id':'A','duration':n,'value':k+1},{'id':'B','duration':k,'value':n},{'id':'C','duration':n+k,'value':n+k+1}]; budget=[n,k,n+k,n+k-1][f]; ans=max(sum(j['value'] for idx,j in enumerate(jobs) if mask>>idx&1) for mask in range(8) if sum(j['duration'] for idx,j in enumerate(jobs) if mask>>idx&1)<=budget); prompt=f'Maximize total value with each job used at most once, duration budget {budget}. Return the maximum value, not the job list.'; data={'jobs':jobs,'budget':budget}; tools=('plan',)
                else:
                    rows=[{'id':'A','value':n},{'id':'B','value':k},{'id':'C','value':n+k}]; op=['ascending','descending','above','below'][f]; ans=[r['id'] for r in sorted(rows,key=lambda r:r['value'],reverse=f==1)] if f<2 else [r['id'] for r in rows if (r['value']>n if f==2 else r['value']<n)]; prompt=f'Return a JSON array of row IDs: {op} by value' if f<2 else f'Return a JSON array of row IDs in original order with value strictly {op} {n}'; data={'rows':rows,'threshold':n}; tools=('transform',)
                tasks.append(Task(f'{family}-{i}',cat,family,split,'basic' if cat in ('math','statistics','retrieval') else 'multi-step',prompt,data,tools,ans))
    return tasks
TASKS={t.id:t for t in generate()}
def score(task, answer):
    expected=task.expected
    if isinstance(expected,(int,float)):
        return type(answer) in (int,float) and math.isfinite(answer) and math.isclose(expected,answer,rel_tol=1e-8,abs_tol=1e-8)
    return type(answer)==type(expected) and answer==expected
