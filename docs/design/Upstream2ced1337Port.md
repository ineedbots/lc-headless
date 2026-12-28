# rs2b0t December gameplay adaptation

Tracking: [issue 208](https://github.com/ineedbots/lc-headless/issues/208).
Range: `8210032432681e65d5352ed2f45ef7b3f876b6c2` exclusive through
`2ced1337953a` inclusive, 22 commits and 41 bot source paths.
Branch: `feature/upstream-2ced1337`, based on `develop`.

The changes use the current Python facades, native account scheduler and local
bank acknowledgements. The existing revision support and E2E recovery fixes are
retained. The sibling rs2b0t working tree contains unrelated edits; review uses
the fetched committed objects without modifying those files.

| Upstream commit | Disposition |
|---|---|
| `c1b7dc7d` #1511 | HillGiant queries, tracking and grind targets accept both names; loot choices combine their drop tables; HP and melee rates use headless progress reports. |
| `3bf41f52` #1510 | Golrie's dialogue allows the six-second search gap. |
| `aa814e0d` #1506 | Remove Observatory Crafting and Tai Bwo Wannai Agility gates, including catalog exporter overlays and Observatory readiness. Other quests retain their gates. |
| `183c0bff` #1499 | Shared quest chopping validates working axes and avoids Ent trees; Eadgar, Monk's Friend, Tree Gnome Village and Ikov yield to events or lost axes. |
| `528cca10` #1496 | Barcrawl card use runs through Reach, retries up to four times and approaches wandering bartenders; no signature polling before payment. |
| `511f6ba0` #1493 | Legends banks spent book gems/runes and spare armour to make room for available fight food; explicit room deposits run directly. |
| `32cd9836` #1489 | Preparation selects the candidate with the least missing XP by level thresholds; ties keep queue order and existing selection/gating policy. |
| `99b7e4cc` #1485 | Family Crest plans room for ore and pending supplies before descending, preserves escape equipment/runes, eats for ore slots and climbs out without food or space. |
| `65f7ab4a` #1481 | NpcStop gains an optional bounded absence wait; Prince Ali distinguishes another player's missing Keli from its own completed tie. |
| `207e8771` #1480 | Lost City preserves law runes, optionally draws an affordable available teleport and tries Lumbridge/Varrock before the existing door fallback, respecting teleport policy. |
| `7f6b708b` #1478 | Scorpion Catcher frees room before requesting its first or replacement cage. |
| `14548801` #1475 | Regicide waits 45 seconds for scouts, then re-enters and leaves the voyage cave to rearm the ambush. |
| `5d4ba212` #1474 | Holy Grail banks spare items before collecting whistles and eats for the remaining slots; napkin acquisition also checks room. |
| `d1f12394` #1473 | Olaf withdraws the furthest banked lyre part or pet rock before reacquisition, also retrieving a banked unstrung lyre and trimming spent stew ingredients. |
| `cf744e6c` #1446 | Kharazi crossing can chop sideways toward the mouth, walk to a connected crossing side and wait/retry when another player fells its plant. Local no-walk chop dispatch remains. |
| `8ccf6d0c` #1486 | Same-process partnerships advertise Arrav completion and retain that fact beyond heartbeat expiry; a completed named peer releases the override. Heroes overrides remain. |
| `a47d0106` #1488 | Ikov eats excess food, waits for the weight acknowledgement and refuses the bridge while weight remains nonnegative. |
| `57701d0a` #1495 | Tourist Trap carries up to four bars and sixty feathers subject to purse/slot reserves and retries consumed materials locally. Local recovery keep lists and food floors remain. |
| `0828e9f7` #1503 | Intentional healing-rest time is consumed once by the elapsed quest recovery clock. Ordinary failure watchdogs remain active. |
| `fc9802e8` #1505 | Eighteen chicken anchors, Auto/named/Start tile selection, local bank mapping and default singular feather loot; CowKiller keeps its schema. Failed-loot cooldowns were already per bot. |
| `87e889f4` #1509 | Sheep Shearer buys at nearby Aemad while productive, otherwise shears and spins at Lumbridge Castle; nearest bank and coins retention. |
| `2ced1337` #1512 | HillGiant adds Prayer XP/hour only when configured to bury bones. |

Browser canvas, Electron metadata and browser live-test harnesses are excluded.
Their HUD behavior is represented by account progress reports, and useful test
scenarios are exercised through pocketpy runtime specs. The chicken table names
upstream map locations; servers and older revisions may have different content.
Navigation banks retain their local coordinates. No navigation graph regeneration
or protocol change is needed for this range.

Catalog quest corrections are preserved in `tools/catalogs/export_rs2b0t.ts`,
so regeneration from the existing baseline keeps the corrected skill gates.
The new chicken module records its upstream source separately from generated
tables. Public NpcStop, queue and helper declarations accompany the script guide.

## Validation

Windows x64 Debug build and the complete CTest run passed: 1,549 cases passed,
82 cache-dependent cases skipped, no failures (1,631 registered cases).
The separate traced Debug build also passed the complete suite. Additional
barcrawl interruption/payment regressions were then traced and merged with that
run. The final report has `partial: false`: 92,167 / 94,199 executable lines
(97.84%), with all 496 embedded modules meeting the 95% per-file floor.
The full traced suite alone passed its tests but initially reported barcrawl at
94.21%; the additional behavioral specs bring the merged report above the gate.

Python dialect lint, all 643 C++ format checks, 15 port-tool unit tests, 11 source
quality tool tests and `git diff --check` pass. The changed quest catalog matches
regeneration from the existing upstream baseline byte for byte. No C++ source
changed. The final coverage report is under
`build/upstream-dec27-coverage-final/`, with the full-run log at
`build/upstream-dec27-coverage.log` and additional profiles in the original
coverage build's `script-coverage/raw/` directory.

The Windows Release executable was subsequently rebuilt for live acceptance.
Real-cache validation and Linux builds have not run for this change. Cache skips
and the upstream chicken map provenance remain relevant when selecting a server
or revision.

### Live acceptance and interrupted bank returns

The complete 99-case, 22-suite batch started in
`build/e2e/upstream-2ced1337-20261227-152633/` with fresh characters and frozen
scripts. Its Release executable SHA-256 is
`50dacd5679347f8c462d257d373dab83ddca4368b8a59133704fc4a0d6e4ebe1`;
engine revision is `6f6c302283f54faa897a29af5b43fb6f1233d361` at normal
600 ms ticks. Dirty source snapshots, hashes, manifests and original results
remain in that directory. This batch finished at 02:41:19 UTC on December 28
after 314.4 minutes, with 97/99 cases passing. Both full F2P queues finished
18/18 quests, 39 QP, zero deaths and no remaining stuck quests, including their
final bank returns and clean logout. Demon Slayer's key-hunt retries recovered
without intervention. This was not a complete passing batch.

Two failures exposed acceptance-controller handling of cooperative interruption:

- AutoFighter recorded 11 kills, last-food consumption and a completed restock
  cycle. At 21:33:51 UTC, its final bank walk returned an interrupted outcome
  after a strange plant event, and the controller immediately reported failure.
- The hard clue trail completed before its bank return. At 21:53:37 UTC, after
  answering a mysterious old man, the bank walk returned interrupted and the
  controller raised `AssertionError: reward bank`.

The controllers now retain completed evidence and retry only explicit interrupted
navigation on the next loop. Bank-return budgets persist across cancellation of
the loop generator: five minutes for AutoFighter, eight for FireGiant and ten for
hard-clue reward banking. Stale navigation outcomes are cleared before each
attempt; other navigation failures remain fatal. Death checks are unchanged.
These are E2E controller changes, with no embedded runtime or bot changes.

Deterministic regressions reproduced both original failures before the fixes.
All 81 E2E host tests now pass, covering interrupted False returns, generator
cancellation, persistent deadlines, stale interruption markers and deaths.
The changed runtime scripts also pass the pocketpy dialect check.

Fresh AutoFighter, FireGiant and hard-clue follow-ups started separately in
`build/e2e/upstream-interruption-retry-20261227-161915/` using the same frozen
executable, ports 8910/8913 and new source/script snapshots. All three passed
and logged out cleanly; the follow-up finished at 22:46:10 UTC on December 27.
Every scenario therefore has passing evidence across the separate runs. The
original two failed results remain retained separately and have not been
replaced by follow-up passes. A new complete run of the committed PR revision
is required to establish a single passing 99-case batch.
