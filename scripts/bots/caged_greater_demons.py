"""Gu'Tanoth cage training from rs2b0t 8210032 (MIT, see thirdparty/rs2b0t)."""

from bots.jive_demons import JiveDemons, SETTINGS as DEMON_SETTINGS

_SHARED = ['combat_style', 'bow', 'range_style', 'ammo', 'ammo_withdraw', 'staff', 'spell', 'runes_withdraw',
           'rune_buffer', 'loadout', 'food_withdraw', 'panic_hp', 'retreat_hp', 'heal_to', 'tele_stock', 'leave_via', 'log_detail']
SETTINGS = {key: DEMON_SETTINGS[key] for key in _SHARED}


class CagedGreaterDemons(JiveDemons):
    caged = True


BOT = define_bot(name='CagedGreaterDemons', create=CagedGreaterDemons, settings_schema=SETTINGS)
