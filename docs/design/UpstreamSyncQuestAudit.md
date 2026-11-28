# P3 quest review dispositions

Review boundary: `27e57fa331656df5a0d9b7b1cd1f4ec0c44519bb` (excluded) to
`2fb49e8a2a6f40878d7d68e4567eab09fe24a640` (included), sibling rs2b0t checkout.
This records selective implementation decisions. The P3 validation checkpoint
and its evidence limits are in [the plan](UpstreamSyncPlan.md#p3-completion-checkpoint)
and [live acceptance](../../e2e/VALIDATION.md#upstream-sync-p3-acceptance);
it does not claim full upstream parity.
The raw reviewed diff is reproducible with `git diff <old> <new> --
src/bot/api/ai/quests`; the working copy is retained in `build/p3-all.diff`.

| Upstream behavior | Local disposition and source anchor |
|---|---|
| Acknowledged empty bank / Ikov preparation latch | Implemented in `engine/quest_engine.py` and preparation policy; earlier P3 commit `e12a53d`. Unknown state is retained. |
| Usable strung yew/magic bows, level and stage gates | Implemented in Ikov and preparation policy in `e12a53d`; exact IDs, arrows and bridge restrictions retained. |
| Death Plateau resumed food, banked papers/boots, optional cocktails, settled bets | Implemented in `66c2fa6` and `cb8361b`; local iron-bar spawn, retries and room recovery retained. |
| Death Plateau exact pedestal/unlock and hut arrival | Implemented in `1b10d68` and `9ce12ff`; fresh unlock, exact coordinates and actual crossing required. |
| Shared continuation/choice acknowledgement | Migrated fixed fallback pairs to `after_dialogue_action` across prompts, funding and affected definitions, including Death Plateau IOU/drain. Fallback remains when an action fails or the next panel is absent. |
| Direct scene lookup after arrival | Bounded `find_scene_target` retries in applicable definitions. Transition-specific waits and local scene contracts remain where a direct target lookup is insufficient. |
| Barcrawl read retries | Completion message or scroll interrupts retries. Existing parseable-text wait and repeated server-side close recovery retained. |
| Digsite tray | Search up to six ticks from the exact northern stand; acknowledge held empty tray. Existing blocked-spawn handling retained. |
| Buy alternative | Executor counts both names, prefers stocked primary and uses alternative otherwise; checks inventory delta. Hero's Quest propagates the optional alternative. |
| Rune platelegs/plateskirt | Prefer worn, then carried, then acknowledged bank, then declared preference. Copy the quest loadout before substitution. Selection lives in lightweight `_rune_legs.py`, so importing quest gear does not construct the full armour catalog. Hero's Quest and Legends include both; declared quest kits consume the selected form. |
| Quest reach budgets | Ikov and Imp Catcher now request at most the loaded 104×104 scene (10,816 nodes), matching the bounded native API. The live Ikov failure reproduced the previous invalid 20,000-node request. |
| Hero Grip row occupancy | Live follow-up #168: clear only exact pirate guards blocking Grip's remaining column, preserving a nearby cabinet witness; bound combat, pump upkeep and stop on refusal/interruption. Existing gang handoffs remain. |
| Chronozon spider interference | Adapt south-side firing stands and live spider avoidance to native traversal; preserve local single-way follower killing and under-attack messages rather than replacing them wholesale. Antipoison requires dose reduction and poison can bypass immunity pacing. Auto-retaliate preserves original setting and remains disabled in the lair. |
| Dragon Slayer Guild master stand | Move the approach south one tile; preserve local guild/crossing fixes. |
| Garlic cupboard / wool wheel | Search a newly opened cupboard and a wheel appearing after walking within the same bounded leg. Require actual garlic/wool output. |
| Watchtower exact item counts | Existing `held_id` helpers in caves, enclave, gutanoth, potion and tribes already use exact IDs. Preserve the local shaman circuit, protected dragon hunt, guarded dialogue and recovery. |
| Watchtower / TBWT retained loadout extraction | Existing inline retention uses unnoted IDs, occupied equipment slots, quantity caps, food limits and reserved free slots. Retain implementations and runtime specs; no constructor-only shared wrapper needed. |
| Eadgar replacement item helper | Existing `parrot_in_hand` / `fake_man_in_hand` scan unknown banks, withdraw exact banked items and ask Eadgar for replacements. Retain these stronger local outcomes. |
| Tourist Trap recovery step extraction | `safe_recovery_route` already exits each sealed pocket before sourcing. Retain local ladder/deep-mine handling. |
| Snapshot helpers / quest step constructors | Existing `engine/types.py`, per-quest held/banked helpers and Record step builders express the same contracts. Do not add duplicate public constructors for import parity. |
| Journal reader/text extraction | Local readers preserve status handling, modal closure and per-VM last-good caches; ordered parsers retain quest-specific flags. Extraction is optional, so retain existing readers and full journal tests. |
| Quest record / item index lookups | Local `quest_record`, native cache-backed indexes and generated item tables already avoid repeated TypeScript database scans. Keep local revision-aware sources. |
| Nails / pickaxes / jungle herbs / tiered gear consolidation | Existing arithmetic and exact catalog constants retain thresholds and identity; inline gear selection already follows tier/slot/unwearable policy. No behavior change is required for the TypeScript helper extraction. |
| Fixed delay replaced by bounded wait at unchanged goals | Apply shared acknowledged waits where equivalent; retain local pauses protecting region/modal lifecycle. Existing timeouts and cancellation remain part of the native cooperative runtime. |

All 63 quest modules remain registered. The broad native ported suite, real-cache
quest routes, new runtime outcomes and renewed coverage are the validation gates.
Live checks use scratch accounts at 600 ms and retain prior evidence for unchanged
quest logic; failures or interrupted runs must remain explicitly recorded.

## Reviewed source inventory

The pinned diff contains 275 quest-subsystem paths. Journal, catalog,
constructor and helper extraction decisions above apply across the following
source groups; substantive behavior is identified separately in the table.

- `armour.ts`: `armour.ts`.
- `barcrawl`: `barcrawl/RunBarcrawl.ts`.
- `biohazard`: `defs/biohazard/ardougne.ts`, `defs/biohazard/areas.ts`, `defs/biohazard/index.ts`, `defs/biohazard/journal.ts`, `defs/biohazard/supplies.ts`, `defs/biohazard/varrock.ts`, `defs/biohazard/west.ts`.
- `chompybird`: `defs/chompybird/arrows.ts`, `defs/chompybird/cook.ts`, `defs/chompybird/dialogue.ts`, `defs/chompybird/hunt.ts`, `defs/chompybird/index.ts`, `defs/chompybird/journal.ts`, `defs/chompybird/supplies.ts`.
- `data`: `data/barbarianOutpost.ts`, `data/jungleHerbs.ts`, `data/quests.ts`.
- `deathplateau`: `defs/deathplateau/areas.ts`, `defs/deathplateau/harold.ts`, `defs/deathplateau/index.ts`, `defs/deathplateau/journal.ts`.
- `defs`: `defs/blackknight.ts`, `defs/clocktower.ts`, `defs/cooksassistant.ts`, `defs/demonslayer.ts`, `defs/doric.ts`, `defs/druidicritual.ts`, `defs/gertrudescat.ts`, `defs/goblindiplomacy.ts`, `defs/hazeelcult.ts`, `defs/hetty.ts`, `defs/impcatcher.ts`, `defs/index.ts`, `defs/junglepotion.ts`, `defs/lostcity.ts`, `defs/merlinscrystal.ts`, `defs/monksfriend.ts`, `defs/priestperil.ts`, `defs/restlessghost.ts`, `defs/romeojuliet.ts`, `defs/runemysteries.ts`, `defs/sheepshearer.ts`, `defs/touristtrap.ts`, `defs/tribaltotem.ts`, `defs/vampireslayer.ts`, `defs/waterfall.ts`.
- `digsite`: `defs/digsite/caves.ts`, `defs/digsite/common.ts`, `defs/digsite/exams.ts`, `defs/digsite/index.ts`, `defs/digsite/journal.ts`, `defs/digsite/supplies.ts`.
- `dragonslayer`: `defs/dragonslayer/index.ts`, `defs/dragonslayer/journal.ts`, `defs/dragonslayer/maze.ts`, `defs/dragonslayer/supplies.ts`.
- `druidspirit`: `defs/druidspirit/camp.ts`, `defs/druidspirit/grotto.ts`, `defs/druidspirit/index.ts`, `defs/druidspirit/journal.ts`, `defs/druidspirit/supplies.ts`.
- `dwarfcannon`: `defs/dwarfcannon/index.ts`, `defs/dwarfcannon/journal.ts`, `defs/dwarfcannon/repair.ts`.
- `eadgar`: `defs/eadgar/areas.ts`, `defs/eadgar/index.ts`, `defs/eadgar/journal.ts`, `defs/eadgar/parrot.ts`, `defs/eadgar/storeroom.ts`, `defs/eadgar/supplies.ts`, `defs/eadgar/trollheim.ts`.
- `elementalworkshop`: `defs/elementalworkshop/areas.ts`, `defs/elementalworkshop/index.ts`, `defs/elementalworkshop/journal.ts`, `defs/elementalworkshop/supplies.ts`, `defs/elementalworkshop/workshop.ts`.
- `engine`: `engine/QuestEngine.ts`, `engine/preparationPolicy.ts`, `engine/provisioning.ts`, `engine/questSteps.ts`, `engine/retainLoadout.ts`, `engine/snapshotItems.ts`, `engine/types.ts`.
- `ernest`: `defs/ernest/basement.ts`, `defs/ernest/index.ts`, `defs/ernest/items.ts`, `defs/ernest/journal.ts`, `defs/ernest/supplies.ts`.
- `exec`: `exec/fundCoins.ts`, `exec/garlic.ts`, `exec/legs.ts`, `exec/primitives.ts`, `exec/prompts.ts`, `exec/steps.ts`, `exec/wool.ts`.
- `familycrest`: `defs/familycrest/areas.ts`, `defs/familycrest/chronozon.ts`, `defs/familycrest/fish.ts`, `defs/familycrest/index.ts`, `defs/familycrest/journal.ts`, `defs/familycrest/mine.ts`, `defs/familycrest/supplies.ts`.
- `fightarena`: `defs/fightarena/fights.ts`, `defs/fightarena/index.ts`, `defs/fightarena/journal.ts`, `defs/fightarena/legs.ts`.
- `fishingcontest`: `defs/fishingcontest/contest.ts`, `defs/fishingcontest/index.ts`, `defs/fishingcontest/journal.ts`, `defs/fishingcontest/supplies.ts`.
- `food.ts`: `food.ts`.
- `fremenniktrials`: `defs/fremenniktrials/bard.ts`, `defs/fremenniktrials/hunter.ts`, `defs/fremenniktrials/index.ts`, `defs/fremenniktrials/journal.ts`, `defs/fremenniktrials/merchant.ts`, `defs/fremenniktrials/navigator.ts`, `defs/fremenniktrials/reveller.ts`, `defs/fremenniktrials/seer.ts`, `defs/fremenniktrials/supplies.ts`, `defs/fremenniktrials/warrior.ts`.
- `gear.ts`: `gear.ts`.
- `grandtree`: `defs/grandtree/fight.ts`, `defs/grandtree/index.ts`, `defs/grandtree/journal.ts`, `defs/grandtree/legs.ts`.
- `heroquest`: `defs/heroquest/blackarm.ts`, `defs/heroquest/eel.ts`, `defs/heroquest/feather.ts`, `defs/heroquest/index.ts`, `defs/heroquest/journal.ts`, `defs/heroquest/phoenix.ts`, `defs/heroquest/shops.ts`, `defs/heroquest/state.ts`.
- `holygrail`: `defs/holygrail/armour.ts`, `defs/holygrail/index.ts`, `defs/holygrail/journal.ts`, `defs/holygrail/legs.ts`.
- `horror`: `defs/horror/areas.ts`, `defs/horror/dungeon.ts`, `defs/horror/fight.ts`, `defs/horror/index.ts`, `defs/horror/journal.ts`, `defs/horror/lighthouse.ts`, `defs/horror/supplies.ts`.
- `ikov`: `defs/ikov/areas.ts`, `defs/ikov/dungeon.ts`, `defs/ikov/fight.ts`, `defs/ikov/index.ts`, `defs/ikov/journal.ts`, `defs/ikov/supplies.ts`, `defs/ikov/temple.ts`.
- `journalReader.ts`: `journalReader.ts`.
- `journalText.ts`: `journalText.ts`.
- `knightssword`: `defs/knightssword/index.ts`, `defs/knightssword/journal.ts`, `defs/knightssword/portrait.ts`, `defs/knightssword/supplies.ts`.
- `legends`: `defs/legends/areas.ts`, `defs/legends/gather.ts`, `defs/legends/index.ts`, `defs/legends/journal.ts`, `defs/legends/jungle.ts`, `defs/legends/scene.ts`, `defs/legends/shaman.ts`, `defs/legends/supplies.ts`, `defs/legends/viyeldi.ts`.
- `mortton`: `defs/mortton/index.ts`, `defs/mortton/journal.ts`, `defs/mortton/shades.ts`, `defs/mortton/supplies.ts`, `defs/mortton/town.ts`.
- `murder`: `defs/murder/index.ts`, `defs/murder/journal.ts`, `defs/murder/poison.ts`, `defs/murder/state.ts`.
- `nails.ts`: `nails.ts`.
- `observatory`: `defs/observatory/areas.ts`, `defs/observatory/dungeon.ts`, `defs/observatory/index.ts`, `defs/observatory/journal.ts`, `defs/observatory/supplies.ts`.
- `piratestreasure`: `defs/piratestreasure/crate.ts`, `defs/piratestreasure/index.ts`, `defs/piratestreasure/journal.ts`, `defs/piratestreasure/karamja.ts`, `defs/piratestreasure/supplies.ts`, `defs/piratestreasure/treasure.ts`.
- `plaguecity`: `defs/plaguecity/areas.ts`, `defs/plaguecity/east.ts`, `defs/plaguecity/index.ts`, `defs/plaguecity/journal.ts`, `defs/plaguecity/supplies.ts`, `defs/plaguecity/travel.ts`, `defs/plaguecity/west.ts`.
- `princeali`: `defs/princeali/disguise.ts`, `defs/princeali/index.ts`, `defs/princeali/jailbreak.ts`, `defs/princeali/key.ts`, `defs/princeali/supplies.ts`.
- `regicide`: `defs/regicide/areas.ts`, `defs/regicide/bomb.ts`, `defs/regicide/finish.ts`, `defs/regicide/index.ts`, `defs/regicide/isafdar.ts`, `defs/regicide/journal.ts`, `defs/regicide/pack.ts`, `defs/regicide/pass.ts`, `defs/regicide/pockets.ts`, `defs/regicide/supplies.ts`.
- `scorpcatcher`: `defs/scorpcatcher/dungeon.ts`, `defs/scorpcatcher/index.ts`, `defs/scorpcatcher/journal.ts`, `defs/scorpcatcher/legs.ts`.
- `seaslug`: `defs/seaslug/index.ts`, `defs/seaslug/journal.ts`.
- `sheepherder`: `defs/sheepherder/herd.ts`, `defs/sheepherder/index.ts`, `defs/sheepherder/journal.ts`, `defs/sheepherder/pen.ts`.
- `shieldofarrav`: `defs/shieldofarrav/blackarm.ts`, `defs/shieldofarrav/certs.ts`, `defs/shieldofarrav/index.ts`, `defs/shieldofarrav/journal.ts`, `defs/shieldofarrav/phoenix.ts`.
- `shilo`: `defs/shilo/ahzarhoon.ts`, `defs/shilo/gear.ts`, `defs/shilo/index.ts`, `defs/shilo/journal.ts`, `defs/shilo/rashtomb.ts`, `defs/shilo/scene.ts`, `defs/shilo/supplies.ts`.
- `tbwt`: `defs/tbwt/areas.ts`, `defs/tbwt/crafting.ts`, `defs/tbwt/index.ts`, `defs/tbwt/journal.ts`, `defs/tbwt/loadout.ts`, `defs/tbwt/supplies.ts`, `defs/tbwt/talk.ts`.
- `tieredGear.ts`: `tieredGear.ts`.
- `treegnome`: `defs/treegnome/areas.ts`, `defs/treegnome/combat.ts`, `defs/treegnome/index.ts`, `defs/treegnome/journal.ts`, `defs/treegnome/stronghold.ts`, `defs/treegnome/supplies.ts`.
- `trollstronghold`: `defs/trollstronghold/combat.ts`, `defs/trollstronghold/index.ts`, `defs/trollstronghold/journal.ts`.
- `upass`: `defs/upass/area2.ts`, `defs/upass/areas.ts`, `defs/upass/bridge.ts`, `defs/upass/cavern.ts`, `defs/upass/doll.ts`, `defs/upass/index.ts`, `defs/upass/journal.ts`, `defs/upass/stall.ts`, `defs/upass/supplies.ts`.
- `watchtower`: `defs/watchtower/caves.ts`, `defs/watchtower/enclave.ts`, `defs/watchtower/gutanoth.ts`, `defs/watchtower/index.ts`, `defs/watchtower/journal.ts`, `defs/watchtower/loadout.ts`, `defs/watchtower/potion.ts`, `defs/watchtower/scene.ts`, `defs/watchtower/supplies.ts`, `defs/watchtower/tower.ts`, `defs/watchtower/tribes.ts`.
- `witchshouse`: `defs/witchshouse/garden.ts`, `defs/witchshouse/house.ts`, `defs/witchshouse/index.ts`, `defs/witchshouse/journal.ts`.
