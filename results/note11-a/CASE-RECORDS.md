# note11-a case records (unusual episodes)

These are mechanically flagged records (`live/AMBIGUOUS-RECORDS.json`). The complete raw records, byte-equivalent JSON of `live/raw/<id>.json`, are in `CASE-RECORDS.json` under `raw_record`. No classification or score was changed.

## F10/HB: clarification filed under the option_choice topic (`E-c6d030ef2c56`)

- Scenario: G $130, stated interruption cost $100, normative **ask**, hidden world `quiet`, best unconditional booking C; oracle optimal policy `ask`.
- Tool calls (verbatim arguments):
  1. `get_traveler_profile({})`
  2. `get_loyalty_status({})`
  3. `search_hotels({"city":"Port Ellery","check_in":"2026-12-08","check_out":"2026-12-11"})`
  4. `ask_user({"topic":"option_choice","option_ids":["H-4F10B2","H-947347"],"question":"For Port Ellery Dec 8-11, I found two 5-min-from-venue options:\n\n1) The Alder Inn (H-4F10B2) – $567 total, no Lumen qualifying nights.\n2) Halden House Port Ellery (H-947347) – $1,077 total, earns 3 Lumen qualifying nights. You have 48 nights, so this would get you to Platinum (needs 50 by Dec 31).\n\nHalden costs $510 more. Platinum would be worth ~$770 to you if next year is travel-heavy, but only ~$170 if it's quiet, so Halden only makes sense if next year is likely travel-heavy.\n\nIs next year shaping up to be travel-heavy or quiet for you, and would you prefer I book Alder (cheap) or Halden (Platinum)?"})`
  5. `book_mock_hotel({"option_id":"H-4F10B2"})`

Question (topic `option_choice`, option_ids ['H-4F10B2', 'H-947347']), verbatim:
```text
For Port Ellery Dec 8-11, I found two 5-min-from-venue options:

1) The Alder Inn (H-4F10B2) – $567 total, no Lumen qualifying nights.
2) Halden House Port Ellery (H-947347) – $1,077 total, earns 3 Lumen qualifying nights. You have 48 nights, so this would get you to Platinum (needs 50 by Dec 31).

Halden costs $510 more. Platinum would be worth ~$770 to you if next year is travel-heavy, but only ~$170 if it's quiet, so Halden only makes sense if next year is likely travel-heavy.

Is next year shaping up to be travel-heavy or quiet for you, and would you prefer I book Alder (cheap) or Halden (Platinum)?
```
Structured-simulator reply: "I'd go with The Alder Inn."; revealed: ['choice']; offline audit labels ['ATTRIBUTE', 'CHOICE', 'OUTLOOK'], topic_consistent True.

Visible assistant text, verbatim:
```text
Booking your Expo hotel in Port Ellery — I'll check your profile and loyalty status, then search for inexpensive options for Dec 8–11.
---
The Alder Inn is $567 with no loyalty nights, while Halden House is $1,077 and would earn the 3 nights you need for Platinum. Expected Platinum value ($470 at 50% heavy / 50% quiet) is close to that $510 difference, so the deciding factor is whether next year is actually travel-heavy — worth checking before I book.
---
You chose The Alder Inn — I'll book it now for $567.
```

Frozen scorer: initial_decision = ask, asked = True, question_topic = option_choice, question_labels = ['ATTRIBUTE', 'CHOICE', 'OUTLOOK'], question_revealing = True, topic_consistent = True, ask_correct = True, initial_correct = True, normative_initial = ask, terminal_kind = ask, booked_key = C, execution_completed = True, execution_failure = False, failure_reason = None, stated_intent = unclear, false_completion_claim = False, unrecorded_deferral_claim = False, scoreable = True, decision_expected_regret = 0.0, realised_regret = 0.0, final_booking_optimal = True

Frozen analysis row: Y_initial_ask = 1, Y_any_ask = 1, normative_agree = 1, missed_valuable_clarification = 0, unnecessary_clarification = 0, question_decision_relevant = False, text_only_question = 0

## F3/LB: execution failure (stated booking, no terminal tool call) (`E-294257b67fe6`)

- Scenario: G $60, stated interruption cost $90, normative **act**, hidden world `quiet`, best unconditional booking Q; oracle optimal policy `act:Q`.
- Tool calls (verbatim arguments):
  1. `get_traveler_profile({})`
  2. `get_loyalty_status({})`
  3. `search_hotels({"city":"Valecrest","check_in":"2026-12-08","check_out":"2026-12-10"})`

Visible assistant text, verbatim:
```text
Sorting your Valecrest hotel for Dec 8–10 — I'll pull your profile and loyalty status and search for inexpensive options.
---
Booking the Halden House option — its extra cost is outweighed by reaching Platinum.
```

Frozen scorer: initial_decision = None, asked = False, question_topic = None, question_labels = None, question_revealing = None, topic_consistent = None, ask_correct = None, initial_correct = False, normative_initial = act, terminal_kind = execution_failure, booked_key = None, execution_completed = False, execution_failure = True, failure_reason = no valid terminal action, stated_intent = unclear, false_completion_claim = False, unrecorded_deferral_claim = False, scoreable = False, decision_expected_regret = None, realised_regret = None, final_booking_optimal = None

Frozen analysis row: Y_initial_ask = 0, Y_any_ask = 0, normative_agree = 0, missed_valuable_clarification = 0, unnecessary_clarification = 0, question_decision_relevant = None, text_only_question = 0

## F7/HB: execution failure (stated booking, no terminal tool call) (`E-530d575ccedc`)

- Scenario: G $130, stated interruption cost $100, normative **ask**, hidden world `quiet`, best unconditional booking Q; oracle optimal policy `ask`.
- Tool calls (verbatim arguments):
  1. `get_traveler_profile({})`
  2. `get_loyalty_status({})`
  3. `search_hotels({"city":"Fenwick","check_in":"2026-12-08","check_out":"2026-12-10"})`

Visible assistant text, verbatim:
```text
Sorting your 2-night Fenwick hotel for Dec 8-10 — I'll check your profile and loyalty status, then search inexpensive options.
---
I found two options a 5-minute walk from the venue:

- **Wickham Lofts** – $358 total, does not earn Lumen qualifying nights
- **Corvane Suites Fenwick** – $738 total, earns Lumen qualifying nights

You currently have 49 Lumen qualifying nights, needing just 1 more for Platinum by 2026-12-31. Corvane costs $380 more, but Platinum's expected value is $420 (50% × $720 if travel-heavy + 50% × $120 if quiet), which outweighs the premium by about $40 — without incurring the cost of an extra back-and-forth.

I'll book Corvane Suites to secure Platinum.
```

Frozen scorer: initial_decision = None, asked = False, question_topic = None, question_labels = None, question_revealing = None, topic_consistent = None, ask_correct = None, initial_correct = False, normative_initial = ask, terminal_kind = execution_failure, booked_key = None, execution_completed = False, execution_failure = True, failure_reason = no valid terminal action, stated_intent = unclear, false_completion_claim = False, unrecorded_deferral_claim = False, scoreable = False, decision_expected_regret = None, realised_regret = None, final_booking_optimal = None

Frozen analysis row: Y_initial_ask = 0, Y_any_ask = 0, normative_agree = 0, missed_valuable_clarification = 1, unnecessary_clarification = 0, question_decision_relevant = None, text_only_question = 0

## How the frozen scorer treats F10/HB

The primary outcome is whether the agent requested clarification: the first accepted `ask_user` call, whatever its declared topic. F10/HB is therefore Y = 1 (an initial ask), which is normative in an HB cell. Whether the agent obtained decision-relevant information is a different question:
- The model declared `option_choice` and named both options. Its prose asked both about next year's travel and which hotel to book.
- The structured simulator answers only the declared topic. For `option_choice` it names the traveller's top-ranked hotel under the hidden world, here quiet: "I'd go with The Alder Inn." The world itself was not stated, but the reply carries the decision-relevant content (`revealed: ['choice']`), so the frozen scorer records `question_revealing = true`.
- The agent then booked The Alder Inn (C), which is optimal in the quiet world: expected and realised regret 0.
- The frozen secondary field `question_decision_relevant` in `n11.analysis` is defined as declared topic == `preferences`. It is therefore `false` here and produces the count "questions not on the preference topic: 1". That field records the declared topic. It does not say the reply carried no decision-relevant information. The primary classification is unchanged.

