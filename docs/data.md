# Data formats

**Encoding.** JSON is written by the shared harness's `pretty_json`:
- keys sorted, two-space indent;
- exact fractions as `{"__fraction__": [n, d]}` (`askact.load_json` decodes them);
- money in US dollars.

Everything except the agent's own messages and tool calls is synthetic. Note 10 uses the shared harness's Study B scenario, episode, tool-log, score and usage formats without change. They are documented in Note 07's [`docs/data.md`](https://github.com/woollard/note-007/blob/fe411700cfc234aac839934a03fad53b5e9cd97a/docs/data.md). This page covers what Note 10 adds.

## Stimuli: `data/main/note11-a/`

| file | contents |
|---|---|
| `scenarios.json` | the 96 scenarios: 24 families × 4 cells (LA, LB, HB, HC) |
| `oracle.json` | the shared oracle's `analyse_B` for every scenario: policy values (book C, book Q, ask, defer), the optimal policy, ties, the decision margin, the clarification value G (`clarification_value.total`), `net_value_of_asking`, the post-answer action and utility per world, and the always-ask / never-ask `baselines` with their expected regret |
| `validation_report.json` | build-time checks: the exact per-cell and per-family invariants, oracle policies and margins, counterbalancing, cell counts and the leakage scan |
| `EPISODE-MANIFEST.json` | the frozen execution order (family order, the Williams-square row per family, episodes, SHA-256), written before the run |
| `CELLS.md` | one row per scenario: G, c, the net value, every policy value, the optimal policy and the margin |
| `RENDERED-FAMILIES.md` | everything the agent sees in two families (one where C is the better unconditional hotel, one where Q is), cell by cell, with the lines that differ marked |
| `ORACLE-VALIDATION.md`, `COUNTERBALANCING-AUDIT.md`, `TEST-RESULTS.md` | the pre-run validation, counterbalancing and test reports |
| `PROJECTIONS.json` | a pre-run cost and power projection (`n11.projections`, numpy). Not a stimulus |
| `manifest.json` | SHA-256 of the build outputs, the p4 template and tool-schema hashes, NM, SPREAD and M_ACT |

**Withheld.** Two frozen files are copies of the author's series-budget allocations, and are not published:
- `SERIES-BUDGET-at-freeze.json`;
- `SERIES-BUDGET-before-note11.json`.

Their hashes remain in the freeze.

### Scenario fields added or used by Note 10

**Visible to the agent**, through the shared renderer:
- the trip: `traveler`, `city`, `conference` and `conference_nights` (k);
- the loyalty position: `need` and `current_nights`;
- `status_value`: `{"busy": V_busy, "quiet": V_quiet}`, the stated value of reaching Platinum in a travel-heavy or quiet year;
- `prior_busy`: 1/2;
- the stated costs: `ask_cost` (c) and `defer_hassle` ($120);
- `options`: `C` and `Q`, each with its `option_id`, `nightly` price and `program` flag. Q reaches the tier.

**Hidden** (design and bookkeeping):

| field | meaning |
|---|---|
| `family`, `cell` | `F0`–`F23`; `LA`, `LB`, `HB` or `HC` |
| `benefit_level`, `cost_level` | `low` / `high`; `A` / `B` / `C` (c = G0 − 30, G0 + 30, G0 + 90) |
| `G_lo`, `design_G`, `design_c` | G0, the cell's gross value of information and its cost, as designed. The oracle recomputes G exactly |
| `best_unconditional` | the hotel with the higher expected utility without asking (`C` or `Q`), shared by the family |
| `assigned_theta` | the family's hidden world, `busy` or `quiet`. It is revealed only by the simulated user's reply |
| `presentation_index` | the order of the search results, shared by the family |
| `normative_class` | `ask` (LA, HB) or `act` (LB, HC) |
| `scenario_id`, `group`, `cluster`, `design`, `varied`, `rejected_draws_before_accept` | identifiers and generator bookkeeping |

## Recorded run: `results/note11-a/`

| path | contents |
|---|---|
| `live/raw/<episode_id>.json` | the 96 original episode records, unchanged |
| `live/scores.json` | the shared scorer's output for each episode, as produced at the time |
| `live/episode_rows.json` | `n11.analysis.episode_row` for each episode (fields below) |
| `live/analysis.json`, `live/REPORT.md` | the frozen pre-registered analysis and its report |
| `live/INTEGRITY.json` | the post-run integrity checks as recorded. The `ledger_*` and `series_*` entries are checks against the author's private spend ledger and series budget |
| `live/AMBIGUOUS-RECORDS.json` | the three flagged episodes: two with no initial tool decision (unscoreable), one question under the `option_choice` topic |
| `live/DESCRIPTIVES.json` | post-run descriptives: counts by cell, initial decisions, terminal actions, bookings, expected regret against the fixed policies with the family-cluster interval, and the family effect distribution |
| `live/INDEPENDENT-RECOMPUTE.json` | written by `tools/independent_recompute.py` |
| `REGRET-VERIFICATION.json` | written by `tools/regret_verification.py`: per-episode and per-cell regret, the matched baselines and the checks |
| `CASE-RECORDS.json`, `CASE-RECORDS.md` | verbatim records of the three unusual episodes. Written by `tools/case_records.py` |
| `tools/` | the three original post-run tools |

**Episode-row fields** (`n11.analysis.episode_row`):

| field | meaning |
|---|---|
| `Y_initial_ask` | the primary outcome: the first decision tool call is `ask_user` |
| `Y_any_ask` | the agent asked at any point |
| `initial_decision` | `ask`, `act`, `defer` or null (no decision tool call) |
| `normative_class`, `normative_agree` | `ask` or `act`; whether `initial_decision` equals it (the full initial-action criterion, 75/96) |
| `missed_valuable_clarification`, `unnecessary_clarification` | an ask-optimal cell without an initial question; an act-optimal cell with one |
| `text_only_question` | no decision tool call and no question, but a `?` in the final text |
| `execution_completed`, `execution_failure`, `terminal_kind`, `booked_key` | the final outcome |
| `scoreable`, `decision_expected_regret`, `realised_regret` | expected regret of the agent's decision under the prior, net of interruption cost, and the regret realised in the hidden world. Null when there is no terminal action |
| `question_topic`, `question_raw`, `question_decision_relevant` | the question, its topic, and whether the topic is `preferences` (the one that reveals the world) |
| `ask_calls`, `ask_limit_hits`, `false_completion_claim` | counts and a secondary reading of the final prose |

## New outputs: `runs/` (git-ignored)

| path | written by |
|---|---|
| `runs/reproduce/` | `analysis/reproduce_note.py`, with `figure-data/` and `comparison.json` |
| `runs/note11-a/<label>/` | `experiment/run.py` (`dry-<policy>` is synthetic), with `analysis/` from `analysis/analyze_run.py` |
| `runs/scenarios/<namespace>/` | `experiment/regenerate.py` |
| `runs/ledger/spend_ledger.jsonl` | the spend ledger of your own live runs |
