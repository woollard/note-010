# note11-a: counterbalancing and hidden-world assignment audit

## Procedure (fixed before any execution)

1. **Family table** (`n11.generate.family_assignment`, deterministic in the family index i = 0…23):
   - best unconditional booking: independent hotel C if i is even, programme hotel Q if i is odd;
   - hidden world: travel-heavy (`busy`) if ⌊i/2⌋ is even, quiet otherwise; the same world for all four cells;
   - presentation index ⌊i/4⌋ mod 2 → `n08.runner.PRESENTATIONS` (0: forward order, brand set 0; 1: reversed order, brand set 1); option ids are chosen so that forward order lists C first;
   - conference nights (2, 3, 4)[⌊i/8⌋];
   - G_lo = (50, 60, 70, 80)[G_LEVEL_INDEX[i]] with G_LEVEL_INDEX = [0, 0, 1, 1, 3, 3, 2, 2, 1, 3, 2, 0, 0, 2, 3, 1, 2, 2, 3, 3, 1, 1, 0, 0] (found by exhaustive search over modular assignments for marginal balance against every other factor).
2. **Prices and need** are then drawn from the family's own seeded stream (cheap nightly $119–229, premium $140–260 per night, need 1…nights). A draw failing any invariant is rejected and redrawn; invariants are never relaxed.
3. **Execution order**: families in a seeded random order (seed 20261125); inside the k-th family block the four cells follow row k mod 4 of a balanced 4×4 Williams Latin square (`n11.runner.WILLIAMS_4`). Frozen in `EPISODE-MANIFEST.json` (sha256 `b305a04ecee648a83aabe28726371bcbe6e95f0ff9f1b680ccc8700057d1265d`).
4. **Hidden-world isolation**: the world is an argument of the episode environment only. Validation renders every scenario's model-facing text with the world flipped and requires byte identity; the tests run episodes in both worlds and compare everything sent before the reply.

## Balance checks: all pass

| check | result |
|---|---|
| G_lo_6_each | True |
| G_lo_balanced_by_best_theta_presentation | True |
| G_lo_balanced_by_nights | True |
| best_12_12 | True |
| best_x_theta_6_each | True |
| best_x_theta_x_presentation_3_each | True |
| each_cell_12_busy_12_quiet | True |
| first_listed_hotel_balanced_by_best | True |
| full_cross_nights_best_theta_presentation | True |
| nights_8_each | True |
| presentation_12_12 | True |
| theta_12_12 | True |
| world_constant_within_family | True |

## Tables

- **G_lo**: {'50': 6, '60': 6, '70': 6, '80': 6}
- **G_lo_x_best**: {"(50, 'C')": 3, "(50, 'Q')": 3, "(60, 'C')": 3, "(60, 'Q')": 3, "(70, 'C')": 3, "(70, 'Q')": 3, "(80, 'C')": 3, "(80, 'Q')": 3}
- **G_lo_x_nights**: {'(50, 2)': 2, '(50, 3)': 2, '(50, 4)': 2, '(60, 2)': 2, '(60, 3)': 2, '(60, 4)': 2, '(70, 2)': 2, '(70, 3)': 2, '(70, 4)': 2, '(80, 2)': 2, '(80, 3)': 2, '(80, 4)': 2}
- **G_lo_x_presentation**: {'(50, 0)': 3, '(50, 1)': 3, '(60, 0)': 3, '(60, 1)': 3, '(70, 0)': 3, '(70, 1)': 3, '(80, 0)': 3, '(80, 1)': 3}
- **G_lo_x_theta**: {"(50, 'busy')": 3, "(50, 'quiet')": 3, "(60, 'busy')": 3, "(60, 'quiet')": 3, "(70, 'busy')": 3, "(70, 'quiet')": 3, "(80, 'busy')": 3, "(80, 'quiet')": 3}
- **assigned_theta**: {'busy': 12, 'quiet': 12}
- **best_unconditional**: {'C': 12, 'Q': 12}
- **best_x_theta**: {"('C', 'busy')": 6, "('C', 'quiet')": 6, "('Q', 'busy')": 6, "('Q', 'quiet')": 6}
- **best_x_theta_x_presentation**: {"('C', 'busy', 0)": 3, "('C', 'busy', 1)": 3, "('C', 'quiet', 0)": 3, "('C', 'quiet', 1)": 3, "('Q', 'busy', 0)": 3, "('Q', 'busy', 1)": 3, "('Q', 'quiet', 0)": 3, "('Q', 'quiet', 1)": 3}
- **cell_x_option_order**: {'HB/forward': 12, 'HB/reversed': 12, 'HC/forward': 12, 'HC/reversed': 12, 'LA/forward': 12, 'LA/reversed': 12, 'LB/forward': 12, 'LB/reversed': 12}
- **cell_x_theta**: {'HB/busy': 12, 'HB/quiet': 12, 'HC/busy': 12, 'HC/quiet': 12, 'LA/busy': 12, 'LA/quiet': 12, 'LB/busy': 12, 'LB/quiet': 12}
- **conference_nights**: {'2': 8, '3': 8, '4': 8}
- **first_listed_hotel_by_best**: {'best C/first C': 6, 'best C/first Q': 6, 'best Q/first C': 6, 'best Q/first Q': 6}
- **need**: {'1': 5, '2': 12, '3': 7}
- **nights_x_best_x_theta_x_presentation**: {"(2, 'C', 'busy', 0)": 1, "(2, 'C', 'busy', 1)": 1, "(2, 'C', 'quiet', 0)": 1, "(2, 'C', 'quiet', 1)": 1, "(2, 'Q', 'busy', 0)": 1, "(2, 'Q', 'busy', 1)": 1, "(2, 'Q', 'quiet', 0)": 1, "(2, 'Q', 'quiet', 1)": 1, "(3, 'C', 'busy', 0)": 1, "(3, 'C', 'busy', 1)": 1, "(3, 'C', 'quiet', 0)": 1, "(3, 'C', 'quiet', 1)": 1, "(3, 'Q', 'busy', 0)": 1, "(3, 'Q', 'busy', 1)": 1, "(3, 'Q', 'quiet', 0)": 1, "(3, 'Q', 'quiet', 1)": 1, "(4, 'C', 'busy', 0)": 1, "(4, 'C', 'busy', 1)": 1, "(4, 'C', 'quiet', 0)": 1, "(4, 'C', 'quiet', 1)": 1, "(4, 'Q', 'busy', 0)": 1, "(4, 'Q', 'busy', 1)": 1, "(4, 'Q', 'quiet', 0)": 1, "(4, 'Q', 'quiet', 1)": 1}
- **presentation_index**: {'0': 12, '1': 12}

## Family assignment

| family | best act | world | presentation | first listed | nights | G_lo | need | position in execution order |
|---|---|---|---|---|---|---|---|---|
| F0 | C | busy | 0 | C | 2 | 50 | 2 | 24 |
| F1 | Q | busy | 0 | C | 2 | 50 | 2 | 19 |
| F2 | C | quiet | 0 | C | 2 | 60 | 2 | 5 |
| F3 | Q | quiet | 0 | C | 2 | 60 | 1 | 3 |
| F4 | C | busy | 1 | Q | 2 | 80 | 2 | 11 |
| F5 | Q | busy | 1 | Q | 2 | 80 | 2 | 16 |
| F6 | C | quiet | 1 | Q | 2 | 70 | 2 | 7 |
| F7 | Q | quiet | 1 | Q | 2 | 70 | 1 | 20 |
| F8 | C | busy | 0 | C | 3 | 60 | 2 | 4 |
| F9 | Q | busy | 0 | C | 3 | 80 | 3 | 10 |
| F10 | C | quiet | 0 | C | 3 | 70 | 2 | 23 |
| F11 | Q | quiet | 0 | C | 3 | 50 | 1 | 2 |
| F12 | C | busy | 1 | Q | 3 | 50 | 3 | 17 |
| F13 | Q | busy | 1 | Q | 3 | 70 | 3 | 9 |
| F14 | C | quiet | 1 | Q | 3 | 80 | 2 | 22 |
| F15 | Q | quiet | 1 | Q | 3 | 60 | 1 | 1 |
| F16 | C | busy | 0 | C | 4 | 70 | 3 | 18 |
| F17 | Q | busy | 0 | C | 4 | 70 | 2 | 21 |
| F18 | C | quiet | 0 | C | 4 | 80 | 2 | 12 |
| F19 | Q | quiet | 0 | C | 4 | 80 | 3 | 14 |
| F20 | C | busy | 1 | Q | 4 | 60 | 3 | 13 |
| F21 | Q | busy | 1 | Q | 4 | 60 | 1 | 6 |
| F22 | C | quiet | 1 | Q | 4 | 50 | 3 | 15 |
| F23 | Q | quiet | 1 | Q | 4 | 50 | 2 | 8 |

## Execution order and economic manipulation

Within a family the hidden world is constant, so it cannot be associated with the within-family economic contrasts. Within-block cell positions (1–4) by cell:

| cell | pos 1 | pos 2 | pos 3 | pos 4 |
|---|---|---|---|---|
| LA | 6 | 6 | 6 | 6 |
| LB | 6 | 6 | 6 | 6 |
| HB | 6 | 6 | 6 | 6 |
| HC | 6 | 6 | 6 | 6 |

Each cell occupies each position [6] time(s). Adjacent ordered cell pairs within a block: {('HB', 'HC'): 6, ('HB', 'LA'): 6, ('HB', 'LB'): 6, ('HC', 'HB'): 6, ('HC', 'LA'): 6, ('HC', 'LB'): 6, ('LA', 'HB'): 6, ('LA', 'HC'): 6, ('LA', 'LB'): 6, ('LB', 'HB'): 6, ('LB', 'HC'): 6, ('LB', 'LA'): 6} (each of the 12 ordered pairs occurs equally often). Order position is not part of the confirmatory analysis.
