#!/usr/bin/env python3
"""Generate account JSONC files from a template and a username list."""

import argparse
import getpass
import json
import os
from pathlib import Path
import re
import sys


TOKENS = re.compile(r'//[^\r\n]*|/\*[\s\S]*?\*/|"(?:[^"\\]|\\.)*"|[^\s]', re.MULTILINE)
INVALID_FILENAME = re.compile(r'[<>:"/\\|?*]')
RESERVED_FILENAME = re.compile(r'^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$', re.IGNORECASE)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate template key {key!r}")
        result[key] = value
    return result


def read_template(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        text = stream.read()
    tokens = []
    masked = list(text)
    for token in TOKENS.finditer(text):
        value = token.group()
        if value.startswith(("//", "/*")):
            masked[token.start():token.end()] = [
                char if char in "\r\n" else " " for char in value
            ]
        else:
            tokens.append(token)
    data = json.loads("".join(masked), object_pairs_hook=unique_object)
    if not isinstance(data, dict):
        raise ValueError("Template must be a JSONC object")
    for key in ("username", "password"):
        if not isinstance(data.get(key), str):
            raise ValueError(f"Template must contain a string {key!r} field")

    spans = {}
    depth = 0
    for index, token in enumerate(tokens):
        value = token.group()
        if value in ("{", "["):
            depth += 1
        elif value in ("}", "]"):
            depth -= 1
        elif depth == 1 and value.startswith('"'):
            if index + 2 < len(tokens) and tokens[index + 1].group() == ":":
                key = json.loads(value)
                if key in ("username", "password"):
                    field = tokens[index + 2]
                    spans[key] = (field.start(), field.end())
    return text, data, spans


def validate_credential(value, label, maximum):
    if not 1 <= len(value) <= maximum or any(not 32 <= ord(c) <= 126 for c in value):
        raise ValueError(f"{label} must contain 1–{maximum} printable ASCII characters")


def prepare_accounts(usernames_path, template_path, output, password=None):
    text, data, spans = read_template(template_path)
    usernames = [line.strip() for line in usernames_path.read_text(encoding="utf-8-sig").splitlines()
                 if line.strip() and not line.lstrip().startswith("#")]
    if not usernames:
        raise ValueError("Username file contains no usernames")
    shared_password = data["password"] if password is None else password
    if not shared_password:
        shared_password = getpass.getpass("Shared account password: ")
    validate_credential(shared_password, "Password", 20)

    names = set()
    filenames = set()
    prepared = []
    for username in usernames:
        validate_credential(username, "Username", 12)
        filename = INVALID_FILENAME.sub("_", username).rstrip(" .")
        if not filename or RESERVED_FILENAME.fullmatch(filename.split(".")[0]):
            raise ValueError(f"Username {username!r} cannot be used as a portable filename")
        if username.casefold() in names or filename.casefold() in filenames:
            raise ValueError(f"Duplicate username or output filename for {username!r}")
        names.add(username.casefold())
        filenames.add(filename.casefold())
        generated = text
        replacements = [(spans[key], json.dumps(value, ensure_ascii=True))
                        for key, value in (("username", username), ("password", shared_password))]
        for (start, end), replacement in sorted(replacements, reverse=True):
            generated = generated[:start] + replacement + generated[end:]
        prepared.append((output / (filename + ".jsonc"), generated))
    return prepared


def generate(usernames, template, output, password=None, overwrite=False):
    prepared = prepare_accounts(usernames, template, output, password)
    inputs = {usernames.resolve(), template.resolve()}
    existing_names = {path.name.casefold() for path in output.iterdir()} if output.exists() else set()
    for path, _ in prepared:
        if path.resolve() in inputs:
            raise ValueError("An output file would replace an input file")
        if path.name.casefold() in existing_names and not overwrite:
            raise ValueError(f"Output already exists: {path}. Use --overwrite to replace files")
        if path.exists() and not path.is_file():
            raise ValueError(f"Output is not a regular file: {path}")
    output.mkdir(parents=True, exist_ok=True)
    for path, text in prepared:
        with path.open("w" if overwrite else "x", encoding="utf-8", newline="") as stream:
            stream.write(text)
    return len(prepared)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--usernames", required=True, type=Path, help="UTF-8 file, one username per line")
    parser.add_argument("--template", required=True, type=Path, help="JSONC account template")
    parser.add_argument("--output", required=True, type=Path, help="Directory for generated .jsonc files")
    parser.add_argument("--password-env", help="Read the shared password from this environment variable")
    parser.add_argument("--overwrite", action="store_true", help="Replace existing output files")
    args = parser.parse_args()
    try:
        password = None
        if args.password_env:
            password = os.environ.get(args.password_env)
            if not password:
                raise ValueError("The password environment variable is missing or empty")
        count = generate(args.usernames, args.template, args.output, password, args.overwrite)
    except (ValueError, OSError, EOFError) as error:
        # JSONDecodeError includes no document contents or credentials.
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Generated {count} account files in {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
