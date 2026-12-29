"""Verify external role claims against a host-owned Ed25519 trust roster."""
import json,base64,time,os
from pathlib import Path
from workflow import fingerprint,token,regular
from engine import PIN

ROLES=('implementer','tester','reviewer')

def statement(db,root,x):
    key=token([str(root),x['task']])
    rows=db.execute('select step,rev,seal,scope from receipts3 where task=? order by step',(key,)).fetchall()
    rev=fingerprint(root,x['files'])
    if [a[0] for a in rows]!=[0,1,2] or rows[-1][1]!=rev or rows[1][1]!=rev:
        raise ValueError('No current closed receipt')
    evidence={p:regular(root,p)[0] for p in x['evidence']}
    if not evidence or set(evidence)&set(x['files']):raise ValueError('Missing separate proof')
    if not db.execute('select 1 from close4 where task=? and artifacts=?',(key,token(evidence))).fetchone():
        raise ValueError('Evidence differs from closed observations')
    data=dict(version=4,task=key,policy=PIN,revision=rev,history=token(rows),evidence=evidence)
    if 'measurement' in x:data.update(version=7,measurement=x['measurement'])
    return data

def verify(db,root,x):
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.exceptions import InvalidSignature
    except ImportError:raise ValueError('Install trusted verifier dependency externally')
    roster=Path(os.environ.get('AGH_TRUST_ROSTER',''))
    if not roster.is_absolute() or roster.resolve().is_relative_to(root):raise ValueError('External roster required')
    trust=json.loads(roster.read_bytes())
    data=statement(db,root,x)
    now=int(time.time())
    ids=set()
    keys=set()
    for role in ROLES:
        item=x['claims'][role]
        principal=item['principal']
        pub=trust[principal]
        raw=base64.b64decode(pub['public_key'],validate=True)
        if pub['role']!=role or principal in ids or raw in keys:raise ValueError('Separate trusted identities required')
        ids.add(principal)
        keys.add(raw)
        if not (type(item['issued'])==type(item['expires'])==int and item['issued']<=now<item['expires']<=item['issued']+86400):
            raise ValueError('Stale or invalid attestation')
        message=dict(statement=data,role=role,principal=principal,issued=item['issued'],expires=item['expires'],result='PASS')
        try:
            Ed25519PublicKey.from_public_bytes(raw).verify(base64.b64decode(item['signature'],validate=True),
                json.dumps(message,sort_keys=True,separators=(',',':')).encode())
        except InvalidSignature:raise ValueError('Signature mismatch')
    if statement(db,root,x)!=data:raise ValueError('Target changed')
    return dict(status='DISTINCT_SIGNATURES_VALID',clearance=False,statement=data)
