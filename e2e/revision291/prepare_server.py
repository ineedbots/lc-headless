"""Copy a local 291 engine into build/ with separate accounts, database and ports."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

REPO = Path(__file__).resolve().parents[2]


def prepare(source, target, transform_fixture=False):
    source, target = source.resolve(), target.resolve()
    if not target.is_relative_to(REPO / 'build') or target == REPO / 'build' or target.exists():
        raise ValueError('Choose a new directory beneath this checkout\'s build/ folder.')
    world = json.loads((source / 'data/config/world.json').read_text())
    if world['engine']['revision'] != 291 or world['node']['production'] or world['login']['enabled']:
        raise ValueError('Use a revision-291 local development engine with the login service disabled.')
    target.mkdir(parents=True)
    for name in ['src', 'tools', 'data']:
        shutil.copytree(source / name, target / name,
                        ignore=shutil.ignore_patterns('players', 'logs', 'dump', '.build', '.cache', '*.log'))
    for name in ['package.json', 'tsconfig.json', 'db.sqlite']:
        shutil.copy2(source / name, target / name)
    for name in ['node_modules', 'public', 'view', 'prisma']:
        if os.name == 'nt':
            link = str(target / name).replace("'", "''")
            destination = str(source / name).replace("'", "''")
            subprocess.run(['powershell', '-NoProfile', '-Command',
                            f"New-Item -ItemType Junction -Path '{link}' -Target '{destination}' | Out-Null"], check=True)
        else:
            (target / name).symlink_to(source / name, target_is_directory=True)
    world['web'].update(port=8091, managementPort=8891)
    world['node'].update(port=43691, rateLimitAddressLogin=0, rateLimitDeviceLogin=0)
    world['build'].update(srcDir=str(source.parent / 'content'), startup=False, liveReload=False)
    (target / 'data/config/world.json').write_text(json.dumps(world, indent=2) + '\n')
    provenance = {'engine_sha': subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip(),
                  'content_sha': subprocess.check_output(['git', '-C', str(source.parent / 'content'), 'rev-parse', 'HEAD'], text=True).strip(),
                  'reference': str(source), 'tick_ms': 600, 'transform_fixture': transform_fixture}
    if transform_fixture:
        app = target / 'src/app.ts'
        text = app.read_text().replace("import OnDemand from '#/engine/OnDemand.js';",
                                       "import OnDemand from '#/engine/OnDemand.js';\nimport VarPlayerType from '#/cache/config/VarPlayerType.js';")
        text = text.replace('await World.start();', 'await World.start();\n\n// Acceptance fixture: transmit placeholder transform selectors.\nVarPlayerType.get(399).transmit = true;\nVarPlayerType.get(400).transmit = true;')
        app.write_text(text, newline='\n')
    provenance['source_sha256'] = {p.relative_to(target).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                                   for p in sorted((target / 'src').rglob('*.ts'))}
    (target / 'provenance.json').write_text(json.dumps(provenance, indent=2) + '\n')
    print(target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=REPO.parent / '291server/engine')
    parser.add_argument('--target', type=Path, required=True)
    parser.add_argument('--transform-fixture', action='store_true')
    args = parser.parse_args()
    prepare(args.source, args.target, args.transform_fixture)
