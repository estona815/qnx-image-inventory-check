"""Independent check specific to the two pinned layouts, not a general parser."""
import re, sys, hashlib
from pathlib import Path
from board_diff import compare, scan

pins=['933b999fcd8918defcadc4751cf8b18fc97b825774235a56501f260dbbff9c33',
      '5171f670b64e49f9057dfd96a6b2531e14dee236a43dfdfcbf4bd69e56176b35']
def crosscheck(file, pin, loader):
    raw=file.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError('Wrong revision for '+file.name)
    ref={}
    lines=raw.decode().splitlines()
    for i,line in enumerate(lines,1):
        m=re.fullmatch(r'\s*(?:\[([^\]]+)\]\s*)?(/[^\s=]+)\s*=\s*([^\s#]+)\s*(?:#.*)?',line)
        if not m or m[3]=='{':continue
        attrs=(m[1] or '').split()
        assert m[2] not in ref
        ref[m[2]]=(i,m[3],'link' if 'type=link' in attrs else 'file','+optional' in attrs)
    found,_=scan(file)
    actual={k:(v.line,v.source,v.kind,v.optional) for k,v in found.items()}
    assert lines[loader-1].strip()=='ldqnx-64.so.2=ldqnx-64.so.2'
    # This relative path was reviewed separately against the bootstrap prefix.
    assert actual.pop('/proc/boot/ldqnx-64.so.2')==(loader,'ldqnx-64.so.2','file',False)
    assert actual==ref
    print(file.name,len(ref),'absolute placements agree and one relative loader checked')

if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3:
        sys.exit('Run python3 -B replay.py rpi4.build rpi5.build with assertions enabled')
    a,b=map(Path,sys.argv[1:])
    for file,pin,line in zip((a,b),pins,(595,548)):
        crosscheck(file,pin,line)
    result=compare(a,b)
    assert (len(result['removed']),len(result['added']),result['shared'])==(10,24,283)
    change,=result['changed']
    assert change['target']=='/dev/console' and change['fields']==['source']
    for side,n,path in [('before',155,'/dev/ser1'),('after',122,'/dev/ser10')]:
        entry=change[side]
        assert (entry['line'],entry['source'],entry['kind'])==(n,path,'link')
    print('10 Pi 4 only, 24 Pi 5 only, 283 shared. One changed link at /dev/console.')
    print('Pi 4 line 155 -> /dev/ser1    Pi 5 line 122 -> /dev/ser10')
