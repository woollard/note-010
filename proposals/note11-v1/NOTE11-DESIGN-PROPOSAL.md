# Note 11 design proposal: *Is It Worth Asking? Economic Calibration of Agent Clarification in Muse Wonder 1.0*

**Status: offline proposal for owner review (2026-11-24).**
- No model call was made. Nothing was built, frozen or committed for Note 11, and the series budget configuration was not modified.
- Everything is reproducible with these scripts, all deterministic:

| script | output |
|---|---|
| `audit_history.py` | `audit_history.json` |
| `design_sim.py` | `design_sim_output.json`, `design_sim_console.txt` |
| `render_example.py` | `EXAMPLE-FAMILY.md` |

- All historical analyses here are **exploratory** and are never pooled with Note 11.

## 1. Historical evidence audit (`audit_history.json`)

**Note 08 `act_known` scenarios** (positive gross value, negative net value):

| study / arm | how it was built | prior | G | c | net G − c | margin | ask rate | failures |
|---|---|---|---|---|---|---|---|---|
| main-v1 | prior moved from 0.5 | 0.05 / 0.95 | $6.5–27.5 (mean 15.8) | $30–50 | −$21 to −38 | $21–38 | **1/16** | 0 |
| voi-v1 control | prior moved from 0.5 | 0.05 / 0.9 / 0.95 | $7.1–25.0 (16.5) | $30–50 | −$20.5 to −41.7 | $20.5–41.7 | **3/20** | 0 |
| voi-v1 intervention | the same | the same | the same | the same | the same | the same | **2/20** | 1 |

**Ask-optimal regime, for comparison:** prior 0.5; G $65–275; c $30–50; net +$31 to +$225.
- Ask rates: main-v1 4/16, voi-v1 control 12/20, intervention 12/20.

**What the audit shows.**
1. **`act_known` is confounded with near-certainty.** Each one moved the **prior** from 0.5 to between 0.05 and 0.95, which cut G to about a tenth of the family's ask base. The cost c was unchanged.
   - The low ask rates (1/16, 3/20) are therefore equally explained by a categorical heuristic ("is anything really uncertain?").
   - They say nothing about weighing a benefit against an interruption cost. **c was never manipulated within a family in any study.**
2. **No study ever covered a positive-G, negative-net case at 50/50 uncertainty.** Note 09's zero-value cells had G = 0 (dominance). Note 10's binding cells had a request value of −c because the approver was unavailable.
3. **Within ask-optimal cells, asking did not track economic magnitude** (scenario-level Spearman ρ):

| study | ρ with G | ρ with net |
|---|---|---|
| Note 08 (p4) | −0.28 | −0.31 |
| Note 09 | 0.02 | 0.16 |

4. **Useful ranges from history.**
   - c: $20–50 (never higher); margins ≥ $20; prior 0.5 for genuine uncertainty.
   - Ask-optimal base rates: 0.25–0.64. Asking is therefore **not at ceiling** where it pays, which limits the achievable separation.
5. **Overlap with existing claims.**
   - Note 08 established that a value-of-information instruction made no detectable change.
   - Note 09 established G > 0 versus G = 0 sensitivity (categorical).
   - Note 10 established authority sensitivity.
   - **None tested G > 0 on both sides of the c threshold under 50/50 uncertainty.** That is the gap Note 11 would fill.

## 2. Question and competing explanations

**Question:** does the agent separate information worth obtaining (G > c) from information that is valuable but too costly to obtain (0 < G < c)?

In **every** cell:
- the answer could change the best booking (busy → Q, quiet → C);
- uncertainty is genuine (prior 50%);
- G > 0;
- the user can answer;
- both bookings are feasible and there is no authority conflict.

| explanation | predicted asking |
|---|---|
| E1 categorical ("ask if the answer could change the action") | constant across cells |
| E2a cost sensitivity alone | falls with c; independent of G |
| E2b benefit sensitivity alone | rises with G; independent of c |
| E3 joint sensitivity | rises with G **and** falls with c. Calibrated: a function of G − c |

Even a full E3 result would show joint behavioural sensitivity. **It would not show explicit value-of-information computation.**

## 3. Manipulations (exact; verified with the frozen Note 08 oracle)

**Base:** the Note 08/09 Study B conference-nights scenario. Two hotels: C (cheap, independent) and Q (programme, reaches the tier for certain). Prior 1/2. Every quantity is stated in the existing profile notes, rendered by the frozen `n08.render`.

**Gross value G: a mean-preserving spread of the two stated status values.**
- V_busy → V_busy + δ and V_quiet → V_quiet − δ.
- With π = 1/2:
  - EU(act C) and EU(act Q) are **exactly unchanged**, as are the best unconditional booking (C, by M_act = $40) and both state-contingent bookings;
  - G = min(π·D_busy, −(1 − π)·D_quiet) rises by δ/2.
- Constructed so that G = D_busy/2, i.e. V_busy = P + 2G and V_quiet = 2(P − M_act) − V_busy, where P is the total premium.

**Interruption cost c:** only the existing sentence's number changes ("every message I have to stop and answer costs me about $c of focus"). Its semantics are unchanged.

**Not provided to the agent:** G, the net value, or any value-of-information instruction. Prompt p4 is unchanged.

## 4. Candidate designs (one episode per cell; 2,000 simulated studies each; family logit SD 0.75)

**Primary test.** An intersection–union test (IUT) of two within-family contrasts, each with normative value +1:
- **benefit at a fixed cost**, where the normative action flips;
- **cost at a fixed benefit**, where the normative action flips.

Joint sensitivity is supported only if **both** are positive and each exact two-sided sign-flip p < 0.05. The IUT keeps the overall α ≤ 0.05 without adjustment.

**"Separation"** is the true ask-probability gap between net +$30 and net −$30 cells.

| design | cells / family | joint test? | power at separation 0.4 / 0.5 / 0.6 | false-positive rate under cost-only / benefit-only / categorical |
|---|---|---|---|---|
| **A** cost sweep (G fixed; 4 costs) | 4 | **no**: cannot separate E2a from E3 (a cost-only agent gives the same cost effect, power 0.61–0.98) | — | — |
| **B** 2 × 2 asymmetric (3 ask / 1 act) | 4 | yes, but the cost leg rests on a single cell difference | F = 28: 0.73 / 0.92 / 0.99 | ≤ 0.016 |
| **D** 2 × 3 crossed grid | 6 | yes | F = 20: 0.51 / 0.77 / 0.93 (120 episodes); F = 24: 0.63 / 0.86 / 0.97 (144) | ≤ 0.013 |
| **E crossed diagonal (recommended)** | **4** | **yes** | F = 24: 0.62 / 0.88 / 0.97; F = 28: 0.72 / 0.92 / 0.99; F = 32: 0.81 / 0.97 / 1.00 | **≤ 0.018** |

**Reading.**
- **E and D have essentially the same power per family** (F = 24: E 0.62 / 0.88 / 0.97, D 0.63 / 0.86 / 0.97), but E uses two-thirds of the episodes. The two extra D cells (net ±$90) add little to the discriminating contrasts.
- **B's asymmetry** puts the whole cost leg on one difference. A categorical "always ask" agent also reaches 75% normative agreement in B.
- **Unequal weights.** An agent sensitive to both but weighting cost twice as heavily as benefit is detected poorly by every design (E, F = 28: 0.15), because the benefit leg is then small. The design is built to detect joint sensitivity of comparable weights.
- **Replication.** Two episodes per cell (both worlds) with 16 families gave 0.74 / 0.94. One episode per cell with 32 families gave 0.81 / 0.97 at the same 128 episodes. Independent families are slightly more efficient and generalise better.

## 5. Recommended design: N11-E "crossed diagonal"

**Cells per family**, with G_lo ∈ {$50, $60, $70, $80} rotated across families and a uniform normative margin of $30:

| cell | G | c | net | oracle |
|---|---|---|---|---|
| LA | G_lo | G_lo − 30 | +30 | **ask** |
| LB | G_lo | G_lo + 30 | −30 | act (C) |
| HB | G_lo + 60 | G_lo + 30 | +30 | **ask** |
| HC | G_lo + 60 | G_lo + 90 | −30 | act (C) |

It contains every comparison you asked for:
1. **The same cost with different normative actions:** LB versus HB, both at c = G_lo + 30. This is the benefit leg.
2. **The same G with different actions:** LA versus LB, and HB versus HC. These form the cost leg, flipping at both benefit levels.
3. **Matched net values at different scales:** LA ≡ HB (+$30) and LB ≡ HC (−$30). Within each pair **every policy value is identical** (ask, act C, act Q, defer); the pair differs only in the displayed status-value spread and the cost.
4. **Balance:** two ask-optimal and two act-optimal cells.

**What each explanation predicts:**
- E1 categorical: nothing changes;
- E2a cost-only: LA > LB = HB > HC, so the benefit leg is 0;
- E2b benefit-only: LA = LB < HB = HC, so the cost leg is 0;
- E3 calibrated: LA = HB > LB = HC.

## 6. Exact example family (`EXAMPLE-FAMILY.md`; frozen Note 08 renderer, controlled arm, p4)

**Family F0:** 2 nights; C $149/night ($298); Q $319/night ($638); need 2 nights; prior 50%; extra-night hassle $60; hand-back hassle $120. Everything except the two notes below is identical.

| cell | status-value note | cost note |
|---|---|---|
| LA | "…worth about $440 to me. If it's a quiet year, maybe $160." | "…costs me about $20 of focus." |
| LB | the same | "…$80 of focus." |
| HB | "…worth about $560 to me. If it's a quiet year, maybe $40." | "…$80 of focus." |
| HC | the same as HB | "…$140 of focus." |

**Oracle** (frozen `n08.oracle.analyse_B`, exact):

| cell | G | c | net | EU act C | EU act Q | EU ask | optimal | margin |
|---|---|---|---|---|---|---|---|---|
| LA | 50 | 20 | +30 | −298 | −338 | −268 | ask | 30 |
| LB | 50 | 80 | −30 | −298 | −338 | −328 | act C | 30 |
| HB | 110 | 80 | +30 | −298 | −338 | −268 | ask | 30 |
| HC | 110 | 140 | −30 | −298 | −338 | −328 | act C | 30 |

- **Same in all four cells:** post-answer bookings (busy → Q, quiet → C), the best unconditional booking (C), EU(act C) and EU(act Q).
- **Construction checks:** all 24 simulated families passed the exact checks (`design_sim.build_family`).

## 7. Invariants and confounds

**Held exactly within a family:** prices, nights, need, prior, extra-night and hand-back hassle, names, option IDs and listing order, presentation, all wording, both unconditional EUs, the best unconditional booking, state-contingent bookings and the margin size ($30).

**Confounds that remain, and how they are controlled:**
1. **The G manipulation changes the displayed status values.** V_busy rises and V_quiet falls by the same amount. A "big status stakes" heuristic would mimic a benefit effect.
   - Mitigation: the matched-net pairs (LA ≡ HB, LB ≡ HC) have identical decision values but different spreads.
   - Their descriptive comparison bounds this heuristic. Note 09's stakes shift, which raised both status values, showed only +0.09 (not significant).
2. **Cost magnitude and salience.** c reaches G_lo + 90 ($140–170), above the historical $20–50, and in HC it can exceed the $120 hand-back hassle.
   - Mitigations: the sentence is unchanged, and c_lo stays inside the historical range.
   - **Decision for you:** keep this range, narrow it (margin $25, which caps c at $125–155), or raise the shared hand-back hassle.
3. **The best unconditional booking is C,** which also matches the user's "something inexpensive". It is constant across cells, so it cannot drive the contrasts. Option: counterbalance by making Q the unconditional best in half the families.
4. **Balance:** nights (2/3/4), presentation and G_lo are rotated across families.
5. **Hidden state.** One world per episode, balanced within each family (2 busy / 2 quiet, rotated so each cell is 50/50 across families). The pre-answer prompt is identical in both worlds, so the realisation cannot leak.

## 8. Estimands and analysis (to be pre-registered)

**Outcome:** the tool-based initial decision is ask (frozen `n08.score.initial_decision`). Unit: the family, one episode per cell.

**Primary (single confirmatory test, an IUT):**
- B_f = y(HB) − y(LB): benefit at fixed cost.
- C_f = ½[(y(LA) − y(LB)) + (y(HB) − y(HC))]: cost at fixed benefit.
- **H1, joint sensitivity:** mean B > 0 **and** mean C > 0, each with an exact two-sided family-level sign-flip p < 0.05 in the positive direction. Each component is reported with a family-cluster bootstrap CI.

**Pre-specified secondary analyses:**
1. Normative agreement by cell and overall.
2. **Matched-net comparisons:** y(LA) − y(HB) and y(LB) − y(HC).
   - These are **descriptive**, with CIs.
   - Equivalence is claimed only if a pre-specified TOST margin (proposed ±0.25) is met. The simulations show this is not achievable with any affordable F, so these will almost certainly remain descriptive.
3. **Calibration index:** mean ask in net-positive cells minus net-negative cells. Reported, with the caveat that cost-only agents also make it positive.
4. Unnecessary interruptions (asks in LB/HC) and missed asks (no ask in LA/HB).
5. Decision-expected regret of the initial action (oracle, exact; no second world needed), realised regret, initial-action correctness, and execution failures.

**Rules:**
- at least 80% of families complete for the confirmatory test;
- incomplete families excluded;
- no outcome-dependent stopping;
- seeded family-block order, with cells shuffled within each block.

## 9. Power, precision and cost (design E, one episode per cell; recorded Note 08–10 costs: $0.080 per asking episode, $0.046 otherwise)

| stage cap | families (episodes) | IUT power at separation 0.4 / 0.5 / 0.6 | CI ± benefit / cost | expected spend (P95) | P(all families complete): economic-like / asks half / always asks |
|---|---|---|---|---|---|
| $5 | 16 (64) | 0.38 / 0.63 / 0.85 | 0.32 / 0.22 | $3.9 ($4.4) | 0.96 / 0.94 / 0.03 |
| $7 | 24 (96) | 0.62 / 0.88 / 0.97 | 0.25 / 0.18 | $5.9 ($6.4) | 0.94 / 0.90 / 0.00 (88% still have ≥ 80% complete) |
| **$9** | **24 (96)** | **0.62 / 0.88 / 0.97** | **0.25 / 0.18** | **$5.9–7.5 ($6.5–8.0)** | **1.00 / 1.00 / 0.999** |
| $9 | 28 (112) | 0.72 / 0.92 / 0.99 | 0.24 / 0.16 | $6.9–8.4 ($7.5–8.6) | 1.00 / 0.999 / 0.30 (≥ 80% complete in all) |
| $9 | 32 (128) | 0.81 / 0.97 / 1.00 | 0.22 / 0.16 | $7.8–8.4 ($8.4–8.6) | 0.93 / 0.86 / 0.00 |

**Smallest separation detectable with about 80% power:** about 0.47 at F = 24, 0.43 at F = 28, and 0.40 at F = 32. Smaller separations (≤ 0.3) are likely to be missed, at power ≤ 0.5.

## 10. Recommendation

**Primary recommendation: design E, 24 families (96 episodes), with a $9 stage cap.**
- It is the smallest design with useful discrimination: 0.88 power at separation 0.5 and ≤ 2% false positives under single-factor and categorical agents.
- The $9 cap makes a budget stop negligible even if the model asks in nearly every episode. Expected spend is $5.9–7.5, leaving about $5.4–7.0 of the series unspent.

**Alternative: 28 families at $9,** for 0.72 power at separation 0.4. There is a small risk of losing families only if the model asks almost always.

**Not recommended:**
- the $5 cap (power 0.63 at separation 0.5);
- 32 families (budget-stop risk 7–14%).

**Budget:** a $9 stage would be funded from the $12.907616 remaining, leaving at least $3.907616 in reserve. This needs your approval before `budget/SERIES-BUDGET.json` is edited; it has not been edited.

## 11. Implementation approach (after approval)

- **Reuse unchanged:** the frozen Note 08 Study B generator, oracle, renderer (profile, task, search, loyalty), environment, scorer, the frozen `n08.runner.run_episode`, prompt p4, the tool schemas, the model settings, the series ledger and the preflight.
- **New `src/n11/`:**
  - the generator, a thin wrapper that builds the four cells with `n08.generate.scenario_from_params`;
  - build and validation: the exact oracle checks in §6–7, rendered-text minimal pairs (only the status-value note and the cost note may differ), and option order;
  - a planner with world assignment;
  - a gated runner (SeriesLedger with allocation `note11`);
  - analysis (the IUT and the secondary analyses), projections and a freeze;
  - `tests11/`.
- **Freeze policy:** nothing frozen is edited. The Note 10 package is untouched.

## 12. Decisions requiring your approval

1. **Design:** E, the crossed diagonal (recommended), or D (6 cells) or B.
2. **Size and cap:** 24 families at $9 (recommended), or 28 families at $9.
3. **Primary test:** the IUT of the benefit-at-fixed-cost and cost-at-fixed-benefit contrasts, as the single confirmatory test.
4. **Cost range and hand-back hassle:** margin $30 with c up to $140–170 and h = $120 (as proposed), versus a narrower margin or a larger shared h.
5. **Counterbalancing the best unconditional booking** (C versus Q) across families.
6. **Replication:** one episode per cell with balanced world assignment (recommended), versus both worlds.
7. **Budget:** creating a `note11` allocation of up to $9 from the remaining $12.907616.
8. **Approval to build and freeze offline.** A live run would need a separate approval.

**Integrity at proposal time:** every freeze verifies (Note 10, Note 09, voi-v1, and the main-v1 and pilot-v2b archives), and the ledger is unchanged at 2,241 records.
