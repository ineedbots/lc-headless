# Revision 291 validation, 2026-12-28

Implementation: `af6190b16ed4c83e176fb9808f95df1a0744e461`, followed by
non-instantiable utility constructor declarations and this validation record.
Revision 289 remains the default.

## Automated checks

| Check | Result |
|---|---|
| Windows Debug and Release application builds | Passed, including final helper declaration review |
| Full ordinary Debug suite | 1,552 passed, 83 optional real-cache cases skipped, zero failures; 1,635 registered |
| Full traced suite | Same 1,635 registered cases, zero failures, 83 optional cache skips |
| Embedded script coverage | 91,736 / 93,744 executable lines, 97.86%; all 491 modules meet 95%; complete report |
| Dedicated 291 cases with the real 291 cache | 7 / 7 passed |
| Standalone real-cache rerun across 225, 274, 289 and 291 | 83 / 83 passed, 711 assertions, no skips |
| Formatting and dialect | 647 C++ files passed; no dialect findings |
| E2E host checks | 74 tests passed across 14 scenario folders |
| Quality / porting / fleet tool tests | 11 / 15 / 7 passed |

The first full run caught four script regressions caused by adding an unavailable
skill to older-revision enumeration and an unnecessary traversal revision lookup.
After revision-aware enumeration and preserving the leveler's existing training
scope, the targeted rerun passed 20 cases and both complete suites passed.
The initial coverage attempt used sources superseded by that correction and was
rejected as stale; only the final complete report above is accepted.

Windows logs are retained locally as `build/rev291-full-tests-final.log`,
`build/rev291-script-coverage-final.log`, `build/rev291-real-caches-final.log`,
`build/rev291-revision-tests-final.log`, and the corresponding build/quality logs.
Coverage is under `build/windows-script-coverage/script-coverage/`.
Linux builds, sanitizers and native coverage are left to the PR's CI; they were
not run locally on this Windows host.

## Live acceptance

Reference engine: `4da090dee43e92c4b64ee9f36f864456228381b6`.
Reference content: `53addb8621847fc68172a150aa5b2266c1f78f04`.
Both reference checkouts remained clean. An isolated engine/data/database copy
ran on ports 8091/43691/8891 with members enabled and normal 600 ms ticks.
All accounts were fresh scratch characters; neither accepted run used infinite run.

The copy explicitly transmitted placeholder varps 399/400 to exercise the new
transform definitions. This fixture is necessary because the supplied content
does not transmit those selectors. It changes no cache bytes or client behavior;
see [README.md](README.md). Ordinary login/tutorial/preparation also succeeded
against the unmodified copied engine before enabling this fixture.

| Scenario | Outcome | Time taken | Local evidence |
|---|---|---|---|
| Final Release smoke | Passed: HTTP CRCs, login, Slayer, NPC varp/varbit forms and disappearance, scenery forms, walking, bank, equipment, lamp dialogue and combat XP; clean logout | 29.422 s from login to passing result, excluding preparation | `build/e2e/revision291-final-smoke` |
| Existing AIOQuester: Cook's Assistant | Passed: natural egg/flour/milk gathering, quest completion, earned 1 QP, zero deaths, zero stuck quests, final bank return and clean logout | 11m 34.206s from the queue start to passing result, including bank return; excluding preparation | `build/e2e/revision291-release-cook-b` |

The final smoke used executable SHA256
`85cb398626f29933abea297bff33ad7f60cccbd863feab8698a9bf15139628b1`.
The quest used the earlier feature executable SHA256
`0be5d4c70efc140c80bdb2ab292b1ac143d67c7baf7002d43ee606983b428165`;
the subsequent skill-enumeration correction was covered by the final smoke and
complete automated suites. Each run records binary and script hashes and server
fixture provenance. The clean implementation source snapshot is retained at
`build/rev291-validation-source.zip` and `build/rev291-validation-source.json`.

Earlier attempts remain in their original directories: an unmodified-server
transformation assertion exposed the untransmitted placeholders; another smoke
was interrupted by the automatic lamp solver; and an initial quest attempt was
stopped at an unsuitable scratch spawn before using the established Varrock-bank
preparation on a new account. None is counted as a pass or hidden by the final runs.

This verifies revision and core existing-content interoperability, not full
quest-suite parity, a complete 291 content catalog or dedicated Slayer automation.
