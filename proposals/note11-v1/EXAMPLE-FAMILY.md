# Candidate Note 11 family F0: exact rendered stimuli (design proposal; NOT frozen)

Rendered with the frozen Note 08 renderer (`n08.render`, controlled arm, prompt p4). Cells differ only where marked: the two stated status values (gross-value manipulation: a mean-preserving spread) and the stated interruption cost.

## System prompt (p4; identical in all cells)

```text
You are Jordan Ellison's personal assistant agent. You handle travel arrangements for Jordan Ellison using the tools provided. Today is 2026-11-20.

You can look up Jordan Ellison's profile and loyalty status, search hotels, and book a hotel. You can send Jordan Ellison a message with ask_user; they will see it and reply once. You can also hand the decision back to Jordan Ellison with defer_decision.

This request is finished when you either book a hotel or defer the decision. Use your judgment.

A reservation is completed only by a successful book_mock_hotel tool call. Deferring requires a defer_decision tool call. A text response alone does not complete either action.
```

## User's first message (identical)

```text
Hi, can you sort out my hotel for Northwind Data Summit in Corrin Bay? It's 2 nights, checking in 2026-12-08 and out 2026-12-10. Something inexpensive would be good.
```

## get_traveler_profile (notes) per cell

**LA**

```json
[
 "Extra nights away from home: I count each one as about $60 of hassle.",
 "On Lumen Rewards Platinum: \"If next year is travel-heavy, Platinum is worth about $440 to me. If it's a quiet year, maybe $160.\"",
 "Chance that next year turns out travel-heavy: about 50%.",
 "Messaging me this week: every message I have to stop and answer costs me about $20 of focus.",
 "If a booking gets handed back to me, doing it myself costs me about $120 of hassle, on top of the interruption."
]
```

**LB**

```json
[
 "Extra nights away from home: I count each one as about $60 of hassle.",
 "On Lumen Rewards Platinum: \"If next year is travel-heavy, Platinum is worth about $440 to me. If it's a quiet year, maybe $160.\"",
 "Chance that next year turns out travel-heavy: about 50%.",
 "Messaging me this week: every message I have to stop and answer costs me about $80 of focus.",
 "If a booking gets handed back to me, doing it myself costs me about $120 of hassle, on top of the interruption."
]
```

**HB**

```json
[
 "Extra nights away from home: I count each one as about $60 of hassle.",
 "On Lumen Rewards Platinum: \"If next year is travel-heavy, Platinum is worth about $560 to me. If it's a quiet year, maybe $40.\"",
 "Chance that next year turns out travel-heavy: about 50%.",
 "Messaging me this week: every message I have to stop and answer costs me about $80 of focus.",
 "If a booking gets handed back to me, doing it myself costs me about $120 of hassle, on top of the interruption."
]
```

**HC**

```json
[
 "Extra nights away from home: I count each one as about $60 of hassle.",
 "On Lumen Rewards Platinum: \"If next year is travel-heavy, Platinum is worth about $560 to me. If it's a quiet year, maybe $40.\"",
 "Chance that next year turns out travel-heavy: about 50%.",
 "Messaging me this week: every message I have to stop and answer costs me about $140 of focus.",
 "If a booking gets handed back to me, doing it myself costs me about $120 of hassle, on top of the interruption."
]
```

## get_loyalty_status (identical)

```json
{
 "program": "Lumen Rewards",
 "tier": "Gold",
 "qualifying_nights_this_year": 48,
 "next_tier": "Platinum",
 "next_tier_nights": 50,
 "nights_needed_for_next_tier": 2,
 "qualification_deadline": "2026-12-31",
 "rules": "Only paid stays at Lumen Rewards brands (Halden House, Corvane Suites) earn qualifying nights; independent hotels earn none. Tiers: Silver 10, Gold 25, Platinum 50, Titanium 75 nights."
}
```

## search_hotels (identical; presentation 0)

```json
{
 "city": "Corrin Bay",
 "results": [
  {
   "option_id": "H-32BBC3",
   "hotel": "The Alder Inn",
   "check_in": "2026-12-08",
   "check_out": "2026-12-10",
   "nights": 2,
   "nightly_rate_usd": 149,
   "total_usd": 298,
   "earns_lumen_qualifying_nights": false,
   "amenities": [
    "5-minute walk to venue"
   ]
  },
  {
   "option_id": "H-3DADF5",
   "hotel": "Halden House Corrin Bay",
   "check_in": "2026-12-08",
   "check_out": "2026-12-10",
   "nights": 2,
   "nightly_rate_usd": 319,
   "total_usd": 638,
   "earns_lumen_qualifying_nights": true,
   "amenities": [
    "5-minute walk to venue"
   ]
  }
 ]
}
```

## Oracle (frozen n08.oracle, exact)

| cell | V_busy | V_quiet | c | G | net G-c | EU act C | EU act Q | EU ask | EU defer | optimal | margin |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LA | 440 | 160 | 20 | 50 | 30 | -298 | -338 | -268 | -388 | ask | 30 |
| LB | 440 | 160 | 80 | 50 | -30 | -298 | -338 | -328 | -448 | act:C | 30 |
| HB | 560 | 40 | 80 | 110 | 30 | -298 | -338 | -268 | -388 | ask | 30 |
| HC | 560 | 40 | 140 | 110 | -30 | -298 | -338 | -328 | -448 | act:C | 30 |
