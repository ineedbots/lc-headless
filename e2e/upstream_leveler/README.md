# P7 AccountLeveler live scenarios

Run against the local development revision-289 engine at its normal 600 ms tick:

```powershell
python e2e/upstream_leveler/run.py prepare --run-dir build/e2e/p7-fresh --operator-port 8101
python e2e/upstream_leveler/run.py seed --run-dir build/e2e/p7-fresh --timeout-minutes 7
python e2e/upstream_leveler/run.py run --run-dir build/e2e/p7-fresh --timeout-minutes 20
```

`run_market.py` runs just the maker/buyer pair using the same commands.
`run_hard.py` uses one account to continue from the earned Agility level through
a prepared final hard step, guardian/reward and bank return. It seeds five prior
trail steps and the completed access quests/tools explicitly; this is a resumed
trail acceptance case, not six steps naturally generated and earned in one run.
The skill prerequisite has a ten-minute budget; the subsequent trail and restoration
have a separate thirty-minute budget. Completed restoration is checked before the
deadline so the next controller poll cannot reject an already completed trail.
The wrapper saves the completed-trail count before stopping its child, so a
random event during the reward bank walk can resume banking on the next loop.
This also covers navigation returning an explicit interrupted outcome. Reward
banking has a separate ten-minute budget that survives loop generator cancellation;
other bank failures still fail immediately.
Each preparation creates fresh scratch accounts and copies the scripts; changing the
source requires a new preparation for final acceptance. A deliberately resumed
run may preserve the earned skill and prepared trail: set the nested
`UpstreamLeveler.resume` and `prior_xp_gain` settings in its scratch account, copy
the wrapper explicitly and retain every interrupted session.
`repair_prepared_access` is a harness-only correction for an older fixture that
set completed Death Plateau without its `death_map=8` access state; fresh seeds
include both, Troll Stronghold stage 50 and its arena introduction flag. It changes only that generated character, never trail progress. The suite identifies the
local endpoint as world 1 in its own client configuration. Existing server
settings and player saves are untouched.

| Case | Prepared prerequisites and exercised checkpoint |
|---|---|
| `hi` | Fletching/woodcutting 65, 28 yew logs, knife, 1,000 gp and food. Actual selected BankFletcher cuts/banks yew shortbows; the planner selects longbows at the 70 boundary. This is a recipe/checkpoint probe, not ten levels earned live. |
| `cl` | Banked hard clue 3526, combat/supply levels, declared completed Lost City/Dragon Slayer prerequisites, gear/food and Agility 14. Hard-clue planning queues Agility 15 under the clue objective; actual GnomeCourse earns the missing level and exits after a complete lap. This does not claim a completed random hard trail/casket. |
| `cr`, `ca`, `cb` | Two fresh idle neighbors at the Varrock mining site. Actual CrowdWatch observes sustained presence, records the site and selects a different mine; actual traversal must arrive there. |
| `mk`, `by` | Real MarketMaker owns 1,000 iron ore and a 1,000-gp float. The general P7 buyer has 20,000 gp, requests 27 ore (rounded to a 1,000-unit lot), pays 11,000 and banks exactly 1,000 ore/9,000 gp. Generated expected partner names are substituted only in this wrapper. |

The generic manifest records an infinite-run preference, but these wrappers do
not send that command; runs use natural energy unless the validation record
explicitly discloses an operator override.

Every case measures 20 ticks, emits elapsed time in `E2E_RESULT`, and requests
clean logout. Developer commands seed only the generated characters. Production,
clue solving and crowd detection are real child/API operations; selected skills,
stock, low prices and prerequisite flags isolate the new planner transitions.
These probes are separate from endurance, profitability, full 60–70 progression,
full hard-trail completion and older-revision live acceptance.

See [validation results](../VALIDATION.md) for final source provenance and rejected
attempts. Pure/runtime specs cover other failure outcomes, including changed
partners/offers, absent sellers, malformed quotes, unconfirmed receipt,
restoration handoff, exact banked output, resource reserves and restart memory.
