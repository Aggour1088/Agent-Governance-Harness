"""REALITY-001: compare observable facts with a trusted plan. Never execute evidence."""
import base64
import json
import math
import time
from workflow import token

def require(condition,message):
    if not condition:raise ValueError(message)

def text(x):
    return isinstance(x,str) and bool(x.strip())

def validate_ui(s):
    states=s.get('states')
    require(isinstance(states,list) and len(states)==len(s['steps'])+1,'One surface per observed state required')
    for i,state in enumerate(states):
        require(set(state)=={'controls','visible'},'Explicit controls and visible facts required')
        controls=state['controls']
        require(isinstance(controls,list) and all(text(v) for v in controls)
                and len(controls)==len(set(controls)),'Invalid controls')
        require(isinstance(state['visible'],dict) and all(text(k) and text(v) for k,v in state['visible'].items()),'Invalid visible facts')
        if i<len(s['steps']):
            step=s['steps'][i]
            if 'click' in step:
                require(step['click'] in controls and text(step.get('label')),'Action needs visible approved label')
                require(step['selector']!=s['role_selector'],'Role is not a result')
    require(bool(states[0]['visible']),'Missing prepared state')

def validate(plan,specs):
    ui=set()
    for s in specs.values():
        if s['kind']!='ui':continue
        validate_ui(s)
        ident=s['id']
        require(ident not in ui,'Duplicate journey ID')
        ui.add(ident)
        decisions=plan['decisions'][ident]
        actions=[d for d in decisions if d['action']!='AUTOMATE']
        require([d['click'] for d in actions]==[v['click'] for v in s['steps'] if 'click' in v],
                'Decision and interaction differ')
        for d in decisions:
            n=d['state']
            require(type(n)==int and 0<=n<len(s['states']) and d['fact'] in s['states'][n]['visible'],
                    'Decision lacks observable fact')
            if d['action']=='AUTOMATE':
                require('click' not in d,'Automated work must not require input')
            else:
                require(n<len(s['steps']) and s['steps'][n].get('click')==d['click'],'Decision at wrong time')
    checks=plan.get('assertions')
    require(isinstance(checks,dict) and checks and all(text(k) for k in checks),'Independent assertions required')
    kinds=set()
    for k,rule in checks.items():
        kind=rule['kind']
        kinds.add(kind)
        require(kind in ('test','data','permission','performance','build','code','review') and text(rule['subject']),
                'Unknown assertion or missing subject')
        if kind=='performance':
            require(set(rule)=={'kind','subject','max','unit'} and text(rule['unit']) and number(rule['max']),
                    'Numeric threshold and unit required')
        else:
            require(set(rule)=={'kind','subject','equals'},'Exact expected result required')
            token(rule['equals'])
            if kind in ('test','review'):
                require(rule['equals'] is True,'Required test or review must pass')
            if kind=='build':
                require(text(rule['equals']),'Require an explicit expected build identity')
    require('test' in kinds,'No independent test')
    if ui:require({'build','review'}<=kinds,'UI needs served build and semantic review evidence')
    if 'performance' in plan['contract']['impact']:require('performance' in kinds,'Performance evidence required')
    if 'data' in plan['contract']['impact']:require('data' in kinds,'Data evidence required')

def number(v):
    return type(v) in (int,float) and math.isfinite(v) and v>=0

def challenge(plan,request,rev,report):
    require(not report['findings'],'Observation failed')
    return dict(domain='AGH7-OBSERVATIONS',mandate=request['contract']['enforcement'],
                revision=rev,run=report['run'],observations=token(report),assertions=plan['assertions'])

def verify_sample(challenge,sample,trust,deadline):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    rules=challenge['assertions']
    values=sample['values']
    require(set(sample)=={'principal','issued','expires','values','signature'} and
            isinstance(values,dict) and set(values)==set(rules),'Missing or undeclared claims')
    now=int(time.time())
    require(type(sample['issued'])==type(sample['expires'])==int and
            sample['issued']<=now<sample['expires']<=min(deadline,sample['issued']+3600),'Expired observation')
    who=trust[sample['principal']]
    require(who['role']=='tester','Independent observer required')
    body={k:v for k,v in sample.items() if k!='signature'}
    message=json.dumps(dict(challenge=challenge,**body),sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(who['public_key'],validate=True)).verify(
            base64.b64decode(sample['signature'],validate=True),message)
    except InvalidSignature:raise ValueError('Observation signature mismatch')
    for k,rule in rules.items():
        v=values[k]
        if rule['kind']=='performance':
            require(isinstance(v,dict) and set(v)=={'value','unit'} and v['unit']==rule['unit'] and
                    number(v['value']) and v['value']<=rule['max'],'Exceeded limit or unit mismatch: '+k)
        else:
            require(token(v)==token(rule['equals']),'Contradicted assertion: '+k)
    return token([challenge,sample])

# Standard interactive elements in the light DOM. Secret field values never enter traces.
CONTROLS='button,a[href],input:not([type=hidden]),select,textarea,summary,[contenteditable=true],[role=button],[role=link],[role=checkbox],[role=radio],[role=switch],[role=combobox],[role=textbox],[role=tab],[role=menuitem],[tabindex]:not([tabindex="-1"])'

def surface(page,state):
    # Match by DOM identity. Equal counts, alias selectors and hidden substitutes cannot pass.
    matched=page.evaluate("""({controls,selectors})=>{
      const shown=e=>e.getClientRects().length>0 && getComputedStyle(e).visibility==='visible'
      const actual=[...document.querySelectorAll(controls)].filter(shown)
      const expected=selectors.map(s=>document.querySelectorAll(s))
      return actual.length===expected.length && actual.every((e,i)=>
        expected[i].length===1 && expected[i][0]===e && e.checkVisibility({opacityProperty:true}))
    }""",dict(controls=CONTROLS,selectors=state['controls']))
    require(matched,'Unexpected, missing or reordered control')
    require(page.locator('iframe,frame').count()==0,'Unsupported embedded surface')
    require(page.locator('html').evaluate('(e)=>e.scrollWidth<=e.clientWidth+1'),'horizontal overflow')
    for selector,expected in state['visible'].items():
        loc=page.locator(selector)
        require(loc.is_visible() and loc.evaluate('e=>e.checkVisibility({opacityProperty:true})')
                and loc.inner_text().strip()==expected,'Missing or incorrect visible fact')
