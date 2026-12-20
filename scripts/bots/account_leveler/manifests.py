"""Load only the training method selected by the planner."""

MODULES = {
    'ArdyThiever': 'ardy_thiever', 'RoguesPurse': 'rogues_purse', 'JiveCrafting': 'jive_crafting',
    'VialFiller': 'vial_filler', 'GemCutter': 'gem_cutter', 'Alcher': 'alcher', 'Superheater': 'superheater', 'BoneBurier': 'bone_burier', 'JiveRC': 'jive_rc',
    'AutoFighter': 'auto_fighter', 'RangingGuild': 'ranging_guild', 'Fisher': 'fisher', 'Woodcutter': 'woodcutter',
    'Miner': 'miner', 'CookBot': 'cook_bot', 'Firemaker': 'firemaker',
    'BankFletcher': 'bank_fletcher', 'SmithingBot': 'smithing_bot', 'SmelterBot': 'smelter_bot',
    'LeatherCrafter': 'leather_crafter', 'FlaxAIO': 'flax_aio', 'GnomeCourse': 'gnome_course',
    'EdgevilleMonkeyBars': 'edgeville_monkey_bars', 'Thiever': 'thiever',
    'AIOQuester': 'aio_quester', 'PotionMaker': 'potion_maker', 'RuneCrafter': 'rune_crafter',
    'TannerBot': 'tanner_bot', 'HerbCleaner': 'herb_cleaner', 'EssMiner': 'ess_miner',
    'GreenDragon': 'green_dragon', 'JiveDragons': 'jive_dragons',
    'HerbloreSecondaries': 'herblore_secondaries',
}


def manifest_for(name):
    if name == 'BankedClue':
        from bots.account_leveler.banked_clue import BankedClue
        return define_bot(name=name, create=BankedClue, settings_schema={'food': SettingDef('string', 'Lobster')})
    if name == 'MarketSeller':
        from bots.account_leveler.market_seller import MarketSeller
        return define_bot(name=name, create=MarketSeller, settings_schema={'item_id': SettingDef('number', -1), 'quantity': SettingDef('number', 1000), 'supplier_only': SettingDef('boolean', False)})
    if name in ['HardClueAccess', 'ReclaimLawTalisman']:
        from bots.account_leveler.recovery import HardClueAccess, ReclaimLawTalisman
        return define_bot(name=name, create=HardClueAccess if name == 'HardClueAccess' else ReclaimLawTalisman, settings_schema={'item': SettingDef('string', 'Dusty key')} if name == 'HardClueAccess' else {})
    module = MODULES.get(name)
    if module is None:
        raise ValueError(f'Missing activity script {name}')
    return __import__('bots.' + module).BOT
