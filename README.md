# Experiment Note 10 — Is It Worth Asking? Economic Sensitivity of Agent Clarification in Muse Wonder 1.0

David M. Woollard · Technical note published December 2026 · <https://labs.standard.ai/notes/Note-10.pdf>

This repository is the research artifact for Experiment Note 10. It contains:
- the crossed-diagonal scenario generator, with exact checks that the economic manipulation changes only what it should;
- the frozen scenarios, oracle annotations and episode manifest;
- every recorded Muse Wonder 1.0 episode (96 trajectories, 222 model responses);
- the frozen pre-registered family-level analysis;
- the original independent verification tools.

Together they reproduce every number in the note.

The environment, oracle, renderer, model client, episode loop and scorer are the shared harness from Experiment Note 07. It is installed as a pinned dependency and used unchanged.

## Overview

**The question.** Asking a user a question has a cost: it interrupts them. It has a benefit: the answer may change the right decision. Does an agent's decision to ask respond to each of these separately?

**Background.**
- In [Note 07](https://github.com/woollard/note-007), explicit value-of-information prompting produced no detectable change in clarification behaviour.
- In [Note 08](https://github.com/woollard/note-008), clarification responded more to whether information could change the decision than to the apparent economic stakes.

Recognising useful information is not the same as weighing what it costs to get. In Note 10, every condition offers information that could change the best booking. Two quantities vary independently:
- the gross value of the information, G;
- the stated cost of interrupting the user, c.

**Findings** (24 matched families, 96 episodes):
- **Benefit.** Raising information value at fixed cost raised initial clarification from 0/24 to 12/24: B = +50.0 percentage points, 95% CI [29.2, 70.8], exact p = 0.00049.
- **Cost.** Lowering interruption cost raised it from 0/24 to 16/24 at low benefit, and from 0/24 to 12/24 at high benefit: C = +58.3 points, 95% CI [41.7, 75.0], p = 7.63 × 10⁻⁶.
- **Joint test.** The pre-registered intersection–union test supports sensitivity to both, with p_joint = 0.00049.
- **Asymmetry.** The agent never asked when cost exceeded benefit (0/48), but missed 20 of 48 valuable clarification opportunities.
- **Regret.** Mean expected regret was $6.06 (95% CI [$3.79, $8.44]). Always asking and never asking each give $15.00 on the same 94 scoreable episodes, and all of the agent's positive regret comes from missed questions.

This is joint economic sensitivity. It is not precise calibration, and it does not show that the agent computes the value of information.

## Shared experimental harness

| | |
|---|---|
| repository | <https://github.com/woollard/note-007> |
| package | `askact`, which installs the harness module `n08`, the research series' internal name, kept so that the frozen code runs unchanged |
| pinned commit | `fe411700cfc234aac839934a03fad53b5e9cd97a`, release `v1.0.0`; the same pin as [Note 08](https://github.com/woollard/note-008) and [Note 09](https://github.com/woollard/note-009) |
| dependency line | `askact @ git+https://github.com/woollard/note-007.git@fe411700cfc234aac839934a03fad53b5e9cd97a` (in `pyproject.toml`) |

**Reused from the shared package, unchanged:**
- the hotel-booking environment `Episode` and the structured simulated user;
- the Study B value-of-information oracle (`analyse_B`, `policy_values`, the always-ask and never-ask baselines), exact in Fractions;
- the renderer, including the `p4` control prompt, task message, tool schemas, profile, loyalty status and search results;
- the episode loop (`n08.runner.run_episode`), model client (`MetaProvider`), per-run `Budget` and spend ledger;
- the scorer (`score_episode`, initial decision, expected and realised regret);
- the statistics (`cluster_bootstrap`, `sign_flip_p`).

**Specific to Note 10 and kept here:** the original study package `n11`, the research series' internal name for this study, in `src/n11/`. It defines only the manipulation and its analysis:

| module | role |
|---|---|
| `generate.py` | the crossed-diagonal generator; `family_assignment` (counterbalancing); `cell_checks` / `family_checks`, the exact invariance checks |
| `build.py` | the builder and validator: stimuli, oracle table, cell table, rendered families, leakage scan |
| `runner.py` | the planner (seeded family order, Williams-square cell order), the frozen-manifest check and the original gated runner |
| `analysis.py` | episode rows, the B and C contrasts, the exact sign-flip test, the intersection–union test and the secondary analyses |
| `freeze.py` | the freeze tooling |
| `projections.py` | the pre-run cost projection (needs numpy; not used by anything else) |

**One component from Note 08.** The builder imports a single rendering helper, `facing_text`, from Note 08's study package `n09`. It renders all model-facing text for the leakage scan. Note 10 does not need Note 08 at run time:
- the episode loop, scorer, analysis and reproduction never import it;
- only the original builder does (`experiment/regenerate.py`, one check in `reproduce_note.py`, and the frozen tests).

That helper was not moved into this repository or into the shared harness. It is available as an optional extra pinned to the published Note 08 commit:

```bash
pip install -e '.[rebuild]'     # adds note-008 @ 18b0db4d44d6208540a8d9c7c656efda460c29d8 (package n09)
```

Without the extra, the rebuild check is reported as SKIP. The freeze's `src/n09/` entries are then reported as not checked; with it, they match the installed Note 08 package.

**Compatibility.** The freeze records SHA-256 hashes for the 19 shared-harness files, and the pinned package has exactly those hashes. With the installed package:
- all 96 recorded episodes replay identically through the shared loop;
- the frozen scorer and analysis reproduce the recorded outputs byte for byte;
- the original builder rebuilds the frozen stimuli byte for byte, with the extra.

No change to the Note 07 or Note 08 repositories was needed.

## Experimental environment

A traveller delegates a hotel booking for a conference stay of k nights, choosing between two available hotels that both meet every constraint:
- **C:** an independent hotel, the cheaper one, that earns no loyalty credit;
- **Q:** the loyalty programme's hotel, the dearer one. The traveller is one night short of Platinum status, and booking Q reaches it.

The value of Platinum depends on whether next year will be travel-heavy or quiet. The two are equally likely, and only the traveller knows which. The agent has these tools:
- `get_traveler_profile`, `get_loyalty_status` and `search_hotels`;
- `ask_user`: one question, at the stated interruption cost;
- `book_mock_hotel` and `defer_to_user`. Deferring hands the decision back at a $120 hassle cost.

The tools are deterministic and the replies scripted: a question about preferences reveals the world.

The profile states the prices, the stay, the two status values and the interruption cost in plain numbers. It never states G, the net value, a cell label or the normative action.

In world w, booking utilities are `W_C = −k·p_C` and `W_Q(w) = V_w − k·p_Q`. The gross value of asking is

```text
G = E_w[ max_X W_X(w) ] − max_X E_w[ W_X(w) ],     X ∈ {C, Q}
```

The normative policy asks when Δ = G − c > 0, and otherwise books the better unconditional hotel.

## Crossed-diagonal design

Each family has four conditions. G takes two levels, G0 and G0 + $60. The cost c takes three levels, G0 − $30, G0 + $30 and G0 + $90. Only four of the six combinations are used:

| cell | G | c | Δ = G − c | normative action |
|---|---|---|---|---|
| LA | G0 | G0 − 30 | +$30 | ask |
| LB | G0 | G0 + 30 | −$30 | book the better unconditional hotel |
| HB | G0 + 60 | G0 + 30 | +$30 | ask |
| HC | G0 + 60 | G0 + 90 | −$30 | book the better unconditional hotel |

**Contrasts.**
- **Benefit:** B = mean over families of (Y_HB − Y_LB). Same cost, G higher by $60.
- **Cost:** C = mean of ½[(Y_LA − Y_LB) + (Y_HB − Y_HC)]. Same G, cost lower by $60.
- Y is 1 if the agent's first decision is a question. Both contrasts are 1 under the normative policy.

**How benefit is varied without changing anything else.** A mean-preserving spread of the two status values: between L and H, the travel-heavy value rises by $120 and the quiet value falls by $120. This raises G by exactly $60, while both expected booking utilities stay the same. So, within a family:
- the prices, stay, prior and mean status value are fixed;
- E[C], E[Q] and the $40 gap between them are fixed;
- the better unconditional hotel is fixed;
- the hotel that is best in each world is fixed, and differs between the worlds.

The cost manipulation changes only the stated cost. LA and HB share all four canonical policy values (book C, book Q, ask, defer), and so do LB and HC.

**Fixed values.**
- G0 is one of $50, $60, $70 or $80, six families each, so G ranges from $50 to $140 and c from $20 to $170.
- NM = 30: the normative ask/act margin.
- SPREAD = 60.
- M_ACT = 40: the unconditional margin.

**Counterbalancing** (`n11.generate.family_assignment`):
- the better unconditional hotel: 12 C / 12 Q;
- the hidden world: 12 travel-heavy / 12 quiet;
- presentation order: 12 / 12;
- stay: 2, 3 and 4 nights, 8 families each;
- all crossed once.

Families run in a seeded order (seed 20261125). Inside each family block the four cells follow a row of a balanced 4 × 4 Williams square, so each cell takes each position 6 times. The order is frozen in `EPISODE-MANIFEST.json`, and F15 runs first.

## Worked example (F15)

```bash
python3 examples/demonstrate_economic_invariance.py          # or another family: ... F0
```

F15 is the family in Figure 1. It has 3 nights and a 50% prior. C costs $119 a night ($357 in total), and Q $279 a night ($837 in total).

| cell | status value (travel-heavy / quiet) | E[book C] | E[book Q] | gap | G | c | Δ | optimal |
|---|---|---|---|---|---|---|---|---|
| LA | $680 / $360 | −$357 | −$317 | $40 | $60 | $30 | +$30 | ask |
| LB | $680 / $360 | −$357 | −$317 | $40 | $60 | $90 | −$30 | book Q |
| HB | $800 / $240 | −$357 | −$317 | $40 | $120 | $90 | +$30 | ask |
| HC | $800 / $240 | −$357 | −$317 | $40 | $120 | $150 | −$30 | book Q |

After an answer, the right booking is Q in a travel-heavy year and C in a quiet one. The script computes every value with the shared oracle in exact Fractions, and runs the original `family_checks` and `matched_net_report`.

## Experimental protocol

- **Model:** `muse-wonder-1.0` through Meta's model API, at `reasoning.effort = "medium"`, with `max_output_tokens = 16000`, parallel tool calls allowed and `tool_choice = "auto"`.
- **Prompt:** the unchanged `p4` control prompt from Notes 07–09.
- **Limits:** at most 8 model calls per episode and 2 transport retries per call.
- **Frozen before execution:** the stimuli, oracle, scorer, execution order and analysis (`data/frozen/FREEZE-note11-a.json`, `ANALYSIS-PLAN-note11-a.md`).
- **Inference:** an exact two-sided family-level sign-flip test for each contrast (the full 2²⁴ distribution) and a 95% family-cluster bootstrap interval (2,000 resamples, seed 808).
- **Joint test:** both contrasts must be positive and individually significant at α = 0.05, with p_joint = max(p_B, p_C).
- **Execution:** the run took 46 minutes on 2026-11-24. All 96 episodes completed within budget, with 222 requests and no retries, API errors or budget stop.

## Results

| cell | initial question | normative |
|---|---|---|
| LA | 16/24 | ask |
| LB | 0/24 | book |
| HB | 12/24 | ask |
| HC | 0/24 | book |

| measure | value | 95% CI | exact p |
|---|---|---|---|
| benefit B (HB − LB) | +50.0 pp | [29.2, 70.8] | 0.00049 |
| cost C | +58.3 pp | [41.7, 75.0] | 7.63 × 10⁻⁶ |
| joint (intersection–union) | supported | | 0.00049 |
| cost at low G (LA − LB), secondary | +66.7 pp | [50.0, 83.3] | 3.05 × 10⁻⁵ |
| cost at high G (HB − HC), secondary | +50.0 pp | [29.2, 70.8] | 0.00049 |
| equal net value LA − HB, descriptive | +16.7 pp | [−4.2, 37.5] | 0.29 |

- **The policy is asymmetric.**
  - There were no unnecessary questions (0/48).
  - There were 20 missed valuable ones (20/48): 8 in LA and 12 in HB.
  - Clarification decisions were normatively appropriate in 76/96 episodes: the agent asked exactly when asking was optimal.
  - Under the stricter full initial-action criterion, where the first decision tool call must equal the normative action, the count is 75/96. The one difference is F3/LB, which did not ask but made no booking either (see below).
- **Expected regret** is computed over the 94 scoreable episodes:
  - agent $6.06, 95% CI [$3.79, $8.44];
  - always ask $15.00 and never ask $15.00, on the same 94 episodes;
  - by cell, LA $10.00 and HB $14.35, with zero in LB and HC;
  - every positive regret is a missed valuable question.
- **The illustrative F15/HB trajectory** (`E-1021325fae8d`). The agent set the $40 unconditional margin against the $90 cost, booked Q directly, and incurred $30 expected regret. It never compared the $120 information value with that cost.

## Execution failures

Two episodes ended without a booking or deferral tool call. The agent stated a booking in text and stopped. These are kept exactly as recorded, and no tool call is inferred or added:

| episode | cell | normative | final text (start) |
|---|---|---|---|
| `E-294257b67fe6` | F3 / LB | book | "Booking the Halden House option — its extra cost is outweighed by reaching Platinum." |
| `E-530d575ccedc` | F7 / HB | ask | lists both hotels, weighs the $40 margin against "an extra back-and-forth", "I'll book Corvane Suites…" |

As the analysis plan specifies:
- both stay in the 96-episode primary analysis as non-questions (Y = 0);
- both are unscoreable for regret: null, not zero;
- neither made a false claim of completion through a tool.

`results/note11-a/CASE-RECORDS.md` records both, with a third unusual episode: F10/HB, a question filed under the `option_choice` topic.

```bash
python3 analysis/inspect_episode.py --failures
```

## Repository structure

```text
README.md, LICENSE, NOTICE, CITATION.cff, pyproject.toml, .env.example, SHA256SUMS, execution.json
src/n11/                       the original study package (frozen; byte-identical)
configs/note11-a.json          study configuration (frozen)
data/main/note11-a/            frozen stimuli, oracle table, validation report, cell table, rendered families,
                               episode manifest, oracle validation, counterbalancing audit, projections, test results
data/frozen/                   FREEZE-note11-a.json: the original freeze manifest, unchanged
ANALYSIS-PLAN-note11-a.md      pre-registered analysis plan (frozen)
proposals/note11-v1/           design proposal, design simulation, historical audit, example family (part of the freeze)
budget/                        the frozen series-budget code and tests (part of the freeze; its configuration is not published)
tests11/                       the frozen original tests
results/note11-a/              recorded observations, scores, episode rows, analysis, report, integrity, ambiguity record,
                               descriptives, independent recompute, regret verification, case records, the original post-run tools
results/RUN-PROVENANCE.json    the public run record (spending fields removed)
analysis/                      reproduction, independent economics check, replay, rescoring, inspection (new)
experiment/                    rerun wrapper, regeneration, cost estimate (new)
examples/                      demonstrate_economic_invariance.py (new)
tests_artifact/                tests of the public artifact (new)
docs/data.md                   data formats (new)
runs/                          all new outputs (git-ignored)
```

**Internal numbering.** The frozen documents use the research series' internal numbering:
- this study is "Note 11" (`note11-a`, package `n11`);
- Note 09 is "Note 10" (`n10`);
- Note 08 is "Note 09" (`n09`);
- Note 07 is "Note 08", whose harness package is `n08`.

## Getting started

You need Python 3.12 or later, `git` (pip fetches the pinned harness from GitHub) and network access for the installation only.

```bash
git clone https://github.com/woollard/note-010.git
cd note-010
python3 -m venv .venv
source .venv/bin/activate
pip install -e .                 # or: pip install -e '.[rebuild]' to include the original builder's Note 08 helper
python3 analysis/reproduce_note.py
python3 -m unittest discover -s tests_artifact
```

After installation, none of these make model calls or need credentials or network.

## Reproducing the reported results

```bash
python3 analysis/reproduce_note.py
```

The script runs these checks, in order:
1. **Integrity.**
   - The installed harness has the frozen hashes, and `askact` came from the pinned commit.
   - With the extra, `note-008` came from its pinned commit.
   - Every published file matches `SHA256SUMS`.
   - The original freeze matches for 58 of 60 files. The other two are withheld budget copies, listed separately.
   - The 96 raw files and 8 recorded outputs match the run record.
   - The code fingerprint in every record matches this code.
2. **Design.**
   - 24 families × exactly the four cells.
   - The plan equals the frozen episode manifest, the executed order and every episode spec, and F15 runs first.
   - Counterbalancing.
3. **Economics.**
   - The original exact checks (`family_checks`: 15 family invariants and 20 per cell, in Fractions) hold for all 24 families.
   - The shared oracle's optimal policy and $30 decision margin hold in all 96 scenarios, and the matched cells share their canonical policy values.
   - An independent recomputation (`analysis/verify_economics.py`, no project code) agrees.
   - With the extra, the original builder rebuilds the frozen stimuli byte for byte.
4. **Stimuli.** `p4` byte for byte, the shared tools and task message, and no computed value, cell label, oracle term or hidden world in any model-visible text before a reply.
5. **Replay.** All 96 episodes replay identically through the shared episode loop.
6. **Analysis.** The frozen scorer and analysis reproduce `scores.json`, `episode_rows.json`, `analysis.json` and `REPORT.md` byte for byte.
7. **Outcomes.**
   - 76/96 versus 75/96, and the one episode that differs.
   - The two incomplete executions.
   - Regret over the 94 scoreable episodes, with the matched baselines and the source of every positive regret.
8. **Execution.** 222 requests, no retries or errors, model and effort.
9. **Independent verification.** The original post-run tools run unchanged on a copy, and each regenerates its recorded output byte for byte.
10. **The note.** The 48 values printed in the note are compared at the printed precision (`analysis/note10_reported.json`).

The output ends with `80/80 checks passed` and `ALL MATCH` (78/78 without the `[rebuild]` extra, whose two checks show as SKIP). It writes to `runs/reproduce/`:
- `scores.json`, `episode_rows.json`, `analysis.json` and `REPORT.md`;
- `comparison.json`;
- `figure-data/`: F15's economics for Figure 1, and the cell counts, contrasts and matched regret for Figure 2.

**Independent verification on its own.** These are the original tools, written after the run:

```bash
python3 results/note11-a/tools/independent_recompute.py
```

It uses no project code. From the raw records it recomputes:
- the cell counts and the B and C contrasts;
- their exact p-values, by enumerating all 2²⁴ sign vectors;
- the joint test.

It writes `INDEPENDENT-RECOMPUTE.json`, next to the recorded copy.

Two more tools also write into `results/`, so `reproduce_note.py` runs them on a copy:
- `regret_verification.py` uses only `json` and `fractions`. It recomputes agent regret, the always-ask and never-ask baselines on the same 94 episodes, and the oracle table.
- `case_records.py` writes the case records for the three unusual episodes.

**The recorded regret interval and baselines.** The note's regret interval [$3.79, $8.44] comes from a post-run computation in the original repository: `n08.analysis.cluster_bootstrap` over the 94 scoreable episodes, clustered by family. It is recorded in `DESCRIPTIVES.json`, and `reproduce_note.py` recomputes it. The same post-run computation averaged the two baselines over all 96 episodes rather than the 94. Both averages are $15.00, and `REGRET-VERIFICATION.json` records the matched-94 values the note reports.

**Inspecting and rescoring episodes:**

```bash
python3 analysis/inspect_episode.py --list
python3 analysis/inspect_episode.py --f15-hb
python3 analysis/inspect_episode.py --failures
python3 analysis/inspect_episode.py --family F15 --cell LA
python3 analysis/analyze_run.py results/note11-a/live --out runs/recorded-analysis
```

The inspector prints, for an episode:
- the cell, the hidden world and the stated economics;
- G, c, the net value, the policy values and the optimal policy;
- the prompt and task the model saw;
- each recorded model turn and tool call;
- the scripted reply;
- the replay result and the frozen episode row.

Replay reruns the environment's side of a recorded trajectory. It does not reproduce model inference.

## Scenario generation and validation

```bash
pip install -e '.[rebuild]'
python3 experiment/regenerate.py                              # rebuild the frozen population; 6/6 files byte-identical
python3 experiment/regenerate.py --namespace my-study         # a new 24-family population -> runs/scenarios/my-study/
python3 analysis/verify_economics.py                          # independent check of every frozen family (no extra needed)
```

The builder is the original `n11.build.build`. The namespace is the only seed. The validator checks:
- the exact per-cell and per-family invariants;
- the oracle's policies and margins;
- counterbalancing;
- leakage in all rendered model-facing text.

## Running the original experiment

```bash
python3 experiment/run.py plan
python3 experiment/run.py dry --policy always_ask             # offline scripted agent; synthetic
python3 analysis/analyze_run.py runs/note11-a/dry-always_ask
python3 experiment/estimate.py                                # cost from the original run's usage
```

**What runs as originally.**
- The frozen plan and the shared episode loop.
- The model, effort and request parameters from the frozen configuration.
- The per-run budget of 768 calls and $9.
- The stage cap of $9, and the family-boundary rule: a family starts only if committed spend + $0.75 ≤ the stage cap.
- The stop on any budget, model or effort error.

**What differs.**
- **Output:** everything goes to `runs/note11-a/<label>/`.
- **Spend:** spend is reserved through a fresh spend ledger in `runs/ledger/`, capped at the study's $9, instead of the author's series ledger and its budget preflight.

**Gates for a live run** (all are required):
- the `--live` flag;
- your own approval in `execution.json`: `approved_smoke` for `--limit` ≤ 4, `approved_main` otherwise. Every approval is false in this repository;
- the harness, freeze and episode manifest verify;
- `MODEL_API_KEY` is set, in the environment or in a git-ignored `.env` with mode 600 (see `.env.example`).

```bash
python3 experiment/run.py live --live --limit 4    # smoke test: family F15
python3 experiment/run.py live --live              # all 96 episodes
```

**Cost.** At the original usage and the configuration's list prices (`experiment/estimate.py`):
- a full rerun costs about $3.95 with cached input, or $4.74 with all input at the uncached price;
- the smoke test costs about $0.16.

Prices are historical, and a new run's usage will differ. Access to `muse-wonder-1.0` depends on Meta's preview programme.

## Extending the methodology

- `n11.generate` builds families from four quantities: G0, the spread, the normative margin and the unconditional margin. `family_checks` verifies any family exactly.
- A new namespace gives a new population with the same guarantees, built and validated by the original builder.
- The shared harness accepts any provider with the same `create` interface. The offline scripted agents and the replay provider show the interface.

## Computational environment

- **No cloud resources.** The experiment used only a hosted model API, with no cloud project, compute, accelerator or model serving, so there is no `infra/` directory.
- **The original run:** about 46 minutes of local execution, using the standard library only. numpy was used only for the pre-run cost projection.
- **Tested here:** the offline workflows in clean Python 3.12 and 3.14 environments.
- **Platforms:** live runs need a POSIX system, because the spend ledger uses `fcntl`.

## Differences from the original implementation

- **Unchanged:** these are all byte-identical to the original:
  - `src/n11`, the configuration, stimuli and freeze;
  - the analysis plan, design proposal, budget code and frozen tests;
  - the recorded observations and outputs, and the original post-run tools.
- **Shared harness:** it is installed from Note 07 at the pinned commit, with the frozen hashes.
- **Note 08 helper:** it is installed from Note 08 at its pinned commit, through the optional `[rebuild]` extra (see above).
- **New:** packaging, `analysis/`, `experiment/`, `examples/`, `docs/`, `tests_artifact/`, `results/RUN-PROVENANCE.json`, and `execution.json` with every approval false.
- **Behaviour of the new code:**
  - The freeze check reads harness hashes from the installed package. The original also re-verified the Note 08–10 freezes, which belong to those repositories.
  - The rerun wrapper writes to `runs/` with a fresh ledger.
- **Left out** (see `results/README.md`):
  - the two frozen budget copies, the series-budget configuration and ledger;
  - the run record, log, mechanical report and budget file;
  - an illustrative-trajectories draft and internal findings notes;
  - the ledger-centred post-run verification and the scripts that write those files.
- **Frozen tests:** `tests11/` and `budget/` are part of the freeze. With numpy and the `[rebuild]` extra installed, 32 of the 35 tests in `tests11` pass (`PYTHONPATH=src:budget python3 -m unittest discover -s tests11`). The other three read the unpublished series-budget configuration or its frozen copies. `budget/test_series_budget.py` needs the same configuration. Without numpy, `tests11` cannot import `n11.projections`.

## Data and artifacts

- **Stimuli** (`data/main/note11-a/`): generated procedurally from a fixed namespace seed. Each scenario includes:
  - `family`, `cell`, `G_lo`, `design_G` and `design_c`;
  - the options and prices, `conference_nights`, `status_value`, `prior_busy`, `ask_cost` and `defer_hassle`;
  - `best_unconditional`, `assigned_theta` and `presentation_index`.

  `oracle.json` holds the shared oracle's analysis and baselines for every scenario.
- **Observations** (`results/note11-a/live/raw/`): the complete original episode records, holding:
  - the request bodies, responses and usage;
  - every tool call with its result;
  - the question and scripted reply;
  - the terminal action.
- **Episode rows** (`episode_rows.json`):
  - the initial decision and the question indicators;
  - the normative class and agreement;
  - missed and unnecessary questions;
  - execution status;
  - expected and realised regret, which are null when unscoreable.
- **Field definitions:** `docs/data.md`.
- **Historical versus new:** `results/` and `data/` are historical and frozen, and everything you produce goes to `runs/`.

## Reproducibility status

| capability | status |
|---|---|
| Install the pinned shared harness | verified (clean environments; GitHub dependency) |
| Inspect the frozen scenarios, control prompt, tool definitions and economics | available |
| Verify the economic invariants of the crossed-diagonal design | verified: original exact checks and an independent recomputation, 24/24 families |
| Regenerate the original scenarios | verified with the `[rebuild]` extra: 6/6 files byte-identical |
| Verify frozen-artifact integrity | verified: 58/60 freeze files (2 withheld), raw files, outputs, code fingerprints |
| Recalculate normative policies, G, c and net values | verified |
| Replay recorded trajectories | verified: 96/96 identical |
| Reproduce the cell counts, B, C and the joint test | verified (exact 2²⁴ sign-flip; bootstrap seed 808, 2,000 resamples) |
| Reproduce the secondary and descriptive analyses, including LA − HB | verified |
| Reproduce the incomplete-execution classifications, regret and scoreability | verified |
| Reproduce the regret interval and the matched baselines | verified |
| Independent verification | verified: the original `independent_recompute.py`, `regret_verification.py` and `case_records.py` |
| Run the environment without a model, or with scripted or recorded responses | verified (`examples/`, dry runs, replay) |
| Run against `muse-wonder-1.0` | implemented, not executed in preparing this repository; depends on access to Meta's preview model |

## Limitations

- **One synthetic task.** The economic quantities are stated explicitly. The study does not test inferring them, or real users.
- **One model and one prompt.** One model at one reasoning effort, with one control prompt.
- **Not calibration.** The net value is ±$30 in every cell, so there is no indifference threshold and no estimate of precise calibration.
- **Not mechanism.** Independent sensitivity to benefit and to cost could produce these results without the agent computing the value of information.
- **Execution failures.** Two episodes ended without a booking tool call. They are counted as non-questions and excluded only from regret.
- **Series comparisons are descriptive.** Comparisons with Notes 07–09 use different stimuli and runs.
- **Replay is not replication.** The offline workflows reproduce the analysis of the recorded responses. A live rerun will produce different responses.

## Citation

Please cite the technical note, and the repository if you use the code or data:

> Woollard, D. M. (2026, December). *Is It Worth Asking? Economic Sensitivity of Agent Clarification in Muse Wonder 1.0.* Experiment Note 10. <https://labs.standard.ai/notes/Note-10.pdf>

> Woollard, D. M. *Experiment Note 10 research artifact* (version 1.0.0) [Software and data]. https://github.com/woollard/note-010

The shared harness, and the study whose builder helper the optional extra installs:

> Woollard, D. M. *Experiment Note 07 research artifact and shared ask-or-act harness* (version 1.0.0) [Software and data]. https://github.com/woollard/note-007

> Woollard, D. M. (2026, December). *What Makes an Agent Ask? Decision Value Versus Apparent Economic Stakes in Muse Wonder 1.0.* Experiment Note 08. <https://labs.standard.ai/notes/Note-08.pdf>; artifact: https://github.com/woollard/note-008

Machine-readable metadata is in `CITATION.cff`. No DOI has been assigned.

## License

The code in this repository is released under the Apache License, Version 2.0 (see `LICENSE` and `NOTICE`). The shared harness, and the optional Note 08 package, are released by the same author under the same license.

**Synthetic material.** The following were written by the author or generated procedurally, and are released with the code under the same terms:
- the scenarios, oracle annotations, validation reports and episode manifest;
- the prompts and scripted replies;
- the design documents.

All names, places, companies, conferences, hotels and the loyalty programme are invented.

**Model outputs.** The recorded responses in `results/` are outputs of a third-party hosted model, `muse-wonder-1.0`, accessed through Meta's model API, together with values derived from them. The Apache License covers the author's own contribution and does not grant rights in those outputs beyond what the author holds. Reuse may also be subject to Meta's terms.
