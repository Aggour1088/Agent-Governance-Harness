"""Pinned source material is read-only reference data. No external skills execute."""
import re,json
from engine import BASE,digest
PHASES='AAAAABBBC AAAABBBBBBBCCC AAAAABBBBCC AAAAAAAAAABBCC AABBBBBC'.split()+[
 'AAAABBBC','AAAABBC','AAAABBBC','AAAABC','AAAAABBC','AABBBBBBC','AABBBBBC','AABBBBBC','AABBBBCC','AABBBBBC','ABBBBBBC','ABBBBBBC','AABBBBCC','AABBBBCC','AABBBBCC','ABBBCCC','ABBCCCC','AAABBBBBCC','ABBBBCC']
def index():
    return json.loads((BASE/'assets/depth_index.json').read_bytes())
def read(path,manifest):
    data=(BASE/'assets/depth'/(path+'.txt')).read_bytes()
    if digest(data)!=manifest[path]['hash']:raise ValueError('Reference drift: '+path)
    return data.decode()
def detail(i,stage):
    manifest=index()
    paths=[x for x,y in manifest.items() if y['id']==i]
    if not paths:raise ValueError('No such procedure')
    f=next(x for x in paths if x.endswith('/SKILL.md'))
    s=read(f,manifest)
    steps=re.findall(r'^\d+\. (.+)',s,re.M)
    mapping=PHASES[i-1]
    if len(steps)!=len(mapping):raise ValueError('Unmapped procedure '+str(i))
    row=json.loads((BASE/'assets/procedures.json').read_bytes())[i-1]
    refs=[x for x in paths if '/references/' in x]
    out=dict(id=i,stage=stage,rule=row['procedure'],evidence=row['evidence'],steps=[],references=refs)
    for n,(step,phase) in enumerate(zip(steps,mapping),1):
        if phase!=stage[0]:continue
        if i in (3,4,11) or (i==2 and n in (5,8,9,10,13,14)) or re.search(r'script[s]?/|\$[a-z]|worktree|isolated workspace|[Cc]reate .*\.md|[Cc]opy .*template|[Ww]rite .*template|[Pp]ublish',step):
            continue
        out['steps'].append([n,step])
    out['applicable']=stage[0] in mapping
    return out
def packet(result,stage,focus=None):
    ids=[p['id'] for p in result['procedures'] if stage[0] in PHASES[p['id']-1]]
    if focus is not None and focus not in ids:raise ValueError('Outside active procedures')
    if result['track']=='ask' and focus is None:return []
    priority={'A':[17,4,5,9,1],'B':[14,15,13,16,12,2],'CLOSE':[23,22,21,2]}[stage]
    i=focus or next((v for v in priority if v in ids),ids[0])
    return [detail(i,stage)]
