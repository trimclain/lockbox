"""Copy a legacy checkout vault to Lockbox's user data directory."""

import argparse
import os
from fcntl import LOCK_EX, flock
from pathlib import Path
from shutil import copyfileobj
from tempfile import NamedTemporaryFile

from .paths import vault_path


def copy_vault(source: Path, target: Path) -> None:
    with source.open("rb") as original:
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Coordinate with other Lockbox instances using the destination vault.
        with target.with_suffix(".lock").open("a") as lock:
            flock(lock, LOCK_EX)
            with NamedTemporaryFile(dir=target.parent, delete=False) as copy:
                temporary_path = Path(copy.name)
                try:
                    copyfileobj(original, copy)
                    copy.flush()
                    os.fsync(copy.fileno())
                    # Publish the complete copy only if the destination is absent.
                    try:
                        target.hardlink_to(temporary_path)
                    except FileExistsError:
                        raise FileExistsError(f"Vault already exists at {target}") from None
                finally:
                    temporary_path.unlink()


def main() -> None:
    parser = argparse.ArgumentParser(description="Copy a legacy .vault to the user data directory.")
    parser.add_argument("source", nargs="?", type=Path, default=Path(".vault"))
    source = parser.parse_args().source
    target = vault_path()
    try:
        copy_vault(source, target)
    except OSError as error:
        parser.exit(1, f"Could not migrate {source}: {error}\n")
    print(f"Copied {source} to {target}")


if __name__ == "__main__":
    main()
