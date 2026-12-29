"""Project-local accounting, source-bound recollection and reviewed regression rules."""
import time,json,re
from workflow import token,regular,route
from controls import branch,judgment,compare
from engine import PIN
import knowledge

def positive(n,zero=False):
    if type(n)!=int or n<int(not zero) or n>10**12:raise ValueError('Integer out of range')
    return n

def ident(v):
    if not isinstance(v,str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{1,100}',v):raise ValueError('Invalid ID')
    return v

def budget(db,x):
    db.execute('create table if not exists budgets4(id text primary key, config text)')
    db.execute('create table if not exists calls4(id text, request text, inp integer,outp integer,state text,primary key(id,request))')
    k=ident(x['budget'])
    op=x['op']
    with db:
        db.execute('begin immediate')
        if op=='open':
            opts={n:positive(x[n],n.endswith('rate')) for n in ('tokens','micro_usd','input_rate','output_rate','deadline')}
            opts['model']=ident(x['model'])
            spec=json.dumps(opts,sort_keys=True)
            db.execute('insert or ignore into budgets4 values(?,?)',(k,spec))
        row=db.execute('select config from budgets4 where id=?',(k,)).fetchone()
        if not row or (op=='open' and row[0]!=spec):raise ValueError('Unknown or changed budget')
        cfg=json.loads(row[0])
        def usage():
            a,b,n=db.execute("select coalesce(sum(inp),0),coalesce(sum(outp),0),count(case when state='pending' then 1 end) from calls4 where id=?",(k,)).fetchone()
            cost=(a*cfg['input_rate']+b*cfg['output_rate']+999999)//1000000
            return dict(tokens=a+b,micro_usd=cost,pending=n,over=a+b>cfg['tokens'] or cost>cfg['micro_usd'])
        if op in ('reserve','settle'):
            req=ident(x['request'])
            if x['model']!=cfg['model']:raise ValueError('Model mismatch')
            a,b=positive(x['input'],True),positive(x['output'],True)
            if op=='reserve':
                if not a+b or time.time()>=cfg['deadline']:raise ValueError('Empty or expired reservation')
                if db.execute('select 1 from calls4 where id=? and request=?',(k,req)).fetchone():raise ValueError('Duplicate request')
                db.execute("insert into calls4 values(?,?,?,?,'pending')",(k,req,a,b))
                if usage()['over']:raise ValueError('Budget exceeded')
            else:
                if not db.execute("update calls4 set inp=?,outp=?,state='settled' where id=? and request=? and state='pending'",(a,b,k,req)).rowcount:raise ValueError('No pending reservation')
        elif op not in ('open','status'):raise ValueError('Unknown budget operation')
        result=usage()
        return dict(status='HOLD' if result['over'] else op.upper(),**result)

def clean(s):
    if not isinstance(s,str) or not s.strip() or len(s)>500 or re.search(r'(?i)password|bearer |private key|api[_-]?key|gh[pousr]_|github_pat_|sk-[a-z0-9]{8}',s):
        raise ValueError('Use a short non-sensitive note')
    return s.strip()

def classify(kind,x):
    if kind=='ux':return judgment(x)
    if kind=='members':return 'MATCH' if compare(x)['matches'] else 'DIFFER'
    raise ValueError('Unsupported rule type')

def notes(db,root,x):
    db.execute('create table if not exists memory4(id text, version integer, value text, primary key(id,version))')
    op=x['op']
    with db:
        db.execute('begin immediate')
        if op=='list':
            rows=db.execute('select value from memory4 join (select id,max(version) version from memory4 group by id) using(id,version) order by id')
            values=[]
            for (raw,) in rows:
                obj=json.loads(raw)
                try:valid=obj['hash']==regular(root,obj['source'])[0]
                except (OSError,ValueError):valid=False
                if valid and obj['until']>time.time() and obj['scope']==token([str(root),branch(root),PIN]) and obj['state']=='active':
                    values.append(obj)
            return values
        name=ident(x['id'])
        row=db.execute('select version,value from memory4 where id=? order by version desc limit 1',(name,)).fetchone()
        if op=='forget':
            db.execute('delete from memory4 where id=?',(name,))
            return {'status':'REMOVED'}
        if op in ('save','propose'):
            if row and x.get('replaces')!=row[0]:raise ValueError('Review current version first')
            src=x['source']
            h,size=regular(root,src)
            if not size:raise ValueError('Empty source')
            tags=x['tags']
            if not isinstance(tags,list) or not tags:raise ValueError('Missing relevance tags')
            obj=dict(id=name,note=clean(x['note']),tags=[ident(t) for t in tags],source=src,hash=h,
                     scope=token([str(root),branch(root),PIN]),until=int(time.time())+min(positive(x['days']),365)*86400,
                     state='active' if op=='save' else 'candidate',kind='note' if op=='save' else x['kind'])
            if op=='propose':
                if obj['kind'] not in ('ux','members'):raise ValueError('Unknown kind')
                obj['bad']=x['bad']
                obj['good']=x['good']
                obj['reject']=x['reject']
                obj['accept']=x['accept']
                if len(json.dumps(obj))>5000:raise ValueError('Use minimal synthetic cases')
        elif op in ('promote','disable'):
            if not row or x.get('version')!=row[0]:raise ValueError('Stale candidate')
            obj=json.loads(row[1])
            if op=='promote':
                kind=obj['kind']
                if obj['state']!='candidate' or regular(root,obj['source'])[0]!=obj['hash']:raise ValueError('Stale candidate')
                if (classify(kind,obj['bad'])!=obj['reject'] or classify(kind,obj['good'])!=obj['accept']
                    or obj['reject'] not in ('DIFFER','HOLD','RECONCILE','APPROVE_OR_EDIT','CONFIRM_FACT')
                    or obj['accept'] not in ('MATCH','AUTOMATE','REMOVE')):raise ValueError('Regression pair failed')
                obj['state']='active'
            else:obj['state']='disabled'
        else:raise ValueError('Unknown memory operation')
        obj['version']=row[0]+1 if row else 1
        db.execute('insert into memory4 values(?,?,?)',(name,obj['version'],json.dumps(obj)))
        return dict(id=name,version=obj['version'],status=obj['state'])

def context(db,root,x):
    c=x['contract']
    phase=x['phase']
    if phase not in ('A','B','CLOSE'):raise ValueError('Unknown phase')
    plan=route(c)
    if plan['mode']=='scoped-change' and c.get('target')!=str(root):
        plan['restrictions'].append('Target mismatch')
        plan['mode']='read-only'
    tags=set(c['impact']+[c['intent']])
    items=notes(db,root,dict(op='list'))
    available=positive(x.get('bytes',2048),True)
    records=[]
    deferred=[]
    rules=[]
    def add(k,obj):
        nonlocal available
        size=len(json.dumps(obj).encode())
        if size>available:deferred.append(k)
        else:
            available-=size
            records.append(obj)
    for item in items:
        if not tags.intersection(item['tags']):continue
        if item['kind']!='note':
            kind=item['kind']
            if kind not in x.get('observations',{}):
                rules.append([item['id'],'NEEDS_OBSERVATION'])
            else:
                actual=classify(kind,x['observations'][kind])
                rules.append([item['id'],actual])
                if actual==item['reject']:plan['restrictions'].append('Review recurrence '+item['id'])
    if any(v=='NEEDS_OBSERVATION' for _,v in rules) and phase=='CLOSE':plan['restrictions'].append('Missing regression observation')
    if plan['restrictions']:plan['mode']='read-only'
    for d in knowledge.packet(plan,phase,x.get('focus')):add(d['id'],d)
    for item in items:
        if tags.intersection(item['tags']):add(item['id'],{k:item[k] for k in ('id','note','version')})
    return dict(plan=plan,checks=rules,untrusted_context=records,deferred=deferred,clearance=False)
