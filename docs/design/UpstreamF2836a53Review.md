# rs2b0t December 29 review

Tracking: [issue 214](https://github.com/ineedbots/lc-headless/issues/214).
Branch: `feature/upstream-f2836a53`, based on `develop`.
Range: `2ced1337953a` exclusive through
`f2836a5394dd0080d00ed37ff66c5cdf3709e051` inclusive.

This is a selective adaptation, not a full parity claim for the range. There
are three upstream commits and 289 changed paths under `src/bot` alone.
Review uses committed Git objects: the sibling rs2b0t working tree has unrelated
uncommitted edits and is left intact.

| Commit | Review disposition |
|---|---|
| [`73b8005d` #1515](https://github.com/rs2b2t/rs2b0t/commit/73b8005d) | Combined browser WALL launcher, target routing and desktop integration have no headless counterpart. Native revision 291, varp/varbit transforms and NPC variants already exist through #213. Server-specific gathering locations need cache-backed acceptance before inclusion in shared revision catalogs. |
| [`30801719` #1452](https://github.com/rs2b2t/rs2b0t/commit/308017191eaf87f701dc020fe614996e698b8f3f) | Apply the independently testable item, banking, clue, junk and quest fixes below. Retain local acknowledgements, revision handling and stronger recovery. The larger gameplay/controller changes remain explicitly outstanding in #214. |
| [`f2836a53` #1517](https://github.com/rs2b2t/rs2b0t/commit/f2836a5394dd0080d00ed37ff66c5cdf3709e051) | Browser dynamic-pricing label/help change. Headless has no shared browser market-feed producer, so neither its localStorage consumer nor its checkbox is added in isolation. Saved headless price books continue to determine quotes. |

## Applied behavior

- Inventory `first`, `contains` and `count` accept exact IDs and optional
  `any`, `unnoted` and `noted` selectors. Existing defaults remain compatible.
  Equipment ignores noted gear and selects catalog bow IDs rather than a
  potentially colliding display name; equipment removal accepts IDs too.
- Counted bank withdrawals select and acknowledge Item/Note mode and confirm
  the exact landed ID. Name-based counted withdrawals and load withdrawals
  reject multiple matching bank rows. Unlike upstream's global collision-name
  rejection, one matching row remains usable by name until existing headless
  supply callers complete their ID migration. `withdraw_x` also accepts IDs and
  an explicit form. `ambiguous_item_name` exposes the global collision list for
  callers requiring stricter selection.
  Synchronous `withdraw` and `withdraw_by_id` retain their existing raw-click
  contract and current mode; they are not silently converted into generators.
- Bank deposit batching gains opt-in `stop_on_stall` for serial callers.
  Food helpers accept a list of edible names while continuing to exclude notes.
- Quest junk tables track the committed upstream additions. Partner certificates
  and reusable Heroes keys are removed from the disposable list. Twenty-eight
  ordinary burnt/rotten food IDs are eligible independently of quest status;
  quest leftovers remain gated by completion. Reports include IDs and explicit
  keep/drop decisions. Dropping remains opt-in through the existing setting.
  Existing local quest labels are preserved where upstream and cache spelling
  differ. The quest room pass excludes genie lamps as well as bloated toads.
- Clues gate Crandor and Morytania on completed quests, allow a started Waterfall
  Quest for its raft, and require Agility 10 for the Brimhaven ropeswing. The
  AccountLeveler snapshot includes in-progress quests. A consumed challenge
  scroll counts as progress when the next rolled clue repeats the same ID.
  Quest/skill gates are checked before spending tool-acquisition retries.
- Preparation avoids re-provisioning an already joined Arrav partner, requests
  Smithing 34 when Horror still needs bridge nails, and includes Watch Tower in
  mixed-food selection. Waterfall can use sufficient owned food without forcing
  food production; Haunted Mine and Prince Ali likewise do not gain forced food
  preparation from this upstream update.
- Grand Tree retrieves banked twig IDs before replacement dialogue, making room
  and descending from Glough's tree through the existing kit path when needed.
  Its existing ten-second underground Narnode dialogue gap is retained.
- Dough mixing and IOU reading allow two ticks for queued journal closure.
  Restless Ghost retains its proven Search recovery and additionally tries Close
  on an open coffin when Search did not summon the ghost.
- Witch's House preserves twelve food slots, freeing room with the weakest
  excess single-bite food for gear removal and the ball. Its sustain list includes
  cake and shrimps. Casting preparation preserves equipped ammunition and accepts
  an optional room-making callback.

Public item/bank declarations and script guides accompany these changes. Native
backpack reads remain authoritative; browser side-panel snapshot plumbing is not
substituted for the native inventory decoder. Native trade offers already confirm
the exact offered ID and quantity, including prior offers.

## Outstanding audit and adaptation

The following are not represented as completed or inapplicable merely because
the selected fixes are tested:

- AccountLeveler supply interruptions, full-bank cleanup, crowd handling,
  alchemy/production planning, hold accounting and activity departure changes.
- Shared general-store cleanup, the standalone GeneralStoreJunkSeller and the
  new ArdyMassacre controller, with their headless manifests and inventory policy.
- QuestEngine travel evidence, resumable preparation and full-bank reset policy;
  remaining quest-specific Underground Pass, Regicide, Troll Stronghold, Legends,
  Heroes, Eadgar and other recovery changes in #1452.
- Clue retreat propagation and exact-ID stripped-loadout restoration, and the
  remaining acquisition/controller updates.
- Walking door cooldown/probe-cost recovery, agility-course edges, Karamja fare
  recovery and remaining gathering/production changes.
- Any shared market-feed service and dynamic-pricing integration. Its browser
  storage consumer alone would not provide a functioning headless feed.

These need separate behavioral comparisons and acceptance coverage against the
current source. This review does not advance the navigation regeneration baseline
or claim every upstream source path has been audited. Issue 214 stays open.

## Validation

The final Windows x64 Debug build and full CTest run pass: 1,561 cases passed,
83 cache-dependent cases skipped, no failures (1,644 registered cases). The
verified run takes 155.70 seconds. Its log is
`build/upstream-dec29-tests-verified.log`, with JUnit results at
`build/windows-msvc/upstream-dec29-verified-results.xml`.

Dialect lint, all 651 C++ format checks, 15 port-tool unit tests, changed-file LF
checks and `git diff --check` pass. The only C++ change is the native bank test:
it selects Bones by ID and supplies the server's Note-mode varp acknowledgement.
Its changed blocks and declarations received a manual spacing review.

The final traced build also passes the complete 1,644-case suite, with the same
83 cache skips and no failures. Embedded coverage is 92,333 / 94,378 executable
lines (97.83%); all 496 stdlib modules meet the 95% per-module floor. Its report
is complete (`partial: false`) at
`build/windows-script-coverage/script-coverage/summary.json`, with HTML alongside
it and the log at `build/upstream-dec29-coverage-verified.log`.
Earlier runs preceded final source/fixture changes and are retained as diagnostic
logs; they are not credited as successful coverage runs.

Live server acceptance, real-cache checks, Linux, native coverage and Release
builds have not run for this selected adaptation. The remaining upstream scope
above is not validated by these passing tests.
