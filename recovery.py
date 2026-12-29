"""Recover only installer-owned edits. Journal lives outside the project."""
from pathlib import Path
import os,tempfile,json,base64,time
from engine import digest

def folder(root):
    return Path.home()/'.agent-governance-v1'/digest(str(root).encode())[:24]/'installs'

def replace(path,old,new):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            if new is not None:f.write(new)
            f.flush()
            os.fsync(f.fileno())
        if path.is_symlink() or (path.read_bytes() if path.exists() else None)!=old:
            raise ValueError('Concurrent change: '+str(path))
        if new is None:path.unlink()
        elif old is None:os.link(tmp,path)
        else:
            os.chmod(tmp,path.stat().st_mode&0o777)
            os.replace(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)

def safe(root,name):
    if not name or ':' in name or '\\' in name or any(x in ('','.','..') for x in name.split('/')):raise ValueError('Invalid recovery path')
    p=root
    for part in name.split('/'):
        p=p/part
        if p.is_symlink() or getattr(p,'is_junction',lambda:False)():raise ValueError('Linked install path')
    p.resolve().relative_to(root)
    return p

def recover(root,tx,apply=False):
    if not tx.isdecimal():raise ValueError('Invalid recovery id')
    journal=folder(root)/(tx+'.json')
    rows=json.loads(journal.read_bytes())
    todo=[]
    for name,original,expected in reversed(rows):
        path=safe(root,name)
        current=path.read_bytes() if path.exists() else None
        prior=base64.b64decode(original) if original is not None else None
        if current==prior:continue
        if current is None or digest(current)!=expected:raise ValueError('Preserve intervening change: '+name)
        todo.append((path,current,prior))
    if apply:
        for row in todo:replace(*row)
        journal.rename(journal.with_suffix('.restored'))
    return dict(restored=apply,paths=[str(t[0]) for t in todo])

def apply_changes(root,changes):
    if not changes:return None
    directory=folder(root)
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    tx=str(time.time_ns())
    journal=directory/(tx+'.json')
    rows=[[name,base64.b64encode(old).decode() if old is not None else None,digest(data)] for name,data,old in changes]
    with journal.open('x') as f:
        os.chmod(journal,0o600)
        json.dump(rows,f)
        f.flush()
        os.fsync(f.fileno())
    try:
        for name,new,old in changes:
            p=safe(root,name)
            replace(p,old,new)
            if p.read_bytes()!=new:raise ValueError('Incomplete write')
    except Exception as e:
        try:recover(root,tx,True)
        except Exception as conflict:raise ValueError('Inspect recovery '+tx+': '+str(conflict)) from e
        raise
    return tx
