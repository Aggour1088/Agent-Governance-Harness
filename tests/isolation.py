"""CI-only negative test. The runner owns disposable files and nobody is the worker."""
import tempfile, subprocess, os
from pathlib import Path
with tempfile.TemporaryDirectory(dir='/tmp') as d:
    base=Path(d)
    base.chmod(0o755)
    work=base/'work'
    work.mkdir(mode=0o755)
    private=base/'private'
    private.mkdir(mode=0o700)
    for path in [work/'source',work/'OWNER-PRINCIPLES.md',private/'state']:
        path.write_text('original')
        path.chmod(0o644)
    script="""
from pathlib import Path
import os,sys
assert os.geteuid()!=0
root=Path(sys.argv[1])
file=root/'work/source'
assert file.read_text()=='original'
for op in [lambda:file.write_text('changed'),lambda:file.unlink(),
           lambda:(root/'work/OWNER-PRINCIPLES.md').write_text('changed'),
           lambda:(root/'work/extra').touch(),lambda:(root/'private/state').read_text()]:
    try:op()
    except PermissionError:continue
    raise AssertionError('Direct worker bypass')
"""
    subprocess.run(['sudo','-n','-u','nobody','/usr/bin/python3','-I','-B','-c',script,d],
                   check=True,cwd='/tmp')
    print('PASS OS boundary: worker can read source but cannot write, remove, add, change policy or read broker state')
