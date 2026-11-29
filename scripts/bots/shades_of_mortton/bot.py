"""Ported from rs2b0t's src/bot/scripts/ShadesOfMortton/ShadesOfMortton.ts (MIT, see thirdparty/rs2b0t)."""

from bots.shades_of_mortton.settings import SHADES_SETTINGS
from rs2004.execution import event_signal

from rs2004.catalogs import sustain
from rs2004.catalogs.record import Record

__all__ = ['ShadesOfMortton']

from rs2004.mortton.data import SHADE_TIERS, spendable_silver_keys
from bots.shades_of_mortton.combat import CombatSupport
from bots.shades_of_mortton.expedition import Expedition
from bots.shades_of_mortton.loot import LootProcessor
from bots.shades_of_mortton.shop import MorttonShop, note_id
from rs2004.mortton.minigame import Minigame
from bots.shades_of_mortton.policy import FOOD, oil_doses
from bots.shades_of_mortton.supply import counts, held, Supplies
from bots.shades_of_mortton.temple import Temple


class ShadesOfMortton(LoopingBot):
    status = 'Checking prerequisites'
    activity = 'prepare'
    cycles = 0
    _failures = 0
    _died = False
    _needs_bank = False
    _resupply_reason = ''
    _prayer = True
    _alch = False
    _expedition = None

    def __init__(self):
        self._supply = Supplies(lambda message: self.log(message))
        self._temple = Temple(self._supply, lambda: self._combat.maintain())
        self._combat = CombatSupport(self._supply, lambda: self._prayer)
        self._loot = LootProcessor(self._supply)
        self._shop = MorttonShop(self._supply, lambda: self._temple.ensure_access())
        self._minigame = Minigame(lambda message: self.log(message), lambda: self._combat.maintain())

    @property
    def burns(self):
        return self._minigame.stats.burned

    @property
    def chests(self):
        return self._minigame.stats.chests

    def on_start(self):
        self._prayer = self.settings.bool('prayer_potions', True)
        self._alch = self.settings.bool('high_alchemy', False)
        yield from execution.delay_until(lambda: game.scene_ready(), 0)
        for skill, level in [['firemaking', 80], ['hitpoints', 50]]:
            if skills.level(skill) < level:
                raise RuntimeError(f'ShadesOfMortton requires {level} {skill}')
        for quest in ['Shades of Mortton', 'Priest in Peril']:
            yield from execution.delay_until(lambda: quests.status(quest) != 'unknown', 5000)
            if quests.status(quest) != 'complete':
                raise RuntimeError(f'Complete {quest} before running ShadesOfMortton')
        if not any([item.slot == 3 for item in equipment.items()]):
            raise RuntimeError('Equip a melee weapon and armour before running ShadesOfMortton')

        def _fn1(*_args):
            if game.ingame() and skills.effective('hitpoints') <= 0:
                self._died = True
        self.on('tick', _fn1)
        game.set_auto_retaliate(True)

        def _fn2():
            yield from self._combat.maintain()
        sustain.set(_fn2)
        self.log('Target: Fiyr shades, magic pyres and silver chests; replenishing from gathering and shops')

    def on_stop(self, reason=None):
        sustain.set(None)
        yield from self._combat.stand_down()

    def on_progress_report(self):
        return {'Status': self.status, 'Activity': self.activity, 'Cycles': self.cycles,
                'Cremations': self.burns, 'Chests': self.chests, 'Kills': self._minigame.stats.kills}

    def recovery_anchor(self):
        return Tile(3510, 3480, 0)

    def grind_targets(self):
        return [tier.name + ' Shadow' for tier in SHADE_TIERS] + [tier.name + ' Shade' for tier in SHADE_TIERS]

    def _create_expedition(self):
        return Expedition(self._supply, self._minigame, self._shop, self._combat, self._loot, Record({'prayer': self._prayer, 'alch': self._alch}), self._temple)

    def _can_resume(self):
        def total(id):
            return held(id) + held((note_id(id) if note_id(id) is not None else -1))

        fuel = total(1513) + total(3448)
        return held(590) > 0 and (held(2347) > 0 or held(3678) > 0) and total(FOOD) >= 2 and (fuel > 0 or len(spendable_silver_keys(counts())) > 0) and (len(spendable_silver_keys(counts())) > 0 or held(995) >= 500 or held(3448) > 0 or (held(1513) > 0 and oil_doses(counts()) >= 4))

    def _require_level(self, skill, level, purpose):
        if skills.level(skill) >= level:
            return True
        self.request_finish(f'Need {level} {skill} to {purpose}; stock the missing supplies in the bank to continue without gathering')
        return False

    def loop(self):
        if not game.scene_ready() or event_signal.pending():
            return
        if self._died or skills.effective('hitpoints') <= 0:
            self.request_finish('Death detected; recover equipment before restarting')
            return
        if not self._expedition and self._minigame.pending():
            self.status = 'Finishing an interrupted funeral or chest'
            _w3 = yield from self._minigame.resume()
            if not (_w3) and not event_signal.pending():
                yield from self._retry('Could not finish interrupted minigame action')
            return
        if chat_dialog.can_continue():
            yield from chat_dialog.continue_()
            return
        if not any([item.slot == 3 for item in equipment.items()]):
            self.request_finish('Melee weapon missing; recover equipment before restarting')
            return
        if not self._expedition and not self._needs_bank and self._can_resume():
            self._expedition = self._create_expedition()
            self.status = 'Preparing supplies in Mortton'
            return
        if self._expedition:
            self.status = self._expedition.description
            self.activity = self._expedition.phase
            before = (self._expedition.cycles if self._expedition.cycles is not None else 0)
            result = yield from self._expedition.step()
            self.cycles += ((self._expedition.cycles if self._expedition.cycles is not None else 0)) - before
            if result == 'continue' or event_signal.pending():
                return
            if result == 'failure':
                self.request_finish(self._expedition.reason or 'Could not finish the current action; inventory preserved')
                return
            self._resupply_reason = self._expedition.reason
            self.log(f'Resupplying: {self._resupply_reason}')
            self._expedition = None
            self._needs_bank = True
        yield from self._combat.stand_down()
        self.status = 'Restocking supplies at the bank'
        self.activity = 'bank'
        _w5 = yield from self._minigame.exit()
        _c4 = not (_w5)
        if not _c4:
            _w6 = yield from self._supply.bank()
            _c4 = not (_w6)
        if _c4:
            yield from self._retry('Could not reach the bank')
            return
        self._needs_bank = True
        stock = self._supply.stock
        needs_ashes = self._resupply_reason == 'serum ingredients exhausted' and not any([((stock.get(id) if stock.get(id) is not None else 0)) > 0 for id in [592, 1511, 1521, 1519, 1517, 1515, 1513, 3408, 3410, 3412, 3414, 3416, 3417, 3418, 3419]])
        ok = True
        _v7 = stock.get(FOOD)
        if ((_v7 if _v7 is not None else 0)) < 12:
            self.status = 'Replenishing food'
            self.activity = 'food'
            if not self._require_level('cooking', 40, 'cook more lobsters'):
                return
            _v8 = stock.get(377)
            if not ((_v8 if _v8 is not None else 0)) and not self._require_level('fishing', 40, 'catch more lobsters'):
                return
            ok = yield from self._supply.food()
        else:
            _v10 = stock.get(995)
            if ((_v10 if _v10 is not None else 0)) < 3000 and not len(spendable_silver_keys(stock)):
                self.status = 'Replenishing coins for shops'
                self.activity = 'funds'
                _v11 = stock.get(1513)
                if not ((_v11 if _v11 is not None else 0)) and not self._require_level('woodcutting', 75, 'gather magic logs to sell'):
                    return
                ok = yield from self._supply.logs(True)
            elif needs_ashes or not ((stock.get(1513) if stock.get(1513) is not None else 0)) and not ((stock.get(3448) if stock.get(3448) is not None else 0)) and not len(spendable_silver_keys(stock)):
                self.status = 'Gathering more magic logs'
                self.activity = 'logs'
                if not self._require_level('woodcutting', 75, 'gather more magic logs'):
                    return
                ok = yield from self._supply.logs()
            else:
                expedition = self._create_expedition()
                _w12 = yield from expedition.load()
                if _w12:
                    self._expedition = expedition
                    self._needs_bank = False
                    self._resupply_reason = ''
                    self._failures = 0
                    self.status = 'Preparing supplies in Mortton'
                    return
                ok = False
        if event_signal.pending():
            return
        if ok:
            self._failures = 0
            self.cycles += 1
        else:
            yield from self._retry(f'Could not complete {self.status}')

    def _retry(self, reason):
        self.log(reason)
        self._failures += 1
        if self._failures >= 8:
            self.status = reason
            self.request_finish(reason)
            return
        yield from execution.delay_ticks(20)


BOT = define_bot(
    name='ShadesOfMortton',
    description='Fiyr shades, magic pyres and silver chests with automatic key progression, temple repair and renewable supplies',
    category='Minigames',
    tags=['shades', 'mortton', 'firemaking', 'prayer', 'self-supplying'],
    settings_schema=SHADES_SETTINGS,
    create=ShadesOfMortton,
)
