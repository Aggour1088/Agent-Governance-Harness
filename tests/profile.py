from measure import *
from knowledge import packet
print('Raw JSON bytes. Stage payloads include the index and are separate calls.')
for task,imp in [('ask',''),('audit','ui'),('fix','local-reversible'),('build','behavior'),('fix','ui defect'),('plan','data'),('build','migration'),('incident','external')]:
    r=route(dict(intent=task,impact=imp.split(),target='/example',authority='advice' if task=='ask' else 'read' if task in ('audit','incident','plan') else 'change'))
    print(task,imp,*[len(json.dumps({**r,'selected':packet(r,s)}).encode()) for s in ('A','B','CLOSE')])
