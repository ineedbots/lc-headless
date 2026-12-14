import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import generate


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name)
        self.template = self.root / "template.jsonc"
        self.usernames = self.root / "users.txt"
        self.output = self.root / "accounts"
        self.template.write_text(
            '// "username": "comment"\n{\n'
            '  "username": "", /* keep this */ "password": "shared",\n'
            '  "proxy": {"username": "proxyuser", "password": "proxypass"},\n'
            '  "script": {"file": "bots/mule_trader.py", '
            '"settings": {"url": "https://example.test/*x*/"}}\n}\n',
            encoding="utf-8",
        )
        self.usernames.write_text("# accounts\nAlice\n\nBob Smith\n", encoding="utf-8")

    def run_generator(self, **kwargs):
        return generate.generate(self.usernames, self.template, self.output, **kwargs)

    def test_preserves_comments_settings_and_nested_credentials(self):
        self.assertEqual(self.run_generator(), 2)
        original, _, _ = generate.read_template(self.template)
        for username in ("Alice", "Bob Smith"):
            path = self.output / (username + ".jsonc")
            text, data, _ = generate.read_template(path)
            self.assertEqual(text, original.replace('"username": "",', '"username": ' + json.dumps(username) + ','))
            self.assertEqual(data["username"], username)
            self.assertEqual(data["password"], "shared")
            self.assertEqual(data["proxy"]["password"], "proxypass")

    def test_password_override_is_escaped(self):
        password = 'a"b\\c'
        self.run_generator(password=password)
        self.assertEqual(generate.read_template(self.output / "Alice.jsonc")[1]["password"], password)

    def test_windows_line_endings_are_preserved(self):
        self.template.write_bytes(b'{\r\n"username":"",\r\n"password":"shared"\r\n}\r\n')
        self.run_generator()
        self.assertEqual((self.output / "Alice.jsonc").read_bytes(),
                         b'{\r\n"username":"Alice",\r\n"password":"shared"\r\n}\r\n')

    def test_blank_template_password_prompts_once(self):
        self.template.write_text('{"username":"", "password":""}', encoding="utf-8")
        with patch("generate.getpass.getpass", return_value="prompted") as prompt:
            self.run_generator()
        prompt.assert_called_once()
        self.assertEqual(generate.read_template(self.output / "Alice.jsonc")[1]["password"], "prompted")

    def test_existing_output_stops_before_any_writes(self):
        self.output.mkdir()
        path = self.output / "Bob Smith.jsonc"
        path.write_text("original", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.run_generator()
        self.assertFalse((self.output / "Alice.jsonc").exists())
        self.assertEqual(path.read_text(), "original")
        self.assertEqual(self.run_generator(overwrite=True), 2)

    def test_invalid_usernames_and_collisions_do_not_create_output(self):
        for usernames in ("Alice\nalice", "a/b\na_b", "CON", "........", "too_long_username", ""):
            with self.subTest(usernames=usernames):
                self.usernames.write_text(usernames, encoding="utf-8")
                with self.assertRaises(ValueError):
                    self.run_generator()
                self.assertFalse(self.output.exists())

    def test_rejects_invalid_template(self):
        for template in ('{}', '[]', '{"username":"", "password":"x",}',
                         '{"username":"", "username":"x", "password":"x"}'):
            with self.subTest(template=template):
                self.template.write_text(template, encoding="utf-8")
                with self.assertRaises(ValueError):
                    self.run_generator()
                self.assertFalse(self.output.exists())

    def test_input_template_cannot_be_overwritten(self):
        self.usernames.write_text("template", encoding="utf-8")
        with self.assertRaises(ValueError):
            generate.generate(self.usernames, self.template, self.root, overwrite=True)


if __name__ == "__main__":
    unittest.main()
