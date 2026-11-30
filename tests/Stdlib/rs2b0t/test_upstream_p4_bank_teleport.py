"""P4 bank spell legality, reserves and exact rollback."""

from rs2004 import bank_teleport as travel
from rs2004.bank import bank, banking
from rs2004.game import game
from rs2004.items import inventory


def answer(value):
    def run(*args, **kwargs):
        return value
        yield
    return run


class BankWorld:
    def __init__(self):
        self.scene = Scene(Tile(3000, 3300, 0))
        self.open = True
        self.close_ok = True
        self.withdraw_ok = True
        self.reopen_ok = True
        self.cast_ok = False
        self.state = {'members': True, 'skills': {'magic': 60}, 'quests': {}, 'items': {}, 'free_slots': 28}
        self.stock = {'Law rune': 20, 'Air rune': 20, 'Fire rune': 20}
        self.ids = {'Law rune': 563, 'Air rune': 556, 'Fire rune': 554}
        self.withdrawn = []
        self.deposited = []
        self.request = None
        self.path_ok = True
        spells = []
        for name, level, x, z, runes in [('varrock', 25, 3213, 3424, [('Fire rune', 1), ('Air rune', 3), ('Law rune', 1)]),
                                        ('camelot', 45, 2757, 3478, [('Air rune', 5), ('Law rune', 1)]),
                                        ('ardougne', 51, 2661, 3301, [('Water rune', 2), ('Law rune', 2)])]:
            req = {'skills': [{'name': 'magic', 'level': level}], 'items': [{'name': n, 'count': c} for n, c in runes]}
            if name == 'ardougne':
                req['quests'] = [{'quest': 'Plague City', 'minStatus': 'complete'}]
            spells.append({'teleportId': name, 'family': 'spell', 'label': name + ' teleport',
                           'to': {'x': x, 'z': z, 'level': 0}, 'requires': req, 'origin': {'maxWildernessLevel': 20}})
        spy_on(travel, 'teleports', returns=spells)
        spy_on(travel, 'teleport_by_id', impl=lambda id: ([s for s in spells if s['teleportId'] == id] or [None])[0])
        self.hop = travel._hop(travel.bank_teleport_spec('Varrock'))
        spy_on(event_signal, 'pending', returns=False)
        spy_on(game, 'combat_level', returns=70)
        spy_on(travel, 'world_state', impl=lambda: self.state)
        spy_on(travel.skills, 'effective', returns=60)
        spy_on(bank, 'is_open', impl=lambda: self.open)
        spy_on(bank, 'count', impl=lambda name: self.stock.get(name, 0))
        spy_on(bank, 'set_note_mode', impl=answer(True))
        spy_on(bank, 'close', impl=self.close)
        spy_on(bank, 'withdraw_x', impl=self.withdraw)
        spy_on(bank, 'deposit_x_by_id', impl=self.deposit)
        spy_on(banking, 'open', impl=self.reopen)
        spy_on(travel, 'execute_teleport_hop', impl=self.cast)
        spy_on(travel.traversal, '_request', impl=self.route)

    def close(self):
        if self.close_ok:
            self.open = False
        return self.close_ok
        yield

    def reopen(self, **opts):
        self.open = self.reopen_ok
        return self.reopen_ok
        yield

    def withdraw(self, name, count):
        if not self.withdraw_ok:
            return False
        self.withdrawn.append((name, count))
        self.stock[name] -= count
        item = inventory.first(name)
        if item:
            item._fields['count'] += count
        else:
            self.scene.item(self.ids[name], name, count)
        return True
        yield

    def deposit(self, id, count):
        self.deposited.append((id, count))
        for item in self.scene.pack:
            if item.id == id:
                item._fields['count'] -= count
        self.scene.pack = [i for i in self.scene.pack if i.count > 0]
        return True
        yield

    def cast(self, hop, log):
        return self.cast_ok
        yield

    def route(self, start, to, budget, policy, teles, zones, state):
        self.request = (policy, state)
        return {'ok': self.path_ok, 'waypoints': [{'transport': self.hop}]}


def stock_and_legality():
    w = BankWorld()
    expect(travel.unlocked('Off')).to_be(False)
    expect(travel.unlocked('Varrock')).to_be(True)
    expect(travel.unlocked('Ardougne')).to_be(False)
    expect(travel.bank_teleport_supplies('Off')).to_equal([])
    expect(run_wait(travel.stock('Varrock'))).to_be(True)
    expect(inventory.count('Air rune')).to_be(3)
    expect(run_wait(travel.stock('Varrock'))).to_be(True)
    expect(len(w.withdrawn)).to_be(3)
    w.stock['Law rune'] = 0
    w.scene.take(563)
    expect(run_wait(travel.stock('Varrock'))).to_be(False)
    w.stock['Law rune'] = 20
    spy_on(inventory, 'free', returns=0)
    expect(run_wait(travel.stock('Varrock'))).to_be(False)
    expect(travel.origin_allowed(travel.bank_teleport_spec('Varrock'), Tile(3100, 3800, 0))).to_be(False)
    expect(travel.origin_allowed(travel.bank_teleport_spec('Varrock'), None)).to_be(False)


test('bank stock checks unlocks, stock and slots before topping up one unnoted cast', stock_and_legality)


def exact_rollback():
    w = BankWorld()
    w.scene.item(556, 'Air rune', 100)
    w.state['items']['Air rune'] = 100
    expect(run_wait(travel.depart(Tile(3210, 3420, 0), [{'item': 'Air rune', 'count': 110}], log=w.scene.log))).to_be(True)
    expect('varrock' in w.request[0]['allow_teleport_ids']).to_be(True)
    expect(w.request[1]['items']['Air rune']).to_be(110)
    expect(w.withdrawn).to_equal([('Fire rune', 1), ('Air rune', 3), ('Law rune', 1)])
    expect(inventory.count('Air rune')).to_be(100)
    expect(w.deposited).to_equal([(554, 1), (556, 3), (563, 1)])
    expect(w.open).to_be(False)


test('failed cast rolls back only temporary runes and preserves carried activity reserves', exact_rollback)


def depart_modes(mode):
    def check():
        w = BankWorld()
        if mode == 'near':
            destination = Tile(3001, 3300, 0)
        else:
            destination = Tile(3210, 3420, 0)
        if mode == 'no-stock':
            w.stock = {}
        if mode == 'reserve':
            keep = [{'item': 'Air rune', 'count': 100}]
        else:
            keep = []
        if mode == 'no-path':
            w.path_ok = False
        if mode == 'no-hop':
            w.hop = {'kind': 'walk'}
        if mode == 'withdraw-refused':
            w.withdraw_ok = False
        if mode == 'close-refused':
            w.close_ok = False
        if mode == 'reopen-refused':
            w.reopen_ok = False
        if mode == 'success':
            w.cast_ok = True
        expect(run_wait(travel.depart(destination, keep, log=w.scene.log))).to_be(mode not in ['close-refused', 'reopen-refused'])
        if mode in ['near', 'no-stock', 'reserve', 'no-path', 'no-hop']:
            expect(w.withdrawn).to_equal([])
        if mode == 'success':
            expect(w.deposited).to_equal([])
    return check


for mode in ['near', 'no-stock', 'reserve', 'no-path', 'no-hop', 'withdraw-refused', 'close-refused', 'reopen-refused', 'success']:
    test('departure fallback: ' + mode, depart_modes(mode))


def casting():
    w = BankWorld()
    expect(run_wait(travel.cast('Off', w.scene.log))).to_be(False)
    expect(run_wait(travel.cast('Varrock', w.scene.log))).to_be(False)
    run_wait(travel.stock('Varrock'))
    w.scene.at = Tile(3213, 3424, 0)
    expect(run_wait(travel.cast('Varrock', w.scene.log))).to_be(False)
    w.scene.at = Tile(3100, 3800, 0)
    expect(run_wait(travel.cast('Varrock', w.scene.log))).to_be(False)
    def walk(dest, **opts):
        expect(opts['policy']['use_teleports']).to_be(False)
        return w.scene._walk(dest)
    spy_on(travel.traversal, 'walk_resilient', impl=walk)
    w.scene.walk_ok = False
    expect(run_wait(travel.cast('Varrock', w.scene.log, True))).to_be(False)
    w.scene.walk_ok = True
    w.cast_ok = True
    expect(run_wait(travel.cast('Varrock', w.scene.log, True))).to_be(True)
    expect(w.scene.at.z).to_be(3660)
    w.cast_ok = False
    expect(run_wait(travel.cast('Varrock', w.scene.log))).to_be(False)
    expect(w.scene.logged('walking to the bank')).to_be(True)


test('casts enforce origin restrictions, optionally leave deep wilderness and retain walking fallback', casting)
