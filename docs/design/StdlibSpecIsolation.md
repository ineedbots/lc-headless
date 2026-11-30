# Python spec isolation and account policy time

Issue [#85](https://github.com/ineedbots/lc-headless/issues/85) follows the
upstream P9 checkpoint `36be7f6`. The implementation is on a dependent branch
because #166 adds specs that must be included in the inventory. It does not
advance the upstream implementation or navigation baseline.

## Registration and isolation

`cmake/StdlibSpecs.cmake` generates Catch2 cases from `CONFIGURE_DEPENDS` globs.
Each ordinary plain, ported root, quest and hidden Slow file has a unique name
containing its path relative to `tests/Stdlib`. A normal build notices file additions and
removals. Generated includes live in the build tree and do not run Python at
configure time. They use the existing fixture and `Rs2b0tSpecs::Run` implementation.

The P9 inventory is retained: 90 plain files, 150 ported root files, 289 quest
files and three hidden Slow files. Each file gets a fresh VM; plain functions
within a file retain their shared module fixture. A ported file still has one
whole-file `run_specs` watchdog. Fixture headers, imports and assertions are
unchanged. Filename sections remain usable after selecting the new named case.

The 40 cache-backed walker files retain their own cache-aware fixture. Discovery
generates 39 file cases; the remaining AccountLeveler file keeps its 14 explicit
bounded groups from #31. No cache spec moves into the default non-cache fixture.
The native market-wire integration test intentionally reuses its Python fixture
in addition to that fixture's primary spec case.

The former two default aggregate cases contain 529 files. The final registration
uses 527 whole-file cases and 27 named scenarios for the two measured large files,
with one inventory case and one lifecycle-policy case added. Windows default
discovery therefore changes from 1,051 to 1,605 cases; Linux from 1,060 to 1,614. Slow files stay
hidden from default CTest and coverage. Their three named cases remain available
through explicit `[Slow]` selection. Test registration does not change the
300-second normal or 900-second tracing CTest limits, the 60-second ported and
one-second plain VM watchdogs, the existing tracing adjustment, or the Slow
one-hour VM limit.

`[SpecInventory]` independently enumerates source files and compares them with
compiled Catch2 registrations, checks hidden scopes and counts the 14 bounded
cache groups. For the two split files it also loads their unmodified Python
modules, reads every registered scenario name (including `test_each` rows) and
compares against `PortedSpecCases.inc`. Extra, omitted and duplicate scenarios
fail this check. Each of these cases has a fresh fixture and the unchanged
60-second watchdog (with the existing tracing adjustment). `tools/quality/test_stdlib_registration.py` exercises the actual
CMake generator in an isolated project: duplicate basenames remain distinct,
and normal builds regenerate after adding and removing a file. The existing
coverage collectors already run CTest rather than naming aggregate cases; their
collection logic needs no changes. Help text and Building.md describe the new
selection contract.

## Account time

`AccountOptions_s::now` is a per-instance callback with a production default of
`steady_clock::now`. All account policy observations use that monotonic domain:
idle expiry, relog/recovery, kill grace, summary and report scheduling, script
stepping, fleet flush observations and next-loop wait calculations. Existing
`AccountLifecycle` and reporter explicit-now APIs are reused. There is no global
fake clock, clock template or replacement of wall-clock timestamps.

`GameClient` retains its own real clock for networking, retry, silence, keepalive
and logout. VM watchdogs are unchanged. Two real 30-second account logout-timeout
tests and the loopback client/transport tests remain. Policy tests advance time
across boundaries rather than sleeping through production intervals.

New direct policy checks cover just-before/at/after idle, kill-grace, relog and
recovery deadlines, disabled idle, stopping cleanup and recovery replacing a
pending relog. Account integration checks advance a full 60-second recovery wait
and 30-second grace, and test exact idle/summary boundaries while exchanging real
loopback traffic. Existing progress-report tests already supply explicit times.

## Validation

The initial one-case-per-file trial passed Windows Release (1,580/1,580,
244.92 s) but was rejected for final acceptance: Debug failed the members-combat
file's whole-file watchdog (61.80 s), and tracing failed the integration file's
whole-file watchdog (304.52 s). These reported the exact files and scenarios,
unlike the former aggregate. The traced run was stopped after this failure;
its logs, raw profiles and owned-process stop record are retained under `build/`.
The Debug trial completed in 1,143.04 s with only that one failure.

The corrective split preserves all 10 integration and 17 members-combat scenarios,
including all original matrix iterations. No Python workload, watchdog, CTest
limit, tracing adjustment or coverage floor changes. A 608-assertion Release
inventory check verifies the final cases and scenario names. Final Debug/Release
and traced validation use the same limits and all three real-cache variables.

### Accepted platform checks (2026-11-29)

| Run | Result | Workers | Elapsed |
|---|---|---|---|
| Windows Release | 1,605/1,605, zero skips | 1 | 477.42 s |
| Windows Debug | 1,605/1,605, zero skips | 2 | 549.98 s |
| Linux Release | 1,614/1,614, zero skips | 2 | 392.38 s |
| Linux Debug | 1,614/1,614, zero skips | 2 | 460.85 s |
| Linux script coverage, native coverage build reused | 1,614/1,614; complete report | 2 | 416.16 s |
| Windows script coverage | 1,605/1,605; complete report | 1 | 1,178.16 s |

Both script collections cover 80,789/82,563 executable lines (97.85%); all 455 stdlib
files meet the unchanged 95% per-file floor. The executable-line/source manifest
is identical to P9's. There is no denominator reduction, omitted module or
smaller Python matrix. Both final reports have `partial: false`; the Windows
serial retry also passes the unchanged one-second quest watchdog.

The longest Windows ported scenario is the training adapter matrix: 9.36 s in
Release and 20.72 s in Debug. The two idle-summary integration cases take 0.10 s
and 0.32 s in the initial Release run, replacing real ten-second waits. These
runs had different scheduling/build contention from P9, so suite elapsed times
do not establish a total speedup. File isolation adds process/import overhead;
the two exceptional files add 25 extra VM/import setups. The measured benefit
is bounded work under the existing deadlines and file/scenario-specific failure
and scheduling feedback.

Normal platform evidence is `build/issue85-windows-final-release.log`,
`issue85-windows-final-debug.log`, `issue85-linux-release-tests.log` and
`issue85-linux-debug-tests.log`, with corresponding JUnit files. Linux script
coverage is `issue85-linux-script-coverage.log` and
`issue85-linux-script-summary.json`; the Windows counterpart is
`issue85-windows-final-script-coverage.log` and the report under
`build/windows-script-coverage/script-coverage/`. Linux source logs/reports also remain in
the `rs2004-upstream-validation-build` Docker volume.

Additional checks:

- The focused traced inventory and formerly failing scenarios pass 618 assertions
  in three cases (`issue85-bounded-focused-trace.log`).
- CMake discovery add/remove tests pass on Windows and Linux; the Windows full
  quality-tool suite and 639-file pinned C++ format check pass. Changed functions
  were also reviewed manually for declaration/block spacing.
- Coverage-tool regressions pass on Linux (eight tests, including the real LLVM
  fixture) and Windows (eight tests, one Linux-only fixture skipped).
- Full Python dialect lint reports nothing found. No Python runtime spec or
  stdlib source was modified.
- A cache-absent selection skips its 82 real-cache cases. The three Slow cases
  remain hidden; the filename `-c` compatibility probe passes.

### Rejected retries and remaining native gate

The first bounded Windows Release run completed 1,604/1,605 in 355.97 s:
`Connection closes without waiting` measured 91.1153 ms against its existing
50-ms limit. Three consecutive repetitions pass, and the clean serial full run
above passes with that same limit. The parallel Debug retry completed
1,604/1,605 in 671.40 s: a real-cache sight fixture's stdlib import hit its
one-second watchdog. Three consecutive repetitions and the clean full Debug
run pass without changing the watchdog. These runs overlapped other builds and
validation; the record does not turn the timing outliers into a product fix.

The bounded parallel Windows tracing run completed 1,604/1,605 in 608.90 s.
The default one-second quest watchdog failed. Its report meets the line floor
but is explicitly `partial: true`, so it is rejected as coverage acceptance.
The clean serial full collection above passes the same check and the full floor.
The rejected parallel report is preserved in `build/issue85-rejected-bounded-parallel-coverage/` and
`issue85-windows-bounded-script-coverage.log`. The earlier stopped whole-file
tracing attempt is retained in `issue85-rejected-file-coverage/`.

Native coverage's full CTest run passes 1,614/1,614 in 470.93 s, but collection
still rejects two LLVM mapping warnings. The diagnostic dump identifies the
same zero-hash generated `from_json` mappings for `AccountSettings_s` and
`ProxySettings_s` as [#167](https://github.com/ineedbots/lc-headless/issues/167).
No native percentages are accepted. The collector still selects all authored
C++ sources and rejects warnings; the serializers were not changed here.
See `issue85-linux-native-coverage.log`, `issue85-linux-mapping-dump.log` and
[the issue evidence](https://github.com/ineedbots/lc-headless/issues/167#issuecomment-7263629454).
This Debian 12 / Clang 19.1.7 / libc++ 19 result does not establish a failure
on Ubuntu/Clang CI. Native acceptance remains separate and pending.

Early Linux configure attempts failed setup after choosing an unavailable
unversioned compiler and losing the cached toolchain selection. Accepted builds
restore `/usr/bin/clang++-19`, `-stdlib=libc++`, the `/opt/vcpkg` toolchain and
`tools/docker/dsm/dsm-triplets` (`x64-linux-dsm`). No test or coverage limit was
changed to work around setup failures.

### Source provenance

The final 15-file source/test/tool snapshot is `build/issue85-final-source.tar`,
SHA256 `8a1a6fb167f6cbbcb7be9023224904788155cb746989a164469817d0adb58693`.
`issue85-source-files.json` records individual hashes; Linux/checkout bytes match
(`issue85-linux-source-proof-final.log`). Six binary hashes for each platform
are in `issue85-windows-binaries.json` and `issue85-linux-binaries.json`.
Earlier snapshots and rejected logs are retained, including the test-helper
spacing-only snapshot. Documentation closeout is outside the code archive.

#85's implementation is ready for review; native coverage acceptance remains
blocked by #167, and issues stay open pending their acceptance/merge policy.


### Native coverage follow-up (#167)

The later serializer fix on `fix/167-serializer-coverage` completes the local
native gate: all 1,616 coverage-build tests pass with all three caches, and the
collector completes without LLVM warnings. Executed credential/proxy readers
and writers remain in the authored-source report. The #85 results and rejected
runs above describe its original commit; see the
[current serializer investigation and acceptance](ConfigDesign.md#9-authored-credential-and-proxy-serializers-167)
for the follow-up change, toolchain check and evidence. Review and merge remain
pending for these dependent branches.
