"""Select banked utility casts using the same fuel and recipes as the children."""

from bots.account_leveler.record import Record
from bots.account_leveler.types import stock_of
from rs2004.bank_magic import pick_fire_staff, funded_casts, recipe_batch


def utility_magic_plan(s, objective):
    if s.levels.get('magic', 1) < 43 or stock_of(s, 'Nature rune') < 1:
        return None
    from bots.superheater import RECIPES
    from bots.alcher import ALCH_ITEMS, DEFAULT_ALCH_ITEMS, custom_alch_item
    staff = pick_fire_staff(lambda name: stock_of(s, name) > 0 and (name == 'Staff of fire' or s.levels.get('attack') >= (40 if name.startswith('Mystic') else 30)))
    from bots.account_leveler.offers import supply_offer, purchase_budget
    offer = supply_offer('Staff of fire')
    buy_staff = offer and stock_of(s, 'Coins') >= purchase_budget(offer, 1) + 200 and 'staff of fire' not in (s.unavailable_items or [])
    for mode, fires_per_cast in [('alch', 5), ('heat', 4)]:
        fire_runes = not staff and stock_of(s, 'Fire rune') >= fires_per_cast
        if not staff and not fire_runes and not buy_staff:
            continue
        casts = funded_casts(stock_of(s, 'Nature rune'), stock_of(s, 'Fire rune'), fires_per_cast if fire_runes else 0)
        fuel = [Record({'item': 'Fire rune', 'count': 0})] if fire_runes else [Record({'item': staff or 'Staff of fire', 'count': 1, 'carry': 1, 'equip': True})]
        if mode == 'alch':
            if objective != 'magic' or s.levels.get('magic') < 55:
                continue
            items = [item for item in ALCH_ITEMS if item.key in DEFAULT_ALCH_ITEMS]
            items += [custom_alch_item(key) for key in ['maple_longbow', 'iron_platebody', 'hardleather_body']]
            for item in items:
                if item is None:
                    continue
                count = min(100, casts, stock_of(s, '#' + str(item.id)))
                if count < 1:
                    continue
                if fire_runes:
                    fuel[0].count = count * fires_per_cast
                return Record({'id': 'high-alchemy', 'label': 'High alchemy on ' + item.label, 'objective': objective,
                               'script': 'Alcher', 'settings': {'spell': 'High', 'items': ['custom'], 'custom_item': item.key, 'alchs': count, 'use_fire_runes': fire_runes},
                               'needs': fuel + [Record({'item': 'Nature rune', 'count': count}), Record({'item': item.name, 'id': item.id, 'count': count})]})
        else:
            for recipe in reversed(RECIPES):
                if s.levels.get('smithing') < recipe.level:
                    continue
                count = recipe_batch(recipe.ingredients, casts, 26 if fire_runes else 27, lambda name: stock_of(s, name))
                if count < 1:
                    continue
                if fire_runes:
                    fuel[0].count = count * fires_per_cast
                return Record({'id': 'superheat-' + recipe.bar.lower(), 'label': 'Superheat ' + recipe.bar, 'objective': objective,
                               'script': 'Superheater', 'settings': {'bar': recipe.bar, 'use_fire_runes': fire_runes, 'goldsmith_gauntlets': stock_of(s, 'Goldsmith gauntlet') > 0},
                               'needs': fuel + [Record({'item': 'Nature rune', 'count': count})] + [Record({'item': name, 'count': per * count}) for name, per in recipe.ingredients]})
    if objective == 'magic' and s.levels.get('magic') >= 55 and s.market_item is not None:
        from rs2004.market import MARKET_PRICES
        values = {row['name']: row['mid'] for row in MARKET_PRICES}
        fire_runes = not staff and stock_of(s, 'Fire rune') >= 5
        casts = funded_casts(stock_of(s, 'Nature rune'), stock_of(s, 'Fire rune'), 5 if fire_runes else 0)
        keep = max(200, stock_of(s, 'Coins') // 10) + (purchase_budget(offer, 1) if not staff and not fire_runes and offer else 0)
        rune_cost = values.get('Nature rune', 0) + (5 * values.get('Fire rune', 0) if fire_runes else 0)
        if staff or fire_runes or buy_staff:
            for item in ALCH_ITEMS:
                if item.key not in DEFAULT_ALCH_ITEMS:
                    continue
                limit = min(stock_of(s, 'Coins') - keep, item.alch_value - rune_cost)
                if limit <= 0:
                    continue
                count = min(100, casts, (stock_of(s, 'Coins') - keep) // limit)
                need = Record({'item': item.name, 'id': item.id, 'count': count})
                if count > 0 and s.market_item(need) == item.id:
                    return Record({'id': 'market:' + str(item.id), 'label': 'Buy ' + item.label + ' for high alchemy', 'objective': objective,
                                   'script': 'SeersMarket', 'settings': {'reserve': keep, 'max_unit_price': limit}, 'needs': [], 'output': need})
    return None
