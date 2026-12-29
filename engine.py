"""Pure policy evaluation. Inputs must be observations from a trusted caller."""
import json, hashlib
from pathlib import Path

BASE = Path(__file__).resolve().parent
PIN = '776b1e210d34ab63caa1a90c91e4d3d601e5da4a8ae9fd54d836b987daefb550'
CHECKS = tuple(p+str(i) for p in ('A','B','CLOSE') for i in range(1,7))
REQUIRED = {'A1','A2','A3','A4','A6','B1','B6','CLOSE1','CLOSE2','CLOSE3','CLOSE4','CLOSE5','CLOSE6'}

def digest(b):
    return hashlib.sha256(b).hexdigest()

def policy(path):
    if digest(Path(path).read_bytes()) != PIN:
        raise ValueError('Unverified policy version. Reconcile the authoritative source.')

def decide(f):
    """Transition recommendation. CONTINUE is not a permission grant."""
    if not isinstance(f,dict) or not f:
        return 'HOLD','facts missing'
    flags=set('cancelled authority_missing policy_gap target_changed limit resume defect missing_proof skipped_required stale unauthorized_scope misleading wrong_members circular_evidence lost_context cycle repeated_without_gain complete verified useful_next'.split())
    if f.get('cancelled') is True:
        return 'STOP','cancelled; reconcile outstanding effects'
    if any(k not in flags or type(v) is not bool for k,v in f.items() if k not in ('states','effect')):
        return 'HOLD','invalid or unknown fact'
    if 'effect' in f and f['effect'] not in ('unknown','partial','pending','confirmed','none'):
        return 'HOLD','invalid effect'
    if 'states' in f and not isinstance(f['states'],list): return 'HOLD','invalid states'
    if f.get('complete') and f.get('useful_next'): return 'HOLD','conflicting completion'
    for key,reason in [('authority_missing','permission unresolved'),('policy_gap','instruction gap'),
                       ('target_changed','target mismatch'),('limit','budget or runtime exhausted')]:
        if f.get(key): return 'HOLD',reason
    if f.get('effect') in ('unknown','partial','pending'):
        return ('HOLD','independent effects incomplete') if f['effect']=='partial' else ('RECONCILE','check previous operation; never replay blindly')
    if f.get('resume'): return 'RECONCILE','revalidate obligations and target'
    for key in ('defect','missing_proof','skipped_required','stale','unauthorized_scope','misleading','wrong_members','circular_evidence','lost_context'):
        if f.get(key): return 'HOLD',key
    if f.get('cycle') or f.get('repeated_without_gain'):
        return 'RECONCILE','change method; preserve independent progress'
    if f.get('complete') is True and f.get('verified') is True:
        return 'STOP','stop on reported completion only, clearance unverified'
    if f.get('useful_next') is True: return 'CONTINUE','bounded next action'
    return 'HOLD','insufficient evidence'

def stalled(states):
    # Comparable observations must include target, remaining obligations and progress.
    return any(states[-2*n:-n]==states[-n:] for n in range(1,len(states)//2+1))

def review(record,revision,evidence,phase,root,excluded):
    """Check structure, freshness and references. Never generates a passing observation."""
    issues=[]
    if not revision or record.get('policy')!=PIN:
        return ['stale target or policy']
    if phase not in ('A','B','CLOSE'): return ['unknown phase']
    task=record.get('task')
    if not isinstance(task,str) or not task.strip():return ['missing task identity']
    if not isinstance(evidence,dict):return ['invalid evidence']
    checks=record.get('checks',{})
    if not isinstance(checks,dict): return ['invalid checks']
    seen=[k for k in CHECKS if k[:-1]==phase]
    for key in seen:
        item=checks.get(key)
        if not isinstance(item,dict):
            issues.append(key+' missing')
            continue
        state=item.get('status')
        ref=item.get('ref')
        if state=='N/A':
            if key in REQUIRED or item.get('trigger_absent') is not True or not str(item.get('reason') or '').strip():
                issues.append(key+' unsubstantiated N/A')
                continue
        elif state!='PASS':
            issues.append(key+' unresolved')
            continue
        proof=evidence.get(ref) if isinstance(ref,str) and ref.strip() else None
        stage=key[:-1]
        if not (isinstance(proof,dict) and proof.get('task')==task
                and proof.get('stage')==stage and proof.get('policy')==PIN
                and proof.get('revision')==revision and proof.get('observed') is True
                and proof.get('result')==state and isinstance(proof.get('covers'),list)
                and key in proof['covers'] and isinstance(proof.get('source'),str)
                and proof['source'].strip()):
            issues.append(key+' lacks matching observation')
            continue
        from workflow import regular
        try:
            src=proof['source']
            if (root/src).resolve() in excluded: raise ValueError('circular proof')
            sha,size=regular(root,src)
            if not size or sha!=proof.get('sha256'): raise ValueError('empty or stale proof')
        except (ValueError,OSError,RuntimeError):
            issues.append(key+' missing, unsafe or changed proof file')
    return issues
