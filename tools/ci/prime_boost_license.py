"""Prime the pinned Boost license from its official mirror; retain vcpkg verification."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

MIRROR = 'https://www.boost.org/LICENSE_1_0.txt'


def git_file(root, revision, path):
    return subprocess.check_output(['git', '-C', str(root), 'show', revision + ':' + path], text=True)


def pinned_asset(root, manifest):
    baseline = manifest['builtin-baseline']
    selected = json.loads(git_file(root, baseline, 'versions/baseline.json'))['default']['boost-cmake']
    version, port = selected['baseline'], selected.get('port-version', 0)
    versions = json.loads(git_file(root, baseline, 'versions/b-/boost-cmake.json'))['versions']
    tree = next(row['git-tree'] for row in versions
                if row.get('version') == version and row.get('port-version', 0) == port)
    source = git_file(root, tree, 'portfile.cmake')
    match = re.search(r'vcpkg_download_distfile\([^)]*?FILENAME\s+"boost-\$\{VERSION\}-LICENSE_1_0\.txt"'
                      r'\s+SHA512\s+([0-9a-fA-F]{128})\s*\)', source, re.DOTALL)
    if match is None or re.fullmatch(r'[0-9]+(?:\.[0-9]+){2}', version) is None:
        raise ValueError('Pinned Boost license metadata is not recognized')
    return f'boost-{version}-LICENSE_1_0.txt', match[1].lower()


def fetch_license():
    for attempt in range(3):
        try:
            with urllib.request.urlopen(MIRROR, timeout=30) as response:
                return response.read()
        except (OSError, urllib.error.URLError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def prime(downloads, filename, expected):
    target = downloads / filename
    if target.exists() and hashlib.sha512(target.read_bytes()).hexdigest() == expected:
        print('Verified cached Boost license: ' + filename)
        return
    data = fetch_license()
    if hashlib.sha512(data).hexdigest() != expected:
        raise ValueError('Official Boost license does not match the pinned vcpkg SHA512')
    downloads.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=downloads, prefix='.boost-license-', delete=False) as file:
            temporary = Path(file.name)
            file.write(data)
        temporary.replace(target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    print('Verified official mirror asset: ' + filename)


def main():
    root = Path(os.environ['VCPKG_ROOT'])
    manifest = json.loads((Path(__file__).resolve().parents[2] / 'vcpkg.json').read_text())
    try:
        filename, checksum = pinned_asset(root, manifest)
    except (KeyError, ValueError, StopIteration, subprocess.CalledProcessError) as error:
        print('::warning::Boost license prefetch skipped; normal vcpkg download remains enabled: ' + str(error))
        return
    try:
        prime(Path(os.environ.get('VCPKG_DOWNLOADS', str(root / 'downloads'))), filename, checksum)
    except (OSError, urllib.error.URLError) as error:
        print('::warning::Official Boost mirror unavailable; falling back to normal vcpkg download: ' + str(error))


if __name__ == '__main__':
    main()
