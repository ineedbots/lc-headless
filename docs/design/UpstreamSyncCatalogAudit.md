# Upstream P9 export and catalog audit

Reviewed range: `27e57fa331656df5a0d9b7b1cd1f4ec0c44519bb` (excluded) through
`2fb49e8a2a6f40878d7d68e4567eab09fe24a640` (included), 213 commits.
Tracked in [#166](https://github.com/ineedbots/lc-headless/issues/166).

This closes the selected implementation review, not aggregate coverage acceptance.
Per the user's scope, #85 is untouched and remains pending; #167 is separate.
The implemented API and navigation baseline remains `27e57fa3`. The reviewed
endpoint is `2fb49e8a`. No full upstream parity, merge or release is claimed.

## Original 205 findings

Reproduced the original audit with the pre-sync local source at
`df075172d27045af50f531fd4901f1bdeb1d0d2a` and the pinned upstream checkout.
The original tool counted **4 public members + 131 module exports + 70 bot import
groups = 205**, rather than 205 unique missing APIs. The P8 source reports
1 public member + 108 module exports + 69 bot groups = 178. P9's final audit
reports zero, including the added explicit bot presence gate.

Each of the original 135 public/module findings has a disposition below.
Replacement rows are exact module/export pairs with checked local anchors in
[replacements.json](../../tools/port/replacements.json). They identify local
consumer behavior/data, not new callable Python aliases for TypeScript wrappers.
The name audit can match unrelated tokens and is not behavioral proof; phase
outcome tests and the audits below remain the acceptance evidence.

| Upstream module | Export/member | Disposition | Local owner or exclusion |
|---|---|---|---|
| `index.d.ts` | `Bank.depositXById` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/bank.py](../../src/Script/Stdlib/rs2004/bank.py) |
| `index.d.ts` | `Reachability.routeProbe` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/navigation.py](../../src/Script/Stdlib/rs2004/navigation.py) |
| `index.d.ts` | `AbstractBot.stallDetails` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/bot.py](../../src/Script/Stdlib/rs2004/bot.py) |
| `index.d.ts` | `SettingsStore.isUrlOverride` | Excluded: browser-only surface | [tools/port/coverage.py](../../tools/port/coverage.py) |
| `api/acquisition/flaxPocket.ts` | `POCKET_CAP` | Adapted: exact replacement | [scripts/bots/flax_picker.py](../../scripts/bots/flax_picker.py) |
| `api/acquisition/flaxPocket.ts` | `CARVE_DROP` | Adapted: exact replacement | [scripts/bots/flax_picker.py](../../scripts/bots/flax_picker.py) |
| `api/acquisition/flaxPocket.ts` | `flaxAt` | Adapted: exact replacement | [scripts/bots/flax_picker.py](../../scripts/bots/flax_picker.py) |
| `api/acquisition/flaxPocket.ts` | `findFlaxBoundary` | Adapted: exact replacement | [scripts/bots/flax_picker.py](../../scripts/bots/flax_picker.py) |
| `api/acquisition/flaxPocket.ts` | `flaxBlocksExit` | Adapted: exact replacement | [scripts/bots/flax_picker.py](../../scripts/bots/flax_picker.py) |
| `api/acquisition/flaxPocket.ts` | `carveFlaxPocket` | Adapted: exact replacement | [scripts/bots/flax_picker.py](../../scripts/bots/flax_picker.py) |
| `api/ai/clues/requirements.ts` | `clueRequirements` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/clues/requirements.py](../../src/Script/Stdlib/rs2004/clues/requirements.py) |
| `api/ai/clues/requirements.ts` | `missingClueRequirements` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/clues/requirements.py](../../src/Script/Stdlib/rs2004/clues/requirements.py) |
| `api/ai/quests/armour.ts` | `questRuneLegs` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/quests/_rune_legs.py](../../src/Script/Stdlib/rs2004/quests/_rune_legs.py) |
| `api/ai/quests/data/barbarianOutpost.ts` | `barbarianOutpostPlankSpawns` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/defs/observatory/areas.py](../../src/Script/Stdlib/rs2004/quests/defs/observatory/areas.py) |
| `api/ai/quests/defs/ikov/areas.ts` | `IKOV_BOWS` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/quests/defs/ikov/areas.py](../../src/Script/Stdlib/rs2004/quests/defs/ikov/areas.py) |
| `api/ai/quests/engine/provisioning.ts` | `planItemFromBank` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/provisioning.py](../../src/Script/Stdlib/rs2004/quests/engine/provisioning.py) |
| `api/ai/quests/engine/questSteps.ts` | `customStep` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/engine/questSteps.ts` | `waitStep` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/engine/questSteps.ts` | `waitForJournal` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/engine/questSteps.ts` | `journalStep` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/engine/questSteps.ts` | `decideJournalStage` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/engine/retainLoadout.ts` | `unnotedCounts` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/defs/tbwt/loadout.py](../../src/Script/Stdlib/rs2004/quests/defs/tbwt/loadout.py) |
| `api/ai/quests/engine/retainLoadout.ts` | `retainGearAndFood` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/defs/tbwt/loadout.py](../../src/Script/Stdlib/rs2004/quests/defs/tbwt/loadout.py) |
| `api/ai/quests/engine/snapshotItems.ts` | `cachedBankId` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/engine/snapshotItems.ts` | `inventoryAndBankCount` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/engine/snapshotItems.ts` | `hasName` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/engine/snapshotItems.ts` | `wornName` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/engine/snapshotItems.ts` | `bankedItem` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/engine/snapshotItems.ts` | `wornItem` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/engine/snapshotItems.ts` | `heldOrBankedItem` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/engine/snapshotItems.ts` | `heldOrWornItem` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/engine/snapshotItems.ts` | `countHeldItems` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/exec/primitives.ts` | `afterDialogueAction` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/quests/exec/primitives.py](../../src/Script/Stdlib/rs2004/quests/exec/primitives.py) |
| `api/ai/quests/food.ts` | `questFoodNames` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/defs/tbwt/loadout.py](../../src/Script/Stdlib/rs2004/quests/defs/tbwt/loadout.py) |
| `api/ai/quests/gear.ts` | `questWornGear` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/quests/gear.py](../../src/Script/Stdlib/rs2004/quests/gear.py) |
| `api/ai/quests/journalReader.ts` | `questProgressAt` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/engine/types.py](../../src/Script/Stdlib/rs2004/quests/engine/types.py) |
| `api/ai/quests/journalReader.ts` | `readQuestJournal` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/defs/fremenniktrials/journal.py](../../src/Script/Stdlib/rs2004/quests/defs/fremenniktrials/journal.py) |
| `api/ai/quests/journalText.ts` | `matchJournal` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/defs/fremenniktrials/journal.py](../../src/Script/Stdlib/rs2004/quests/defs/fremenniktrials/journal.py) |
| `api/ai/quests/nails.ts` | `steelBarsForNails` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/defs/dragonslayer/__init__.py](../../src/Script/Stdlib/rs2004/quests/defs/dragonslayer/__init__.py) |
| `api/ai/quests/tieredGear.ts` | `selectTieredGear` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/defs/ikov/gear.py](../../src/Script/Stdlib/rs2004/quests/defs/ikov/gear.py) |
| `api/bank/BankTeleport.ts` | `BANK_TELEPORT_OPTIONS` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/bank_teleport.py](../../src/Script/Stdlib/rs2004/bank_teleport.py) |
| `api/bank/BankTeleport.ts` | `bankTeleportSpec` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/bank_teleport.py](../../src/Script/Stdlib/rs2004/bank_teleport.py) |
| `api/bank/BankTeleport.ts` | `bankTeleportSupplies` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/bank_teleport.py](../../src/Script/Stdlib/rs2004/bank_teleport.py) |
| `api/bank/BankTeleport.ts` | `BankTeleport` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/bank_teleport.py](../../src/Script/Stdlib/rs2004/bank_teleport.py) |
| `api/bank/Banking.ts` | `openNearestBank` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/bank.py](../../src/Script/Stdlib/rs2004/bank.py) |
| `api/bank/bankOps.ts` | `withdrawXOpIndex` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/bank.py](../../src/Script/Stdlib/rs2004/bank.py) |
| `api/bank/bankRules.ts` | `configuredLootNames` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/bank.py](../../src/Script/Stdlib/rs2004/bank.py) |
| `api/bank/bankSortRules.ts` | `matchedCategory` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/banksort.py](../../src/Script/Stdlib/rs2004/banksort.py) |
| `api/bot/AgilityCourseBot.ts` | `AgilityCourseBot` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/agility_course.py](../../src/Script/Stdlib/rs2004/agility_course.py) |
| `api/combat/CombatStyle.ts` | `minimumMeleeStyle` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/tabs.py](../../src/Script/Stdlib/rs2004/tabs.py) |
| `api/combat/dragonStyle.ts` | `dragonMeleeStyle` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/tabs.py](../../src/Script/Stdlib/rs2004/tabs.py) |
| `api/combat/eating.ts` | `shouldEatNow` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/combat_tasks.py](../../src/Script/Stdlib/rs2004/combat_tasks.py) |
| `api/combat/eating.ts` | `eatSelectedFood` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/combat_tasks.py](../../src/Script/Stdlib/rs2004/combat_tasks.py) |
| `api/combat/hunting/HuntingBot.ts` | `HuntingBot` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/hunting/combat.py](../../src/Script/Stdlib/rs2004/hunting/combat.py) |
| `api/crafting/rideSpinningWheel.ts` | `rideSpinningWheel` | Adapted: exact replacement | [scripts/bots/flax_spinner.py](../../scripts/bots/flax_spinner.py) |
| `api/firemaking/LightFire.ts` | `waitForFireSpace` | Adapted: exact replacement | [scripts/bots/firemaker.py](../../scripts/bots/firemaker.py) |
| `api/game/Game.ts` | `waitForPlayerTile` | Adapted: exact replacement | [scripts/bots/aio_quester.py](../../scripts/bots/aio_quester.py) |
| `api/magic/BankMagicBot.ts` | `BankMagicBot` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/bank_magic.py](../../src/Script/Stdlib/rs2004/bank_magic.py) |
| `api/magic/alchemy.ts` | `HIGH_ALCH_RATE` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `LOW_ALCH_RATE` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `HIGH_ALCH_LEVEL` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `HIGH_ALCH_FIRES` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `LOW_ALCH_FIRES` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `LOW_ALCH_LEVEL` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `HIGH_ALCH_SPELL` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `LOW_ALCH_SPELL` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `SPELL_HIGH` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `SPELL_LOW` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `resolveAlchSpell` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `alchValueOf` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `ALCH_FODDER_OBJS` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `CUSTOM_ALCH_KEY` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `ALCH_ITEMS` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `customAlchItem` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `DEFAULT_ALCH_ITEMS` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `alchItem` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `selectedAlchItems` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/alchemy.ts` | `nextAlchTarget` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/fireStaves.ts` | `NATURE_RUNE` | Adapted: exact replacement | [scripts/bots/alcher.py](../../scripts/bots/alcher.py) |
| `api/magic/fireStaves.ts` | `pickFireStaff` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/bank_magic.py](../../src/Script/Stdlib/rs2004/bank_magic.py) |
| `api/magic/superheat.ts` | `MAGIC_REQUIRED` | Adapted: exact replacement | [scripts/bots/superheater.py](../../scripts/bots/superheater.py) |
| `api/magic/superheat.ts` | `SUPERHEAT_FIRES` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/bank_magic.py](../../src/Script/Stdlib/rs2004/bank_magic.py) |
| `api/magic/superheat.ts` | `SUPERHEAT_SLOTS` | Adapted: exact replacement | [scripts/bots/superheater.py](../../scripts/bots/superheater.py) |
| `api/magic/superheat.ts` | `barsPerTrip` | Adapted: exact replacement | [scripts/bots/superheater.py](../../scripts/bots/superheater.py) |
| `api/magic/superheat.ts` | `superheatBatchSize` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/bank_magic.py](../../src/Script/Stdlib/rs2004/bank_magic.py) |
| `api/map/regions.ts` | `inWestArdougne` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/defs/biohazard/areas.py](../../src/Script/Stdlib/rs2004/quests/defs/biohazard/areas.py) |
| `api/market/catalog.ts` | `normalizeItemName` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/market/catalog.py](../../src/Script/Stdlib/rs2004/market/catalog.py) |
| `api/market/prices.ts` | `tradeRow` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/market/price_book.py](../../src/Script/Stdlib/rs2004/market/price_book.py) |
| `api/market/saleIntent.ts` | `saleQuantity` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/market/appraise.py](../../src/Script/Stdlib/rs2004/market/appraise.py) |
| `api/market/sets.ts` | `setVariants` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/market/appraise.py](../../src/Script/Stdlib/rs2004/market/appraise.py) |
| `api/namedEntries.ts` | `parseNamedEntries` | Excluded: browser-only surface | [tools/port/coverage.py](../../tools/port/coverage.py) |
| `api/namedEntries.ts` | `upsertNamedEntry` | Excluded: browser-only surface | [tools/port/coverage.py](../../tools/port/coverage.py) |
| `api/namedEntries.ts` | `firstFreeName` | Excluded: browser-only surface | [tools/port/coverage.py](../../tools/port/coverage.py) |
| `api/shop/Shop.ts` | `buyWithRestockWait` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/trade.py](../../src/Script/Stdlib/rs2004/trade.py) |
| `api/tasks/ArmAutocast.ts` | `ArmAutocast` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/combat_tasks.py](../../src/Script/Stdlib/rs2004/combat_tasks.py) |
| `api/walking/Reach.ts` | `findSceneTarget` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/reach.py](../../src/Script/Stdlib/rs2004/reach.py) |
| `event/webwalk/NavWorkerClient.ts` | `NavWorkerClient` | Excluded: browser-only surface | [tools/port/coverage.py](../../tools/port/coverage.py) |
| `event/webwalk/NavWorkerClient.ts` | `installNavWorkerPool` | Excluded: browser-only surface | [tools/port/coverage.py](../../tools/port/coverage.py) |
| `event/webwalk/decodeCollisionPack.ts` | `decodeCollisionPack` | Excluded: browser-only surface | [tools/port/coverage.py](../../tools/port/coverage.py) |
| `event/webwalk/geometry/localReach.ts` | `localReachProbe` | Adapted: exact replacement | [src/Game/Map/PathFinder.cpp](../../src/Game/Map/PathFinder.cpp) |
| `data/bankStandCoordinates.ts` | `BANK_STAND_COORDINATES` | Adapted: exact replacement | [data/nav/banks.json](../../data/nav/banks.json) |
| `data/bows.ts` | `BOW_TIERS` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/catalogs/_production.py](../../src/Script/Stdlib/rs2004/catalogs/_production.py) |
| `data/cookSurfaceSearch.ts` | `findCookSurface` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/catalogs/tables.py](../../src/Script/Stdlib/rs2004/catalogs/tables.py) |
| `data/dragonhide.ts` | `DRAGONHIDE_SLOTS` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/catalogs/_production.py](../../src/Script/Stdlib/rs2004/catalogs/_production.py) |
| `data/dragonhide.ts` | `DRAGONHIDE_TIERS` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/catalogs/_production.py](../../src/Script/Stdlib/rs2004/catalogs/_production.py) |
| `data/eligibleItems.ts` | `eligibleItems` | Adapted: exact replacement | [scripts/bots/gem_cutter.py](../../scripts/bots/gem_cutter.py) |
| `data/fishingMethods.ts` | `FISH_RECIPES` | Adapted: exact replacement | [scripts/bots/account_leveler/catalog.py](../../scripts/bots/account_leveler/catalog.py) |
| `data/gatheringLocations.ts` | `normalizeGatherRadius` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/catalogs/gathering.py](../../src/Script/Stdlib/rs2004/catalogs/gathering.py) |
| `data/gems.ts` | `gemById` | Adapted: exact replacement | [scripts/bots/gem_cutter.py](../../scripts/bots/gem_cutter.py) |
| `data/gems.ts` | `gemByUncutId` | Adapted: exact replacement | [scripts/bots/gem_cutter.py](../../scripts/bots/gem_cutter.py) |
| `data/gems.ts` | `gemByCutId` | Adapted: exact replacement | [scripts/bots/gem_cutter.py](../../scripts/bots/gem_cutter.py) |
| `data/herbloreSecondarySources.ts` | `DRAGONFIRE_SHIELD` | Adapted: exact replacement | [scripts/bots/herblore_secondaries.py](../../scripts/bots/herblore_secondaries.py) |
| `data/herbloreSecondarySources.ts` | `SECONDARY_SOURCES` | Adapted: exact replacement | [scripts/bots/herblore_secondaries.py](../../scripts/bots/herblore_secondaries.py) |
| `data/herbloreSecondarySources.ts` | `secondarySourceByName` | Adapted: exact replacement | [scripts/bots/herblore_secondaries.py](../../scripts/bots/herblore_secondaries.py) |
| `data/herbloreSecondarySources.ts` | `secondarySourceById` | Adapted: exact replacement | [scripts/bots/herblore_secondaries.py](../../scripts/bots/herblore_secondaries.py) |
| `data/herbs.ts` | `POTION_HERBS` | Adapted: exact replacement | [scripts/bots/potion_maker.py](../../scripts/bots/potion_maker.py) |
| `data/herbs.ts` | `potionHerbByName` | Adapted: exact replacement | [scripts/bots/potion_maker.py](../../scripts/bots/potion_maker.py) |
| `data/itemIndex.ts` | `ITEMS_BY_ID` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/catalogs/tables.py](../../src/Script/Stdlib/rs2004/catalogs/tables.py) |
| `data/itemIndex.ts` | `ITEMS_BY_OBJ` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/catalogs/tables.py](../../src/Script/Stdlib/rs2004/catalogs/tables.py) |
| `data/itemIndex.ts` | `ITEMS_BY_NAME` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/catalogs/tables.py](../../src/Script/Stdlib/rs2004/catalogs/tables.py) |
| `data/miningRocks.ts` | `CLAY_ROCK_IDS` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/catalogs/mining.py](../../src/Script/Stdlib/rs2004/catalogs/mining.py) |
| `data/miningRocks.ts` | `IRON_ROCK_IDS` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/catalogs/mining.py](../../src/Script/Stdlib/rs2004/catalogs/mining.py) |
| `data/miningRocks.ts` | `COAL_ROCK_IDS` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/catalogs/mining.py](../../src/Script/Stdlib/rs2004/catalogs/mining.py) |
| `data/pickaxes.ts` | `createPickaxes` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/catalogs/tools.py](../../src/Script/Stdlib/rs2004/catalogs/tools.py) |
| `data/potionIngredientByName.ts` | `potionIngredientByName` | Adapted: exact replacement | [scripts/bots/potion_maker.py](../../scripts/bots/potion_maker.py) |
| `data/potionSecondaries.ts` | `POTION_SECONDARIES` | Adapted: exact replacement | [scripts/bots/potion_maker.py](../../scripts/bots/potion_maker.py) |
| `data/potionSecondaries.ts` | `potionSecondaryByName` | Adapted: exact replacement | [scripts/bots/potion_maker.py](../../scripts/bots/potion_maker.py) |
| `data/restockQuantity.ts` | `restockQuantity` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/catalogs/tools.py](../../src/Script/Stdlib/rs2004/catalogs/tools.py) |
| `data/runeLegs.ts` | `RUNE_LEGS` | Implemented in P1–P8 | [src/Script/Stdlib/rs2004/quests/_rune_legs.py](../../src/Script/Stdlib/rs2004/quests/_rune_legs.py) |
| `data/runeLegs.ts` | `selectRuneLegs` | Adapted: exact replacement | [src/Script/Stdlib/rs2004/quests/_rune_legs.py](../../src/Script/Stdlib/rs2004/quests/_rune_legs.py) |
| `data/smelting.ts` | `oresPerBar` | Adapted: exact replacement | [scripts/bots/superheater.py](../../scripts/bots/superheater.py) |
| `data/smelting.ts` | `oreQuantities` | Adapted: exact replacement | [scripts/bots/superheater.py](../../scripts/bots/superheater.py) |
| `data/smelting.ts` | `primaryOre` | Adapted: exact replacement | [scripts/bots/superheater.py](../../scripts/bots/superheater.py) |
| `data/smelting.ts` | `barsSmeltable` | Adapted: exact replacement | [scripts/bots/superheater.py](../../scripts/bots/superheater.py) |
| `data/tannedLeather.ts` | `TANNED_LEATHER_IDS` | Adapted: exact replacement | [scripts/bots/leather_crafter.py](../../scripts/bots/leather_crafter.py) |

## Original bot import groups

All 70 original import groups now resolve through the individually reviewed
exports above or the earlier phase implementations. Each group below retains its
original dependency list, so a repeated `waitForPlayerTile` finding is visible.
The separate [bot manifest](../../tools/port/bots.json) accounts for **all 75**
upstream bot directories, including ShadesOfMortton, through **78** local entry
files. AgilityBot uses GnomeCourse; GatheringBot uses Miner, Woodcutter, Fisher
and CowKiller. Existing local names remain supported.

`coverage.py --all` and `--bots` reject new/missing upstream directories and
missing/invalid BOT registrations, and follow explicit BOT re-exports. This is a
structural check; the embedded runtime suite checks imports and outcomes. It
does not replace live acceptance or guarantee every setting on every revision.

| Original bot finding | Original missing imports (now resolved) | Local entrypoint |
|---|---|---|
| AIOQuester | `api/game/Game:waitForPlayerTile` | [aio_quester.py](../../scripts/bots/aio_quester.py) |
| AIOTeleport | `api/game/Game:waitForPlayerTile` | [aio_teleport.py](../../scripts/bots/aio_teleport.py) |
| AccountLeveler | `api/ai/clues/requirements:clueRequirements`, `api/ai/clues/requirements:missingClueRequirements`, `api/bank/BankTeleport:BankTeleport`, `api/bank/BankTeleport:bankTeleportSpec`, `api/bank/BankTeleport:bankTeleportSupplies`, `api/combat/dragonStyle:dragonMeleeStyle`, `api/magic/alchemy:ALCH_ITEMS`, `api/magic/alchemy:CUSTOM_ALCH_KEY`, `api/magic/alchemy:DEFAULT_ALCH_ITEMS`, `api/magic/alchemy:HIGH_ALCH_FIRES`, `api/magic/alchemy:HIGH_ALCH_LEVEL`, `api/magic/alchemy:customAlchItem`, `api/magic/fireStaves:NATURE_RUNE`, `api/magic/fireStaves:pickFireStaff`, `api/magic/superheat:MAGIC_REQUIRED`, `api/magic/superheat:SUPERHEAT_FIRES`, `api/magic/superheat:superheatBatchSize`, `data/bows:BOW_TIERS`, `data/dragonhide:DRAGONHIDE_SLOTS`, `data/dragonhide:DRAGONHIDE_TIERS`, `data/fishingMethods:FISH_RECIPES`, `data/herbloreSecondarySources:DRAGONFIRE_SHIELD`, `data/herbloreSecondarySources:SECONDARY_SOURCES`, `data/herbloreSecondarySources:secondarySourceByName`, `data/herbs:potionHerbByName`, `data/potionSecondaries:POTION_SECONDARIES`, `data/runeLegs:selectRuneLegs`, `data/smelting:oreQuantities` | [leveler.py](../../scripts/bots/leveler.py) |
| AgilityBot | `api/bot/AgilityCourseBot:AgilityCourseBot`, `api/game/Game:waitForPlayerTile` | [gnome_course.py](../../scripts/bots/gnome_course.py) |
| Alcher | `api/game/Game:waitForPlayerTile`, `api/magic/BankMagicBot:BankMagicBot`, `api/magic/alchemy:ALCH_ITEMS`, `api/magic/alchemy:CUSTOM_ALCH_KEY`, `api/magic/alchemy:HIGH_ALCH_SPELL`, `api/magic/alchemy:LOW_ALCH_SPELL`, `api/magic/alchemy:SPELL_HIGH`, `api/magic/alchemy:SPELL_LOW`, `api/magic/fireStaves:NATURE_RUNE` | [alcher.py](../../scripts/bots/alcher.py) |
| ArdyCakes | `api/game/Game:waitForPlayerTile` | [ardy_cakes.py](../../scripts/bots/ardy_cakes.py) |
| ArdyFighter | `api/bank/bankRules:configuredLootNames`, `api/game/Game:waitForPlayerTile` | [ardy_fighter.py](../../scripts/bots/ardy_fighter.py) |
| ArdyThiever | `api/game/Game:waitForPlayerTile` | [ardy_thiever.py](../../scripts/bots/ardy_thiever.py) |
| ArravSupplier | `api/game/Game:waitForPlayerTile` | [arrav_supplier.py](../../scripts/bots/arrav_supplier.py) |
| AutoFighter | `api/ai/clues/requirements:clueRequirements`, `api/ai/clues/requirements:missingClueRequirements`, `api/bank/BankTeleport:BANK_TELEPORT_OPTIONS`, `api/bank/BankTeleport:BankTeleport`, `api/bank/BankTeleport:bankTeleportSupplies`, `api/bank/bankRules:configuredLootNames`, `api/combat/dragonStyle:dragonMeleeStyle`, `api/game/Game:waitForPlayerTile`, `api/tasks/ArmAutocast:ArmAutocast` | [auto_fighter.py](../../scripts/bots/auto_fighter.py) |
| BankFletcher | `api/game/Game:waitForPlayerTile` | [bank_fletcher.py](../../scripts/bots/bank_fletcher.py) |
| BankSorter | `api/game/Game:waitForPlayerTile` | [bank_sorter.py](../../scripts/bots/bank_sorter.py) |
| Barcrawl | `api/game/Game:waitForPlayerTile` | [barcrawl.py](../../scripts/bots/barcrawl.py) |
| BrimhavenAgility | `api/game/Game:waitForPlayerTile`, `api/walking/Reach:findSceneTarget` | [brimhaven_agility.py](../../scripts/bots/brimhaven_agility.py) |
| BrimhavenMossGiants | `api/bank/bankRules:configuredLootNames`, `api/game/Game:waitForPlayerTile`, `api/tasks/ArmAutocast:ArmAutocast` | [brimhaven_moss_giants.py](../../scripts/bots/brimhaven_moss_giants.py) |
| ChaosDruidKiller | `api/game/Game:waitForPlayerTile`, `api/walking/Reach:findSceneTarget` | [chaos_druid_killer.py](../../scripts/bots/chaos_druid_killer.py) |
| ChickenKiller | `api/game/Game:waitForPlayerTile`, `api/tasks/ArmAutocast:ArmAutocast` | [chicken_killer.py](../../scripts/bots/chicken_killer.py) |
| ClimbingBoots | `api/game/Game:waitForPlayerTile` | [climbing_boots.py](../../scripts/bots/climbing_boots.py) |
| ClueSolver | `api/ai/clues/requirements:clueRequirements`, `api/game/Game:waitForPlayerTile` | [clue_solver.py](../../scripts/bots/clue_solver.py) |
| CoalTrucks | `api/game/Game:waitForPlayerTile`, `data/miningRocks:COAL_ROCK_IDS` | [coal_trucks.py](../../scripts/bots/coal_trucks.py) |
| CookBot | `api/firemaking/LightFire:waitForFireSpace`, `api/game/Game:waitForPlayerTile` | [cook_bot.py](../../scripts/bots/cook_bot.py) |
| DartFletcher | `api/game/Game:waitForPlayerTile` | [dart_fletcher.py](../../scripts/bots/dart_fletcher.py) |
| DoorOpener | `api/game/Game:waitForPlayerTile` | [door_opener.py](../../scripts/bots/door_opener.py) |
| DragonfireShield | `api/game/Game:waitForPlayerTile` | [dragonfire_shield.py](../../scripts/bots/dragonfire_shield.py) |
| EdgevilleMonkeyBars | `api/game/Game:waitForPlayerTile` | [edgeville_monkey_bars.py](../../scripts/bots/edgeville_monkey_bars.py) |
| EssMiner | `api/game/Game:waitForPlayerTile` | [ess_miner.py](../../scripts/bots/ess_miner.py) |
| FireGiant | `api/bank/bankRules:configuredLootNames`, `api/combat/eating:eatSelectedFood`, `api/combat/eating:shouldEatNow`, `api/game/Game:waitForPlayerTile`, `api/tasks/ArmAutocast:ArmAutocast`, `api/walking/Reach:findSceneTarget` | [fire_giant.py](../../scripts/bots/fire_giant.py) |
| Firemaker | `api/firemaking/LightFire:waitForFireSpace`, `api/game/Game:waitForPlayerTile` | [firemaker.py](../../scripts/bots/firemaker.py) |
| FlaxAIO | `api/acquisition/flaxPocket:carveFlaxPocket`, `api/acquisition/flaxPocket:flaxAt`, `api/acquisition/flaxPocket:flaxBlocksExit`, `api/crafting/rideSpinningWheel:rideSpinningWheel`, `api/game/Game:waitForPlayerTile` | [flax_aio.py](../../scripts/bots/flax_aio.py) |
| FlaxPicker | `api/acquisition/flaxPocket:CARVE_DROP`, `api/acquisition/flaxPocket:carveFlaxPocket`, `api/acquisition/flaxPocket:flaxAt`, `api/acquisition/flaxPocket:flaxBlocksExit`, `api/game/Game:waitForPlayerTile` | [flax_picker.py](../../scripts/bots/flax_picker.py) |
| FlaxRunner | `api/acquisition/flaxPocket:CARVE_DROP`, `api/acquisition/flaxPocket:carveFlaxPocket`, `api/acquisition/flaxPocket:flaxAt`, `api/acquisition/flaxPocket:flaxBlocksExit`, `api/game/Game:waitForPlayerTile` | [flax_runner.py](../../scripts/bots/flax_runner.py) |
| FlaxSpinner | `api/crafting/rideSpinningWheel:rideSpinningWheel`, `api/game/Game:waitForPlayerTile` | [flax_spinner.py](../../scripts/bots/flax_spinner.py) |
| FlourCollector | `api/game/Game:waitForPlayerTile` | [flour_collector.py](../../scripts/bots/flour_collector.py) |
| GatheringBot | `api/firemaking/LightFire:waitForFireSpace`, `api/game/Game:waitForPlayerTile`, `data/gatheringLocations:normalizeGatherRadius` | [miner.py](../../scripts/bots/miner.py), [woodcutter.py](../../scripts/bots/woodcutter.py), [fisher.py](../../scripts/bots/fisher.py), [cow_killer.py](../../scripts/bots/cow_killer.py) |
| GemCutter | `api/bank/Banking:openNearestBank`, `data/eligibleItems:eligibleItems` | [gem_cutter.py](../../scripts/bots/gem_cutter.py) |
| GnomeMagicChopper | `api/game/Game:waitForPlayerTile` | [gnome_magic_chopper.py](../../scripts/bots/gnome_magic_chopper.py) |
| GreenDragon | `api/bank/BankTeleport:BankTeleport`, `api/bank/bankRules:configuredLootNames`, `api/combat/dragonStyle:dragonMeleeStyle`, `api/combat/eating:eatSelectedFood`, `api/combat/eating:shouldEatNow`, `api/game/Game:waitForPlayerTile`, `api/tasks/ArmAutocast:ArmAutocast` | [green_dragon.py](../../scripts/bots/green_dragon.py) |
| HerbCleaner | `api/bank/Banking:openNearestBank`, `data/eligibleItems:eligibleItems` | [herb_cleaner.py](../../scripts/bots/herb_cleaner.py) |
| HerbloreSecondaries | `api/game/Game:waitForPlayerTile`, `api/shop/Shop:buyWithRestockWait`, `data/herbloreSecondarySources:DRAGONFIRE_SHIELD`, `data/herbloreSecondarySources:SECONDARY_SOURCES` | [herblore_secondaries.py](../../scripts/bots/herblore_secondaries.py) |
| HillGiant | `api/bank/bankRules:configuredLootNames`, `api/game/Game:waitForPlayerTile`, `api/walking/Reach:findSceneTarget` | [hill_giant.py](../../scripts/bots/hill_giant.py) |
| JiveBalls | `api/game/Game:waitForPlayerTile` | [jive_balls.py](../../scripts/bots/jive_balls.py) |
| JiveChests | `api/game/Game:waitForPlayerTile` | [jive_chests.py](../../scripts/bots/jive_chests.py) |
| JiveCrafting | `api/game/Game:waitForPlayerTile` | [jive_crafting.py](../../scripts/bots/jive_crafting.py) |
| JiveDemons | `api/bank/bankRules:configuredLootNames`, `api/combat/eating:eatSelectedFood`, `api/combat/eating:shouldEatNow`, `api/combat/hunting/HuntingBot:HuntingBot`, `api/game/Game:waitForPlayerTile`, `api/tasks/ArmAutocast:ArmAutocast` | [jive_demons.py](../../scripts/bots/jive_demons.py) |
| JiveDragons | `api/bank/bankRules:configuredLootNames`, `api/combat/dragonStyle:dragonMeleeStyle`, `api/combat/eating:eatSelectedFood`, `api/combat/eating:shouldEatNow`, `api/combat/hunting/HuntingBot:HuntingBot`, `api/game/Game:waitForPlayerTile`, `api/tasks/ArmAutocast:ArmAutocast` | [jive_dragons.py](../../scripts/bots/jive_dragons.py) |
| JiveEnchanter | `api/game/Game:waitForPlayerTile` | [jive_enchanter.py](../../scripts/bots/jive_enchanter.py) |
| JiveKBD | `api/bank/bankRules:configuredLootNames`, `api/combat/eating:eatSelectedFood`, `api/combat/eating:shouldEatNow`, `api/combat/hunting/HuntingBot:HuntingBot`, `api/game/Game:waitForPlayerTile`, `api/tasks/ArmAutocast:ArmAutocast`, `api/walking/Reach:findSceneTarget` | [jive_kbd.py](../../scripts/bots/jive_kbd.py) |
| JiveMarketDumper | `api/game/Game:waitForPlayerTile` | [jive_market_dumper.py](../../scripts/bots/jive_market_dumper.py) |
| JiveRC | `api/game/Game:waitForPlayerTile` | [jive_rc.py](../../scripts/bots/jive_rc.py) |
| LeatherCrafter | `api/bank/bankOps:withdrawXOpIndex`, `data/tannedLeather:TANNED_LEATHER_IDS` | [leather_crafter.py](../../scripts/bots/leather_crafter.py) |
| MarketMaker | `api/game/Game:waitForPlayerTile`, `api/market/prices:tradeRow`, `api/market/saleIntent:saleQuantity`, `api/market/sets:setVariants` | [market_maker.py](../../scripts/bots/market_maker.py) |
| MossGiant | `api/bank/bankRules:configuredLootNames`, `api/combat/eating:shouldEatNow`, `api/game/Game:waitForPlayerTile`, `api/tasks/ArmAutocast:ArmAutocast` | [moss_giant.py](../../scripts/bots/moss_giant.py) |
| MuleCrafter | `api/game/Game:waitForPlayerTile` | [mule_crafter.py](../../scripts/bots/mule_crafter.py) |
| MuleDepot | `api/game/Game:waitForPlayerTile` | [mule_depot.py](../../scripts/bots/mule_depot.py) |
| PotionMaker | `api/bank/Banking:openNearestBank`, `data/herbs:POTION_HERBS`, `data/potionSecondaries:POTION_SECONDARIES` | [potion_maker.py](../../scripts/bots/potion_maker.py) |
| RangingGuild | `api/game/Game:waitForPlayerTile`, `api/walking/Reach:findSceneTarget`, `data/bows:BOW_TIERS` | [ranging_guild.py](../../scripts/bots/ranging_guild.py) |
| RockCrab | `api/bank/bankRules:configuredLootNames`, `api/combat/eating:eatSelectedFood`, `api/combat/eating:shouldEatNow`, `api/game/Game:waitForPlayerTile`, `api/tasks/ArmAutocast:ArmAutocast` | [rock_crab.py](../../scripts/bots/rock_crab.py) |
| RoguesPurse | `api/game/Game:waitForPlayerTile` | [rogues_purse.py](../../scripts/bots/rogues_purse.py) |
| RuneCrafter | `api/game/Game:waitForPlayerTile` | [rune_crafter.py](../../scripts/bots/rune_crafter.py) |
| ShadesOfMortton | `api/walking/Reach:findSceneTarget` | [shades.py](../../scripts/bots/shades.py) |
| ShopBuyout | `api/game/Game:waitForPlayerTile` | [shop_buyout.py](../../scripts/bots/shop_buyout.py) |
| SmelterBot | `api/game/Game:waitForPlayerTile`, `data/smelting:barsSmeltable`, `data/smelting:oreQuantities`, `data/smelting:oresPerBar`, `data/smelting:primaryOre` | [smelter_bot.py](../../scripts/bots/smelter_bot.py) |
| SmithingBot | `api/game/Game:waitForPlayerTile` | [smithing_bot.py](../../scripts/bots/smithing_bot.py) |
| Superheater | `api/game/Game:waitForPlayerTile`, `api/magic/BankMagicBot:BankMagicBot`, `api/magic/superheat:barsPerTrip`, `api/magic/superheat:superheatBatchSize`, `data/smelting:oreQuantities` | [superheater.py](../../scripts/bots/superheater.py) |
| TannerBot | `api/bank/bankOps:withdrawXOpIndex`, `api/game/Game:waitForPlayerTile`, `data/tannedLeather:TANNED_LEATHER_IDS` | [tanner_bot.py](../../scripts/bots/tanner_bot.py) |
| ThievingBot | `api/game/Game:waitForPlayerTile` | [thiever.py](../../scripts/bots/thiever.py) |
| VialFiller | `api/game/Game:waitForPlayerTile` | [vial_filler.py](../../scripts/bots/vial_filler.py) |
| WalkToBot | `api/game/Game:waitForPlayerTile` | [walk_to.py](../../scripts/bots/walk_to.py) |
| WanderLooter | `api/bank/bankRules:configuredLootNames`, `api/game/Game:waitForPlayerTile` | [wander_looter.py](../../scripts/bots/wander_looter.py) |
| WildyAgility | `api/bot/AgilityCourseBot:AgilityCourseBot`, `api/game/Game:waitForPlayerTile` | [wildy_agility.py](../../scripts/bots/wildy_agility.py) |

## Catalog owners and provenance

| Data | Canonical local source | Consumers/adaptation |
|---|---|---|
| Bow tiers, dragonhide slots/tiers | `catalogs/_production.py` | AccountLeveler and RangingGuild adapt generated rows to their existing record types; no duplicated tier list. Body quest/Defence gates stay in the planner. |
| Smelting ingredients/ratios | `catalogs/_production.py` | Furnace and Superheater preserve their different pack/fuel budgets and ingredient shapes. Blurite remains the spell-only local quest option. |
| Gems | `bots/gem_cutter.py::GEMS` | AccountLeveler imports this owner; cut/uncut lookups query its rows. Jewellery product recipes are a separate projection. |
| Clean/grimy herbs | `catalogs/_data.py::HERBS` | HerbCleaner and gathering use this export. |
| Unfinished potion herbs/secondaries | `bots/potion_maker.py::HERBS/SECONDARIES` | Recipe IDs and ingredient selectors; these differ from the clean/grimy herb projection. |
| Secondary gathering sources | `bots/herblore_secondaries.py::SECONDARIES` | AccountLeveler imports the same source; preserve local gathering/escape rules. |
| Bank stands | `data/nav/banks.json` | Native graph/bank selection owns shared bank data; explicit per-script approach settings remain overrides. |
| Cooking/gathering locations | `catalogs/_data.py` with `tables.py`/`gathering.py` facades | Preserve curated stands and existing selection rules. |
| Shop stock/prices | `catalogs/_shops.py` | Added only `staffshop` and `memberstaffshop`; AccountLeveler's Zaff offers now use these rows instead of duplicated stock/price literals. |

The new four-table export records exact upstream SHA
`2fb49e8a2a6f40878d7d68e4567eab09fe24a640` in its header. It refuses tracked
changes to the three source files rather than mislabel modified source with a
clean commit SHA. Regenerate it independently, without replacing other tables:

```text
bun tools/catalogs/export_rs2b0t.ts ../rs2b0t build/p9-regenerated.py --production-only
```

Compare that file byte-for-byte with `src/Script/Stdlib/rs2004/catalogs/_production.py`
before replacing it. The ordinary exporter still supports the original full
catalog output. P9 generated its full candidate under `build/upstream-p9-candidate`:
all seven existing catalog/market outputs have identical assignment ASTs except
for the two added Zaff shops (37 inserted lines, no changed old rows). After their
adoption, all seven match semantically. The five navigation candidates match
tracked data byte-for-byte; no graph rows or local corrections changed.

Zaff stock/price definitions were independently checked against revision-289
content commit `f32c62f66302f76b43c752ede3181de0c0d01369`:
`areas/area_varrock/configs/varrock.inv` and `scripts/zaff.rs2`. The members
shop adds Battlestaff; the ordinary shop does not. Both retain the elemental
staff baseline 2, restock 1000, sell multiplier 1000 and delta 20. Existing
AccountLeveler staff budgets and keeper/approach remain unchanged.

These tables describe revision 289 content, not a revision-independent ID or
availability guarantee. Keep native cache checks and existing quest/skill/content
gates; revision 225/274 do not gain missing content from an exported row. The
three-revision cache checks validate the supported existing routes/contracts;
this phase does not claim older-revision Shades or Zaff live acceptance.

## Validation boundary

The focused P9 runtime spec exercises both bow adapters and level boundaries,
all eight shared smelting recipes, the spell/furnace pack differences, retained
Blurite behavior, dragonhide quest/Defence gates and Zaff stock/budget reuse.
Audit-tool regressions reject missing replacements, new exports, unknown bot
folders, missing/cyclic BOT re-exports and unrelated settings with the same URL
member name. Existing broad runtime/cache outcomes remain required separately.

No live behavioral algorithm changed; P1–P8's prepared live evidence and its
limitations remain in [e2e validation](../../e2e/VALIDATION.md). No new live run
is claimed for this data consolidation. Aggregate traced collection, #85
investigation and acceptance, and #167 native coverage are outside this delivery.


Final automated acceptance passes Windows Release **1,051/1,051** and Linux
Release **1,060/1,060**, both with the three revision caches supplied. Focused
Windows Debug/Release, Linux Release, dialect lint, 15 Windows tool tests and
8 Linux audit-tool tests pass. Both changed embedded data modules reach 100%
in focused tracing. Exact source hashes, logs and rejected setup runs are in
[the validation record](../../e2e/VALIDATION.md#upstream-p9-catalog-and-audit-validation-2026-11-29).
The owned container is stopped. P9 selected implementation and validation are
complete at the user-requested boundary before #85; #166 stays open pending
remaining acceptance and merge.
