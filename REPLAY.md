# Is this report still current?

Use a fresh folder. These commands run locally with Python 3.9+ and synthetic fixtures. Choose a new output name if saved.json exists.

    set -C
    python3 -B migration.py demo-a.build demo-b.build migration-matches_after.synthetic.txt --origin synthetic > saved.json
    python3 -B replay_report.py saved.json demo-a.build demo-b.build migration-matches_after.synthetic.txt --origin synthetic
    python3 -B replay_report.py saved.json demo-a.build demo-b.build migration-matches_before.synthetic.txt --origin synthetic

The first replay prints REPRODUCED: MATCH (exit 0). The second stops with exit 2. The old report would point to the new destination while the replacement listing still points to the old one. Inspect the changed fields before using a saved decision.

A faithfully repeated discrepancy prints REPRODUCED: REVIEW (exit 1). Exit 2 means the report differs or the comparison could not run. Even a line ending change in a source or listing changes its byte digest. JSON key order and formatting do not matter.

Choose --origin yourself. Repeat the required paths with --require-changed-link. Use --reject-skips to rerun with strict coverage. A replay now compares the recorded reject_skips flag with your selection. Try this fourth command after the first two. Even on clean fixtures the policy change stops replay with exit 2.

    python3 -B replay_report.py saved.json demo-a.build demo-b.build migration-matches_after.synthetic.txt --origin synthetic --reject-skips

Keep older reports as historical evidence. If the flag is missing, generate a new report from the original inputs under the intended policy and a new filename. Never add the flag by hand. The flag is an unsigned declaration. Compare against independently retained inputs. This reruns the same engine, so a shared parser error can reproduce. It cannot authenticate who produced a report, verify the declared origin, or establish a successful boot.
