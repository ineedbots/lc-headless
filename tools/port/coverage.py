"""Lists what of rs2b0t (MIT, see thirdparty/rs2b0t) the standard library doesn't have yet, by the snake_case
names of rs2b0t's exports. A name counts as ported when it appears in the stdlib or the stubs; NOT_PORTED
lists what's left out on purpose (docs/design/BotApiDesign.md §15). Run with CPython:

    python -I tools/port/coverage.py ../rs2b0t                  # the public API, index.d.ts
    python -I tools/port/coverage.py ../rs2b0t api/thieving     # each module under src/bot/api/thieving
    python -I tools/port/coverage.py ../rs2b0t --bots           # bot imports and explicit runnable-entry inventory
    python -I tools/port/coverage.py ../rs2b0t --all            # public API, modules, runtime, data and bots

It exits with 1 when something is missing, so a phase's "Done when" can run it.
"""

import os
import json
import re
import sys
import ast

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SEARCHED = ['src/Script/Stdlib', 'scripts/typings']

# Left out on purpose: rs2b0t files whose exports a headless client has no use for, by path under src/bot.
NOT_PORTED_FILES = (
    'paint/', 'panel/', 'multibox/', 'input/', 'adapter/', 'runtime/diag/', 'runtime/RenderGate.ts', 'runtime/WorkerClock.ts',
    'runtime/producers.ts', 'runtime/producerDirty.ts', 'runtime/AutoRelogin.ts', 'runtime/LoginBackoff.ts',
    'runtime/LoginCoordination.ts', 'runtime/Credentials.ts', 'runtime/WorldSwitch.ts', 'runtime/WelcomeScreen.ts',
    'runtime/ScriptRegistry.ts', 'runtime/abi.ts', 'runtime/loader.ts', 'runtime/box.ts', 'runtime/buildInfo.ts',
    'runtime/desktopStorage.ts', 'runtime/BotClient.ts', 'event/webwalk/cameraFollow.ts', 'event/webwalk/pathOverlay.ts',
    'event/webwalk/pathPaintTheme.ts', 'event/webwalk/pathScenePaint.ts', 'event/webwalk/pathPublish.ts',
    'event/webwalk/NavWorker.ts', 'api/ai/clues/cluePaint.ts',
    'event/webwalk/coverageLogic.ts', 'event/webwalk/data/navTargets.ts', 'event/webwalk/navPack.ts',
    # Browser worker pool and baked collision-pack decoder; native cache/pathfinding owns both.
    'event/webwalk/NavWorkerClient.ts', 'event/webwalk/decodeCollisionPack.ts',
)
# Left out on purpose: single names, by the module that exports them.
NOT_PORTED_NAMES = {
    'api/bank/Bank.ts': {'BackpackItem'},
    'api/inventory/Inventory.ts': {'backpackSnapshots'},
    'runtime/ScriptRunner.ts': {'ScriptRunner'},
    'runtime/BotHost.ts': {'BotHost'},
    'runtime/Scheduler.ts': {'Scheduler'},
    'runtime/ScriptContext.ts': {'ScriptAborted', 'ScriptContext'},
    'runtime/defineBot.ts': {'registerScript'},
    'data/fishingMethods.ts': {'THREE_TICK_FLY_GEAR', 'withThreeTickFlyGear'},
    'runtime/Settings.ts': {'settingOptionLabel', 'MAP_PICKER_SETTINGS_NS', 'MAP_PICKER_SETTINGS', 'LOADOUT_SETTINGS_NS', 'LOADOUT_SETTINGS', 'PRICE_BOOK_SETTINGS'},
    # The navigator here plans at once, so nearest_walkable_bank and bank_cost_for_navigator serve both.
    'api/bank/BankLocations.ts': {'nearestWalkableBankAsync', 'bankCostForFinder'},
    # rs2b0t's 289 component ids for the staff spell chooser; spell_button_com finds the buttons by shape.
    'api/combat/CombatStyleLogic.ts': {'AUTO_CHOOSE_COM', 'AUTO_TOGGLE_COM'},
    # rs2b0t's 289 modal ids for the duel screens; rs2004.duel finds each screen by its text.
    'api/duel/Duel.ts': {'DUEL_SELECT_MODAL', 'DUEL_CONFIRM_MODAL', 'DUEL_WIN_MODAL'},
    # URL query settings and saved browser loadout/price-book JSON have no headless surface.
    'index.d.ts': {'apiVersion', 'registerScript', 'cameraYaw', 'cameraPitch', 'setCameraYaw', 'onPaint',
                   'snapshotGeneration', 'snapshotReady', 'waitSnapshotAfter', 'toString', 'constructor',
                   'SettingsStore.isUrlOverride'},
    'api/namedEntries.ts': {'parseNamedEntries', 'upsertNamedEntry', 'firstFreeName'},
}


def replacements():
    """Audited exports folded into the native core, generated data or a differently shaped Python facade.

    Each entry names exact upstream exports, a local implementation and an anchor in that file. New upstream
    exports still fail the check; a missing implementation or anchor fails too. This is a name/surface audit,
    like present(), not a proof that two implementations behave identically.
    """
    with open(os.path.join(HERE, 'replacements.json'), encoding='utf-8') as f:
        rows = json.load(f)
    result = {}
    for row in rows:
        with open(os.path.join(ROOT, row['implementation']), encoding='utf-8') as f:
            source = f.read()
        if row['anchor'] not in source:
            raise ValueError(f"missing port anchor {row['implementation']}: {row['anchor']}")
        for name in row['exports']:
            key = (row['module'], name)
            if key in result:
                raise ValueError(f'duplicate replacement: {key}')
            result[key] = row['implementation']
    return result


REPLACEMENTS = replacements()


def implemented(hay, module, name):
    return present(hay, name) or (module, name) in REPLACEMENTS

EXPORT = re.compile(r'^export\s+(?:declare\s+)?(?:default\s+)?(?:async\s+)?(?:abstract\s+)?(function\*?|const|let|class|type|interface|enum)\s+([A-Za-z_0-9]+)', re.M)
IMPORT = re.compile(r"import\s+(type\s+)?\{([^}]*)\}\s+from\s+'((?:\.\./)+)([^']+)'", re.S)


def snake(name):
    """rs2b0t's name as the stdlib spells it: camelCase becomes snake_case, and CONSTANTS and CapWords classes stay."""
    if name.upper() == name or name[0].isupper():
        return name
    text = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', name)
    text = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1_\2', text)
    return text.lower()


def candidates(name):
    """The spellings a ported name may have: rs2b0t's own, snake_case, with a trailing _ for a Python keyword, and
    a CapWords facade as its lower-case object (ChatDialog is chat_dialog)."""
    lower = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', name).lower()
    return {name, snake(name), snake(name) + '_', lower}


def haystack():
    texts = []
    for base in SEARCHED:
        for folder, _, files in os.walk(os.path.join(ROOT, base)):
            for file in files:
                if file.endswith(('.py', '.pyi')):
                    with open(os.path.join(folder, file), encoding='utf-8') as f:
                        texts.append(f.read())
    return set(re.findall(r'\b[A-Za-z_][A-Za-z_0-9]*\b', '\n'.join(texts)))


def present(hay, name):
    if isinstance(hay, set):
        return any(c in hay for c in candidates(name))
    return any(re.search(r'\b' + re.escape(c) + r'\b', hay) for c in candidates(name))


def left_out(module, name=None):
    if module.startswith(NOT_PORTED_FILES):
        return True
    return name is not None and name in NOT_PORTED_NAMES.get(module, ())


def check_dts(rs2b0t, hay):
    """The public API: each export of index.d.ts, and each member of its facades and classes."""
    with open(os.path.join(rs2b0t, 'packages/rs2b0t-api/index.d.ts'), encoding='utf-8') as f:
        dts = f.read()
    missing = []
    for kind, name in EXPORT.findall(dts):
        if kind not in ('type', 'interface') and not left_out('index.d.ts', name) and not present(hay, name):
            missing.append(name)
    for block in re.finditer(r'^export (?:const|(?:abstract )?class) ([A-Za-z_0-9]+)[^{\n]*\{\n(.*?)^\};?$', dts, re.M | re.S):
        owner, body = block.group(1), block.group(2)
        for name in sorted(set(re.findall(r'^\s{4}(?:readonly |static |abstract |protected )*([a-zA-Z_][A-Za-z0-9_]*)\??\s*[(:<]', body, re.M))):
            if not left_out('index.d.ts', name) and not left_out('index.d.ts', f'{owner}.{name}') and not present(hay, name):
                missing.append(f'{owner}.{name}')
    for name in missing:
        print(f'index.d.ts: missing {name}')
    return len(missing)


def check_modules(rs2b0t, hay, paths):
    """Each module under the paths, by its exports."""
    bot = os.path.join(rs2b0t, 'src/bot')
    total = 0
    for path in paths:
        start = os.path.join(bot, path)
        if not os.path.exists(start):
            raise ValueError(f'upstream module path does not exist: {path}')
        files = [start] if os.path.isfile(start) else [os.path.join(d, f) for d, _, fs in os.walk(start) for f in fs]
        for file in sorted(files):
            module = os.path.relpath(file, bot).replace('\\', '/')
            if not module.endswith('.ts') or module.endswith('.test.ts') or left_out(module):
                continue
            with open(file, encoding='utf-8') as f:
                exports = [name for kind, name in EXPORT.findall(f.read()) if kind not in ('type', 'interface')]
            missing = [name for name in exports if not left_out(module, name) and not implemented(hay, module, name)]
            if missing:
                print(f'{module}: missing {" ".join(missing)} ({len(exports) - len(missing)} of {len(exports)} here)')
                total += len(missing)
    return total


def check_bots(rs2b0t, hay):
    """Each bundled bot, by the names it imports from outside its own folder."""
    scripts = os.path.join(rs2b0t, 'src/bot/scripts')
    total = 0
    for name in sorted(os.listdir(scripts)):
        folder = os.path.join(scripts, name)
        if not os.path.isdir(folder):
            continue
        missing = set()
        for directory, _, files in os.walk(folder):
            for file in files:
                if not file.endswith('.ts') or file.endswith('.test.ts'):
                    continue
                with open(os.path.join(directory, file), encoding='utf-8') as f:
                    source = f.read()
                for is_type, names, ups, module in IMPORT.findall(source):
                    # Two levels up leaves the bot's folder for src/bot.
                    if is_type or len(ups) < 6:
                        continue
                    module = module.replace('.js', '.ts')
                    for imported in names.split(','):
                        imported = imported.strip().split(' as ')[0].strip()
                        if not imported or imported.startswith('type ') or left_out(module, imported):
                            continue
                        if not implemented(hay, module, imported):
                            missing.add(f'{module.replace(".ts", "")}:{imported}')
        if missing:
            print(f'{name}: missing {" ".join(sorted(missing))}')
            total += 1
    return total


def bot_definition(file, seen=None):
    """Find a concrete BOT registration, including the entry file's explicit BOT re-export.

    This is a structural presence gate. Embedded runtime specs still validate imports and behavior.
    """
    seen = set() if seen is None else seen
    file = os.path.realpath(file)
    if file in seen or not os.path.isfile(file):
        return False
    seen.add(file)
    with open(file, encoding='utf-8') as source:
        tree = ast.parse(source.read(), filename=file)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'BOT' for t in node.targets):
            value = node.value
            if isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == 'define_bot':
                return {'name', 'create'} <= {kw.arg for kw in value.keywords}
        if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module and node.module.startswith('bots.'):
            if any(alias.name == 'BOT' and (alias.asname or 'BOT') == 'BOT' for alias in node.names):
                target = os.path.join(ROOT, 'scripts', *node.module.split('.')) + '.py'
                if bot_definition(target, seen):
                    return True
    return False


def check_bot_presence(rs2b0t):
    """Require an explicit disposition and concrete local registration for every upstream bot folder."""
    with open(os.path.join(HERE, 'bots.json'), encoding='utf-8') as source:
        rows = json.load(source)['bots']
    actual = {entry.name for entry in os.scandir(os.path.join(rs2b0t, 'src/bot/scripts')) if entry.is_dir()}
    reviewed = set()
    missing = 0
    for row in rows:
        name = row['upstream']
        if name in reviewed:
            raise ValueError(f'duplicate bot disposition: {name}')
        reviewed.add(name)
        if not row['entrypoints']:
            raise ValueError(f'bot has no runnable entrypoints: {name}')
        for file in row['entrypoints']:
            if not file.startswith('scripts/bots/') or '..' in file.split('/'):
                raise ValueError(f'invalid bot entrypoint: {file}')
            if not bot_definition(os.path.join(ROOT, file)):
                print(f'{name}: missing BOT registration at {file}')
                missing += 1
    for name in sorted(actual ^ reviewed):
        print(f'{name}: upstream bot inventory changed; review its disposition')
        missing += 1
    return missing


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    rs2b0t = argv[1]
    if not os.path.isfile(os.path.join(rs2b0t, 'packages/rs2b0t-api/index.d.ts')):
        raise ValueError('expected an rs2b0t checkout containing packages/rs2b0t-api/index.d.ts')
    hay = haystack()
    rest = argv[2:]
    if rest == ['--all']:
        missing = check_dts(rs2b0t, hay)
        missing += check_modules(rs2b0t, hay, ['api', 'event', 'runtime', 'data'])
        missing += check_bots(rs2b0t, hay)
        missing += check_bot_presence(rs2b0t)
    elif rest == ['--bots']:
        missing = check_bots(rs2b0t, hay)
        missing += check_bot_presence(rs2b0t)
    elif rest:
        missing = check_modules(rs2b0t, hay, rest)
    else:
        missing = check_dts(rs2b0t, hay)
    print('nothing missing' if missing == 0 else f'{missing} missing')
    return 0 if missing == 0 else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
