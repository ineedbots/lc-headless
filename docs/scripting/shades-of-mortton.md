# Shades of Mort'ton

Run `bots/shades.py` with the `ShadesOfMortton` settings namespace. This is the
repeatable minigame bot; use the quest runner to complete the prerequisite quest.
Live acceptance uses local revision 289; older revisions have no live minigame
acceptance claim.

The bot requires Firemaking 80, Hitpoints 50, completed Shades of Mortton and
Priest in Peril, and an equipped melee weapon and armour. Bank a tinderbox,
hammer (or Flamtaer hammer), a working axe and lobster pot. Keep suitable melee
equipment equipped. Death or a missing weapon stops the script for recovery.

```json
{
  "script": {
    "file": "bots/shades.py",
    "settings": {
      "ShadesOfMortton": {
        "prayer_potions": true,
        "high_alchemy": false
      }
    }
  }
}
```

Prayer potions are optional banked supplies, used at Prayer 43 or higher for
Protect from Melee. Without them the bot uses food. High alchemy is opt-in:
at Magic 55 it uses banked nature and fire runes on eligible new chest loot;
otherwise it sells unwanted chest loot to Razmire. Carried baseline items, worn
equipment, fine cloth and one Flamtaer hammer remain protected.

The controller stocks lobsters, coins and magic logs from the bank. Missing food
requires Cooking 40 and, without raw lobsters, Fishing 40 and a lobster pot.
Missing logs require Woodcutting 75 and a usable axe. Banked magic logs can fund
shop purchases even without the woodcutting level. Skills for gathering are
checked only when their supplies are missing.
Bank departures carry eight loose lobsters for the swamp journey; local noted
refills target four. Banked remains are limited to preserve working pack space.

In Mort'ton it obtains serum ingredients locally when needed, cures Razmire,
buys building supplies and olive oil, repairs/reinforces the temple, sanctifies
serum for permanent access, and makes sacred oil. Four doses make each magic
pyre log. Partial oil vials are combined and empty vials/rotten food discarded.
It trades noted food, logs and optional potions back through Razmire in bounded
batches, keeping a 500-coin reserve and verifying sales and receipts.

The expedition starts with Loar shades and follows keys through Phrin, Riyl,
Asyn and Fiyr. One key of the highest owned tier is reserved for access; only
surplus silver keys open reward chests. Pack space is reserved for remains and
chest rewards. Unfinished funerals and chest openings are resumed before new
work, and only rewards at the owned pyre pillar are collected.

Progress reports show status, activity, cycles, kills, cremations and chests.
Repeated unavailable supplies or unacknowledged actions stop with a reason,
preserving the remaining inventory. An interruption can resume within the
running bot; a process restart does not persist ownership of an unfinished pyre
or a partially completed shop transaction.
When resuming a stocked inventory inside the catacombs, the controller exits
before village shopping. If serum has no ashes source, it requests bank supplies
before hunting more tarromin.

Reusable catacomb and funeral operations are available under `rs2004.mortton`;
see the [port audit](https://github.com/ineedbots/lc-headless/issues/166#issuecomment-7265793920) for their contracts.
