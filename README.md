# QNX Image Inventory Check

QNX Global Hackathon · Developer Tooling & Host Tools. Python 3.9+ on macOS with the standard library. Target context is QNX OS 8.0 on Raspberry Pi 4 and 5. This tool runs on the host. The tests use no board, QEMU, vendor SDK or real image.

## What can a zero hide?

Open [the partial comparison](coverage.html). The only edit is inside a quoted link destination on line 3. The scanner cannot compare this syntax. Both supported targets agree, so the changed count is zero. The amber panel shows where to inspect the original files. This example uses synthetic text.

    python3 -B review.py partial-a.build changed.build local-review.html

Open [the real source comparison](boards.html) and expand **Inspect excluded lines**. A block counts once at its opening line. Global settings are listed separately in the fingerprint details. The report does not embed the skipped lines. Source links are only available for recognized SHA-256 values. See [BOARDS.md](BOARDS.md) for scope and revisions.

## First run

    python3 -B decision_demo.py

Can a successful check miss the link you care about? The first pair changes the observed destination. The second keeps all files fixed and requires a previously unchecked path. Look for REVIEW, MATCH, MATCH, STOP. Those are responses from the migration command. The demo exits 0 only when all four expected responses are reproduced. No network or SDK is needed. For the full JSON and individual exit codes, use the commands below.

[Replay a saved report against current files](REPLAY.md) to catch a stale result or a changed verdict.

## When does a match cover only part of the input?

Both synthetic buildfiles below change two links. The scanner reads /demo/out, but skips a quoted destination with a space on line 3. The first command exits 0 for the supported link and reports one unsupported source per file. The second stops with exit 2 and no JSON, identifying the omitted declaration.

    python3 -B migration.py partial-a.build partial-b.build migration-matches_after.synthetic.txt --origin synthetic
    python3 -B migration.py partial-a.build partial-b.build migration-matches_after.synthetic.txt --origin synthetic --reject-skips

Use --reject-skips for small controlled fragments. It also stops for unrelated exclusions such as inline blocks in full BSPs. Recognized global settings are allowed. It does not expand the comparison beyond changed explicit links, validate mkifs syntax or prove the listing is complete. Use --require-changed-link as well when a specific path must be checked. Quoting is documented in the [QNX 8.0 mkifs file specification](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html). These fixtures were not built with mkifs.

## Check QNX source files in one command

From the extracted repository, run this once with a new folder name.

    python3 -B pinned_demo.py --fetch board-inputs

This explicitly downloads two public QNX buildfiles from raw.githubusercontent.com at the revisions in [BOARDS.md](BOARDS.md). Both SHA-256 values must match before the new folder is created. Keep downloaded files outside a public commit. No board source is executed. For offline runs with the saved files, omit the download flag.

    python3 -B pinned_demo.py board-inputs

Look for the console change on lines 155 and 122. Only the first section compares real source declarations. The second uses three synthetic observations to show which destination agrees with the new source. Success means the replay behaved as expected. A missing file, a changed revision, a failed download or a failed replay returns 2. If you see a network error, use the manual instructions below.

## One-command tutorial replay

Open [lesson.html](lesson.html) locally after extracting this whole folder. Run the following from this directory. The verifier compares outputs from the bundled programs with the records used by the interactive lesson. It includes deliberate failures where the correct result is a diagnostic.

    python3 -B -I -S check_lesson.py

To inspect a case, try the two commands under “Is the intended link actually being checked?” below. They use identical inputs. Only the second requires the removed path to be checked. This source-folder edition keeps the lesson and examples together without embedding another archive. External references need internet access. The optional QNX capture path is outside the replay.

## Did the console link follow the board change?

Open boards.html and inspect /dev/console. Both public buildfiles contain that path. The Pi 4 declaration on line 155 points to /dev/ser1 and the Pi 5 declaration on line 122 points to /dev/ser10. Compare the two expected destinations with a dumpifs listing in one command. A string match alone cannot prove where an image came from.

## Reproduce offline

Run from the extracted directory. The first command demonstrates a discrepancy and deliberately returns 1. The second returns 0. The tiny example declarations and plain text listings are synthetic.

    python3 -B migration.py demo-a.build demo-b.build migration-matches_before.synthetic.txt --origin synthetic
    python3 -B migration.py demo-a.build demo-b.build migration-matches_after.synthetic.txt --origin synthetic

Run python3 -B demo.py for the inventory check shown in the earlier demo. Run python3 -B -m unittest discover to test the combined source. The recorded demo predates the migration command.

## Is the intended link actually being checked?

Compare the following commands. Both use the same synthetic inputs. The old file contains two links. Only /demo/out appears on both sides with a different destination.

    python3 -B migration.py two.build demo-b.build migration-matches_after.synthetic.txt --origin synthetic
    python3 -B migration.py two.build demo-b.build migration-matches_after.synthetic.txt --origin synthetic --require-changed-link /demo/console

The first command exits 0 for the one matching change and counts one removal. The second exits 2 with a message naming the missing comparison on stderr and no success report. This protects a test that expects a specific migration. Use it only when a destination change is expected. An unchanged link also fails this coverage requirement.

Repeat the flag for several required paths. The check still inspects every supported changed link. A covered link with an absent or different listing entry exits 1, including optional absence. The pinned board replay requires /dev/console explicitly. It checks source declarations against synthetic listings. It cannot establish boot success.

## Reproduce against pinned sources

Download the two raw buildfiles linked in BOARDS.md. The following commands verify both hashes and test three synthetic console destinations. The listings are deliberately incomplete outside the changed-link check. No actual installation fault is alleged.

    python3 -B replay.py rpi4.build rpi5.build
    python3 -B migration_replay.py rpi4.build rpi5.build

## Check an operator-supplied listing

    python3 -B migration.py old.build new.build export.txt --origin operator-supplied

Use plain dumpifs output for a root-mounted image. No buildfile is executed. Exit 0 means every checked link destination matches the new declaration. Exit 1 requests review, including optional absence. Exit 2 means no comparison, including when no changed link is in scope. The output pairs source lines with observed strings and SHA-256 values. Keep reports local when paths are sensitive.

Only a shared target explicitly declared as a link on both sides with a changed literal destination is checked. Other changes and exclusions are counted separately. See INVENTORY.md for parser limits and BOARDS.md for source review instructions.

OpenAI Codex assisted with design, implementation, testing and documentation. The upstream license under third_party applies to the Raspberry Pi 5 excerpt. The original project code is released under the MIT License. Third-party material remains under its upstream license and is excluded from the MIT grant.

## A destination that looks identical

    python3 -B migration.py demo-a.build demo-b.build migration-trailing.synthetic.txt --origin synthetic

The synthetic destination has a final ASCII space (13 bytes). The declared path ends immediately after "second" (12 bytes). Inspect the observed JSON string before its closing quote. Expect other_destination and exit 1. Use migration-matches_after.synthetic.txt for the matching control. Preserve raw listings. Padding or trimming by an editor can change the result. This example tests supplied text only.

## Verify this download

From the extracted folder on macOS, run this before starting a replay.

    shasum -a 256 -c SHA256SUMS

All 67 files should pass. SHA256SUMS covers every packaged file except itself.
It checks the extracted bytes against the bundled manifest. It cannot authenticate the publisher.
The hashes inside validation.json document an earlier inventory experiment and apply only to that snapshot.
