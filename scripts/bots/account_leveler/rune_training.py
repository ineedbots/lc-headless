"""Rune stock targets, altar selection and Law talisman recovery."""

from bots.account_leveler.record import Record
from bots.account_leveler.types import stock_of

RUNE_TARGETS = {'Law rune': 1000, 'Nature rune': 1000, 'Cosmic rune': 1000,
                'Fire rune': 1000, 'Earth rune': 1000, 'Water rune': 1000, 'Air rune': 10000}


def rune_reserve_order(s, queue, cooldowns):
    """Spend at most a quarter of gold left after the actual preparation budget."""
    from bots.account_leveler.offers import supply_offer, purchase_budget
    from bots.account_leveler.types import requirement_key
    if not s.bank_ready or cooldowns.get('rune-reserves', 0) > s.now:
        return None
    needed = {}
    for plan in queue:
        for need in plan.needs:
            key = requirement_key(need)
            if key not in needed or needed[key].count < need.count:
                needed[key] = need
    committed = max(200, needed['Coins'].count if 'Coins' in needed else 0)
    for key, need in needed.items():
        missing = need.count - stock_of(s, key)
        offer = supply_offer(need.item) if missing > 0 else None
        if offer:
            committed += purchase_budget(offer, missing)
    gold = stock_of(s, 'Coins')
    allowance = max(0, gold - committed) // 4
    if allowance < 1:
        return None
    missing = [(name, target) for name, target in RUNE_TARGETS.items() if stock_of(s, name) < target and name.lower() not in (s.unavailable_items or []) and supply_offer(name)]
    missing.sort(key=lambda row: stock_of(s, row[0]) / row[1])
    needs = []
    budget = 0
    remaining = len(missing)
    for name, target in missing:
        offer = supply_offer(name)
        share = (allowance - budget) // remaining
        remaining -= 1
        count = min(target - stock_of(s, name), 1000, share // purchase_budget(offer, 1))
        if count < 1:
            continue
        budget += purchase_budget(offer, count)
        needs.append(Record({'item': name, 'count': stock_of(s, name) + count}))
    return Record({'needs': needs, 'budget': budget, 'reserve': gold - budget}) if needs else None


def rune_plan(s, objective, name, memory):
    from bots.nature_crafter import RUNES, MIN_COIN_TARGET
    from bots.account_leveler.methods import activity, banked, tool
    levels = {'Air rune': 1, 'Water rune': 5, 'Earth rune': 9, 'Fire rune': 14, 'Cosmic rune': 27, 'Nature rune': 44, 'Law rune': 54}
    rune = name.split(' ')[0]
    if s.levels.get('runecraft') < levels[name] or not s.quests.get('Rune Mysteries Quest'):
        return None
    if not stock_of(s, rune + ' talisman'):
        if rune == 'Law':
            if not s.quests.get('Troll Stronghold') and (s.allow_quests == False or stock_of(s, 'Coins') < 2000):
                return None
            step = 'quest-reclaim-law' if s.quests.get('Troll Stronghold') else ('quest-troll' if s.quests.get('Death Plateau') else 'quest-death')
            if memory.cooldowns.get(step, 0) > s.now:
                return None
        elif rune != 'Air':
            return None
    needs = [tool(rune + ' talisman'), banked('Rune essence', 27)]
    if rune == 'Cosmic':
        from bots.account_leveler.dragon_weapons import zanaris_exit_needs
        escape = zanaris_exit_needs(s)
        if not s.quests.get('Lost City') or not stock_of(s, 'Dramen staff') or not (stock_of(s, 'Diamond') or escape and all([stock_of(s, need.item) >= need.count for need in escape])):
            return None
        needs.append(tool('Dramen staff'))
    if rune == 'Nature':
        if stock_of(s, 'Coins') < MIN_COIN_TARGET:
            return None
        needs.append(Record({'item': 'Coins', 'count': MIN_COIN_TARGET, 'carry': MIN_COIN_TARGET}))
    choice = name + 's'
    config = RUNES.get(choice)
    short = config is None or rune == 'Air'
    plan = activity(objective, 'craft-' + rune.lower() + '-runes', 'RuneCrafter' if short else 'JiveRC', Record({'rune': choice, 'mode': 'Solo'}), needs)
    if not short:
        plan.travel = config.runner_bank
    return plan


def law_talisman(s, objective, memory, random):
    from bots.account_leveler.methods import activity, quest_plan, method_for, tool
    if s.quests.get('Troll Stronghold'):
        from rs2004.quests.defs.trollstronghold.areas import DUNSTAN_FINISH
        plan = activity(objective, 'quest-reclaim-law', 'ReclaimLawTalisman', Record({}), [Record({'item': 'Coins', 'count': 200, 'carry': 200})] if stock_of(s, 'Coins') >= 200 else [])
        plan.travel = DUNSTAN_FINISH.anchor
        plan.output = tool('Law talisman')
        return plan
    if s.allow_quests == False:
        return None
    if not s.quests.get('Death Plateau'):
        return quest_plan(s, objective, 'death', 'Death Plateau')
    if s.levels.get('agility') < 15:
        snapshot = Record(s._fields)
        snapshot.target = 15
        plan = method_for(snapshot, 'agility', memory, random)
        if plan:
            plan.objective = objective
            plan.prerequisite_levels = Record({'agility': 15})
        return plan
    return quest_plan(s, objective, 'troll', 'Troll Stronghold', True)
