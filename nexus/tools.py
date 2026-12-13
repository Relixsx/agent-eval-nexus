import ast, operator, math, itertools, statistics
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Pow:operator.pow}
def calculate(expr):
    if not isinstance(expr,str) or len(expr)>100: raise ValueError('invalid expression')
    tree=ast.parse(expr,mode='eval'); nodes=list(ast.walk(tree))
    if len(nodes)>35: raise ValueError('expression too complex')
    def visit(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float): v=n.value
        elif isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)): v=visit(n.operand)*(-1 if isinstance(n.op,ast.USub) else 1)
        elif isinstance(n,ast.BinOp) and type(n.op) in OPS:
            a,b=visit(n.left),visit(n.right)
            if isinstance(n.op,ast.Pow) and (abs(b)>8 or abs(a)>1e6): raise ValueError('power bound')
            v=OPS[type(n.op)](a,b)
        else: raise ValueError('unsupported expression')
        if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e15: raise ValueError('numeric bound')
        return v
    return visit(tree.body)
SPECS={'calculate':{'expression':'arithmetic string'},'statistic':{'operation':'sum|mean|max|range'},'retrieve':{'query':'substring; empty returns all'},'plan':{},'transform':{'operation':'ascending|descending|above|below'}}
def invoke(task,name,args):
    if name not in task.tools or name not in SPECS or not isinstance(args,dict) or set(args)!=set(SPECS[name]): raise ValueError('tool or arguments not allowed')
    d=task.data
    if name=='calculate': return calculate(args['expression'])
    if name=='statistic':
        v=d['values']; ops={'sum':sum,'mean':statistics.mean,'max':max,'range':lambda x:max(x)-min(x)}; return ops[args['operation']](v)
    if name=='retrieve':
        q=args['query'];
        if not isinstance(q,str) or len(q)>100: raise ValueError('invalid query')
        return [x for x in d['documents'] if q.lower() in x['text'].lower()]
    if name=='plan':
        jobs=d['jobs']; return max(sum(j['value'] for j in subset) for r in range(len(jobs)+1) for subset in itertools.combinations(jobs,r) if sum(j['duration'] for j in subset)<=d['budget'])
    if name=='transform':
        op=args['operation']; rows=d['rows']; t=d['threshold']
        if op in ('ascending','descending'): return [r['id'] for r in sorted(rows,key=lambda r:r['value'],reverse=op=='descending')]
        if op in ('above','below'): return [r['id'] for r in rows if (r['value']>t if op=='above' else r['value']<t)]
        raise ValueError('invalid operation')
