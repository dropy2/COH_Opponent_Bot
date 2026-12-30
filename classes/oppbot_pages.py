"Writes the overlay and stats web pages."

import hashlib
import json
import logging
import os
import pathlib
import urllib.parse

from classes.oppbot_faction import Faction
from classes.oppbot_files import write_text
from classes.oppbot_formatting import format_for_html
from classes.oppbot_match_type import MatchType
from classes.oppbot_overlay_templates import OverlayTemplates

OVERLAY_PAGE = "overlay.html"
STATS_PAGE = "stats.html"

# Which formats to use for each type of match.
FORMAT_NAMES = {
    MatchType.ONES: "1v1",
    MatchType.TWOS: "2v2",
    MatchType.THREES: "3v3",
    MatchType.FOURS: "4v4",
    MatchType.CUSTOM: "custom",
}


def _write_page(path, template, css_path="", **content):
    "Writes a page, and the script that tells an open page about it."
    css = _css_address(css_path)
    version_file = path.replace(".html", "_version.js")
    version = hashlib.sha256(
        json.dumps([css, content]).encode("utf-8")).hexdigest()[:16]
    try:
        write_text(path, template.substitute(
            css=css, version=version, version_file=version_file, **content))
        write_text(version_file, f'pageVersion("{version}");\n')
    except OSError:
        logging.exception("Could not write %s", path)


def _css_address(css_path) -> str:
    if not css_path:
        return ""
    if os.path.isabs(css_path):
        return pathlib.Path(css_path).as_uri()
    return urllib.parse.quote(css_path.replace("\\", "/"))


def _ensure_css(css_path):
    "Creates the style sheet from the template if there is none."
    if css_path and not os.path.isfile(css_path):
        try:
            write_text(css_path, OverlayTemplates.overlaycss)
        except OSError:
            logging.exception("Could not write %s", css_path)


def clear_overlay():
    "Makes the overlay empty."
    _write_page(
        OVERLAY_PAGE, OverlayTemplates.overlayhtml, team1="", team2="")


def clear_stats():
    "Makes the stats page empty."
    _write_page(STATS_PAGE, OverlayTemplates.statshtml, stats="")


def write_overlay(settings, players, match_type, automatch, live_game):
    "Shows the players of a game, with the user's own team on the left."
    allies = [player for player in players
              if player.name and player.faction in (Faction.US, Faction.CW)]
    axis = [player for player in players
            if player.name and player.faction in (Faction.WM, Faction.PE)]

    own_number = str(settings.data.get('steamNumber'))
    left, right = allies, axis
    if any(player.stats and player.stats.steamNumber == own_number
           for player in axis):
        left, right = axis, allies

    format_name = "default"
    if live_game:
        format_name = FORMAT_NAMES.get(match_type, "default")

    teams = []
    # Players 1 to 4 are on the user's team and 5 to 8 are the opponents.
    for team, side, first in ((left, "left", 1), (right, "right", 5)):
        text = settings.data.get(f'overlay_{format_name}_{side}_pf') or ""
        output = "".join(
            _overlay_player(settings, text, player, number, match_type, side)
            for number, player in enumerate(team, first))
        output = f'<div class = "{match_type.name}">{output}\n</div>'
        if automatch:
            output = f'<div class = "AUTOMATCH">\n{output}\n</div>'
        teams.append(output)

    css_path = settings.data.get('css_style_custom')
    _ensure_css(css_path)
    _write_page(
        OVERLAY_PAGE, OverlayTemplates.overlayhtml, css_path,
        team1=teams[0], team2=teams[1])


def _overlay_player(settings, text, player, number, match_type, side) -> str:
    "Returns a player's line, inside divs that the css can refer to."
    classes = [player.faction.name]
    if player.is_computer:
        classes.append("CPU")
    elif player.is_human:
        classes.append("HUMAN")
    elif player.is_remote_human:
        classes.append("REMOTE_HUMAN")
    if side == "left" and player.name == settings.data.get('steamAlias'):
        classes.append("player_main")
    classes.append(f"player{number}")

    output = format_for_html(text, player, match_type)
    for css_class in classes:
        output = f'<div class = "{css_class}">{output}</div>'
    return "\n" + output


def write_stats(settings, player):
    "Shows all results of a player that the settings ask for."
    shown_match_type = settings.get_int('display_match_type')
    shown_faction = settings.get_int('display_faction')
    text = settings.data.get('overlay_display_pf') or ""

    output = ""
    for match_type in MatchType:
        if shown_match_type not in (-1, match_type.value):
            continue
        for faction in Faction:
            if shown_faction not in (-1, faction.value):
                continue
            if player.stats.result_for(match_type, faction):
                player.faction = faction
                output += (
                    f'<div class = "{match_type.name}">'
                    f'<div class = "{faction.name}">'
                    f'{format_for_html(text, player, match_type)}'
                    '</div></div>')

    css_path = settings.data.get('css_style_display')
    _ensure_css(css_path)
    _write_page(
        STATS_PAGE, OverlayTemplates.statshtml, css_path, stats=output)
