# Walker data

rs2b0t's web walker data, exported by `tools/nav/export_rs2b0t.ts` and used by `NavGraph` and the stdlib's `traversal`. It comes from rs2b0t under the MIT licence; see `thirdparty/rs2b0t/LICENSE`.

| File | Holds |
|---|---|
| `edges.json` | Doors, stairs, ladders, ships, shortcuts and curated travel, compiled to edges as rs2b0t's `PathFinder.addEdges` compiles them, with costs and requirements |
| `teleports.json` | Spell and jewellery teleports |
| `crossings.json` | Special crossings: tolls, fares, keyed doors and their dialogue |
| `danger_zones.json` | Areas a route can be told to avoid |
| `banks.json` | Known banks and how to open the unusual ones |

To refresh it from an rs2b0t checkout, run `bun tools/nav/export_rs2b0t.ts <rs2b0t folder> data/nav` and commit the result.
The current upstream baseline is `27e57fa331656df5a0d9b7b1cd1f4ec0c44519bb`.
Use that revision when regenerating a local engine correction without an upstream refresh.
P9 rechecked all five exports against reviewed endpoint
`2fb49e8a2a6f40878d7d68e4567eab09fe24a640`: each is byte-identical with the
retained overlays/corrections. The reviewed endpoint and regeneration baseline
remain distinct. Coverage acceptance is recorded in [PR #169](https://github.com/ineedbots/lc-headless/pull/169). See the
[final audit](https://github.com/ineedbots/lc-headless/issues/166#issuecomment-7265786907).

The exporter also includes both Castle Wars waiting-room exits from upstream `9db30740`. Each portal returns to the lobby.

Selective overlays from upstream [`877e9f1e` (#935)](https://github.com/rs2b2t/rs2b0t/commit/877e9f1e5899a6a4f14398685b286252828dc462)
add the Champions' Guild 32-quest-point gate in both directions, exact guild
landings with entrance dialogue settling, and failure landing tiles for the four
Brimhaven Dungeon stepping-stone/log crossings. The exporter retains these
overlays when run against the pinned baseline. They do not advance the overall
data baseline. Guild gates and failure coordinates were checked against the local
revision-289 server scripts; live acceptance for these overlays remains pending.

The #935 removal of two obsolete Champions' Guild stair approaches is also
reconciled. Applying our local fixes to the old baseline made those rows duplicate
the valid inside-guild approaches. The exporter now drops a corrected row when
an identical original row already exists. The graph keeps one edge per direction,
between `(3188,3358,0)` and `(3188,3354,1)`, at cost 6. The other local corrections
are preserved. All five files regenerate byte-identically from the pinned
baseline and reviewed endpoint `2fb49e8a2a6f40878d7d68e4567eab09fe24a640` with our
overlays. This is exported-data agreement, not an overall implementation or
live-acceptance checkpoint. Revision-289 cache routes validate both directions.

`minQuestPoints` is a numeric requirement on graph edges and guild crossings;
route-state JSON uses `quest_points`, defaulting to zero when omitted from a
supplied state. The crossing executor also checks the current quest points.
`retryOnGameMessage` allows bounded retries after a fresh failure message, with
`landingTile` requiring an exact failure landing before retry. The reviewed
message patterns are literal phrases matched without regard to case; arbitrary
regular expressions are not supported by the Python executor.

`NavGraphJson` decodes graph files separately from graph indexing. It preserves
required fields, contextual teleport costs, and the walkability check before
optional edge metadata is decoded. Graph points use objects with an optional
`level` defaulting to zero. Route requests instead require `[x, z, level]` arrays;
the navigation types serialize route results as objects. These formats are
intentionally separate.

rs2b0t derives its stair edges from its own engine's content. Where the 289 engine's differs, the exporter applies `STAIR_FIXES`, `EDGE_ADDITIONS` and `CROSSING_ADDITIONS`. Each was found and checked live.

The Observatory reception ladder pairs an added edge with a dialogue crossing:
the assistant's goblin warning needs continuing before the player lands in the
cavern. See [the revision-289 reproduction and validation](VALIDATION.md) for
the route, engine behavior and test evidence behind issue #56.
