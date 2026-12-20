# AccountLeveler

Set the account's `script.file` to `bots/leveler.py`. AccountLeveler plans training for all
19 skills, prepares supplies, and runs the selected bot through `ScriptActivity`.
It builds balanced melee stats first, then the remaining combat skills, then other skills.
Prayer training pauses at level 50 while another enabled skill remains below target.
An activity can run for ten hours of active work, with earlier stops for completed
targets, shortages, deaths or stalled progress.
A method can produce supplies for another: fishing and cooking food, collecting hides and
leather, mining and smelting bars, or collecting herbs and potion ingredients.
Supplier processing also assembles arrows when both ingredients cover the next
stock target. Red-dragon plans require level 70 in Attack, Strength, Defence and
Hitpoints, Wilderness permission, and an owned adamant or rune armour kit.
Saved failure diagnostics include the current plan, child task, destination and
bounded inventory and equipment snapshots. A diagnostic callback failure retains
the original activity failure.

`bots/auto_gatherer.py` uses the same production planner without skill targets.
Its `AutoGatherer` settings are `wilderness` and `sell_surplus` (default `false`).
By default it gathers and banks resources in the configured world. Selling requires
an account configured for World 1; the headless activity does not switch worlds.

```jsonc
{
    "server": {"transport": "tcp", "host": "localhost", "port": 43594, "world": 0},
    "script": {
        "file": "bots/leveler.py",
        "settings": {
            "AccountLeveler": {
                "target_level": 60,
                "market_axes": true,
                "market_axe_budget": 50000,
                "wilderness": false
            }
        }
    }
}
```

Merge those sections into an existing account configuration with its login credentials.
Start off Tutorial Island with access to a bank. The planner sources many consumables
itself; it does not generate a starting coin allowance. When training is blocked by
missing coins, it pickpockets men and women from Thieving 1 and farmers from level 10
to fund the blocked budget plus a small travel buffer, then resumes normal planning.
It uses existing food or waits for health and chooses a camp on the current side of
coastal crossings. It does not require a purchased loadout or food-shopping budget to
begin. Inaccessible producers or exhausted shop stock can still block an
objective. Progress reports give the current action, shortage, cooldown and remaining work.
Sold-out supplies cool down for 15 minutes, allowing equipment alternatives to remain
eligible across shopping trips longer than a minute.

| Setting | Default | Meaning |
|---|---|---|
| `target_level` | `60` | Every skill's target, from 2 to 70 |
| `hard_clues` | `false` | Prepare hard-clue requirements and farm Taverley hellhounds instead of stopping at the training target |
| `market_supplies` | `false` | Try optional exact-item Seers purchases on world 1; consumables use whole 1,000-unit lots |
| `market_budget` | `50000` | Maximum coins per optional supply purchase |
| `market_reserve` | `200` | Minimum retained coins; the planner also protects at least 10% of banked coins |
| `supplier_only` | `false` | On world 1, rotate self-supplied production and surplus sales; takes priority over the target and hard-clue setting |
| `supply_seers` | `false` | After reaching the target, produce eligible surplus and sell it on world 1 |
| `market_axes` | `true` | Try an optional Rune axe purchase near Seers on world 1 |
| `market_axe_budget` | `50000` | Maximum price, also limited to 10% of banked coins with a 200-coin travel reserve |
| `wilderness` | `true` | Allow eligible Wilderness camps and Edgeville monkey bars |
| `prefer_owned_melee` | `false` | Prefer usable owned melee equipment before purchasing upgrades |

Woodcutting experience uses trees through Willows; supply requests can select higher
logs, including magic logs. When a knife is owned or affordable, gathering uses
three-tick chopping and preserves a usable carrier log. Crafting consumes stocked
gems and jewellery materials before gathering more supplies. Thieving progresses
through Ardougne's men, farmers, warrior women, guards and knights; that activity
steals its own cakes from level 5. Eligible Herblore training can collect and clean
Rogues purse after reaching the relevant Jungle Potion stage.

`server.world` is an explicit nonnegative identifier. Zero means unknown; a hostname or port
does not establish a world number. The optional player-market purchase requires world 1,
a fresh quote, the expected partner and exact axe/coin quantities on both trade screens,
followed by receipt. A failed optional purchase leaves normal equipment selection available.

With Wilderness disabled the planner excludes those camps and delegates Dragon Slayer with
`gather_wilderness_planks=false`. Its own supply and activity travel avoids the Wilderness
unless an allowed destination needs it, and avoids White Wolf Mountain.
Dragon progression checks food, armour, Prayer and quest readiness. It can prepare Lost City,
Druidic Ritual and Dragon Slayer, collect Paladin chaos runes, and buy dragon weapons after
Lost City using the Zanaris bank, diamond gate and an escape route.
Dragon Slayer draws return-fare coins before boarding for Crandor, where no bank
can supply the later boat crossings.

Combat camps progress through tougher surface and dungeon targets as stats improve.
Quest, skill, food, tool and fare requirements gate each camp; Wilderness camps still
require `wilderness=true`. Dungeon trips retain and restock their travel coins and tools.
Baby blue dragons require a Dusty key and Dragonfire shield, and their bones are buried.
Combat loot includes herbs, potion secondaries and runes for later supply preparation.
Eligible melee and ranged weapons use their special attacks.

At Ranged 40, an affordable Ranging Guild session takes priority over ordinary combat.
It keeps a shopping coin reserve across the pack and bank; a failed guild activity enters
the same persistent cooldown as other failed combat routes. Ranged combat stays at the
lower two camp tiers. Lobster and shark fishing can prepare travel food before departure.

A parent tick observes XP and bank changes even while a child is waiting. Sessions end at
their skill, stock, quest or duration goal; failures retain actionable shortages, back off
preparation, and cool down failed combat routes. Death interrupts the child and replans.
Delegated quests manage their own consumed supplies; using the last plank, coin or food
does not by itself cancel the quest and force a parent bank trip.
Gnome-course training finishes its current lap before a goal, session limit or supply
shortage sends the parent to a bank, so it does not abandon the raised platforms.
Recent camps encourage rotation. This is best-effort unattended training, not a guarantee
that every account can reach 70 without intervention.

Progress is saved under `script.settings.AccountLevelerState.progress`, separate from the
bot's settings schema. It contains the objective, recent camps, attempts, death count,
remaining cooldown durations and diagnostics. Restarting restores valid planner memory;
a child generator is recreated from current bank and skill state. Stop the account before
removing that namespace to reset its remembered history.

The implementation is `scripts/bots/account_leveler/`: `planner`, `methods`, `combat`,
`priority` and `session` choose and bound work; `shopping`, `supplies`, `stock`, `offers`
and `equipment` prepare it; `dragons`, `dragon_weapons`, `runes`, `zanaris` and `travel`
handle the higher-level prerequisites. `manifests` imports only a selected child's `BOT`.
The entry is named `leveler.py` so pocketpy can distinguish it from the package.

See the [revision 289 live validation record](https://github.com/ineedbots/lc-headless/issues/35#issuecomment-7056894788)
for 600 ms provisioning and dragon scenarios, discovered failures and acceptance limits.


Training through 70 uses maple/yew fletching and firemaking, steel platebodies,
banked hard/green leather and the higher potion recipes when their inputs are
available. Banked nature runes can select high alchemy or a complete superheat
recipe using an owned eligible fire staff, affordable basic staff, or actual fire
runes. Exact IDs distinguish bow and dragonhide variants. Banked large bones
are buried before hunting more. Melee sessions can restock super attack/strength
potions by total doses, accounting for unfinished potions, and carry owned doses.
Spare rune purchases use at most a quarter of coins left after queued preparation;
the ordinary supply budget and travel reserve remain available.

Crowd detection requires two other named players within eight tiles for ten
continuous seconds on the actual training site. Banks, clues, fishing and
Wilderness dragon hunting are excluded. The site cools down for 30 minutes,
including after restart; the controller clears queued work and selects another
camp or skill. A crowded site is never selected as a fallback merely because
all sites are cooling down.

Eligible banked clues/caskets take priority over ordinary training. In hard-clue
mode, missing skills and supported quests stay under the `hard-clues` objective;
quest-point gates and quest prerequisite cycles are checked. A clue handoff waits
for stripped gear to be restored before returning to the bank. Unavailable trails
can be abandoned safely and their IDs remain suppressed for 30 minutes across
child restarts, avoiding a discard/re-loot loop. The planner can fetch a Dusty key
and replacement Dragonfire shield, prepare Death Plateau/recover and wear Climbing
boots for Troll mountains clues, and reclaim a Law talisman from Dunstan after
Troll Stronghold (or prepare Death Plateau, Agility 15 and Troll Stronghold).

Optional market purchases require world 1, one exact catalog identity, a fresh
quote from `seers market`, the expected partner and exact goods/payment on both
screens, followed by exact receipt. Whole-lot partial fills are allowed; smaller
consumable fragments are refused. Misses cool down that item for one hour and
leave normal training available. Market alchemy also caps the unit price by the
alchemy return less rune value. No player market is needed with default settings.

Supplier production uses owned supplies and rotates gathering, bank processing,
secondaries and eligible combat loot. Only banked output completes a supply lot.
Surplus sales use the verified dumper, retain normal-training resource reserves,
and sell whole 1,000-unit lots. Supplier-only rune/arrow sales retain 1,000 and
start above 2,000 banked; failed sales cool down for 15 minutes. The bot never
counts an unconfirmed trade as a completed sale.

The planners share the existing bots and catalogs. Revision 289 is the live
acceptance target. Revisions 274/225 can run available methods, but content added
after their revision, members travel on 225, unavailable banks/quests, or a
missing live catalog entry cannot be supplied by the newer plans. These modes do
not add missing older-revision content. See the [P7 audit](https://github.com/ineedbots/lc-headless/issues/166#issuecomment-7265791186)
and [prepared live scenarios](../../e2e/upstream_leveler/README.md) for evidence limits.
