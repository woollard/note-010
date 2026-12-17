"""Render the exact model-facing stimuli for one complete Note 11 candidate family with the FROZEN Note 08
renderer (n08.render; controlled arm; prompt p4). Offline; writes EXAMPLE-FAMILY.md next to itself.

    PYTHONPATH=src python3 proposals/note11-v1/render_example.py
"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))
sys.path.insert(0, str(HERE))
import design_sim as ds  # noqa: E402
from n08 import render as r8  # noqa: E402
from n08.generate import scenario_from_params  # noqa: E402
from n08.oracle import analyse_B, policy_values  # noqa: E402
from n08.runner import PRESENTATIONS  # noqa: E402

fam = ds.build_family(0, random.Random(1111))
cells = {}
for name, c in fam["cells"].items():
    p = ds.params(c["params"]["conference_nights"], c["params"]["cheap_nightly"], c["params"]["premium"], int(c["oracle"]["G"]),
                  c["params"]["need"], int(c["params"]["ask_cost"]))
    cells[name] = scenario_from_params(p, "note11-design", 0, "ask", name)
L = ["# Candidate Note 11 family F0: exact rendered stimuli (design proposal; NOT frozen)\n",
     "Rendered with the frozen Note 08 renderer (`n08.render`, controlled arm, prompt p4). Cells differ only where marked: "
     "the two stated status values (gross-value manipulation: a mean-preserving spread) and the stated interruption cost.\n",
     "## System prompt (p4; identical in all cells)\n", "```text", r8.system_prompt(cells["LA"], "p4"), "```\n",
     "## User's first message (identical)\n", "```text", r8.task_message(cells["LA"], "controlled"), "```\n",
     "## get_traveler_profile (notes) per cell\n"]
for n, sc in cells.items():
    L += [f"**{n}**\n", "```json", json.dumps(r8.profile(sc, arm="controlled")["notes"], indent=1), "```\n"]
L += ["## get_loyalty_status (identical)\n", "```json", json.dumps(r8.loyalty_status(cells["LA"]), indent=1), "```\n",
      "## search_hotels (identical; presentation 0)\n", "```json", json.dumps(r8.search_results(cells["LA"], PRESENTATIONS[0]), indent=1), "```\n",
      "## Oracle (frozen n08.oracle, exact)\n", "| cell | V_busy | V_quiet | c | G | net G-c | EU act C | EU act Q | EU ask | EU defer | optimal | margin |",
      "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for n, sc in cells.items():
    a, pv = analyse_B(sc), policy_values(sc)
    L.append(f"| {n} | {sc['status_value']['busy']} | {sc['status_value']['quiet']} | {sc['ask_cost']} | {float(a['clarification_value']['total']):g} | "
             f"{float(a['net_value_of_asking']):g} | {float(pv['act:C']):g} | {float(pv['act:Q']):g} | {float(pv['ask']):g} | {float(pv['defer']):g} | "
             f"{a['optimal_policy']} | {float(a['decision_margin']):g} |")
(HERE / "EXAMPLE-FAMILY.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
