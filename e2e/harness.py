"""Shared local-server live acceptance launcher (CPython 3.12+)."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import time
import urllib.request

REPO = Path(__file__).resolve().parents[1]


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def git_sha(directory):
    return subprocess.check_output(['git', '-C', str(directory), 'rev-parse', 'HEAD'], text=True).strip()


def server_sha(directory):
    provenance = directory / 'provenance.json'
    if provenance.exists():
        return read_json(provenance)['engine_sha']
    return git_sha(directory)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def script_hashes(folder):
    return {path.relative_to(folder).as_posix(): digest(path) for path in sorted(folder.rglob('*.py'))}


def public_key(server):
    script = "const fs=require('node:fs'),c=require('node:crypto'); const k=c.createPublicKey(fs.readFileSync(process.argv[1])).export({format:'jwk'}); console.log(JSON.stringify({rsaModulus:'0x'+Buffer.from(k.n,'base64url').toString('hex'),rsaExponent:'0x'+Buffer.from(k.e,'base64url').toString('hex')}));"
    # World.ts decrypts with this file; a separately exported public.pem can be stale.
    # createPublicKey exports only n/e. Private key material never enters the run artifacts.
    return json.loads(subprocess.check_output(['node', '-e', script, str(server / 'data/config/private.pem')], text=True))


def validate_fresh(server, run_dir, prefix, suite):
    if not re.fullmatch(r'[a-z][a-z0-9]{0,9}', prefix):
        raise ValueError('Prefix must be 1-10 lowercase letters/digits, starting with a letter.')
    if run_dir.exists():
        raise ValueError(f'Run directory already exists: {run_dir}. Use a fresh directory and prefix.')
    if run_dir == REPO / 'build' or not run_dir.is_relative_to(REPO / 'build'):
        raise ValueError('Run directory must be beneath this checkout\'s ignored build/ folder.')
    validate_characters(server, prefix, suite)


def validate_characters(server, prefix, suite):
    world = read_json(server / 'data/config/world.json')
    if world['node']['production'] or world['login']['enabled']:
        raise ValueError('Use the local development server with production=false and login.enabled=false.')
    if suite['members'] and world['node'].get('members') is False:
        raise ValueError('These quests require members content on the local server.')
    for case in suite['cases']:
        name = prefix + case
        if list((server / 'data/players').glob(f'*/{name}.sav')):
            raise ValueError(f'Scratch character already exists: {name}. Choose a new prefix.')


def prepare(args, suite):
    server = args.server_dir.resolve()
    run_dir = args.run_dir.resolve()
    client = args.client.resolve()
    prefix = args.prefix or suite['prefix'] + secrets.token_hex(3)
    validate_fresh(server, run_dir, prefix, suite)
    for path in [client, args.cache_dir.resolve(), args.nav_dir.resolve(), server / 'src/app.ts']:
        if not path.exists():
            raise ValueError(f'Required path is missing: {path}')
    batches = case_batches(list(suite['cases']), suite)
    login = dict(public_key(server), revision=suite.get('revision', 289), lowMemory=True)
    manifest = {'version': 1, 'repo': str(REPO), 'server': str(server), 'client': str(client),
                'client_sha': git_sha(REPO), 'engine_sha': server_sha(server), 'binary_sha256': digest(client),
                'tick_ms': 600, 'infinite_run': not args.natural_run, 'prefix': prefix,
                'suite': suite['name'], 'revision': suite.get('revision', 289), 'batches': batches, 'accounts': {case: prefix + case for case in suite['cases']}}
    if (server / 'provenance.json').exists():
        manifest['server_provenance'] = read_json(server / 'provenance.json')
    run_dir.mkdir(parents=True)
    for folder in ['accounts', 'seed-accounts', 'scripts', 'sessions']:
        (run_dir / folder).mkdir()
    shutil.copytree(REPO / 'scripts/bots', run_dir / 'scripts/bots', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    for path in (REPO / 'e2e/scripts').glob('*.py'):
        shutil.copy2(path, run_dir / 'scripts' / path.name)
    for path in suite['scripts'].glob('*.py'):
        shutil.copy2(path, run_dir / 'scripts' / path.name)
    manifest['scripts_sha256'] = script_hashes(run_dir / 'scripts')
    config = {'server': {'transport': suite.get('transport', 'ws'), 'host': '127.0.0.1', 'port': args.server_port, 'origin': 'http://localhost'},
              'login': login, 'client': {'cacheDirectory': str(args.cache_dir.resolve()),
                                        'navDirectory': str(args.nav_dir.resolve()), 'logLevel': 'info'},
              'scripting': {'scriptsDirectory': str(run_dir / 'scripts'), 'accountsDirectory': str(run_dir / 'accounts'),
                            'progressDirectory': str(run_dir / 'progress'), 'fleetDatabasePath': str(run_dir / 'fleet.sqlite'),
                            'loginIntervalSeconds': 3, 'callTimeoutMs': 30000, 'connectAttempts': 10,
                            'minRetryDelaySeconds': 3, 'maxRetryDelaySeconds': 30, 'reloginDelaySeconds': 60,
                            'accountDataLogEnabled': True, 'experienceLogEnabled': True, 'bankLogEnabled': True,
                            'inventoryLogEnabled': True, 'equipmentLogEnabled': True},
              'http': {'host': '127.0.0.1', 'port': args.operator_port}}
    if suite.get('fetch_crcs'):
        config['server']['crcPort'] = suite.get('crc_port', args.server_port)
    if 'world' in suite:
        config['server']['world'] = suite['world']
    write_json(run_dir / 'client.json', config)
    for case, name in manifest['accounts'].items():
        settings = suite['settings'](case, prefix)
        settings.update({'e2e_case': case, 'e2e_infinite_run': not args.natural_run})
        account = {'username': name, 'password': secrets.token_hex(8), 'randomEvents': suite.get('random_events', True), 'stallMinutes': 25,
                   'runAuto': True, 'script': {'file': suite.get('entry', 'live_quester.py'), 'progressReportMinutes': 1,
                   'settings': {suite.get('bot_name', 'AIOQuester'): settings}}}
        write_json(run_dir / 'accounts' / f'{name}.jsonc', account)
        account['randomEvents'] = False
        account['script'] = {'file': 'seed.py', 'settings': suite.get('seed_settings', lambda key: {'kind': key})(case)}
        write_json(run_dir / 'seed-accounts' / f'{name}.jsonc', account)
    write_json(run_dir / 'manifest.json', manifest)
    print(f'Prepared {run_dir}\nAccounts: {", ".join(manifest["accounts"].values())}\nNext: {sys.argv[0]} seed --run-dir {run_dir}')


def log_result(line, marker):
    payload = line.split(marker, 1)[1].lstrip()
    row, end = json.JSONDecoder().raw_decode(payload)
    suffix = payload[end:].strip()
    if suffix and not re.fullmatch(r'\[[^\[\]\r\n]+:\d+\]', suffix):
        raise ValueError('Unexpected text after ' + marker.strip() + ' result.')
    return row


def results(text, marker, expected):
    found = {}
    for line in text.splitlines():
        if marker in line:
            row = log_result(line, marker)
            found[row['case']] = row
    for case, name in expected.items():
        row = found.get(case)
        if row is None or row.get('passed') is not True or row.get('name', '').lower() != name:
            raise ValueError(f'{case}: missing or failed {marker.strip()} result. Inspect the session logs.')
    return found


def request_shutdown(process, port, names):
    if process.poll() is not None:
        return
    base = f'http://127.0.0.1:{port}/api/v1'
    try:
        with urllib.request.urlopen(base + '/status', timeout=3) as response:
            state = json.load(response)
        if {row['name'] for row in state['accounts']} != set(names):
            raise ValueError('Operator listener belongs to a different account set; refusing its quit command.')
        request = urllib.request.Request(base + '/console/commands', data=b'{"command":"quit"}',
                                         headers={'Content-Type': 'application/json'}, method='POST')
        with urllib.request.urlopen(request, timeout=3):
            pass
        process.wait(timeout=45)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(f'Graceful shutdown unavailable: {error}', file=sys.stderr)
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def case_batches(cases, suite):
    groups = suite.get('groups') or [list(suite['cases'])[i:i + 16] for i in range(0, len(suite['cases']), 16)]
    flattened = [case for group in groups for case in group]
    if len(flattened) != len(set(flattened)) or set(flattened) != set(suite['cases']):
        raise ValueError('Suite groups must cover every case exactly once.')
    if len(cases) != len(set(cases)) or not set(cases).issubset(flattened):
        raise ValueError('Selected cases must be unique suite cases.')
    batches = [[case for case in group if case in cases] for group in groups]
    batches = [group for group in batches if group]
    if any(len(group) > 16 for group in batches):
        raise ValueError('A client supports at most 16 accounts.')
    for pair in suite.get('partners', []):
        selected = [case for case in pair if case in cases]
        if len(selected) == 2 and not any(set(selected).issubset(group) for group in batches):
            raise ValueError('Gang partners must share a client process.')
    return batches


def run_clients(args, suite, manifest, run_dir, session, cases, client, seeding):
    batches = case_batches(cases, suite)
    original = read_json(run_dir / 'client.json')
    base_port = args.operator_port or original['http']['port']
    if not 1 <= base_port <= 65535 - len(batches) + 1:
        raise ValueError('Operator port range is invalid.')
    children = []
    deadline = time.monotonic() + args.timeout_minutes * 60
    with ExitStack() as resources:
        try:
            for index, batch in enumerate(batches):
                folder = session if len(batches) == 1 else session / ('batch-' + str(index + 1))
                folder.mkdir(exist_ok=True)
                account_dir = folder / 'accounts'
                account_dir.mkdir()
                expected = {case: manifest['accounts'][case] for case in batch}
                for name in expected.values():
                    shutil.copy2(run_dir / ('seed-accounts' if seeding else 'accounts') / f'{name}.jsonc', account_dir)
                config = read_json(run_dir / 'client.json')
                config['scripting']['accountsDirectory'] = str(account_dir)
                config['scripting']['fleetDatabasePath'] = str(folder / 'fleet.sqlite')
                config['client']['logFile'] = str(folder / 'client.log')
                config['http']['port'] = base_port + index
                write_json(folder / 'client.json', config)
                write_json(folder / 'version.json', {'client_sha': git_sha(REPO), 'engine_sha': server_sha(Path(manifest['server'])),
                                                    'binary_sha256': digest(client), 'scripts_sha256': script_hashes(run_dir / 'scripts'), 'cases': batch})
                print(f'Batch {index + 1}: {len(batch)} accounts, operator port {base_port + index}\nLog: {folder / "client.log"}', flush=True)
                log = resources.enter_context((folder / 'console.log').open('w', encoding='utf-8'))
                process = subprocess.Popen([str(client), str(folder / 'client.json')], cwd=REPO, stdout=log,
                                           stderr=subprocess.STDOUT, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                children.append((process, config['http']['port'], expected, folder))
            for process, port, expected, folder in children:
                code = process.wait(timeout=max(0, deadline - time.monotonic()))
                if code != 0:
                    raise ValueError(f'Client exited with {code}; not a pass. Inspect {folder}')
        except (KeyboardInterrupt, subprocess.TimeoutExpired):
            raise ValueError(f'Run interrupted or timed out; not a pass. Inspect {session}') from None
        finally:
            for process, port, expected, folder in children:
                if process.poll() is None:
                    request_shutdown(process, port, expected.values())
    found = {}
    marker = 'E2E_SEEDED ' if seeding else 'E2E_RESULT '
    for process, port, expected, folder in children:
        rows = results((folder / 'client.log').read_text(encoding='utf-8'), marker, expected)
        write_json(folder / 'results.json', rows)
        found.update(rows)
    return found


def execute(args, suite):
    run_dir = args.run_dir.resolve()
    manifest = read_json(run_dir / 'manifest.json')
    if manifest['repo'] != str(REPO):
        raise ValueError('Run belongs to a different checkout. Prepare a fresh run here.')
    if manifest.get('suite', 'phase17g') != suite['name']:
        raise ValueError('Run belongs to a different e2e suite.')
    seeded = run_dir / 'seed-complete.json'
    seeding = args.command == 'seed'
    if seeding:
        validate_characters(Path(manifest['server']), manifest['prefix'], suite)
        if (run_dir / 'seed-started').exists():
            raise ValueError('Seeding was already attempted. Prepare fresh characters instead of reseeding progress.')
        with (run_dir / 'seed-started').open('x', encoding='utf-8') as file:
            file.write('Seeding is one-shot. A failed seed requires fresh characters.\n')
        cases = list(suite['cases'])
    else:
        if not seeded.exists():
            raise ValueError('Seed must finish successfully before a quest run.')
        cases = args.cases or list(suite['cases'])
    client = args.client.resolve() if args.client else Path(manifest['client'])
    expected = {case: manifest['accounts'][case] for case in cases}
    session = run_dir / 'sessions' / (time.strftime('%Y%m%dT%H%M%S') + '-' + args.command + '-' + secrets.token_hex(2))
    session.mkdir()
    print(f'Session: {session}', flush=True)
    found = run_clients(args, suite, manifest, run_dir, session, cases, client, seeding)
    write_json(session / 'results.json', found)
    if seeding:
        write_json(seeded, found)
    print(f'PASS: {", ".join(expected.values())}. All selected accounts logged out cleanly.')


def main(suite):
    parser = argparse.ArgumentParser(description='Prepare and execute ' + suite['name'] + ' on local revision ' + str(suite.get('revision', 289)) + '.')
    commands = parser.add_subparsers(dest='command', required=True)
    setup = commands.add_parser('prepare', help='Create a fresh local-only run and scratch accounts.')
    setup.add_argument('--run-dir', type=Path, required=True)
    setup.add_argument('--server-dir', type=Path, default=REPO.parent / (str(suite.get('revision', 289)) + 'server') / 'engine')
    setup.add_argument('--prefix', help='Fresh lowercase prefix; default is random.')
    setup.add_argument('--client', type=Path, default=REPO / ('build/windows-msvc/Release/Rs2004Headless.exe' if sys.platform == 'win32' else 'build/linux-clang/Release/Rs2004Headless'))
    setup.add_argument('--cache-dir', type=Path, default=REPO.parent / '291server/engine/data/pack' if suite.get('revision') == 291 else REPO / 'data/cache')
    setup.add_argument('--nav-dir', type=Path, default=REPO / 'data/nav')
    setup.add_argument('--server-port', type=int, default=80)
    setup.add_argument('--operator-port', type=int, default=8091)
    setup.add_argument('--natural-run', action='store_true', help='Omit the per-character infinite-run command.')
    for command in ['seed', 'run']:
        sub = commands.add_parser(command)
        sub.add_argument('--run-dir', type=Path, required=True)
        sub.add_argument('--client', type=Path, help='Use a rebuilt executable when resuming saved quest progress.')
        sub.add_argument('--operator-port', type=int)
        sub.add_argument('--timeout-minutes', type=float, default=240)
        if command == 'run':
            sub.add_argument('--cases', nargs='+', choices=suite['cases'], help='Run only these unfinished cases; keep gang partners together.')
    args = parser.parse_args()
    try:
        if args.command == 'prepare':
            prepare(args, suite)
        else:
            execute(args, suite)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f'ERROR: {error}', file=sys.stderr)
        return 1
    return 0
