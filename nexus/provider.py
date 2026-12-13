import os,json,httpx
from dataclasses import dataclass
@dataclass
class Reply:
    body:dict; input_tokens:int|None; output_tokens:int|None
class Provider:
    """Real OpenAI-compatible HTTP adapter; no fallback or fabricated results."""
    def __init__(self):
        self.base=os.environ.get('NEXUS_BASE_URL','').rstrip('/'); self.key=os.environ.get('NEXUS_API_KEY',''); self.model=os.environ.get('NEXUS_MODEL',''); self.json_mode=os.getenv('NEXUS_JSON_MODE','1')=='1'
        if not self.base or not self.model: raise RuntimeError('Live inference is not configured')
        if not self.base.startswith(('https://','http://localhost:','http://127.0.0.1:')): raise RuntimeError('Use HTTPS or loopback')
    def call(self,system,payload,max_tokens,timeout):
        body={'model':self.model,'messages':[{'role':'system','content':system},{'role':'user','content':json.dumps(payload,ensure_ascii=True)}],'temperature':0,'max_tokens':max_tokens}
        if self.json_mode: body['response_format']={'type':'json_object'}
        with httpx.Client(timeout=timeout,follow_redirects=False,trust_env=False) as client:
            response=client.post(self.base+'/chat/completions',json=body,headers={'Authorization':'Bearer '+self.key} if self.key else {})
            response.raise_for_status(); d=response.json()
        usage=d.get('usage') or {}; content=d['choices'][0]['message']['content']
        try: parsed=json.loads(content)
        except (TypeError,ValueError): parsed={}
        return Reply(parsed if isinstance(parsed,dict) else {},usage.get('prompt_tokens'),usage.get('completion_tokens'))
