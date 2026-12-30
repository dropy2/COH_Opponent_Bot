import json
import pathlib
import threading
from unittest import mock

from classes.oppbot_game_data import STEAM_NEEDLE, GameData
from classes.oppbot_game_process import GameProcess
from classes.oppbot_match_type import MatchType
from classes.oppbot_memory_monitor import MemoryMonitor
from classes.oppbot_stats_request import StatsRequest
from tests.helpers import STEAM_NUMBER, FolderTest, answer, replay

NAMES = {
    STEAM_NUMBER: "Me", "76561190000000002": "Bobby",
    "76561190000000003": "Bob"}
PLAYERS = [("Me", "axis", 0, 0), ("Bob", "allies", 1, 2)]


class FakeProcess(GameProcess):
    "A game of which the memory is a few pieces of data."

    def __init__(self):
        super().__init__(1, 1, 0)
        self.running = True
        self.replay = None
        self.watched = b""
        self.records = b"".join(
            ("/steam/" + number).encode("utf-16le") + bytes(8)
            + name.encode("utf-16le") + bytes(200)
            for number, name in NAMES.items())
        self.searches = 0

    def is_running(self):
        return self.running

    def close(self):
        pass

    def follow_pointers(self, offset, offsets):
        if offset == 0x8F80E0 and self.watched:
            return 0x3000
        if not self.replay:
            return None
        return {0x901EA8: 0x1000, 0x902030: 0x2000}.get(offset)

    def read_float(self, address):
        return 1.0

    def read_bytes(self, address, size):
        if address == 0x2000:
            return self.replay
        if address == 0x3000:
            return self.watched
        return self.records[address - 0x100000:][:size]

    def search(self, needle):
        self.searches += 1
        start = self.records.find(needle)
        while start != -1:
            yield 0x100000 + start
            start = self.records.find(needle, start + 1)


class GameTest(FolderTest):

    def setUp(self):
        super().setUp()
        GameData._known_game = None
        StatsRequest._cache.clear()
        self.process = FakeProcess()
        self.requests = []
        self.server_works = True
        for target, name, replacement in (
            (GameProcess, "find", lambda: (
                self.process if self.process.running else None)),
            (StatsRequest, "_read", self.answer),
        ):
            patch = mock.patch.object(target, name, replacement)
            patch.start()
            self.addCleanup(patch.stop)
        self.console = mock.Mock()
        self.monitor = MemoryMonitor(self.settings, console=self.console)

    def answer(self, url):
        number = url.split("steamUserID=")[1][:17]
        self.requests.append(number)
        if not self.server_works:
            raise TimeoutError
        return json.dumps(answer(number, NAMES[number]))

    def overlay(self):
        path = pathlib.Path("overlay.html")
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def test_needle_fits_the_records(self):
        self.assertIn(STEAM_NEEDLE, self.process.records)

    def test_players_are_looked_up_once(self):
        self.process.replay = replay(PLAYERS)
        for _ in range(5):
            self.monitor.check_game()
        self.assertEqual(self.process.searches, 1)
        self.assertIn("Bob", self.overlay())
        self.assertEqual(self.monitor.gameData.matchType, MatchType.ONES)
        # a chat command uses what is already known
        other = GameData(self.settings)
        self.assertTrue(other.get_data_from_game())
        self.assertEqual(self.process.searches, 1)
        self.assertEqual(other.playerList[1].stats.steamNumber,
                         "76561190000000003")

    def test_name_that_starts_the_same(self):
        # Bobby comes first in memory, and must not be taken for Bob.
        self.process.replay = replay(PLAYERS)
        self.monitor.check_game()
        bob = self.monitor.gameData.playerList[1]
        self.assertEqual(bob.stats.alias, "Bob")

    def test_game_over(self):
        self.process.replay = replay(PLAYERS)
        self.monitor.check_game()
        self.process.replay = None
        self.monitor.check_game()
        self.assertNotIn("Bob", self.overlay())

    def test_game_crashes(self):
        self.process.replay = replay(PLAYERS)
        self.monitor.check_game()
        self.process.running = False
        self.monitor.check_game()
        self.assertNotIn("Bob", self.overlay())

    def test_next_game_starts_between_checks(self):
        self.process.replay = replay(PLAYERS)
        self.monitor.check_game()
        self.process.replay = replay(
            [PLAYERS[0], ("Bobby", "allies", 1, 2)], "30-12-2026 21:15")
        self.monitor.check_game()
        self.assertIn("Bobby", self.overlay())

    def test_server_comes_back(self):
        self.process.replay = replay(PLAYERS)
        self.server_works = False
        for _ in range(30):
            self.monitor.check_game()
        self.assertEqual(self.overlay(), "")
        self.assertLess(self.process.searches, 10)
        self.server_works = True
        for _ in range(12):
            self.monitor.check_game()
        self.assertIn("Bob", self.overlay())

    def test_computers(self):
        self.process.replay = replay(
            [PLAYERS[0], ("CPU - Hard", "allies", 1, 1)])
        self.monitor.check_game()
        data = self.monitor.gameData
        self.assertEqual((data.numberOfHumans, data.numberOfComputers,
                          data.hardCPUCount), (1, 1, 1))
        self.assertEqual(data.matchType, MatchType.CUSTOM)
        self.assertIn(
            mock.call("Game with 1 computer AI, (0) Easy, (0) Normal, "
                      "(1) Hard, (0) Expert."),
            self.console.write.mock_calls)

    def test_watching_a_replay(self):
        self.settings.data['playbackPath'] = ""
        data = GameData(self.settings)
        for name in ("missing.rec", "game.rec"):
            pathlib.Path("game.rec").write_bytes(replay(PLAYERS))
            self.process.watched = (
                f"PLAYBACK:{name}\0".encode("utf-16le") + b"\xff" * 50)
            self.assertEqual(data.get_data_from_game(), name == "game.rec")
        self.assertFalse(data.live_game)
        self.assertEqual(self.process.searches, 0)
        self.assertTrue(data.output_opponent_data())
        self.assertIn("Bob", self.overlay())
        self.process.watched = "something else".encode("utf-16le")
        self.assertFalse(data.get_data_from_game())

    def test_automatic_trigger_is_off(self):
        self.settings.data['automaticTrigger'] = False
        self.process.replay = replay(PLAYERS)
        self.monitor.check_game()
        self.assertEqual(self.overlay(), "")

    def test_messages(self):
        self.monitor.irc_client = mock.Mock()
        self.process.replay = replay(PLAYERS)
        self.monitor.check_game()
        chat = self.monitor.irc_client.send_private_message_to_IRC
        chat.assert_called_once()
        self.assertIn("Bob : se : US : 1v1 Rank 7", chat.call_args.args[0])
        bot = self.monitor.irc_client.send_message_to_opponentbot_channel
        self.assertEqual(
            bot.call_args_list[0].args[0],
            f"!setsteam,me_ttv,{STEAM_NUMBER}")
        self.assertRegex(
            bot.call_args_list[1].args[0],
            r"^!start,me_ttv,2026-12-3\d \d\d:15:00,2,0,2,2,1,1,500,1,\$100,"
            r"RelicCOH,76561190000000001,WM,0,76561190000000003,US,1$")

    def test_problem_does_not_stop_the_monitor(self):
        checked = threading.Semaphore(0)

        def fail():
            checked.release()
            raise RuntimeError("test")

        self.monitor.poll_interval = 0.01
        with mock.patch.object(self.monitor, "check_game", fail), \
                self.assertLogs(level="ERROR"):
            self.monitor.start()
            for _ in range(3):
                self.assertTrue(checked.acquire(timeout=5))
            self.monitor.close()
            self.monitor.join(5)
        self.assertFalse(self.monitor.is_alive())

    def test_server_refuses(self):
        self.monitor.gameData.playerList = [mock.Mock()]
        refusal = json.dumps({
            "info": "DENIED", "reason": "why", "message": None,
            "result": {"message": "FAILED"}})
        with mock.patch.object(StatsRequest, "_read", lambda *_: refusal):
            self.assertFalse(self.monitor.gameData.output_opponent_data())
        self.assertIn(mock.call("why"), self.console.write.mock_calls)
        self.assertEqual(self.overlay(), "")
