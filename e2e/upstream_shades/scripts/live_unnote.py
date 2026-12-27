"""Native noted buyback probe; does not claim serum or expedition acceptance."""
import json
from bots.shades_of_mortton.bot import ShadesOfMortton
from rs2004.settings import SettingsBag


class Unnote(ShadesOfMortton):
    def on_start(self):
        self.case = self.settings.str('case', 'un')
        self.settings = SettingsBag({'prayer_potions': False, 'high_alchemy': False})
        yield from super().on_start()
        self.done = False

    def loop(self):
        if self.done:
            return 600
        self.done = True
        for id, target in [(379, 9), (379, 12), (1513, 5), (139, 5)]:
            self.log('PROBE before ' + str(id) + ': ' + str([(item.id, item.count) for item in inventory.items()]))
            ok = yield from self._shop.refill(id, target)
            self.log('PROBE after ' + str(id) + ': ' + str([(item.id, item.count) for item in inventory.items()]))
            assert ok and inventory.count_by_id(id) == target, 'native buyback failed for ' + str(id)
            if id == 379 and target == 12:
                # These are generated probe outputs. Verify them first, then release
                # their slots so spare notes do not consume the expedition reserve.
                yield from shop.close()
                for item in [row for row in inventory.items() if row.id == 379]:
                    before = inventory.count_by_id(379)
                    assert item.interact('Drop'), 'clear verified food output'
                    cleared = yield from execution.delay_until(lambda: inventory.count_by_id(379) < before, 5000)
                    assert cleared, 'verified food output did not clear'

        yield from shop.close()
        self.log('E2E_RESULT ' + json.dumps({'case': self.case, 'name': game.my_name(), 'passed': True, 'items': [379, 1513, 139]}))
        stop_account()
        return 600


BOT = define_bot(name='UpstreamUnnote', create=Unnote)
