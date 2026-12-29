import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from workflow import route
for task,imp in [('ask',''),('audit','ui'),('fix','local-reversible'),('build','behavior'),('fix','ui defect'),('plan','data'),('build','migration'),('incident','external')]:
 r=route(dict(intent=task,impact=imp.split(),target='/example',authority='advice' if task=='ask' else 'read' if task in ('audit','incident','plan') else 'change'))
 print(task,imp,len(r['procedures']),len(json.dumps(r).encode()))
