"Checks on what the user types."

import re

TWITCH_NAME = re.compile(r"[a-z0-9]\w{3,24}", re.ASCII | re.IGNORECASE)


def is_twitch_name(name) -> bool:
    "If this can be a twitch user name."
    return bool(TWITCH_NAME.fullmatch(name or ""))


def is_steam_number(number) -> bool:
    "If this can be a steam64ID."
    number = str(number)
    return len(number) == 17 and number.isascii() and number.isdecimal()
