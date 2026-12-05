# LockBox

A simple offline password manager for Linux.

## Install and launch

You'll need [uv](https://docs.astral.sh/uv/getting-started/installation/) and
Python 3.11 or newer with Tkinter. Run the installer from this repository:

```sh
./install
```

If you already have a `.vault` file from an older version, [copy it to the new
location](#move-an-existing-vault) before opening Lockbox for the first time.
Then launch Lockbox from any directory:

```sh
lockbox
```

uv keeps Lockbox and its locked Python dependencies in a dedicated environment
and adds a launcher, usually at `~/.local/bin/lockbox`. If your shell can't find
the command, run `uv tool update-shell` and open a new shell.

The installer uses `/usr/bin/python3` by default. To use a different Python with
Tkinter, set `LOCKBOX_PYTHON` to its absolute path.

## Where your vault lives

On first launch, Lockbox asks you to choose a password for your encrypted vault.
The vault file is usually at `~/.local/share/lockbox/vault`. If you set
`XDG_DATA_HOME`, Lockbox uses `$XDG_DATA_HOME/lockbox/vault` instead. Back up
that file to keep a copy of your accounts.

Both the installed command and `./start` use the same vault location.

### Move an existing vault

Close Lockbox. In the updated repository directory that still contains your old
`.vault` file, run:

```sh
python3 -m lockbox.migrate
```

If the old vault is elsewhere, pass its path after `lockbox.migrate`.
The command copies the old file and refuses to overwrite an existing vault.
Keep the original until you've opened the copy and confirmed your accounts
are there.

## Update or uninstall

To update, run `./install` again from the updated repository. To uninstall, run:

```sh
uv tool uninstall lockbox
```

This removes the launcher and its Python environment. Your vault stays where
it is and will be available if you reinstall.

## Run from source

Run `./start` from the repository. It creates or updates the project's `.venv`
with the locked dependencies as needed.

To change the window icon, edit `ICON_PATH` in [`lockbox/app.py`](lockbox/app.py)
to use one of the three images in `lockbox/img`. Run `./install` again to apply
the change to the installed command.

If Tkinter is missing, install `python3-tk` on Debian or Ubuntu, or `tk` on Arch
Linux. To use the system Python for the source launcher, run
`uv sync --locked --python /usr/bin/python3` before running `./start`.

## Logs

Lockbox writes warnings and errors to standard error. Use `lockbox --verbose`
or `./start --verbose` to also see startup, shutdown, and successful vault and
account operations. Logs omit account names, logins, and passwords.

## Run checks

```sh
uv run --locked ruff check .
uv run --locked python -m unittest discover -s tests -v
```

GitHub Actions runs these checks on Linux with Python 3.11 on pull requests
and pushes to `main`. The vault tests use dummy accounts and temporary files.
