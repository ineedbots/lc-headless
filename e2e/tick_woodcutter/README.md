# TickWoodcutter on local revision 289

Use the development engine described in [Building](../../docs/Building.md) with
members enabled, normal 600 ms ticks, production off and external login disabled.
Start it from `../289server/engine` with `node --import tsx src/app.ts`.
From the client repository root, use a fresh ignored run directory.

```powershell
python e2e/tick_woodcutter/run.py prepare --run-dir build/wc-example
python e2e/tick_woodcutter/run.py seed --run-dir build/wc-example
python e2e/tick_woodcutter/run.py run --run-dir build/wc-example --timeout-minutes 20
```

The harness creates two scratch characters. Only run its seed script on fresh
local characters, as it clears their backpacks, sets Woodcutting and Fletching
to 99 and gives each a rune axe, a knife and three normal logs at Seers Willows.
The bank case starts with this kit in the bank.

The drop case samples XP for fifteen minutes after the first gain. Harvests use
random success rolls, so the fixed longer window reduces sampling noise while
retaining the 80,000 XP/hour requirement. The bank case
samples for 15 seconds before forcing a bank trip. Both must show three-tick
intervals, clear a full backpack, keep a knife and carrier, and gain more XP.
Before forcing that backpack, the probe settles the last batch's receipts and
fills remaining slots with at most three commands; it still requires an observed
full inventory before testing recovery.
The drop case must meet rs2b0t's 80,000 XP/hour benchmark. The measured
`xp_per_hour` in the session's `results.json` includes time spent changing trees.
Use `--cases dp` or `--cases bk` on the run command to select one case.
