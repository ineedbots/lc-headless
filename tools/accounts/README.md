# Account generator

Generate one account `.jsonc` file per username using a shared template. Requires
Python 3 with no additional packages.

Create a UTF-8 `usernames.txt` with one username per line. Blank lines and lines
starting with `#` are ignored.

```text
Alice
Bob Smith
Charlie
```

Run this command from the repository root.

```sh
python tools/accounts/generate.py --usernames usernames.txt --template accounts/example.jsonc.sample --output accounts-generated
```

Use your own account JSONC file as `--template` to copy its script and settings.
The template must contain string `username` and `password` fields. Comments,
formatting and other settings are preserved.

Each account uses the template's password. If it is blank, the tool prompts once
for a shared password with hidden input. For automation, add
`--password-env ACCOUNT_PASSWORD` to read an existing environment variable.

The example creates `Alice.jsonc`, `Bob Smith.jsonc` and `Charlie.jsonc` in
`accounts-generated`. Characters that Windows filenames cannot contain become
underscores. Duplicate usernames and filename collisions are rejected.

Existing files require `--overwrite` to replace them. Set
`scripting.accountsDirectory` in your client configuration to the output directory
to load the generated accounts.

Run the tests from the repository root.

```sh
python -B -m unittest discover -s tools/accounts
```
