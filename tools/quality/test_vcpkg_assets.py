"""Keep the CI download workaround pinned, verified and independent of the client."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import urllib.error

SPEC = importlib.util.spec_from_file_location('prime_boost_license',
    Path(__file__).resolve().parents[1] / 'ci/prime_boost_license.py')
assets = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(assets)
DATA = b'license fixture'
CHECKSUM = hashlib.sha512(DATA).hexdigest()


class BoostAssetTests(unittest.TestCase):
    def metadata(self):
        return [json.dumps({'default': {'boost-cmake': {'baseline': '1.92.0', 'port-version': 1}}}),
                json.dumps({'versions': [
                    {'version': '1.92.0', 'port-version': 0, 'git-tree': 'wrong'},
                    {'version': '1.92.0', 'port-version': 1, 'git-tree': 'selected'}]}),
                'vcpkg_download_distfile(BOOST_LICENSE URLS "upstream" '
                'FILENAME "boost-${VERSION}-LICENSE_1_0.txt" SHA512 ' + CHECKSUM.upper() + ')']

    def test_filename_and_hash_follow_the_exact_pinned_port_version(self):
        with mock.patch.object(assets, 'git_file', side_effect=self.metadata()) as git:
            self.assertEqual(assets.pinned_asset(Path('vcpkg'), {'builtin-baseline': 'pin'}),
                             ('boost-1.92.0-LICENSE_1_0.txt', CHECKSUM))
        self.assertEqual(git.call_args.args[1:], ('selected', 'portfile.cmake'))

    def test_unrecognized_license_metadata_is_rejected(self):
        fixture = self.metadata()
        fixture[-1] = 'a different port layout'
        with mock.patch.object(assets, 'git_file', side_effect=fixture):
            with self.assertRaises(ValueError):
                assets.pinned_asset(Path('vcpkg'), {'builtin-baseline': 'pin'})

    def test_valid_cache_skips_the_network(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'license.txt'
            path.write_bytes(DATA)
            with mock.patch.object(assets, 'fetch_license') as fetch:
                assets.prime(Path(folder), path.name, CHECKSUM)
            fetch.assert_not_called()

    def test_verified_download_replaces_invalid_cache_and_cleans_temporary_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'license.txt'
            path.write_bytes(b'invalid')
            with mock.patch.object(assets, 'fetch_license', return_value=DATA):
                assets.prime(Path(folder), path.name, CHECKSUM)
            self.assertEqual(path.read_bytes(), DATA)
            self.assertEqual(list(Path(folder).iterdir()), [path])

    def test_hash_mismatch_never_publishes_or_overwrites_an_asset(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'license.txt'
            path.write_bytes(b'previous')
            with mock.patch.object(assets, 'fetch_license', return_value=b'wrong'):
                with self.assertRaises(ValueError):
                    assets.prime(Path(folder), path.name, CHECKSUM)
            self.assertEqual(path.read_bytes(), b'previous')
            self.assertEqual(list(Path(folder).iterdir()), [path])

    def test_network_failure_keeps_cache_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(assets, 'fetch_license', side_effect=urllib.error.URLError('503')):
                with self.assertRaises(urllib.error.URLError):
                    assets.prime(Path(folder), 'license.txt', CHECKSUM)
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_network_attempts_are_bounded(self):
        with mock.patch.object(assets.urllib.request, 'urlopen', side_effect=urllib.error.URLError('503')) as fetch:
            with mock.patch.object(assets.time, 'sleep') as sleep:
                with self.assertRaises(urllib.error.URLError):
                    assets.fetch_license()
        self.assertEqual(fetch.call_count, 3)
        self.assertEqual(sleep.call_args_list, [mock.call(1), mock.call(2)])


if __name__ == '__main__':
    unittest.main()
