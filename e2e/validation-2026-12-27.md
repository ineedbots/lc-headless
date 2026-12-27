# Complete live E2E pass, 2026-12-27

Evidence for [PR #191](https://github.com/ineedbots/lc-headless/pull/191).

**All 99 scenarios passed in one complete run across 22 suites on one unchanged functional revision.** Every case used a newly generated character; no retest results were substituted into this batch.

## Results

- Both full F2P queues completed **18/18 quests, 39 QP, zero deaths and zero stuck quests**.
- All four Entrana cases passed, including expected rejection of restricted carried/worn gear.
- Both woodcutter cases passed full-backpack recovery. The fixed fifteen-minute drop sample reached **85,859 XP/hour**, retaining the 80,000 XP/hour requirement.
- Legends completed at **111 QP** including disclosed prerequisites, with **0 deaths**.
- All **74 E2E host tests** passed on this revision. All **eleven CI checks** passed the tested functional commit. Focused native workflow and real-cache checks passed for the corrected quest and coordination paths.

## Corrections

- Named quest partners wait while their explicitly configured peer makes real progress through earlier queued quests. Idle heartbeats still exhaust the existing recovery deadline ([#198](https://github.com/ineedbots/lc-headless/issues/198)).
- Shades verifies each character's serum-dose receipt rather than another player's shared NPC appearance, bounds shop-open retries, and can replenish partial buybacks using remaining notes ([#197](https://github.com/ineedbots/lc-headless/issues/197), [#199](https://github.com/ineedbots/lc-headless/issues/199)). The isolated probe verifies then drops generated food outputs to retain capacity for its other checks.
- Market and leveler acceptance checks wait for exact bank receipt totals; the woodcutter probe settles pending batch receipts before filling its pack. All quantities and the throughput threshold remain enforced ([#201](https://github.com/ineedbots/lc-headless/issues/201), [#202](https://github.com/ineedbots/lc-headless/issues/202)).
- The plank probe uses the real pit rope after a naturally changed row, with at most three rope attempts per fall and five crossing attempts ([#200](https://github.com/ineedbots/lc-headless/issues/200)).
- Tourist Trap retains jail recovery on failed-climb landings and the entire sealed window-side pocket. Restless Ghost searches an open coffin when its shared ghost has despawned, then waits for the NPC and dismisses the message ([#203](https://github.com/ineedbots/lc-headless/issues/203), [#204](https://github.com/ineedbots/lc-headless/issues/204)).

## Provenance

- Run: `build/e2e/clean-20261226-203201/`.
- Start: `2026-12-27T02:32:34.068513+00:00`; finish: `2026-12-27T07:20:55.123497+00:00`; total **288.4 minutes**, including seeding.
- Client source: `6cabf377576da4bd0cd540ab335104838c21ab46`.
- Frozen Release executable SHA-256: `d90e70d3457b87810a342231cd68b76445f811f856b2a76cc86ecdb801d8a819`.
- Engine source: `6f6c302283f54faa897a29af5b43fb6f1233d361`.
- Local revision 289 ran at nominal 600 ms ticks. Per-character infinite-run choices and preparation are recorded in each manifest. The server configuration and user accounts were unchanged.
- Verification checked all 99 terminal passes, clean logout, a single frozen binary/source, and unchanged prepared script hashes. Raw logs, credentials, original results and `verified-case-results.json` remain under ignored `build/e2e/`.

## Earlier failures remain retained

The complete earlier batch `final-20261226-103735` finished 96/99 before the Shades and named-partner fixes. Subsequent interrupted `clean-*` batches exposed the additional issues above; their failed checks, partial successes and explicit interruption records remain separate. No failed character was reseeded or resumed as fresh acceptance. The [December 26 report](validation-2026-12-26.md) preserves the older combined evidence; this report supersedes it with a single complete passing execution.

## Per-case times

Quest time runs from the first `AIOQuester, queue:` entry through its passing result, including final banking. Other wrappers use their declared elapsed time where supplied, otherwise login-to-result including warmup. Times exclude seeding.

| Suite | Case / quest | Time taken |
|---|---|---:|
| tick-woodcutter | dp: dp | 15.4 min |
| tick-woodcutter | bk: bk | 1.2 min |
| navigation | gd: gd | 0.4 min |
| navigation | ag: ag | 1.1 min |
| entrana | g: g | 1.6 min |
| entrana | p: p | 0.0 min |
| entrana | w: w | 0.0 min |
| entrana | i: i | 1.6 min |
| upstream-market | mk: mk | 1.1 min |
| upstream-market | dp: dp | 1.0 min |
| upstream-market | sm: sm | 1.0 min |
| upstream-market | by: by | 1.1 min |
| upstream-production | sc: sc | 0.7 min |
| upstream-production | sw: sw | 0.7 min |
| upstream-production | fs: fs | 0.3 min |
| upstream-production | fc: fc | 0.3 min |
| upstream-production | pl: pl | 0.3 min |
| upstream-production | gf: gf | 0.5 min |
| upstream-production | lw: lw | 2.8 min |
| upstream-leveler | hi: hi | 1.4 min |
| upstream-leveler | cl: cl | 3.8 min |
| upstream-leveler | cr: cr | 2.7 min |
| upstream-leveler | ca: ca | 2.0 min |
| upstream-leveler | cb: cb | 2.0 min |
| upstream-leveler | mk: mk | 0.8 min |
| upstream-leveler | by: by | 1.2 min |
| upstream-leveler-hard | cl: cl | 26.7 min |
| upstream-shades-unnote | tu: tu | 0.6 min |
| upstream-shades-prepared | pr: pr | 47.1 min |
| upstream-shades | sh: sh | 39.8 min |
| upstream-combat | af: af | 4.5 min |
| upstream-combat | fg: fg | 7.2 min |
| phase16-individual | ru: Rune Mysteries Quest | 10.0 min |
| phase16-individual | do: Doric's Quest | 6.6 min |
| phase16-individual | ks: The Knight's Sword | 22.8 min |
| phase16-individual | sh: Sheep Shearer | 9.4 min |
| phase16-individual | rg: The Restless Ghost | 9.6 min |
| phase16-individual | co: Cook's Assistant | 7.6 min |
| phase16-individual | im: Imp Catcher | 35.3 min |
| phase16-individual | er: Ernest the Chicken | 10.5 min |
| phase16-individual | wp: Witch's Potion | 5.6 min |
| phase16-individual | rj: Romeo & Juliet | 5.7 min |
| phase16-individual | pa: Prince Ali Rescue | 21.2 min |
| phase16-individual | pt: Pirate's Treasure | 12.6 min |
| phase16-individual | ph: Shield of Arrav | 8.5 min |
| phase16-individual | ba: Shield of Arrav | 8.9 min |
| phase16-individual | gd: Goblin Diplomacy | 25.1 min |
| phase16-individual | de: Demon Slayer | 17.5 min |
| phase16-individual | bk: Black Knight's Fortress | 9.0 min |
| phase16-individual | vs: Vampire Slayer | 13.7 min |
| phase16-individual | ds: Dragon Slayer | 52.2 min |
| phase17a | dr: Druidic Ritual | 13.3 min |
| phase17a | mf: Monk's Friend | 10.2 min |
| phase17a | gc: Gertrude's Cat | 10.0 min |
| phase17a | jp: Jungle Potion | 13.5 min |
| phase17a | ct: Clock Tower | 11.8 min |
| phase17a | hc: Hazeel Cult | 9.5 min |
| phase17a | wh: Witch's House | 14.6 min |
| phase17a | fc: Fishing Contest | 10.7 min |
| phase17a | mm: Murder Mystery | 8.1 min |
| phase17a | ss: Sea Slug Quest | 12.0 min |
| phase17a | pp: Priest in Peril | 30.6 min |
| phase17a | tt: Tribal Totem | 9.8 min |
| phase17b | dc: Dwarf Cannon | 23.8 min |
| phase17b | sh: Sheep Herder | 20.8 min |
| phase17b | tg: Tree Gnome Village | 17.2 min |
| phase17b | wf: Waterfall Quest | 23.8 min |
| phase17b | sc: Scorpion Catcher | 51.2 min |
| phase17b | ob: Observatory Quest | 27.1 min |
| phase17b | fa: Fight Arena | 19.4 min |
| phase17b | mc: Merlin's Crystal | 27.5 min |
| phase17b | lc: Lost City | 12.7 min |
| phase17c | dp: Death Plateau | 29.6 min |
| phase17c | ts: Troll Stronghold | 15.5 min |
| phase17c | er: Eadgar's Ruse | 88.1 min |
| phase17c | pc: Plague City | 31.0 min |
| phase17c | bh: Biohazard | 23.7 min |
| phase17d | ns: Nature Spirit | 29.8 min |
| phase17d | sm: Shades of Mortton | 22.0 min |
| phase17d | tw: Tai Bwo Wannai Trio | 67.2 min |
| phase17d | sv: Shilo Village | 38.5 min |
| phase17e | tt: The Tourist Trap | 28.7 min |
| phase17e | wt: Watch Tower | 84.1 min |
| phase17e | cb: Big Chompy Bird Hunting | 23.6 min |
| phase17e | gt: The Grand Tree | 33.0 min |
| phase17f | ew: Elemental Workshop | 23.7 min |
| phase17f | ds: Digsite Quest | 45.9 min |
| phase17f | hg: Holy Grail | 36.0 min |
| phase17f | fc: Family Crest | 43.8 min |
| phase17f | hd: Horror from the Deep | 103.9 min |
| phase17g | ph: Hero's Quest | 41.5 min |
| phase17g | ba: Hero's Quest | 44.7 min |
| phase17g | ik: Temple of Ikov | 60.6 min |
| phase17g | ft: The Fremennik Trials | 51.3 min |
| phase17h | up: Underground Pass | 39.2 min |
| phase17h | rg: Regicide | 82.1 min |
| phase17i | lq: Legends Quest | 103.1 min |
| phase16-full-queue | ph: Full F2P queue (Phoenix) | 281.1 min |
| phase16-full-queue | ba: Full F2P queue (Black Arm) | 286.9 min |
