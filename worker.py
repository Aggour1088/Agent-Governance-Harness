"""Optional Linux proposal process. Only the host chooses the command and context."""
import json, os, subprocess, sys
from pathlib import Path

# Run the probe inside the same namespace that will execute the trusted adapter.
PROBE="""
import sys,os,socket
if os.geteuid()==0 or os.path.exists('/work/.git') or os.listdir('/tmp'):
    raise SystemExit('Unsafe identity or unexpected mount')
if any(name not in ('lo',) for i,name in socket.if_nameindex()):
    raise SystemExit('Unexpected network interface')
for path in ('/work','/usr'):
    if os.access(path,os.W_OK): raise SystemExit('Writable system path '+path)
os.execv(sys.argv[1],sys.argv[1:])
"""

def command(adapter):
    if not (isinstance(adapter,list) and adapter and all(isinstance(k,str) and k for k in adapter)
            and adapter[0].startswith('/usr/bin/') and Path(adapter[0]).parent==Path('/usr/bin')):
        raise ValueError('Use a host-selected /usr/bin adapter')
    cmd=['/usr/bin/bwrap','--unshare-all','--die-with-parent','--new-session','--cap-drop','ALL',
         '--clearenv','--setenv','PATH','/usr/bin','--setenv','HOME','/tmp',
         '--ro-bind','/usr','/usr']
    for name in ('lib','lib64','bin'):
        if Path('/'+name).exists():cmd.extend(['--symlink','usr/'+name,'/'+name])
    return cmd+['--dev','/dev','--tmpfs','/tmp','--dir','/work','--chdir','/work',
                '--remount-ro','/','--','/usr/bin/python3','-I','-B','-c',PROBE,*adapter]

def propose(adapter,context):
    if sys.platform!='linux' or os.geteuid()==0:raise ValueError('Unprivileged Linux host required')
    raw=json.dumps(context,allow_nan=False).encode()
    if len(raw)>2**21:raise ValueError('Context too large')
    result=subprocess.run(command(adapter),input=raw,capture_output=True,timeout=60,
                          cwd='/',env={'PATH':'/usr/bin'},close_fds=True)
    if result.returncode or len(result.stdout)>2**21:raise ValueError('Isolated worker failed. No direct fallback')
    proposal=json.loads(result.stdout)
    if not isinstance(proposal,dict) or set(proposal)!={'file','text'}:raise ValueError('Expected one file proposal')
    return proposal
