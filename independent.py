from pathlib import Path
import hashlib,re,json,sys
source=Path(sys.argv[1]).read_bytes()
out=json.loads(Path(sys.argv[2]).read_text())
assert hashlib.sha256(source).hexdigest()==out['buildfile_sha256']=='933b999fcd8918defcadc4751cf8b18fc97b825774235a56501f260dbbff9c33'
simple=set()
reference=set()
for n,raw in enumerate(source.decode().splitlines(),1):
 m=re.fullmatch(r'\s*(?:\[([^\]]+)\]\s*)?(/[^\s=]+)\s*=\s*([^\s#]+)\s*(?:#.*)?',raw)
 if not m:continue
 attrs,path,dest=m.groups()
 if dest=='{':continue
 record=(n,path,dest,'link' if 'type=link' in (attrs or '').split() else 'file')
 reference.add(record)
 if not attrs:simple.add(record)
actual={(r['line'],r['target'],r['source'],r['kind']) for r in out['placements']}
assert len(actual)==len(out['placements'])
print(json.dumps(dict(literal_reference=len(reference),bare=len(simple),observed=len(actual),extra=sorted(actual-reference),missing=sorted(reference-actual),attributed_links=sum(r[-1]=='link' for r in reference-simple),attributed_files=sum(r[-1]=='file' for r in reference-simple)),indent=2))
