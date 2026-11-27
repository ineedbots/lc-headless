# Navigation acceptance on local revision 289

Use the [shared launcher prerequisites](../phase17g/README.md#prerequisites).
The server must already be running in development mode with members content.
The harness refuses existing run directories and matching character saves,
creates random credentials under ignored `build/e2e/`, and never restarts or
reconfigures the server. Seed is one-shot; use fresh characters after a failed
setup. The run checks ten server ticks take 5–8 seconds, for nominal 600 ms ticks.

```powershell
python e2e/navigation/run.py prepare --run-dir build/e2e/navigation-new --operator-port 8196 --natural-run
python e2e/navigation/run.py seed --run-dir build/e2e/navigation-new --timeout-minutes 10
python e2e/navigation/run.py run --run-dir build/e2e/navigation-new --timeout-minutes 15
```

Two fresh scratch characters run navigation-only scripts:

| Case | Checks |
|---|---|
| `gd` | Planner rejects guild entry at 31 points; actual door reports the server refusal; entry at 32 settles its greeting; climb the corrected staircase both ways and exit the guild |
| `ag` | Cross Brimhaven Dungeon stepping stones until a real random failure and successful recovery have been observed, within at most 64 crossings |

Preparation sets combat stats to 99 and Agility to 12 through developer commands.
The guild case sets quest points during its test session because the server
recalculates them at login. These are seeded boundary tests, not earned quest
progression or natural training. Each agility crossing must reach its exact
target and produce the server's completion message before the next setup
teleport. No random roll, movement handler or server result is mocked.

The shared harness records client/engine SHAs, binary/script hashes and session
logs, validates both `E2E_RESULT` markers, and requires clean account logout.
Missing or unobserved failures, script errors, timeouts and interrupted runs fail
acceptance. Preserve failed sessions as evidence; never describe a run without
an observed agility failure as a pass.

## Recorded P2 run: 2026-11-27

Both cases passed in `build/e2e/navigation-p2-final`, session
`20261127T171946-run-8f33`, with clean logout and no restart. Time taken below
starts at each `NAV_TICK_SAMPLE` and ends at `E2E_RESULT`; it excludes preparation,
login staggering and the initial ten-tick measurement.

| Case | Result | Time taken |
|---|---|---:|
| Guild gate, greeting, stairs and exit | Passed | 14.390 s |
| Observed agility failure and recovery without repathing | Passed after two crossings; second crossing failed attempts 1 and 2, then recovered within its four-attempt budget | 31.796 s |

Client commit: `0cfc08e82768b1a01e718b30fb85246f85dfbbc6`; reviewed upstream:
`2fb49e8a2a6f40878d7d68e4567eab09fe24a640`; engine commit:
`8b83cbc82145ba27a6beb4f2615b5e6ae1088359`. The engine checkout had modified
browser assets; no backend source changes appeared in its working-tree status.
The Release client binary SHA-256 was
`31ca346bf5a3f1ee74bfe19df4fd1d75fb5ae2511033d61f07672483a12c73d1`.
The run manifest and session version file retain the script hashes and generated
configuration. Credentials remain only in ignored run artifacts.

This used protocol 289, the local cache, no infinite-run command, seeded combat
stats/Agility, and quest points set only during the guild test. Ten server ticks
took 6,009 ms for agility and 6,014 ms for the guild case. Earlier failed setup
experiments remain in `build/e2e/navigation-p2-acceptance`; they are not passes.
The intermediate corrected run in `build/e2e/navigation-p2-acceptance-2` also
passed, before the final no-repath assertion was added.
