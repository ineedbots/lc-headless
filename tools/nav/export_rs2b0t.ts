// Exports rs2b0t's walker data (MIT, see thirdparty/rs2b0t) to data/nav as JSON, compiled the way rs2b0t's
// PathFinder.addEdges compiles it, so NavGraph reads one list of edges with their costs and requirements.
// Run once with Bun when rs2b0t's data changes, and commit the output:
//
//     bun tools/nav/export_rs2b0t.ts ../rs2b0t data/nav

import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [rs2b0tRoot, outDir] = process.argv.slice(2);
if (!rs2b0tRoot || !outDir) {
    console.error('usage: bun tools/nav/export_rs2b0t.ts <rs2b0t folder> <output folder>');
    process.exit(2);
}

const webwalk = path.resolve(rs2b0tRoot, 'src/bot/event/webwalk');
const load = (file: string) => import(pathToFileURL(path.join(webwalk, file)).href);

const { allDoorRows, allTransportRows } = await load('loadTransportGraph.ts');
const { activateTransportRows } = await load('activateStateAware.ts');
const { specialRequiresAt } = await load('specialRequires.ts');
const { edgeCostForKind, DEFAULT_EDGE_COST } = await load('geometry/edgeCosts.ts');
const { SPELL_TELEPORTS, JEWELLERY_TELEPORTS } = await load('teleportCatalog.ts');
const { SPECIAL_CROSSINGS } = await load('data/specialCrossings.ts');
const { KNOWN_DANGER_ZONES } = await load('data/dangerZones.ts');
const { BANK_LOCATIONS } = await import(pathToFileURL(path.resolve(rs2b0tRoot, 'src/bot/api/bank/BankLocations.ts')).href);
const stairs = JSON.parse(fs.readFileSync(path.join(webwalk, 'data/stairEdges.json'), 'utf8'));

// rs2b0t derives its stair edges from its own engine's content; where the 289 engine's ladder script lands a player on
// another tile, the fix found live replaces the edge's from or to tile. Each fix names the loc and its option.
const STAIR_FIXES = [
    // Black Knights' Fortress: the ladder at (3021,3510) stands at the end of the walled strip that leads to the grill,
    // and is climbed from and lands on (3022,3510); rs2b0t's edges put both outside the strip, at (3021,3512), so the
    // grill had no route (phase 16a's live run).
    { locId: 1747, locX: 3021, locZ: 3510, action: 'Climb-up', from: { x: 3022, z: 3510, level: 0 } },
    { locId: 1746, locX: 3021, locZ: 3510, action: 'Climb-down', to: { x: 3022, z: 3510, level: 0 } },
    // And the ladder at (3022,3518) up to the secret passage that leads to the hole is used from (3022,3517) on both
    // levels; rs2b0t's edges put its ends at (3021,3519) and (3021,3518), where it answers "I can't reach that!".
    { locId: 1750, locX: 3022, locZ: 3518, action: 'Climb-up', from: { x: 3022, z: 3517, level: 0 }, to: { x: 3022, z: 3517, level: 1 } },
    { locId: 1749, locX: 3022, locZ: 3518, action: 'Climb-down', from: { x: 3022, z: 3517, level: 1 }, to: { x: 3022, z: 3517, level: 0 } },
    // The Champions' Guild staircase is climbed from inside, at (3188,3358). rs2b0t's first edges end at (3187,3355), outside
    // the west wall, where it answers "I can't reach that!", so Scavvo had no route (phase 17g's live run).
    { locId: 1722, locX: 3188, locZ: 3355, action: 'Climb-up', from: { x: 3188, z: 3358, level: 0 } },
    { locId: 1723, locX: 3188, locZ: 3355, action: 'Climb-down', to: { x: 3188, z: 3358, level: 0 } },
];
for (const fix of STAIR_FIXES) {
    const stair = stairs.find((s: any) => s.locId === fix.locId && s.locX === fix.locX && s.locZ === fix.locZ && s.action === fix.action);
    if (!stair) {
        throw new Error(`stair fix for loc ${fix.locId} at (${fix.locX},${fix.locZ}) '${fix.action}' matches no edge`);
    }
    Object.assign(stair, fix.from ? { from: fix.from } : {}, fix.to ? { to: fix.to } : {});
    // A corrected older row may now equal an existing valid approach. Keep the
    // original valid row, as upstream does when removing the obsolete approach.
    if (stairs.some((other: unknown) => other !== stair && JSON.stringify(other) === JSON.stringify(stair))) {
        stairs.splice(stairs.indexOf(stair), 1);
    }
}

const DOOR_DIR: Record<string, [number, number]> = { N: [0, 1], E: [1, 0], S: [0, -1], W: [-1, 0] };
const LANDING_KINDS = new Set(['dungeon', 'portal', 'ship', 'gangplank', 'teleport', 'shortcut']);

// Leaves out what JSON can't hold (undefined) and turns RegExps into their source and flags.
const plain = (value: unknown): unknown => JSON.parse(JSON.stringify(value, (_key, v) => (v instanceof RegExp ? { pattern: v.source, flags: v.flags } : v)));

const edges: unknown[] = [];
for (const door of allDoorRows()) {
    // #1440 replaces the Yanille lockpick door with two directed actions.
    if (door.locId === 2559) continue;
    const [dx, dz] = DOOR_DIR[door.dir];
    const a = { x: door.x, z: door.z, level: door.level };
    const b = { x: door.x + dx, z: door.z + dz, level: door.level };
    const requires = specialRequiresAt(door.x, door.z, door.level);
    for (const [from, to] of [[a, b], [b, a]]) {
        edges.push({ kind: 'door', from, to, cost: DEFAULT_EDGE_COST.door, locName: door.locName, action: 'Open', locX: door.x, locZ: door.z, locId: door.locId, requires });
    }
}

// Selective #1440 overlays, so the pinned regeneration baseline remains usable.
for (const stair of stairs) {
    if (stair.locId === 1729 && stair.locX === 2620 && stair.locZ === 9562) {
        stair.from = { x: 2620, z: 9565, level: 0 };
        stair.kind = 'dungeon';
    }
    if (stair.locId === 1728 && stair.locX === 2620 && stair.locZ === 9497) stair.kind = 'dungeon';
}

const point = (x: number, z: number) => ({ x, z, level: 0 });
const northBars = point(2599, 9494);
const southBars = point(2598, 9489);
const upstream1440: any[] = [
    { from: point(2464, 4818), to: point(2858, 3378), kind: 'portal', locName: 'Portal', action: 'Use', locId: 2472, locX: 2464, locZ: 4817 },
    { from: northBars, to: southBars, kind: 'shortcut', locName: 'Monkeybars', action: 'Swing across', locId: 2321, locX: 2598, locZ: 9494,
        requires: { skills: [{ name: 'agility', level: 57 }] } },
    { from: southBars, to: northBars, kind: 'shortcut', locName: 'Monkeybars', action: 'Swing across', locId: 2321, locX: 2598, locZ: 9489 },
    { from: point(2601, 9481), to: point(2601, 9482), kind: 'shortcut', locName: 'Door', action: 'Pick Lock', locId: 2559, locX: 2601, locZ: 9482,
        requires: { skills: [{ name: 'thieving', level: 82 }], items: [{ name: 'Lockpick', count: 1 }] } },
    { from: point(2601, 9482), to: point(2601, 9481), kind: 'door', locName: 'Door', action: 'Open', locId: 2559, locX: 2601, locZ: 9482 },
];
for (const [x, z, dx, dz] of [[3030, 3852, 1, 0], [3083, 3833, 1, 0], [3115, 3859, 0, 1]]) {
    for (const direction of [-1, 1]) {
        upstream1440.push({ from: point(x - dx * direction, z - dz * direction), to: point(x + dx * direction, z + dz * direction),
            kind: 'door', locName: 'Web', action: 'Slash', locId: 733, locX: x, locZ: z });
    }
}

const transportRows = allTransportRows();
for (const overlay of upstream1440) {
    const same = (row: any) => row.locId === overlay.locId && row.action === overlay.action
        && row.from.x === overlay.from.x && row.from.z === overlay.from.z && row.from.level === overlay.from.level
        && row.to.x === overlay.to.x && row.to.z === overlay.to.z && row.to.level === overlay.to.level;
    if (!transportRows.some(same)) transportRows.push(overlay);
}

for (const edge of activateTransportRows([...transportRows, ...stairs])) {
    if (edge.disabledReason || edge.blacklist === true) {
        continue;
    }
    const dx = edge.to.x - edge.from.x;
    const dz = edge.to.z - edge.from.z;
    const midpointDoor = edge.kind === 'door' && (Math.abs(dx) === 2 || Math.abs(dz) === 2) && dx % 2 === 0 && dz % 2 === 0;
    const base = edge.requires ?? specialRequiresAt(edge.from.x, edge.from.z, edge.from.level);
    const requires = /^slash$/i.test(edge.action) && /web/i.test(edge.locName) ? { ...(base ?? {}), slashTool: true } : base;
    edges.push({
        kind: edge.kind,
        from: edge.from,
        to: edge.to,
        cost: edgeCostForKind(edge.kind),
        locName: edge.locName,
        action: edge.action,
        locX: edge.locX ?? (midpointDoor ? edge.from.x + dx / 2 : edge.from.x),
        locZ: edge.locZ ?? (midpointDoor ? edge.from.z + dz / 2 : edge.from.z),
        locId: edge.locId,
        openLocId: edge.openLocId,
        toLevel: edge.to.level !== edge.from.level ? edge.to.level : undefined,
        // 289's gertrudefence exact move ends on the loc tile when entering, one tile
        // south of the graph's walkable waypoint. Waiting for 3494 retries the fence and exits.
        toTile: edge.locName === 'Broken fence' && edge.to.x === 3305 && edge.to.z === 3494
            ? { x: 3305, z: 3493 }
            : LANDING_KINDS.has(edge.kind) ? { x: edge.to.x, z: edge.to.z } : undefined,
        acceptAnyLanding: edge.kind === 'portal' || edge.kind === 'teleport' ? true : undefined,
        requires
    });
}

// Edges rs2b0t's data lacks, found live on the 289 engine.
const EDGE_ADDITIONS = [
    // Observatory: the reception ladder is disabled upstream as "behind a runtime guard", but 289 only asks the
    // assistant's goblin warning before `oploc1,obs_dungeonladderdown` jumps to 0_37_147_52_51. Pair it with the
    // dialogue crossing below so a world walk can reach the cavern and telescope, as checked live for issue #56.
    { kind: 'dungeon', from: { x: 2444, z: 3192, level: 0 }, to: { x: 2420, z: 9459, level: 0 }, cost: edgeCostForKind('dungeon'), locName: 'Ladder', action: 'Climb-down', locX: 2444, locZ: 3191, locId: 2187, toTile: { x: 2420, z: 9459 } },
    // Shilo Village: the quest ends at the dolmen in Bervirius' tomb, whose only way out is the climbing rocks
    // (`oploc1,zqhandholds` teleports a climber to 0_43_46_12_32 and steps them east), so the retreat to a bank and
    // the next quest in the queue had no route out of it (phase 17d's live run).
    { kind: 'dungeon', from: { x: 2764, z: 9376, level: 0 }, to: { x: 2765, z: 2976, level: 0 }, cost: edgeCostForKind('dungeon'), locName: 'Climbing rocks', action: 'Climb', locX: 2765, locZ: 9376, locId: 2236, toTile: { x: 2765, z: 2976 } },
    // Elemental Workshop: the quest ends down the spiral stairs, which `oploc1,elemental_workshop_spiralstairs` climbs
    // to 0_42_54_21_41, so the retreat to a bank and the next quest in the queue had no route out (phase 17f's live run).
    { kind: 'dungeon', from: { x: 2716, z: 9888, level: 0 }, to: { x: 2709, z: 3497, level: 0 }, cost: edgeCostForKind('dungeon'), locName: 'Staircase', action: 'Climb-up', locX: 2714, locZ: 9887, locId: 3416, toTile: { x: 2709, z: 3497 } },
    // The stairs land in the room behind the odd looking wall, which `open_and_close_double_door2` opens from inside
    // with a Push; only the way in needs the key.
    { kind: 'door', from: { x: 2709, z: 3496, level: 0 }, to: { x: 2709, z: 3495, level: 0 }, cost: edgeCostForKind('door'), locName: 'Odd looking wall', action: 'Push', locX: 2709, locZ: 3495, locId: 3391, toTile: { x: 2709, z: 3495 } },
];
edges.push(...EDGE_ADDITIONS);

// Selective #935 overlays, retained when regenerating the older pinned baseline.
for (const edge of edges) {
    const row = edge as { locX?: number; locZ?: number; from: { level: number }; requires?: object };
    if (row.locX === 3191 && row.locZ === 3363 && row.from.level === 0) {
        row.requires = { ...(row.requires ?? {}), minQuestPoints: 32 };
    }
}

const QUEST_POINT_CROSSINGS = [true, false].map(entering => ({
    x: 3191, z: 3363, level: 0, locName: 'Door', action: 'Open',
    toTile: { x: 3191, z: entering ? 3362 : 3363, level: 0 },
    arrivalRadius: 0, exactApproach: true, minQuestPoints: 32,
    settleDialogueAfterArrival: entering,
    label: entering ? "Champions' Guild entrance" : "Champions' Guild exit"
}));

const RETRY_LANDINGS = new Map([
    ['Brimhaven Dungeon stepping stones south', { x: 2648, z: 9562, level: 0 }],
    ['Brimhaven Dungeon stepping stones north', { x: 2648, z: 9557, level: 0 }],
    ['Brimhaven Dungeon log balance east', { x: 2681, z: 9507, level: 0 }],
    ['Brimhaven Dungeon log balance west', { x: 2688, z: 9508, level: 0 }]
]);

const write = (name: string, value: unknown) => {
    const text = JSON.stringify(plain(value));
    fs.writeFileSync(path.join(outDir, name), text + '\n');
    console.log(`${name}: ${Array.isArray(value) ? value.length + ' entries, ' : ''}${(text.length / 1024).toFixed(0)} KB`);
};

if (!fs.existsSync(outDir)) {
    fs.mkdirSync(outDir, { recursive: true });
}
// rs2b0t 9db30740. Both Castle Wars waiting rooms exit through the portal to the lobby.
for (const [locId, x, z] of [[4389, 2374, 9486], [4390, 2424, 9529]]) {
    if (!edges.some(edge => (edge as { locId?: number }).locId === locId && (edge as { action?: string }).action === 'Exit')) {
        edges.push({
            kind: 'portal', from: { x, z: z - 1, level: 0 }, to: { x: 2441, z: 3090, level: 0 },
            cost: edgeCostForKind('portal'), locName: 'Portal', action: 'Exit', locX: x, locZ: z, locId,
            toTile: { x: 2441, z: 3090 }, acceptAnyLanding: true
        });
    }
}
write('edges.json', edges);
write('teleports.json', [...SPELL_TELEPORTS, ...JEWELLERY_TELEPORTS]);
// Crossings rs2b0t's table lacks, found live on the 289 engine.
const CROSSING_ADDITIONS = [
    // Continue the assistant's warning while descending; completed quests skip it and land at the same tile.
    { x: 2444, z: 3192, level: 0, locName: 'Ladder', action: 'Climb-down', dialogue: { choose: [] }, toTile: { x: 2420, z: 9459, level: 0 }, label: 'Observatory reception ladder' },
    // Black Knights' Fortress: a fortress guard stops anyone entering the knights' banquet hall from the west, and only
    // lets them through on this answer. The hall is the only way to the ladder up to the hole (phase 16a's live run).
    { x: 3020, z: 3515, level: 0, locName: 'Door', action: 'Open', dialogue: { choose: ["I don't care. I'm going in anyway."] }, label: "Black Knights' Fortress banquet hall" },
    // Shilo Village: the climb out of Bervirius' tomb is an Agility roll, and a fall drops the climber back beside it.
    { x: 2764, z: 9376, level: 0, locName: 'Climbing rocks', action: 'Climb', toTile: { x: 2765, z: 2976, level: 0 }, arrivalRadius: 2, retryOnGameMessage: { message: { pattern: 'you fall!', flags: 'i' }, attempts: 4, reason: 'Agility roll failed' }, label: "Bervirius' tomb climbing rocks (phase 17d)" },
];
const reviewedCrossings = [
    ...SPECIAL_CROSSINGS.filter(crossing => !(crossing.x === 3191 && crossing.z === 3363 && crossing.level === 0)),
    ...QUEST_POINT_CROSSINGS, ...CROSSING_ADDITIONS
].map(crossing => {
    const landingTile = RETRY_LANDINGS.get(crossing.label);
    return landingTile && crossing.retryOnGameMessage
        ? { ...crossing, retryOnGameMessage: { ...crossing.retryOnGameMessage, landingTile } }
        : crossing;
});
write('crossings.json', reviewedCrossings);
write('danger_zones.json', KNOWN_DANGER_ZONES);
write('banks.json', BANK_LOCATIONS.map((bank: { tile: { x: number; z: number; level: number }; approach?: { x: number; z: number; level: number } }) => ({
    ...bank,
    tile: { x: bank.tile.x, z: bank.tile.z, level: bank.tile.level },
    approach: bank.approach ? { x: bank.approach.x, z: bank.approach.z, level: bank.approach.level } : undefined
})));
