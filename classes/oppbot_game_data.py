"Finds out who is playing in the current game."

import datetime
import logging
import threading

from classes import oppbot_pages as pages
from classes.oppbot_faction import Faction
from classes.oppbot_formatting import format_for_chat
from classes.oppbot_game_process import GameProcess
from classes.oppbot_match_type import MatchType
from classes.oppbot_player import Player
from classes.oppbot_replay_parser import ReplayParser
from classes.oppbot_stats_request import StatsRequest
from classes.oppbot_ucs import UCS

# Twitch doesn't accept longer messages.
CHAT_MESSAGE_LENGTH = 500

# Pointer chains, each an offset in the game's module followed by the offsets
# to add on the way.

# Manpower, fuel and munitions of the player, which only exist in a game.
RESOURCES_POINTER = (0x00901EA8, (0xC, 0xC, 0x18, 0x10, 0x24, 0x18, 0x0))
RESOURCE_OFFSETS = (0x264, 0x268, 0x26C)

# The replay that is recorded while a game is played.
LIVE_REPLAY_POINTERS = (
    (0x00902030, (0x28, 0x160, 0x4, 0x84, 0x2C, 0x110, 0x0)),
    (0x00902030, (0x28, 0x160, 0x4, 0x84, 0x24, 0x110, 0x0)),
)
# Tried in this order: reading fails if the memory behind it isn't mapped.
LIVE_REPLAY_SIZES = (16000, 4000)
REPLAY_MARKER = b"COH__REC"

# The name of the replay that is being watched.
PLAYBACK_POINTERS = (
    (0x008F80E0, (0x0, 0x90, 0x160, 0x4, 0xE90, 0x8CC, 0x0)),
    (0x009017E8, (0x1C, 0x0, 0xE8C, 0x8CC, 0x0)),
    (0x00901B4C, (0x84, 0x4, 0x160, 0x4, 0xE90, 0x8CC, 0x0)),
    (0x00902030, (0x28, 0x160, 0x4, 0xE90, 0x8CC, 0x0)),
)
PLAYBACK_PREFIX = "PLAYBACK:"

# The game keeps a text like "/steam/76561198000000000" for each player, and
# the player's name follows at a fixed distance.
STEAM_PREFIX = "/steam/"
STEAM_NEEDLE = (STEAM_PREFIX + "7656119").encode("utf-16le")
STEAM_TEXT_SIZE = 2 * (len(STEAM_PREFIX) + 17)
NAME_OFFSET = 56
# How many of the steam numbers that may belong to a name to look up.
MOST_CANDIDATES = 5


class GameData:
    "Contains information about the current COH1 game and players."

    # The stats of the players in the last game that was looked up, shared by
    # all instances. Looking them up means searching through all of the
    # game's memory, so it is done once for each game.
    _known_game = None
    _known_stats = None
    _lookup_lock = threading.Lock()

    def __init__(self, settings, irc_client=None, console=None):
        self.settings = settings
        self.irc_client = irc_client
        # Anything with a write method that takes a message.
        self.console = console

        self.process = None
        self.game_in_progress = False
        self.live_game = False
        self.replay_full_path = ""
        # Identifies the game that the data below is about.
        self.game_id = None

        self.clear_data()

    def clear_data(self):
        "Clears everything that is known about the game."
        self.playerList = []
        self.numberOfHumans = 0
        self.numberOfComputers = 0
        self.easyCPUCount = 0
        self.normalCPUCount = 0
        self.hardCPUCount = 0
        self.expertCPUCount = 0
        self.numberOfPlayers = 0
        self.slots = 0
        self.matchType = MatchType.CUSTOM
        self.gameStartedDate = None
        self.randomStart = None
        self.highResources = None
        self.VPCount = None
        self.automatch = None
        self.mapName = None
        self.mapNameFull = ""
        self.modName = None
        self.mapDescription = None
        self.mapDescriptionFull = ""
        self.gameDescriptionString = ""

    def close(self):
        "Releases the game process."
        if self.process:
            self.process.close()
            self.process = None

    @property
    def coh_running(self) -> bool:
        "If the game was running when it was last looked for."
        return self.process is not None

    # Reading the game

    def check_for_game(self) -> bool:
        "Finds out if a game is in progress. This takes very little time."
        self.game_in_progress = False
        if self.process and not self.process.is_running():
            self.close()
        if not self.process:
            self.process = GameProcess.find()
        if not self.process:
            self.live_game = False
            return False

        address = self.process.follow_pointers(*RESOURCES_POINTER)
        self.game_in_progress = address is not None and all(
            self.process.read_float(address + offset) is not None
            for offset in RESOURCE_OFFSETS)
        return self.game_in_progress

    def get_data_from_game(self) -> bool:
        """Gets everything about the current game. Returns False if there is
        no game, or if the players could not be looked up yet."""
        self.check_for_game()
        if not self.process:
            return False
        replay = self._read_live_replay()
        self.live_game = replay is not None
        if not replay:
            replay = self._read_watched_replay()
        if not replay:
            return False

        game_id = (
            self.process.process_id, self.live_game, replay.localDateString,
            replay.mapFileName, replay.replayName,
            tuple(tuple(player.values()) for player in replay.playerList))
        if game_id == self.game_id:
            return True  # nothing changed

        self.game_id = None
        self.clear_data()
        self._use_replay(replay)
        if self.live_game and not self._find_stats(game_id):
            return False
        self.game_id = game_id
        logging.info("Found a game with %s players", len(self.playerList))
        return True

    def _read_live_replay(self) -> ReplayParser | None:
        "Reads the replay of the game that is being played."
        for pointer in LIVE_REPLAY_POINTERS:
            address = self.process.follow_pointers(*pointer)
            if address is None:
                continue
            for size in LIVE_REPLAY_SIZES:
                data = self.process.read_bytes(address, size)
                if data:
                    break
            if data and data[4:12] == REPLAY_MARKER:
                replay = ReplayParser()
                replay.data = data
                if replay.process_data():
                    return replay
        return None

    def _read_watched_replay(self) -> ReplayParser | None:
        "Reads the replay file that is being watched."
        for pointer in PLAYBACK_POINTERS:
            address = self.process.follow_pointers(*pointer)
            if address is None:
                continue
            data = self.process.read_bytes(address, 300)
            text = _null_terminated(data) if data else ""
            if not text.upper().startswith(PLAYBACK_PREFIX):
                continue
            path = (self.settings.data.get('playbackPath')
                    + text[len(PLAYBACK_PREFIX):])
            try:
                replay = ReplayParser(filePath=path)
            except OSError as e:
                logging.info("Could not read the replay: %s", e)
                continue
            if replay.success:
                self.replay_full_path = path
                return replay
        return None

    def _use_replay(self, replay):
        "Copies what a replay header says about the game."
        self.gameStartedDate = replay.localDate
        self.randomStart = replay.randomStart
        self.highResources = replay.highResources
        self.VPCount = replay.VPCount
        # Korean replays don't contain a matchType string
        self.automatch = (replay.matchType or "").lower() == "automatch"
        self.mapName = replay.mapName
        self.mapDescription = replay.mapDescription
        self.modName = replay.modName
        self.slots = len(replay.playerList)
        self.playerList = [
            Player(
                name=player['name'],
                faction_name=player['faction'],
                team=player['team'],
                player_type=player['player_type'])
            for player in replay.playerList]

        computers = [player.name for player in self.playerList
                     if player.is_computer]
        self.numberOfHumans = len(self._humans())
        self.numberOfComputers = len(computers)
        self.numberOfPlayers = self.numberOfHumans + self.numberOfComputers
        self.easyCPUCount = sum("Easy" in name for name in computers)
        self.normalCPUCount = sum("Normal" in name for name in computers)
        self.hardCPUCount = sum("Hard" in name for name in computers)
        self.expertCPUCount = sum("Expert" in name for name in computers)

        self.matchType = MatchType.CUSTOM
        if self.automatch and not self.numberOfComputers:
            # 1 or 2 slots is 1v1, 3 or 4 is 2v2 and so on
            teams = (self.slots + 1) // 2
            if 1 <= teams <= 4:
                self.matchType = MatchType(teams)

    def _humans(self) -> list:
        return [player for player in self.playerList
                if player.is_human or player.is_remote_human]

    # Looking up stats

    def _find_stats(self, game_id) -> bool:
        "Gets the stats of all humans. False if that has to be tried again."
        with GameData._lookup_lock:
            if GameData._known_game != game_id:
                stats = self._look_up_stats()
                if stats is None:
                    return False
                GameData._known_stats = stats
                GameData._known_game = game_id
            stats = GameData._known_stats

        own_number = str(self.settings.data.get('steamNumber'))
        for player, player_stats in zip(self._humans(), stats):
            player.stats = player_stats
            if player_stats and player_stats.steamNumber == own_number:
                self._update_alias(player_stats.alias)
        return True

    def _update_alias(self, alias):
        "Keeps the user's name in the settings up to date."
        if alias and alias != self.settings.data.get('steamAlias'):
            self.settings.data['steamAlias'] = alias
            self.settings.save()

    def _look_up_stats(self) -> list | None:
        "Returns the stats of each human, or None if any can't be found yet."
        humans = self._humans()
        steam_numbers = self._find_steam_numbers(
            {player.name for player in humans})
        stats = []
        used = set()
        for player in humans:
            numbers = steam_numbers.get(player.name)
            if not numbers:
                logging.info("No steam number for %s yet", player.name)
                return None
            found = None
            no_answer = False
            for number in numbers[:MOST_CANDIDATES]:
                if number in used:
                    continue
                candidate = StatsRequest(self.settings).return_stats(number)
                if not candidate:
                    no_answer = True
                elif candidate.alias == player.name:
                    found = candidate
                    used.add(number)
                    break
            if not found and no_answer:
                logging.info("No stats for %s yet", player.name)
                return None
            stats.append(found)
        return stats

    def _find_steam_numbers(self, names) -> dict:
        """Searches the game's memory once for the steam numbers of all
        players. Returns a list of possible numbers for each name, because
        the number may be of someone whose name only starts the same."""
        encoded_names = {name: name.encode("utf-16le")
                         for name in names if name}
        size = NAME_OFFSET + 2 + max(
            map(len, encoded_names.values()), default=0)
        numbers = {}
        for address in self.process.search(STEAM_NEEDLE):
            record = self.process.read_bytes(address, size)
            if not record:
                continue
            text = record[:STEAM_TEXT_SIZE].decode("utf-16le", "replace")
            number = text[len(STEAM_PREFIX):]
            if not (number.isascii() and number.isdecimal()):
                continue
            for name, encoded in encoded_names.items():
                if not record.startswith(encoded, NAME_OFFSET):
                    continue
                found = numbers.setdefault(name, [])
                if number in found:
                    continue
                # The likely ones, where the name ends here, go first.
                end = NAME_OFFSET + len(encoded)
                if record[end:end + 2] == b"\x00\x00":
                    found.insert(0, number)
                else:
                    found.append(number)
        return numbers

    # Output

    def send_to_console(self, message):
        "Sends a message to the output field of the GUI."
        if self.console:
            self.console.write(str(message))

    def output_opponent_data(self) -> bool:
        "Outputs game and player information according to formats."
        if not self.playerList:
            return False

        # Check for server contact, if denied do not output anything
        request = StatsRequest(self.settings)
        request.return_stats(self.settings.data.get('steamNumber'))
        denied, notices = request.server_notices()
        for notice in notices:
            logging.info(notice)
            self.send_to_console(notice)
        if denied:
            return False

        if self.settings.data.get('enable_overlay'):
            pages.write_overlay(
                self.settings, self.playerList, self.matchType,
                self.automatch, self.live_game)

        for message in self._chat_messages():
            if self.irc_client:
                self.irc_client.send_private_message_to_IRC(message)
            self.send_to_console(message)
        return True

    def _chat_messages(self) -> list:
        "Returns the messages about the players in the chat format."
        messages = []
        if self.numberOfComputers:
            messages.append(
                f"Game with {self.numberOfComputers} computer AI, "
                f"({self.easyCPUCount}) Easy, "
                f"({self.normalCPUCount}) Normal, "
                f"({self.hardCPUCount}) Hard, "
                f"({self.expertCPUCount}) Expert.")

        own_number = str(self.settings.data.get('steamNumber'))
        show_own = self.settings.data.get('showOwn')
        for player in self.playerList:
            if player.stats and (
                    show_own or player.stats.steamNumber != own_number):
                messages += self._chat_output(player, self.matchType)
        return messages

    def _chat_output(self, player, match_type) -> list:
        "Returns a player's stats, split into messages that aren't too long."
        text = format_for_chat(
            self.settings.data.get('chat_custom_pf') or "",
            player, match_type)
        return [text[start:start + CHAT_MESSAGE_LENGTH]
                for start in range(0, len(text), CHAT_MESSAGE_LENGTH)]

    def test_output(self):
        "Sends all of the user's own stats to the console."
        steam_number = self.settings.data.get('steamNumber')
        stats = StatsRequest(self.settings).return_stats(steam_number)
        if not stats:
            self.send_to_console(
                "I could not get stats from the stat server using steam# "
                f"{steam_number} it might be down or the steam# might "
                "be invalid.")
            return
        self.send_to_console(
            "Streamer Full Stat list formatted according"
            " to Custom Chat Output Preformat:")
        self.send_to_console(self.settings.data.get('chat_custom_pf'))
        for match_type in MatchType:
            for faction in Faction:
                if stats.result_for(match_type, faction):
                    player = Player(
                        name=self.settings.data.get('channel'),
                        faction=faction,
                        stats=stats)
                    for message in self._chat_output(player, match_type):
                        self.send_to_console(message)

    # Descriptions

    def get_game_description_string(self) -> str | None:
        "Produces a single-line game description string."
        if not self.playerList:
            return None
        if None in (self.randomStart, self.highResources, self.VPCount):
            logging.info("The game options are not known")
            return None

        started = None
        if self.gameStartedDate:
            try:
                started = self.gameStartedDate.astimezone(
                    datetime.timezone.utc).replace(tzinfo=None)
            except (OSError, OverflowError):
                logging.info("Unlikely date %s", self.gameStartedDate)

        self.get_mapNameFull_from_UCS_file()
        values = [
            "!start", self.settings.data.get('channel'), started,
            self.numberOfHumans, self.numberOfComputers,
            self.numberOfPlayers, self.slots, int(self.randomStart),
            int(self.highResources), self.VPCount, int(self.automatch),
            self.mapNameFull, self.modName]
        for index, player in enumerate(self.playerList):
            values += [
                player.stats.steamNumber if player.stats else player.name,
                player.faction.name if player.faction else "",
                "1" if index >= len(self.playerList) / 2 else "0"]

        self.gameDescriptionString = ",".join(map(str, values))
        return self.gameDescriptionString

    def get_mapNameFull_from_UCS_file(self):
        "Looks up the name of the map, which means reading a large file."
        self.mapNameFull = UCS(
            settings=self.settings).compare_UCS(self.mapName)

    def get_mapDescriptionFull_from_UCS_file(self):
        "Looks up the map's description, which means reading a large file."
        self.mapDescriptionFull = UCS(
            settings=self.settings).compare_UCS(self.mapDescription)

    def __str__(self):
        names = (
            "gameStartedDate", "playerList", "numberOfPlayers",
            "numberOfComputers", "easyCPUCount", "normalCPUCount",
            "hardCPUCount", "expertCPUCount", "numberOfHumans", "matchType",
            "slots", "mapName", "mapNameFull", "mapDescription",
            "mapDescriptionFull", "randomStart", "highResources", "VPCount",
            "automatch", "modName", "coh_running", "live_game",
            "gameDescriptionString")
        return "GameData : \n" + "".join(
            f"{name} : {getattr(self, name)}\n" for name in names)


def _null_terminated(data) -> str:
    "Reads a utf-16 little endian string up to the first null."
    end = len(data) - len(data) % 2
    for index in range(0, end, 2):
        if data[index:index + 2] == b"\x00\x00":
            end = index
            break
    return data[:end].decode("utf-16le", "ignore")
