import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lockbox.migrate import copy_vault


class VaultMigrationTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.source = directory / ".vault"
        self.target = directory / "lockbox" / "vault"
        self.source.write_bytes(b"legacy vault contents")

    def test_copies_vault_without_overwriting(self):
        copy_vault(self.source, self.target)
        self.assertEqual(self.target.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.source.read_bytes(), self.target.read_bytes())

        self.source.write_bytes(b"different vault contents")
        with self.assertRaises(FileExistsError):
            copy_vault(self.source, self.target)
        self.assertEqual(self.target.read_bytes(), b"legacy vault contents")

    def test_failed_copy_does_not_publish_partial_vault(self):
        def partial_copy(_source, target):
            target.write(b"partial contents")
            raise OSError("copy failed")

        with patch("lockbox.migrate.copyfileobj", side_effect=partial_copy):
            with self.assertRaisesRegex(OSError, "copy failed"):
                copy_vault(self.source, self.target)
        self.assertEqual(list(self.target.parent.iterdir()), [self.target.with_suffix(".lock")])
