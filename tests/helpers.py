"Makes up games, players and server answers."

import os
import struct
import tempfile
import unittest

from classes.oppbot_settings import Settings

STEAM_NUMBER = "76561190000000001"


class FolderTest(unittest.TestCase):
    "Runs each test in an empty folder, as the program writes files."

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(folder.name)
        self.settings = Settings()
        self.settings.data.update(
            steamNumber=STEAM_NUMBER, steamAlias="Me", channel="me_ttv")


def answer(steam_number, alias, **results):
    "Returns what the stats server says about a player."
    stat = {
        "leaderboard_id": 4, "wins": 30, "losses": 10, "streak": 2,
        "disputes": 0, "drops": 1, "rank": 7, "ranklevel": 12,
        "lastMatchDate": 0}
    return {
        "result": {"code": 0, "message": "SUCCESS"},
        "statGroups": [{"members": [{
            "name": f"/steam/{steam_number}", "profile_id": 1,
            "alias": alias, "country": "se"}]}],
        "leaderboardStats": [{**stat, **results}]}


def number(value):
    return struct.pack("<I", value)


def text(value):
    return number(len(value)) + value.encode("utf-16le")


def ascii_text(value):
    return number(len(value)) + value.encode("ascii")


def chunk(kind, version, content):
    return (kind + number(version) + number(len(content)) + number(0)
            + bytes(8) + content)


def replay(players, date="30-12-2026 20:15", match_type="automatch"):
    "Returns a replay file. Players are (name, faction, team, type)."
    game_map = (
        number(0) + text("date") + bytes(12) + ascii_text("RelicCOH")
        + ascii_text("2p_angoville") + bytes(20) + text("$100") + number(0)
        + text("$101") + number(0) + number(256) + number(512) + bytes(12))
    options = (
        bytes(16) + number(1) + b"COLS" + number(1) + b"TSSR" + number(1)
        + bytes(5) + text("temp") + bytes(8) + number(0x603872a3) + bytes(23)
        + ascii_text("minor") + bytes(4) + ascii_text("major") + bytes(8)
        + number(2) + ascii_text("x") + ascii_text("2.602")
        + ascii_text("name") + ascii_text(match_type))
    content = chunk(b"DATASDSC", 2004, game_map)
    content += chunk(b"DATABASE", 11, options)
    for name, faction, team, player_type in players:
        content += chunk(
            b"DATAINFO", 6,
            text(name) + bytes([player_type, 0, 0, 0, team, 0, 0, 0])
            + ascii_text(faction) + bytes(8))

    start = number(8) + b"COH__REC" + date.encode("utf-16le") + bytes(2)
    chunky = b"Relic Chunky" + bytes(12) + number(36)
    return (start.ljust(76, b"\0") + chunky.ljust(96, b"\0")
            + chunky.ljust(36, b"\0") + chunk(b"FOLDINFO", 1, content)
            + chunk(b"DATADATA", 1, bytes(100)))
