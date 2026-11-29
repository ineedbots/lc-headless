"""Ported from rs2b0t's src/bot/scripts/ShadesOfMortton/settings.ts (MIT, see thirdparty/rs2b0t)."""

__all__ = ['SHADES_SETTINGS']

SHADES_SETTINGS = {
    'prayer_potions': SettingDef('boolean', True, label='Use prayer potions', help='Uses banked potions for Protect from Melee; uses food when potions run out.'),
    'high_alchemy': SettingDef('boolean', False, label='High alch valuable loot', help='Spends banked nature and fire runes at 55 Magic. Otherwise sells unwanted chest loot to Razmire.'),
}
