"""Small prerequisite activities with acknowledged inventory outcomes."""

from rs2004.quests.exec.primitives import talk_strict, talk_through
from rs2004.quests.defs.scorpcatcher.dungeon import fetch_dusty_key
from rs2004.quests.defs.dragonslayer.areas import DS_NPC


class ReclaimLawTalisman(LoopingBot):
    def loop(self):
        if not inventory.contains('Law talisman'):
            ok = yield from talk_strict('Dunstan', ['Can I have another law talisman?', 'Nothing, thanks.'], self.log)
            if not ok:
                raise RuntimeError('Dunstan dialogue failed')
            received = yield from execution.delay_until(lambda: inventory.contains('Law talisman'), 5000)
            if not received:
                raise RuntimeError('Dunstan did not return the Law talisman')
        self.request_finish('Reclaimed Law talisman')


class HardClueAccess(LoopingBot):
    def loop(self):
        item = self.settings.str('item')
        if inventory.contains(item):
            self.request_finish('Acquired ' + item)
            return
        if item == 'Dusty key':
            ok = yield from fetch_dusty_key(self.log)
        elif item == 'Climbing boots':
            from rs2004.quests.defs.trollstronghold import buy_boots
            ok = yield from buy_boots(self.log)
        elif item == 'Dragonfire shield':
            from rs2004.quests.defs.dragonslayer import talk_oziach
            if quests.status('Dragon Slayer') != 'complete':
                result = yield from reach.npc_dialog('Guild master', DS_NPC.GUILDMASTER, log=self.log)
                if result != 'done':
                    raise RuntimeError('Cannot reach Guild master')
                spoken = yield from talk_through('Guild master', ['Do you know where I could get a Rune Plate mail body?'], self.log)
                if not spoken:
                    raise RuntimeError('Guild master dialogue failed')
                spoken = yield from talk_oziach(self.log)
                if not spoken:
                    raise RuntimeError('Oziach dialogue failed')
            result = yield from reach.npc_dialog('Duke Horacio', DS_NPC.DUKE, log=self.log)
            if result != 'done':
                raise RuntimeError('Cannot reach Duke Horacio')
            ok = yield from talk_through('Duke Horacio', ["I seek a shield that will protect me from the dragon's breath."], self.log)
        else:
            raise ValueError('Unsupported hard clue access item: ' + item)
        if not ok:
            raise RuntimeError('Could not acquire ' + item)
        received = yield from execution.delay_until(lambda: inventory.contains(item), 5000)
        if not received:
            raise RuntimeError('Missing ' + item + ' after dialogue')
        self.request_finish('Acquired ' + item)
