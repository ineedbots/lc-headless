# Changelog

## 1.0.0

- Add revision 291 support, NPC and scenery transformations, and Slayer skill access.

- Correct Runecraft experience reporting to use wire stat slot 20.

- Retain validated server CRC responses in application memory for fallback after
  later fetch failures, shared by accounts using the same endpoint and revision.
  Disabled CRC fetching continues to use only local cache CRCs.
  
- Adapt rs2b0t's December quest recovery fixes through `2ced1337`: choose the
  least training for quest preparation, recover interrupted encounters, reserve
  quest-item slots, resume banked lyre parts and retry Tourist Trap materials.
  Add chicken hotspots and default feather loot, plus Hill Giant name aliases
  and XP rates in progress reports.

- Port rs2b0t `8210032` quest recovery and supply handling, stronger hunt-food
  selection, tool and item-label catalogs, and navigation transport corrections.
  Extend AccountLeveler production and training, add AutoGatherer and caged
  greater demons, support red-dragon hunting and persistent optional cannons,
  and add verified W1 clue-supply orders with retry backoff.

- Share market quote/appraisal eligibility and complete-set limits, support rune
  plateskirt sets, retain MarketMaker's float during batch deposits, and verify
  MarketDumper's batched goods, confirmation and exact payment receipt.

This is the first 1.0 release for the project. Publish after the release commit
is promoted to `master` and its CI checks pass.

### Highlights

- Recheck Hero's Quest's cabinet guard and pending events during Grip lure
  recovery, preserving the dialogue witness when combat moves the player.

- Fix LLVM native coverage mappings for credential and proxy serializers while
  preserving configuration defaults and JSON conversion behavior.

- Schedule embedded Python specs by file and make account policy deadline tests
  deterministic with per-account monotonic time; retain real networking timers.

- Finish the pinned upstream export/bot audit, consolidate bow and smelting
  tables across their consumers, and share exported Zaff stock with AccountLeveler.

- Add the self-supplied Shades of Mort'ton minigame bot: serum and temple work,
  sacred oil and magic pyres, tiered shade/key progression, silver chests,
  protected loot processing and bank restocking, with headless progress reports.

- Extend AccountLeveler targets through 70, select banked utility magic and bones,
  stock melee potions by doses, prepare hard-clue requirements, avoid persistent
  crowds, and add opt-in exact Seers supply purchases and surplus production/sales.

- Complete selected upstream production/travel fixes: exact smithing tools and
  chainbody costs, final carried bow strings, bounded potion batches, optional
  fire-rune magic, full-pack gathering recovery, intact Brimhaven plank rows,
  shared lap bookkeeping and Solo/Law runecrafting.

- Add minimum melee training, target-aware dragon style, shared autocast/eating
  actions, optional AutoFighter boost potions and verified bank-spell travel.
- Improve fighter target recovery and FireGiant attacker selection; add optional
  clue prerequisite handoff, final retry and safe discard cooldown.

- Recover resumed quest supplies, use eligible Ikov bows and owned rune-leg
  alternatives, and confirm Death Plateau drinks, dice outcomes, mechanisms and
  hut entry. Keep bounded Chronozon and paired Hero's Quest recovery.

- Add batched local reachability checks and enforce explicit walked-step limits.
- Hand off world routes on the first acknowledged arrival tick near destinations
  and transport approaches.

- Add exact-ID bank deposits and equipping, optional bounded deposit batches,
  and correct route selection when a cheaper shortcut competes with a teleport.
- Resume acknowledged dialogue, shop and handoff actions sooner, wait for delayed
  scene targets and staff tabs, and include bot context in stall restart reasons.
- Enforce Champions' Guild quest-point gates and exact door landings, and recover
  from failed Brimhaven Dungeon agility crossings with bounded retries.

- Subscribe to live account progress reports over the optional HTTP listener's
  WebSocket endpoint, with snapshots, filters and bounded delivery.
  Receive live logout completion events, including temporary relogs and
  unconfirmed completion after a timeout or forced closure.

- Support LostCity private servers using protocol revisions 289, 274 and 225,
  with WebSocket, secure WebSocket and raw TCP connections and optional SOCKS5
  proxies.
- Run up to 16 accounts in one process, each with its own embedded Python
  interpreter, script, settings and logs.
- Provide cache-backed game state, collision-aware navigation, reusable bot
  APIs, script reload, VS Code debugging, profiling and editor type stubs.
- Add SQLite-backed fleet tracking with typed, normalized account data,
  experience, bank, backpack and equipment history and a local fleet view.
- Expand the standard library with account leveling, quest coverage and
  recovery improvements, additional upstream rs2b0t features, and Tutorial
  Island completion before script startup.
- Build and package Windows x64, Windows x86, Linux x64 and Linux arm64
  releases through the tag-triggered workflow.

See [Features](docs/Features.md), [Requirements](docs/Requirements.md),
[Running](docs/Running.md) and the [scripting reference](docs/scripting/README.md)
for capabilities, setup and known revision-specific limitations.
