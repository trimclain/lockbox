# LockBox

A simple offline password manager for Linux.

## Run from source

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and make
sure Python 3.11 or newer has Tkinter available. From the project directory, run:

```sh
uv sync --locked
./start
```

`uv` puts the locked dependencies in `.venv`. The launcher uses that
environment automatically.

If the app reports that Tkinter is missing, install `python3-tk` on Debian or
Ubuntu, or `tk` on Arch Linux. Then run `uv sync --locked --python /usr/bin/python3`
to select the system interpreter with Tk support.

## Vault

On first launch, choose and confirm a vault password. Lockbox stores your
encrypted accounts in `.vault` next to `main.py`. Back up that file to keep a
copy of your vault.

## Logging

Lockbox writes warnings and errors to standard error. Run `./start --verbose`
to also see startup, shutdown, and successful vault and account operations.
Log messages omit account names, logins, and passwords.

## Run checks

```sh
uv run --locked ruff check .
uv run --locked python -m unittest discover -s tests -v
```

GitHub Actions runs these checks on Linux with Python 3.11 on pull requests
and pushes to `main`. The vault tests use dummy accounts and temporary files.
