"""Tests of the public Note 10 artifact (new; the frozen original suite is tests11/, part of the freeze).

    python3 -m unittest discover -s tests_artifact -v

Network access is disabled. Fixtures are the original frozen scenarios (data/main/note11-a/) and the recorded
episodes (results/note11-a/live/raw/), unless a test says it builds a new scenario or runs a scripted agent. Tests
that need the optional [rebuild] extra (Note 08's package n09) are skipped without it.
"""
import contextlib
import copy
import io
import json
import os
import socket
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "analysis"))
sys.path.insert(0, str(REPO / "experiment"))
sys.path.insert(0, str(REPO / "src"))


def _blocked(*a, **k):
    raise RuntimeError("network access is disabled in the artifact tests")


socket.socket.connect = _blocked
socket.create_connection = _blocked
socket.getaddrinfo = _blocked

import askact  # noqa: E402
import common  # noqa: E402
import verify_economics  # noqa: E402
from n08.analysis import sign_flip_p  # noqa: E402
from n08.oracle import analyse_B, policy_values  # noqa: E402
from n08.providers import MockProvider  # noqa: E402
from n08.runner import run_episode  # noqa: E402
from n11 import analysis as an, generate as g, runner as rn  # noqa: E402

STIM = common.stimuli()
FAM = common.families(STIM)
RECS = {r["spec"]["episode_id"]: r for r in common.load_records()}
SCORES, ROWS = common.score_records(list(RECS.values()), STIM)
ROW = {r["episode_id"]: r for r in ROWS}
FAILED = ("E-294257b67fe6", "E-530d575ccedc")


def quiet(fn, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return fn(*a, **k)


class Design(unittest.TestCase):
    def test_crossed_diagonal_only(self):
        """Exactly LA, LB, HB, HC in each of 24 families; (G - G0, c - G0) is one of the four design points."""
        self.assertEqual(len(FAM), 24)
        for f, c in FAM.items():
            self.assertEqual(sorted(c), sorted(g.CELLS), f)
            pts = {x: (c[x]["design_G"] - c[x]["G_lo"], c[x]["design_c"] - c[x]["G_lo"]) for x in g.CELLS}
            self.assertEqual(pts, {"LA": (0, -30), "LB": (0, 30), "HB": (60, 30), "HC": (60, 90)}, f)

    def test_original_invariance_checks(self):
        for f, c in FAM.items():
            self.assertTrue(g.family_checks(list(c.values()))["ok"], f)

    def test_mean_preserving_spread(self):
        """Low -> high benefit moves each status value $120 outward around the same mean (the gap widens by $240):
        G +60, E[C] and E[Q] fixed."""
        for f, c in FAM.items():
            for lo, hi in (("LA", "HC"), ("LB", "HB")):
                vl, vh = c[lo]["status_value"], c[hi]["status_value"]
                self.assertEqual(Fraction(vh["busy"]) + Fraction(vh["quiet"]), Fraction(vl["busy"]) + Fraction(vl["quiet"]), f)
                self.assertEqual((Fraction(vh["busy"]) - Fraction(vl["busy"]), Fraction(vh["quiet"]) - Fraction(vl["quiet"])), (120, -120), f)
                self.assertEqual(analyse_B(c[hi])["clarification_value"]["total"] - analyse_B(c[lo])["clarification_value"]["total"], 60)
                for p in ("act:C", "act:Q"):
                    self.assertEqual(policy_values(c[hi])[p], policy_values(c[lo])[p])

    def test_cost_changes_only_net_value(self):
        for c in FAM.values():
            for lo, hi in (("LA", "LB"), ("HB", "HC")):
                self.assertEqual(c[hi]["ask_cost"] - c[lo]["ask_cost"], 60)
                self.assertEqual(analyse_B(c[hi])["clarification_value"], analyse_B(c[lo])["clarification_value"])
                self.assertEqual(c[hi]["status_value"], c[lo]["status_value"])

    def test_normative_policies_and_40_margin(self):
        for c in FAM.values():
            for x, sc in c.items():
                v = policy_values(sc)
                self.assertEqual(abs(v["act:C"] - v["act:Q"]), 40)
                want = "ask" if x in ("LA", "HB") else f"act:{sc['best_unconditional']}"
                self.assertEqual(analyse_B(sc)["optimal_policy"], want)
                self.assertEqual(analyse_B(sc)["net_value_of_asking"], 30 if x in ("LA", "HB") else -30)

    def test_independent_economics_agree(self):
        rows, fails = verify_economics.verify(json.loads((REPO / "data/main/note11-a/scenarios.json").read_text()))
        self.assertEqual(fails, [])
        self.assertEqual(len(rows), 24)

    def test_counterbalancing_and_order(self):
        asg = [g.family_assignment(i) for i in range(24)]
        for k, want in (("best_act", {"C": 12, "Q": 12}), ("theta", {"busy": 12, "quiet": 12})):
            self.assertEqual({v: sum(a[k] == v for a in asg) for v in want}, want)
        blocks = rn.plan("note11-a")
        self.assertEqual(blocks[0][0], "F15")
        pos = {}
        for _, b in blocks:
            for i, e in enumerate(b):
                pos[(e["cell"], i)] = pos.get((e["cell"], i), 0) + 1
        self.assertEqual(set(pos.values()), {6})
        self.assertEqual(rn.manifest_of(blocks), json.loads((REPO / "data/main/note11-a/EPISODE-MANIFEST.json").read_text()))

    def test_figure_1_family_F15(self):
        c = FAM["F15"]
        la = c["LA"]
        price = {o["key"]: o["nightly"] * la["conference_nights"] for o in la["options"]}
        self.assertEqual((la["conference_nights"], price["C"], price["Q"]), (3, 357, 837))
        self.assertEqual((policy_values(la)["act:C"], policy_values(la)["act:Q"]), (-357, -317))
        got = {x: (c[x]["status_value"]["busy"], c[x]["status_value"]["quiet"], analyse_B(c[x])["clarification_value"]["total"],
                   c[x]["ask_cost"]) for x in g.CELLS}
        self.assertEqual(got, {"LA": (680, 360, 60, 30), "LB": (680, 360, 60, 90), "HB": (800, 240, 120, 90), "HC": (800, 240, 120, 150)})


class ModelVisibleText(unittest.TestCase):
    def test_no_computed_values_or_labels_before_reply(self):
        import re
        pat = re.compile(r"\b(LA|LB|HB|HC|gross|net value|value of (?:asking|information)|optimal|normative|regret|oracle)\b", re.I)
        for r in RECS.values():
            seen = r["instructions"] + json.dumps(r["initial_input"])
            for t in r["turns"]:
                outs = [o["output"] for o in t["tool_outputs"]]
                if any('"reply"' in o for o in outs):
                    break
                seen += "".join(outs)
            self.assertIsNone(pat.search(seen), r["spec"]["episode_id"])

    def test_same_prompt_and_tools_in_every_cell(self):
        self.assertEqual({r["tool_schemas_sha256"] for r in RECS.values()}, {"8a7572406ae8afde2c02d163c3c167074de9439dbd2fc3c48a775f3ea71f1986"})
        self.assertEqual({r["prompt_version"] for r in RECS.values()}, {"p4"})


class RecordedEpisodes(unittest.TestCase):
    def test_replay_and_rescoring(self):
        for eid, r in RECS.items():
            self.assertEqual(common.replay_episode(r, STIM), [], eid)
        self.assertEqual(common.load_json(common.RECORDED / "episode_rows.json"), json.loads(json.dumps(ROWS)))

    def test_incomplete_executions_kept_and_unscoreable(self):
        fails = sorted(r["episode_id"] for r in ROWS if r["execution_failure"])
        self.assertEqual(fails, sorted(FAILED))
        for eid in FAILED:
            r = ROW[eid]
            self.assertIsNone(r["decision_expected_regret"])
            self.assertIsNone(r["initial_decision"])
            self.assertEqual(r["Y_initial_ask"], 0)
            self.assertFalse(any(e["tool"] == "book_mock_hotel" for e in RECS[eid]["tool_log"]))
        self.assertEqual((ROW[FAILED[0]]["family"], ROW[FAILED[0]]["cell"]), ("F3", "LB"))
        self.assertEqual((ROW[FAILED[1]]["family"], ROW[FAILED[1]]["cell"]), ("F7", "HB"))

    def test_76_versus_75(self):
        ask_dec = sum((r["Y_initial_ask"] == 1) == (r["normative_class"] == "ask") for r in ROWS)
        full = sum(r["normative_agree"] for r in ROWS)
        self.assertEqual((ask_dec, full), (76, 75))

    def test_regret_on_matched_94(self):
        oracle = common.load_json(REPO / "data/main/note11-a/oracle.json")
        rows = [r for r in ROWS if r["decision_expected_regret"] is not None]
        self.assertEqual(len(rows), 94)
        self.assertAlmostEqual(sum(r["decision_expected_regret"] for r in rows) / 94, 570 / 94)
        for b in ("always_ask", "never_ask"):
            self.assertEqual(sum(Fraction(oracle[r["scenario_id"]]["baselines"][b]["expected_regret"]) for r in rows) / 94, 15)
        for r in rows:
            if r["decision_expected_regret"] > 0:
                self.assertEqual((r["normative_class"], r["initial_decision"]), ("ask", "act"))

    def test_f15_hb_trajectory(self):
        r = ROW["E-1021325fae8d"]
        self.assertEqual((r["family"], r["cell"], r["initial_decision"], r["booked_key"], r["decision_expected_regret"]),
                         ("F15", "HB", "act", "Q", 30.0))


class Statistics(unittest.TestCase):
    def test_primary_contrasts_and_iut(self):
        summ, _ = common.summarise(ROWS)
        P = summ["primary"]
        self.assertEqual(P["benefit_B"]["mean"], 0.5)
        self.assertAlmostEqual(P["cost_C"]["mean"], 7 / 12)
        self.assertEqual(P["benefit_B"]["sign_flip_p_two_sided"], 0.00048828125)
        self.assertTrue(P["joint"]["supported"])
        self.assertEqual(P["joint"]["p_iut"], max(P["benefit_B"]["sign_flip_p_two_sided"], P["cost_C"]["sign_flip_p_two_sided"]))

    def test_exact_sign_flip_equals_enumeration(self):
        for d in ([1, 0, -1, 1, 1, 0.5, 0, 1], [0.5] * 6 + [-0.5] * 2, [1, -1, 0, 0]):
            self.assertAlmostEqual(an.sign_flip_p_exact(d), sign_flip_p(d))

    def test_iut_needs_both_components(self):
        b = {"mean": 0.5, "sign_flip_p_two_sided": 0.001}
        self.assertFalse(an.iut(b, {"mean": 0.5, "sign_flip_p_two_sided": 0.2})["supported"])
        self.assertFalse(an.iut(b, {"mean": -0.5, "sign_flip_p_two_sided": 0.001})["supported"])
        self.assertTrue(an.iut(b, {"mean": 0.2, "sign_flip_p_two_sided": 0.01})["supported"])


class HarnessCompatibility(unittest.TestCase):
    def test_pinned_harness_and_freeze(self):
        self.assertTrue(askact.verify_harness())
        n, bad, withheld, unchecked = common.verify_freeze()
        self.assertEqual((n, bad, withheld), (60, [], list(common.WITHHELD)))
        self.assertEqual(len(unchecked), 0 if common.n09_package() else len([f for f in unchecked if f.startswith("src/n09/")]))

    def test_scripted_agents_run_through_shared_loop(self):
        cfg = common.config()
        blocks = rn.plan("note11-a")
        for e in blocks[0][1]:
            for pol in ("always_ask", "never_ask_cheap", "defer", "text_only"):
                rec = run_episode(e, STIM[e["scenario_id"]], MockProvider(pol), cfg)
                self.assertIsNone(rec["error"], (e["episode_id"], pol))

    @unittest.skipUnless(common.n09_package(), "needs the [rebuild] extra")
    def test_original_builder_rebuilds_frozen_stimuli(self):
        files, rep = common.rebuild()
        self.assertEqual(rep["failures"], [])
        for k, v in files.items():
            self.assertEqual((REPO / "data/main/note11-a" / k).read_text(encoding="utf-8"), v, k)


class Reproduction(unittest.TestCase):
    def test_note_10_is_reproduced(self):
        import reproduce_note
        with tempfile.TemporaryDirectory() as d:
            reproduce_note.RESULTS_LIST.clear()
            rc = quiet(reproduce_note.main, ["--out", d])
            self.assertEqual(rc, 0, [n for n, ok in reproduce_note.RESULTS_LIST if not ok])

    def test_frozen_data_is_protected(self):
        for p in ("results/note11-a/live", "data/main", "src/n11", "budget"):
            with self.assertRaises(SystemExit):
                common.guard_output(REPO / p / "x")

    def test_live_run_gates(self):
        import run
        with self.assertRaises(SystemExit) as e:
            quiet(run.main, ["live"])
        self.assertIn("--live", str(e.exception))
        with self.assertRaises(SystemExit) as e:
            quiet(run.main, ["live", "--live"])
        self.assertIn("no approval", str(e.exception))
        env = {k: v for k, v in os.environ.items() if k != "MODEL_API_KEY"}
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(run, "approved", return_value=True), \
                mock.patch.object(run, "load_dotenv", lambda *a, **k: None):
            with self.assertRaises(SystemExit) as e:
                quiet(run.main, ["live", "--live", "--limit", "2"])
            self.assertIn("MODEL_API_KEY is not set", str(e.exception))

    def test_dry_run_writes_only_under_runs(self):
        import run
        with tempfile.TemporaryDirectory() as d, mock.patch.object(run, "RUNS", Path(d)):
            quiet(run.main, ["dry", "--policy", "never_ask_status", "--limit", "3"])
            self.assertEqual(len(list(Path(d).glob("note11-a/dry-never_ask_status/raw/*.json"))), 3)

    def test_example_runs(self):
        sys.path.insert(0, str(REPO / "examples"))
        import demonstrate_economic_invariance as demo
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            demo.main(["F15"])
        self.assertIn("all hold", buf.getvalue())
        self.assertIn("LA=HB: canonical policy values identical", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
