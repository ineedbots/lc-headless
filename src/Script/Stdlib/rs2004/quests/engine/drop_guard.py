"""Ported from rs2b0t's src/bot/api/ai/quests/engine/dropGuard.ts (MIT, see thirdparty/rs2b0t)."""


__all__ = ['protect_from_drop', 'guard_modules', 'drop_protected', 'clear_drop_guard']

guarded = {}


# Why: a bank visit can be undone by the banked-item draw, but a drop cannot, and some half-made quest items can't be bought back.
def protect_from_drop(quest, ids):
    """Registers ids that no other quest's drop-junk step may shed."""
    for id in ids:
        if id > 0:
            guarded[id] = quest


def guard_modules(modules):
    """Registers every module's `keepFromDrop`."""
    for module in modules:
        if getattr(module, 'keep_from_drop', None):
            protect_from_drop(module.record.id, module.keep_from_drop)


def drop_protected(id, self=None):
    """The quest that guards this id from a drop, or null; a quest may still drop its own."""
    if id is None:
        return None
    owner = guarded.get(id)
    return (None if owner is None or owner == self else owner)


def clear_drop_guard():
    """Test seam."""
    guarded.clear()
