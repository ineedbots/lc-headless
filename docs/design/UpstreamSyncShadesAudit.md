# P8 Shades of Mort'ton audit

Source: rs2b0t `877e9f1e` (#935), reviewed at
`2fb49e8a2a6f40878d7d68e4567eab09fe24a640`. This is the new repeatable minigame
controller, separate from the existing `quests/defs/mortton/` quest port.

| Upstream package | Local owner |
|---|---|
| `ShadesOfMortton.ts`, `settings.ts` | `scripts/bots/shades_of_mortton/bot.py`, `settings.py`; entry `scripts/bots/shades.py` |
| `policy.ts`, `advanced-policy.ts`, `loot-policy.ts` | Bot package `policy.py`, `advanced_policy.py`, `loot_policy.py` |
| `supply.ts`, `serum.ts`, `temple.ts` | Bot supply/gathering/crafting policies; reuse the existing Mort'ton quest serum, villager, shop-order and altar helpers |
| `shop.ts`, `combat.ts`, `loot.ts`, `expedition.ts` | Bot package transaction, upkeep, disposal and phase controllers |
| `data.ts`, `route.ts`, `minigame.ts` | Embedded `rs2004.mortton.data`, `.route`, `.minigame` |

The embedded operations accept a log callback and generator upkeep callback.
`Minigame.hunt(tier, limit)`, `cremate(tier)`, `open_chests(minimum_tier)`,
`resume()` and `exit()` are generator operations returning success.
`pending()` is synchronous; `stats` reports kills, burned remains and acknowledged
chests. `MorttonRoute.area(area)`, `.local(tile)` and `.exit()` are generator
operations. Pure `catacomb_path(origin, target, counts)` returns key-gated door
steps or `None`. These APIs do not persist transaction ownership across process
restarts.

Local adaptations:

- Browser paint becomes `on_progress_report`; browser input becomes native
  inventory operations with dynamically discovered shop components.
- Buyback waits for shop stock after the backpack sale receipt, preserving the
  transaction across an interruption in that native packet handoff.
- Local serum checks for an ashes source before hunting tarromin. A restarted
  expedition leaves the catacombs before attempting village shops.
- Bank departures carry eight loose lobsters to tolerate swamp spoilage before
  serum access is available; local food refills still target four. Remains loads
  continue to reserve working pack space.
- Promise serialization becomes a generator upkeep reentry guard. Every owned
  prayer is disabled through generator-driven stop/stand-down hooks.
- Native NPC health uses `max_health`; local game messages use `game_messages`.
- Generator cleanup explicitly restores bank note mode and closes shops on
  normal/failed/exceptional returns, because pocketpy has no `finally`.
- Closures carry scene targets one level, breadth-first routing visits newly
  queued nodes, and switch exits become phase returns in Python.
- The quest's ordinary-log, two-dose Loar pyre helper remains unchanged. The new
  minigame operates four-dose magic logs and all five shade tiers with separate
  owned funeral/reward state.

Policy and runtime specs cover dose combination, wall restart decisions, key
reservation and progression, directional key-gated access/retreat, food/pack
pressure, expedition phases and bounded retries, owned loot baselines, native
noted buyback, note-mode cleanup, interrupted funerals/chests, death/missing
supplies, prayer dose receipts, optional alchemy receipts and interrupted temple
work. A cache-backed spec checks shade variants, note availability and the
scripted door/chest/pyre operations. Live results and their fixture limits belong
in [the validation record](../../e2e/VALIDATION.md).

P9's consolidated catalog/name audit and full coverage acceptance (#85) remain
separate. This phase does not advance the overall implemented/data checkpoint.
