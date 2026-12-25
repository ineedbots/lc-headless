"""Independent acceptance makers must admit only their generated customer."""

import ast
from pathlib import Path
from types import SimpleNamespace
import unittest


class Maker:
    def blocked(self, name):
        return name.strip().lower() in self.blacklist


class CustomerIsolationTests(unittest.TestCase):
    def test_other_acceptance_customers_are_filtered_and_existing_refusals_survive(self):
        source = Path(__file__).parent / 'scripts/live_market.py'
        tree = ast.parse(source.read_text(encoding='utf-8'))
        node = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'PairedMaker')
        namespace = {'maker': SimpleNamespace(MarketMaker=Maker,
                     same_name=lambda a, b: a.strip().lower() == b.strip().lower())}
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), 'exec'), namespace)
        ore = namespace['PairedMaker']('ScratchDumper')
        sets = namespace['PairedMaker']('ScratchBuyer')
        ore.blacklist = set()
        sets.blacklist = set()
        self.assertFalse(ore.blocked('scratchdumper'))
        self.assertFalse(sets.blocked('scratchbuyer'))
        self.assertTrue(ore.blocked('scratchbuyer'))
        self.assertTrue(sets.blocked('scratchdumper'))
        self.assertTrue(sets.blocked('Unrelated leveler buyer'))
        sets.blacklist.add('scratchbuyer')
        self.assertTrue(sets.blocked('ScratchBuyer'))


if __name__ == '__main__':
    unittest.main()
