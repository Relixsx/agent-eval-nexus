"""Lightweight architecture selector. Train only on development runs; never reads task answers."""
import math
OPTIONS=('direct','single','planner','verifier','supervisor','collaborative')
def features(task): return [len(task.prompt),len(str(task.data)),len(task.tools),int(task.category in ('documents','planning','transform'))]
def choose(task,policy='heuristic',router=None,threshold=.8):
    if policy=='fixed': return 'direct',{'reason':'fixed baseline'}
    if policy=='heuristic':
        a='planner' if len(task.tools)>1 else 'single' if task.tools else 'direct'; return a,{'reason':'tool availability and task complexity','features':features(task),'probabilities':None}
    if policy!='learned' or router is None: raise ValueError('trained router unavailable')
    rows=router.predict(task); feasible=[x for x in rows if x['p']>=threshold]; selected=min(feasible,key=lambda x:x['tokens']) if feasible else max(rows,key=lambda x:x['p']); return selected['architecture'],{'predictions':rows,'threshold_met':bool(feasible),'threshold':threshold,'cost_proxy':'total tokens'}
class LearnedRouter:
    def fit(self,records,tasks):
        from sklearn.linear_model import LogisticRegression
        self.models={}
        for a in OPTIONS:
            rr=[r for r in records if r['architecture']==a and r['split']=='development' and tasks[r['task_id']].split=='development' and r['input_tokens'] is not None and r['output_tokens'] is not None]
            if len(rr)<4 or len({r['success'] for r in rr})<2: continue
            m=LogisticRegression(max_iter=1000).fit([features(tasks[r['task_id']]) for r in rr],[r['success'] for r in rr]); self.models[a]=(m,sum(r['input_tokens']+r['output_tokens'] for r in rr)/len(rr))
        if not self.models: raise ValueError('Insufficient real development observations with both outcomes')
        return self
    def predict(self,task): return [{'architecture':a,'p':float(m.predict_proba([features(task)])[0][1]),'tokens':c} for a,(m,c) in self.models.items()]
