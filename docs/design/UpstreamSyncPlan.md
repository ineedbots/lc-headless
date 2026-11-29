# rs2b0t upstream implementation plan

Plan the relevant changes after `27e57fa331656df5a0d9b7b1cd1f4ec0c44519bb`
in small, independently validated changes to this C++/pocketpy client. Correctness
fixes and shared operations come first; expanded AccountLeveler behavior and the
new Shades of Mort'ton bot follow their dependencies.

## Review boundary

| Item | Pinned value |
|---|---|
| Review date | 2026-11-27 |
| Upstream repository and branch | [rs2b2t/rs2b0t, main](https://github.com/rs2b2t/rs2b0t) |
| Previous endpoint, excluded | `27e57fa331656df5a0d9b7b1cd1f4ec0c44519bb` |
| New endpoint, included | `2fb49e8a2a6f40878d7d68e4567eab09fe24a640` |
| Commit range | `27e57fa..2fb49e8a`: 213 commits, verified against upstream HEAD |
| Application inspected | `df075172d27045af50f531fd4901f1bdeb1d0d2a` on `develop` |
| Review inventory | [Every commit and its disposition](UpstreamSyncCommits.md) |

The range changes 1,278 files. Several squash commits contain much more work
than their titles suggest, particularly [#935](https://github.com/rs2b2t/rs2b0t/commit/877e9f1e),
[#1005](https://github.com/rs2b2t/rs2b0t/commit/b821607a),
[#1013](https://github.com/rs2b2t/rs2b0t/commit/0820ac54) and
[#1311](https://github.com/rs2b2t/rs2b0t/commit/5e9e3c23).
Review their constituent behavior and tests rather than treating each as one port.
The inventory covers commit subjects and changed paths; the work packages below
identify the behavioral comparisons and acceptance still needed.

P1–P9 selected source work is implemented; the append-only phase checkpoints
below retain their original status at the time of each delivery. The final
[catalog audit](UpstreamSyncCatalogAudit.md) records all original findings and
commit dispositions. Aggregate coverage acceptance remains pending #85, which
the user explicitly excluded from this final phase. This does not advance the
implemented API or
the [navigation data baseline](../../data/nav/README.md), and it does not claim
behavioral parity with the new endpoint. Later upstream commits belong to a new
review range. GitHub Issues remain the execution backlog: search existing open
and closed issues, then record each accepted package's scope and acceptance before
implementation, following [DevelopmentWorkflow.md](DevelopmentWorkflow.md).

## Confirmed differences and local equivalents

| Finding in the inspected application | Consequence and planned action |
|---|---|
| `WorldPathFinder.cpp` bounds the heuristic using a teleport landing's walking distance even when cheaper long transports exist | The same class of overestimate addressed in upstream #1074 is present. P2 establishes cheapest legal route behavior before optimizing the heuristic. |
| `NavState_s` and `NavRequires_s` have no quest-point fields | P2 carries the Champions' Guild 32-QP gate through state snapshots, JSON, planning and execution before accepting the new crossings. |
| `Reachability.can_reach(..., max_steps=...)` currently ignores `max_steps`; route selection can repeat individual searches | P2 adds a native bounded probe and verifies its semantics and lifetime. |
| `bank` has no `deposit_x_by_id` or deposit batching parameter; `equipment` has no shared `equip_by_id` | P1 adds acknowledged operations needed by new teleport, loadout and production behavior. |
| QuestEngine and BankFletcher still use nonempty bank lists in several readiness decisions | P1/P3/P5 distinguish an acknowledged empty bank from an unread bank. |
| SmithingBot counts Chainbody as two bars and identifies the hammer by a name substring | P5 requires three bars and an exact tool identity; a finished warhammer must be deposited. |
| BankFletcher can reject a final stringing load when strings are carried but absent from the bank | P5 ports #1108 and tests both stringing modes. |
| Combat styles omit `minimum`; autocast immediately rejects an unattached staff tab | P4 adds lowest-stat selection and bounded attachment waiting. |
| Random-event hazard recovery always waits 60 ticks | P1 resumes when the original hazard disappears, retaining the timeout and scene-readiness guard. |
| AccountLeveler targets at most 60 and has no new hard-clue, supplier-only or utility-magic modules | P7 adds these capabilities in stages, with explicit settings and persistent recovery. |
| No ShadesOfMortton bot is registered locally | P8 is a new bot port, separate from the existing Mort'ton quest. |
| MuleDepot already admits an empty supplier batch and advances after an unsupplyable batch | #1050 has a local equivalent in `depot/tasks.py`; verify the outcome without duplicating the fix. |
| `pause()` preserves the startup generator while `_starting` is true | Compare #1047 with the existing startup gate; retain native lifecycle behavior and existing coverage. |
| `WalkMap` already indexes populated squares in an unordered map; `JagArchive` uses the declared unpacked size and native decompression | No TypeScript slot-array or JAG decoder port is needed for #1203/#1048/#1200. |

The existing export audit against the new checkout reports **205 missing names**:

```text
python -I tools/port/coverage.py ../rs2b0t --all
```

These are surface findings, not 205 confirmed bugs. They include new behavior,
new names for existing helpers, public declaration changes and browser-only
exports such as URL settings and navigation workers. P9 resolves each finding
with an implementation, an exact replacement anchor or a justified exclusion.
The audit cannot establish behavioral parity or detect every missing bot.

## Porting decisions

- Preserve revisions 225, 274 and 289. Upstream's current target is 289; new
  content IDs, dialogue, shops and transports need revision/content checks.
  Unsupported content must report a useful reason rather than loop.
- Keep the native cache, graph, transports, account lifecycle and cooperative
  pocketpy scheduling. Port browser/worker changes only when they reveal a
  corresponding native behavior defect.
- Preserve local live fixes, especially Death Plateau's iron-bar sourcing and
  Harold recovery, Watchtower's shaman circuit and protected dragon hunt, paired
  Hero's Quest recovery, knife-only webs and engine-specific navigation edges.
  Current source and tests take precedence over historical design examples.
- Keep existing script names, imports and settings compatible where possible.
  Add snake_case APIs and update `.pyi` stubs and user references in the same PR.
  Preserve MIT provenance and `thirdparty/rs2b0t/LICENSE`.
- Extend AccountLeveler's selectable target to 70 while keeping the current
  default of 60. Add hard-clue farming and supplier-only modes as explicit
  choices. Make selling after the target opt-in so existing runs retain their
  completion behavior. Document these differences from upstream's defaults.
- Keep the current account limit and explicit server/world configuration.
  Market integration uses the known world ID and configured partner; it must
  tolerate absent or differently configured player markets. No desktop wall,
  browser profile, hosted-world catalog or rendering implementation is needed.
- Adopt useful shared helpers at the Python/native boundary where they fit.
  Do not recreate every upstream abstraction solely to match exported names.
  Keep broad mechanical extraction separate from behavior changes and coordinate
  with [#83](https://github.com/ineedbots/lc-headless/issues/83).

## Implementation order

Implementation is tracked in [#166](https://github.com/ineedbots/lc-headless/issues/166).
The first slice adds P1's exact-ID deposits/equipping and optional five-ID deposit
batches, preserving serial retry behavior. It also corrects P2's unsafe heuristic
when long transports and teleports coexist. A native regression reproduced the
old cost-10 choice over a legal cost-2 shortcut before the fix.

The next slice adds bounded scene-target lookup, acknowledged dialogue and shop
batch timing, bounded shop restock waiting, bank readiness without pacing,
hazard-disappearance recovery, staff-tab attachment waiting, faster verified
handoffs and contextual stall restart reasons. New runtime and native lifecycle
tests cover these shared operations. Bank opening retains its existing interface
contract; callers needing inventories use the explicit readiness helper.

The next navigation slice carries quest points from the live varp through Python
snapshots, route-state JSON, native and Python requirements, and crossing
execution. Both Champions' Guild directions require 32 points and exact
landings; entry also settles the greeting. Brimhaven Dungeon failure messages
allow bounded retries after the exact failure landing, with exact approach
recovery where the crossing requires it. Selective #935 data overlays regenerate
from the old baseline without changing the existing local corrections.

Those initial slices were partial deliveries. Subsequent P2 acceptance, P3
quest work and P4/P5 implementations are recorded below. P3-P5's
selected behavior scopes are implemented and validated, including cross-platform,
real-cache, script coverage and prepared-account live checks. P6 implementation
is complete, with platform and paired live checks passed; full script coverage
acceptance remains pending the aggregate timeout tracked in #85. P7 and P8 implementation and documented automated/prepared live checks are complete. P9 catalog/audit implementation is complete, with its validation closeout below;
#85 remains pending and the implemented/data baseline stays at the previous endpoint.
This is selective acceptance, not full upstream parity.

| Package | Deliverable | Dependencies | Suggested PR split |
|---|---|---|---|
| P1 | Acknowledged bank/item operations and bounded action timing | None | Bank/item API; timing and recovery |
| P2 | Correct routes, transport gates and bounded local probes | P1 for bank-related timing only | Route correctness; graph/crossing metadata; local probes |
| P3 | Quest shared operations and substantive quest fixes | P1; P2 for route-dependent cases | Shared contracts; focused quest groups |
| P4 | Combat styles, fighter transitions and clue handoff | P1; P2 for teleport support | Combat helpers; fighters; clue lifecycle |
| P5 | Production, gathering, agility and runecrafting fixes | P1; relevant P2/P4 helpers | Production; gathering/agility; JiveRC |
| P6 | Market and trade reliability | P1 | Market core and paired bot flows |
| P7 | AccountLeveler expansion | P1-P6 as consumed by each slice | Controller/training; hard clues; optional market supply |
| P8 | Shades of Mort'ton minigame bot | P1/P2; applicable P4/P5 helpers | Policies/supplies; temple/expedition/controller |
| P9 | Final catalog/export audit, integrated acceptance and provenance | Each accepted package | Closeout after staged validation |

P2 route correctness can start independently of P1. P8 does not require
AccountLeveler. Each PR carries its own relevant tests and documentation; P9 is
the integration check, not a reason to postpone validation.

### P1: Bank, items and action completion

Source: primarily #935, with shared-operation changes in #1005/#1013 and the
later bank/shop extractions. Local owners: `rs2004/bank.py`, `items.py`,
`dialogue.py`, `reach.py`, `tabs.py`, `random_events.py`, `catalogs/partner.py`
and `upkeep.py`.

Implement or adapt:

1. `bank.deposit_x_by_id(id, count)` with correct All/1/5/10/X selection,
   count-dialog handling, closure detection and acknowledged inventory delta.
   Bound partial failures; never report success merely because an action queued.
2. Optional deposit batching, defaulting to the current serial behavior and
   bounded to the supported operation budget. Deduplicate IDs, re-read changed
   slots/counts and stop when a batch makes no progress.
3. Shared exact-ID equipping, respecting the native inventory model while the
   bank is open. Reuse withdrawal-to-target and nearest-bank helpers where useful.
4. Readiness consumers that accept a confirmed empty bank without accepting an
   unread bank. Replace extra sleeps only when an existing acknowledgement
   already establishes completion.
5. Bounded scene-target lookup, dialogue continuation/choice completion,
   shop-restock waiting and shop batch completion. A full batch may return at
   once; partial batches still need settling before quantities are recounted.
6. Hazard disappearance checks and bot-provided stall details in restart/log
   reasons. Compare startup/resume with the native gate before adding code.

Acceptance: empty versus delayed bank snapshots; same-name/different-ID items;
count-dialog refusal; bank closure; partial/unchanged deposit batches; failed
equipping; partial shop updates; delayed dialogue and scene targets; random-event
interruption; early hazard disappearance and timeout. Exercise meaningful cases
inside pocketpy, with fake-server coverage where acknowledgements cross C++.

### P2: Navigation correctness and transport data

Source: #935, #1074 (`d48ead09`), #1253 (`c939612d`) and relevant navigation-tool
integrity changes. Local owners: `src/Game/Nav/`, `src/Game/Map/`,
`NavigationBindings`, `rs2004/navigation.py`, `traversal.py`, `walkgeom.py`,
`tools/nav/export_rs2b0t.ts` and `data/nav/`.

Implement or adapt:

1. Reproduce #1074 with synthetic maps: a cheaper nearby shortcut must win even
   when a legal teleport exists. Cover chained shortcuts whose first landing is
   farther from the goal, policy-disabled transports, changed essence returns,
   different floors, blocked goals and expansion limits. Start with a provably
   admissible lower bound; port the more elaborate shortcut-aware bound only
   when tests and native route measurements justify it.
2. Carry quest points through `NavState_s`, `NavRequires_s`, their serializers,
   snapshot bindings and the special-crossing executor. Gate both Champions'
   Guild directions consistently with the inspected server content, including
   unknown/below-threshold state. Test 31 and 32 QP and exact landing behavior.
3. Support retry landing metadata for Brimhaven stepping stones and log balance.
   Recognize the failure landing before retrying and keep retry budgets bounded.
4. Compare the removed staircase entries and generated approach/reverse rules
   with local cache collision and engine placements. Retain local stair fixes,
   Observatory dialogue, tomb, web and other validated additions.
5. Add one native bounded local reach search reused during each route decision,
   exposed as `reachability.route_probe` or an equivalent batch query. Honor
   `max_steps`; invalidate the probe after movement or collision/scene changes.
   Preserve exact versus adjacent reachability and loaded-scene bounds.
6. Adopt arrival-boundary polling where it saves a tick without skipping movement
   acknowledgement. Keep unreachable outcomes, failed teleport suppression,
   crossing blacklists and route-funding recovery intact.

Generate candidate graph files to an ignored scratch directory. Validate all
files and local corrections before replacing tracked outputs; a failed export
must preserve the last good dataset. The application does not need the upstream
collision-pack worker or raw-map generator, but imported edge provenance must
reflect their validated output.

Acceptance: focused `WorldPathFinderTests`, `NavRequirementsTests`, navigation
JSON/data tests, local reach tests and embedded walker/crossing specs; real-cache
route checks for available revisions. Measure representative native route
costs/expansions and shared-loop impact before accepting performance claims.
Live checks cover the guild gate, a failed agility crossing and a local corrected
route, using scratch accounts.

### P3: Quest behavior and shared contracts

Source: #935/#1005/#1013/#1311 and later quest helpers/catalog consolidations.
Local owners: `rs2004/quests/engine/`, `quests/exec/`, `quests/defs/`,
`quests/journal_text.py`, `gear.py` and `food.py`.

Implement or adapt:

1. Compare snapshot helpers, exact-ID bank planning, journal readers, step
   builders and gear/food retention with existing collaborators. Preserve unknown
   bank state, unnoted quantities, equipment-slot occupancy, reserved slots and
   per-VM isolation. Keep unneeded constructor-only helpers internal or record
   exact replacement mappings rather than adding public wrappers.
2. Apply ready-bank handling to QuestEngine. Reconcile shared dialogue/scene waits
   across quest legs while retaining timeouts, cancellation and truthful outcomes.
3. Temple of Ikov: support usable strung yew/magic bows by ID; require the actual
   bow's Ranged level; retain ice arrows and bridge weight rules. Do not mark
   preparation complete while bank/journal state is unknown, or require the
   original bow after the warrior stage.
4. Death Plateau: reconcile resumed supply requirements, Harold's room/dialogue,
   mechanism and secret-path changes with our later local fixes. Preserve
   iron-bar acquisition and tests from [#139](https://github.com/ineedbots/lc-headless/issues/139).
5. Family Crest/Chronozon: compare spider interference, spell/style selection and
   dialogue recovery. Compare barcrawl read retries, Digsite tray behavior and
   the additional buy-step alternative with their existing local outcomes.
6. Review the remaining quest diffs by actual behavior. Shared lookups for nails,
   food, tiered equipment, pickaxes, bows and jungle herbs must retain each
   quest's thresholds and item identity. Preserve local Watchtower and paired
   Hero's Quest fixes; avoid wholesale retranslating finished definitions.

Acceptance: snapshot/decision cases plus runtime success, refusal, missing supply,
interrupted dialogue and restart outcomes for changed legs. Use the existing
`Scene` harness. Rerun the affected live quest phases at 600 ms, particularly
Ikov, Death Plateau, Family Crest and Watchtower; retain current E2E evidence for
untouched definitions. A helper extraction alone does not require replaying all
63 quests before every PR, but final integration must exercise the full embedded
quest suite.

### P4: Combat, autocast and clue lifecycle

Source: #935, #1311 and relevant shared combat extractions. Local owners:
`rs2004/tabs.py`, `hunting/`, `clues/`, bot task helpers and the corresponding
combat scripts.

Implement or adapt:

1. Add `minimum` melee style, resolving current levels on each selection. Ties
   prefer Attack, then Strength, then Defence. Prefer Controlled/shared XP when
   a weapon lacks the lowest skill's dedicated style, then the supported defensive
   fallback. Preserve existing explicit-style behavior.
2. Share autocast arming with bounded staff-tab attachment wait and retry/backoff.
   Apply target-aware dragon melee style before attacks and after equipment changes.
3. AutoFighter: track the engaged NPC identity and death separately from stale
   combat state; reacquire after eating/potions; reattack stalled fights; bank
   before an unprepared travel; report actual kills once. Add optional boost
   potions, preserving food/escape-cast slots and all potion dose sizes.
4. Add shared bank-teleport stock/cast/depart behavior using P1's exact deposits
   and P2's legal route selection. Preserve activity rune reserves, restore only
   temporary withdrawals after failure, honor origin restrictions and fall back
   to walking. Apply it where upstream changed combat/agility trips.
5. Port clue requirement reporting and the `requirements-needed` handoff, bounded
   final retry and optional discard behavior. Restore stripped gear before handing
   control back. Suppress re-looting a discarded clue at its tile for the intended
   cooldown. Keep standalone behavior compatible; AccountLeveler opts in.
6. FireGiant must favor the NPC actually attacking the player and eat the last
   carried food when required. Propagate shared eating/style/loot-name behavior
   to JiveDragons/JiveDemons/JiveKBD, GreenDragon, MossGiant and other affected
   fighters without losing local death/safespot handling.

Acceptance: style ties and spear fallback; delayed staff tab; NPC disappearance
and slot reuse; kill/death distinction; potion interruption; food/rune depletion;
failed teleports with exact rollback; clue completion, prerequisites, abandonment,
gear restoration and repeat-loot suppression. Include existing guardian and
dragon/KBD scenarios. Live AutoFighter/FireGiant runs must show multiple fights,
last-food handling and a completed restock cycle at normal tick speed.

### P5: Existing production and travel bots

Source: #935/#1013/#1311, #1071, #1108 and subsequent shared catalog/helpers.

The implemented behavioral dispositions are recorded in the
[P5 production audit](UpstreamSyncProductionAudit.md).

- **SmithingBot:** three bars per chainbody, exact hammer identity and finished
  warhammer deposit. Test fewer than three bars and a backpack containing only a
  warhammer whose name includes "hammer".
- **BankFletcher:** ready-bank decisions and final carried strings in string and
  cut+string modes. Use one readiness rule without changing depletion/finish reasons.
- **Bank standing production:** compare Alcher/Superheater shared magic behavior,
  fire-staff selection, cast/ore batch sizing, PotionMaker bank recipes, GemCutter
  and HerbCleaner eligibility, jewellery counts, tanned-leather IDs and Withdraw-X
  choice. Share calculations that affect both planning and actual withdrawals.
- **Gathering:** preserve/port flax pocket escape, spinning-wheel progress and
  ladder operations; fire-plot wait/space decisions; target and tool acquisition;
  GnomeMagicChopper's full-pack fruit handling. Keep
  [#59](https://github.com/ineedbots/lc-headless/issues/59)'s chopped-count concern
  distinct unless the reviewed change demonstrably resolves it.
- **Agility:** Brimhaven teleport restock, settled-failure retries, training hops
  and intact plank-row selection. Re-read entry/outer plank state before each
  click. Shared Gnome/Wilderness lap tracking must preserve finishing the current
  lap and our recovery behavior. Compare Edgeville monkey-bar restocking too.
- **Runecrafting:** JiveRC Solo mode and law-rune travel, including banking worn
  and carried forbidden Entrana gear, noted essence accounting and owned talisman
  requirements. Preserve existing paired Cosmic/Mule behavior.
- **MuleDepot:** verify our existing empty/unsupplyable-batch advancement against
  #1050; add code only for an uncovered behavioral difference.

Acceptance: focused embedded regressions for changed depletion, partial-load,
full-pack, interrupted batch and travel cases. Live scratch scenarios cover
chainbody/warhammer banking, final-string loads, Brimhaven plank selection,
Gnome fruit pack pressure and a solo law-rune cycle. Reuse current pair harnesses
when changing mule or runner paths.

### P6: Market core and trade verification

Source: #935, #1088, #1103, #1126, #1154 and later market alias/set helpers.
Local owners: `rs2004/market/`, `trade.py`, `catalogs/partner.py`,
`scripts/bots/market_maker.py` and `jive_market_dumper.py`.

Unify applicable spread, eligible-price-row and sale-quantity calculations across
quotes and appraisals. Support the rune plateskirt set alternative and consistent
item/plural normalization. Batch MarketMaker deposits while retaining its float;
batch MarketDumper offers and verify quantities on confirmation and receipt.
Keep same-name/noted item selection and all existing partner/price/quantity checks.
Shared shop price curves must preserve current rounding and buyout budgets.

Acceptance: simulated quote/import/alias/set cases, partial fills, same-name IDs,
interrupted trades, bank withdrawals and exact receipt. Use paired scratch bots
for protocol acceptance; do not use public player trades as test fixtures.
Browser order-book editors, price-book panels and desktop storage are excluded.

### P7: AccountLeveler in three implementation slices

Source: principally #935, with the final shared calculations from #1013/#1311
and #1318. Local owners: `scripts/bots/account_leveler/`, `leveler.py` and
[account-leveler.md](../scripting/account-leveler.md).

**Controller and training:** extend the target range to 70; port higher-level
recipes, banked alchemy/superheat selection, prayer/bone policy, potion production,
helmets/rune upgrades, dragonhide/bow selection and law-talisman recovery. Honor
real preparation budgets, exact IDs and shared recipe quantities. Reconcile
upstream task rotation with our progression/funding behavior; keep needed
prerequisites queued under their original objective. Add crowd detection and
persistent camp cooldowns, pausing detection for banks/clues and preserving the
upstream exceptions for fishing/Wilderness dragon hunting. Preserve state loading
from older progress records and the current funding/death/lap recovery fixes.

**Hard clues:** prioritize eligible banked clues/caskets at bank checks; add a
hard-clue farming mode, camp and melee/gear goals, requirement-driven training,
supported quest preparation and wilderness policy. Use P4's explicit handoff;
blocked requirements must permit another plan, and failed trails must not produce
an endless discard/re-loot loop.

**Optional market supply:** generalize the existing optional axe purchase to
supported supply purchases, affordability/reserves, whole-lot/partial-fill policy
and persistent seller cooldowns. Add supplier-only and opt-in post-target sales,
production rotation, thousand-unit lots and resource reserves. Keep each behavior
conditional on a known supported world/partner and allow ordinary training when
the seller is absent. Do not require a player market for the planner to work.

Acceptance: pure planner decisions and controller/runtime outcomes for old state
records, blocked suppliers, crowding, target/session transitions, real supplied
quantities, utility magic, potion doses, prerequisite recovery, clue lifecycle and
failed sales. Run separate normal-tick scratch scenarios for 60-70 progression,
a hard trail with a missing prerequisite, crowd relocation and paired market
supply. Report any methods that remain unavailable on older revisions.

### P8: Shades of Mort'ton minigame

Port the new bot as `scripts/bots/shades.py` with a cohesive
`shades_of_mortton/` package, following the `leveler.py` naming precedent so
pocketpy distinguishes the entry file from its package. Reusable
operations belong in the embedded stdlib; bot-specific policies stay with the bot.

Preserve the upstream prerequisites: Firemaking 80, Hitpoints 50, completed
Shades of Mort'ton and Priest in Peril, and a melee weapon/armour setup. Additional
gathering skills are required only when their missing supplies must be sourced.
Implement local supply gathering/shopping, serum, temple repair/access and sacred
oil, pyre processing, tiered shade combat, key progression, silver-chest runs and
loot processing. Prayer potions and high alchemy remain explicit settings with
their current upstream defaults; expose useful progress through headless reports.

Acceptance: translate relevant upstream policy and controller outcomes into
pocketpy specs, including pack pressure, oil/dose combination, interrupted temple
work, unavailable supplies, combat/death and chest/key transitions. Live scratch
acceptance must complete a self-supplied expedition through pyres and a silver
chest, followed by restocking, at 600 ms. Keep this separate from proving the
existing Mort'ton quest completes.

### P9: Catalogs, audit and final acceptance

Update exporters and shared tables only as their consumers are implemented.
Compare candidate output against the current data and engine corrections; avoid
unrelated regenerated churn. Preserve data sources and exact upstream SHAs.
Consolidated bows, dragonhide, gems, herbs, potion secondaries, smelting quantities,
bank stands and cooking/gathering locations should have one appropriate local
source, with revision-aware availability where needed.

Resolve the 205 audit findings individually. Add narrow replacement mappings for
native or differently named helpers and narrow browser exclusions for the new
worker/decode/URL-setting surfaces. Do not hide gameplay gaps in a blanket
allow-list. Check new bot presence explicitly because the name audit alone does
not prove a runnable port. Shared fixture refactors and TypeScript declarations
do not require matching C++/Python abstractions.

Keep API review and data provenance distinct: update the reviewed endpoint after
all commits have a disposition; advance the implemented/data checkpoint only
after the accepted work and corresponding data are validated. If a feature is
deferred, record its commit/package and issue explicitly before claiming the
range is handled.

## Validation and delivery

Use focused existing runtime specs during each package, then the relevant normal
Debug and Release suites. Build/setup, optional cache variables, coverage and
test selection follow [Building.md](../Building.md); C++ changes also require a
manual [blank-line review](CONVENTIONS.md#blank-lines).

```text
cmake --preset windows-msvc
cmake --build --preset windows-debug --parallel
ctest --preset windows-debug --output-on-failure
cmake --build --preset windows-release --parallel
ctest --preset windows-release --output-on-failure
python -I tools/port/lint.py src/Script/Stdlib scripts tests/Stdlib
python -I tools/port/coverage.py ../rs2b0t --all
python -B -m unittest discover -s tools/port
```

Run Linux Debug/Release CI as applicable, plus the established native coverage,
stdlib coverage and sanitizer workflows for affected native code. New or split
embedded stdlib files must meet the existing 95% per-file coverage floor. Bot
scripts are outside that trace and need outcome-based runtime tests of their own.
Update stubs, public reference pages and the changelog with delivered behavior.

For live acceptance, use the [existing E2E setup](../../e2e/README.md) with
scratch configuration/accounts. Record client/upstream/engine SHAs, revision,
600 ms tick duration, seeded prerequisites and logs. Cache tests skipped without
their variables are not cache-backed evidence. Keep old-revision smoke routes
and unsupported-content outcomes in scope without promising content that those
revisions do not contain.

The original planning review used static source/history comparison and the export
audit above. Implementation validation for the first P1/P2 slice is tracked in
[#166](https://github.com/ineedbots/lc-headless/issues/166): Debug builds, focused
Release tests, the embedded bank/equipment cases, the ordinary stdlib suite and
revision-289 real-cache routes. Native format and Python dialect checks pass.
The parallel Debug suite encountered a one-second quest-import watchdog timeout;
the complete ordinary stdlib suite then passed separately (1,489 assertions).
The complete ported suite passed in Release (2,927 assertions). The parallel
Debug run completed all 1,039 registered checks but failed the ordinary stdlib
import watchdog and timed out the aggregate ported suite at 300 seconds, with
AccountLeveler selection specs reporting watchdog deadlines. These Debug results
remain unresolved; the separate passes do not make the full Debug run green.
The complete Release application, library and test runner now build after the
running binary was stopped. The remaining 1,038 Release CTest checks pass with
the ported Python aggregate tested separately. The selected Debug AccountLeveler
integration file passes in isolation without changing watchdog limits; the prior
aggregate Debug failure is still recorded. New action-completion, autocast and
native stall-restart tests pass in both Debug and Release.
The updated complete Release ported aggregate passes with 2,934 assertions; the
ordinary stdlib suite passes with 1,491. Full dialect lint and pinned formatting
also pass. Detailed slice results are recorded in #166.

The quest-point/crossing slice passes 44 focused native navigation/data cases
(10,198 assertions) in Debug and Release. The ordinary embedded Python suite
passes in Debug and Release (1,496 assertions), including snapshots, both guild directions,
exact arrivals, delayed/missing failure landings, bounded retries and stale or
absent failure messages. Revision-289 real-cache guild routes pass in both
directions at 32 points and report unreachable at 31 (8 assertions). Exporting
the old pinned baseline reproduces all tracked navigation data with only the
reviewed overlays. These cache checks do not exercise live server movement or
dialogue. The previously recorded full Debug failures remain unresolved.
The full Release run exercised 1,044 registered checks, including the passing
ported aggregate. Its only failure was the new optional-cache test nesting a
skip inside an assertion. That test setup is corrected: the CTest rerun skips
cleanly without cache configuration and the configured-cache rerun passes all
8 assertions. There are no remaining Release failures from that run. Full
dialect lint, pinned formatting and port-tool unit checks pass.
Coverage, Linux and live acceptance remain outstanding.


### Bounded local probe foundation

Added `reachability.route_probe(destinations, adjacent_ok=False, max_steps=None)`
as a synchronous batch query. One native breadth-first search supplies ordered
exact/adjacent reachability results using the existing collision rules, bounded
by inclusive walked-step distance. Explicit `can_reach(max_steps=...)` now uses
that search. Calls observe current position and map state; no persistent probe
survives movement or collision updates. Existing callers without a bound retain
their previous behavior. Batch migration of route-selection consumers and route
cost/expansion measurements remain pending; no speed improvement is claimed.

Debug and Release builds pass. Focused PathFinder/ReachQuery suites pass in both
(868 assertions in 13 cases), including detours, limits, floors, adjacency,
movement and scene clearing. The complete ordinary Python suite passes in both
(1,498 assertions), exercising the native binding, ordering and invalid budgets.
Pinned formatting, changed-module dialect lint and manual C++ spacing checks
pass. Full suites, coverage, platform and live acceptance for this foundation
remain pending; the earlier full Debug aggregate failures remain recorded.


### Door selection batch migration

`walk_opening` now enumerates openable candidates in range once and checks all
of them in one adjacent-reachability batch. Direction preference, nearest-door
fallback and scene-order ties are preserved. Empty candidate sets issue no
native search. Every later decision refreshes the scene and collision snapshot.
Native batches stop when all valid targets are answered and remove resolved
targets from further checks, avoiding repeated work when a candidate is blocked.
Other route-selection consumers and arrival polling remain pending.

The opt-in `[ReachProbeTiming]` native case compares batch answers against
individual entity probes and records 64 decisions per scenario. A Windows
Release run on the synthetic QueryWorld fixture measured:

| Candidates | Individual total | Batch total |
|---|---:|---:|
| 8 nearby reachable tiles | 3,132 us | 619 us |
| 8 tiles, one unreachable | 15,572 us | 13,301 us |

These are local native measurements, excluding Python/JSON and fleet scheduling;
no end-to-end latency or live performance claim follows. The timing case passes
88 assertions; ordinary native PathFinder/ReachQuery cases pass 868 assertions
in both configurations. Release ordinary Python passes 1,499 assertions. Pinned
formatting, changed-module dialect lint and manual C++ spacing checks pass.
A concurrent Debug ordinary run hit the existing one-second quest-import
watchdog in `test_quest_engine_edge_workflows.py`; it did not reach the end of
the suite. An isolated rerun passes all 1,499 assertions without changing the
watchdog. The complete Release ported suite also passes (2,934 assertions).
Full aggregate Debug, coverage, Linux and live acceptance remain open.


### Arrival-boundary polling

Ported #935 (`877e9f1e`) WalkExecutor polling near the destination and the next
transport approach/terminal. The follower observes one server tick, then resumes
early only when the player moved and arrival or the exact boundary tile is
confirmed. Otherwise it waits the second tick. Far-away route following and
recovery waits retain their previous cadence. Direct navigation continues to
follow upstream's existing two-tick loop.

Runtime regressions exercise the complete follower and a real door handler over
simulated scene updates: a nearby destination completes at tick one with one
click, a distant destination retains two ticks, stationary/partial/wrong-floor
updates wait two ticks, and a door receives its Open action only after the exact
approach is observed at tick one. Ordinary Python passes 1,502 native assertions
in both Debug and Release; the full Release ported suite passes 2,934 assertions.
Both Windows build configurations and changed-file dialect/whitespace checks
pass. Remaining validation and
live/cross-platform acceptance are tracked in #166; earlier aggregate Debug
failures are still recorded.


### Transport and staircase data reconciliation

Compared all five exported tables from baseline `27e57fa` and reviewed endpoint
`2fb49e8a` in scratch directories. The remaining graph-data delta from #935 is
the removal of two obsolete Champions' Guild approaches. Our local correction
had already moved those endpoints inside the guild, leaving duplicate valid
rows. The exporter now removes a corrected row when an identical original row
exists, retaining one up and one down edge. Only those two duplicate rows were
removed from tracked data; no unique edge, crossing, bank, teleport or danger
zone changed. Both revisions now regenerate all five files byte-identically
with the existing local overlays. The upstream `addEdges` approach/reverse
compilation method is unchanged across the reviewed range.

Added raw-data uniqueness/endpoint checks and revision-289 cache routes for both
stair directions at cost 6. The Scavvo cache fixture now supplies its 32-point
prerequisite explicitly and verifies refusal at 31, rather than relying on the
empty account's snapshot. Scavvo, Observatory, Shilo tomb and Elemental Workshop
cache corrections pass. Release native navigation/data/real-map cases pass
10,056 assertions in 35 cases, plus 24 assertions in those four Python cache
cases. Debug passes the combined 39 cases (10,080 assertions). Both full Windows
build configurations, pinned formatting across 638 files, changed-spec dialect
lint, whitespace and manual C++ spacing checks pass.

This reconciles the reviewed transport/stair data delta and preserves the older
regeneration baseline. It does not advance overall implementation parity or
claim live acceptance. Remaining batch consumers, full latest suites, earlier
aggregate Debug watchdog failures, coverage, Linux and live P2 acceptance remain
open.


### Forward stall-recovery batching

Migrated the follower's first forward-recovery scan to one exact native batch
for its existing candidate window (46 route tiles at most, capped at the next
transport approach). Other floors, the player's current tile and unloaded tiles
are excluded from native targets. The existing geometry selector still decides
the furthest reachable tile or corridor fallback; its fallback behavior is
unchanged even when the batch contains no reachable target. Each synchronous
decision returns only the selected index; answers never survive a yield.

Regressions cover bounded request contents, complete follower recovery, blocked
and newly unblocked targets, unloaded/floor exclusions, refreshed position and
empty batches. Ordinary Python passes 1,504 assertions in Debug and Release;
the complete Release ported suite passes 2,934 assertions. Both Windows build
configurations and changed-file dialect/whitespace checks pass. This
reduces native searches in the recovery scan; no new latency measurement or
end-to-end performance claim is made for this caller. Remaining validation is
tracked in #166; earlier aggregate Debug watchdog failures remain recorded.


### Normal walk-target fallback batching

Normal selection retains the first individual candidate probe. Only when that
probe or its dispatch fails does it batch the remaining candidates. Dispatches
still run far-to-near, capped at the next transport approach, and keep the
existing terminal fallback when eligible. Other-floor and unloaded candidates
are excluded. A successful first candidate needs no batch. The callback and its
answers live entirely within a synchronous selection helper, so every later
decision observes fresh state. Shared batch serialization is also used by the
forward-recovery selector without changing its window or fallback policy.

Added complete-follower regressions for first-candidate success without a batch,
multiple rejected clicks in order, an unreachable first target, transport/floor/
scene exclusions and terminal fallback with an empty regular window. Debug and
Release builds and both ordinary Python suites pass (1,508 assertions). Dialect
lint and whitespace checks pass. Full Windows Release CTest passes with zero
failures across 1,047 registered checks, including the ported aggregate; optional
cache cases skip without configuration. Prior targeted revision-289 cache
results are recorded above. No new end-to-end performance claim
is made. Coverage, Linux, live acceptance and the earlier full Debug aggregate
watchdog failures remain outstanding.


### P2 acceptance follow-up

Normal fallback batching is committed as `0cfc08e`. Added a chained-shortcut
regression whose first landing is farther from the goal, covering all shortcut/
teleport policy combinations. WorldPathFinder passes in Debug and Release
(259 assertions in 24 cases). A separate real-cache route smoke test passes on
revisions 225, 274 and 289 in both configurations (9 assertions).

Added a reproducible [navigation live suite](../../e2e/navigation/README.md) using
the existing fresh-account harness, and included its scripts in CI dialect lint.
The final local-289 run passed the 31/32-point guild boundary, actual server
refusal, entrance greeting, both corrected staircase directions and guild exit.
A second scratch account observed two real agility failures in one crossing and
recovered within the four-attempt budget without repathing. Ten-tick samples
were 6,009/6,014 ms; both accounts logged out cleanly. The suite records SHAs,
binary/script hashes, preparation and elapsed times. Earlier setup failures
are preserved and excluded from passing evidence. Initial test setup was fixed
to set quest points after login and await crossing completion before teleporting.

Fresh normal Debug CTest completed 1,047 registered checks with one failure:
the ported aggregate hit the unchanged 300-second CTest timeout, after its
AccountLeveler members-combat file reported a watchdog timeout. This matches the
[#85](https://github.com/ineedbots/lc-headless/issues/85) validation limitation;
ordinary stdlib passed in that run. No timeout or coverage floor was weakened.

Windows script coverage used the existing documented coverage preset and its
timeout allowances. Full CTest passed 1,048 checks including the aggregate
(756.47 s); total test time was 921 s. While collection ran, additional meaningful
crossing guards were added for absent doors, failed exact approaches, stuck
failure dialogue and interruption during recovery. A supplemental full ordinary
suite was collected into the same raw-profile directory. Those guards pass in
ordinary Debug, Release and the coverage runtime (1,511 assertions). The final
report is complete (`partial=false`): 79,395/81,148 executable lines, 97.84%,
and all 443 modules meet the unchanged 95% per-file floor. Navigation is 99.55%
and traversal 96.07%. Report: `build/windows-script-coverage/script-coverage/`.

Both full Windows builds, pinned formatting (638 files), changed-spec/E2E dialect
lint and whitespace checks pass. The coverage-tool unit checks pass (8 tests,
1 platform-dependent skip). At that point Docker's Linux engine was stopped
and WSL listed only docker-desktop, so Linux/native validation was outstanding.
These results did not clear normal Debug aggregate acceptance or advance the
overall upstream baseline. P3-P9 remain pending.

### Linux and full-cache acceptance follow-up

The acceptance tests and live suite are committed as `0de524d`. After Docker
became available, full Windows Release CTest passed all 1,049 checks with the
225, 274 and 289 cache variables set (232.39 s, no skips). Log:
`build/upstream-p2-full-cache-release.log`.

Linux validation used Debian 12, Clang/LLVM 19.1.7 and libc++ 19, with the existing
`tools/docker/dsm/dsm-triplets` overlay to build dependencies against libc++.
Separate Docker volumes hold the source snapshot and build outputs; the original
caches remain mounted read-only at `/src/data/cache`, with the older revisions
in `225` and `274`. All three documented cache environment variables were set.
The tracked source snapshot is exactly `0de524d`; its tar SHA-256 is
`15e032161a604e554f4dd54cd844e0614b27d35c310d499bfa0728c0f161940e`.

| Linux run | Result | CTest elapsed |
|---|---|---:|
| Normal Debug | 1,058 passed, zero failures/skips | 387.45 s |
| Normal Release | 1,058 passed, zero failures/skips | 233.81 s |
| Native coverage build's tests | 1,058 passed, zero failures/skips | 387.25 s |

The ordinary Python suite passed in all three runs; the ported aggregates took
137.45 s, 76.27 s and 126.94 s respectively. No watchdog, CTest timeout, coverage
threshold or source denominator changed. Hidden Slow tests remain excluded.
These runs include the supported-revision route smoke, corrected guild stairs,
cache-backed walker cases and existing real-cache readers/bindings.

Initial runs read specs/scripts directly from the Windows bind mount and failed
ordinary-suite watchdogs during fixture setup. Moving the same tracked source to
Linux storage let the same binaries pass, first in isolation and then in full
CTest. Preserve those failed runs as environment evidence; they do not clear the
previous Windows Debug aggregate failure tracked by
[#85](https://github.com/ineedbots/lc-headless/issues/85).

Native coverage collection still fails after successful tests and profile merge:
LLVM reports two mismatched functions. The internal dump identifies zero-hash
mappings for generated account/proxy settings `from_json` functions, while the
profile contains nonzero hashes. The warning also occurs without adding the
entrypoint object. The collector correctly rejects the report; no trusted native
percentage or HTML report is claimed. This Clang 19/libc++ reproduction is tracked
in [#167](https://github.com/ineedbots/lc-headless/issues/167); CI toolchain impact
has not been established.

Logs, JUnit results, binary hashes and mapping diagnostics were copied to
`build/upstream-linux-acceptance/`. The `rs2004-upstream-validation-build` Docker
volume retains binaries and profiles, including the first failed collection in
`linux-coverage/coverage-initial-bind-mount/`. Linux coverage-tool unit checks
pass (8 tests, 1 platform-specific skip). Normal Windows Debug acceptance and
trusted native coverage remain open; implementation/data baselines are unchanged.


### P3 progress: acknowledged bank snapshots and Ikov bow selection

Source: selective quest/engine changes within upstream `877e9f1e` (#935).

QuestEngine now uses `bank.wait_ready(3000)` at its bank-read boundaries and
never forces a snapshot after a timeout. Acknowledged empty banks replace old
counts; missing acknowledgements or closure preserve the last snapshot and do
not turn an unread bank into a known empty one. Runtime cases cover immediate
and delayed empty acknowledgements, populated stock, timeout and closure.

Ikov accepts the four strung yew/magic bow IDs, checks Ranged 40/50, prefers worn
then carried usable bows, and passes the selected ID into the warrior equip
operation. Food/ice-arrow restocking and bridge-weight exclusions remain.
Spent magic/yew bows can be stowed before the later melee farm. Preparation uses
the selected bow's level, rechecks unknown bank/stage state, and stops asking for
bow-making skills after the warrior stage. Its journal reader now supplies
`QuestProgress`, retaining the local sealed-temple resume predicate.

Focused runtime and decision cases cover bow identity (including the identically
named unstrung stave), alternate bows, level refusal, selected-ID dispatch,
empty-quiver stowing, resumed preparation and the preparation latch. Focused and full ported-suite validation results are recorded below. Live Ikov replay
at 600 ms and renewed stdlib coverage remain pending; this does not complete P3
or advance the overall upstream baseline. Remaining shared contracts, dialogue
wait reconciliation and the other quest groups remain open.


Validation for this P3 slice:

- Windows Release rebuild succeeds; full ported Python suite passes (2,941
  native assertions), log `build/upstream-p3-ikov-runtime-release-final.log`.
- Linux Release rebuild succeeds with warnings treated as errors; full ported
  suite passes in 79.37 s. The matching text-option binding check also passes.
- Both Ikov real-cache specs pass on Windows (12.60 s) and Linux (12.56 s),
  with all three revision cache paths configured. No selected cache test skips.
- Dialect lint passes for all changed Python files; `git diff --check` and LF
  checks pass. No C++ code changed in this slice.

Docker used the existing isolated Linux source/build volumes, refreshed with the
final changed source/tests plus the original shared Scene harness. The source
base remains `0de524d`; the changes archive SHA-256 is
`4b4dcf3aeedbe4f12e74df3f53edd24e17a8bca9f044c6acd94a43a386100722`.
The retained precompiled header needed regeneration after the source snapshot's
timestamps changed; the complete Release rebuild and final incremental rebuild
both succeeded. Logs are `build/upstream-p3-linux-build.log`,
`build/upstream-p3-linux-final-build.log`, `build/upstream-p3-linux-runtime.log`
and `build/upstream-p3-linux-cache.log`. The owned container was stopped after
validation. Existing Windows Debug aggregate and native coverage issues #85/#167
remain open. Death Plateau is the next focused quest group.


### P3 progress: Death Plateau resumed supplies and bank recovery

Selective state/planning changes from upstream `877e9f1e` (#935) now restore
Tenzing's bread/trout preparation on in-progress runs until journal delivery
flags or a secret map prove it unnecessary. The local #139 policy remains:
preparation does not demand an iron bar; the quest uses bank stock or its
Wilderness ground-spawn fallback once climbing boots need spiking.

Carried climbing/spiked boots no longer imply completed map-track conversations,
and a coloured ball does not prove the combination was read. Actual quest
papers can still raise their corresponding stage or map milestone. Banked
certificates, secret maps (including after scouting), and boots are withdrawn
before requesting replacements. Spiked boots take priority over climbing boots.
Boot replacement waits for observed inventory delivery after a successful
house/dialogue transition. Unnoted IDs determine food quantities; cleanup banks
same-name notes while retaining the intended unnoted ID.

Focused decision/Scene cases cover resumed preparation, completed-delivery
exclusions, unknown bank scans, banked paper/boot recovery, full-pack banking,
noted food, iron-bar fallback, failed transitions and boots delivery timeout.
Old tests that inferred dialogue progress from tradeable items now assert that
those items alone do not advance the journal. Harold/dice outcomes, mechanism
acknowledgement, secret-path interaction reconciliation and live acceptance
remain pending; this is a partial P3 slice and leaves the upstream baseline
unchanged.


Validation: Windows Release rebuild and full ported suite pass (2,948 native
assertions), including the final request-isolation and dialogue-refusal cases.
Linux Release rebuild succeeds with warnings treated as errors; full ported
suite passes in 78.98 s, plus the matching text-option binding check. The
Death Plateau scout and members-troll cache specs pass on Windows (3.39 s)
and Linux (7.74 s), with all three revision cache paths configured and no
selected cache test skipped. Dialect lint, diff checks and LF checks pass.
No C++ code changed.

Logs: `build/upstream-p3-death-runtime-release-final.log`,
`build/upstream-p3-death-cache-release.log`,
`build/upstream-p3-death-linux-final-build.log`,
`build/upstream-p3-death-linux-final-runtime.log` and
`build/upstream-p3-death-linux-cache.log`. Docker reused the isolated Linux
source/build volumes, applying changes on top of the runtime source committed
in `e12a53d`; final source/test archive SHA-256:
`37438506ca9021fb338cb83224dbb28bba05d72b793134687b1b9672c9bd05fa`.
The owned container was stopped after validation. The prior slice was committed
as `e12a53d`; this resumed-supplies slice remains uncommitted for review.
Live 600 ms acceptance and renewed stdlib coverage remain pending, alongside
#85/#167. None of these results imply completion of the remaining P3 work.


### P3 progress: Harold drink acknowledgement and settled gamble outcomes

The resumed-supplies slice was committed as `66c2fa6`. This next selective slice
adapts upstream `877e9f1e` (#935) without replacing local room geometry,
three-attempt conversation recovery, exception propagation or dice cleanup.

One ale leaving the carried stack plus the gamble menu acknowledges service;
the step then finishes the combination-topic dialogue and reports its result.
It no longer requires every carried ale to disappear. Cocktails are optional:
carried drinks are offered, banked drinks can be drawn outside Harold's room,
and absent drinks do not cause a shopping trip. An already-entered room is not
abandoned for a banked cocktail. The ale step also uses banked ale first.
Gamble coin planning allows an affordable nonzero stake when the known bank
has no more coins, reserving the ale price at startup if necessary.

After Continue and the queued dialogue settle, the IOU or actual coin delta
identifies the round as IOU, win, loss or abort. Unchanged coins without an IOU
are an abort, regardless of panel text. A payable win reduces the estimated
purse; an unexpectedly paid overbid raises the estimate. The local retry bound
and cleanup remain in force.

Focused Scene/decision cases cover stacked ale, missing acknowledgement, stale
menus, optional drinks, low balances, banked ale, room-local cocktail policy,
retry without a cocktail, payable-win purse changes and queued settlement with
misleading panel text. Existing button/refusal/exception and room tests remain.
Mechanism acknowledgement, secret-path interactions, live 600 ms acceptance
and renewed coverage remain pending; P3 and the upstream baseline stay partial.


Validation: Windows Release rebuild/full ported suite pass (2,955 native
assertions); Linux Release rebuild/full ported suite pass (81.59 s), plus the
matching text-option binding check. The Death Plateau scout and members-troll
cache specs pass on both platforms (Windows 2.42 s; Linux 8.92 s), with all
three cache paths configured and no selected cache test skipped. Dialect lint,
LF checks and `git diff --check` pass. No C++ code changed.

The first full runs exposed a stale mandatory-cocktail expectation in
`test_defs_deathplateau_drink.py`; it now verifies that a carried cocktail is
confirmed before staking. Both complete suites pass with that corrected case.
The local 289 server script also confirms that ale service exposes the gamble
menu and that the queue settles payouts/IOUs; this inspection is not live
acceptance.

Logs: `build/upstream-p3-harold-runtime-release-final.log`,
`build/upstream-p3-harold-cache-release.log`,
`build/upstream-p3-harold-linux-build.log`,
`build/upstream-p3-harold-linux-runtime-final.log` and
`build/upstream-p3-harold-linux-cache.log`. Docker reused the isolated Linux
volumes with the runtime source from `66c2fa6` plus the changed source/tests.
Final source/test archive SHA-256:
`544ab3c81467de008254e7ea9456b3817ff620e154c6773db442bc0f3d8fe7c1`.
The owned container was stopped after validation. The Harold slice was committed as `cb8361b`. Live acceptance, renewed coverage and existing #85/#167
follow-ups remain open.


### P3 Death Plateau mechanism acknowledgement

Selectively ports the stone-mechanism changes from upstream `877e9f1e` within
reviewed endpoint `2fb49e8a`. The approach tile is (2893, 3563). A fresh message
mark precedes placement; success requires the equipment-room unlock message.
An already-correct arrangement takes and replaces its first ball to trigger the
server check. Pickup must succeed and clear the exact pedestal, and placement
must consume the carried ball and produce either its exact ground placement or
the unlock acknowledgement. Neighbouring tiles and old unlock messages do not
count. Existing exact loc matching and bounded source/recovery paths remain.

Six runtime outcomes cover resumed success, stale acknowledgement, refused
pickup, uncleared ground, adjacent placement and unconsumed inventory. This slice
leaves Tenzing's door, scene discovery and secret-path interactions for the next
bounded step. Live acceptance and renewed coverage remain pending.

Validation: Windows Release rebuild and full ported suite pass (2,955 native
assertions); Linux Release rebuild and both rs2b0t CTest selections pass (ported
suite 74.79 s). Both Death Plateau real-cache specs pass without skips on Windows
(2.12 s total) and Linux (6.74 s), with all three revision cache paths configured.
Dialect lint, LF and diff checks pass. The focused runtime file exercises 23
registered outcomes. The local 289 stone-placement script confirms the message;
this source inspection is not live acceptance.

Logs: `build/upstream-p3-mechanism-build.log`,
`build/upstream-p3-mechanism-focused.log`,
`build/upstream-p3-mechanism-runtime-release.log`,
`build/upstream-p3-mechanism-cache-release.log`,
`build/upstream-p3-mechanism-linux-build.log`,
`build/upstream-p3-mechanism-linux-runtime.log` and
`build/upstream-p3-mechanism-linux-cache.log`.
Docker reused the isolated source/build volumes, with runtime source at
`cb8361b` plus `build/upstream-p3-mechanism.tar` (SHA-256
`f1dfa8ed3ff8c22697a3ab6eb4a847d506cc1edb097717a8f514fd0e05005d14`).
The owned container is stopped. Mechanism changes were committed as `1b10d68`;
P3 and the overall baseline remain partial, and #85/#167 remain open.


### P3 Death Plateau door and scene interactions

Selectively ports the Tenzing door and scene-discovery changes from upstream
`877e9f1e` within reviewed endpoint `2fb49e8a`. The hut entry approaches its door
with radius zero and uses `LocPrompt` for door ID 3745, within four tiles, with a
25-second arrival goal. Success requires level zero and coordinates inside
2818..2822, 3553..3557; NPC proximity and a missing door no longer imply success.
The shared prompt handles the milkman dialogue and propagates crossing failure.

Cave entrance and ground-ball queries use bounded `find_scene_target` retries
instead of always sleeping two ticks. Secret-path scouting drops its unconditional
scene settle after walking, retaining its bounded zone-dialogue wait. Existing
navigation, hand-in and IOU menu-close recovery remain. Continuation/modal
acknowledgement in `read_iou`/`drain_until` remains a separate follow-up.

Runtime tests check the exact door prompt contract, radius-zero approach, wrong
floor, propagated failure, real prompt arrival/timeout, and delayed cave scenery.
Live 600 ms acceptance and renewed coverage remain pending.

Validation passes: Windows Release rebuild and full ported suite (2,955 native
assertions); Linux Release rebuild and rs2b0t tests (ported suite 79.16 s).
Both Death Plateau cache specs pass without selected skips on Windows (2.44 s)
and Linux (7.07 s), with all three revision cache paths configured. The focused
runtime file now exercises 25 registered outcomes. Dialect lint, LF and diff
checks pass. Local 289 door-script inspection confirms the automatic milkman
exchange/crossing; it does not replace live acceptance.

Logs use the prefix `build/upstream-p3-interactions-`: `build.log`,
`focused.log`, `runtime-release.log`, `cache-release.log`, `linux-build.log`,
`linux-runtime.log` and `linux-cache.log`. Docker reused the isolated source/build
volumes with runtime source `1b10d68` plus `build/upstream-p3-interactions.tar`,
SHA-256 `c2c0782cd2cee4c8eb12d06a75b5886e4984ea8c918f8f8aff15586bd40e43b8`.
The owned container is stopped. This interaction slice remains uncommitted.
Next: IOU/drain continuation acknowledgement and remaining P3 quest changes.
P3, live acceptance and coverage remain incomplete; #85/#167 stay open and the
overall reviewed upstream baseline is unchanged.


### P3 remainder implementation and validation

The interaction slice was committed as `9ce12ff`. The remaining implementation ([review dispositions](UpstreamSyncQuestAudit.md))
compares the pinned quest diff by behavior, preserving local recovery. Applied
changes include acknowledged dialogue consumers, bounded direct scene queries,
barcrawl completion-response retries, six-tick Digsite tray discovery, cupboard
and spinning-wheel recovery, optional buy alternatives, owned rune-leg selection
and Chronozon spider-aware stands/path avoidance plus acknowledged antipoison.
Native pathfinding and local follower-clearing remain in use. Validation is in
progress; this section does not claim P3 acceptance or an advanced baseline.


P3 validation checkpoint: final approach-fix Windows Release full ported suite
passes with 2,962 native assertions; final Docker Linux Release ported suite
passes in 107.24 s. All 81 Windows real-cache selections pass without skips in
64.65 s with all three revision cache paths set. Linux cache validation and
renewed coverage are in progress. An initial Linux cache run overlapped a rebuild
and produced executable-launch failures; it is retained as rejected evidence
and is being rerun after the build.

The initial Family Crest/Digsite live attempt at
`build/e2e/upstream-p3-crest` was deliberately stopped via its verified operator
listener after review found the 30-second local walk needed a separate world
approach. It is not acceptance. Fresh replacement accounts in
`build/e2e/upstream-p3-crest-final` use the corrected binary. Other quest groups
continue on identical executed quest code; their binary differs only in the
Chronozon approach/cast recovery, which they do not exercise. Live results remain
pending. Normal 600 ms server ticks and existing server/save configuration are
preserved; only generated scratch accounts are used.


Final-source Docker real-cache rerun passes all 81 selections without skips in
145.96 s; the earlier launch-collision log is rejected. Linux build/runtime logs
are `build/upstream-p3-rest-linux-build-final.log` and
`build/upstream-p3-rest-linux-runtime-approach-final.log`. Windows full ported log:
`build/upstream-p3-rest-runtime-approach-final.log`. Real-cache logs:
`build/upstream-p3-rest-cache-release.log` and
`build/upstream-p3-rest-linux-cache-final.log`. Runtime source/test archive
`build/upstream-p3-rest-final.tar` matches all current archived files byte for
byte, SHA-256 `caeb796edb867a40d647c22f96943baaefe31403a483c1f149daca341a651876`.
Docker source is the previously validated `9ce12ff` runtime plus this archive;
the owned container has been stopped.

The earlier pre-approach-fix runtime archive `build/upstream-p3-rest.tar` has
SHA-256 `054f6c1c03d967ae3d9621f1ede0b426856ef9c97a24a0261f6164fb6d817345`.
The initial live groups use binary SHA-256
`2675746ac3489a514da730ce6b68285f880a1104682674d8ddcb0ad36cfe3103`;
the fresh crest-final group uses
`00202a3ddbb33725a7851d255d43dbd6bd22a3e3ce5242b1aa9ddf02afc72151`.
Both are based on client `9ce12ff356842ad079ff84d8c0278295ce789454` plus their
recorded changes, engine `8b83cbc82145ba27a6beb4f2615b5e6ae1088359`, nominal
600 ms ticks and prepared-account infinite run. Live acceptance remains pending.


Live checkpoints: the uninterrupted prepared-account queues passed Death
Plateau in 20m 14.297s (1 QP), Watch Tower in 1h 35m 17.258s (8 total QP),
Digsite in 35m 38.990s (6 total QP) and fresh replacement Family Crest in
45m 42.003s (1 QP). Each reports one new completed quest, zero deaths, no parked
queue entries and clean logout. These are 600 ms runs with seeded prerequisites,
ordinary banked supplies and infinite run; they do not demonstrate natural
account progression. Root artifacts remain under the run directories listed
above.

The first Ikov attempt failed after the warrior at the old 20,000-node reach
request; both Ikov and Imp Catcher now use the valid 10,816-node scene budget.
The first Hero pair showed pirate guards occupying Grip's remaining approach
and target; bounded exact-blocker recovery is tracked in #168. Its runtime
success/refusal/interruption/timeout/witness and integrated lure outcomes pass.
The resumed live group `20261128T022357-run-26fc` has fired real shots and taken
the keyring, but the row was clear, so this does not establish that it executed
the guard-clearing branch. Ikov/Fremennik and both Hero roles remain in progress.

The broad standard workflow suite passes all 1,511 assertions after updating
its acknowledged-bank fixture and inventory-based garlic outcome. Ordinary buy
steps no longer query shop stock unless an alternative was supplied. Rune-leg
selection is lightweight and no longer eagerly imports the full armour table.
The final current-source Windows ported suite passes 2,962 assertions; the
expanded focused file now has 20 meaningful registered runtime cases.


The accepted live checkpoints and timing limits are also indexed in
[e2e/VALIDATION.md](../../e2e/VALIDATION.md#upstream-sync-p3-acceptance).
The current-session clock probe measured 20 ticks in 11,993 ms and logged out
cleanly. Final full Linux Release CTest passed 1,058/1,058 in 292.58 s; a current
source rebuild and both Python suites plus text-choice binding passed 3/3 in
67.89 s after EOF formatting and runtime-test additions. Linux logs are
`build/upstream-p3-linux-full-validation-final.log`,
`build/upstream-p3-linux-build-validation-final.log`,
`build/upstream-p3-linux-source-final-build.log` and
`build/upstream-p3-linux-source-final-runtime.log`. The final source/test archive
`build/upstream-p3-final-source-tests.tar` matches the current archived files,
SHA-256 `456b240f24c72443562463dff6b2de7428cdbc0a1bc56e774a16405f7d1ef480`.
The Docker container is stopped. Full repository dialect lint passes.


The first complete current-source coverage collection passed all 1,049 test
selections but failed the existing per-file floors: Chronozon was 271/297
(91.25%) and wool 72/76 (94.74%). Its non-partial report and log are preserved
in `build/upstream-p3-coverage-before-recovery/` and
`build/upstream-p3-script-coverage-final.log`. Five additional outcome tests
exercise poisoned blasts, deferred unsafe drops, spider reposition refusal,
failed stand arrival and asynchronous wool production. They pass on Windows
and Linux Release; no floor or watchdog was changed. The full collector is
being rerun with these tests in `build/upstream-p3-script-coverage-complete.log`.

The superseding 93-file source/test archive, including those recovery tests, is
`build/upstream-p3-complete-source-tests.tar`, byte-checked against the working
files, SHA-256
`3c45168461288cd80870575b69530b91ea451bead8db66a8b13f128a77c8e2c1`.
Linux focused recovery evidence is `build/upstream-p3-linux-recovery-focused.log`;
Windows evidence is `build/upstream-p3-recovery-focused.log`.


All eight selected P3 live cases have now passed. The resumed group completed
Black Arm in 33m 23.396s, Phoenix in 40m 55.199s, Fremennik in 46m 49.801s and
Ikov in 48m 58.195s, measured from each resumed queue announcement through final
banking. These durations exclude the original failed/interrupted attempt and
the pause; they are not uninterrupted full-quest timings. Every result has one
new completed quest, a complete journal, zero deaths and no stuck queue entries.
The launcher exited successfully and confirmed all four clean logouts; log:
`build/upstream-p3-live-ikov-resumed.log`. The resumed client binary SHA-256 was
`d0c85041f7daf7e69dd6373cedf9fc03b7445645b928d7e4dca025442904d701`.
Its only later runtime source difference was EOF blank-line normalization in
`armour.py`; current-source Debug coverage and Linux runs include that formatting.
The guard-clearing branch was not observed live; #168 retains that limitation.


### P3 completion checkpoint

The remaining selected quest behavior is implemented and validated in the
working tree after `9ce12ff`; the prior slice was committed before this work.
The [quest audit](UpstreamSyncQuestAudit.md) records each behavioral disposition
and all 275 upstream quest paths. The full collector exited 0: all 1,049 tests
passed in 1,261.36 seconds, with a non-partial 79,679/81,421 (97.86%) report and
all 444 stdlib modules meeting the existing 95% floor. Chronozon is 285/297
(95.96%) and wool 75/76 (98.68%). Log:
`build/upstream-p3-script-coverage-complete.log`; report:
`build/windows-script-coverage/script-coverage/html/index.html`.

Final Windows Release rebuild passed after all live clients logged out; log:
`build/upstream-p3-release-build-complete.log`, executable SHA-256
`e629e092e2ddcef490d70a0989f1a99f93ed27e9023921d4542c31fcec79062e`.
Full dialect lint, LF checks and `git diff --check` pass. Linux full Release
1,058/1,058, Windows real-cache 81/81 (all three revisions), subsequent exact-source
runtime checks and all eight selected 600 ms live cases pass as recorded above.
No floors, watchdogs or server settings were changed.

P4-P9 remain pending; #166 stays open and no overall API/navigation baseline is
advanced. Normal Windows Debug aggregate/lifecycle timeout #85 and native LLVM
coverage warning #167 remain open and are not resolved by this Python-only
phase. #168 records the Grip guard recovery and its live evidence limit pending
review/merge. The owned Docker validation container is stopped; existing user
server and saves were left intact.


### P4 implementation and validation

P3 was committed as `4781f1c` before beginning the entire P4 scope. The working
tree now contains minimum melee resolution and dragon targeting, shared
Autocast/eating actions, AutoFighter opponent recovery and optional boost
potions, bank spell travel with exact rollback, delegated clue lifecycle
hooks, FireGiant attacker priority, loot normalization and the Brimhaven return
spell. [Combat review dispositions](UpstreamSyncCombatAudit.md) records the
upstream behavior retained or adapted and the P7 boundary.

Windows Release builds pass; initial full ported runtime passes 2,990 native
assertions and standard workflows 1,511. Real-cache selections pass 81/81 with
all three cache paths set and no skips. Linux full Release passes 1,058/1,058 in
191.86 seconds. Final-source runtime reruns are in progress after the additional
FireGiant script regression. Logs use `build/upstream-p4-` prefixes:
`build-final.log`, `runtime-full.log`, `standard-full.log`, `real-cache.log`,
`linux-build.log`, `linux-full.log`, `runtime-final.log` and
`linux-runtime-final.log`.

The full script collector exits 0: 1,049/1,049 in 1,343.06 seconds, non-partial
80,061/81,808 lines (97.86%), all 448 modules >=95%. New modules include
bank_teleport 124/127 (97.64%), combat_potions 85/86 (98.84%), with the shared
actions and clue requirements also above floor. Log:
`build/upstream-p4-coverage-full.log`; generated report:
`build/windows-script-coverage/script-coverage/html/index.html`. Later changes
are script/test/docs only; the embedded stdlib snapshot is unchanged. No floor,
watchdog or server tick setting was changed.

Final 32-file source/test/stub archive:
`build/upstream-p4-final-source-tests.tar`, byte-checked, SHA-256
`2aebf74c37944871f0c3ed59720fd981c97ac52a5d4a147fdd4f207adf661433`.
The earlier archive `build/upstream-p4-source-tests.tar` is an intermediate
snapshot, not the final source.

Live acceptance uses the new [combat harness](../../e2e/upstream_combat/README.md).
The first monitor failed before startup because a tick arrived before its
activity existed. The next probe correctly exposed missing Waterfall-start
preparation and an empty AutoFighter leash; both were rejected. In the fresh
`build/e2e/upstream-p4-combat-final` run, AutoFighter passed four kills, last
food, one restock/return and zero deaths in 159,593 ms. FireGiant then exposed
pocketpy's inability to compare booleans in a sort key; numeric priority fixes
it, with four passing actual-task regressions (melee/safespot, new/held target).
The group was stopped, and FireGiant's combat logout was unconfirmed; that group
is not accepted as a whole. Its logs remain preserved. Fresh scratch accounts
in `build/e2e/upstream-p4-acceptance` were seeded successfully and are now running
the final code. No NPC or existing-save state was modified.

P4 remains pending final live acceptance. P5-P9 remain pending, #166 stays open,
and the overall API/navigation baseline remains unchanged. #85 and #167 remain
separate open issues; no C++ files were changed in this phase.


The fresh mixed run `20261128T072351-run-7e07` additionally confirmed AutoFighter
with nine kills, last food, one restock/return and zero deaths in 295,800 ms,
followed by clean logout. FireGiant exposed a second shared-host integration
issue: its writable `status` field was not a `set_status` method. The shared
action now supports both host contracts, exercised through the actual
FireGiant eating/arming methods. That mixed run is rejected as a group and its
FireGiant combat logout was unconfirmed; fresh FireGiant-only acceptance is
running under `build/e2e/upstream-p4-fire-final`, seed
`20261128T072939-seed-6147`, run `20261128T073131-run-b327`.

The post-host-fix source/test/stub/live-harness archive supersedes the earlier
snapshot: `build/upstream-p4-host-final-source-tests.tar`, 37 byte-checked files,
SHA-256 `a00f810578986a408be2d5b7600b494ef685e131a8723b4ea7b6fdd16241379a`.
Release build passed (`build/upstream-p4-build-host-fix-final.log`), executable
SHA-256 `9bd2d686b06f68b7fd2d73c67abf26e5a6442c0d1559e1bfc44e437a840365e6`.
The earlier link attempt raced the live executable lock and is rejected; the
owned mapped binary was preserved by renaming within the build directory.
The live FireGiant monitor now records the cycle, then uses normal exit/walking
to reach safety before requesting logout.

The original full coverage report is preserved under
`build/upstream-p4-before-host-fix-coverage/`; a full current-source rerun is
active in `build/upstream-p4-coverage-host-final.log`. Final Linux build/full
CTest, Windows ported/standard suites and full dialect lint are rerun after the
host fix. Additional script regressions keep bank teleport Off opt-in and reserve
an agility ticket slot with return runes. Source and tests are frozen while
these final gates run.


The post-host-fix FireGiant-only probe confirmed the last bite but exposed
remaining in-fight resupply/facing behavior: the loop retained ownership after
food depletion, and the newly added facing override could churn a healthy held
target. This probe was stopped and is not a pass. The final script now adapts
upstream `mustResupply` in both fight and leash and retains a healthy held target
until the existing stall policy permits a re-pick. Attacker priority still
applies on selection/re-pick and ignores skip suppression for an attacker.
Actual-task tests cover both changes. Fresh final FireGiant account
`p4fae0f2dfg` under `build/e2e/upstream-p4-fire-restock` starts with one food and
restocks four; this verifies both depletion and sustained fights without forcing
NPC state. The earlier mixed AutoFighter's nine-kill passing segment remains
valid individual evidence; mixed launcher failures are not described as passes.

Post-host-fix Windows ported 2,990 assertions and standard 1,511 pass; full Linux
Release again passes 1,058/1,058 in 175.68 seconds. Logs:
`build/upstream-p4-runtime-complete.log`,
`build/upstream-p4-standard-host-final.log`,
`build/upstream-p4-linux-host-build.log`,
`build/upstream-p4-linux-host-full.log`. Additional final script tests will be
rerun after the FireGiant loop correction; embedded stdlib is unchanged.


Final script/runtime snapshot:
`build/upstream-p4-complete-source-tests.tar`, 39 byte-checked files, SHA-256
`b6b7e5a695c210b8882eb12048e886579c15c35af187e71aa6f07220f80569c4`.
It includes the final FireGiant resupply/held-target corrections and their actual
task regressions. Windows full ported suite passes 2,990 assertions in
`build/upstream-p4-runtime-restock-final.log`; final Linux standard/ported
runtime selections pass 2/2 in 56.31 seconds, log
`build/upstream-p4-linux-complete-runtime.log`. Final dialect lint passes in
`build/upstream-p4-final-lint.log`; LF and `git diff --check` pass. The owned
Docker container is stopped. Live and renewed coverage remain pending.


P4 live acceptance now passes both selected cases. Final fresh FireGiant run
`20261128T073728-run-10cf` reports 2 kills, 2 restock trips, last food and zero
deaths: cycle 650,397 ms (10m 50.397s), total 665,997 ms (11m 5.997s) including
normal Camelot escape and safe bank return. The launcher exited 0 and confirmed
logout. Log `build/upstream-p4-fire-restock-run.log`; exact account/settings,
source and timing limits are indexed in `e2e/VALIDATION.md`.

The parallel post-host-fix collector passed all 448 file floors at
80,067/81,814=97.86%, but one real-cache eligibility/journal watchdog test failed;
its report is partial, not an accepted coverage run. Log:
`build/upstream-p4-coverage-host-final.log`; report preserved under
`build/upstream-p4-host-parallel-coverage/`. The same test passed in isolation
with tracing and the unchanged watchdog in 2.53s, log
`build/upstream-p4-eligibility-isolated.log`. A clean full serial collector is
running with Docker stopped in `build/upstream-p4-coverage-complete.log`.
The earlier claim that the whole parallel run passed is superseded by this
explicit failure record. P4's final coverage gate remains pending.


### P4 completion checkpoint

P4's selected implementation and validation gates are complete in the working
tree after committed P3 `4781f1c`. The final clean serial collector exited 0:
**1,049/1,049 tests**, non-partial **80,067/81,814 (97.86%)**, all **448** stdlib
modules at or above the unchanged 95% floor. Total CTest time: 1296.89 seconds.
Log `build/upstream-p4-coverage-complete.log`; report
`build/windows-script-coverage/script-coverage/html/index.html`. The eligibility/
journal watchdog case also passes within this full run. The earlier parallel
failure remains preserved; no root cause or general parallel-timing fix is
claimed. No watchdog, floor or server setting was changed.

Final Windows Release ported runtime: 2,990 native assertions; standard Python
workflows: 1,511. Real-cache selections: 81/81 across 225/274/289. Linux full
Release: 1,058/1,058, plus final script/runtime 2/2 after the last FireGiant
consumer corrections. The new runtime files register 46 focused cases across
combat actions/identity/supplies, bank travel and clue lifecycle. Both live cases
pass their required multiple-fight, last-food, restock/return and clean-logout
gates with zero deaths, with preparation, source and mixed-run limits explicitly
recorded in [e2e validation](../../e2e/VALIDATION.md#upstream-sync-p4-combat-acceptance).

Final source/archive, LF, full dialect lint and diff checks pass; the owned Docker
container is stopped and all owned live clients have ended. P4 changes remain
uncommitted for review; no push, PR or merge was performed. P5-P9, #85 and #167
remain pending, #166 stays open, and no overall API/navigation baseline advances.

### P5 completion checkpoint

P4 was committed as `25d4c783c02652c9ea59d82c260eac0a2a1eb9aa`. P5's selected
production, gathering, agility and runecrafting scope is implemented and
validated; see [the disposition audit](UpstreamSyncProductionAudit.md) and
[the acceptance record](../../e2e/VALIDATION.md#upstream-p5-production-and-travel-2026-11-28).

Windows Release passes 1,049/1,049; Linux Release passes 1,058/1,058, with all
three revision caches supplied. Clean serial script coverage passes 1,049/1,049,
80,095/81,842 lines (97.865399%), non-partial, all 450 modules meeting the 95% floor.
Both new shared helpers reach 100%. Fourteen focused P5 outcomes include final
smithing depletion without a tool; its last bot-only ordering adjustment passes
Windows Release, traced Debug and Linux Release regressions after the full
platform/coverage runs, with embedded stdlib bytes unchanged.

All seven prepared-account live scenarios pass at normal 600 ms ticks, including
chainbody/warhammer banking, both carried-string modes, fruit pack pressure,
plank selection and a solo Law ferry/craft/bank cycle. A stricter fresh follow-up
also confirms the settled plank island landing. All accepted runs log out
cleanly; failed/superseded harness probes and exact source/run provenance remain
recorded. Existing paired Cosmic/Mule behavior is retained and regression-tested;
no new paired or older-revision live acceptance is claimed.

P5 remains uncommitted for review. P6-P9, #85 and #167 remain pending, #166 stays
open, and the overall API/navigation baseline remains unchanged. No push, PR or
merge was performed. The owned Docker container is stopped and live probes ended.


### P6 market implementation checkpoint (2026-11-28)

P5 is committed as `29ac30b` (`fix(production): complete upstream P5 production
and travel`). P6 implements shared eligibility and sale quantities, rune
plateskirt alternatives, plural fallback and shop price curves, float-preserving
batch deposits, live trade-side pack reads, bounded exact-ID dumper offer batches,
confirmation checks and exact confirmed receipt. Resumed unowned confirmations
are declined; acknowledged empty dumper banks finish while unread banks retry.

The [market audit](UpstreamSyncMarketAudit.md) records each upstream disposition.
[Paired market acceptance](../../e2e/upstream_market/README.md) covers a seven-kind
ore dump and a partial rune plateskirt set order, including both final banks and
the retained float. Final validation results are recorded in
[e2e/VALIDATION.md](../../e2e/VALIDATION.md).

P6 remains uncommitted for review. P7-P9, #85 and #167 remain pending; #166 remains
open and the overall API/navigation baseline is unchanged. No push, PR or merge
is part of this phase.


P6 final validation status: full Release suites passed on Windows (1,049/1,049)
and Linux (1,058/1,058), and all four paired live accounts passed. Final P6 and
MarketMaker specs pass with tracing. A test-only source-name cache correction
preserves attribution and the original deadlines, fixes the real-cache quest
watchdog under tracing, and passes its regressions on Windows Debug/Release and
Linux Release. The clean full collection still times out only the aggregate
ported test at 900.09 seconds: 1,049/1,050 tests passed, but `partial: true`.
Full coverage acceptance therefore remains pending #85; this is not a coverage
pass or full P6 acceptance claim. The implementation and validation evidence are
ready for review, with no collector or owned live process left running.


### P7 implementation closeout (2026-11-28)

Implemented all three AccountLeveler slices: controller/training through 70,
hard-clue requirements/access and optional Seers supply/economy. See the
[behavior audit](UpstreamSyncLevelerAudit.md) for retained local behavior and
[validation record](../../e2e/VALIDATION.md#upstream-p7-accountleveler-2026-11-28)
for exact source provenance, rejected attempts and prepared live limits.
Windows/Linux Release passed with all three caches; final application/test bytes
passed 3,025 ported runtime assertions on each platform, focused Debug tracing,
dialect lint and existing quality checks. Normal-tick live checkpoints exercised
higher fletching, earned Agility 14-to-15, crowd relocation, a paired exact supply
purchase and a prepared hard trail through guardian/casket and bank return.
The trail required disclosed fixture repairs/resumes; whole 60-to-70 endurance
and six naturally generated hard steps are not claimed. Full script coverage
acceptance remains tracked by #85. P8/P9 and #166 remain open; #167 is separate.
No overall API or navigation/data baseline advances in this commit.

## P8 implementation and validation closeout (2026-11-29)

Ported upstream #935 (`877e9f1e`) as `bots/shades.py` and the
`shades_of_mortton` package, with reusable `rs2004.mortton` operations.
The controller covers local serum, temple repair and oil, noted buyback,
magic pyres, all shade/key tiers, surplus silver chests, loot disposal and bank
resupply. Prayer potions and high alchemy remain explicit settings. See the
[port audit](UpstreamSyncShadesAudit.md) and
[user guide](../scripting/shades-of-mortton.md) for contracts and adaptations.

Windows/Linux Release suites passed 1,051/1,060 tests with all three revision
caches. After the final bot-only recovery/travel changes, both full ported-script
cases passed again with 3,074 native assertions each; dialect lint and the pinned
C++ format check pass. Focused new embedded-module coverage is 100%, 95%, 96.08%
and 100%; aggregate coverage acceptance remains pending #85.

Normal-600-ms revision-289 prepared live acceptance completed three Fiyr
cremations, three earned silver chests, loot sales and a normal bank reload,
then logged out cleanly. This is a segmented acceptance run on one scratch
character following an external server interruption. It seeds one access key,
not spare chest keys or serum/oil/remains/rewards; the wrapper requests the
final bank checkpoint after a completed cycle. It does not prove fresh
Loar-to-Fiyr progression or older-revision live behavior. Exact sessions, source
hashes, fixture correction and recovery failures are retained in
[the validation record](../../e2e/VALIDATION.md#p8-interruption-and-resumed-recovery-checks).

P8's selected implementation and validation gates are complete. P9, #85 and #167
remain pending; #166 stays open. No overall API/navigation baseline advances.


## P9 catalog and audit closeout (2026-11-29)

P8 was committed as `11533df`. P9 finishes the selected pinned-range source
review: every original 205 audit finding has a recorded disposition, all 213
commit SHAs are verified, and all 75 upstream bot folders map to 78 local
entrypoints with checked BOT registrations/re-exports. Exact anchored native/
Python replacements and narrow browser exclusions leave `coverage.py --all`
and `--bots` reporting nothing missing. See the
[final catalog audit](UpstreamSyncCatalogAudit.md).

Generated bow/dragonhide/smelting rows now have shared local consumers. Zaff's
two missing exported shops match the local engine and supply AccountLeveler's
existing staff offers without duplicated stock/price rows. All seven retained
catalog/market outputs match the reviewed candidate semantically; all five
navigation exports remain byte-identical. The selective exporter records its
source SHA and refuses modified source tables.

Windows Release passes 1,051/1,051 (107.02 s, four workers); Linux Release passes
1,060/1,060 (621.60 s, serial), with all three revision caches supplied. Focused
Debug/Release, full dialect lint, Windows port-tool tests and Linux audit-tool
tests pass. Focused tracing covers the new production data 66/66 and changed
shops 2,242/2,242, both 100%. No C++ source changed. Exact source provenance and
rejected setup runs remain in
[the validation record](../../e2e/VALIDATION.md#upstream-p9-catalog-and-audit-validation-2026-11-29).

P1–P9 selected source work and P9's validation gates are complete. Per the user's
explicit boundary, work to complete #85 was not undertaken: aggregate coverage
acceptance remains pending, #167 is separate, and #166 stays open. The reviewed
endpoint is `2fb49e8a`; implemented API and navigation regeneration baselines remain at
`27e57fa3` with the documented selective overlays. No full upstream parity,
new live acceptance, push, PR or merge is claimed. The owned validation container
is stopped and all owned test/client processes ended.
