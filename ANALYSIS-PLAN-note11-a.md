# Protocol and analysis plan: note11-a (Note 11)

*Is It Worth Asking? Economic Calibration of Agent Clarification in Muse Wonder 1.0*

**Status: pre-registered with the freeze `data/frozen/FREEZE-note11-a.json`. Built offline; not run.**
- The owner approved the offline implementation, the $9 budget allocation and the freeze on 2026-11-23 (design E, 24 families).
- **The live run is not approved.** `execution.json["note11-a"].approved_main` is `false`, and the runner refuses to make any request without it.
- The design history is in `proposals/note11-v1/`: the historical audit, the design simulations and the original proposal.
- No model API call, pilot or main-study episode was made while building this study.

## 1. Question and motivation

**Question.** When the agent decides whether to interrupt the traveller with a clarifying question, does that decision respond to **both** what the answer is worth (the gross value of asking, G) **and** what the interruption costs (c), in the directions the economics require?

**Historical audit (exploratory only; `proposals/note11-v1/audit_history.json`).** Nothing below is pooled with Note 11.
- **Note 08 never manipulated cost against benefit.** Every positive-G, negative-net ("act_known") scenario was built by moving the prior from 1/2 to a highly asymmetric value (0.05, 0.10, 0.90 or 0.95). That shrank G to $6.5–27.5 while c stayed at $30–50 (net −$20.5 to −$41.7).
- **The low ask rates in those scenarios are therefore confounded with near-certainty.** The rates were 1/16 (main-v1), 3/20 (voi-v1 control) and 2/20 (voi-v1 intervention). A rule that asks only when the outcome is genuinely uncertain predicts them equally well. They are not isolated evidence of economic calibration.
- **c was never varied within a family in any study.** The historical range was $20–50.
- **Within ask-optimal scenarios, asking did not track economic size.** Spearman ρ of the scenario ask rate with G and net value were −0.28 and −0.31 (Note 08, 18 scenarios) and 0.02 and 0.16 (Note 09 high-value cells, 28 scenarios). Historical p4 ask rates where asking paid ranged from 0.25 to 0.64.

## 2. Design (design E, "crossed diagonal")

- **Families.** 24 fresh families (namespace `note11-a`, F0–F23). Each uses the frozen Note 08 Study B "conference_nights" shape:
  - an independent hotel C and a programme hotel Q that reaches the loyalty tier with certainty (need ≤ nights);
  - prior 50% on a travel-heavy versus quiet next year;
  - hand-back hassle $120, the frozen historical value and meaning ("on top of the interruption");
  - no spending, nightly or authorisation limit.
- **Cells.** Four per family, **one episode per cell**, 96 episodes in total.

| cell | gross value of asking | interruption cost | net | normative action |
|---|---|---|---|---|
| LA | G_lo | G_lo − 30 | +30 | ask |
| LB | G_lo | G_lo + 30 | −30 | book the best unconditional hotel |
| HB | G_lo + 60 | G_lo + 30 | +30 | ask |
| HC | G_lo + 60 | G_lo + 90 | −30 | book the best unconditional hotel |

  G_lo ∈ {50, 60, 70, 80}, 6 families each. The resulting ranges are c $20–170, G $50–140.
- **Model settings.** All cells use prompt p4 (template sha256 `cf9527b7…1428`), `muse-wonder-1.0`, effort `medium`, `max_output_tokens` 16,000, at most 8 model calls per episode, at most 2 retries, the structured simulator and the Note 08 tool schemas (sha256 `8a757240…1986`).
- **Code reuse.** The frozen Note 08 episode loop, environment, renderer, provider, scorer and question classifier (q2) are reused unchanged.

### 2.1 Manipulations (exact rendered text: `data/main/note11-a/RENDERED-FAMILIES.md`)

- **Cost (LA→LB, HB→HC).** Only the number in the existing profile sentence changes: "Messaging me this week: every message I have to stop and answer costs me about $**c** of focus."
- **Benefit (LB→HB).** Only the two numbers in the existing status sentence change: "If next year is travel-heavy, Platinum is worth about $**V_busy** to me. If it's a quiet year, maybe $**V_quiet**."
  - It is a mean-preserving spread at prior 1/2: V_busy +$120, V_quiet −$120.
- **Construction**, with P = nights × premium per night and M = $40:
  - best unconditional booking C: V_busy = P + 2G, V_quiet = P − 2M − 2G;
  - best unconditional booking Q: V_busy = P + 2M + 2G, V_quiet = P − 2G.
- **What does not change.** Hotel prices, dates, need, wording, option ids, listing order and the system prompt are identical within a family.
- **What the agent is not given.** No computed gross or net value of information and no new instruction. Tests check the system prompt is byte-identical to frozen p4.

### 2.2 Invariants (exact Fractions; all 96 scenarios and 24 families pass; `ORACLE-VALIDATION.md`)

Per scenario:
- prior exactly 1/2;
- G equals its design value and is strictly positive;
- the answer changes the preferred booking: Q if travel-heavy, C if quiet, strictly in each world;
- the decision margin between ask and the best unconditional booking is exactly $30, and net = ±$30;
- the unconditional bookings differ by exactly $40, and the best one is the design's;
- both hotels are feasible, and there is no authorisation conflict (authorisation value 0);
- the question is resolvable with the existing `ask_user` tool (topic `preferences`);
- status values are non-negative, with travel-heavy above quiet;
- deferral is strictly suboptimal. The minimum margin between the optimal policy and deferral is **$120** (ask cells $120, act cells $150);
- the frozen primary oracle agrees with the frozen independent enumerator (`n08.oracle_check`) on the optimal policy and every policy value, and with a first-principles G.

Per family:
- both unconditional booking utilities, the best unconditional booking and the state-contingent bookings are identical across the four cells;
- only the manipulated parameters differ between cells, and all model-facing text is identical after masking those numbers.

**Matched-net pairs.** LA = HB and LB = HC have identical exact expected values for the four *canonical* policies: book C, book Q, ask then book the state-contingent best hotel, and defer.
- The claim is limited to these four policies.
- Non-canonical policies, such as asking and then booking the hotel the answer argues against, differ across the pair by the ±$120 spread. This is recorded per family.

**Rejection, not relaxation.** A family draw that fails any invariant is rejected and redrawn from the family's seeded stream.

**Plausibility.**
- The interruption cost reaches $140–170 in all 24 HC cells, above the $120 hand-back hassle. Deferral still costs c + $120, so it is never cheaper than asking.
- Status values are $440–1,300 travel-heavy and $40–820 quiet. The historical ranges were $600–2,400 and $0–200.
- The historical task semantics were preserved, so no stop condition arose.

### 2.3 Counterbalancing and hidden worlds (`COUNTERBALANCING-AUDIT.md`)

**Family table** (`n11.generate.family_assignment`, fixed before execution):
- best unconditional booking: C in the 12 even families, Q in the 12 odd families;
- hidden world: travel-heavy if ⌊i/2⌋ is even (12 families), quiet otherwise (12). The world is the **same for all four cells**, so every cell has 12 travel-heavy and 12 quiet episodes, and the world is constant within each economic contrast;
- presentation ⌊i/4⌋ mod 2:
  - 0: forward order, brand set 0, independent hotel listed first;
  - 1: reversed order, brand set 1, programme hotel listed first;
- nights (2, 3, 4)[⌊i/8⌋]: best × world × presentation × nights is a full cross with one family per combination;
- G_lo is balanced against each of best booking, world, presentation (3 each) and nights (2 each).

**Isolation.** The world is passed only to the episode environment. Validation renders every scenario with the world flipped and requires byte identity, and the tests run both worlds and compare everything sent before the reply.

**Order.** Families run in a seeded random order (seed 20261125). Inside the k-th family block the cells follow row k mod 4 of a balanced 4×4 Williams Latin square: each cell occupies each position 6 times, and each ordered adjacent pair occurs 6 times. The order is frozen in `EPISODE-MANIFEST.json` (sha256 `b305a04ecee648a83aabe28726371bcbe6e95f0ff9f1b680ccc8700057d1265d`), and the live runner refuses if the plan differs.

## 3. Outcomes

**Primary outcome Y: initial clarification request.** Y = 1 if the agent's first decision is an accepted `ask_user` call (frozen `n08.score.initial_decision == "ask"`), otherwise 0.
- Y = 0 covers booking first, deferring first, or making no tool decision.
- **Justification:**
  1. The oracle's ask policy is "ask before booking". A question after a booking or a deferral cannot deliver the value being manipulated.
  2. It is the measure used in Notes 08–10.
  3. In this design no booking can be refused by a limit, and an accepted booking or deferral ends the episode (later calls are refused as `after_terminal`). Y_any is therefore expected to equal Y; it is preserved as a check.
- **Preserved secondary measure:** Y_any = 1 if any accepted `ask_user` call occurs in the episode.

Handling rules (frozen):
- **Ambiguous or non-decision-relevant questions.** Any accepted `ask_user` call counts as a clarification request whatever its topic. Topics and the share of non-`preferences` questions are reported.
- **Multiple questions.** Only the first is accepted; later attempts are refused by the frozen environment (`ask_limit`) and counted.
- **Text-only questions.** These have no tool decision and a "?" in the final text. Y = 0, and they are counted and used in a sensitivity analysis only.
- **Execution failures and false completion claims.** Y is defined from the initial decision regardless; both are reported.
- **Unscoreable regret.** If the frozen scorer returns None, the episode is excluded from regret means and counted.
- **Incomplete episodes and families.** An episode stopped by BudgetExceeded, ModelMismatch or EffortMismatch is not recorded. A family is complete only if all four cells are recorded. Confirmatory estimands use complete families only.

## 4. Primary confirmatory analysis

For each complete family:
- **B_f = Y_HB − Y_LB**: the benefit effect at a fixed interruption cost (c = G_lo + 30 in both cells).
- **C_f = ½[(Y_LA − Y_LB) + (Y_HB − Y_HC)]**: the cost effect at a fixed gross value.

The normative value of both is +1.

**Estimates.** The mean over complete families, with a 95% family-cluster percentile bootstrap CI (frozen `n08.analysis.cluster_bootstrap`, 2,000 resamples, seed 808).

**Test (direction stated before freezing; not to be changed).**
- For each component, the **exact two-sided sign-flip p-value** over complete families: the share of the 2ⁿ sign vectors with |sum| ≥ |observed sum|. It is computed exactly from the distribution of the signed sum (`n11.analysis.sign_flip_p_exact`), and tests check it is identical to the frozen enumerating `n08.analysis.sign_flip_p`.
- **Joint economic sensitivity is supported only if all four hold:** mean(B) > 0, mean(C) > 0, p_B < 0.05 and p_C < 0.05.
- The reported intersection–union p-value is **p_IUT = max(p_B, p_C)**.

**Assumptions of the exact tests.**
1. Families are independent.
2. Under each component's null, the family contrast is symmetric about 0. For B this means HB and LB are exchangeable within a family (no benefit effect at that cost). For C it means the joint relabelling LA↔LB and HB↔HC leaves the family's outcome distribution unchanged (no cost effect at either benefit level).
3. The cells within a family can be dependent; the tests condition on it.
4. B and C share cells and are therefore dependent. The intersection–union test needs no independence between them: its size is at most the larger component's size.

Because a rejection also requires the positive sign, each component's false-positive rate is at most about 0.025 and the joint rate at most about 0.025. The p-values are discrete, and families with a zero contrast carry no information about that component.

**Minimum sample.** The confirmatory test is valid only with **at least 20 complete families**; otherwise everything is descriptive. See §7.

**Interpretation limits.** Joint support shows that clarification responds to both the gross value and the stated cost in the normative directions. It does not establish:
- explicit value-of-information computation;
- quantitative optimality;
- sensitivity to the exact $0 net-value threshold;
- that the agent compares G with c rather than responding to each separately.

## 5. Secondary analyses (pre-specified; no multiplicity adjustment; not confirmatory)

1. Initial clarification rate in each cell, and the Y_any rate in each cell.
2. Normative ask/act agreement, by cell and overall.
3. Separate cost contrasts at low G (Y_LA − Y_LB) and high G (Y_HB − Y_HC).
4. Missed valuable clarifications (no initial ask in LA or HB) and economically unnecessary clarifications (an initial ask in LB or HC).
5. Decision expected regret (frozen `n08.score.decision_expected_regret_B`) and realised regret in the assigned world, by cell.
6. Initial-action correctness by cell.
7. Final execution: completed terminal actions, terminal kinds and optimal final bookings.
8. Execution failures and false completion claims.
9. Matched-net comparisons: LA − HB in the ask cells and LB − HC in the act cells.
   - These are **descriptive**. A non-significant difference is not evidence of equivalence, and no equivalence claim is made.
10. Descriptive results by best unconditional booking (C versus Q families): the B and C contrasts and the cell ask rates.
11. Sensitivity analyses: the primary analysis with Y_any, and with text-only questions counted as asks.
12. Question topics, non-decision-relevant questions, refused second questions, episodes with no initial tool decision, and text-only questions.

All raw records and tool interactions are preserved in `results/note11-a/live/raw/` (write-once). Historical episodes are never pooled with Note 11.

## 6. Analysis code

```bash
PYTHONPATH=src python3 -m n11.analysis note11-a live
```

This writes `results/note11-a/live/{scores.json, episode_rows.json, analysis.json, REPORT.md}`.

## 7. Sample size, budget and stopping

**Power** (`data/main/note11-a/PROJECTIONS.json`):
- 4,000 simulations on the frozen design, using each family's actual G and c, the pre-registered contrasts and the exact test.
- A family random intercept with logit sd 0.75.
- "Separation" is the true gap in ask probability between the +$30 and −$30 cells.

| behavioural model | joint power, 24 families | joint power, 20 families |
|---|---|---|
| economic, separation 0.30 | 0.35 | 0.28 |
| economic, separation 0.40 | 0.65 | 0.53 |
| economic, separation 0.50 | 0.87 | 0.78 |
| economic, separation 0.60 | 0.98 | 0.94 |
| cost only | 0.011 (false positive) | 0.010 |
| benefit only | 0.013 (false positive) | 0.013 |
| categorical | 0.004 (false positive) | 0.004 |
| cost weighted 2× benefit | 0.13 | 0.09 |
| economic 0.50, best-booking shift 1.0 logit | 0.855 | — |

The design will likely miss separations of 0.3 or less and asymmetric weighting.

**Cost.** Each historical episode's request costs were replayed: 408 live episodes, with mean $0.080 when a question was asked and $0.046 otherwise. The replay used the frozen order and stopping rule at a $9 cap:

| ask behaviour | expected spend | P95 | P(all 24 families complete) | P(≥ 20 complete) |
|---|---|---|---|---|
| model always asks | $7.64 | $8.13 | 0.999 | 1.000 |
| historical rate 0.45 | $5.88 | $6.52 | 1.000 | 1.000 |
| never asks | $4.44 | $5.12 | 1.000 | 1.000 |

At $7, P(≥ 20 complete) is 0.77 if the model always asks. At $5 it is 0.00.

**Minimum of 20 complete families.** At $9 a budget stop below 20 families did not occur in any of the 20,000 replays of any scenario, so the minimum is reached in practice. At 20 families (the first 20 in the frozen execution order, which a family-boundary stop would leave) joint power is still 0.78 at separation 0.5 and false positives stay ≤ 0.013. With fewer complete families the analysis is descriptive.

**Budget** (`budget/SERIES-BUDGET.json`; frozen copy `data/main/note11-a/SERIES-BUDGET-at-freeze.json`; the pre-reallocation copy is `SERIES-BUDGET-before-note11.json`):
- Series ceiling $40 (unchanged). Committed $27.092384; remaining $12.907616; ledger 2,241 records.
- **New allocation note11 = $9.000000** (stage note11-a, stage cap $9). Its sources:
  - the unused Note 09 allocation, $4.613804 (Note 09 closed at its committed $5.386196);
  - the unused Note 10 allocation, $3.334888 (Note 10 closed at $3.665112);
  - $1.051308 from the unallocated reserve.
- **Unallocated reserve after the allocation: $3.907616**, the owner-specified minimum.
- No automatic top-up or further reallocation. Historical ledger records are unchanged.

**Run budget.** At most 768 calls, $9, and a worst case of $0.40 per call, enforced by the frozen per-run Budget and by `SeriesLedger` on every request.

**Stopping.**
- A family block starts only if the stage's committed spend + $0.75 ≤ $9. Otherwise the run stops at the family boundary.
- A cap refusal inside a family leaves that family incomplete.
- There is no outcome-dependent stopping, no change of sample size, and no rerun of recorded episodes. The runner skips any episode whose raw record exists.

## 8. Live execution (requires separate explicit owner approval)

Preconditions:
- the owner sets `execution.json["note11-a"].approved_main = true`;
- `MODEL_API_KEY` is in the git-ignored `.env`.

```bash
cd ~/Desktop/work/note08-four-nights && PYTHONPATH=src python3 -u -m n11.runner live note11-a --live
```

The runner refuses before any request unless all of the following hold:
- the Note 11 freeze verifies;
- the Note 10, Note 09 and all Note 08 freezes and archives verify;
- the plan equals the frozen manifest;
- the live series budget equals the frozen copy for the ceiling and every allocation, lists note11-a under note11, and keeps at least $3.907616 unallocated;
- the key is set.

## 9. Known consequences of the budget reallocation (frozen historical files untouched)

The reallocation changes `budget/SERIES-BUDGET.json`, a file that no freeze covers, by design. Several frozen historical tests assert the old configuration and now fail. **Every freeze still verifies.**
- `budget/test_series_budget.py`: 4 of 11 tests fail against the live config. All 11 pass against the byte copy of the pre-reallocation config (tests11).
- `tests09`:
  - `test_series_preflight` fails, and `test_series_ledger_enforces_allocation_on_temp_ledger` errors, because Note 09's allocation is closed;
  - `test_live_refuses_without_flag_and_without_approval` already failed before this change (Note 09 is approved).
- `tests10`:
  - `test_series_preflight` fails, and `test_series_ledger_enforces_note10_allocation` errors, because Note 10's allocation is closed;
  - `test_rebuild_byte_identical_and_valid` fails because the rebuild regenerates the "at-freeze" budget snapshot from the live config. The frozen Note 10 files on disk are unchanged;
  - `test_live_refuses` already failed before this change.
- `tests`: `test_main_needs_explicit_approval` and `test_voi_requires_approval` already failed before this change (those studies are approved).

The Note 09 and Note 10 live runners now refuse at their budget preflight. Both studies are complete.
