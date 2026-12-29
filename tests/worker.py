"""An isolated adapter receives only the supplied message. No live project access."""
import sys,os,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from worker import propose,command,container_command
import subprocess
image=sys.argv[1] if len(sys.argv)>1 else None
probe=subprocess.run(container_command(['/usr/bin/true'],image,'agh-test-probe') if image else command(['/usr/bin/true']),cwd='/',env={'PATH':'/usr/bin'})
assert probe.returncode==0,probe.returncode
adapter="""import os,json,sys,socket
msg=json.load(sys.stdin)
assert 'SECRET_TEST' not in os.environ and not os.path.exists(msg['private'])
assert not os.access('/work',os.W_OK) and not os.path.exists('/var/run/docker.sock')
assert not any(n!='lo' for _,n in socket.if_nameindex())
print(json.dumps(dict(file='rules.txt',text=msg['text'])))
"""
with tempfile.TemporaryDirectory() as d:
    os.environ['SECRET_TEST']='never transmit'
    x=dict(text='candidate',private=d)
    assert propose(['/usr/local/bin/python3' if image else '/usr/bin/python3','-I','-c',adapter],x,image)==dict(file='rules.txt',text='candidate')
    try:propose(['/usr/bin/false'],x,image)
    except ValueError:pass
    else:raise AssertionError('Expected a hold')
    print('PASS isolated adapter with no project tree, private directory, inherited secret or external interface')
