# rs2b0t 8210032 adaptation

Tracking: [issue 182](https://github.com/ineedbots/lc-headless/issues/182).
Upstream: `8210032432681e65d5352ed2f45ef7b3f876b6c2`.
Scope: applicable gameplay, scripting and navigation changes across revisions
289, 274 and 225.

The port uses the current Python facades and native client rather than replacing
them with translated TypeScript files. Existing bounded recovery and revision
support take precedence over older upstream implementations.

| Upstream area | Headless implementation |
|---|---|
| Quest supplies, recovery and journal decisions | Shared quest food and pickaxe selection, bank-aware preparation, resumable steps, journal-confirmed recovery and bounded incident evidence in `rs2004.quests` |
| Quest-specific gameplay | Underground Pass, Regicide, Legends, Horror from the Deep, Heroes, Temple of Ikov, Tai Bwo Wannai Trio, Watch Tower, Dragon Slayer and the smaller affected quest modules |
| AIO preparation | Glass and prayer-dose producers, free-vial fallback, supply output checks, journal gang selection and a verified W1 Tamayu spear order |
| AccountLeveler | Longer active sessions, prayer deferral, owned equipment, herb camps, thieving recovery, production dependencies, crowd avoidance, bounded failure evidence and supplier production |
| AutoGatherer | Separate headless manifest using the Leveler production planner; defaults to banking resources on the configured world |
| Woodcutting | Shared knife-and-log cycle, carrier retention, action batches, stalled-cycle recovery and bank-trip handling |
| Combat bots | Ammunition recovery and resupply, shortbow special checks, caged greater demons, red-dragon spacing, persistent optional cannons and KBD protection supplies |
| Clues and markets | Bank preparation and route controls, ordinary tool acquisition, W1 supply purchases, verified note conversion, customer departure checks and clearer item labels |
| Navigation | Transport-name exclusions, directed shortcut requirements, Air altar exit, Yanille monkey bars and Wilderness web edges |
| Catalogs and settings | Food healing, shared tool metadata, generated item labels and added item/combat rows; custom string options and compound visibility metadata |

## Source audit

The upstream change contains 486 paths: 260 under `src/bot`, one browser client
worker, and 225 tests, fixtures, documentation, tools and packaging files.
The implementation review groups the bot sources as follows:

| Upstream source group | Paths | Disposition |
|---|---:|---|
| API | 123 | Port gameplay and recovery through the Python facades; retain equivalent existing acknowledgement checks and newer local fixes |
| Scripts | 92 | Port the affected bots, planners and shared helpers; preserve existing entry points and settings adapters |
| Data | 8 | Export catalog additions, item labels and gathering targets without replacing local revision fixes |
| Walker | 6 | Port route policy and data changes through native navigation, Python crossings and exporter overlays |
| Adapter | 2 | Implement scoped scene walking and interaction guards through the public facades |
| Runtime | 10 | Adapt incident evidence and settings; retain native account scheduling, watching, reconnects and failure logging |
| Multibox, panels and browser entry points | 19 | Browser and Electron session, credential, DOM and paint integration has no corresponding headless component |

Upstream tests inform the pocketpy regressions rather than introducing its
TypeScript test runner. Browser live-test harnesses, screenshots, recorded logs,
Electron packaging and wall-client deployment scripts are not copied. Native
cache loading already replaces the on-demand browser worker, so its closed-stream
retry fix has no matching request queue here. Navigation derivation changes are
represented by the reviewed exported edges and Underground Pass crossing table;
browser engine-directory defaults and probe commands do not alter runtime routes.

## Architectural adaptations

- GreenDragon, JiveDragons and JiveKBD remain separate runnable manifests. This
  preserves existing headless script names and saved settings. Upstream's merged
  site picker, prefixed Wilderness settings and settings-dependent factory are
  represented by the corresponding entry points and their startup settings.
- Accounts stay on their configured connection and world. W1 market operations
  run only on W1; other worlds use local acquisition or report the missing bank
  stock. Upstream browser world switching, credential handoff and one-shot
  reconnect state have no equivalent browser session to operate on here.
- Native script watching, account lifecycle and logging retain responsibility for
  reloads, reconnects and script errors. Quest and clue evidence use account logs
  and saved script state. Electron's report inbox, DOM roster, vault prompts,
  bundle ownership, canvas paint and desktop launch controls are excluded.
- Existing API factories keep their zero-argument contract. No built-in requires
  the upstream merged-factory convention after retaining separate manifests.
- Local walking guards wrap the public navigation and interaction facades. Their
  generator runner releases guards explicitly on errors, and the host closes
  them on stop: pocketpy does not unwind a `with` block after an exception.
- Cache identities and exact item IDs remain authoritative. The upstream
  `Cow hide` to `Cowhide` label cleanup does not change tanning or loot identities
  across the supported cache revisions.
- Supplier planning keeps the local cooldown, remaining-lot and randomized
  rotation policy. It includes the new production methods, arrow drop camps and
  adult-dragon lots, but does not introduce upstream's account-name hash preference
  for dragon hunting. Local acquisition and existing coin-budget checks remain
  the funding policy; the browser's world-switching million-coin market loop is
  not started on a headless account's configured connection.

## Retained local behavior

The port retains bounded Regicide spade recovery, exact Heroes garden geometry,
Watch Tower relic-replacement state, Underground Pass seam and re-entry handling,
and local bank and dialogue acknowledgements. It also retains the native client's
local pathfinding and the existing planner's local funding paths.

Navigation data is reproduced from the documented pinned baseline plus exporter
overlays; see [walker data](../../data/nav/README.md). Item and combat additions
come from the exact upstream tree while preserving existing local catalog fixes.

## Validation

Use the commands and per-file embedded-runtime coverage requirement in
[Building](../Building.md). Validation includes fake-server native tests,
independently scheduled pocketpy specs, bot loading, Python-dialect linting and
navigation export reproducibility. Real-cache tests require their documented
cache paths and may skip without them.

The 2026-12-20 Windows x64 Debug run passed 1,535 cases and skipped 82
cache-dependent cases (1,617 registered cases, no failures). Python dialect lint,
the 640-file C++ format check, 15 port-tool unit tests and `git diff --check` pass.
All five navigation JSON files match the pinned-baseline regeneration byte for
byte. The C++ changes also received a manual block and declaration spacing review.

The full traced run also completed without failures. Embedded-runtime coverage
is 91,641 / 93,646 executable lines (97.86%); all 491 modules meet the 95% per-file
floor. The report is complete, with `partial: false`. Runnable bot scripts remain
outside the embedded-library coverage metric and are exercised by their runtime
specs and bot-loading checks.

The live 65-case grand suite completed with 64 passes and one failure. Horror
from the Deep failed before summoning the junior because the casting readiness
check indexed a lazy bonus table that only supports `.get()`. The consumer now
uses `.get()`, with a real-table regression covering casting gear, penalizing
armour, unknown items and missing staff. All four targeted Horror specs pass;
the unfinished scratch account is being resumed without reseeding.
All seed phases passed after fixing the acceptance parser to handle Debug
source-location suffixes; 19 targeted launcher tests pass.
The earlier invocation failed during result parsing and launched no quests; its
artifacts are retained. The original grand suite remains failed; resumed evidence
will be reported separately. Full live acceptance remains pending. Cache-backed routes,
Linux CI, native coverage and release configuration builds remain unverified.
