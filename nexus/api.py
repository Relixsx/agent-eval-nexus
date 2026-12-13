import os,time,threading,collections,json
from pathlib import Path
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import FileResponse,JSONResponse
from pydantic import BaseModel,Field
from typing import Literal
from .tasks import TASKS
from .provider import Provider
from .runtime import Runtime
from .experiment import summary
ROOT=Path(__file__).resolve().parents[1]
app=FastAPI(title='AgentEval Nexus',version='0.1.0',docs_url=None,redoc_url=None)
lock=threading.Lock(); slots=threading.BoundedSemaphore(1); requests=collections.deque(); per_ip={}
PUBLIC_IDS={t.id for t in TASKS.values() if t.split=='development' and t.id.endswith('-0')}
class RunRequest(BaseModel):
    task_id:str=Field(max_length=70)
    architecture:Literal['direct','single','planner','verifier','supervisor','collaborative','adaptive']='adaptive'
    max_calls:int=Field(default=5,ge=1,le=8)
    failure:bool=False
@app.middleware('http')
async def headers(request,call_next):
    if request.method=='POST':
        try: size=int(request.headers.get('content-length','0'))
        except ValueError: return JSONResponse({'detail':'Invalid content length'},400)
        if size>4096 or size<=0: return JSONResponse({'detail':'Request size not allowed'},413)
    response=await call_next(request); response.headers['X-Content-Type-Options']='nosniff'; response.headers['X-Frame-Options']='DENY'; response.headers['Referrer-Policy']='no-referrer'; response.headers['Cache-Control']='no-store'; response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'"; return response
@app.get('/')
def home(): return FileResponse(ROOT/'web/index.html')
@app.get('/app.js')
def js(): return FileResponse(ROOT/'web/app.js',media_type='application/javascript')
@app.get('/style.css')
def css(): return FileResponse(ROOT/'web/style.css',media_type='text/css')
@app.get('/health')
def health(): return {'ok':True,'live_enabled':os.getenv('NEXUS_ENABLE_LIVE')=='1' and bool(os.getenv('NEXUS_MODEL') and os.getenv('NEXUS_BASE_URL')),'model':os.getenv('NEXUS_MODEL') or None,'provider_verified':False}
@app.get('/api/tasks')
def tasks(): return [TASKS[k].public() for k in sorted(PUBLIC_IDS)]
@app.get('/api/results')
def results():
    path=ROOT/'results/published.jsonl'
    rows=[json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []
    rows=[r for r in rows if r.get('mode')=='live_provider']; return {'runs':len(rows),'summary':summary(rows),'note':'Historical measured runs only; no results means no experiment has been published.'}
@app.post('/api/run')
def run(body:RunRequest,request:Request):
    if body.task_id not in PUBLIC_IDS: raise HTTPException(404,'Task not available in public demo')
    if not health()['live_enabled']: raise HTTPException(503,'Live inference is disabled or not configured. No simulated result will be returned.')
    # Single process only. Quotas reset on restart; provider-side cap is required for public use.
    ip=request.client.host if request.client else 'unknown'; now=time.monotonic()
    if not slots.acquire(False): raise HTTPException(429,'Execution slot busy')
    try:
        with lock:
            while requests and now-requests[0]>86400: requests.popleft()
            for k in list(per_ip):
                if now-per_ip[k][-1]>3600: del per_ip[k]
            times=per_ip.setdefault(ip,collections.deque());
            while times and now-times[0]>3600: times.popleft()
            if len(requests)>=int(os.getenv('NEXUS_DAILY_RUNS','10')) or len(times)>=3: raise HTTPException(429,'Demo quota exhausted')
            times.append(now); requests.append(now)
        try: provider=Provider()
        except RuntimeError: raise HTTPException(503,'Provider configuration incomplete')
        return Runtime(provider,TASKS[body.task_id],body.max_calls,35,body.failure).run(body.architecture)
    finally: slots.release()
