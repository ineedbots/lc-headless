"""Hostile events inside the Kharazi crossing need a scripted exit before ordinary walking."""
from bots.aio_quester import AIOQuester
from rs2004.game import game
from rs2004.geometry import Tile
from rs2004.quests.defs.legends import jungle


def answered(value):
    return value
    yield


def barrier_escape():
    bot = Fake(log=lambda message: None)
    at = spy_on(game, 'tile', returns=Tile(2816, 2938, 0))
    cut = spy_on(jungle, 'chop_through_band', impl=lambda *args: answered(True))
    expect(run_wait(AIOQuester.escape_random_event(bot))).to_be(True)
    expect(cut.calls[0][0]).to_be(1)
    expect(cut.calls[0][1]).to_be(jungle.through_north)
    cut.mock_implementation(lambda *args: answered(False))
    expect(run_wait(AIOQuester.escape_random_event(bot))).to_be(False)
    at.mock_return_value(Tile(2816, 2940, 0))
    expect(run_wait(AIOQuester.escape_random_event(bot))).to_be(False)
    expect(len(cut.calls)).to_be(2)


test('AIOQuester exits the scripted jungle band for hostile events and leaves ordinary terrain alone', barrier_escape)
