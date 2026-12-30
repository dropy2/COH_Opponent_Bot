import datetime
import random
import unittest

from classes.oppbot_replay_parser import ReplayParser
from tests.helpers import replay

PLAYERS = [("Me", "allies", 0, 0), ("Åke 한국인", "axis_panzer_elite", 1, 2)]


def parse(data):
    parser = ReplayParser()
    parser.data = data
    parser.process_data()
    return parser


class ReplayParserTest(unittest.TestCase):

    def test_header(self):
        parser = parse(replay(PLAYERS))
        self.assertTrue(parser.success)
        self.assertEqual(
            [player['name'] for player in parser.playerList],
            ["Me", "Åke 한국인"])
        self.assertEqual(parser.playerList[1], {
            'name': "Åke 한국인", 'faction': "axis_panzer_elite",
            'team': 1, 'player_type': 2})
        self.assertEqual(parser.matchType, "automatch")
        self.assertEqual(parser.mapName, "$100")
        self.assertEqual(parser.mapDescription, "$101")
        self.assertEqual((parser.mapWidth, parser.mapHeight), (256, 512))
        self.assertEqual(parser.VPCount, 500)
        self.assertIs(parser.randomStart, True)
        self.assertIs(parser.highResources, True)

    def test_cut_off_after_the_players(self):
        # as happens with data that is read from memory
        self.assertTrue(parse(replay(PLAYERS)[:-100]).success)

    def test_every_cut_off_ends(self):
        data = replay(PLAYERS)
        for length in range(0, len(data), 7):
            parse(data[:length])  # must neither hang nor raise

    def test_garbage_ends(self):
        source = random.Random(1)
        self.assertFalse(parse(b"").success)
        data = bytearray(replay(PLAYERS))
        for _ in range(3000):
            damaged = bytearray(data)
            for _ in range(5):
                damaged[source.randrange(len(damaged))] = source.randrange(256)
            parse(bytes(damaged))

    def test_dates(self):
        for text, expected in {
            "30-12-2026 20:15": (2026, 12, 30, 20, 15),
            "1/2/2026 3:04 PM": (2026, 1, 2, 15, 4),
            "12/25/2026 10:30 PM": (2026, 12, 25, 22, 30),
            "05/06/2026 10:30 AM": (2026, 5, 6, 10, 30),
            "1/2/2026 12:00 PM": (2026, 1, 2, 12, 0),
            "1/2/2026 12:00 AM": (2026, 1, 2, 0, 0),
            "2026-01-02 오후 12:30": (2026, 1, 2, 12, 30),
            "2026-01-02 오후 1:30": (2026, 1, 2, 13, 30),
            "2026-01-02 오전 9:30": (2026, 1, 2, 9, 30),
            "2026/01/02 15:30": (2026, 1, 2, 15, 30),
        }.items():
            with self.subTest(text):
                self.assertEqual(
                    ReplayParser.decode_date(text),
                    datetime.datetime(*expected))
        self.assertIsNone(ReplayParser.decode_date("99-99-2026 20:15"))
        self.assertIsNone(ReplayParser.decode_date(""))
