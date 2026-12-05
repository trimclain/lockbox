import os
from pathlib import Path


def vault_path() -> Path:
    data_home = Path(os.environ.get("XDG_DATA_HOME", ""))
    if not data_home.is_absolute():
        data_home = Path.home() / ".local" / "share"
    return data_home / "lockbox" / "vault"
