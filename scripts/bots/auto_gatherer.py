"""Resource production from rs2b0t 8210032 AutoGatherer (MIT)."""

from bots.account_leveler.bot import AccountLeveler, SETTINGS as LEVELER_SETTINGS

SETTINGS = {
    'sell_surplus': SettingDef('boolean', False, 'Sell at Seers Market', help='Sell eligible banked lots when configured for World 1.'),
    'wilderness': LEVELER_SETTINGS['wilderness'],
}


class AutoGatherer(AccountLeveler):
    gatherer = True


BOT = define_bot(name='AutoGatherer', create=AutoGatherer, settings_schema=SETTINGS)
