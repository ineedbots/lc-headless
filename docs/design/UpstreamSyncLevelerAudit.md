# Upstream AccountLeveler audit (P7)

Selective implementation after `27e57fa331656df5a0d9b7b1cd1f4ec0c44519bb`
through `2fb49e8a2a6f40878d7d68e4567eab09fe24a640`, principally #935
(`877e9f1e`), #1013 (`0820ac54`), #1311 (`5e9e3c23`) and #1318 (`676a9a38`).
P6 is committed as `2d8a5bd`; this phase leaves the overall API/data baseline
unchanged. Shared production and clue execution remain owned by P4/P5.

| Behavior | Local disposition |
|---|---|
| Target 70 and higher recipes | Extend the setting clamp; maple/yew recipes, steel platebodies, exact-ID hard/green leather, higher herbs/secondaries and milestone transitions. Retain local balanced-melee priority and coin-funding recovery rather than replacing them with unrestricted upstream rotation. |
| Utility magic | Use actual banked fodder IDs, nature/fire quantities, eligible staffs and the existing shared fuel/recipe calculations. Optional market fodder protects reserve/staff costs and caps prices below alchemy return less rune value. |
| Prayer and melee potions | Prefer banked large bones. Count all four potion doses and unfinished stock when restocking super attack/strength; carry owned doses into melee. |
| Equipment | Helmets and affordable rune shop upgrades, owned dragon weapons, exact dragonhide armour and optional supported shortbows. Scavvo/Oziach purchases require Dragon Slayer. Dragon bots retain their current weapon-setting whitelist; generic AutoFighter can use the additional rune alternatives. |
| Rune stocks and talismans | Rank eligible altars by relative shortage, retain Cosmic exit/ferry and Nature coin gates, prepare/reclaim Law talismans. Spare rune orders preserve queued preparation budgets and spend at most one quarter of the remainder. |
| Crowd handling | Two sustained nearby players, ten-second dwell and 30-minute persistent site cooldown. Pause for banks/clues; preserve fishing/Wilderness-dragon exceptions. Filter site candidates before selecting a fallback. |
| Hard clues | Eligible banked clues/caskets, hard-camp gear/supply goals, skill/quest/quest-point preparation, supported access recovery and Wilderness policy. Troll mountain clues require worn Climbing boots in the local navigation graph, so the planner prepares/replaces and equips them as well as training Agility. Keep prerequisites under the original objective, wait for gear restoration, and persist failed-trail suppression. |
| General market buyer | Known world/partner, exact catalog ID, fresh quote, whole consumable lots, whole-lot partial fills, reserve and maximum price, exact offer/confirm/receipt. One-hour item cooldown permits local sourcing after a miss. |
| Supplier/post-target economy | Explicit settings, owned-input production/rotation and banked output checkpoints. Sell selected thousand-unit lots through the P6 verified dumper; retain resource reserves and persist failed-sale cooldowns. |
| Existing controller recovery | Keep local death recovery, funding, consumed quest supplies and Gnome-course safe lap exits. Old progress records load without the new fields; new cooldown namespaces retain bounded remaining durations. |

The live integration exposed an inherited API mismatch: `chat.say()` returns
`None`, so treating its return as a boolean abandoned a successfully sent order.
Both the old axe quote and general supply buyer now use its actual contract;
runtime fixtures return `None` too. Delayed quotes retain their exact price
until the named readiness acknowledgement arrives. Confirmation keeps the
verified offer-screen identity when that screen has no partner header; any
explicit different name or a return to the offer screen after confirmation is
rejected. Exact quantities and receipt remain mandatory. Decline cleanup awaits
the actual generator instead of dropping it.

The implementation adds bot modules, not embedded stdlib modules or C++ bindings.
Runtime outcomes cover planner decisions, dose/quantity budgets, old state,
crowding, exact trade changes/receipt, failed sales and clue restoration handoff.
The validation record distinguishes prepared live checkpoints from whole-account
progression or an entire randomly generated hard trail. Older-revision content
availability is unchanged. P8/P9 and the full-coverage timeout in #85 are separate
remaining work.

Production adapter checks instantiate the actual child schemas, including the
Adamantite/Runite input names and the optional explicit food for secondary
gathering. Potion output IDs come from the shared recipe metadata.
