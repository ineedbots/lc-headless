# Upstream P5 production and travel audit

Selective disposition after `27e57fa331656df5a0d9b7b1cd1f4ec0c44519bb`
through `2fb49e8a2a6f40878d7d68e4567eab09fe24a640`, tracked in
[#166](https://github.com/ineedbots/lc-headless/issues/166).
The overall API and walker-data baseline remains unchanged.

| Area | Disposition |
|---|---|
| SmithingBot, #1071 (`39fde951`) | Three bars per chainbody; hammer ID 2347 is the only retained tool. Deposit finished warhammers, withdraw the tool by ID and confirm bank readiness before depletion decisions. Finish with fewer than one product's bars. |
| BankFletcher, #1108 (`a50bcab0`) | Both modes use the existing shared stringing withdrawal. Carried strings permit the final bow load without banked strings. Unread banks never increment confirmed-empty reads; retain three acknowledged misses and existing finish reasons. |
| Alcher / Superheater | Share staff preference, funded casts and recipe quantities in `rs2004.bank_magic`. `use_fire_runes` defaults false. Low/High alchemy use three/five fires; Superheat uses four and an extra rune-stack slot. Withdraw complete ore sets capped by stock/space/fuel, including final partial stocks. Preserve cast cadence, equipment settling and goldsmith policy. |
| PotionMaker | Reacquire consumed ingredient/solvent slots, wait for actual progress, yield to events and stop after three refusals. Preserve bounded output targets, unfinished-bank recipes, exact IDs and deposit-generation acknowledgement. |
| GemCutter / HerbCleaner | GemCutter retires only acknowledged absent stock and retries refused stocked withdrawals. HerbCleaner already uses acknowledged readiness, exact unid IDs and retry-on-refusal. Existing level/selection eligibility matches upstream's consolidated calculations. |
| Jewellery / TannerBot | Jewellery shares ingredient counts between crafting and withdrawals. Tanner's six product IDs already match upstream; native `withdraw_x_by_id` resolves Withdraw-X and distinguishes same-name hides. No duplicate catalog added. |
| Flax pocket escape / spinning / ladders | Existing boundary search, five-item drops, bounded carving, progress-based spinning and destination-floor checks preserve upstream outcomes. Add pending-event interruption to FlaxAIO spinning. Browser helper extraction needs no matching class. |
| Firemaker / tools | Recheck lane availability each tick while waiting and yield to events. Retain native exact/tiered acquisition, target selection and restock quantities. |
| GnomeMagicChopper | Bank a full pack even if Strange fruit filled the last slot before a log. Retain stair pins and gear/death recovery. The separate chopped-count concern in [#59](https://github.com/ineedbots/lc-headless/issues/59) is not resolved here. |
| Brimhaven | Keep P4's checked Ardougne stock/cast and ticket-slot food budget. Filter Walk-on entries by both visible intact outer plank cells, rejecting broken/unseen cells. Reread before every click without stale plank fallback. Add training hops; existing settled-failure waits and pit/failed-hop recovery remain. |
| Gnome / Wilderness laps | Use `rs2004.agility_course` for advance/resync; keep course-specific obstacle, pit, death and finish-current-lap behavior. |
| Edgeville bars | Explicit food overrides loadout; blank uses loadout/Lobster. Observe gate/return-swing transitions. Delay eating only between needed bites and return after unconfirmed consumption. Preserve restock modes. |
| JiveRC Solo / Law | Add independent full-load crafting, owned-talisman restocking and Draynor/Entrana Law travel. Bank worn/carried forbidden gear. Free full essence packs for missing talismans. Craft/altar decisions count unnoted essence; retain Nature note unnoting, native ferry planning and paired Cosmic/Master/Runner behavior. |
| MuleDepot, #1050 (`3e53cba6`) | Existing supplier marks unavailable lines after three misses and advances an empty unsupplyable batch. Added a regression; no paired transfer code changes. |

Broad source commits: #935 (`877e9f1e`), #1013 (`0820ac54`), #1311
(`5e9e3c23`), plus the named fixes. Shared browser classes/paint and data-only
extractions are reconciled by behavior. P9 retains the consolidated catalog
audit; AccountLeveler consumers remain P7.

See [validation](../../e2e/VALIDATION.md) and
[rerun instructions](../../e2e/upstream_production/README.md).
