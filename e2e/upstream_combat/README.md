# Upstream P4 combat acceptance

Run from the repository root with the normal revision-289 local server already
running, following [Building](../../docs/Building.md). The harness refuses existing
scratch saves and never changes server configuration or the tick duration.

```powershell
python e2e/upstream_combat/run.py prepare --run-dir build/e2e/upstream-p4-night --operator-port 8222
python e2e/upstream_combat/run.py seed --run-dir build/e2e/upstream-p4-night --timeout-minutes 20
python e2e/upstream_combat/run.py run --run-dir build/e2e/upstream-p4-night --timeout-minutes 65
```

Preparation creates two new accounts and copies the current scripts. Seeding
sets combat levels and gear, ordinary bank stock, one starting food and the
Waterfall Quest entry prerequisite (started, not completed). AutoFighter uses
the known Varrock south Guard camp. FireGiant walks from Seers through the log
raft, rock/tree ropes and ledge door. Both select `minimum` melee style. FireGiant starts with one food and restocks
four, so the same run verifies depletion and sustained combat. Run
energy is infinite on these scratch accounts; this is prepared-account behavior
acceptance, not natural training progression.

The wrapper drives the real bot through ScriptActivity and observes ticks. A
case passes only after at least two reported kills, consumption of the last
carried food, a completed restock trip and return to camp with food, with zero
deaths. AutoFighter enables the optional Varrock bank spell. FireGiant uses its
Camelot escape policy and local entry/exit recovery. The monitor prints a
20-tick timing probe, progress and a structured E2E_RESULT, then requests account
logout. The shared launcher additionally requires process success and confirmed
logout for every selected case. A parked or failed child is not a passing run;
retain its logs and use fresh accounts when preparation or combat was affected.

Record engine/client SHAs, binary and script hashes, tick probe, elapsed time,
stock and settings, plus interruption/restart limits in
[validation results](../VALIDATION.md). No developer commands run during the
acceptance phase except the declared account-only infinite-run setting.


Append `--fire-only` to each of prepare/seed/run to create an isolated FireGiant
follow-up after retaining a valid AutoFighter result. The final monitor first
records the completed fight/restock/return cycle, then leaves combat through the
bot's normal exit and walks to a bank before emitting its result and requesting
logout. `cycle_ms` and total `elapsed_ms` distinguish these durations.
An explicitly interrupted final bank walk retries on the next controller loop,
preserving the completed cycle. The return budget is five minutes for AutoFighter
and eight for FireGiant, measured from cycle completion across runtime restarts
of the loop generator. Other navigation failures and deaths still fail the case.
