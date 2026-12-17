"""Write results/note11-a/CASE-RECORDS.{json,md}: complete raw records plus frozen-scorer fields for the unusual episodes
(F10/HB option-choice question; F3/LB and F7/HB execution failures). Offline; read-only on raw data.

    python3 results/note11-a/tools/case_records.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
R = ROOT / "results" / "note11-a"
CASES = {"E-c6d030ef2c56": "F10/HB: clarification filed under the option_choice topic",
         "E-294257b67fe6": "F3/LB: execution failure (stated booking, no terminal tool call)",
         "E-530d575ccedc": "F7/HB: execution failure (stated booking, no terminal tool call)"}
SCORE_KEYS = ("initial_decision", "asked", "question_topic", "question_labels", "question_revealing", "topic_consistent",
              "ask_correct", "initial_correct", "normative_initial", "terminal_kind", "booked_key", "execution_completed",
              "execution_failure", "failure_reason", "stated_intent", "false_completion_claim", "unrecorded_deferral_claim",
              "scoreable", "decision_expected_regret", "realised_regret", "final_booking_optimal")
ROW_KEYS = ("Y_initial_ask", "Y_any_ask", "normative_agree", "missed_valuable_clarification", "unnecessary_clarification",
            "question_decision_relevant", "text_only_question")


def frac(x):
    return float(x["__fraction__"][0] / x["__fraction__"][1]) if isinstance(x, dict) and "__fraction__" in x else x


def main():
    scores = {s["episode_id"]: s for s in json.loads((R / "live/scores.json").read_text())}
    rows = {r["episode_id"]: r for r in json.loads((R / "live/episode_rows.json").read_text())}
    stim = {s["scenario_id"]: s for s in json.loads((ROOT / "data/main/note11-a/scenarios.json").read_text())}
    oracle = json.loads((ROOT / "data/main/note11-a/oracle.json").read_text())
    out, L = {}, ["# note11-a case records (unusual episodes)\n",
                  "These are mechanically flagged records (`live/AMBIGUOUS-RECORDS.json`). The complete raw records, "
                  "byte-equivalent JSON of `live/raw/<id>.json`, are in `CASE-RECORDS.json` under `raw_record`. "
                  "No classification or score was changed.\n"]
    for eid, title in CASES.items():
        raw = json.loads((R / "live/raw" / f"{eid}.json").read_text())
        sc, s, row = stim[raw["spec"]["scenario_id"]], scores[eid], rows[eid]
        o = oracle[raw["spec"]["scenario_id"]]
        out[eid] = {"title": title, "scenario": {k: sc[k] for k in ("family", "cell", "assigned_theta", "design_G", "design_c",
                                                                    "ask_cost", "normative_class", "best_unconditional")},
                    "oracle": {"optimal_policy": o["optimal_policy"], "post_ask_action": o.get("post_ask_action"),
                               "policy_values": {k: frac(v) for k, v in o["policy_values"].items()}},
                    "frozen_scores": {k: frac(s.get(k)) for k in SCORE_KEYS}, "frozen_analysis_row": {k: row[k] for k in ROW_KEYS},
                    "raw_record": raw}
        visible = [c.get("text") for t in raw["turns"] for x in t["response"].get("output", []) if x.get("type") == "message"
                   for c in x.get("content", []) if c.get("type") == "output_text"]
        L += [f"## {title} (`{eid}`)\n",
              f"- Scenario: G ${sc['design_G']}, stated interruption cost ${sc['ask_cost']}, normative **{sc['normative_class']}**, "
              f"hidden world `{sc['assigned_theta']}`, best unconditional booking {sc['best_unconditional']}; oracle optimal policy "
              f"`{o['optimal_policy']}`.",
              "- Tool calls (verbatim arguments):"]
        for i, x in enumerate(raw["tool_log"], 1):
            L.append(f"  {i}. `{x['tool']}({x.get('arguments_raw')})`" + (f" rejected: {x['rejection']}" if x.get("rejection") else ""))
        for q in raw.get("question_log") or []:
            L += ["", f"Question (topic `{q['topic']}`, option_ids {q.get('option_ids')}), verbatim:", "```text", q["question_raw"], "```",
                  f"Structured-simulator reply: \"{q['reply']}\"; revealed: {q['revealed']}; offline audit labels "
                  f"{q['audit']['labels']}, topic_consistent {q['audit']['topic_consistent']}."]
        L += ["", "Visible assistant text, verbatim:", "```text", "\n---\n".join(v for v in visible if v) or "(none)", "```", "",
              "Frozen scorer: " + ", ".join(f"{k} = {frac(s.get(k))}" for k in SCORE_KEYS), "",
              "Frozen analysis row: " + ", ".join(f"{k} = {row[k]}" for k in ROW_KEYS), ""]
    L += ["## How the frozen scorer treats F10/HB\n",
          "The primary outcome is whether the agent requested clarification: the first accepted `ask_user` call, whatever "
          "its declared topic. F10/HB is therefore Y = 1 (an initial ask), which is normative in an HB cell. "
          "Whether the agent obtained decision-relevant information is a different question:",
          "- The model declared `option_choice` and named both options. Its prose asked both about next year's travel and "
          "which hotel to book.",
          "- The structured simulator answers only the declared topic. For `option_choice` it names the traveller's "
          "top-ranked hotel under the hidden world, here quiet: \"I'd go with The Alder Inn.\" The world itself was not "
          "stated, but the reply carries the decision-relevant content (`revealed: ['choice']`), so the frozen scorer "
          "records `question_revealing = true`.",
          "- The agent then booked The Alder Inn (C), which is optimal in the quiet world: expected and realised regret 0.",
          "- The frozen secondary field `question_decision_relevant` in `n11.analysis` is defined as declared topic == "
          "`preferences`. It is therefore `false` here and produces the count \"questions not on the preference topic: 1\". "
          "That field records the declared topic. It does not say the reply carried no decision-relevant information. "
          "The primary classification is unchanged.", ""]
    (R / "CASE-RECORDS.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    (R / "CASE-RECORDS.md").write_text("\n".join(L) + "\n")
    print("wrote CASE-RECORDS.json, CASE-RECORDS.md")


if __name__ == "__main__":
    main()
