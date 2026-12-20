"""Readable item labels from rs2b0t's data/itemName.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs._item_names import ITEM_NAMES


def _placeholder(label):
    lowered = label.lower()
    if lowered in ['null', 'unnamed', 'unknown', 'unknown item']:
        return True
    for prefix in ['obj', 'item', '#', '']:
        if not lowered.startswith(prefix):
            continue
        tail = lowered[len(prefix):].lstrip(' _#-')
        if tail and all([char in '0123456789' for char in tail]):
            return True
    return False


def item_name(id, *observed):
    for value in observed:
        label = value.strip() if isinstance(value, str) else ''
        if label and not _placeholder(label):
            return label
    entry = ITEM_NAMES[id] if isinstance(id, int) and id >= 0 and id < len(ITEM_NAMES) else None
    base = ITEM_NAMES[entry] if isinstance(entry, int) and entry >= 0 and entry < len(ITEM_NAMES) else entry
    if not isinstance(base, str):
        return f'item {id}'
    return base + ' (noted)' if isinstance(entry, int) else base
