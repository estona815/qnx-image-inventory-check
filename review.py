"""Render an offline, source-only review of explicit QNX buildfile differences."""
from pathlib import Path
import argparse,json
from board_diff import compare
from image_inventory import parse_buildfile
import hashlib
from replay import pins

BOARDS = {
    pins[0]: ('Raspberry Pi 4', 'https://github.com/qnx/bsp_raspberrypi-bcm2711-rpi4/blob/0e193945ce81c39845ebaec915d6b538bc5a8461/images/rpi4.build'),
    pins[1]: ('Raspberry Pi 5', 'https://github.com/qnx/bsp_raspberrypi-bcm2712-rpi5/blob/573dda1a1ca387551e5413eeb84db5a4721e5ce3/images/rpi5.build')
}

def render(before, after):
    data = compare(before, after)
    for key in ('before','after'):
        side = data[key]
        raw = (before if key == 'before' else after).read_bytes()
        if hashlib.sha256(raw).hexdigest() != side['sha256']:
            raise ValueError('Input changed during report generation. Retry with stable files.')
        _, skipped = parse_buildfile(raw.decode('utf-8-sig'))
        side['omitted'] = [(n, reason) for n, reason in skipped if reason != 'global_attributes']
        side['name'], side['url'] = BOARDS.get(side['sha256'], (key.title(), None))
    template = Path(__file__).with_name('review.html').read_text(encoding='utf8')
    return template.replace('null/*REPORT*/', json.dumps(data).replace('<',r'\u003c'))

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','output'):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    try:
        html = render(args.before,args.after)
        with args.output.open('x',encoding='utf8') as f:
            f.write(html)
    except (ValueError,OSError) as exc:
        cli.exit(2,str(exc)+'\n')
