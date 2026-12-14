"""Read a locally saved QNX 8.0 documentation HTML file. No network access."""
from pathlib import Path
import hashlib, html, json, re, sys
from image_inventory import parse_buildfile, check_inventory
from compare_probe import compare, index
from listing_probe import decode_listing

def replay(raw):
    text = html.unescape(re.sub('<[^>]+>', '', raw.decode()))
    found = re.search(r'Offset\s+Size\s+Name\s+0\s+288\s+\*\.boot.*?Checksums: image=0x\w+ startup=0x\w+', text, re.S)
    if not found:
        raise ValueError('Reference example not recognized')
    sample = found[0]
    digest = hashlib.sha256(sample.encode()).hexdigest()
    if digest != 'da2ca5337f8ea80cc71104fe8a352952c452a4d58dca0a94213c95cd519f26a1':
        raise ValueError('Reference example changed. Review the new documentation before comparing.')
    base = decode_listing(sample)
    mount, files = index(base)
    if mount != '/' or len(files) != 8 or len(base.entries) != 14:
        raise ValueError('Unexpected baseline')
    # Synthetic declarations, paired with published text. Never build this fragment.
    probe = "[virtual=x86_64,bios] .bootstrap = {\n}\nesh=esh\nls=ls\ncat=cat"
    places, _ = parse_buildfile(probe)
    prefix_check = check_inventory(places, base)
    if prefix_check["matched"] != 3 or prefix_check["differences"]:
        raise ValueError("Boot prefix regression")
    def change(text):
        return compare(base, decode_listing(text))
    meta = change(sample.replace('Image-directory','Image-directory\n100 2 boot/metadata'))
    extra = change(sample.replace('Root-dirent','Root-dirent\n---- 4 tmp -> /abc'))
    if meta != compare(base,base) or extra != dict(meta, added=['tmp']):
        raise ValueError('Boundary regression')
    try:
        change(re.sub(r'(?m)^.*Root-dirent.*\n','',sample))
    except ValueError as error:
        if 'Root-dirent' not in str(error):
            raise
    else:
        raise ValueError('Missing boundary went undetected')
    return dict(example_sha256=digest,boot_targets=list(places), rows=len(base.entries),inventory=len(files),
                metadata_change=meta['added'],root_addition=extra['added'],missing_boundary='rejected')

if __name__=='__main__':
    if len(sys.argv)!=2:
        sys.exit('Usage: python3 -B reference_replay.py saved-doc.html')
    try:
        print(json.dumps(replay(Path(sys.argv[1]).read_bytes()),indent=2))
    except (OSError,ValueError) as error:
        sys.exit(str(error))
