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
| `g` | Carry Body rune and bread, sail from Port Sarim, disembark on Entrana, then return and disembark at Port Sarim |
| `i` | Complete the same roundtrip wearing the permitted Ice gloves |
| `p` | Carry a Bronze axe: reject the route before moving, retaining the axe |
| `w` | Wear a Bronze dagger: reject the route before moving, retaining the dagger |

Preparation banks starter inventory, sets combat stats to 60 and teleports each
character to the same mainland starting tile. Positive cases must reach ground
tiles beyond both gangplanks. Negative cases must retain their starting tile;
a monk's eventual refusal is insufficient. The shared harness records source,
binary and script hashes, result markers, and clean account logout.
