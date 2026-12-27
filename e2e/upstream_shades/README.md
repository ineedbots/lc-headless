# P8 Shades of Mort'ton acceptance

Use the local development revision-289 engine at its normal 600 ms tick:

```powershell
python e2e/upstream_shades/run.py prepare --run-dir build/e2e/p8-fresh --operator-port 8108 --natural-run
python e2e/upstream_shades/run.py seed --run-dir build/e2e/p8-fresh --timeout-minutes 5
python e2e/upstream_shades/run.py run --run-dir build/e2e/p8-fresh --timeout-minutes 70
```

Preparation creates one fresh scratch account. It seeds level-90 combat and
gathering skills, the declared prerequisite quest/access flags, worn rune melee
gear, tools, 50,000 coins, 100 banked lobsters, 12 ordinary magic logs, eight
prayer potions and one silver-brown access key. It seeds no spare chest keys,
remains, sacred oil, pyre logs, serum or chest rewards. The permanent Razmire
cure is initially unset. No server-wide speed command is sent.

Prepared serum is applied directly to afflicted Razmire; the preliminary
conversation checks existing permanent access only when no serum is available.
Temporary cure requires this character's dose-consumption receipt, even if another
player made Razmire look cured. The local cure window expires early after ninety
seconds; it does not read hidden server flags.
If another player leaves Razmire looking cured, a trade may still open afflicted
dialogue for this character. The shop opener dismisses it, rechecks cure access
and retries within three total attempts. Unsettled cure interactions, changed
trade targets and silent trade attempts use the same bound; success still
requires the actual shop interface.

The wrapper runs the real controller. It must make its own serum/oil, hunt,
cremate, collect an earned surplus key and open a silver chest. After a completed
expedition cycle it requests a bank/restocking checkpoint through the real
controller, then emits `E2E_RESULT` and requests clean logout. The checkpoint is
explicitly requested by the harness; it does not prove that all supplies were
exhausted. The seeded access key isolates the Fiyr expedition from the random
time needed to earn every lower-tier key; policy/runtime specs exercise that
progression separately.

`run_prepared.py` uses the same commands with a fresh directory. It starts in
Mort'ton with carried raw supplies: tinderbox, hammer, 20,000 coins, four
lobsters plus 96 notes, one ordinary magic log plus 11 notes, a prayer potion
plus seven notes, and the single access key withdrawn from the prepared bank.
The original bank food/log/potion/coin reserve remains available for the final
restocking checkpoint. It still seeds no serum, oil, remains, pyre logs or
surplus keys. This isolates the expedition from the initial swamp journey;
bank restocking still requires the real return journey.

`run_unnote.py` isolates temporary serum access and exact noted buyback. It seeds
one serum vial and carried food/log/potion notes, then verifies five-item batches
and subsequent single-item food refills through the native shop. Spare notes
allow bounded replacement of stock lost to shared-shop decay or other buyers;
the check still requires the exact loose-item targets. After verifying both food
targets, the isolated probe drops its generated food outputs through normal item
actions to preserve space for logs, potions and the bot's expedition reserve. It does not
claim serum production or a minigame expedition.

Keep failed/interrupted sessions. Prepare again after changing application
sources; scratch scripts are copied when preparing. Credentials and logs stay
in ignored `build/`. The seed touches only its generated character. Never point
this harness at production or use an existing player name.

For an interrupted run, preserve its session directory and existing character.
The wrapper accepts `prior_kills` solely for previously observed Fiyr kills and
verifies that their remains are still carried before restoring the report
counter. Disable `repair_crafting` on subsequent resumes to preserve earned XP.
With `force_bank`, the wrapper instead verifies the prior remains in the bank
snapshot after depositing/reloading, allowing the earlier remains to be split
between backpack and bank.
Record changed scratch-script hashes and all interrupted segments; a resumed
expedition is not an uninterrupted acceptance run.

A controller that stops before the checkpoint emits a failed result with its
reason and requests account logout. Stop diagnostics run synchronously. The
real-cache minigame spec checks all twenty key/chest coordinates against placed
cache locations, including the silver-black chest in area 3.
