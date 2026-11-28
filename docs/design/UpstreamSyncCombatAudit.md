# P4 combat and clue review dispositions

Pinned range: `27e57fa331656df5a0d9b7b1cd1f4ec0c44519bb` (excluded) to
`2fb49e8a2a6f40878d7d68e4567eab09fe24a640` (included). P3 is committed as
`4781f1c`. This records selective behavior decisions; it does not advance the
overall API or navigation baseline.

| Upstream behavior | Local implementation or retained equivalent |
|---|---|
| Minimum melee skill selection | `tabs.py`: base levels read on each resolution; Attack/Strength/Defence ties; Controlled before defensive fallback only for minimum. Existing explicit styles keep their behavior. |
| Target-aware dragon longsword style | `dragon_melee_style`, AutoFighter, GreenDragon and JiveDragons assertion/attack paths; hunting Fight reads the actual target and wielded weapon. Existing safespot, shield and special handling remains. |
| Staff attachment and arming retry | Existing three-tick attachment wait in `autocast.arm`; new shared `combat_tasks.ArmAutocast` replaces ten copies while preserving each bot's enable/equipment gates. Five failures back off for 60 seconds. |
| Food acknowledgement / last food | `combat_tasks.eat_selected_food`: bite or net-heal acknowledgement. FireGiant, GreenDragon, JiveDragons, JiveDemons and JiveKBD retain their own food selection and call the shared action. Local Jive bite acknowledgement is preserved. |
| AutoFighter opponent/death distinction | Track index and type separately from stale player combat; confirmed zero HP counts once, disappearance/type reuse/player death/target stolen by another player do not count. Food/potion interruption resumes attacks and flat XP triggers bounded reattacks. |
| AutoFighter preparation | Bank for missing food/runes/ammunition before distant unprepared camp travel. Keep the existing explicit empty-bank safety policy and local reach/door/loot retries. |
| Optional boost potions | `combat_potions.py`: disabled by default; plan from loadout and selected bottle count; every dose form retained/restocked, reserved food/escape slots preserved, consumption plus stat increase acknowledged, busy/cooldown reset after interruption or exception. |
| Bank spell stock/cast/depart | `bank_teleport.py`: effective skill, quest/member and origin checks; optional surface Wilderness exit; native legal route selection with activity reserves; exact-ID rollback of only temporary withdrawals; walking fallback. AutoFighter and GreenDragon consume it. |
| Agility bank travel | BrimhavenAgility stocks Ardougne return runes, budgets food around the rune/coin stacks and retains local ship/entry/arena behavior. Obstacle/plank changes remain in P5. |
| Clue prerequisites | `clues/requirements.py`: quest, agility and Wilderness reporting; executor before-step policy emits requirements-needed or abandonment before travel. |
| Clue handoff / final retry / discard | `SolveClueHost` opts into a final rebuild and optional discard. Restore gear and retreat before handoff/discard; retain pending operations on refusal/interruption. Exact clue ID/tile pickup suppression lasts five minutes. Standalone defaults remain unchanged. |
| AccountLeveler integration boundary | Delegated clue hosts opt into lifecycle hooks and report prerequisites; current training plans still disable clues. Hard-clue planning/prerequisite completion belongs to P7. |
| FireGiant attacker priority | Actual attacker precedes distance/east-room preference at selection and stalled re-picks; healthy held targets survive transient facing flags. Numeric sort keys support pocketpy. Fight/leash yield immediately for depleted food or supplies while retaining known-empty-bank policy. Local retreat, room, death parking and entry/exit behavior remains. |
| Loot name normalization | `configured_loot_names` trims/deduplicates names and includes Rune plateskirt when Rune platelegs is chosen across affected fighters. |
| Shared helper extractions | Keep native hunting approach/egress, reach/door handling, withdrawal acknowledgement, attack-clock reset and local death/safespot state. TypeScript extraction alone is not an API requirement. |
| Future AccountLeveler knobs | Prayer burial caps, level-70 progression, magic utility and hard-clue planning stay with P7; they are not silently enabled by the combat changes. |

Runtime acceptance covers ties/spear fallback, target identity/death, potion
acknowledgement/interruption, exact teleport rollback, clue gear ownership,
requirements handoff, final retry/discard and repeat-loot cooldown. Existing
guardian/dragon/KBD tests remain required. Full cross-platform/cache checks,
script floors and fresh normal-tick fighter runs are recorded in the plan and
[e2e validation](../../e2e/VALIDATION.md). Failed probes remain evidence, never
passing acceptance.


P4 completion: Windows/Linux runtime and cache checks, both selected live
fighter cases and the final clean serial coverage collection pass. Coverage is
non-partial 80,067/81,814 (97.86%), all 448 files >=95%. See the
[P4 completion checkpoint](UpstreamSyncPlan.md#p4-completion-checkpoint) for logs,
source hashes and the retained parallel-watchdog/probe failure records. No
full-upstream-parity, natural-progression or parallel-timing-fix claim is made.
