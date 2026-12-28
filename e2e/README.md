# Live end-to-end tests

These scenarios run the real client and bot scripts against a local development
server. They are separate from the fake-server and stdlib tests run by CTest.

| Scenario | Server | Coverage |
|---|---|---|
| [Revision 291](revision291/README.md) | Isolated local revision 291 | Protocol, transformations, Slayer, core interactions and an existing quest bot |
| [Upstream leveler](upstream_leveler/README.md) | Local revision 289 | Higher recipes, a hard-clue Agility prerequisite, sustained crowd relocation and exact paired supply purchases |
| [Upstream shades](upstream_shades/README.md) | Local revision 289 | Self-supplied serum/oil, Fiyr combat, magic pyres, earned silver-chest reward and restocking |
| [Upstream market](upstream_market/README.md) | Local revision 289 | Paired seven-kind dump and partial rune plateskirt set sale, exact receipt and retained float |
| [Upstream production](upstream_production/README.md) | Local revision 289 | Smithing, final bow strings, intact plank selection, fruit pack pressure and Solo Law crafting |
| [Upstream combat](upstream_combat/README.md) | Local revision 289 | AutoFighter and FireGiant fights, last food, restock and return |
| [Navigation](navigation/README.md) | Local revision 289 | Guild quest-point gate, corrected staircase directions and observed agility-failure recovery |
| [Entrana](entrana/README.md) | Local revision 289 | Generic ferry/gangplank roundtrips, permitted quest items and carried/worn equipment restrictions |
| [Grand concurrent run](grand/README.md) | Local revision 289 | All 65 individual cases across phase 16 and phases 17a–i, seeded then run concurrently |
| [Phase 16](phase16/README.md) | Local revision 289 | 19 individual quest accounts, including both Arrav gangs; optional full queues with earned QP gates |
| [Phase 17a](phase17a/README.md) | Local revision 289 | 12 individual accounts for the introductory members quests |
| [Phase 17b](phase17b/README.md) | Local revision 289 | 9 individual accounts, including Scorpion Catcher's barcrawl |
| [Phase 17c](phase17c/README.md) | Local revision 289 | 5 individual accounts, with explicit prerequisite-only preparation |
| [Phase 17d](phase17d/README.md) | Local revision 289 | 4 individual accounts for Nature Spirit, Shades of Mort'ton, Tai Bwo Wannai Trio and Shilo Village |
| [Phase 17e](phase17e/README.md) | Local revision 289 | 4 individual accounts for Tourist Trap, Watch Tower, Chompy and Grand Tree |
| [Phase 17f](phase17f/README.md) | Local revision 289 | 5 individual accounts for Elemental Workshop, Digsite, Holy Grail, Family Crest and Horror |
| [Phase 17g](phase17g/README.md) | Local revision 289 | Both Hero's Quest gangs, Temple of Ikov (Guardians), The Fremennik Trials |
| [Phase 17h](phase17h/README.md) | Local revision 289 | Separate Underground Pass and Regicide accounts |
| [Phase 17i](phase17i/README.md) | Local revision 289 | Legends Quest with explicit prerequisite and QP-gate preparation |

Generated credentials, configurations, logs and results belong under the ignored
`build/e2e/` directory. Each new acceptance run uses fresh scratch characters.
The setup scripts deliberately seed preparation; consult each scenario's scope
before treating its result as natural account progression or endurance evidence.

All suites use [the shared launcher](harness.py) and runtime helpers in `scripts/`.

[Recorded validation results](VALIDATION.md) include a **Time taken** column for
each quest. Future acceptance tables should include this column too: measure from
the account's first `AIOQuester, queue:` entry to its passing `E2E_RESULT`, including
the final bank return. Exclude seeding and login staggering. Include and disclose
restart gaps in elapsed time; retain the per-session breakdown for resumed cases.
