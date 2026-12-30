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
After withdrawing payment, the set buyer walks back within one tile of the
maker's stand before requesting a trade. A bank booth can leave it three tiles
away, beyond the partner helper's two-tile request range when the maker returns
from fetching stock. Failed rendezvous movement fails the buyer case.
The wrappers measure 20 server ticks, use normal 600 ms ticking, check final bank
state, emit `E2E_RESULT` with elapsed time and request clean logout. Elapsed time
includes the clock probe and final banking, excluding seeding/login staggering.

Prepared stock, low test prices, developer access and a scripted buyer isolate
protocol behavior. This is not an open-world market, endurance, profitable-price
or all-revision acceptance test. Interrupted/swapped trades and refusal outcomes
are deterministic runtime specs rather than deliberate manipulation of public
trades. Use a new directory/prefix after a rejected seed or code change.

## Rendezvous regression: 2026-12-29

The original PR #215 full run failed the set pair: after banking, the buyer
remained at (2722,3492), three tiles from the returned maker at (2725,3491).
The partner helper correctly waited outside its two-tile request range.
The wrapper now walks back to the stand before requesting the trade; production
trade behavior is unchanged. Both added startup regressions failed before the
fix, then all three host tests and wrapper dialect lint passed.

All four fresh cases passed with clean logout in
`build/e2e/pr215-market-rendezvous-20261229-141333/upstream-market`, session
`20261229T141517-run-1b44`. The original failed session remains in
`build/e2e/pr215-full-289-20261229-124622/upstream-market`.

| Case | Result | Time taken |
|---|---|---:|
| Ore dumper | 210 gp banked | 59.993 s |
| Ore maker | Received 21 items across seven ores for 210 gp | 61.217 s |
| Set buyer | Received two sets for 66 gp; 934 gp banked | 70.202 s |
| Set maker | Sold two sets; retained 200-gp float and 866 gp banked | 64.211 s |

Times include the clock probe and final banking, excluding seeding and login
staggering. This isolated rerun used the original frozen PR executable from
client `3a5bce8cadc32797753da3cdb29808fa67728d43`, with the changed wrapper copied
at preparation. Engine: `6f6c302283f54faa897a29af5b43fb6f1233d361`, nominal
600 ms ticks; measured 20-tick probes were 12.001–12.012 seconds. Binary SHA-256:
`2d185843a0d12ae40e0ac7df5ee784139eb3738deb3140e4c6274f7418b9bce1`.
The session version file records script hashes. This passes the corrected
fixture separately; it does not replace the original full run's failed result.
