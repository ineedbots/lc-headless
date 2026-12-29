# ineedbots/mychanges adaptation

Tracking: [issue 214](https://github.com/ineedbots/lc-headless/issues/214).
Source: [ineedbots/rs2b0t, ineedbots/mychanges](https://github.com/ineedbots/rs2b0t/tree/ineedbots/mychanges).
Pinned endpoint: `e6200afe27b15fb28ecf774b152b714d9eae1c36`.
Merge base: `f2836a5394dd0080d00ed37ff66c5cdf3709e051`.

The branch contains 20 additional commits and 27 changed paths. This review is
limited to that branch delta; the larger official-upstream backlog in
[the preceding review](UpstreamF2836a53Review.md) remains separate. Work stays on
`feature/upstream-f2836a53`, preserving the preceding uncommitted adaptation.
The source checkout is read through fetched committed Git objects.

## Commit dispositions

| Commit | Headless disposition |
|---|---|
| `0d8ef46f` | MuleTrader already has a runnable headless manifest, multi-item and exact-ID settings and server-confirmed completion. Repair its counted note withdrawals for the updated bank facade. Login keyboard, camera/minimap zoom, compass, mouse and menu priority changes are browser controls. Rendering perturbations are absent here; native tracking reports and keepalives remain. |
| `eb3c418b` | Minimap status orbs are rendering; HP, prayer, run and special actions already have script facades. |
| `b8d7788a` | Wheel scrolling and chat/interface scroll positioning have no headless input surface. |
| `26229080` | Source README presentation; record applicable behavior in the headless script guide instead. |
| `39a6c84f` | README clarification only. |
| `6b74510f` | Roof visibility is renderer state. |
| `34135f01` | Escape-key interface closing is browser input; native modal-close APIs already exist. |
| `7b9a8ca8` | Space/number dialogue hotkeys are browser input; script continuation and choice APIs target the appropriate interface components directly. |
| `bbf2eea5` | Disable browser manual-input idle notification. The headless client has no caller of its IdleTimer packet constructor; configured account inactivity/logout policy and server-requested tracking are retained. |
| `9f3fd6b1` | Browser live-proxy host filtering; headless connections use configured endpoints and have no such browser proxy restriction. |
| `42022dd2` | Floating XP drop rendering; native skill-XP events and progress reports already expose XP gains. |
| `08aea6e8` | Escape and F-key tab selection are browser controls; scripts already open side tabs directly. |
| `d890f81d` | Client-side herb display-name overrides. Keep cache-provided names authoritative across revisions; HerbCleaner and herb loot/settings already use IDs to distinguish unidentified herbs. Do not change raw query names to browser aliases. |
| `b42b9478` | Browser Escape/menu dismissal ordering; no headless menu widget. |
| `f42f4896` | Browser login-key validation; native startup reads and validates configured accounts, without a password-input focus state. |
| `8386bdf6` | Renderer/client test reconciliation, whitespace and script metadata. Existing native tests cover native behavior; do not copy the TypeScript rendering runner. |
| `3e71d827` | Source script registration/metadata spelling: the headless entry already registers `MuleTrader`. |
| `cedcb141` | ShopBuyout's tick cadence, empty-stock retry/receipt accounting and shop closure before banking already exist, as does TickWoodcutter's active-animation reach override. Apply the missing Betty-to-Draynor preset and load-level bone burial. |
| `472891df` | BoneBurier withdraws the chosen exact bank ID and confirms arrivals/exhaustion by that ID. |
| `e6200afe` | Exclude tutorial bones (2530) from bank selection and carried burial; notes are excluded too. |

## Adaptation details

BoneBurier uses bounded, cooperative recovery. A pass can bury up to the backpack capacity,
waiting for each actual inventory decrease. It stops for a pending runtime event,
refused Bury or a three-second stall. A later normal loop can retry a stalled
action. Newbie bones and notes neither count as usable bones nor get buried.
Ordinary bank bones are selected by ID even when tutorial bones precede them in
the bank; completion no longer counts the tutorial stack as usable stock.

Betty now uses Draynor at `(3092, 3243, 0)`. Both the new label and the old Falador
West label pass settings-schema validation and resolve to the same preset. A
resolver alias alone would fail before startup because string options are checked
against the schema, so the old label remains an accepted compatibility option.

MuleTrader's existing `set_note_mode(True)` plus `withdraw_load` sequence conflicts
with the newly explicit unnoted load contract. It now selects one bank row,
resolves that row's note ID from the cache and makes a counted ID withdrawal with
the intended landed ID. Non-notable items use their natural form. Each withdrawal
therefore selects and acknowledges its own mode. Ambiguous names require explicit
IDs, and failed withdrawals stop the pass before trading. Existing multi-target
settings, kept cargo, qualified IDs and confirmed-trade logout behavior remain.

No renderer, keyboard bindings, local optimistic-varp UI updates, cache name
overrides or browser proxy settings are introduced. In particular, removing
browser anti-macro display offsets does not justify removing server-requested
native tracking reports, which have a distinct protocol responsibility.

## Validation

Targeted embedded tests pass for the branch changes, the existing MuleTrader
scenarios, ShopBuyout presets and tick retry behavior, and active chopping outside
local reach. The new MuleTrader regression drives the real bank withdrawal and
mode-selection code, confirming noted essence and a subsequent natural coin
stack rather than mocking a successful `withdraw_load`.

The full Windows x64 Debug build and CTest run pass: 1,562 passed, 83
cache-dependent skips, no failures (1,645 registered cases), in 153.34 seconds.
The log is `build/mychanges-tests.log`; JUnit results are at
`build/windows-msvc/mychanges-results.xml`. The preceding upstream changes remain
included in this run. This follow-up changes no authored C++ or embedded stdlib
source files.

The traced suite also passes all 1,645 cases with the same 83 skips and no
failures, in 194.71 seconds. Embedded coverage remains 92,333 / 94,378 lines
(97.83%); all 496 stdlib modules meet the 95% per-file floor, with `partial: false`.
The log is `build/mychanges-coverage.log`; reports are under
`build/windows-script-coverage/script-coverage/`. Runnable bot scripts are outside
that coverage metric and are exercised by their embedded-runtime specs and the
bot-loading checks.

Full-tree dialect lint passes (`build/mychanges-lint.log`). Changed files use LF,
and `git diff --check` passes. Live server/cache acceptance,
Linux and Release builds have not run for this branch adaptation.
