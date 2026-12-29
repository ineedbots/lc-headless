# Revision 291 support plan

Status: implemented and validated on Windows; Linux checks run in PR CI.
This feature belongs on
`feature/revision-291`, branched from `develop`, with its own PR into `develop`.
Tracking issue: [#212](https://github.com/ineedbots/lc-headless/issues/212).
The default revision remains 289. Existing 225, 274 and 289 behavior must remain
covered. This plan does not depend on the upstream port or CRC fallback PRs.

## Reference sources and findings

The local reference is `../291server`, inspected on 2026-12-28:

- Engine: `4da090dee43e92c4b64ee9f36f864456228381b6` (clean checkout).
- Content: `53addb8621847fc68172a150aa5b2266c1f78f04` (clean checkout).
- Packed cache: `../291server/engine/data/pack/main_file_cache.dat` and indexes 0-4.
- Browser client: `../291server/engine/public/client/client.js`; bundled and
  minified, with no separate client source checkout present.

The comparison baseline is the local 289 engine at
`6f6c302283f54faa897a29af5b43fb6f1233d361` and content at
`706ce93e047d7b5e472a58990928445b99d8fdb0`. Local 289 development features,
including spectator support, are not revision requirements.

| Area | Confirmed comparison with 289 | Planned treatment |
|---|---|---|
| Server packets | All 59 main and 10 zone packet IDs and lengths match | Reuse the existing 289 tables explicitly for 291 |
| Client packets | All 82 packet IDs and lengths match | Reuse the existing 289 table explicitly for 291 |
| Payloads | Files under both `game/server/codec` and `game/client/codec` match byte for byte after text newline normalization | Retain existing layouts; extend protocol tests to 291 |
| Entity buffers | All TypeScript files under `src/network/rsbuf` match | Retain player/NPC masks and bit layouts |
| Login | `World.ts` uses the same seed request, revision marker, CRC block and login parsing | Send revision 291 through the established handshake |
| CRC endpoint | `src/web.ts` serves `CrcBuffer.data`; `CrcTable.ts` builds nine CRCs plus the existing checksum | Reuse CRC decoding; retain revision-specific cache keys when the fallback feature is integrated |
| Scenery definitions | Opcode 77 adds a `u16 multivarp` after `multivarbit` | Read that field only from 291 onward; resolve either selector |
| NPC definitions | New opcode 106 holds `multivarbit`, `multivarp`, and a count-minus-one child list | Decode and resolve per-account NPC transformations |
| Other definition packers | Obj, seq, spotanim, varbit and varp codec changes are expected-CRC constants only | Reuse formats and validate the actual packed cache |
| Interfaces | Packer adds Slayer skill slot 18; serialized layout is unchanged | Load using the existing format; audit component identities and skill exposure |

Relevant engine paths are `src/network/game/{client,server}/`,
`src/network/rsbuf/`, `src/engine/World.ts`, `src/cache/CrcTable.ts`,
`src/cache/config/{LocType,NpcType}.ts`,
`tools/pack/config/codecs/{loc,npc}.ts` and `tools/pack/interface/Interfaces.ts`.

Content IDs are mostly compatible, but not completely interchangeable. Comparing
`content/pack/*.pack` by numeric ID found these reused existing IDs:

- NPC 70: `mummy` becomes `slayer_master_1`.
- Interface component 2832: `xplamp:com_23` becomes `stats:com_243`.

No existing numeric IDs changed names in the compared obj, loc, varp, varbit or
inv packs. New entries exist across those packs. This is an identity audit, not
proof that all existing scripts or navigation edges work on 291.

## Implementation phases

### 1. Revision selection and shared protocol

Add `Rev291` in release order to `Revision_e` and the supported configuration
list. Keep 289 as the default. Add explicit 291 cases to protocol table dispatch
that return the matching existing tables, rather than copying identical arrays.
Audit every revision switch, equality and threshold across source, tests, tools
and documentation. In particular, cache varbit loading currently checks
`revision == Rev289` and must include later supported revisions.

Configuration remains serializable data only. Runtime services and mutable
per-account selectors do not belong in configuration option structs.

Extend fake-server login, reconnect, TCP/WebSocket and CRC tests with 291. Test
configuration round trips and validation, `game.revision()`, and exact packet
IDs, lengths and representative payload bytes. Do not change transport or login
security algorithms; use the server's configured public key normally.

### 2. Cache formats and transformation selectors

Add the 291-only field to opcode 77 without consuming it for 289. Extend
`LocType_s` and `LocTypeResolver` with direct-varp selection and the existing
varbit selection behavior. Add NPC opcode 106, its revision gate and child
references to `NpcType_s`, and an NPC type resolver.

Both selectors must match the reference client: prefer a present varbit selector,
otherwise use the direct varp; handle absent/unset varps, 65535 child sentinels,
out-of-range selectors and missing definitions deliberately. Confirm exact
selection and visibility semantics against the bundled browser client during
implementation. Share selector extraction if it removes meaningful duplication.

Add focused synthetic decoder/resolver tests for both selectors, absent children,
negative and out-of-range values, bit boundaries, malformed/truncated records,
and rejection of 291-only NPC definitions by older revisions. Preserve the 289
opcode-77 fixture to catch accidental stream misalignment.

### 3. Runtime integration and scripting

Keep the NPC's server index and wire type authoritative in decoded game state.
Resolve its visible definition against that account's current varps for names,
options, combat level and any relevant interaction/size behavior. Apply consistent
resolution in entity searches, menu option selection and script entity conversion;
an absent transformed child must not expose a stale clickable NPC. Static
`get_npc_type(id)` remains a definition lookup. Document the distinction between
wire type and visible type and test the public entity contract before changing it.

Extend scenery collision updates to direct-varp transformations, including a
disappearing child. Verify varp updates and reset events refresh affected scenery
without mutating shared cache definitions or leaking selectors across accounts.

Add Slayer at skill slot 18 through the native enum, script bindings, stdlib,
typings, experience reporting and operator output wherever skills are named.
Test revision availability and preserve existing total-level semantics for older
revisions. Dedicated Slayer automation is a separate feature.

### 4. Existing content compatibility

Audit hard-coded NPC/interface IDs, quest dialogs, bank/logout/experience-lamp
discovery, catalogs and walker assumptions against 291. Account for the reused
IDs above. Prefer existing semantic interface discovery; add narrow revision
overrides where an actual incompatible identity requires them. Do not replace
shared 289 catalogs or navigation exports wholesale with 291 data.

Record supported existing-script scenarios and any concrete limitations found.
New 291 quests, a complete Slayer bot and a full new-content catalog are outside
this support PR; incompatible existing functionality found during acceptance
must be fixed or explicitly scoped before support is declared complete.

### 5. Validation, documentation and PR

Add `RS2004_CACHE_DIR_291` to the real-cache fixture and build instructions.
Load the actual reference cache and validate definitions, selectors, component
discovery, map indexes and collision. Extend existing shared real-cache checks
without assuming every transformed definition has a varbit selector.

Run focused native and stdlib regressions, the full ordinary suite, formatting
and dialect checks, Windows Debug/Release builds and the existing Linux CI checks.
Run real-cache tests with all available revision caches and review coverage for
new branches. Report skipped tests and platform checks honestly.

Add an isolated live-291 acceptance harness using fresh scratch accounts and
ports under `build/e2e/`, following `e2e/README.md` and `docs/Building.md`.
Do not disturb the existing 289 server, monitored runs or user accounts. Preserve
engine/content/client SHAs, cache provenance, tick duration, seeded prerequisites,
commands, elapsed times and logs. Use normal 600 ms ticks for acceptance.

Live acceptance should cover login/logout/reconnect, scene rebuilds and walking,
inventory/equipment, bank and dialogue interactions, combat and XP/stat updates,
a real scenery transform and a real NPC transform. Exercise both varp and varbit
selection with deterministic fixtures if live content cannot naturally cover
both. Include one representative existing quest/bot flow and targeted reused-ID
checks. Full quest-suite parity is a separate, longer acceptance milestone and
must not be implied by a successful smoke run.

Update README, Features, Requirements, Configuration, Building, cache/revision
design references, scripting documentation/typings and CHANGELOG. Link the
tracking issue and validation artifacts in the separate feature PR into
`develop`; only mark it complete when the agreed acceptance criteria pass.

## Completion criteria

- Explicit revision 291 configuration loads its matching cache and logs in over
  supported transports; revision 289 remains the default.
- Protocol reuse is backed by exact table and payload tests.
- Both 291 transformation formats decode and affect live queries/interactions
  correctly, with per-account selector isolation and correct scenery collision.
- Slayer is available through existing skill-facing APIs and reporting.
- Existing-ID incompatibilities have targeted coverage and documented outcomes.
- Older revision regressions, real-cache checks and isolated live acceptance pass,
  with any broader bot-content limitations stated precisely in the PR.

## Implementation notes

The implementation reuses the verified 289 opcode tables and adds revision-aware
cache decoding, shared selector extraction, per-account visible NPC query copies,
menu/action guards and Slayer skill/reporting support. Wire NPC IDs remain stable;
`Npc.type_id` reports the selected form. Skill-name maps follow the VM's configured
revision. Account Leveler continues its existing supported training skills and
excludes Slayer until a training adapter exists.

The supplied 291 content leaves placeholder varps 399 and 400 non-transmitting.
An isolated acceptance fixture explicitly enables their transmission; it changes
neither the packed cache nor client logic. Ordinary login, tutorial and bank
preparation also ran against the unmodified reference engine copy. See the
[acceptance harness](../../e2e/revision291/README.md) for reproducible setup.

Existing identity audit: NPC 70 resolves to Turael in 291, and component 2832
belongs to the stats root (3917), rather than the lamp root (2808). The existing
lamp solver discovers buttons by their selector values and uses the actual open
modal, so it needs no hard-coded override. Obj, loc, varp and varbit numeric
identities retained their existing names in the compared content packs. Shared
navigation/catalog exports remain unchanged. This does not certify every bot
against new 291 content.

Final results, limitations and retained run artifacts are recorded in
[Revision 291 validation](../../e2e/revision291/VALIDATION.md).
