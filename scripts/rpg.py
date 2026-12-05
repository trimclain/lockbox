#!/usr/bin/env python3

import secrets
import string

CHARS = string.ascii_letters + string.digits * 4


def generate_password(stringLength=None):
    if stringLength is None:
        stringLength = 10 + secrets.randbelow(11)
    return ''.join(secrets.choice(CHARS) for _ in range(stringLength))


if __name__ == "__main__":
    print(generate_password())
