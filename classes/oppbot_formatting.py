"Fills in the variables of the overlay, stats page and chat formats."

import html
import os
import re

from classes.oppbot_faction import Faction
from classes.oppbot_match_type import MatchType
from classes.oppbot_settings import IMAGE_VARIABLES, TEXT_VARIABLES

VARIABLES = re.compile(
    "(" + "|".join(map(re.escape, TEXT_VARIABLES + IMAGE_VARIABLES)) + ")")

MATCH_TYPE_NAMES = {
    MatchType.CUSTOM: "Basic",
    MatchType.ONES: "1v1",
    MatchType.TWOS: "2v2",
    MatchType.THREES: "3v3",
    MatchType.FOURS: "4v4",
}

IMAGE_FOLDER = "overlay_images"
RANK_ICON_PREFIXES = {
    Faction.PE: "panzer",
    Faction.CW: "brit",
    Faction.US: "us",
    Faction.WM: "heer",
}
NO_IMAGE = '<img src="data:," alt>'


def format_for_chat(text, player, match_type) -> str:
    "Fills in a format as plain text."
    values = text_values(player, match_type)
    return VARIABLES.sub(lambda match: values.get(match.group(), ""), text)


def format_for_html(text, player, match_type) -> str:
    "Fills in a format as html, with a div around each part for the css."
    values = {
        variable: _text_div(variable, value)
        for variable, value in text_values(player, match_type).items()}
    values.update(image_values(player, match_type))
    output = []
    for part in VARIABLES.split(text):
        if VARIABLES.fullmatch(part):
            output.append(values.get(part, ""))
        elif part:
            output.append(f'<div class = "nonVariableText">{part}</div>')
    return "".join(output)


def text_values(player, match_type) -> dict:
    """Returns the value of each text variable that applies to a player.
    Computer players have no stats, so most don't apply to them."""
    values = {
        '$NAME$': clean_name(player.name),
        '$MATCHTYPE$': MATCH_TYPE_NAMES.get(match_type, match_type.name),
    }
    if player.faction:
        values['$FACTION$'] = player.faction.name

    stats = player.stats
    if stats:
        values.update({
            '$COUNTRY$': stats.country or "",
            '$TOTALWINS$': stats.totalWins,
            '$TOTALLOSSES$': stats.totalLosses,
            '$TOTALWLRATIO$': stats.totalWLRatio,
            '$STEAMPROFILE$': stats.steamProfileAddress or "",
            '$COHSTATSLINK$': stats.cohstatsLink or "",
            '$STEAMID$': stats.steamNumber,
            # used if the player has no results for this type of match
            '$WINS$': 0,
            '$LOSSES$': 0,
            '$DISPUTES$': 0,
            '$STREAK$': 0,
            '$DROPS$': 0,
            '$RANK$': "",
            '$LEVEL$': 0,
            '$WLRATIO$': "-",
        })
        result = stats.result_for(match_type, player.faction)
        if result:
            values.update({
                '$WINS$': result.wins,
                '$LOSSES$': result.losses,
                '$DISPUTES$': result.disputes,
                '$STREAK$': result.streak,
                '$DROPS$': result.drops,
                '$RANK$': "" if result.rank == -1 else result.rank,
                '$LEVEL$': 0 if result.rankLevel == -1 else result.rankLevel,
                '$WLRATIO$': result.winLossRatio,
            })
    return {variable: str(value) for variable, value in values.items()}


def image_values(player, match_type) -> dict:
    "Returns the html of each image variable that applies to a player."
    values = {}
    if player.faction:
        icon = f"armies/{player.faction.name.lower()}.png"
        values['$FACTIONICON$'] = _image_div("factionflagimg", icon)

    flag = "flags_small/unknown_flag.png"
    if player.stats and player.stats.country:
        flag = f"flags_small/{player.stats.country.lower()}.png"
    values['$FLAGICON$'] = _image_div("countryflagimg", flag)

    result = None
    if player.stats:
        result = player.stats.result_for(match_type, player.faction)
    if result:
        prefix = RANK_ICON_PREFIXES[player.faction]
        level = str(result.rankLevel).zfill(2)
        values['$LEVELICON$'] = _image_div(
            "rankimg",
            f"ranks/{prefix}_{level}.png",
            "ranks/no_rank_yet.png")
    return values


def clean_name(name) -> str:
    "Prevents a player's name from being taken for a chat command."
    name = str(name or "").lstrip("!")
    if name.startswith(("/", ".")):
        name = " " + name
    return name


def _text_div(variable, value) -> str:
    css_class = variable.strip("$").lower()
    return (
        f'<div class = "textVariables"><div class = "{css_class}">'
        f'{html.escape(value)}</div></div>')


def _image_div(css_class, *choices) -> str:
    "Shows the first image that exists."
    image = NO_IMAGE
    for choice in choices:
        path = f"{IMAGE_FOLDER}/{choice}"
        if os.path.isfile(path):
            image = f'<img src="{html.escape(path)}" >'
            break
    return f'<div class = "{css_class}">{image}</div>'
