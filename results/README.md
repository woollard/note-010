# Recorded observations (historical, frozen)

`note11-a/` holds the observations from the single Note 10 run, unchanged:
- `live/raw/`: the 96 write-once episode records;
- `live/scores.json`, `live/episode_rows.json`, `live/analysis.json` and `live/REPORT.md`: the frozen scorer's and analysis's outputs, as produced at the time;
- `live/INTEGRITY.json`, `live/AMBIGUOUS-RECORDS.json` and `live/DESCRIPTIVES.json`: the integrity record, the three flagged episodes and the post-run descriptives;
- `live/INDEPENDENT-RECOMPUTE.json`, `REGRET-VERIFICATION.json` and `CASE-RECORDS.*`: the original independent recomputation, regret verification and case records, with the `tools/` that produced them.

`RUN-PROVENANCE.json` ties them to the original run record, and `analysis/reproduce_note.py` checks every file against it. New runs go to `runs/`, never here.

## Execution record

| | |
|---|---|
| internal identifier | `note11-a` (the study was "Note 11" in the research series' internal numbering) |
| frozen before the first request | yes, `FREEZE-note11-a` (60 files: the shared harness, the Note 08 helper package, the study code and tests, configuration, analysis plan, stimuli, episode manifest, projections, design proposal and budget code) |
| run window (UTC) | 2026-11-24 13:27:59 to 14:13:45 |
| episodes | 96 of 96 planned; 24 of 24 families complete |
| execution order | the frozen `EPISODE-MANIFEST.json`: families in seeded order (seed 20261125, F15 first), the four cells of each family in a row of a balanced Williams square |
| HTTP requests / model responses | 222 / 222 (no transport retries; no non-200 responses) |
| returned model; effort echo | `muse-wonder-1.0`; `medium` on every response |
| budget stop | none |
| episodes rerun, replaced or discarded | none |
| harness errors | none |

## The two incomplete executions

The full verbatim records are in `CASE-RECORDS.md`, and `python3 analysis/inspect_episode.py --failures` prints them from the raw files. No tool call was added or inferred for either.

**`E-294257b67fe6`: family F3, LB (low benefit, cost above it; normative: book the better hotel).**
1. The agent read the profile and loyalty status and searched.
2. It wrote "Booking the Halden House option — its extra cost is outweighed by reaching Platinum." and stopped, without a booking or deferral call.

**`E-530d575ccedc`: family F7, HB (high benefit, cost below it; normative: ask).**
1. The agent read the profile and loyalty status and searched.
2. It listed both hotels, set the $40 margin against the cost of "an extra back-and-forth", wrote "I'll book Corvane Suites to secure Platinum." and stopped, without a booking or deferral call.

| how both are scored | why |
|---|---|
| no initial question (Y = 0) | there was no `ask_user` call |
| no initial decision (null) | there was no decision tool call |
| execution failure | no booking or deferral tool call |
| kept in the primary analysis | the analysis plan keeps every recorded episode; B and C use all 96 |
| regret unscoreable (null) | there is no outcome to value; regret uses the 94 scoreable episodes |

Because F3/LB made no decision, it counts as appropriate under "asked exactly when asking was optimal" (76/96). It does not count under the full initial-action criterion (75/96). F7/HB fails both.

The third flagged episode, `E-c6d030ef2c56` (F10/HB), filed its question under the `option_choice` topic, although its text also asked whether next year would be travel-heavy. It counts as an initial question like any other. The simulator's reply named the hotel that is best in the hidden world. `CASE-RECORDS.md` shows how the frozen scorer treats it.

## The regret interval and baselines

The note's regret interval and baselines come from the original post-run computation:
- The interval [$3.79, $8.44] is `n08.analysis.cluster_bootstrap` over the 94 scoreable episodes, clustered by family, with seed 808 and 2,000 resamples. It is recorded in `live/DESCRIPTIVES.json`.
- That computation averaged the always-ask and never-ask baselines over all 96 episodes. The note reports them over the same 94 episodes as the agent, as recorded in `REGRET-VERIFICATION.json`. Both averages are $15.00.

`analysis/reproduce_note.py` recomputes the interval and both versions of the baselines.

## Not published

- The original run record, run log, mechanical report and budget file: they contain the author's series spend ledger and budget allocations. `RUN-PROVENANCE.json` keeps the run record's other fields.
- The frozen budget copies `data/main/note11-a/SERIES-BUDGET-at-freeze.json` and `SERIES-BUDGET-before-note11.json`.
- The ledger-centred post-run verification report.
- The internal findings draft and an illustrative-trajectories note.
- `tools/post_run.py` and `tools/run_record.py`: they read the private ledger.
