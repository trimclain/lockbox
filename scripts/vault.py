"""Versioned, password-encrypted storage for Lockbox accounts."""

import base64
import json
import os
import tempfile
from fcntl import LOCK_EX, flock
from pathlib import Path

from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

VERSION = 1
KDF_SETTINGS = {"name": "argon2id", "memory_cost": 2**16, "iterations": 3, "lanes": 4}


class Vault:
    def __init__(self, path: Path):
        self.path = path
        self.accounts: dict[str, str] = {}
        self._contents = None

    def unlock(self, password: str) -> None:
        contents = self.path.read_bytes()
        try:
            header = json.loads(contents)
            if header["version"] != VERSION or header["kdf"] != KDF_SETTINGS:
                raise ValueError
            salt = base64.b64decode(header["salt"], validate=True)
            token = header["token"].encode("ascii")
            if len(salt) != 16:
                raise ValueError
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise ValueError("The vault format is invalid or unsupported.") from error

        cipher = self._derive_cipher(password, salt)
        accounts = json.loads(cipher.decrypt(token))
        if not isinstance(accounts, dict) or not all(
            isinstance(value, str) for value in accounts.values()
        ):
            raise ValueError("The vault's account data is invalid.")

        self.accounts = accounts
        self._cipher = cipher
        self._salt = salt
        self._contents = contents

    def change_password(self, password: str) -> None:
        salt = os.urandom(16)
        cipher = self._derive_cipher(password, salt)
        self._write(self.accounts, cipher, salt)
        self._cipher = cipher
        self._salt = salt

    def save(self, accounts: dict[str, str]) -> None:
        self._write(accounts, self._cipher, self._salt)
        self.accounts = accounts

    @staticmethod
    def _derive_cipher(password: str, salt: bytes) -> Fernet:
        try:
            kdf = Argon2id(
                salt=salt,
                length=32,
                iterations=KDF_SETTINGS["iterations"],
                lanes=KDF_SETTINGS["lanes"],
                memory_cost=KDF_SETTINGS["memory_cost"],
            )
            key = kdf.derive(password.encode("utf-8"))
        except UnsupportedAlgorithm as error:
            raise ValueError("This cryptography installation does not support Argon2id.") from error
        except MemoryError as error:
            raise ValueError("There is not enough memory to derive the vault key.") from error
        return Fernet(base64.urlsafe_b64encode(key))

    def _write(self, accounts: dict[str, str], cipher: Fernet, salt: bytes) -> None:
        token = cipher.encrypt(json.dumps(accounts).encode("utf-8"))
        contents = json.dumps({
            "version": VERSION,
            "kdf": KDF_SETTINGS,
            "salt": base64.b64encode(salt).decode("ascii"),
            "token": token.decode("ascii"),
        }).encode("utf-8")

        # Serialize writes across app instances, then reject edits from stale sessions.
        with self.path.with_suffix(".lock").open("a") as lock:
            flock(lock, LOCK_EX)
            try:
                current = self.path.read_bytes()
            except FileNotFoundError:
                current = None
            if current != self._contents:
                raise OSError("The vault changed on disk. Reopen Lockbox and try again.")

            with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as file:
                temp_path = Path(file.name)
                try:
                    file.write(contents)
                    file.flush()
                    os.fsync(file.fileno())
                    temp_path.replace(self.path)
                finally:
                    temp_path.unlink(missing_ok=True)
            self._contents = contents
