import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cryptography.fernet import InvalidToken

from lockbox.vault import Vault


class VaultTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(directory) / ".vault"
        self.password = "dummy master password"
        self.accounts = {"example.test": "Login: alice\nPassword: dummy secret"}
        self.vault = Vault(self.path)
        self.vault.change_password(self.password)
        self.vault.save(self.accounts)

    def test_saved_accounts_reopen(self):
        reopened = Vault(self.path)
        reopened.unlock(self.password)

        self.assertEqual(reopened.accounts, self.accounts)
        self.assertNotIn(b"dummy secret", self.path.read_bytes())

    def test_wrong_password_leaves_vault_untouched(self):
        contents = self.path.read_bytes()
        locked = Vault(self.path)

        with self.assertRaises(InvalidToken):
            locked.unlock("wrong password")

        self.assertEqual(locked.accounts, {})
        self.assertEqual(self.path.read_bytes(), contents)

    def test_corrupt_file_is_rejected(self):
        self.path.write_bytes(b'{"version":')

        with self.assertRaisesRegex(ValueError, "vault format is invalid"):
            Vault(self.path).unlock(self.password)

    def test_failed_replace_preserves_previous_vault(self):
        contents = self.path.read_bytes()
        files = set(self.path.parent.iterdir())
        updated_accounts = {"example.test": "updated dummy credential"}

        with patch.object(Path, "replace", side_effect=OSError("simulated write failure")):
            with self.assertRaisesRegex(OSError, "simulated write failure"):
                self.vault.save(updated_accounts)

        reopened = Vault(self.path)
        reopened.unlock(self.password)
        self.assertEqual(reopened.accounts, self.accounts)
        self.assertEqual(self.vault.accounts, self.accounts)
        self.assertEqual(self.path.read_bytes(), contents)
        self.assertEqual(set(self.path.parent.iterdir()), files)
