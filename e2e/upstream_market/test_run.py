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


class TradeReached(Exception):
    pass


class BuyerRendezvousTests(unittest.TestCase):
    def start_buyer(self, walk_succeeds=True):
        source = Path(__file__).parent / 'scripts/live_market.py'
        tree = ast.parse(source.read_text(encoding='utf-8'))
        node = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Acceptance')
        self.tile = (2722, 3492)
        self.stand = (2725, 3491)
        self.requested = []
        self.walks = []

        def ready(*args, **kwargs):
            yield from ()
            return True

        def walk(target, **kwargs):
            self.walks.append(target)
            yield from ()
            if walk_succeeds:
                self.tile = target
            return walk_succeeds

        def open_trade(partner, log):
            self.requested.append(partner)
            distance = max(abs(a - b) for a, b in zip(self.tile, self.stand))
            self.assertLessEqual(distance, 2, 'buyer cannot request the returned maker from the bank tile')
            yield from ()
            raise TradeReached()

        namespace = {
            'LoopingBot': object, '_core': SimpleNamespace(step_time=lambda: 0),
            'ScriptActivity': lambda log: SimpleNamespace(child=None),
            'execution': SimpleNamespace(delay_ticks=ready),
            'bank': SimpleNamespace(open_nearest=ready, wait_ready=ready, set_note_mode=ready,
                                    withdraw_x_by_id=ready, close=ready),
            'chat': SimpleNamespace(say=lambda text: None),
            'traversal': SimpleNamespace(walk_resilient=walk),
            'maker': SimpleNamespace(DEFAULT_SPOT=self.stand), '_open_trade': open_trade,
        }
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), 'exec'), namespace)
        buyer = namespace['Acceptance']()
        buyer.settings = SimpleNamespace(str=lambda key, default='': 'by' if key == 'case' else 'ScratchMaker')
        buyer.log = lambda text: None
        return buyer.on_start()

    def test_buyer_returns_from_bank_before_requesting_the_maker(self):
        with self.assertRaises(TradeReached):
            list(self.start_buyer())
        self.assertEqual(self.requested, ['ScratchMaker'])
        self.assertEqual(self.walks, [self.stand])

    def test_failed_rendezvous_does_not_start_a_trade(self):
        with self.assertRaisesRegex(AssertionError, 'buyer trade rendezvous'):
            list(self.start_buyer(walk_succeeds=False))
        self.assertEqual(self.requested, [])


if __name__ == '__main__':
    unittest.main()
