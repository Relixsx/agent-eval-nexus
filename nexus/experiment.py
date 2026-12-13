import argparse,json,os,statistics,datetime
from pathlib import Path
from .tasks import TASKS
from .runtime import Runtime,ARCH
from .provider import Provider
from .routing import LearnedRouter

def summary(rows):
    groups={}
    for r in rows: groups.setdefault(r['architecture'],[]).append(r)
    result=[]
    for a,rr in groups.items():
        n=len(rr); p=sum(r['success'] for r in rr)/n; z=1.96; den=1+z*z/n; center=(p+z*z/(2*n))/den; margin=z*((p*(1-p)/n+z*z/(4*n*n))**.5)/den
        costs=[r['estimated_cost_usd'] for r in rr]; tokens=[r['input_tokens']+r['output_tokens'] for r in rr if r['input_tokens'] is not None and r['output_tokens'] is not None]; result.append({'architecture':a,'n':n,'success_rate':p,'wilson_naive_95':[max(0,center-margin),min(1,center+margin)],'median_latency_s':statistics.median(r['latency_s'] for r in rr),'mean_tokens':statistics.mean(tokens) if len(tokens)==n else None,'mean_estimated_usd':statistics.mean(costs) if all(c is not None for c in costs) else None})
    return result

def main():
    p=argparse.ArgumentParser(); p.add_argument('--split',choices=['development','validation','heldout'],default='development'); p.add_argument('--limit',type=int,default=3); p.add_argument('--architectures',nargs='+',choices=ARCH,default=['direct','single','verifier']); p.add_argument('--max-calls',type=int,default=6); p.add_argument('--repeat',type=int,default=1); p.add_argument('--out',default='results/pilot.jsonl'); p.add_argument('--confirm-call-limit',type=int,required=True); p.add_argument('--failure',action='store_true'); p.add_argument('--training-file'); args=p.parse_args()
    tasks=[t for t in TASKS.values() if t.split==args.split][:args.limit]; upper=len(tasks)*len(args.architectures)*args.repeat*args.max_calls
    if not tasks or min(args.repeat,args.max_calls,args.limit)<1 or upper>args.confirm_call_limit: p.error(f'maximum {upper} calls exceeds approved limit or invalid configuration')
    provider=Provider(); router=None
    if args.training_file:
        training=[json.loads(l) for l in Path(args.training_file).read_text().splitlines()]; router=LearnedRouter().fit(training,TASKS)
    path=Path(args.out); path.parent.mkdir(parents=True,exist_ok=True); rows=[]
    with path.open('x') as f:
        for trial in range(args.repeat):
            for t in tasks:
                for a in args.architectures:
                    r=Runtime(provider,t,args.max_calls,45,args.failure).run(a,'learned' if router else 'heuristic',router); r.update(trial=trial,mode='live_provider',utc=datetime.datetime.now(datetime.timezone.utc).isoformat()); f.write(json.dumps(r)+'\n'); f.flush(); rows.append(r)
    print(json.dumps(summary(rows),indent=2))
if __name__=='__main__': main()
