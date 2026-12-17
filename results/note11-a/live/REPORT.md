# note11-a report (mechanical)

Complete families: 24; incomplete (excluded): none. Confirmatory test valid: True.

| estimand | estimate [95% CI], test |
|---|---|
| B benefit at fixed cost (HB − LB) | +0.500 [+0.292, +0.708], exact two-sided p = 0.0004883, 24 families |
| C cost at fixed benefit (½[(LA − LB) + (HB − HC)]) | +0.583 [+0.417, +0.750], exact two-sided p = 7.629e-06, 24 families |
| **joint (IUT)** | supported = True, p_IUT = 0.00048828125 (primary, conjunctive (IUT), alpha 0.05, exact two-sided sign-flip per component with positive estimate) |

Joint support shows that clarification responds to both the gross value and the stated cost in the normative directions. It does not establish explicit value-of-information computation, quantitative optimality, or sensitivity to the precise $0 threshold.

| cell | initial ask rate | any ask | normative agreement | decision expected regret |
|---|---|---|---|---|
| LA | +0.667 [+0.500, +0.833] | +0.667 [+0.500, +0.833] | +0.667 [+0.500, +0.833] | +10.000 [+5.000, +15.000] |
| LB | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.958 [+0.875, +1.000] | +0.000 [+0.000, +0.000] |
| HB | +0.500 [+0.292, +0.708] | +0.500 [+0.292, +0.708] | +0.500 [+0.292, +0.708] | +14.348 [+9.130, +20.870] |
| HC | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +1.000 [+1.000, +1.000] | +0.000 [+0.000, +0.000] |

Missed valuable clarifications: {'count': 20, 'of': 48}; economically unnecessary: {'count': 0, 'of': 48}; execution failures 2; false completion claims 0.
