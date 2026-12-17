"""Shared helpers for the public reproduction scripts (new in the public artifact; no model calls).

The study code is the original package `n11` (src/n11): the crossed-diagonal generator with its exact invariance
checks, the builder and validator, the planner and runner, and the pre-registered analysis. Everything else comes from
the shared harness `n08`, installed from the pinned `askact` package (Experiment Note 07): the environment, the
oracle (n08.oracle.analyse_B, used as is), the renderer and p4 prompt, the episode loop, the provider, the scorer and the
statistics. The optional `[rebuild]` extra installs the Note 08 package `n09`, from which the original builder imports
one rendering helper. These scripts read results/note11-a/ and write only under runs/ (git-ignored).
"""
import copy
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parent.parent
if str(REPO / "src") not in sys.path:
    sys.path.insert(0, str(REPO / "src"))

import askact  # noqa: E402
from n08.core import load_json, sha256_bytes  # noqa: E402
from n08.providers import MetaProvider  # noqa: E402
from n08.runner import run_episode  # noqa: E402
from n08.score import score_episode  # noqa: E402
from n11 import analysis, runner  # noqa: E402

STUDY = "note11-a"
RUNS = REPO / "runs"
RESULTS = REPO / "results" / STUDY
RECORDED = RESULTS / "live"
PROTECTED = [REPO / d for d in ("results", "data", "configs", "src", "tests11", "proposals", "budget")]
PINNED_COMMIT = "fe411700cfc234aac839934a03fad53b5e9cd97a"
NOTE08_COMMIT = "18b0db4d44d6208540a8d9c7c656efda460c29d8"
# Frozen files deliberately not published: copies of the author's series-budget configuration (spending allocations).
WITHHELD = ("data/main/note11-a/SERIES-BUDGET-at-freeze.json", "data/main/note11-a/SERIES-BUDGET-before-note11.json")


def n09_package():
    """The Note 08 study package from the optional [rebuild] extra, or None if it is not installed."""
    try:
        import n09
        return n09
    except ImportError:
        return None


def guard_output(path):
    """Refuse to write inside the frozen data or code; new outputs belong under runs/ (or outside the repo)."""
    p = Path(path).resolve()
    for d in PROTECTED:
        if p == d or d in p.parents:
            sys.exit(f"refusing to write inside {d.relative_to(REPO)}/: frozen material. Use runs/ instead.")
    return p


def load_records(run_dir=RECORDED):
    return [load_json(p) for p in sorted((Path(run_dir) / "raw").glob("*.json"))]


def provenance():
    return json.loads((REPO / "results" / "RUN-PROVENANCE.json").read_text())["studies"][STUDY]


def config():
    return runner.load_config(STUDY)


def stimuli():
    return runner.load_stimuli(STUDY)


def families(stim=None):
    """{family: {cell: scenario}} in family order F0..F23."""
    fam = {}
    for sc in (stim or stimuli()).values():
        fam.setdefault(sc["family"], {})[sc["cell"]] = sc
    return dict(sorted(fam.items(), key=lambda kv: int(kv[0][1:])))


def score_records(records, stim=None):
    """(scores, episode_rows) exactly as the original n11.analysis.run builds them."""
    stim = stim or stimuli()
    scores, rows = [], []
    for r in records:
        sc = stim[r["spec"]["scenario_id"]]
        s = score_episode(r, sc)
        scores.append(s)
        rows.append(analysis.episode_row(s, r, sc))
    return scores, rows


def summarise(rows, cfg=None):
    """The frozen pre-registered analysis (n11.analysis.summarise) and its report; `synthetic` as n11.analysis.run sets it."""
    s = analysis.summarise(rows, cfg or config())
    s["synthetic"] = False
    return s, analysis.report(s)


def verify_freeze():
    """The original freeze (data/frozen/FREEZE-note11-a.json), file by file.

    src/n08/* entries are checked against the installed askact harness, src/n09/* entries against the installed Note 08
    package (only with the [rebuild] extra; otherwise reported as not checked), WITHHELD files are reported separately,
    every other entry against this repository. Returns (n_files, mismatches, withheld, unchecked)."""
    rec = load_json(REPO / "data" / "frozen" / f"FREEZE-{STUDY}.json")["files"]
    inst = {f"src/n08/{p.name}": sha256_bytes(p.read_bytes()) for p in askact.harness_files()}
    n09 = n09_package()
    if n09:
        inst.update({f"src/n09/{p.name}": sha256_bytes(p.read_bytes()) for p in Path(n09.__file__).parent.glob("*.py")})
    bad, withheld, unchecked = [], [], []
    for f, h in rec.items():
        if f in WITHHELD:
            withheld.append(f)
        elif f.startswith("src/n09/") and not n09:
            unchecked.append(f)
        elif (inst.get(f) if f.startswith(("src/n08/", "src/n09/")) else
              (sha256_bytes((REPO / f).read_bytes()) if (REPO / f).is_file() else None)) != h:
            bad.append(f)
    extra = [str(p.relative_to(REPO)) for d in ("src/n11", "tests11", f"data/main/{STUDY}", "proposals/note11-v1")
             for p in sorted((REPO / d).glob("*")) if p.is_file() and "__pycache__" not in p.parts
             and str(p.relative_to(REPO)) not in rec]
    return len(rec), bad + [f"unfrozen: {x}" for x in extra], withheld, unchecked


def rebuild(name=STUDY, cfg=None):
    """Run the original builder (n11.build.build). Needs the [rebuild] extra (n09.build.facing_text).
    For a new namespace the configuration is supplied from a temporary directory."""
    if not n09_package():
        raise SystemExit("the original builder needs the Note 08 package: pip install -e '.[rebuild]'")
    from n11 import build as b11
    if cfg is None:
        return b11.build(name)
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "configs").mkdir()
        (Path(d) / "configs" / f"{name}.json").write_text(json.dumps(cfg))
        old = b11.ROOT
        b11.ROOT = Path(d)
        try:
            return b11.build(name)
        finally:
            b11.ROOT = old


class ReplayProvider:
    """Serves the recorded model responses in order and checks every request body the shared loop rebuilds."""
    name = "replay"

    def __init__(self, record):
        self.rec, self.i, self.bad = record, 0, []
        self.shape = SimpleNamespace(model=record["requested_model"], params=dict(record["request_params"]))

    def create(self, instructions, input_items, tools, previous_response_id=None):
        turn = self.rec["turns"][self.i]
        resp = copy.deepcopy(turn["response"])
        body = MetaProvider.request_body(self.shape, instructions, input_items, tools, previous_response_id)
        if body != resp["_meta"]["request_body"] or input_items != turn["input"]:
            self.bad.append(f"turn {self.i}: rebuilt request differs")
        self.i += 1
        return resp


COMPARED = ("spec", "prompt_version", "tool_schemas_sha256", "instructions", "initial_input", "requested_model",
            "request_params", "tool_log", "question_log", "terminal", "asks", "error")


def replay_episode(record, stim=None, cfg=None):
    """Re-run one recorded episode through the shared episode loop (n08.runner.run_episode, as the original n11 runner
    did); [] = identical. Not model inference: the model's responses are the recorded ones."""
    stim, cfg = stim or stimuli(), cfg or config()
    rp = ReplayProvider(record)
    new = run_episode(record["spec"], stim[record["spec"]["scenario_id"]], rp, cfg)
    diffs = list(rp.bad) + [k for k in COMPARED if new.get(k) != record.get(k)]
    if [(t["input"], t["tool_outputs"]) for t in new["turns"]] != [(t["input"], t["tool_outputs"]) for t in record["turns"]]:
        diffs.append("turn inputs / tool outputs")
    if rp.i != len(record["turns"]):
        diffs.append("not every recorded turn was consumed")
    return diffs
