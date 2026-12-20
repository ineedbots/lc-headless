"""Optional bounded Seers orders. Only an exact confirmed exchange is a fill."""

from bots.account_leveler.market import SeersAxeBuyer, safe, safe_integer, MAKER, STAND, COINS
from bots.account_leveler.record import Record
from rs2004.catalogs import names_match, item_db, HERBS
from rs2004.market.catalog import live_catalog, resolve_by_name, display_name

MARKET_PREFIX = 'market:'
MARKET_COOLDOWN = 60 * 60000


def market_item_id(need, memory, now):
    rows = resolve_by_name(live_catalog(), '#' + str(need.id) if need.id is not None else need.item, exact_only=True)
    if len(rows) != 1 or rows[0].id == COINS:
        return None
    row = rows[0]
    if need.id is None and need.item.lower() != row.name.lower() and need.item != '#' + str(row.id):
        return None
    return row.id if memory.cooldowns.get(MARKET_PREFIX + str(row.id), 0) <= now else None


def lot_size(item, quantity):
    name = item.lower().strip()
    if quantity == 1 and name in ['Diamond'.lower(), 'Uncut diamond'.lower()]:
        return 1
    supplies = ['coal', 'clay', 'soft clay', 'plank', 'thread', 'feather', 'fishing bait', 'flax', 'bow string',
                'wool', 'ball of wool', 'arrow shaft', 'headless arrow', 'cow hide', 'cowhide', 'leather', 'hard leather',
                'vial', 'vial of water', 'unicorn horn', 'rune essence', 'blue dragon scale', 'chocolate dust',
                'limpwort root', 'limpwurt root', 'snape grass', 'white berries', "red spiders' eggs", 'eye of newt',
                'unicorn horn dust', 'dragon scale dust', 'unidentified herb']
    if name in supplies or any([name.startswith(prefix) for prefix in ['raw ', 'uncooked ', 'unbaked ']]) or any([name.endswith(suffix) for suffix in [' rune', ' ore', ' bar', ' logs', ' arrow', ' bones', ' dragon leather', ' dragonhide']]) or name == 'logs':
        return 1000
    if any([herb.name.lower() == name or '#' + str(herb.unid_id) == name for herb in HERBS]):
        return 1000
    for row in item_db():
        if row.get('name', '').lower() == name and (row.get('consumable') or row.get('slot') == 'quiver'):
            return 1000
    return 1


def order_quantity(item, shortage):
    lot = lot_size(item, shortage)
    return ((shortage + lot - 1) // lot) * lot


def read_quote(text, item, wanted, lot, budget, unit_limit, allow_pending=False):
    lower = text.strip().lower()
    ready = lower.endswith('trade me.')
    if not ready and not (allow_pending and lower.endswith('give me a moment.')):
        return None
    prefix = lower.split(' x ')
    if len(prefix) != 2:
        return None
    tail = prefix[1].split(' = ')
    if len(tail) != 2 or tail[0] != item.lower():
        return None
    amounts = tail[1].split('gp (')
    if len(amounts) != 2:
        return None
    numbers = [prefix[0].replace(',', ''), amounts[0].replace(',', ''), amounts[1].split('ea).')[0].replace(',', '')]
    if any([not value or len(value) > 16 or any([c not in '0123456789' for c in value]) for value in numbers]):
        return None
    quantity, price, unit = [int(value) for value in numbers]
    if any([not safe_integer(value) or value <= 0 for value in [quantity, price, unit]]):
        return None
    if quantity > wanted or quantity % lot or price % quantity != 0 or price // quantity != unit or price > budget or unit > unit_limit:
        return None
    return Record({'quantity': quantity, 'price': price, 'ready': ready})


def exact(items, ids, count):
    return bool(items) and all([item.id in ids and item.count > 0 for item in items]) and sum([item.count for item in items]) == count


class MarketBuyer(SeersAxeBuyer):
    def miss(self, request, reason):
        if request.log is not None:
            request.log('Seers supply purchase deferred: ' + reason)
        return False

    def _buy(self, request):
        if request.log is not None:
            request.log('Checking Seers supply item #' + str(request.id))
        if request.world != 1 or not safe() or trade.active() or request.quantity < 1:
            return self.miss(request, 'world, scene or trade is not ready')
        cat = live_catalog()
        row = cat.by_id.get(request.id)
        if row is None:
            return self.miss(request, 'exact item is absent from the live catalog')
        note = cat.noted_of.get(request.id)
        ids = [request.id] + ([note] if note is not None else [])
        label = display_name(cat, request.id)
        lot = request.quantity if request.exact_quantity else lot_size(row.name, request.quantity)
        wanted = request.quantity if request.exact_quantity else order_quantity(row.name, request.quantity)
        reserve = request.reserve if request.reserve is not None else 200
        budget = min(request.budget, inventory.count_by_id(COINS) - reserve)
        if budget < 1 or inventory.free() < 1:
            return self.miss(request, 'coin reserve or backpack space')
        arrived = yield from traversal.walk_resilient(STAND, radius=3, attempts=1, timeout_ms=60000, log=request.log)
        if not arrived or not safe() or game.tile() is None or STAND.distance_to(game.tile()) > 5 or not players.query().name(MAKER).within(5).first():
            return self.miss(request, 'seller is absent from the Seers stand')
        seen = list(self._chat_lines())
        chat.say('buying ' + str(wanted) + ' ' + label)
        quoted = None
        pending = None
        customer = (game.my_name() or '').lower()
        for poll in range(480):
            if not safe():
                return False
            if not players.query().name(MAKER).within(5).first():
                return self.miss(request, 'seller left the Seers stand')
            current = list(self._chat_lines())
            fresh = [line for line in current if line not in seen]
            seen = current
            for line in reversed(fresh):
                if line.type == 'public' and names_match(line.username or '', MAKER):
                    parsed = read_quote(line.text, label, wanted, lot, budget, request.max_unit_price or budget, allow_pending=True)
                    if parsed:
                        pending = parsed
                        if parsed.ready:
                            quoted = parsed
                    elif pending and customer and line.text.strip().lower() == 'got your ' + label.lower() + '. trade me, ' + customer + '.':
                        quoted = pending
                    if quoted:
                        break
            if quoted:
                break
            yield from execution.delay(500)
        if quoted is None or trade.active() or not trade.request(MAKER):
            return self.miss(request, 'no actionable fresh quote or trade request')
        opened = yield from execution.delay_until(lambda: trade.on_offer_screen() and trade.partner() is not None, 20000)
        if not opened or not names_match(trade.partner() or '', MAKER) or trade.my_offer():
            return self.miss(request, 'initial trade partner or offer changed')
        before = sum([inventory.count_by_id(item_id) for item_id in ids])
        coins = inventory.count_by_id(COINS)
        if coins < quoted.price + reserve:
            return self.miss(request, 'coins changed before offering')
        offered = yield from trade.offer('Coins', quoted.price, lambda item: item.id == COINS)
        if not offered:
            return self.miss(request, 'exact coin offer was not acknowledged')
        accepted, confirmed = False, False
        for poll in range(60):
            if not safe():
                return False
            if trade.on_offer_screen():
                if confirmed or not names_match(trade.partner() or '', MAKER) or not exact(trade.my_offer(), [COINS], quoted.price):
                    return self.miss(request, 'offer-screen partner or payment changed: ' + str(trade.partner()) + ' ' + str([[item.id, item.count] for item in trade.my_offer()]))
                theirs = trade.their_offer()
                if theirs and not exact(theirs, ids, quoted.quantity):
                    return self.miss(request, 'seller offer changed: ' + str([[item.id, item.count] for item in theirs]))
                if exact(theirs, ids, quoted.quantity):
                    accepted = trade.accept()
            elif trade.on_confirm_screen():
                if not accepted:
                    return self.miss(request, 'unowned confirmation screen')
                if trade.partner() is not None and not names_match(trade.partner(), MAKER):
                    return self.miss(request, 'confirmation partner changed')
                if trade.confirm_ready():
                    if not exact(trade.my_offer(), [COINS], quoted.price) or not exact(trade.their_offer(), ids, quoted.quantity):
                        return self.miss(request, 'confirmation quantities changed: ' + str([[item.id, item.count] for item in trade.my_offer()]) + ' ' + str([[item.id, item.count] for item in trade.their_offer()]))
                    if not confirmed:
                        confirmed = trade.accept()
            elif confirmed and sum([inventory.count_by_id(item_id) for item_id in ids]) == before + quoted.quantity and inventory.count_by_id(COINS) == coins - quoted.price:
                return True
            yield from execution.delay(500)
        return False
