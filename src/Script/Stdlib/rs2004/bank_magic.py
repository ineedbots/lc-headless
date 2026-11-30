"""Fuel and batch calculations shared by bank-standing magic activities."""

from rs2004.catalogs import STAFF_RUNES

FIRE_STAVES = ['Staff of fire'] + [name for name in STAFF_RUNES if name.lower() != 'staff of fire'
                                 and 'Fire rune' in STAFF_RUNES[name]]


def pick_fire_staff(has):
    for name in FIRE_STAVES:
        if has(name):
            return name
    return None


def funded_casts(natures, fires=0, fires_per_cast=0):
    return min(natures, fires // fires_per_cast) if fires_per_cast > 0 else natures


def recipe_batch(ingredients, casts, slots, count):
    return max(0, min([casts, slots // sum([per for name, per in ingredients])]
                      + [count(name) // per for name, per in ingredients]))
