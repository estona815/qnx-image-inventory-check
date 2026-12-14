# QNX Image Inventory Check

**Local review build · Developer Tooling & Host Tools · QNX SDP 8.0**

Did the expected files and symbolic links make it into the image inventory? This host tool compares explicit buildfile declarations with plain dumpifs output and reports the buildfile line for each discrepancy.

## Why did three files appear to be missing?

An earlier scanner inferred a bootable image only when the inline block was named boot. The [QNX 8.0 mkifs example](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html) uses .bootstrap. The scanner now detects virtual= or physical= on an inline block, preserving an explicit prefix and absolute placement paths. Ambiguous or repeated bootstrap attributes stop comparison.

Run the documentation replay below. Three synthetic relative declarations for esh, ls and cat are checked against the unchanged QNX dumpifs documentation listing. With .bootstrap the previous version reported three missing files. This version matches all three under /proc/boot. The synthetic fragment only tests path handling. It is neither the original buildfile nor a buildable image. No clinical or safety assurance is implied.

## Check the selected image directly

With your own licensed QNX SDP 8.0 host utility and a trusted local IFS image, provide the full path to dumpifs. Replace the example paths and use a buildfile excerpt from the same build.

```sh
python3 -B image_inventory.py placements.build --image "build/board.ifs" --dumpifs "/absolute/path/to/dumpifs" --summary
```

The command runs [plain dumpifs](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/d/dumpifs.html) with one absolute image path. It never runs the image. A successful report records SHA-256 for the buildfile, host tool, image and captured listing. Compare the image hash with the build artifact you intended to ship. Repeated paths alone cannot establish that identity.

Use only an executable you trust. The tool name and digest do not authenticate the vendor. Use regular files on a stable filesystem. The before and after digests detect differing contents at the two reads. They cannot detect temporary changes reverted between reads. The process buffers the listing in memory. Its 60-second command timeout excludes hashing. Any stderr output, command failure, changed digest or unsupported listing stops the comparison with exit 2. Inspect diagnostics separately. Exit 1 means differences, exit 0 means no differences for the checked declarations.

This adapter was exercised locally with a stand-in executable and synthetic text, plus separate parser checks. No SDK, physical board or actual image was used in these tests. The local-command label describes how the listing was obtained. It does not certify that a real QNX utility was used.

## Does a matching name hide a symbolic link?

A developer expects /etc/hosts to be included directly. A synthetic inventory redirects that path to /tmp/hosts. Run these two checks on the same input from the project root.

```sh
python3 -B image_inventory.py third_party/qnx-rpi5/rpi5-placement-excerpt.build --listing redirect.synthetic.txt --listing-origin synthetic --summary
python3 -B image_inventory.py third_party/qnx-rpi5/rpi5-placement-excerpt.build --listing redirect.synthetic.txt --listing-origin synthetic --summary --require-nonlink /etc/hosts
```

Presence alone gives 11 matches and exit 0. The second check gives 10 matches and exit 1. Line 7 reports unexpected_link and the observed destination. Use corrected.synthetic.txt with the same policy to see 11 matches again.

Repeat --require-nonlink for additional absolute paths. Each must correspond to a required file declaration. Invalid selections stop the check with exit 2. Unselected files retain presence checks because generated library links can be intentional. The flag rejects explicit link rows at the selected paths only. It cannot prove file type, content, parent directory behavior or runtime resolution. Use --reject-skips separately to reject partial buildfile coverage.

## Compare two inventories

Run `python3 -B compare_probe.py synthetic-before.txt synthetic-after.txt`.
This command reads two plain, complete listings. It reports one addition,
one removal and two changes in the bundled example. An offset change alone
is ignored. Equal file sizes do not prove equal content. This comparison
returns 0 for a completed report, even with differences. Invalid input
returns 2 with no report. The separate buildfile checker uses exit 1 for
differences.

Earlier comparison fixtures without a Root-dirent boundary are no longer
accepted. Use complete input from the original source. Never insert a marker
to repair real input. A single marker must follow the mount header. Both
commands now ignore everything before the boundary when identifying files,
and recognize names at the root as well as paths containing a slash.

### Optional documentation replay

Save the HTML source of the [QNX 8.0 dumpifs reference](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/d/dumpifs.html)
without browser rewriting. Run `python3 -B reference_replay.py saved-doc.html`.
This local check reads a pinned example with 14 rows, eight in the inventory.
It then inserts synthetic metadata and a root link in separate copies and
removes the boundary in a third copy. Expect no metadata addition, one
new root link and rejection of the incomplete listing. If the example
changes, the check stops. No vendor HTML is included. This verifies one
published text format, not output from a device built by the entrant.

## When a partial comparison is unacceptable

The default checks supported placements only. For example, a buildfile with
`/etc/hosts=hosts` followed by `/manual="local copy"` checks just the first
path. The second declaration uses unsupported quoting. With the bundled
corrected synthetic listing the default reports one match and one skipped
source and exits 0. Add **--reject-skips** to withhold the result instead.

```sh
printf '%s\n' '/etc/hosts=hosts' '/manual="local copy"' | python3 -B image_inventory.py - --listing corrected.synthetic.txt --listing-origin synthetic --reject-skips
```

Expected exit 2, line 2, unsupported_source, empty standard output.
The option rejects all recorded skips except applied global attributes,
including directory entries, scripts and inline bodies. Use it on a focused
placement excerpt. It can reject a valid full BSP. It cannot detect every
syntax error or certify full mkifs coverage. Run all suites with
`python3 -B -m unittest -v test_image_inventory test_coverage test_compare`.
The upstream validation.json documents the earlier baseline.

## Start here

Extract the entire ZIP. In the extracted folder run the command below with Python 3.9 or later. No packages, network, QNX SDK or board are needed for this example.

```sh
python3 -B demo.py
```

The demo reads an upstream Raspberry Pi 5 BSP excerpt and three **synthetic** inventories. It launches the scanner three times. The demo exits successfully only if these three outcomes occur in order.

| Listing | Expected scanner exit | What to inspect |
|---|---:|---|
| Changed | 1 | 8 of 11 match. Console points elsewhere, log is the wrong type, pf.os is missing. |
| Corrected | 0 | The same 11 declarations now match. Only the sample listing changed. |
| Incomplete | 2 | Removing the root marker prevents a verdict. No match count is returned. |

Line numbers refer to the bundled excerpt. See third_party/qnx-rpi5/provenance.json for its original locations. The example does not check the recorded checksum values, image contents or boot behavior.

The scanner and the demo are separate programs. For direct use, the scanner intentionally returns a nonzero exit when it finds discrepancies. See the commands below. The optional Pi 4 check is in PI4.md.

OpenAI Codex assisted with implementation, tests, documentation and the synthetic examples. The license under third_party covers the upstream excerpt. This local review copy does not grant a new license for the project.


Use Python 3.9 or later on a development host to compare an explicit QNX buildfile declaration with a text inventory from the corresponding IFS. The tool reports absent paths and shows the expected and observed destinations of symbolic links. Optional missing files have their own list.

## Run

Run these commands in the directory containing `image_inventory.py`.

```sh
python3 -B image_inventory.py /path/to/images/rpi5.build --summary
python3 -B image_inventory.py /path/to/images/rpi5.build \
  --listing /path/to/same-build.dumpifs.txt --listing-origin operator-supplied
```

The first command reads declarations only. Omit `--summary` to see targets, host source expressions, original line numbers, and lines outside the supported subset. The second command also compares the inventory. Supply an inventory captured by running `dumpifs ifs-rpi5.bin` against that build in a suitable QNX environment. The operator establishes the build's provenance. The mountpoint and input hashes identify the files used for the comparison.

The exit code is 0 when the scan completes or all assessed required targets match, 1 when the supplied listing differs, and 2 when comparison is unavailable or an input cannot be interpreted. A buildfile with zero supported targets still produces a scan summary with its skip counts. Comparing it to a listing exits with code 2 and prints `No supported target declarations to compare`. Always read the skipped counts and optional omissions. Host source expressions such as `${QNX_TARGET}` are preserved literally. A regular-source declaration checks **presence**. QNX can generate a SONAME link for a shared library or expand a host directory. Listing text alone cannot establish the bytes or type of the host input. A symbolic-link declaration requires both a link row and its exact destination.

## What was measured

The complete official Raspberry Pi 5 BSP buildfile at commit `573dda1a1ca387551e5413eeb84db5a4721e5ce3` is 33,769 bytes and has SHA-256 `5171f670b64e49f9057dfd96a6b2531e14dee236a43dfdfcbf4bd69e56176b35`. The scan identified **101 symbolic-link and 206 host-source declarations**, including one optional source. It kept 4 standalone attribute lines, the bootstrap block, the startup script, 21 further inline bodies and 12 directory declarations out of the inventory. [Pinned upstream buildfile](https://github.com/qnx/bsp_raspberrypi-bcm2712-rpi5/blob/573dda1a1ca387551e5413eeb84db5a4721e5ce3/images/rpi5.build)

The included demonstration runs offline. It compares an **11-line excerpt of that real buildfile** with a **handmade synthetic listing** containing three intentional differences. Eight targets match. The console points elsewhere, the log path is a non-link row, and one configuration path is missing. The root-level temporary-directory link is recognized. Validation against a Raspberry Pi 5 IFS and execution on QNX remain pending.

```sh
python3 -B image_inventory.py \
  third_party/qnx-rpi5/rpi5-placement-excerpt.build \
  --listing rpi5-excerpt.synthetic.dumpifs.txt --listing-origin synthetic --summary
python3 -B -m unittest -v test_image_inventory
python3 -B probe.py
python3 -B compare_probe.py synthetic-before.txt synthetic-after.txt
```

The demo command returns 1 for the three intentional differences. The earlier two-inventory comparison continues to ignore offsets and compare path-qualified rows by size and symbolic-link destination. Placeholder listing checksums are parsed without verifying image bytes.

## Supported buildfile subset

Explicit `target=host-source` and `[type=link] target=destination` lines may carry the literal attributes used by the tested buildfile. A standalone supported attribute sets the default for subsequent lines. Per-file attributes apply to one declaration. Absolute image paths and literal prefixes are supported under mountpoint `/`. A relative target uses the current prefix, including the usual `proc/boot` default after a recognized virtual bootstrap. There is no shell expansion, host filesystem traversal or script execution. [QNX mkifs reference](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html)

The scanner skips inline content through its standalone closing brace and records directories, implicit paths and unsupported per-item syntax. An unsupported global setting, duplicate explicit target, ambiguous block or non-root listing mountpoint stops the check. Quoted filenames, variable target names, includes, host-directory expansion, macros and the full mkifs language are outside this scanner. Inventory checking requires exactly one `Root-dirent` marker after the image header. The comparison only counts entries after that marker, including for paths containing a slash. A listing without this boundary, with a duplicate boundary, or with the boundary before the image header cannot produce a match result. [QNX dumpifs reference](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/d/dumpifs.html)

The bundled QNX Raspberry Pi 5 BSP excerpt consists of 389 bytes from lines 120–124 and 249–254 of the pinned buildfile, copied verbatim in that order. The upstream Apache-2.0 license applies to this excerpt. The local provenance record identifies the source ranges, commit and checksums. [Included license](third_party/qnx-rpi5/LICENSE) · [Included provenance](third_party/qnx-rpi5/provenance.json) · [Upstream license at the reviewed commit](https://github.com/qnx/bsp_raspberrypi-bcm2712-rpi5/blob/573dda1a1ca387551e5413eeb84db5a4721e5ce3/LICENSE)
