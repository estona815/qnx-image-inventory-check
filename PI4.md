# QNX 8.0 developer tooling · a second upstream buildfile

A reviewer can test the host analyzer without flashing a device. Run the unchanged Python scanner on the [Raspberry Pi 4 buildfile](https://github.com/qnx/bsp_raspberrypi-bcm2711-rpi4/blob/0e193945ce81c39845ebaec915d6b538bc5a8461/images/rpi4.build). The earlier development example used a Raspberry Pi 5.

The Pi 4 scan reports 192 file placements and 101 symbolic links. As a narrow cross-check, an independent line pattern extracts explicit absolute targets, their sources, line numbers and link types. All 292 extracted tuples match. A simple count of bare absolute assignments sees only 163. The other 129 carry attributes, including all 101 link declarations. This comparison measures the limitations of that simple count, not a performance advantage over QNX tools.

The scanner reports one more target. [Line 595](https://github.com/qnx/bsp_raspberrypi-bcm2711-rpi4/blob/0e193945ce81c39845ebaec915d6b538bc5a8461/images/rpi4.build#L595) names a loader using a relative path. The virtual bootstrap and absence of a prefix override imply /proc/boot/ldqnx-64.so.2 under the [QNX 8.0 mkifs prefix rule](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html). This was reviewed separately from the absolute-path check.

## Reproduce from this folder on a Python 3.9+ host

Download the pinned raw buildfile separately from the link above and save it as rpi4.build next to demo.py. Do not use a GitHub HTML page. Its SHA-256 must be 933b999fcd8918defcadc4751cf8b18fc97b825774235a56501f260dbbff9c33. The following Bash commands refuse to overwrite existing output.

```bash
set -Eeuo pipefail
set -C
python3 -B image_inventory.py rpi4.build > replay.json
python3 -B independent.py rpi4.build replay.json
```

This is a source declaration check. The independent pattern is specific to this file layout. It cannot interpret arbitrary scripts or certify the entire mkifs language. Neither the host scan nor the earlier synthetic inventory validates a generated IFS, boot sequence or board. No QNX SDK, emulator or board was used.
