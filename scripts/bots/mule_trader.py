# Withdraws loads of noted items and trades them to one player, over and over: rs2b0t's MuleTrader (MIT, see
# thirdparty/rs2b0t). With a location set it walks there first when it's more than 50 tiles off.

from rs2004.market.catalog import live_catalog, noted_id

NO_LOCATION = Tile(0, 0, -1)

SETTINGS = {
    'target_player': SettingDef('string', 'ineedbots', 'Target player', help='Display name of the player to trade items to'),
    'target_items': SettingDef('string[]', [], 'Target items', help='Item names or Name (ID) using the unnoted ID. An empty list uses target_item.'),
    'target_item': SettingDef('string', 'Rune essence', 'Target item (legacy)', help='Used when target_items is empty'),
    'target_location': SettingDef('tile', NO_LOCATION, 'Location'),
}


class Target:
    def __init__(self, name, item_id=None, note_id=None):
        self.name = name
        self.id = item_id
        self.note_id = note_id

    def available(self):
        if self.id is None:
            return bank.count(self.name) > 0
        return bank.count_by_id(self.id) > 0

    def held(self):
        if self.id is None:
            return inventory.contains(self.name)
        return inventory.count_by_id(self.id) > 0 or (self.note_id is not None and inventory.count_by_id(self.note_id) > 0)

    def matches(self, item):
        return item.id == self.id or item.id == self.note_id

    def withdraw(self):
        rows = [row for row in bank.items() if (row.id == self.id if self.id is not None
                else row.name is not None and row.name.lower() == self.name.lower()) and row.count > 0]
        if len(rows) != 1:
            return False
        row = rows[0]
        note = self.note_id if self.note_id is not None else noted_id(live_catalog(), row.id)
        taken = yield from bank.withdraw_x_by_id(row.id, row.count, note if note is not None else row.id)
        return taken


def resolve_targets(labels):
    # Give literal cache names precedence, including names ending in a number in parentheses.
    wanted = set([label.lower() for label in labels if label.endswith(')') and ' (' in label])
    qualified = {}
    notes = {}
    if wanted:
        for item in reader.obj_catalog():
            if item.note_of is not None:
                notes[item.note_of] = item.id
            else:
                wanted.discard(item.name.lower())
                key = f'{item.name} ({item.id})'.lower()
                if key in wanted:
                    qualified[key] = item

    targets = []
    for label in labels:
        key = label.lower()
        if key in wanted and key in qualified:
            item = qualified[key]
            targets.append(Target(item.name, item.id, notes.get(item.id)))
        else:
            targets.append(Target(label))
    return targets


class MuleTrader(LoopingBot):
    def on_start(self):
        yield from execution.delay_until(lambda: game.ingame(), 0)
        self.target_player = self.settings.str('target_player', 'ineedbots')
        names = self.settings.list('target_items')
        if not names:
            names = [self.settings.str('target_item', 'Rune essence')]
        self.target_items = []
        seen = set()
        for name in names:
            name = name.strip()
            if name and name.lower() not in seen:
                self.target_items.append(name)
                seen.add(name.lower())
        self.targets = resolve_targets(self.target_items)
        self.target_location = self.settings.tile('target_location', NO_LOCATION)
        self.trades = 0
        self.log(f"Mule started — target: {self.target_player or '(none)'} - items: {', '.join(self.target_items) or '(none)'}")

    def loop(self):
        if not self.target_items:
            self.log('No target items set')
            yield from execution.delay_ticks(5)
            return

        if self.target_location.level != -1:
            here = game.tile()
            if here is not None and self.target_location.distance_to(here) > 50:
                yield from traversal.walk_resilient(self.target_location, radius=3, attempts=6, timeout_ms=240000, log=lambda m: self.log(f'  {m}'))
                yield from execution.delay_ticks(5)

        # The bank, first.
        if not bank.is_open():
            opened = yield from banking.open(prefer_nearby=True, log=self.log)
            if not opened:
                self.log('Could not open bank')
                yield from execution.delay_ticks(2)
                return
            yield from bank.wait_ready(6000)
            return

        # Everything else in, then loads of the configured items, noted.
        if inventory.used() > 0:
            keep_names = [target.name.lower() for target in self.targets if target.id is None]
            keep_ids = [target.id for target in self.targets if target.id is not None]
            keep_ids += [target.note_id for target in self.targets if target.note_id is not None]
            yield from bank.deposit_all_matching(lambda name, id: name.lower() not in keep_names and id not in keep_ids)

        if not any([target.held() or target.available() for target in self.targets]):
            if self.trades > 0:
                self.log(f'All configured items delivered in {self.trades} trade(s)')
                stop_account()
                return
            self.log('No configured items in bank left')
            yield from execution.delay_ticks(10)
            raise RuntimeError('No items left')
        for target in self.targets:
            if inventory.is_full():
                break
            if target.available():
                taken = yield from target.withdraw()
                if not taken:
                    self.log(f'Could not withdraw {target.name}; retrying')
                    return
        yield from execution.delay_until(lambda: any([target.held() for target in self.targets]), 3000)
        if any([target.held() for target in self.targets]):
            yield from self.trade_to_player()

    def trade_to_player(self):
        # The bank closes first, so the trade screen can open.
        if bank.is_open():
            yield from bank.close(3000)
            yield from execution.delay_ticks(1)
        if not self.target_player:
            self.log('No target player set')
            yield from execution.delay_ticks(5)
            return
        if players.query().name(self.target_player).nearest() is None:
            self.log(f'Player not found: {self.target_player}')
            yield from execution.delay_ticks(5)
            return

        if not trade.active():
            trade.request(self.target_player)
            opened = yield from execution.delay_until(lambda: trade.on_offer_screen() or trade.on_confirm_screen(), 5000)
            if not opened:
                self.log('Trade window did not open')
                return

        if trade.on_offer_screen():
            i = 0
            for target in self.targets:
                if target.held():
                    if target.id is None:
                        trade.offer_all(target.name)
                    else:
                        trade.offer_all(target.name, target.matches)
                    i += 1
                    if i >= 5:
                        i = 0
                        yield from execution.delay_ticks(1)
            trade.accept()
            yield from execution.delay_until(lambda: trade.on_confirm_screen(), 3000)

        yield from execution.delay_ticks(1)
        if trade.on_confirm_screen():
            before = self.trades
            trade.accept()
            yield from execution.delay_until(lambda: self.trades > before or not trade.active(), 3000)

    def on_server_message(self, message):
        if message == 'Accepted trade.':
            execution.note_progress()
            self.trades += 1
            self.log('Trade complete')

    def on_stop(self, reason):
        self.log('Stopped')

    def on_progress_report(self):
        return {'Target': self.target_player, 'Items': ', '.join(self.target_items), 'Trades': self.trades}


BOT = define_bot(
    name='MuleTrader',
    create=MuleTrader,
    description='Withdraws noted items and trades them to a player',
    category='Other',
    tags=['trade', 'bank'],
    settings_schema=SETTINGS,
)
