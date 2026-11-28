# Upstream market and trade audit (P6)

Selective acceptance after `27e57fa331656df5a0d9b7b1cd1f4ec0c44519bb` through
`2fb49e8a2a6f40878d7d68e4567eab09fe24a640`. P5 is committed as `29ac30b`.
This phase does not advance the overall API or navigation baseline.

| Upstream change | Local disposition |
|---|---|
| #935 (`877e9f1e`), market maker/dumper | Batch goods deposits with five operations, retain the coin float and deposit only the excess. Dumper offers five exact-ID stacks at a time, checks progress, freezes actual noted/unnoted quantities, validates both trade screens and requires exact confirmed payment receipt. |
| Rune set variants in #935 | Rune plateskirt alternative; choose the greatest complete affordable quantity from held stock, with platelegs winning ties. Carry requested quantity and stock into quote selection, then reuse the same quantity limit for the final intent and appraisal. |
| #1088 (`14d221e4`) | Already one local spread calculation: `resolve_prices` handles parsed books and live quotes. There is no separate browser orderbook-format implementation to port. Existing arithmetic and explicit-price handling remain. |
| #1103 (`331acaf1`) | Shared `sale_quantity` in appraisals, quote variants and MarketMaker order admission. |
| #1154 (`5c393961`) | Shared `trade_row` selects the first row, enforces its enabled side and validity. A later duplicate cannot enable a disabled/invalid first row. |
| #1126 (`0c94e068`) | `unit_price` delegates to `shop_buy_price`; buyout plans retain exact per-unit rounding, stock deviation clamps and budget limits. |
| #1418 (`125b12a6`) | Item names and alias labels share exact lookup followed by singular fallback. Existing punctuation normalization, synonyms, same-name IDs and bow handling remain. |
| #1312 (`002a4840`), #1334 (`2769e767`) | Existing literal dragonhide set IDs and amulet alias pairs match upstream values. No table regeneration or baseline claim; final exporter/catalog consolidation remains P9. |
| #1374 (`67df6502`) | Cut/uncut gem shelf classification already matches the local gem catalog behavior; covered by existing market category tests. |
| #1356 (`5e6a085a`) | Existing native `open_bank` selects NPC/chest/booth access; Shilo and Duel Arena runtime tests retained. |

The native client stores each interface inventory separately. `trade.pack()` reads
the live offer-side backpack; normal `inventory.items()` can be stale during an
open trade. Dumper freezes exact raw IDs before moving to confirmation, where the
side backpack can disappear. MarketMaker reads live offer-side quantities when
appraising carried stock and selecting each offered item, while existing offer normalization and confirmation
checks remain exact. Coins are not recorded as received merely because the window
closed or a positive partial amount appeared.

Dumper bank readiness now distinguishes acknowledged empty contents (finish) from
an unread snapshot (retry). Withdrawals retain the existing native acknowledged
exact-ID/landing-ID operation, rather than adding an unacknowledged click batch.
The live seven-line scenario exercises actual noted withdrawals and both offer
batches. Partial/failed bank operations retain their existing P1 coverage.

`catalogs/partner.py` already retains configured-partner checks and bounded
handover/receipt behavior. P6 adds stricter market-specific goods/payment checks
without changing unrelated mule or quest handoff policy. Browser editors, panels,
desktop storage and AccountLeveler supply orchestration are outside this phase.

Focused outcome specs cover affordable sets and ties, stock ceilings, first-row
eligibility, alias plurals, shared shop curve/budget, same-name multi-batch offers,
unchanged/incomplete piles, altered goods/payment, wrong partners, cancellation,
exact/short/excess receipts and empty/unread bank snapshots. Existing quote,
import, catalog, appraisal, ledger, market task and partner suites remain in the
platform test runs. See `e2e/VALIDATION.md` for actual collected results and limits.


Validation exposed avoidable Windows trace overhead: each line allocated and
normalized the same source filename before the cache lookup. Test-only
`ScriptCoverage` now owns the raw last source name and caches both hits and misses.
Mixed separator, ignored-file, exception and VM reuse regressions preserve line
attribution. This does not change application code, timeouts, the executable-line
denominator or the 95% floor. The unchanged one-second real-cache quest check
passes under tracing with the correction. Rejected and accepted collector attempts
are distinguished in the validation record; #85 remains open for aggregate test
registration/lifecycle clock work.


Final status: P6 implementation, supported Release platform runs, final focused
runtime/tracing and paired live acceptance passed. Full script coverage remains
unaccepted: the optimized clean collector passed 1,049/1,050 tests but hit the
aggregate's 900-second limit and produced a partial report. #85 tracks scalable
aggregate registration; neither its acceptance criteria nor #167 are resolved.
