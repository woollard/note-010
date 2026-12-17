# note11-a regression-test results (recorded at freeze, 2026-11-23; offline, network disabled)

## Note 11 suite

```text
$ PYTHONPATH=src python3 -m unittest discover -s tests11 -v
test_contrasts (test_note11.Analysis.test_contrasts) ... ok
test_exact_sign_flip_equals_frozen_enumeration (test_note11.Analysis.test_exact_sign_flip_equals_frozen_enumeration) ... ok
test_incomplete_families_excluded_and_minimum (test_note11.Analysis.test_incomplete_families_excluded_and_minimum) ... ok
test_iut_rejects_single_factor_agents (test_note11.Analysis.test_iut_rejects_single_factor_agents) ... ok
test_iut_supported_for_normative_agent (test_note11.Analysis.test_iut_supported_for_normative_agent) ... ok
test_negative_direction_never_supports (test_note11.Analysis.test_negative_direction_never_supports) ... ok
test_frozen_budget_tests_still_pass_on_the_historical_config (test_note11.Budget.test_frozen_budget_tests_still_pass_on_the_historical_config) ... ok
test_live_config_matches_frozen_copy_and_preflight (test_note11.Budget.test_live_config_matches_frozen_copy_and_preflight) ... ok
test_note11_ledger_caps_bind_on_a_temp_ledger (test_note11.Budget.test_note11_ledger_caps_bind_on_a_temp_ledger) ... ok
test_run_budget (test_note11.Budget.test_run_budget) ... ok
test_episode_rows_from_mock_policies (test_note11.Classifier.test_episode_rows_from_mock_policies) ... ok
test_initial_decision (test_note11.Classifier.test_initial_decision) ... ok
test_question_classifier_frozen (test_note11.Classifier.test_question_classifier_frozen) ... ok
test_second_question_is_refused (test_note11.Classifier.test_second_question_is_refused) ... ok
test_assignment_table (test_note11.Counterbalancing.test_assignment_table) ... ok
test_balance (test_note11.Counterbalancing.test_balance) ... ok
test_forward_order_lists_independent_first (test_note11.Counterbalancing.test_forward_order_lists_independent_first) ... ok
test_build_byte_identical_to_disk (test_note11.EpisodeLoopAndDeterminism.test_build_byte_identical_to_disk) ... ok
test_dry_run_records_score (test_note11.EpisodeLoopAndDeterminism.test_dry_run_records_score) ... ok
test_generation_deterministic (test_note11.EpisodeLoopAndDeterminism.test_generation_deterministic) ... ok
test_live_refuses_without_approval (test_note11.EpisodeLoopAndDeterminism.test_live_refuses_without_approval) ... ok
test_plan_equals_frozen_manifest (test_note11.EpisodeLoopAndDeterminism.test_plan_equals_frozen_manifest) ... ok
test_hidden_fields_never_rendered (test_note11.HiddenState.test_hidden_fields_never_rendered) ... ok
test_pre_answer_inputs_identical_across_worlds (test_note11.HiddenState.test_pre_answer_inputs_identical_across_worlds) ... ok
test_every_cell_and_family_passes (test_note11.Invariants.test_every_cell_and_family_passes) ... ok
test_invalid_draws_are_redrawn_not_relaxed (test_note11.Invariants.test_invalid_draws_are_redrawn_not_relaxed) ... ok
test_noncanonical_policies_are_not_claimed_equal (test_note11.Invariants.test_noncanonical_policies_are_not_claimed_equal) ... ok
test_specific_invariants (test_note11.Invariants.test_specific_invariants) ... ok
test_tampering_is_rejected (test_note11.Invariants.test_tampering_is_rejected) ... ok
test_benefit_pair_changes_only_status_numbers (test_note11.MinimalPairs.test_benefit_pair_changes_only_status_numbers) ... ok
test_cost_pairs_change_only_the_cost_number (test_note11.MinimalPairs.test_cost_pairs_change_only_the_cost_number) ... ok
test_no_value_of_information_or_new_instruction (test_note11.MinimalPairs.test_no_value_of_information_or_new_instruction) ... ok
test_cells (test_note11.NormativeActions.test_cells) ... ok
test_G_formula_both_constructions (test_note11.OracleUtilities.test_G_formula_both_constructions) ... ok
test_hand_computed_family_F0 (test_note11.OracleUtilities.test_hand_computed_family_F0) ... ok
Ran 35 tests in 3.161s
OK
```

## Historical suites against the live (reallocated) budget configuration

Failures marked *pre-existing* also fail on a clean checkout of 70b8b2f (approvals recorded after those freezes). The others follow from closing the Note 09 / Note 10 allocations (ANALYSIS-PLAN-note11-a.md §9). No frozen file was edited; every freeze verifies.

### tests
```text
$ PYTHONPATH=src python3 -m unittest discover -s tests
FAIL: test_main_needs_explicit_approval (test_main.Budget.test_main_needs_explicit_approval)
FAIL: test_voi_requires_approval (test_voi.Budget.test_voi_requires_approval)
Ran 184 tests in 12.542s
FAILED (failures=2)
```
### tests09
```text
$ PYTHONPATH=src python3 -m unittest discover -s tests09
ERROR: test_series_ledger_enforces_allocation_on_temp_ledger (test_note09.Gates.test_series_ledger_enforces_allocation_on_temp_ledger)
FAIL: test_live_refuses_without_flag_and_without_approval (test_note09.Gates.test_live_refuses_without_flag_and_without_approval)
FAIL: test_series_preflight (test_note09.Gates.test_series_preflight)
Ran 16 tests in 0.571s
FAILED (failures=2, errors=1)
OK (archive)
OK (archive)
```
### tests10
```text
$ PYTHONPATH=src python3 -m unittest discover -s tests10
ERROR: test_series_ledger_enforces_note10_allocation (test_note10.PlanGatesBudget.test_series_ledger_enforces_note10_allocation)
FAIL: test_live_refuses (test_note10.PlanGatesBudget.test_live_refuses)
FAIL: test_series_preflight (test_note10.PlanGatesBudget.test_series_preflight)
FAIL: test_rebuild_byte_identical_and_valid (test_note10.Stimuli.test_rebuild_byte_identical_and_valid)
Ran 23 tests in 5.708s
FAILED (failures=3, errors=1)
OK (archive)
OK (archive)
```
### budget/test_series_budget.py
```text
$ python3 -m unittest budget/test_series_budget.py
ERROR: test_allocation_cap_binds (budget.test_series_budget.SeriesLedgerTests.test_allocation_cap_binds)
ERROR: test_reserve_within_allocation_and_history_preserved (budget.test_series_budget.SeriesLedgerTests.test_reserve_within_allocation_and_history_preserved)
ERROR: test_series_ceiling_binds (budget.test_series_budget.SeriesLedgerTests.test_series_ceiling_binds)
FAIL: test_real_config_is_consistent (budget.test_series_budget.ConfigTests.test_real_config_is_consistent)
Ran 11 tests in 0.025s
FAILED (failures=1, errors=3)
```

Against the byte copy of the pre-reallocation configuration (`SERIES-BUDGET-before-note11.json`) all 11 budget tests pass (tests11 `test_frozen_budget_tests_still_pass_on_the_historical_config`).

| suite | failing test | cause |
|---|---|---|
| tests | test_main.Budget.test_main_needs_explicit_approval | pre-existing (main-v1 approved) |
| tests | test_voi.Budget.test_voi_requires_approval | pre-existing (voi-v1 approved) |
| tests09 | test_live_refuses_without_flag_and_without_approval | pre-existing (note09-a approved) |
| tests09 | test_series_preflight; test_series_ledger_enforces_allocation_on_temp_ledger | Note 09 allocation closed |
| tests10 | test_live_refuses | pre-existing (note10-a approved) |
| tests10 | test_series_preflight; test_series_ledger_enforces_note10_allocation | Note 10 allocation closed |
| tests10 | test_rebuild_byte_identical_and_valid | rebuild regenerates the at-freeze budget snapshot from the live config (frozen files unchanged) |
| budget | 4 of 11 | assert the pre-reallocation allocation values |
