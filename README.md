# LockBox

A very simple offline Password Manager

## Installation

1. Install required software
```
make
```
2. Source the venv
```
source .venv/bin/activate
```
3. Install required modules
```
make reqs
```

## How to use
Run from the project directory
```
./start
```

The launcher uses the project's virtual environment when present, so you only
need to activate it during installation.

On first launch, choose and confirm a vault password. Lockbox stores your
encrypted accounts in `.vault` next to `main.py`. Back up that file to keep a
copy of your vault.
