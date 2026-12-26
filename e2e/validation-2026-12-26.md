# Complete live E2E rerun, 2026-12-26

Evidence for [PR #191](https://github.com/ineedbots/lc-headless/pull/191).

The complete 99-scenario run produced **97 passing cases and 2 failures**. Fresh hard-clue and Underground Pass retests passed after their fixes, giving passing individual evidence for all **99 distinct scenarios**. The original aggregate remains failed; this is not one clean 99/99 run on a single revision.

## Failures and corrections

- The hard-clue acceptance wrapper lost its completed child during a random event on the reward bank walk. It now saves the observed completion count before stopping the child and can resume final banking. A deterministic interrupted-generator test and a fresh full hard-clue case pass.
- Underground Pass retained its bow after a bridge re-entry, then tried to obtain disciple robes without ammunition. The robe-only gear exception now starts after both robes are available, preserving melee restoration before the fight. Decision/resume regression tests and a fresh complete Underground Pass case pass. [Issue #196](https://github.com/ineedbots/lc-headless/issues/196) records the failure.

## Validation and provenance

- Windows Debug CTest after the quest fix: **1,620 passes, zero failures, eight optional older-cache skips**.
- E2E harness tests: **74 passed**. Focused Underground Pass specs: **80 assertions across 16 cases passed**.
- All four Entrana cases pass in this complete run. The fifteen-minute woodcutter drop sample passed at **88,019 XP/hour**.
- Both full F2P queues completed **18/18 quests at 39 QP with zero deaths**; Legends finished at **111 QP** including prerequisites, with zero deaths. All individual supported quest cases have passing terminal evidence in the table below.

The original run started `2026-12-26T04:47:17.246670+00:00` and finished `2026-12-26T09:07:17.792308+00:00`. Each retest used a fresh character; no failed character was reseeded or resumed as fresh acceptance. The local revision-289 server stayed running at nominal 600 ms ticks. Preparation and per-account infinite-run choices are recorded in each suite manifest. No server configuration or user account was changed.

| Run | Client source | Frozen binary SHA-256 |
|---|---|---|
| Original complete run | `b9daa970619047053d1afd13aabc3bfdf77d744b` | `61eba1dc3adf7137b56bcfed1a598a97907808f139529115254f50b070e2e7cc` |
| upstream-leveler-hard-retest | `58d2a14b430f960f491f521e24b924975b00b2c4` | `61eba1dc3adf7137b56bcfed1a598a97907808f139529115254f50b070e2e7cc` |
| phase17h-retest | `ffd3d13f6955a77fb72da19bf872f2554d7d7ae6` | `48b93e1df3441b504d1561ec7314287e7408b08d03bcb6f93398b6ec8976bc6b` |

Engine source: `6f6c302283f54faa897a29af5b43fb6f1233d361`. The hard-clue retest changed only its external acceptance wrapper; the Underground Pass retest used the rebuilt application. Source/script hashes, raw logs, failed results and credentials remain under ignored `build/e2e/all-20261225-224716/`. `accepted-results.json` is separate from the unmodified original failed `results.json`.

## Individual passing evidence

Quest time runs from the first `AIOQuester, queue:` through `E2E_RESULT`, including the final bank return. Other wrappers use their declared elapsed time where available, otherwise login-to-result including warmup. All times exclude seeding. Retest rows name their fresh source folder.

| Suite | Case / quest | Time taken | Accepted run |
|---|---|---:|---|
| tick-woodcutter | dp: dp | 15.4 min | tick-woodcutter |
| tick-woodcutter | bk: bk | 1.0 min | tick-woodcutter |
| navigation | gd: gd | 0.3 min | navigation |
| navigation | ag: ag | 0.7 min | navigation |
| entrana | g: g | 1.6 min | entrana |
| entrana | p: p | 0.0 min | entrana |
| entrana | w: w | 0.0 min | entrana |
| entrana | i: i | 1.6 min | entrana |
| upstream-market | mk: mk | 1.0 min | upstream-market |
| upstream-market | dp: dp | 1.0 min | upstream-market |
| upstream-market | sm: sm | 1.0 min | upstream-market |
| upstream-market | by: by | 1.1 min | upstream-market |
| upstream-production | sc: sc | 0.7 min | upstream-production |
| upstream-production | sw: sw | 0.7 min | upstream-production |
| upstream-production | fs: fs | 0.3 min | upstream-production |
| upstream-production | fc: fc | 0.3 min | upstream-production |
| upstream-production | pl: pl | 0.3 min | upstream-production |
| upstream-production | gf: gf | 0.5 min | upstream-production |
| upstream-production | lw: lw | 2.8 min | upstream-production |
| upstream-leveler | hi: hi | 1.4 min | upstream-leveler |
| upstream-leveler | cl: cl | 3.8 min | upstream-leveler |
| upstream-leveler | cr: cr | 2.7 min | upstream-leveler |
| upstream-leveler | ca: ca | 2.0 min | upstream-leveler |
| upstream-leveler | cb: cb | 2.0 min | upstream-leveler |
| upstream-leveler | mk: mk | 0.9 min | upstream-leveler |
| upstream-leveler | by: by | 1.2 min | upstream-leveler |
| upstream-leveler-hard | cl: cl | 25.6 min | upstream-leveler-hard-retest |
| upstream-shades-unnote | tu: tu | 0.3 min | upstream-shades-unnote |
| upstream-shades-prepared | pr: pr | 26.1 min | upstream-shades-prepared |
| upstream-shades | sh: sh | 35.5 min | upstream-shades |
| upstream-combat | af: af | 3.9 min | upstream-combat |
| upstream-combat | fg: fg | 8.6 min | upstream-combat |
| phase16-individual | ru: Rune Mysteries Quest | 9.8 min | phase16-individual |
| phase16-individual | do: Doric's Quest | 6.8 min | phase16-individual |
| phase16-individual | ks: The Knight's Sword | 27.1 min | phase16-individual |
| phase16-individual | sh: Sheep Shearer | 9.5 min | phase16-individual |
| phase16-individual | rg: The Restless Ghost | 9.6 min | phase16-individual |
| phase16-individual | co: Cook's Assistant | 7.6 min | phase16-individual |
| phase16-individual | im: Imp Catcher | 13.8 min | phase16-individual |
| phase16-individual | er: Ernest the Chicken | 10.4 min | phase16-individual |
| phase16-individual | wp: Witch's Potion | 5.6 min | phase16-individual |
| phase16-individual | rj: Romeo & Juliet | 5.6 min | phase16-individual |
| phase16-individual | pa: Prince Ali Rescue | 24.7 min | phase16-individual |
| phase16-individual | pt: Pirate's Treasure | 12.6 min | phase16-individual |
| phase16-individual | ph: Shield of Arrav | 8.8 min | phase16-individual |
| phase16-individual | ba: Shield of Arrav | 9.1 min | phase16-individual |
| phase16-individual | gd: Goblin Diplomacy | 19.0 min | phase16-individual |
| phase16-individual | de: Demon Slayer | 16.4 min | phase16-individual |
| phase16-individual | bk: Black Knight's Fortress | 8.9 min | phase16-individual |
| phase16-individual | vs: Vampire Slayer | 13.9 min | phase16-individual |
| phase16-individual | ds: Dragon Slayer | 48.3 min | phase16-individual |
| phase17a | dr: Druidic Ritual | 13.4 min | phase17a |
| phase17a | mf: Monk's Friend | 10.1 min | phase17a |
| phase17a | gc: Gertrude's Cat | 12.7 min | phase17a |
| phase17a | jp: Jungle Potion | 13.4 min | phase17a |
| phase17a | ct: Clock Tower | 11.8 min | phase17a |
| phase17a | hc: Hazeel Cult | 9.2 min | phase17a |
| phase17a | wh: Witch's House | 14.7 min | phase17a |
| phase17a | fc: Fishing Contest | 10.6 min | phase17a |
| phase17a | mm: Murder Mystery | 7.6 min | phase17a |
| phase17a | ss: Sea Slug Quest | 11.9 min | phase17a |
| phase17a | pp: Priest in Peril | 30.0 min | phase17a |
| phase17a | tt: Tribal Totem | 9.7 min | phase17a |
| phase17b | dc: Dwarf Cannon | 24.2 min | phase17b |
| phase17b | sh: Sheep Herder | 20.3 min | phase17b |
| phase17b | tg: Tree Gnome Village | 17.2 min | phase17b |
| phase17b | wf: Waterfall Quest | 25.4 min | phase17b |
| phase17b | sc: Scorpion Catcher | 49.9 min | phase17b |
| phase17b | ob: Observatory Quest | 27.4 min | phase17b |
| phase17b | fa: Fight Arena | 19.1 min | phase17b |
| phase17b | mc: Merlin's Crystal | 27.3 min | phase17b |
| phase17b | lc: Lost City | 11.9 min | phase17b |
| phase17c | dp: Death Plateau | 29.8 min | phase17c |
| phase17c | ts: Troll Stronghold | 15.2 min | phase17c |
| phase17c | er: Eadgar's Ruse | 87.3 min | phase17c |
| phase17c | pc: Plague City | 30.6 min | phase17c |
| phase17c | bh: Biohazard | 23.1 min | phase17c |
| phase17d | ns: Nature Spirit | 29.7 min | phase17d |
| phase17d | sm: Shades of Mortton | 20.0 min | phase17d |
| phase17d | tw: Tai Bwo Wannai Trio | 83.5 min | phase17d |
| phase17d | sv: Shilo Village | 42.3 min | phase17d |
| phase17e | tt: The Tourist Trap | 28.3 min | phase17e |
| phase17e | wt: Watch Tower | 82.5 min | phase17e |
| phase17e | cb: Big Chompy Bird Hunting | 25.4 min | phase17e |
| phase17e | gt: The Grand Tree | 29.9 min | phase17e |
| phase17f | ew: Elemental Workshop | 21.8 min | phase17f |
| phase17f | ds: Digsite Quest | 39.3 min | phase17f |
| phase17f | hg: Holy Grail | 35.8 min | phase17f |
| phase17f | fc: Family Crest | 45.1 min | phase17f |
| phase17f | hd: Horror from the Deep | 81.8 min | phase17f |
| phase17g | ph: Hero's Quest | 42.0 min | phase17g |
| phase17g | ba: Hero's Quest | 41.1 min | phase17g |
| phase17g | ik: Temple of Ikov | 75.4 min | phase17g |
| phase17g | ft: The Fremennik Trials | 52.5 min | phase17g |
| phase17h | up: Underground Pass | 39.3 min | phase17h-retest |
| phase17h | rg: Regicide | 114.0 min | phase17h |
| phase17i | lq: Legends Quest | 117.0 min | phase17i |
| phase16-full-queue | ph: Full F2P queue (Phoenix) | 258.6 min | phase16-full-queue |
| phase16-full-queue | ba: Full F2P queue (Black Arm) | 256.8 min | phase16-full-queue |

These are the documented prepared acceptance scenarios, not an exhaustive check of every random event, skill level or older live protocol revision. The original failures remain visible and are not reclassified as passes.
