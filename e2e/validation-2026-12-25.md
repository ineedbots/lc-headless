# Live regression fixes and validation, 2026-12-25

Evidence for [PR #191](https://github.com/ineedbots/lc-headless/pull/191), addressing
[#190](https://github.com/ineedbots/lc-headless/issues/190),
[#192](https://github.com/ineedbots/lc-headless/issues/192),
[#193](https://github.com/ineedbots/lc-headless/issues/193) and
[#194](https://github.com/ineedbots/lc-headless/issues/194).

All **95 distinct live scenarios have passing validation runs**. This combines the
complete regression with fresh retests of its three failures; it is not a claim
that one complete execution finished 95/95 on a single binary.

## Complete runs and superseding retests

| Run | Cases | Result |
|---|---:|---|
| Original complete baseline | 95 | 89 passed, 6 failed; 5 h 20 m |
| Complete regression after the original fixes | 95 | 92 passed, 3 failed; 4 h 40 m |
| Fresh bank-start Shades retest | 1 | Pass: 4 kills, 1 cremation, 1 chest, restocked |
| Fresh prepared Shades retest, corrected chest route | 1 | Pass: 5 kills, 5 cremations, 3 chests, restocked |
| Fresh Legends Quest retest | 1 | Pass: quest complete, queue 1/1, 111 QP including seeded prerequisites, zero deaths |

The 95 scenarios comprise TickWoodcutter (2), navigation (2), market (4),
production (7), leveler (7), hard clue (1), Shades profiles (3), combat (2),
individual quest cases (65) and full F2P queues (2). Both complete F2P queues
finished all 18 quests at 39 QP with zero deaths and no stuck quests.

Fresh focused Witch's House, Death Plateau, hard clue and market runs also passed.
The market suite passed twice after its fixture correction. The hard clue run
earned Agility 15, completed the trail, restored supplies and banked rewards in
about 26 minutes, beyond the former shared deadline.

Two fresh fixed fifteen-minute woodcutting samples passed the unchanged
80,000 XP/hour requirement at **82,890** and **87,751 XP/hour**. Both retained the
knife/carrier and passed forced-full-backpack recovery. The previous three-minute
sample was noisy because harvest rolls are random; its failed repeat is retained.
See the [updated sampling instructions](tick_woodcutter/README.md).

## Functional changes verified

- Witch's House preserves a held magnet across shared journal stages and only
  replaces it after the explicit wrong-magnet refusal. Actual garden journal text
  establishes the unlocked-door stage.
- Death Plateau obtains a Blurberry special before gambling, using carried or
  banked supplies first. The focused run received Harold's IOU on its first settled
  gamble after serving the cocktail.
- TickWoodcutter polls client frames while gating actions by observed server ticks.
- Hard clue preparation and trail/restoration have independent deadlines;
  completed restoration is recognized before rejecting an elapsed deadline.
- Partner trades verify identity, wait for delayed offer inventory, and retain
  customers after shop-side failures. Acceptance makers admit their generated
  customers so concurrent pairs cannot consume each other's requests.
- Legends prepares prayer restoration for early jungle encounters, uses protection
  against bullroarer attackers, preserves gate-started guard conversations, and
  sources rune axes from the bank. Hostile-event recovery can finish a scripted
  jungle crossing before normal fleeing and returns to the safe exit afterwards.
- Shades reports controller stops synchronously and requests logout before the
  host's stop decision. The area-3 silver-black chest target is corrected from
  `(3457,9713)` to `(3459,9710)`. A real-cache spec now verifies all twenty key/chest
  coordinates against their placed locations.
- The real-cache CRC fixture independently reads the generated versionlist
  archive while retaining fixed references for stock archives. Client CRC
  computation and login validation are unchanged.

## Automated checks

- Windows Debug CTest: **1,619 passed, zero failures, eight optional cache skips**
  out of 1,627. Revision-289 real-cache checks ran; older cache variables were not
  configured. Log: `build/e2e/failures-190/debug-ctest-v8.log`.
- All **73 E2E host tests** passed, including clue deadline and synchronous Shades
  stop regressions. Log: `build/e2e/failures-190/host-tests-v6.log`.
- Focused real-cache chest and minigame tests passed: 8 cases, 41 assertions.
  Final event/module recovery tests passed: 3 cases, 57 assertions.
- Repository tool tests, Python dialect lint and pinned C++ formatting passed.
  CI enforces native builds, sanitizers and native/stdlib coverage; its final
  status is recorded on PR #191. The 95% per-file script coverage requirement
  was retained; module-dispatch regressions corrected the initially uncovered hook.

## Provenance and limits

Revision 289 engine source:
`6f6c302283f54faa897a29af5b43fb6f1233d361`. Runs used the existing local server,
normal 600 ms ticks and standard suite settings. Run-energy flags and complete
seeding profiles remain in each manifest. No server configuration or user
character was changed; developer seeding targeted newly generated scratch names.

The original baseline used client source
`369edb255151433bcbda5d69ea840010030d2b72`; the complete regression used
`ba2fbea98a49634531248561d82a61712760802a`.
Legends v4 used `f316e6c457fc1cebf1ec3e6a82e9f59a46fc1516`; prepared Shades v5
used `beb2d30c1f9269e7d79d2a2284fd58a99afdae45`.
The final safe-exit checkpoint correction is
`65d393352067f5f528f1ced50fe33ff7b8c3a0e2`, covered by the recovery specs.

Each application binary was frozen before launch. Manifests record Git HEAD,
binary SHA-256 and copied-script hashes separately. Bank-start Shades v3 was
prepared with diagnostic edits later committed in this PR and predates the
silver-black coordinate correction; the corrected mapping has independent
cache-backed and fresh prepared-profile validation. Passing evidence spans
these revisions rather than one uniform application snapshot. The live Legends
run kept random events enabled; its scripted hazard recovery has deterministic
runtime-spec coverage, rather than a forced live random-event injection.

Raw profiles, credentials and logs remain under ignored local paths:
`build/e2e/all-20261224-181436/`, `build/e2e/verified-190/` and
`build/e2e/failures-190/`. Failed or interrupted attempts are preserved and never
counted as passes: the original six failures; later Legends death, preparation,
gate and swarm failures; stopped Shades controllers; the diagnostic silver-black
chest failure; the early maker-constructor fixture failure; and the failed short
woodcutting repeat. No failed character was reseeded or resumed as a fresh pass.

These checks establish the listed acceptance scenarios, not every skill level,
random-event combination, older-revision live behavior or long-term profitability.

## Additional Entrana check: December 26 UTC

Four additional fresh-character cases passed using the generic webwalker:
Knife-carrying and Ice-glove roundtrips through both ferry/gangplank crossings, and
route rejection before movement for a carried Bronze axe and worn Bronze dagger.
The check found and fixed a missing live equipment-restriction field; proposed
bank withdrawals now refresh that restriction too. Equipment is never deposited
automatically. See [the Entrana acceptance record](entrana/README.md#recorded-run-2026-12-26-utc)
for source, binary and retained baseline evidence. These four checks are separate
from the earlier 95-scenario regression.
