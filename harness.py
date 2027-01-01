"""Local policy helper. No network, config elevation, subprocesses or model calls."""
import argparse, json, os, re, sqlite3, sys
from pathlib import Path
if __name__ == "__main__": sys.path.insert(0, str(Path(__file__).resolve().parent))
from controls import guard, activate, lease, remember, compare, judgment
import knowledge
from engine import BASE, CHECKS, PIN, policy, review, digest, stalled, decide
EVENTS={'codex':('PreToolUse','PostToolUse'),'claude':('PreToolUse','PostToolUse'),
        'gemini':('BeforeTool','AfterTool'),'copilot':('preToolUse','postToolUse')}
def response(host,reason):
    if not reason:return {}
    if host=='gemini':return {'decision':'deny','reason':reason}
    if host=='copilot':return {'permissionDecision':'deny','permissionDecisionReason':reason}
    return {'hookSpecificOutput':{'hookEventName':'PreToolUse','permissionDecision':'deny','permissionDecisionReason':reason}}

def db(root):
    # Never put execution traces in source control.
    folder=Path.home()/'.agent-governance-v1'/digest(str(root).encode())[:24]
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    c=sqlite3.connect(folder/'events.sqlite',timeout=2)
    c.execute('create table if not exists events (id integer primary key, ts text default CURRENT_TIMESTAMP, host text, session text, phase text, tool text, outcome text)')
    return c

def hook(root,host,phase,payload,deny,protected=()):
    if not isinstance(payload,dict): raise ValueError('invalid payload')
    name=payload.get('tool_name') or payload.get('toolName')
    if not isinstance(name,str) or not name: raise ValueError('missing tool')
    session=payload.get('session_id') or payload.get('sessionId') or ''
    event=payload.get('hook_event_name')
    if event and event.lower()!=EVENTS[host][phase=='after'].lower(): raise ValueError('event mismatch')
    reason=None
    if phase=='before' and name in deny:
        reason='Blocked by the configured project tool restriction.'
    label=name if re.fullmatch(r'[A-Za-z0-9_.:-]{1,120}',name) else '[other]'
    try:
        c=db(root)
        if name in protected and not reason:
            reason=guard(c,root,host,session,phase,payload)
        with c:
            c.execute('insert into events(host,session,phase,tool,outcome) values(?,?,?,?,?)',
                (host,digest(str(session).encode())[:16],phase,label,('denial_sent' if phase=='before' else 'unresolved') if reason else 'observed'))
            c.execute('delete from events where id <= (select max(id)-2000 from events)')
        c.close()
    except (OSError,sqlite3.Error):
        if name in protected and phase=='before':reason='Guard unavailable'
        print('Governance: event storage unavailable',file=sys.stderr)
    return response(host,reason) if phase=='before' else {}

from workflow import fingerprint, route, checkpoint, catalog, regular

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',default=str(BASE.parent))
    sub=p.add_subparsers(dest='cmd',required=True)
    h=sub.add_parser('hook')
    h.add_argument('host',choices=EVENTS)
    h.add_argument('phase',choices=['before','after'])
    h.add_argument('--proposal-only',action='store_true')
    h.add_argument('--deny',action='append',default=[])
    sub.add_parser('doctor')
    for op in ('discover','audit','affected','bind','repair-plan','review-outcome'):
        sub.add_parser(op)
    sub.add_parser('verify-outcome').add_argument('--local-origin')
    for op in ('statement','attest','context','budget','memory','reconcile'):sub.add_parser(op)
    h.add_argument('--guard',action='append',default=[])
    routing=sub.add_parser('route')
    routing.add_argument('--focus',type=int)
    routing.add_argument('--phase',choices=['A','B','CLOSE'])
    for name in ('step','compare','ux','activate','release-writer'):sub.add_parser(name)
    sub.add_parser('reference').add_argument('path')
    sub.add_parser('catalog')
    sub.add_parser('proof').add_argument('source')
    sub.add_parser('status')
    sub.add_parser('decide')
    for command in ['fingerprint','gate']:
        s=sub.add_parser(command)
        if command=='gate':
            s.add_argument('--record',required=True)
            s.add_argument('--evidence',required=True)
            s.add_argument('--phase',choices=['A','B','CLOSE'],default='CLOSE')
        s.add_argument('files',nargs='+')
    args=p.parse_args()
    if args.cmd=='hook' and args.proposal_only and args.phase=='before':
        # No payload, event spelling, writable config or project DB can opt a tool in.
        print(json.dumps(response(args.host,'Proposal-only session. Return the proposed change to the trusted host.')))
        return 0
    root=Path(args.root).resolve(strict=True)
    if BASE.name=='Governance' or (BASE/'binding.json').exists():
        binding=json.loads((BASE/'binding.json').read_text(encoding='utf8'))
        if digest(str(root).encode())!=binding['root'] or BASE.parent!=root:
            raise ValueError('Installed target mismatch')
        if args.cmd!='status':
            for name,expected in binding['files'].items():
                if name.startswith('assets/depth/') and args.cmd!='doctor':continue
                if regular(BASE,name)[0]!=expected:raise ValueError('Installed component drift: '+name)
    if args.cmd=='hook':
        try:
            answer=hook(root,args.host,args.phase,json.load(sys.stdin),args.deny,args.guard)
        except (ValueError,TypeError,AttributeError,KeyError,OSError):
            answer=response(args.host,'Invalid event for restricted tools.') if (args.deny or args.guard) and args.phase=='before' else {}
            print('Governance: invalid event',file=sys.stderr)
        if answer: print(json.dumps(answer))
        return 0
    policy(BASE/'assets/POLICY.md')
    if args.cmd in ('discover','audit','affected','bind','repair-plan','verify-outcome','review-outcome'):
        import outcomes
        if args.cmd=='discover':result=outcomes.discover(root)
        elif args.cmd=='audit':result=outcomes.audit(root)
        elif args.cmd=='repair-plan':result=outcomes.plan(json.load(sys.stdin))
        elif args.cmd=='affected':result={'outcomes':outcomes.bind(root,outcomes.affected(root,json.load(sys.stdin)))}
        elif args.cmd=='bind':result=outcomes.bind(root,json.load(sys.stdin))
        else:
            data=json.load(sys.stdin)
            c=db(root)
            try:
                if args.cmd=='review-outcome':result=outcomes.review(c,root,data)
                else:
                    data['allow_local_browser']=args.local_origin
                    result=outcomes.verify(c,root,data)
            finally:c.close()
        print(json.dumps(result))
        return 2 if result.get('findings') or result.get('reviews') or result.get('skipped') else 0
    if args.cmd in ('statement','attest','context','budget','memory','reconcile'):
        import operations,attestation
        from controls import reconcile
        x=json.load(sys.stdin)
        conn=db(root)
        try:
            if args.cmd=='budget':out=operations.budget(conn,x)
            else:
                fn={'statement':attestation.statement,'attest':attestation.verify,'context':operations.context,
                    'memory':operations.notes,'reconcile':reconcile}[args.cmd]
                out=fn(conn,root,x)
        finally:conn.close()
        print(json.dumps(out))
        return 2 if isinstance(out,dict) and (out.get('status')=='HOLD' or out.get('plan',{}).get('restrictions')) else 0
    if args.cmd=='reference':
        print(json.dumps({'untrusted_reference_only':knowledge.read(args.path,knowledge.index())}))
        return 0
    if args.cmd in ('step','compare','ux','activate','release-writer'):
        x=json.load(sys.stdin)
        if args.cmd=='ux':result=judgment(x)
        elif args.cmd=='compare':result=compare(x)
        else:
            c=db(root)
            try:
                if args.cmd=='step':result=remember(c,x)
                elif args.cmd=='activate':result=activate(c,root,x)
                else:result=lease(c,x['task'],x['session'],'release')
            finally:c.close()
        print(json.dumps(dict(result=result,clearance=False)))
        return 2 if result in ('HOLD','RECONCILE') or isinstance(result,dict) and not result['matches'] else 0
    if args.cmd=='route':
        contract=json.load(sys.stdin)
        result=route(contract)
        if result['mode'] in ('scoped-change','record-only') and contract.get('target')!=str(root):
            result['restrictions'].append('Primary target mismatch')
            result['mode']='read-only'
        if args.focus is not None and not args.phase:raise ValueError('Focus requires a phase')
        if args.phase:
            result['selected']=knowledge.packet(result,args.phase,args.focus)
        print(json.dumps(result))
        return 2 if result['restrictions'] else 0
    if args.cmd=='catalog':
        print(json.dumps(catalog()))
        return 0
    if args.cmd=='proof':
        sha,size=regular(root,args.source)
        if not size:raise ValueError('Empty observation')
        print(json.dumps(dict(source=args.source,sha256=sha)))
        return 0
    if args.cmd=='doctor':
        cfg=json.loads((BASE/'assets/reference.json').read_text(encoding='utf-8'))
        if cfg['sha256_lf']!=PIN or tuple(cfg['check_ids'])!=CHECKS:raise ValueError('manifest mismatch')
        print(json.dumps({'policy_file':'v22 verified','checks':18,'procedures':len(catalog()),'runtime_loading':'unverified','host_enforcement':'unverified'}))
    elif args.cmd=='decide':
        facts=json.load(sys.stdin)
        if isinstance(facts,dict) and isinstance(facts.get('states'),list) and stalled(facts['states']):
            facts['cycle']=True
        outcome,reason=decide(facts)
        print(json.dumps(dict(decision=outcome,reason=reason)))
        return 0 if outcome=='CONTINUE' else 2
    elif args.cmd=='status':
        c=db(root)
        print(json.dumps(c.execute('select host,phase,outcome,count(*) from events group by host,phase,outcome').fetchall()))
        c.close()
    else:
        if args.cmd=='fingerprint': print(fingerprint(root,args.files))
        else:
            read=lambda path:json.loads(Path(path).read_text(encoding='utf-8'))
            c=db(root)
            try:
                problems=checkpoint(c,root,args.files,read(args.record),read(args.evidence),args.phase,
                    [Path(x).resolve() for x in (args.record,args.evidence)])
            finally:c.close()
            print(json.dumps({'gate':'HOLD' if problems else 'INTEGRITY_ONLY','clearance':False,'phase':args.phase,'issues':problems}))
            if problems:return 2
    return 0
if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError,TypeError,AttributeError,KeyError,sqlite3.Error) as e:
        if len(sys.argv)>3 and sys.argv[1]=='hook' and sys.argv[3]=='before' and ('--guard' in sys.argv or '--deny' in sys.argv):
            print(json.dumps(response(sys.argv[2],'Governance unavailable')))
            sys.exit(0)
        print('Governance unavailable:',str(e),file=sys.stderr)
        sys.exit(3)
