"""A partner handshake must identify the requested player before it succeeds."""

from rs2004.catalogs import partner


def opening_partner():
    scene = Scene()
    state = {'active': True, 'who': 'Other buyer'}
    requests = []
    declines = []
    spy_on(partner, '_partner_near', returns=True)
    spy_on(trade, 'active', impl=lambda: state['active'])
    spy_on(trade, 'partner', impl=lambda: state['who'])

    def decline():
        declines.append(state['who'])
        state['active'] = False
        return True
        yield

    def identify():
        state['who'] = 'Alice'

    def request(name):
        requests.append(name)
        state['active'] = True
        state['who'] = None
        scene.later(identify)
        return True

    spy_on(trade, 'decline', impl=decline)
    spy_on(trade, 'request', impl=request)
    expect(run_wait(partner._open_trade('alice', scene.log))).to_be(True)
    expect(declines).to_equal(['Other buyer'])
    expect(requests).to_equal(['alice'])
    expect(state['who']).to_be('Alice')


test('an unrelated trade is declined and a delayed partner header must identify the requested player', opening_partner)


def unidentified_window():
    scene = Scene()
    spy_on(partner, '_partner_near', returns=True)
    spy_on(trade, 'active', returns=True)
    spy_on(trade, 'partner', returns=None)
    requests = spy_on(trade, 'request', returns=True)
    expect(run_wait(partner._open_trade('Alice', scene.log))).to_be(False)
    expect(len(requests.calls)).to_be(0)
    expect(scene.clock >= partner.MEET_MS).to_be(True)


test('an unidentified active window neither completes the handshake nor receives duplicate requests', unidentified_window)
