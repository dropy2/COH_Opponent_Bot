import os
import pathlib
import re
import unittest

from classes import oppbot_pages as pages
from classes.oppbot_faction import Faction
from classes.oppbot_formatting import format_for_chat, format_for_html
from classes.oppbot_match_type import MatchType
from classes.oppbot_player import Player
from classes.oppbot_player_stat import PlayerStat
from tests.helpers import STEAM_NUMBER, FolderTest, answer

OTHER = "76561190000000002"


def player(name, faction, steam_number=OTHER, **results):
    return Player(
        name, faction=faction,
        stats=PlayerStat(answer(steam_number, name, **results), steam_number))


def read(path):
    return pathlib.Path(path).read_text(encoding="utf-8")


class PlayerStatTest(unittest.TestCase):

    def test_totals(self):
        stats = PlayerStat(answer(OTHER, "a"), OTHER)
        self.assertEqual(stats.totalWLRatio, "3.0")
        stats = PlayerStat(answer(OTHER, "a", losses=0), OTHER)
        self.assertEqual(stats.totalWLRatio, "Undefeated")
        stats = PlayerStat(answer(OTHER, "a", losses=0, wins=0), OTHER)
        self.assertEqual(stats.totalWLRatio, "-")

    def test_unknown_leaderboard(self):
        stats = PlayerStat(answer(OTHER, "a", leaderboard_id=999), OTHER)
        self.assertEqual(stats.leaderboardData, {})

    def test_missing_parts(self):
        PlayerStat({"statGroups": None, "leaderboardStats": None}, OTHER)


class FormattingTest(unittest.TestCase):

    def test_chat(self):
        text = "$NAME$:$COUNTRY$:$FACTION$:$MATCHTYPE$:lvl$LEVEL$:$RANK$"
        self.assertEqual(
            format_for_chat(text, player("!/a", Faction.US), MatchType.ONES),
            " /a:se:US:1v1:lvl12:7")
        self.assertEqual(
            format_for_chat(
                text, player("a", Faction.US, rank=-1, ranklevel=-1),
                MatchType.ONES),
            "a:se:US:1v1:lvl0:")
        self.assertEqual(
            format_for_chat(
                text, Player("CPU", faction=Faction.WM), MatchType.CUSTOM),
            "CPU::WM:Basic:lvl:")

    def test_names_are_not_formats_or_html(self):
        output = format_for_html(
            "$NAME$", player("<b>$RANK$", Faction.US), MatchType.ONES)
        self.assertIn("&lt;b&gt;$RANK$", output)


class PagesTest(FolderTest):

    def setUp(self):
        super().setUp()
        for image in ("ranks/us_12", "ranks/no_rank_yet", "armies/us",
                      "armies/wm", "flags_small/se",
                      "flags_small/unknown_flag"):
            path = pathlib.Path("overlay_images", image + ".png")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

    def write(self, players, match_type=MatchType.ONES):
        pages.write_overlay(self.settings, players, match_type, True, True)
        output = read(pages.OVERLAY_PAGE)
        left, right = output.split('<div class = "opponentTeam">')
        return left, right

    def test_own_team_is_left(self):
        me = player("Me", Faction.WM, STEAM_NUMBER)
        other = player("Other", Faction.US)
        left, right = self.write([other, me])
        self.assertIn("Me", left)
        self.assertIn('class = "player_main"', left)
        self.assertIn('class = "player1"', left)
        self.assertIn("Other", right)
        self.assertIn('class = "player5"', right)
        self.assertIn('src="overlay_images/ranks/us_12.png"', right)

    def test_empty_team(self):
        left, right = self.write([player("Other", Faction.WM)])
        self.assertNotIn("Other", left)
        self.assertIn("Other", right)

    def test_rank_is_not_taken_from_the_previous_player(self):
        self.settings.data['overlay_1v1_left_pf'] = "$LEVELICON$"
        left, _ = self.write([
            player("a", Faction.US), Player("CPU", faction=Faction.US)])
        self.assertEqual(left.count("rankimg"), 1)

    def test_missing_css_is_created(self):
        self.write([player("a", Faction.US)])
        self.assertIn(".container", read("styles/overlay_style.css"))

    def test_version_changes_with_the_content(self):
        versions = []
        for name in ("a", "a", "b"):
            self.write([player(name, Faction.US)])
            version = read("overlay_version.js")
            self.assertIn(
                re.search(r'"(\w+)"', version).group(1),
                read(pages.OVERLAY_PAGE))
            versions.append(version)
        self.assertEqual(versions[0], versions[1])
        self.assertNotEqual(versions[1], versions[2])

    def test_clear(self):
        self.write([player("Someone", Faction.US)])
        pages.clear_overlay()
        self.assertNotIn("Someone", read(pages.OVERLAY_PAGE))
        pages.clear_stats()
        self.assertTrue(os.path.isfile(pages.STATS_PAGE))

    def test_stats(self):
        someone = player("Someone", Faction.US)
        pages.write_stats(self.settings, someone)
        self.assertIn("Someone", read(pages.STATS_PAGE))
        self.settings.data['display_faction'] = Faction.WM.value
        pages.write_stats(self.settings, someone)
        self.assertNotIn("Someone", read(pages.STATS_PAGE))
