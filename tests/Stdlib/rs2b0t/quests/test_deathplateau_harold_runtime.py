"""Harold acknowledges the ale and prepares a cocktail before the reliable gambling route."""

import rs2004.quests.defs.deathplateau as dp
from rs2004.quests.defs.deathplateau import harold
from rs2004.quests.engine.types import QuestSnapshot, QuestProgress


def answer(value):
    def wait(*args, **kwargs):
        return value
        yield
    return wait


def snapshot(stage=50):
    return QuestSnapshot(journal='in_progress', progress=QuestProgress(stage), inv={'coins': 101}, inv_ids={},
                         bank={}, bank_ids={}, bank_known=True, free_slots=27, tile=dp.TILE.DENULTH)


def optional_drink_planning():
    state = snapshot()
    for coins in [101, 130]:
        state.inv['coins'] = coins
        step = dp.decide(state)
        expect(step.kind).to_be('buy')
        expect(step.item).to_be('Blurberry special')
        expect(step.shop.npc).to_be('Barman')
    for coins in [1, 40]:
        state.inv['coins'] = coins
        expect(dp.decide(state).kind).to_be('wait')
    state.inv['coins'] = 0
    expect(dp.decide(state).kind).to_be('wait')
    state.inv['coins'] = 1
    state.bank_known = False
    expect(dp.decide(state).kind).to_be('scan_bank')
    state.bank_known = True
    state.bank = {'coins': 500}
    expect(dp.decide(state).kind).to_be('withdraw')
    state.bank = {}
    for drink in [dp.DEATH_ITEM.BLURBERRY_SPECIAL, dp.DEATH_ITEM.PREMADE_BLURBERRY_SPECIAL]:
        state.bank_ids = {drink.id: 1}
        state.inv['coins'] = 101
        expect(dp.decide(state).items[0]['id']).to_be(drink.id)
        state.tile = dp.TILE.HAROLD
        expect(dp.decide(state).items[0]['id']).to_be(drink.id)
        state.tile = dp.TILE.DENULTH
    state = snapshot(40)
    state.inv = {}
    state.bank_ids = {dp.DEATH_ITEM.ASGARNIAN_ALE.id: 1}
    expect(dp.decide(state).items[0]['id']).to_be(dp.DEATH_ITEM.ASGARNIAN_ALE.id)
    state = snapshot(0)
    state.inv['coins'] = dp.ALE_PRICE
    expect(dp.decide(state).kind).to_be('wait')
    state.inv['coins'] += 1
    expect(dp.decide(state).name).to_contain('Denulth')


test('gamble planning obtains a cocktail from the bank or bar instead of an unbounded sober loop', optional_drink_planning)


def ale_case(consumed, menu, expected):
    def body():
        from rs2004.dialogue import chat_dialog
        scene = Scene(dp.TILE.HAROLD)
        ale = scene.item(dp.DEATH_ITEM.ASGARNIAN_ALE.id, 'Asgarnian ale', count=2)
        spy_on(harold, 'enter_harold_room', impl=answer(True))
        spy_on(harold, 'open_dialogue', impl=answer(True))
        scene.chat.pages = ['continue']
        consumes_ale = consumed
        exposes_menu = menu
        def continued():
            if consumes_ale:
                ale.count -= 1
            scene.chat.pages = [['Where were you when you last had the combination?', 'Would you like to gamble?']] if exposes_menu else []
            return True
            yield
        spy_on(chat_dialog, 'continue_', impl=continued)
        expect(run_wait(harold.give_ale_to_harold(scene.log))).to_be(expected)
        if expected:
            expect(ale.count).to_be(1)
            expect(scene.chat.chosen).to_equal(['Where were you when you last had the combination?'])
        else:
            expect(scene.chat.chosen).to_equal([])
    return body


test('one served ale plus the gamble menu is enough even when another ale remains', ale_case(True, True, True))
test('ale consumption without the menu is not a completed drink step', ale_case(True, False, False))
test('a stale gamble menu without consumed ale cannot complete the drink step', ale_case(False, True, False))


def resumed_gamble():
    scene = Scene(dp.TILE.HAROLD)
    scene.item(995, 'Coins', count=500)
    spy_on(harold, 'enter_harold_room', impl=answer(True))
    calls = []
    def drink(log):
        calls.append('drink')
        return True
        yield
    def round_(bet, log):
        calls.append(bet)
        if len([call for call in calls if call == 101]) == 1:
            return 'abort'
        scene.item(dp.DEATH_ITEM.IOU.id, 'Iou')
        return 'iou'
        yield
    spy_on(harold, 'give_blurberry_to_harold', impl=drink)
    spy_on(harold, 'play_round', impl=round_)
    spy_on(harold, 'close_dice_if_open', impl=answer(None))
    expect(run_wait(harold.gamble_with_harold(scene.log))).to_be(True)
    expect(calls).to_equal([101, 101])
    expect(scene.logged('without another cocktail')).to_be(True)


test('a resumed gamble retries a stalled round without requiring any cocktail', resumed_gamble)


def purse_estimates():
    expect(harold.purse_after(300, 40, 'win')).to_be(260)
    expect(harold.purse_after(40, 40, 'win')).to_be(0)
    expect(harold.purse_after(300, 40, 'loss')).to_be(340)
    expect(harold.purse_after(100, 101, 'win')).to_be(201)


test('a payable win reduces the tracked purse and an unexpectedly paid overbid raises it', purse_estimates)
