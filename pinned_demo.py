"""Replay QNX's fixed Pi 4 and Pi 5 declarations. Downloads require --fetch."""
import argparse
import hashlib
import http.client
from pathlib import Path
import subprocess
import sys
import urllib.request

from replay import pins

ROOT = Path(__file__).resolve().parent
URLS = (
    "https://raw.githubusercontent.com/qnx/bsp_raspberrypi-bcm2711-rpi4/0e193945ce81c39845ebaec915d6b538bc5a8461/images/rpi4.build",
    "https://raw.githubusercontent.com/qnx/bsp_raspberrypi-bcm2712-rpi5/573dda1a1ca387551e5413eeb84db5a4721e5ce3/images/rpi5.build",
)
LIMIT = 1024 * 1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Unexpected redirect from pinned URL")

def verify(data, index):
    if len(data) > LIMIT or hashlib.sha256(data).hexdigest() != pins[index]:
        raise ValueError("Unexpected bytes for rpi%d.build" % (index + 4))
    return data

def acquire(folder, fetch, opener=None):
    files = [folder / name for name in ("rpi4.build", "rpi5.build")]
    if fetch:
        if folder.is_symlink() or folder.exists():
            raise ValueError("Choose a new directory or omit --fetch for offline replay")
        client = opener or urllib.request.build_opener(NoRedirect)
        payload = []
        for i, url in enumerate(URLS):
            with client.open(url, timeout=15) as response:
                if response.status != 200 or response.geturl() != url:
                    raise ValueError("Unexpected response for " + url)
                payload.append(verify(response.read(LIMIT + 1), i))
        folder.mkdir()
        for path, data in zip(files, payload):
            with path.open("xb") as stream:
                stream.write(data)
    if folder.is_symlink():
        raise ValueError("Use a local directory")
    for i, path in enumerate(files):
        if path.is_symlink() or not path.is_file():
            raise ValueError("Expected regular file " + str(path))
        with path.open("rb") as stream:
            verify(stream.read(LIMIT + 1), i)
    return [str(path.resolve()) for path in files]

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path, help="local directory for the two board files")
    cli.add_argument("--fetch", action="store_true", help="download from raw.githubusercontent.com into a new folder")
    args = cli.parse_args()
    try:
        files = acquire(args.directory, args.fetch)
        for i, url in enumerate(URLS):
            print(url, pins[i], flush=True)
        for script, title in (("replay.py", "Verified source declarations"),
                              ("migration_replay.py", "Synthetic listings against those declarations")):
            result = subprocess.run([sys.executable, "-B", "-S", script, *files], cwd=ROOT,
                                    capture_output=True, text=True, timeout=40)
            if result.returncode:
                raise ValueError(script + " failed. " + result.stderr.strip()[-300:])
            print(title, result.stdout.strip(), sep="\n", flush=True)
        print("Replay complete. No actual image, boot or hardware test.")
    except (ValueError, OSError, http.client.HTTPException, subprocess.TimeoutExpired) as exc:
        cli.exit(2, "Replay stopped. " + str(exc) + "\n")

if __name__ == "__main__":
    main()
