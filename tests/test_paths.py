import os
import unittest
from pathlib import Path
from unittest.mock import patch

from lockbox.paths import vault_path


class VaultPathTests(unittest.TestCase):
    def test_absolute_xdg_data_home(self):
        with patch.dict(os.environ, {"XDG_DATA_HOME": "/example/data"}):
            self.assertEqual(vault_path(), Path("/example/data/lockbox/vault"))

    def test_falls_back_to_home(self):
        for value in (None, "", "relative/data"):
            with self.subTest(value=value), patch.dict(os.environ, {"HOME": "/example"}, clear=True):
                if value is not None:
                    os.environ["XDG_DATA_HOME"] = value
                self.assertEqual(vault_path(), Path("/example/.local/share/lockbox/vault"))
