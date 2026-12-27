# Upstream P5 production and travel acceptance

Run from the repository root against the local development revision-289 engine
at normal 600 ms ticks:

```powershell
python e2e/upstream_production/run.py prepare --run-dir build/e2e/p5-fresh --operator-port 8093
python e2e/upstream_production/run.py seed --run-dir build/e2e/p5-fresh --operator-port 8093
python e2e/upstream_production/run.py run --run-dir build/e2e/p5-fresh --operator-port 8093 --timeout-minutes 15
```

The launcher creates fresh scratch accounts and copies the bot/probe scripts.
Seeding is one-shot. Never reuse existing saves or change world settings.
Inspect `version.json`, `client.log` and `results.json`; a failed launcher is
not a group pass even if individual accounts produced passing markers.

| Case | Preparation and measured outcome |
|---|---|
| `sc` | Smithing 70, eight banked steel bars, banked hammer, carried warhammer. Make/bank two chainbodies and the last two bars. |
| `sw` | Same; make two warhammers and bank all three finished warhammers, keeping the actual tool. |
| `fs`, `fc` | Fletching 75, fourteen banked unstrung bows, three carried strings, no banked strings/logs. String three shortbows in one trip in each mode. |
| `pl` | Agility 60, food, platform 5. Read a naturally rebuilt safe plank row and reach the opposite platform. If the row changes mid-crossing, use the real pit rope (at most three recovery attempts) and retry the crossing, with at most five crossing attempts. No runtime loc changes. |
| `gf` | Woodcutting 75, an axe, 26 knives and Strange fruit fill all slots before a log. Mark gear prepared to isolate the normal full-pack decision, then run the real bank-and-return leg. |
| `lw` | Runecrafting 60, thirty banked essence, banked Law talisman, worn sword, carried helmet. Solo banks gear, withdraws talisman/27 essence, ferries, crafts, portals out and banks 27 Law runes at Draynor. |

Every wrapper measures an initial 20-tick clock probe. Elapsed time includes
that probe and final banking, excluding seeding/login staggering. These seeded
scenarios demonstrate transitions, not natural progression, endurance,
older-revision content or paired trading. Law uses the bot's native walk/bank
helpers; planks use the actual selector/crossing with a small platform host.

`--recovery-only` selects fresh plank/fruit accounts and a distinct suite name;
pass it on all three commands. Use a different folder/port for concurrent runs.
