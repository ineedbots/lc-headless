"""Import rs2b0t's generated NPC combat and item bonus tables into pocketpy."""

import argparse
import json
import re
import subprocess
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[2] / "src/Script/Stdlib/rs2004/quests/fight"


def render(source, revision, label):
    matches = re.findall(
        r"^    (\d+): (\{.*\}),?$", source.read_text(encoding="utf8"), re.MULTILINE
    )
    rows = [(key, json.loads(raw)) for key, raw in matches]
    if not rows or len(rows) != len({key for key, _ in rows}):
        raise ValueError(f"Missing or duplicate records in {source}")
    keys = list(dict.fromkeys(key for _, row in rows for key in row))
    fields = [re.sub("[A-Z]", lambda m: "_" + m[0].lower(), key) for key in keys]
    body = "\n".join(
        f"    {key}: {tuple(row.get(field) for field in keys)!r}," for key, row in rows
    )
    return f'''"""Generated from rs2b0t {revision} src/bot/data/{source.name} (MIT, see thirdparty/rs2b0t)."""
from rs2004.catalogs.record import Record

_FIELDS = {fields}
_ROWS = {{
{body}
}}


class _Table:
    def get(self, id):
        row = _ROWS.get(id)
        if row is None:
            return None
        return Record({{key: value for key, value in zip(_FIELDS, row)}})


{label} = _Table()
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    revision = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=args.checkout, text=True
    )[:8]
    for name, label in [
        ("npccombatdb", "NPC_COMBAT_DB"),
        ("itembonusdb", "ITEM_BONUS_DB"),
    ]:
        content = render(
            args.checkout / "src/bot/data" / (name + ".ts"), revision, label
        )
        target = OUTPUT / (name + ".py")
        if args.check:
            if target.read_text(encoding="utf8") != content:
                raise SystemExit(f"Out of date: {target}")
        else:
            target.write_text(content, encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
