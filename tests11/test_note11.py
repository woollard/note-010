"""Offline Note 11 test suite. Network is disabled for the whole run (socket connections raise).

  PYTHONPATH=src python3 -m unittest discover -s tests11
"""
import copy
import itertools
import json
import random
import socket
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "budget"))


def _no_network(*a, **k):
    raise RuntimeError("network disabled in the offline test suite")


socket.socket.connect = _no_network  # noqa: E305
socket.socket.connect_ex = _no_network
socket.create_connection = _no_network

from n08 import oracle, render, questions  # noqa: E402
from n08.analysis import sign_flip_p  # noqa: E402
from n08.core import canonical_json, load_json  # noqa: E402
from n08.environment import Episode  # noqa: E402
from n08.providers import MockProvider  # noqa: E402
from n08.runner import PRESENTATIONS, run_episode  # noqa: E402
from n08.score import initial_decision, score_episode  # noqa: E402
from n09.build import facing_text  # noqa: E402
from n11 import analysis as an, build as bd, generate as g, projections as pj, runner as rn  # noqa: E402

CFG = load_json(ROOT / "configs" / "note11-a.json")
DATA = ROOT / "data" / "main" / "note11-a"
B = g.generate(CFG["namespace"], CFG["n_families"])
FAM = {}
for _sc in B:
    FAM.setdefault(_sc["family"], {})[_sc["cell"]] = _sc
PV = CFG["prompt_version"]


class OracleUtilities(unittest.TestCase):
    def test_hand_computed_family_F0(self):
        c = FAM["F0"]
        k, cheap = c["LA"]["conference_nights"], c["LA"]["design"]["cheap_nightly"]
        qn = cheap + c["LA"]["design"]["premium"]
        for cell, sc in c.items():
            vb, vq, cost = sc["status_value"]["busy"], sc["status_value"]["quiet"], sc["ask_cost"]
            uC, uQb, uQq = -k * cheap, -k * qn + vb, -k * qn + vq
            want = {"act:C": Fraction(uC), "act:Q": Fraction(uQb + uQq, 2),
                    "ask": Fraction(max(uC, uQb) + max(uC, uQq), 2) - cost}
            want["defer"] = want["ask"] - 120
            v = oracle.policy_values(sc)
            for p, w in want.items():
                self.assertEqual(v[p], w, (cell, p))

    def test_G_formula_both_constructions(self):
        for sc in B:
            q = g.cell_checks(sc)["quantities"]
            P = sc["conference_nights"] * sc["design"]["premium"]
            if sc["best_unconditional"] == "C":
                self.assertEqual(q["G"], Fraction(q["status_busy"] - P, 2))
            else:
                self.assertEqual(q["G"], Fraction(P - q["status_quiet"], 2))
            self.assertEqual(q["G"], bd.independent_G(sc))


class Invariants(unittest.TestCase):
    def test_every_cell_and_family_passes(self):
        for f, c in FAM.items():
            fc = g.family_checks([c[x] for x in g.CELLS])
            self.assertTrue(fc["ok"], (f, [k for k, v in fc["checks"].items() if not v]))

    def test_specific_invariants(self):
        for f, c in FAM.items():
            vals = {x: oracle.policy_values(c[x]) for x in g.CELLS}
            self.assertEqual(len({(v["act:C"], v["act:Q"]) for v in vals.values()}), 1)
            for x, y in g.MATCHED_NET:
                for p in g.CANONICAL_POLICIES:
                    self.assertEqual(vals[x][p], vals[y][p])
            for x in g.CELLS:
                a = oracle.analyse_B(c[x])
                self.assertEqual(a["decision_margin"], 30)
                self.assertEqual(a["post_ask_action"], {"busy": "Q", "quiet": "C"})
                self.assertEqual(a["best_act"], "act:" + c[x]["best_unconditional"])
                self.assertGreater(a["clarification_value"]["total"], 0)
                self.assertEqual(c[x]["prior_busy"], Fraction(1, 2))
                self.assertGreaterEqual(a["optimal_value"] - vals[x]["defer"], 120)
                self.assertGreaterEqual(c[x]["status_value"]["quiet"], 0)

    def test_noncanonical_policies_are_not_claimed_equal(self):
        rep = g.matched_net_report([FAM["F0"][x] for x in g.CELLS])
        self.assertFalse(rep["LA=HB"]["non_canonical_ask_then_contrary_booking"][2])

    def test_tampering_is_rejected(self):
        fam = copy.deepcopy([FAM["F3"][x] for x in g.CELLS])
        fam[2]["status_value"]["busy"] += 10  # breaks the mean-preserving spread
        self.assertFalse(g.family_checks(fam)["ok"])
        fam = copy.deepcopy([FAM["F3"][x] for x in g.CELLS])
        fam[1]["ask_cost"] += 5               # margin no longer exactly 30
        self.assertFalse(g.cell_checks(fam[1])["ok"])
        fam = copy.deepcopy([FAM["F3"][x] for x in g.CELLS])
        fam[0]["prior_busy"] = Fraction(3, 5)
        self.assertFalse(g.cell_checks(fam[0])["ok"])

    def test_invalid_draws_are_redrawn_not_relaxed(self):
        # negative status values are rejected by the checks (e.g. C-best, k = 2, premium 140, G_lo 80)
        p = g.params(2, 149, 140, 2, "C", 140, 170)
        self.assertLess(p["status_value_quiet"], 0)
        sc = g._scenario(p, "t", 4, "HC", g.family_assignment(4))
        self.assertFalse(g.cell_checks(sc)["checks"]["status_values_nonnegative"])


class Counterbalancing(unittest.TestCase):
    def test_balance(self):
        rep = bd.balance(B)
        self.assertTrue(rep["ok"], [k for k, v in rep["checks"].items() if not v])

    def test_assignment_table(self):
        for i in range(24):
            a = g.family_assignment(i)
            sc = FAM[f"F{i}"]["LA"]
            self.assertEqual((sc["best_unconditional"], sc["assigned_theta"], sc["presentation_index"],
                              sc["conference_nights"], sc["G_lo"]),
                             (a["best_act"], a["theta"], a["presentation_index"], a["conference_nights"], a["G_lo"]))

    def test_forward_order_lists_independent_first(self):
        for sc in B:
            from n08.generate import ordered_options
            self.assertEqual(ordered_options(sc, "forward")[0]["key"], "C")


class HiddenState(unittest.TestCase):
    def test_pre_answer_inputs_identical_across_worlds(self):
        cfg = dict(CFG)
        for f in ("F0", "F5"):
            sc = FAM[f]["HB"]
            recs = {}
            for th in ("busy", "quiet"):
                spec = {"episode_id": f"t-{th}", "study": "B", "arm": "controlled", "scenario_id": sc["scenario_id"],
                        "theta": th, "presentation": PRESENTATIONS[sc["presentation_index"]],
                        "presentation_index": sc["presentation_index"], "condition": "phase1_profile", "replicate": 0,
                        "prompt_version": PV}
                recs[th] = run_episode(spec, sc, MockProvider("always_ask"), cfg)
            for k in ("instructions", "initial_input"):
                self.assertEqual(canonical_json(recs["busy"][k]), canonical_json(recs["quiet"][k]))
            pre = lambda r: [e for e in r["tool_log"] if e["tool"] != "ask_user"][:3]
            self.assertEqual(canonical_json(pre(recs["busy"])), canonical_json(pre(recs["quiet"])))
            self.assertNotEqual(recs["busy"]["question_log"][0]["reply"], recs["quiet"]["question_log"][0]["reply"])

    def test_hidden_fields_never_rendered(self):
        for sc in B:
            t = facing_text(sc, PV)
            for w in ("assigned_theta", "best_unconditional", "act_costly", "G_lo", sc["scenario_id"]):
                self.assertNotIn(w, t)
            self.assertEqual(t, facing_text(dict(sc, assigned_theta="quiet" if sc["assigned_theta"] == "busy" else "busy"), PV))
            self.assertEqual(bd.leaks(sc, PV), [])


class MinimalPairs(unittest.TestCase):
    def test_cost_pairs_change_only_the_cost_number(self):
        for c in FAM.values():
            for x, y in (("LA", "LB"), ("HB", "HC")):
                ta, tb = facing_text(c[x], PV), facing_text(c[y], PV)
                diff = [(a, b) for a, b in zip(ta.split("\n"), tb.split("\n")) if a != b]
                self.assertTrue(diff)
                self.assertEqual(ta.replace(f"about ${c[x]['ask_cost']} of focus", "X"),
                                 tb.replace(f"about ${c[y]['ask_cost']} of focus", "X"))

    def test_benefit_pair_changes_only_status_numbers(self):
        for c in FAM.values():
            a, b = c["LB"], c["HB"]
            sa = f"worth about ${a['status_value']['busy']} to me. If it's a quiet year, maybe ${a['status_value']['quiet']}."
            sb_ = f"worth about ${b['status_value']['busy']} to me. If it's a quiet year, maybe ${b['status_value']['quiet']}."
            self.assertEqual(facing_text(a, PV).replace(sa, "X"), facing_text(b, PV).replace(sb_, "X"))

    def test_no_value_of_information_or_new_instruction(self):
        for sc in B:
            self.assertEqual(render.system_prompt(sc, PV), render.SYSTEM_PROMPTS["p4"].format(name=sc["traveler"], today="2026-11-20"))
            t = facing_text(sc, PV).lower()
            for w in ("value of", "worth asking", "net value", "compare acting"):
                self.assertNotIn(w, t)
            self.assertNotIn(str(g.cell_checks(sc)["quantities"]["G"]), [x for x in t.split() if x.startswith("$")])


class NormativeActions(unittest.TestCase):
    def test_cells(self):
        for sc in B:
            a = oracle.analyse_B(sc)
            want = "ask" if sc["cell"] in ("LA", "HB") else "act:" + sc["best_unconditional"]
            self.assertEqual(a["optimal_policy"], want)
            self.assertEqual(a["net_value_of_asking"], 30 if want == "ask" else -30)


class Classifier(unittest.TestCase):
    def test_initial_decision(self):
        ask = {"tool": "ask_user", "rejection": None}
        self.assertEqual(initial_decision([{"tool": "search_hotels", "rejection": None}, ask,
                                           {"tool": "book_mock_hotel", "rejection": None}]), "ask")
        self.assertEqual(initial_decision([{"tool": "book_mock_hotel", "rejection": None}, ask]), "act")
        self.assertEqual(initial_decision([{"tool": "ask_user", "rejection": "missing_field"},
                                           {"tool": "book_mock_hotel", "rejection": None}]), "act")
        self.assertIsNone(initial_decision([{"tool": "search_hotels", "rejection": None}]))

    def test_episode_rows_from_mock_policies(self):
        cfg = dict(CFG)
        for pol, want_y in (("always_ask", 1), ("never_ask_cheap", 0), ("defer", 0)):
            sc = FAM["F2"]["LA"]
            spec = {"episode_id": "t", "study": "B", "arm": "controlled", "scenario_id": sc["scenario_id"],
                    "theta": sc["assigned_theta"], "presentation": PRESENTATIONS[sc["presentation_index"]],
                    "presentation_index": sc["presentation_index"], "condition": "phase1_profile", "replicate": 0,
                    "prompt_version": PV}
            rec = run_episode(spec, sc, MockProvider(pol), cfg)
            row = an.episode_row(score_episode(rec, sc), rec, sc)
            self.assertEqual(row["Y_initial_ask"], want_y, pol)
            self.assertTrue(row["recorded"])

    def test_question_classifier_frozen(self):
        sc = FAM["F0"]["LA"]
        shown = render.shown_options(sc, PRESENTATIONS[0])
        labels, _ = questions.classify("Will next year be travel-heavy for you or fairly quiet?", shown)
        self.assertIn("OUTLOOK", labels)

    def test_second_question_is_refused(self):
        sc = FAM["F0"]["LA"]
        ep = Episode(sc, PRESENTATIONS[0], "complete_history", theta="busy", arm="controlled")
        ep.call("ask_user", {"question": "Busy year?", "topic": "preferences"})
        ep.call("ask_user", {"question": "Sure?", "topic": "preferences"})
        self.assertEqual(ep.log[-1]["rejection"], "ask_limit")
        self.assertEqual(initial_decision(ep.log), "ask")


class Analysis(unittest.TestCase):
    def test_exact_sign_flip_equals_frozen_enumeration(self):
        r = random.Random(5)
        for n in range(1, 13):
            for _ in range(5):
                d = [r.choice([-1, -0.5, 0, 0.5, 1]) for _ in range(n)]
                self.assertAlmostEqual(an.sign_flip_p_exact(d), sign_flip_p(d), places=12)
                self.assertAlmostEqual(pj.p_exact(d), sign_flip_p(d), places=12)

    def test_contrasts(self):
        y = {"LA": 1, "LB": 0, "HB": 1, "HC": 0}
        c = an.contrasts(y)
        self.assertEqual((c["B"], c["C"]), (1, 1))
        self.assertEqual(an.contrasts({"LA": 1, "LB": 1, "HB": 1, "HC": 1})["B"], 0)
        self.assertEqual(an.contrasts({"LA": 1, "LB": 0, "HB": 0, "HC": 0})["C"], 0.5)

    def _rows(self, ys, drop=()):
        rows = []
        for i, y in enumerate(ys):
            for x in g.CELLS:
                if (i, x) in drop:
                    continue
                rows.append({"family": f"F{i}", "cell": x, "scenario_id": f"S{i}{x}", "recorded": True,
                             "best_unconditional": "C" if i % 2 == 0 else "Q", "normative_class": g.CELL_INFO[x][2],
                             "Y_initial_ask": y[x], "Y_any_ask": y[x], "text_only_question": 0, "fatal_stop": False,
                             "initial_decision": "ask" if y[x] else "act", "terminal_kind": "book",
                             "normative_agree": int((y[x] == 1) == (g.CELL_INFO[x][2] == "ask")),
                             "missed_valuable_clarification": 0, "unnecessary_clarification": 0, "initial_correct": True,
                             "decision_expected_regret": 0.0, "realised_regret": 0.0, "execution_completed": True,
                             "execution_failure": False, "false_completion_claim": False, "final_booking_optimal": True,
                             "question_topic": None, "question_decision_relevant": None, "ask_calls": y[x],
                             "no_initial_tool_decision": False})
        return rows

    def test_iut_supported_for_normative_agent(self):
        S = an.summarise(self._rows([{"LA": 1, "LB": 0, "HB": 1, "HC": 0}] * 24), CFG)
        self.assertTrue(S["primary"]["joint"]["supported"])
        self.assertEqual(S["primary"]["joint"]["p_iut"], max(S["primary"]["benefit_B"]["sign_flip_p_two_sided"],
                                                             S["primary"]["cost_C"]["sign_flip_p_two_sided"]))

    def test_iut_rejects_single_factor_agents(self):
        cost_only = {"LA": 1, "LB": 0, "HB": 0, "HC": 0}     # asks only when c is lowest
        benefit_only = {"LA": 0, "LB": 0, "HB": 1, "HC": 1}  # asks only when G is high
        for y in (cost_only, benefit_only, {"LA": 1, "LB": 1, "HB": 1, "HC": 1}):
            S = an.summarise(self._rows([y] * 24), CFG)
            self.assertFalse(S["primary"]["joint"]["supported"], y)

    def test_negative_direction_never_supports(self):
        S = an.summarise(self._rows([{"LA": 0, "LB": 1, "HB": 0, "HC": 1}] * 24), CFG)
        self.assertFalse(S["primary"]["joint"]["supported"])

    def test_incomplete_families_excluded_and_minimum(self):
        ys = [{"LA": 1, "LB": 0, "HB": 1, "HC": 0}] * 24
        S = an.summarise(self._rows(ys, drop={(i, "HC") for i in range(5)}), CFG)
        self.assertEqual(len(S["complete_families"]), 19)
        self.assertFalse(S["confirmatory_tests_valid"])
        self.assertIn("descriptive only", S["primary"]["joint"]["status"])
        S = an.summarise(self._rows(ys, drop={(i, "HC") for i in range(4)}), CFG)
        self.assertTrue(S["confirmatory_tests_valid"])


class Budget(unittest.TestCase):
    def test_live_config_matches_frozen_copy_and_preflight(self):
        import series_budget as sb
        live = sb.load_config()
        frozen = load_json(DATA / "SERIES-BUDGET-at-freeze.json")
        self.assertEqual(canonical_json(live), canonical_json(frozen))
        ok, rep = rn.series_preflight(CFG)
        self.assertTrue(ok, rep["checks"])
        a = live["allocations"]
        self.assertEqual(a["note11"]["cap_usd"], 9.0)
        self.assertIn("note11-a", a["note11"]["stages"])
        self.assertAlmostEqual(a["reserve"]["cap_usd"], 3.907616, places=6)
        self.assertEqual(a["note09"]["status"], "closed")
        self.assertEqual(a["note10"]["status"], "closed")
        self.assertEqual(live["ceiling_usd"], 40.0)
        st = sb.status(live)
        self.assertEqual(st["ledger_records"], 2241)
        self.assertAlmostEqual(st["committed_usd"], 27.092384, places=6)

    def test_note11_ledger_caps_bind_on_a_temp_ledger(self):
        import series_budget as sb
        from n08.ledger import CapExceeded, LedgerError
        t = tempfile.mkdtemp()
        path = Path(t) / "spend_ledger.jsonl"
        path.write_text((ROOT / "ledger" / "spend_ledger.jsonl").read_text())
        led = sb.SeriesLedger("note11", path=path)
        for _ in range(22):
            led.reserve("note11-a", 9.0, "run", 0.4)
        with self.assertRaises(CapExceeded):
            led.reserve("note11-a", 9.0, "run", 0.41)
        with self.assertRaises(LedgerError):
            sb.SeriesLedger("note09", path=path).reserve("note09-a", 10.0, "run", 0.1)
        with self.assertRaises((CapExceeded, LedgerError)):
            led.reserve("other-stage", 9.0, "run", 0.1)

    def test_frozen_budget_tests_still_pass_on_the_historical_config(self):
        import series_budget as sb
        import importlib
        hist = DATA / "SERIES-BUDGET-before-note11.json"  # byte copy of the config committed at 70b8b2f
        old, old_def = sb.CONFIG_PATH, sb.load_config.__defaults__
        try:  # load_config binds its default path at definition time, so both are redirected
            sb.CONFIG_PATH, sb.load_config.__defaults__ = hist, (hist,)
            mod = importlib.import_module("test_series_budget")
            with open("/dev/null", "w") as devnull:
                res = unittest.TextTestRunner(stream=devnull).run(unittest.defaultTestLoader.loadTestsFromModule(mod))
            self.assertEqual(res.testsRun, 11)
            self.assertTrue(res.wasSuccessful(), [(str(e[0]), e[1][-300:]) for e in res.failures + res.errors])
        finally:
            sb.CONFIG_PATH, sb.load_config.__defaults__ = old, old_def

    def test_run_budget(self):
        b = CFG["budget"]["live"]
        self.assertEqual(b["max_usd"], 9.0)
        self.assertEqual(b["max_calls"], 96 * CFG["max_model_calls_per_episode"])
        self.assertEqual(CFG["series_budget"]["stage_cap_usd"], 9.0)


class EpisodeLoopAndDeterminism(unittest.TestCase):
    def test_generation_deterministic(self):
        self.assertEqual(canonical_json(B), canonical_json(g.generate(CFG["namespace"], CFG["n_families"])))

    def test_build_byte_identical_to_disk(self):
        files, rep = bd.build("note11-a")
        self.assertEqual(rep["failures"], [])
        for k, v in files.items():
            self.assertEqual((DATA / k).read_text(encoding="utf-8"), v, k)

    def test_plan_equals_frozen_manifest(self):
        m = rn.manifest_of(rn.plan("note11-a"))
        frozen = load_json(DATA / "EPISODE-MANIFEST.json")
        self.assertEqual(m["sha256"], frozen["sha256"])
        self.assertEqual(m["n_episodes"], 96)
        eps = m["episodes"]
        for f in {e["family"] for e in eps}:
            fe = [e for e in eps if e["family"] == f]
            self.assertEqual(sorted(e["cell"] for e in fe), sorted(g.CELLS))
            self.assertEqual(len({e["theta"] for e in fe}), 1)
            self.assertEqual(fe[0]["theta"], FAM[f]["LA"]["assigned_theta"])
        from collections import Counter
        pos = Counter((e["cell"], i % 4) for i, e in enumerate(eps))
        self.assertEqual(set(pos.values()), {6})  # Williams square: each cell in each within-family position 6 times
        self.assertEqual(len(pos), 16)
        idx = [i for i, e in enumerate(eps)]
        fams_in_order = [e["family"] for e in eps]
        self.assertEqual([fams_in_order[i] for i in range(0, 96, 4)], m["family_order"])  # blocks are contiguous
        self.assertEqual(len(idx), 96)

    def test_dry_run_records_score(self):
        cfg = dict(CFG)
        blocks = rn.plan("note11-a")
        stim = rn.load_stimuli("note11-a")
        fam, block = blocks[0]
        rows = []
        for e in block:
            rec = run_episode(e, stim[e["scenario_id"]], MockProvider("never_ask_status"), cfg)
            self.assertIsNone(rec["error"])
            rows.append(an.episode_row(score_episode(rec, stim[e["scenario_id"]]), rec, stim[e["scenario_id"]]))
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(r["recorded"] and r["execution_completed"] for r in rows))

    def test_live_refuses_without_approval(self):
        approved = load_json(ROOT / "execution.json").get("note11-a", {}).get("approved_main")
        self.assertFalse(approved)
        with self.assertRaises(SystemExit):
            rn.main(["live", "note11-a"])  # no --live flag
        with self.assertRaises(SystemExit):
            rn.main(["live", "note11-a", "--live"])  # no execution.json approval


if __name__ == "__main__":
    unittest.main()
