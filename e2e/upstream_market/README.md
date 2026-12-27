# P6 paired market acceptance

Run from the repository root against a local development revision-289 server:

```powershell
python e2e/upstream_market/run.py prepare --run-dir build/e2e/p6-fresh --operator-port 8097
python e2e/upstream_market/run.py seed --run-dir build/e2e/p6-fresh --timeout-minutes 7
python e2e/upstream_market/run.py run --run-dir build/e2e/p6-fresh --timeout-minutes 7
```

Every preparation generates four new scratch characters. Seeding stashes tutorial
items, runs the local `~clearbank` debug procedure only for those fresh characters,
checks an acknowledged empty bank, then gives the explicit prerequisites below.
It does not alter world NPCs/locs, existing player saves or server settings.

| Pair | Preparation and actual outcome |
|---|---|
| `mk` / `dp` | Maker banks 1,000 gp; dumper banks three each of seven ores (iron, copper, tin, coal, mithril, adamantite, runite). Actual MarketDumper withdraws notes, offers two batches and accepts the maker's 210 gp bid. Maker banks all 21 units; dumper banks exactly 210 gp. |
| `sm` / `by` | Maker banks 1,000 gp, three rune helms, two platebodies and three plateskirts, with no platelegs; float 200 gp. Buyer banks 1,000 gp, requests five rune sets and receives the two complete available skirt sets for 66 gp. Maker's actual Settle task deposits excess coins while retaining 200 gp; bank holds 866 gp, one helm and one skirt. Buyer banks two of every set piece and retains 934 gp banked. |

Both makers execute their normal market tasks with a fixture-only customer
filter admitting their generated partner. This prevents another acceptance pair
or concurrently running suite from taking over a prepared trade. The buyer drives only its own
request/payment/confirmation, and checks exact normalized goods and receipt;
trades target the generated partner names. No public-player trades are fixtures.
The wrappers measure 20 server ticks, use normal 600 ms ticking, check final bank
state, emit `E2E_RESULT` with elapsed time and request clean logout. Elapsed time
includes the clock probe and final banking, excluding seeding/login staggering.

Prepared stock, low test prices, developer access and a scripted buyer isolate
protocol behavior. This is not an open-world market, endurance, profitable-price
or all-revision acceptance test. Interrupted/swapped trades and refusal outcomes
are deterministic runtime specs rather than deliberate manipulation of public
trades. Use a new directory/prefix after a rejected seed or code change.
