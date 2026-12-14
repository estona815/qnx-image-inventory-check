# QNX 8.0 | Buildfile review

Open **boards.html** locally. Search for ser10. Compare the two destinations and inspect both pinned GitHub lines. Clear the query to explore added and removed entries. The review works offline apart from following source links.

## Generate your own report

Run Python 3.9+ from this folder. No packages or SDK are needed for source analysis. Use a fresh output path.

    python3 -B review.py demo-a.build demo-b.build local.html

Open local.html and check /demo/out. With the pinned files below, replace the two demo names with rpi4.build and rpi5.build and choose another output file. GitHub links appear only for exact known input fingerprints. Generated reports include changed paths and sources. Keep private reports local.

Target context is QNX OS 8.0 on Raspberry Pi 4 and 5. The tested toolchain is Python on macOS. The tool parses declarations without invoking mkifs or booting the target. A missing explicit target might still be supplied by another build step. Required means the scanner did not identify the optional flag.

# Same path, different console

A developer reviewing a board migration can see that /dev/console exists in both buildfiles and still miss where it points. This host-side Python tool compares explicit placements by target, then checks the source or link destination, declared kind and optional flag. It does not execute the buildfiles.

## Quick look · Python 3.9+ · no dependencies

Run `python3 -B board_diff.py demo-a.build demo-b.build`. These are two tiny invented examples. Moving the unchanged file to a different line has no effect. Look under changed for the new link destination. A completed comparison exits 0 even with changes. An invalid or empty supported input exits 2.

## Reproduce with public QNX BSP sources

Download the raw files at these two fixed revisions. Save them beside the scripts with the indicated names. The full upstream files are not bundled. The replay checks both SHA-256 values before comparing placements.

- [rpi4.build, line 155](https://github.com/qnx/bsp_raspberrypi-bcm2711-rpi4/blob/0e193945ce81c39845ebaec915d6b538bc5a8461/images/rpi4.build#L155)
- [rpi5.build, line 122](https://github.com/qnx/bsp_raspberrypi-bcm2712-rpi5/blob/573dda1a1ca387551e5413eeb84db5a4721e5ce3/images/rpi5.build#L122)

    python3 -B replay.py rpi4.build rpi5.build
    python3 -B board_diff.py rpi4.build rpi5.build

| Explicit targets | Count |
|---|---:|
| Raspberry Pi 4 only | 10 |
| Raspberry Pi 5 only | 24 |
| Shared with matching source, kind and optional flag | 282 |
| Shared with a different link destination | 1 |

At /dev/console the first buildfile names /dev/ser1 and the second names /dev/ser10. A target-set comparison shows 34 paths on just one side and cannot flag this shared path. Inspect the original lines before deciding whether the change is intentional. The result is a review prompt, not a defect report.

The replay cross-checks 292 and 306 absolute declarations using a separate line pattern for these two specific revisions. Each board also has a relative loader declaration reviewed separately under the [mkifs default boot prefix](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html). The board comparison was developed on these files. It is not a held-out accuracy estimate.

## Limits

See excluded in the JSON for counts. This scanner handles a subset of mkifs syntax. It skips inline bodies, startup scripts, directory declarations and unsupported per-item forms. It handles selected global defaults but does not compare permissions, file contents or run-time resolution. Identical results do not imply identical images. The result covers host-side source analysis only. No vendor SDK, device boot or serial port was tested. OpenAI Codex assisted with implementation, verification and writing. Private review build.
