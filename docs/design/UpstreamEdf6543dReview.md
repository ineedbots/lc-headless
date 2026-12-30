# rs2b0t December 30 review

Tracking: [issue 217](https://github.com/ineedbots/lc-headless/issues/217).
Branch: `feature/upstream-edf6543d`, based on `develop` at `488c2a7b`.
Source: committed Git objects from `rs2b2t/rs2b0t`, fetched December 30, 2026.
Range: `f2836a5394dd0080d00ed37ff66c5cdf3709e051` exclusive through
`edf6543d3556507b4806ee57638a7fc3a9513743` inclusive. The range contains six commits and 60 changed paths.

The user selected existing-bot fixes for this pass and separate tracking for the
two new controllers. This review does not close the broader earlier backlog in
[issue 214](https://github.com/ineedbots/lc-headless/issues/214).

## Commit dispositions

| Commit | Headless disposition |
|---|---|
| [`b43e06ea` #1513](https://github.com/rs2b2t/rs2b0t/commit/b43e06ea) | Apply Taverley black-dragon melee chase eligibility and dying-target handling alongside the existing blue sites. Range and magic retain their safespots. |
| [`89054d1b` #1516](https://github.com/rs2b2t/rs2b0t/commit/89054d1b) | Browser NextGen Grand Exchange search guide and shell tests. No changed bot or native protocol behavior; there is no WALL chat-rendering surface here to patch. |
| [`1e29d57c` #1463](https://github.com/rs2b2t/rs2b0t/commit/1e29d57c) | Apply 100 ms burial retries, bounded no-progress recovery, event interruption and opt-out fast bank withdrawal/closure. Preserve native acknowledged Item mode, exact-ID receipts, tutorial-bone and note exclusions. |
| [`fcfa1115` #1467](https://github.com/rs2b2t/rs2b0t/commit/fcfa1115) | New MagicAxeHut controller is applicable future work, explicitly outside this pass per the user's choice. Track the full native port and acceptance in [issue 218](https://github.com/ineedbots/lc-headless/issues/218). Native NPC `animation` and `max_health` already provide the added upstream NPC reads. The tick-listener guardian/pause changes belong with its prayer controller; do not introduce an unused partial port. |
| [`b4c4346b` #1471](https://github.com/rs2b2t/rs2b0t/commit/b4c4346b) | New CannonRanger controller is applicable future work, explicitly outside this pass. Track its manifest, cannon ownership/recovery, provisioning and acceptance in [issue 219](https://github.com/ineedbots/lc-headless/issues/219). No existing headless cannon controller is replaced. |
| [`edf6543d` #1465](https://github.com/rs2b2t/rs2b0t/commit/edf6543d) | Apply three settled missing-stock confirmations, reset-on-visible-stock semantics, capped cutting bursts, immediate empty-pack handoff and opt-out fast withdrawal/closure with confirmed fallback. Preserve confirmed native deposits. Headless already recalculates nearest bank each trip, covering upstream's cached-bank invalidation concern without adding a cache. |

## Native adaptations

Both bots expose the snake_case `fast_bank` setting, defaulting to `true`. Item
mode remains acknowledged before any speculative withdrawal. Receipts use native
inventory IDs, not the browser bank side-panel snapshot. GemCutter confirms
deposits before its withdrawal burst rather than copying browser raw side-panel
deposit clicks. This keeps native deposit failure detection and avoids counting
a trip with finished gems still carried. The unnecessary post-deposit tick is
removed. The nearest-bank lookup remains uncached.

BoneBurier alternates away from the previous clicked slot while rereading the
pack, accounts only confirmed count decreases, returns after ten seconds without
progress and caps a load at sixty seconds. It retains its prior tutorial and note
protection and checks pending events before every click.

GemCutter tracks missing-stock streaks independently per gem. A visible stock
row resets its streak even when a withdrawal fails. A fast pass that falls back
does not record missing stock twice in the same trip. Confirmed depletion remains
latched for the run, as upstream does. Chisel/gem receipts must arrive before a
fast trip counts. A failed deposit stops that trip before any withdrawal.

Browser benchmarks, screenshots, HUD paint and built-in TypeScript registration
are not copied; the Python manifests and progress reports remain authoritative.
Upstream performance measurements are not headless benchmark results.

## Validation

Embedded runtime regressions cover pipelined burial and ignored clicks,
tutorial/note protection, pending events, stalled/refused burials, Item-mode
refusal, missed fast withdrawals with bank reopening, confirmed-route settings,
incomplete deposits, exact chisel/gem receipts, independent depletion streaks,
bounded cutting bursts and black-dragon melee versus safespot styles.

Windows x64 Debug build passes. The full Debug CTest run passes all 1,646
registered cases: 1,563 passed, 83 cache-dependent skips, zero failures. JUnit
results are in `build/windows-msvc/upstream-edf-results.xml`; the full log is
`build/upstream-edf-tests.log`. The targeted four-file runtime selection passes
as well; `test_upstream_edf_banking.py` contains 16 behavioral scenarios.

Full dialect lint over `src/Script/Stdlib`, `scripts` and `tests/Stdlib` passes.
The market fixture's three CPython regression tests pass. Changed files use LF
and `git diff --check` is clean. No C++ source changed.

No new live-server throughput result is claimed by this review. The accompanying
market E2E fixture fix is tracked under issue 216; its separate live validation
and frozen-binary provenance are recorded in `e2e/upstream_market/README.md`.
