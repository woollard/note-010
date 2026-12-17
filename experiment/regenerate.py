#!/usr/bin/env python3
"""Regenerate the note11-a scenario population with the original generator and builder (no model calls).

    pip install -e '.[rebuild]'                                          # once: the builder needs Note 08's n09
    python3 experiment/regenerate.py                                     # rebuild the frozen population and compare
    python3 experiment/regenerate.py --namespace my-study                # a NEW population -> runs/scenarios/my-study/

The builder is the original n11.build.build:
  * seeded generation (n11.generate): family i is drawn from n08.core.rng(namespace, "N11-family", i), so the namespace
    (note11-a) is the only seed; the family's best unconditional hotel, hidden world, presentation and stay length
    follow n11.generate.family_assignment(i) (balanced over 24 families); the four cells LA, LB, HB, HC share prices,
    stay, prior and the mean status value and differ only in the spread of the two status values and the stated cost;
  * the original validator: the exact per-cell and per-family invariants (n11.generate.cell_checks, family_checks;
    Fractions), the shared oracle's policies and margins, counterbalancing, and the leakage scan of all model-facing
    text (rendered through n09.build.facing_text, which is why the [rebuild] extra is needed).
The builder writes scenarios.json, oracle.json, validation_report.json, CELLS.md, RENDERED-FAMILIES.md and
manifest.json. For the frozen population every file is compared byte for byte with data/main/note11-a/. Output goes
to runs/scenarios/<namespace>/ and never touches data/main/note11-a/. --families is limited to 24, the size of the
design's counterbalancing (stay length is indexed by i // 8); other sizes build but are reported as unbalanced.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))
import common  # noqa: E402
from common import REPO, RUNS, STUDY, guard_output  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--namespace", help="a new population (any name other than note11-a)")
    ap.add_argument("--families", type=int, default=24, choices=range(1, 25), metavar="1..24")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.namespace is None and a.families != 24:
        ap.error("--families needs --namespace (the frozen population is fixed)")
    if a.namespace == STUDY:
        ap.error("note11-a is the frozen population; run without --namespace to rebuild it")
    name = a.namespace or STUDY
    if a.namespace:
        cfg = common.config()
        cfg.update({"set": name, "namespace": name, "n_families": a.families})
        files, rep = common.rebuild(name, cfg)
    else:
        files, rep = common.rebuild()
        frozen = REPO / "data" / "main" / STUDY
        same = [k for k in files if (frozen / k).read_text(encoding="utf-8") == files[k]]
        print(f"{STUDY}: {len(same)}/{len(files)} files byte-identical to data/main/{STUDY}/")
    out = guard_output(a.out or RUNS / "scenarios" / name)
    out.mkdir(parents=True, exist_ok=True)
    for k, v in files.items():
        (out / k).write_text(v, encoding="utf-8")
    print(json.dumps({"scenarios": len(json.loads(files["scenarios.json"])), "cell_counts": rep["cell_counts"],
                      "validation_failures": rep["failures"]}, indent=1))
    print(f"wrote {len(files)} files to {out.relative_to(REPO) if out.is_relative_to(REPO) else out}")
    return 1 if rep["failures"] else 0


if __name__ == "__main__":
    sys.exit(main())
