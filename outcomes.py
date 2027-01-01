"""OUTCOME-001. Derive candidates from observations, never approve a discovered flow."""
import json
import os
import re
import time
from html.parser import HTMLParser
from pathlib import Path
from workflow import fingerprint, regular, token
from controls import signals
from engine import digest

SKIP={'.git','.venv','vendor','node_modules','__pycache__','dist','build','Governance','.agh-private','assets/depth'}
TYPES={'.html','.htm','.tsx','.jsx','.vue','.svelte','.js','.ts','.py','.go','.cs','.java','.rb','.php'}
FIX={
 'blocked':(1,'Check role, prerequisites and pending state. Expose an accessible explanation and recovery. Never remove a permission check.'),
 'dead-link':(1,'Find the canonical destination. Repair the link or restore the missing route and verify return state.'),
 'label':(2,'Resolve the intended action or input name and supply its visible, programmatic label.'),
 'duplicate-id':(2,'Trace repeated component IDs. Make identifiers unique and update label and description bindings.'),
 'limit':(2,'Compare the field against the authoritative limit including units. Reuse one validator and test both boundary values.'),
 'journey':(1,'Reproduce the failing transition under the approved role. Trace the first divergence before changing shared code.'),
 'consistency':(1,'Compare source identities, scope, units and data freshness on both screens before correcting the shared mapping.')
}

class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements=[]
    def handle_starttag(self,tag,attrs):
        self.elements.append((tag,dict(attrs),self.getpos()[0]))

def scan(root):
    for base,dirs,files in os.walk(root):
        folder=Path(base)
        dirs[:]=sorted(d for d in dirs if d not in SKIP and not d.startswith('.') and not (folder/d).is_symlink() and (folder/d).relative_to(root).as_posix() not in SKIP)
        for f in sorted(files):
            p=folder/f
            if f.startswith('.') or p.suffix not in TYPES or p.is_symlink():continue
            path=p.relative_to(root).as_posix()
            try:
                _,size=regular(root,path)
                if size>1000000:raise ValueError()
                yield path,p.read_text(encoding='utf8')
            except (OSError,ValueError):yield path,None

def discover(root):
    result=dict(registered=[],candidates=[],dependencies=[],role_hints=[],requirements=[],skipped=[],approved=False)
    for f,s in scan(root):
        if s is None:
            result['skipped'].append(f)
            continue
        if f.endswith(('.html','.htm')) or Path(f).stem in ('page','index','App','routes','router'):
            result['candidates'].append(dict(source=f,role=None,goal=None,steps=[],state='DRAFT'))
        for line,v in enumerate(s.splitlines(),1):
            if re.search(r'\b(role|permission|authorize|canAccess|isAdmin)\b',v,re.I):
                result['role_hints'].append([f,line])
            for dep in re.findall(r"""(?:from |require\(|import )['"]([./][\w./-]+)['"]""",v):
                result['dependencies'].append([f,dep])
            if re.search(r'\b(route|path)\s*[:=(]|@(?:app|router)\.',v):
                result['candidates'].append(dict(source=f,line=line,state='DRAFT'))
    for p in (root/'README.md',root/'docs',root/'requirements',root/'tests',root/'journeys'):
        if p.exists() and not p.is_symlink():result['requirements'].append(p.name)
    for f in registered(root):
        item=load(root,f)
        result['registered'].append(dict(path=f,goal=item['goal'],targets=item.get('targets',[])))
    return result

def registered(root):
    directory=root/'journeys'
    if directory.is_symlink():raise ValueError('Linked journey catalog')
    return [p.relative_to(root).as_posix() for p in sorted(directory.glob('*.journey.json'))]

def affected(root,files):
    found=[]
    for name in registered(root):
        item=load(root,name)
        targets=item.get('targets')
        if not isinstance(targets,list) or not targets:raise ValueError('Missing regression targets: '+name)
        if set(targets)&set(files) or '*' in targets:found.append(name)
    return found

def audit(root):
    findings=[]
    skipped=[]
    limits={}
    for f,s in scan(root):
        if s is None:skipped.append(f)
        if s is None or not f.endswith(('.html','.htm')):continue
        parser=Markup()
        parser.feed(s)
        ids=set()
        labels={a['for'] for t,a,n in parser.elements if t=='label' and a.get('for')}
        def issue(kind):
            findings.append(dict(code=kind,path=f,line=line,classification='candidate'))
        for tag,a,line in parser.elements:
            if a.get('id'):
                if a['id'] in ids:issue('duplicate-id')
                ids.add(a['id'])
            if ('disabled' in a or a.get('aria-disabled')=='true') and not (a.get('aria-describedby') or a.get('title')):issue('blocked')
            if tag in ('input','textarea','select') and a.get('type') not in ('hidden','submit','button','image','reset') and not (a.get('aria-label') or a.get('aria-labelledby') or a.get('id') in labels):issue('label')
            if tag=='a' and a.get('href','').split('?')[0].endswith(('.html','.htm')):
                dest=a['href'].split('?')[0]
                if not dest.startswith(('/', 'http:', 'https:')):
                    target=(root/f).parent/dest
                    if target.resolve().is_relative_to(root) and not target.is_file():issue('dead-link')
            if a.get('name') and a.get('maxlength'):
                limits.setdefault(a['name'],[]).append((f,line,a['maxlength']))
    for rows in limits.values():
        if len({x[2] for x in rows})>1:
            for f,line,_ in rows:issue('limit')
    return dict(findings=findings,skipped=skipped,coverage='static HTML hints only',clearance=False)

def plan(report):
    groups={}
    for row in report['findings']:
        key=row['code']
        priority,action=FIX[key]
        group=groups.setdefault(key,dict(priority=priority,code=key,locations=[],hypothesis=action,
            steps=['Confirm against approved requirement','Locate common cause and dependents','Check one minimal authorized repair','Re-run affected contracts and a valid counterpart','Preserve regression case']))
        group['locations'].append(row)
    return dict(groups=sorted(groups.values(),key=lambda x:x['priority']),clearance=False)

def source(root,path):
    sha,size=regular(root,path)
    if not size:raise ValueError('Empty source')
    return sha

def load(root,path):
    sha=source(root,path)
    raw=(root/path).read_bytes()
    if digest(raw)!=sha:raise ValueError('Source changed')
    return json.loads(raw)

def is_live(s):
    return s['kind']=='ui' and str(s.get('entry','')).startswith('https://')

def published(root):
    """The commit this folder is on, only if the remote branch is on it too. Reads files, no network."""
    git=root/'.git'
    head=(git/'HEAD').read_text(encoding='utf8').strip()
    if not head.startswith('ref: refs/heads/'):raise ValueError('Live check needs a published branch')
    name=head[16:]
    def commit(ref):
        p=git/ref
        if p.is_file():return p.read_text(encoding='utf8').strip()
        packed=git/'packed-refs'
        for line in packed.read_text(encoding='utf8').splitlines() if packed.is_file() else []:
            if line.endswith(' '+ref):return line.split()[0]
        raise ValueError('Live check needs a published branch')
    here=commit('refs/heads/'+name)
    if here!=commit('refs/remotes/origin/'+name):raise ValueError('Publish before the live check')
    return here

def observe_live(root,s,path,x,report):
    """Compare what the agent saw on the live site with the contract. A declaration, not an attestation."""
    name=(x.get('live') or {}).get(path)
    if not name:raise ValueError('Live observation required')
    if name in x['files'] or name in (path,s['authority']):raise ValueError('Separate live observation required')
    doc=load(root,name)
    if doc.get('entry')!=s['entry']:raise ValueError('Observation of another entry')
    if doc.get('commit')!=published(root):raise ValueError('Observation of another release')
    states=doc.get('states')
    if not isinstance(states,list) or len(states)!=len(s['steps'])+1:raise ValueError('One live state on entry and one after each step required')
    if not isinstance(doc.get('problems'),list):raise ValueError('List the problems seen, or an empty list')
    captures=[v.get('capture') for v in states]
    if len(set(captures))!=len(captures) or set(captures)&{name,path,s['authority'],*x['files']}:raise ValueError('One separate capture per live state required')
    def found(n,reason):
        report['findings'].append(dict(path=path,step=n,reason=reason,classification='observed',code='journey'))
    seen={}
    for n,state in enumerate(states):
        report['proof'][state['capture']]=source(root,state['capture'])
        step=s['steps'][n-1] if n else {}
        want=step['equals'] if n else s['role']
        if state.get('text')!=want:found(n,'unexpected visible result' if n else 'role mismatch')
        if step.get('same_as') and state.get('text')!=seen.get(step['same_as']):found(n,'cross-screen mismatch')
        if 'remember' in step:seen[step['remember']]=state.get('text')
    for reason in doc['problems']:found(None,str(reason))
    report['proof'][name]=source(root,name)

def spec(root,path):
    data=load(root,path)
    if not all(isinstance(data.get(k),str) and data[k].strip() for k in ('goal','id','authority')):
        raise ValueError('Missing goal, identity or requirement source')
    if data['authority']==path:raise ValueError('Circular requirement')
    authority=source(root,data['authority'])
    if data['kind']=='ui':
        if type(data.get('width',1280))!=int or not 280<=data.get('width',1280)<=2400:raise ValueError('Invalid viewport')
        if not data.get('steps') or not data.get('role') or not data.get('role_selector') or not data.get('entry'):
            raise ValueError('Incomplete journey')
        if is_live(data):
            from urllib.parse import urlsplit
            url=urlsplit(data['entry'])
            if not url.hostname or url.username or url.password:raise ValueError('Invalid live entry')
        for step in data['steps']:
            if not step.get('selector') or not step.get('equals'):raise ValueError('Missing visible expected result')
    elif data['kind']=='artifact':
        if 'equals' not in data or not data.get('file'):raise ValueError('Missing artifact comparison')
    else:raise ValueError('Unsupported outcome')
    return data,token([data,authority])

def bind(root,paths):
    if not isinstance(paths,list) or not paths or len(set(paths))!=len(paths):raise ValueError('Unique outcome paths required')
    return {p:spec(root,p)[1] for p in paths}

def requirements(root,contract,files):
    expected=contract.get('outcomes',{})
    impact=set(contract['impact'])|signals(files)
    if contract['intent'] in ('build','fix','release') and impact-{'local-reversible'} and not expected:
        raise ValueError('Required outcome missing before execution')
    if contract['intent'] in ('build','fix','release'):
        for name in affected(root,files):
            if name not in expected:raise ValueError('Missing affected regression: '+name)
    if not expected:return {}
    if not isinstance(expected,dict) or bind(root,list(expected))!=expected:raise ValueError('Outcome baseline drift')
    specs={p:spec(root,p)[0] for p in expected}
    for path,s in specs.items():
        if {path,s['authority']}.intersection(files):raise ValueError('Separate approved requirement from changed targets')
        if s['kind']=='artifact' and s['file'] not in files:raise ValueError('Artifact outside snapshot')
    if impact&{'ui','workflow'} and not any(s['kind']=='ui' for s in specs.values()):raise ValueError('Rendered journey required')
    return specs

def tables(db):
    db.execute('create table if not exists outcomes5(id text primary key, report text, review text)')


def identity(root,x):
    return token([str(root),x['task'],x['contract'],fingerprint(root,x['files'])])

def verify(db,root,x):
    specs=requirements(root,x['contract'],x['files'])
    if not specs:raise ValueError('No outcomes')
    if x['contract'].get('target')!=str(root) or not x['task']:raise ValueError('Wrong target')
    key=identity(root,x)
    tables(db)
    if 'receipts3' in {r[0] for r in db.execute("select name from sqlite_master where type='table'")}:
        task_key=token([str(root),x['task']])
        if db.execute('select 1 from receipts3 where task=? and step=2',(task_key,)).fetchone():
            raise ValueError('Closed run. Use a new regression task.')
    report=dict(findings=[],proof={},reviews=[],clearance=False,limits=x.get('limits',{}),measured={})
    with db:db.execute('delete from outcomes5 where id=?',(key,))
    for path,s in specs.items():
        report['proof'][path]=source(root,path)
        report['proof'][s['authority']]=source(root,s['authority'])
        if s['kind']=='artifact':
            data=load(root,s['file'])
            for name in s.get('keys',[]):data=data[name]
            report['measured'][path]=token(data)
            if token(data)!=token(s['equals']):
                report['findings'].append(dict(code='consistency',path=path,classification='observed'))
        elif is_live(s):observe_live(root,s,path,x,report)
        else:
            from urllib.parse import urlsplit
            parsed=urlsplit(s['entry'])
            if x.get('allow_local_browser')!='http://127.0.0.1:'+str(parsed.port):raise ValueError('Explicit authorized local browser run required')
            from journey_browser import exercise
            exercise(root,s,path,report)
            report['reviews'].append(path)
    if identity(root,x)!=key or requirements(root,x['contract'],x['files'])!=specs:raise ValueError('Changed during run')
    report['run']=token([key,report,time.time_ns()])
    with db:db.execute('insert or replace into outcomes5 values(?,?,null)',(key,json.dumps(report)))
    return report

def review(db,root,x):
    key=identity(root,x)
    row=db.execute('select report from outcomes5 where id=?',(key,)).fetchone()
    if not row:raise ValueError('Run required')
    report=json.loads(row[0])
    if report['findings'] or not report['reviews']:raise ValueError('Not eligible for visual acceptance')
    path=x['review']
    if path in report['proof'] or path in x['files']:raise ValueError('Separate review required')
    doc=load(root,path)
    if (doc.get('run')!=report['run'] or doc.get('approved') is not True or
        not all(isinstance(doc.get(k),str) and doc[k].strip() for k in ('reviewer','observation'))):
        raise ValueError('Current human review required')
    with db:
        if not db.execute('update outcomes5 set review=? where id=? and report=?',(json.dumps({path:source(root,path)}),key,row[0])).rowcount:
            raise ValueError('Run changed')
    return dict(status='REVIEW_RECORDED',identity_attested=False)

def require_result(db,root,x):
    row=db.execute('select report,review from outcomes5 where id=?',(identity(root,x),)).fetchone()
    if not row:raise ValueError('Outcome run missing for current revision')
    report=json.loads(row[0])
    if report['findings']:raise ValueError('Outcome failed')
    if report['reviews'] and not row[1]:raise ValueError('Visual review missing')
    proof={**report['proof'],**json.loads(row[1] or '{}')}
    if any(source(root,p)!=sha for p,sha in proof.items()):raise ValueError('Outcome evidence changed')
    return proof
