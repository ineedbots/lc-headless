"""Quest glass supply from rs2b0t 8210032 (MIT)."""

from rs2004.quests.defs.observatory.supplies import cook_seaweed, smelt_glass_run


class QuestGlassSupply(LoopingBot):
    def loop(self):
        item = self.settings.str('item', '').lower()
        if item == 'soda ash':
            yield from cook_seaweed(self.log)
        elif item == 'molten glass':
            yield from smelt_glass_run(self.log)
        elif item == 'unpowered orb':
            pipe = inventory.first('Glassblowing pipe')
            glass = inventory.first('Molten glass')
            if not pipe or not glass:
                return
            before = inventory.count('Unpowered orb')
            if not chat_dialog.is_make_menu() and not pipe.use_on(glass):
                return
            opened = yield from execution.delay_until(lambda: chat_dialog.is_make_menu(), 5000)
            if opened:
                made = yield from chat_dialog.make_one('Orb')
                if made:
                    yield from execution.delay_until(lambda: inventory.count('Unpowered orb') > before, 8000)


def glass_supply_activity():
    return define_bot(name='QuestGlassSupply', create=QuestGlassSupply, settings_schema={'item': SettingDef('string', '')})
