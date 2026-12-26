# Entrana webwalker acceptance

Use the [shared launcher prerequisites](../phase17g/README.md#prerequisites)
with the local members server already running at its normal tick rate.
Prepare fresh scratch accounts after any failed or changed run; never reseed.

```powershell
python e2e/entrana/run.py prepare --run-dir build/e2e/entrana-new --operator-port 8580 --natural-run
python e2e/entrana/run.py seed --run-dir build/e2e/entrana-new --timeout-minutes 5
python e2e/entrana/run.py run --run-dir build/e2e/entrana-new --timeout-minutes 10
```

Four fresh characters exercise the generic `traversal.walk_to` entry point,
without quest-specific sailing helpers or teleports during traversal:

| Case | Requirement |
|---|---|
| `g` | Carry Body rune, bread and Knife, sail from Port Sarim, disembark on Entrana, then return and disembark at Port Sarim |
| `i` | Complete the same roundtrip wearing the permitted Ice gloves |
| `p` | Carry a Bronze axe: reject the route before moving, retaining the axe |
| `w` | Wear a Bronze dagger: reject the route before moving, retaining the dagger |

Preparation banks starter inventory, sets combat stats to 60 and teleports each
character to the same mainland starting tile. Positive cases must reach ground
tiles beyond both gangplanks. Negative cases must retain their starting tile;
a monk's eventual refusal is insufficient. The shared harness records source,
binary and script hashes, result markers, and clean account logout.

## Recorded run: 2026-12-26 UTC

All four cases passed with clean logout in
`build/e2e/entrana-check/run-v4`, session `20261225T223919-run-4ce8`
(04:39–04:40 UTC; December 25 locally). Both permitted characters boarded,
disembarked on Entrana and returned to the mainland. Both restricted characters
returned `False` with `last_reason == 'unreachable'`, remained at
`Tile(3093, 3244, 0)` and retained their weapons.

Client source: `09c5db715ca1fe2e83e351dee6c830f21b971379`.
Engine source: `6f6c302283f54faa897a29af5b43fb6f1233d361`.
Frozen Release binary SHA-256:
`61eba1dc3adf7137b56bcfed1a598a97907808f139529115254f50b070e2e7cc`.
The manifest records a 600 ms server tick and copied-script hashes. No server
configuration or existing account was changed.

The pre-fix baseline in `build/e2e/entrana-check/run-v2` confirmed that the
unarmed roundtrip worked, but both weapon cases planned the ferry, walked to
the monk and were refused. Its loose negative assertions only required staying
off Entrana; those results do not establish the planning restriction. The final
suite additionally requires rejection at the starting tile. The earlier v1
setup failed username-length validation before launch and is also preserved.

The earlier v3 run also passed all four cases on source
`2a96e4b6679ad1243bb063a07a77f00d135a02d4`, before the plain Knife exception
and its live inventory check were added. That integration snapshot passed the
complete Windows Debug CTest run: 1,620 passes, zero failures and eight optional
older-cache skips. After the Knife correction, the focused traversal, routeplan,
walker gate and native requirement checks passed 175 assertions in 15 cases.
Dialect lint passed. Logs remain under the ignored check directory, including
an intermediate failed unit fixture that incorrectly treated a woodcutting axe
as a supported web-slashing weapon; the corrected fixture uses a Bronze sword.
