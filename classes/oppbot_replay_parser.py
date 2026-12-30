"Reads the header of Company of Heroes 1 replays."

import datetime
import logging
import re

# The header sits at the start of the file and is a few kilobytes long, so
# there is no need to load the whole recording.
HEADER_SIZE = 64 * 1024

FIRST_CHUNKY_ADDRESS = 76
SECOND_CHUNKY_ADDRESS = FIRST_CHUNKY_ADDRESS + 96

VICTORY_POINT_GAME = 0x603872a3

# 12hr: MM/DD/YYYY hh:mm XM, numbers are not 0-padded
US_DATE = re.compile(
    r"(\d{1,2}).(\d{1,2}).(\d{4})\s(\d{1,2}).(\d{1,2}).*?([AaPp])\.?[Mm]")
# 24hr: DD-MM-YYYY HH:mm
EURO_DATE = re.compile(r"(\d\d).(\d\d).(\d{4})\s(\d\d).(\d\d)")
# YYYY/MM/DD HH:MM, with an optional morning or afternoon word
ASIAN_DATE = re.compile(
    r"(\d{4}).(\d\d).(\d\d)\s(?:([^\u0000-\u007F]+)\s?)?(\d?\d).(\d\d)")
# Korean, Chinese and Japanese words for PM and AM
ASIAN_PM = ("오후", "下午", "午後")
ASIAN_AM = ("오전", "上午", "午前")

# Korean automatch games contain this text instead of "automatch".
KOREAN_AUTOMATCH = "\uc0de\u0bad\u0101\u4204\u4cc5\u0103\u1000"


class ReplayError(Exception):
    "The data is not a complete replay header."


class ReplayParser:
    "Parses a Company of Heroes 1 replay header."

    def __init__(self, filePath=None) -> None:
        self.filePath = filePath

        self.fileVersion = None
        self.chunkyVersion = None
        self.randomStart = None
        self.highResources = None
        self.VPCount = None
        self.VPGame = None
        self.matchType = None
        self.localDateString = None
        self.localDate = None
        self.unknownDate = None
        self.replayName = None
        self.gameVersion = None
        self.modName = None
        self.mapName = None
        self.mapDescription = None
        self.mapFileName = None
        self.mapWidth = None
        self.mapHeight = None
        self.playerList = []

        self.success = False
        self.data = b""
        self.dataIndex = 0

        if filePath:
            self.load(filePath)

    def load(self, filePath) -> bool:
        "Reads and processes a replay file."
        with open(filePath, "rb") as replay:
            self.data = replay.read(HEADER_SIZE)
        return self.process_data()

    # Reading values

    def read_bytes(self, count) -> bytes:
        "Reads a number of bytes and moves past them."
        end = self.dataIndex + count
        if end > len(self.data):
            raise ReplayError(f"Data ends before byte {end}")
        output = bytes(self.data[self.dataIndex:end])
        self.dataIndex = end
        return output

    def read_unsigned_int(self) -> int:
        "Reads 4 bytes as an unsigned int."
        return int.from_bytes(self.read_bytes(4), byteorder="little")

    def skip_ints(self, count):
        "Moves past a number of 4 byte values."
        self.read_bytes(4 * count)

    def read_2_byte_string(self, length) -> str:
        "Reads a utf-16 little endian string of a number of characters."
        return self.read_bytes(length * 2).decode("utf-16le")

    def read_ASCII_string(self, length) -> str:
        "Reads an ASCII string, or a 2 byte string if it is not ASCII."
        start = self.dataIndex
        try:
            return self.read_bytes(length).decode("ascii")
        except UnicodeDecodeError:
            self.dataIndex = start
            return self.read_2_byte_string(length)

    def read_length_string(self) -> str:
        "Reads a 2 byte string that starts with its length."
        return self.read_2_byte_string(self.read_unsigned_int())

    def read_length_ASCII_string(self) -> str:
        "Reads an ASCII string that starts with its length."
        return self.read_ASCII_string(self.read_unsigned_int())

    def read_null_terminated_2_byte_string(self) -> str:
        "Reads 2 byte characters up to the first null."
        characters = bytearray()
        while (character := self.read_bytes(2)) != b"\x00\x00":
            characters += character
        return characters.decode("utf-16le")

    def seek(self, address):
        """Moves to an address. Data read from memory is cut off at a fixed
        size, so a chunk may well end past the last byte that is held."""
        self.dataIndex = min(address, len(self.data))

    # Processing

    def process_data(self) -> bool:
        "Processes the replay data, and returns if that succeeded."
        self.dataIndex = 0
        self.playerList = []
        try:
            self._process_header()
            self.success = bool(self.playerList)
        except (ReplayError, UnicodeDecodeError, RecursionError) as e:
            logging.info("Replay data could not be parsed: %s", e)
            self.success = False
        return self.success

    def _process_header(self):
        self.fileVersion = self.read_unsigned_int()  # 8
        self.read_bytes(8)  # COH__REC
        self.localDateString = self.read_null_terminated_2_byte_string()
        self.localDate = self.decode_date(self.localDateString)

        self.seek(FIRST_CHUNKY_ADDRESS)
        self.read_bytes(12)  # Relic Chunky
        self.skip_ints(1)  # unknown
        self.chunkyVersion = self.read_unsigned_int()  # 3

        self.seek(SECOND_CHUNKY_ADDRESS)
        self.read_bytes(12)  # Relic Chunky
        self.skip_ints(3)  # unknown, version, unknown
        header_length = self.read_unsigned_int()
        self.seek(SECOND_CHUNKY_ADDRESS + header_length)

        self._parse_chunk()
        # A second chunk may follow. All the names are in the first one, so
        # it does not matter if this one is missing or cut off.
        try:
            self._parse_chunk()
        except (ReplayError, UnicodeDecodeError):
            if not self.playerList:
                raise

    def _parse_chunk(self):
        chunk_type = self.read_ASCII_string(8)
        # FOLDFOLD, FOLDDATA, DATASDSC, DATAINFO etc
        version = self.read_unsigned_int()
        length = self.read_unsigned_int()
        name_length = self.read_unsigned_int()
        self.read_bytes(8)
        self.read_bytes(name_length)
        end = self.dataIndex + length

        if chunk_type.startswith("FOLD"):
            while self.dataIndex < min(end, len(self.data)):
                self._parse_chunk()
        elif chunk_type == "DATASDSC" and version == 2004:
            self._parse_map()
        elif chunk_type == "DATABASE" and version == 11:
            self._parse_game_options()
        elif chunk_type == "DATAINFO" and version == 6:
            self._parse_player()

        self.seek(end)

    def _parse_map(self):
        self.skip_ints(1)
        self.unknownDate = self.read_length_string()
        self.skip_ints(3)
        self.modName = self.read_length_ASCII_string()
        self.mapFileName = self.read_length_ASCII_string()
        self.skip_ints(5)
        self.mapName = self.read_length_string()
        # not 0 when the data is replicated
        self.read_2_byte_string(self.read_unsigned_int())
        self.mapDescription = self.read_length_string()
        self.skip_ints(1)
        self.mapWidth = self.read_unsigned_int()
        self.mapHeight = self.read_unsigned_int()

    def _parse_game_options(self):
        self.read_bytes(16)
        self.randomStart = self.read_unsigned_int() != 0
        self.skip_ints(1)  # COLS
        self.highResources = self.read_unsigned_int() == 1
        self.skip_ints(1)  # TSSR
        victory_points = self.read_unsigned_int()
        if victory_points <= 16:
            self.VPCount = 250 * (1 << victory_points)
        # The rest differs between versions of the game: not every Korean
        # replay has a match type, for example.
        try:
            self._parse_match_type()
        except (ReplayError, UnicodeDecodeError) as e:
            logging.info("Replay has no readable match type: %s", e)

    def _parse_match_type(self):
        self.read_bytes(5)
        self.replayName = self.read_length_string()
        self.read_bytes(8)
        self.VPGame = self.read_unsigned_int() == VICTORY_POINT_GAME
        self.read_bytes(23)
        self.read_length_ASCII_string()  # game minor version
        self.read_bytes(4)
        self.read_length_ASCII_string()  # game major version
        self.read_bytes(8)
        if self.read_unsigned_int() == 2:
            self.read_length_ASCII_string()
            self.gameVersion = self.read_length_ASCII_string()
        self.read_length_ASCII_string()  # match name
        self.matchType = self.read_length_ASCII_string()
        if KOREAN_AUTOMATCH in self.matchType:
            self.matchType = "automatch"

    def _parse_player(self):
        name = self.read_length_string()
        # 0, 1, 2, 5 - human, AI, remote human, empty slot
        player_type = self.read_bytes(4)[0]
        team = self.read_bytes(4)[0]  # 0, 1
        # axis, allies, axis_panzer_elite, allies_commonwealth
        faction = self.read_length_ASCII_string()
        self.playerList.append({
            'name': name,
            'faction': faction,
            'team': team,
            'player_type': player_type})

    @staticmethod
    def decode_date(text) -> datetime.datetime | None:
        "Reads the date in any of the formats that the game writes."
        afternoon = None  # stays None for 24 hour times
        # The US format goes first: when its numbers have two digits, only
        # the AM or PM at the end tells it apart from the European one.
        if match := US_DATE.match(text):
            month, day, year, hour, minute = map(int, match.groups()[:5])
            afternoon = match.group(6) in "Pp"
        elif match := EURO_DATE.match(text):
            day, month, year, hour, minute = map(int, match.groups())
        elif match := ASIAN_DATE.match(text):
            year, month, day = map(int, match.groups()[:3])
            hour, minute = map(int, match.groups()[4:])
            meridiem = (match.group(4) or "").strip()
            if meridiem in ASIAN_PM:
                afternoon = True
            elif meridiem in ASIAN_AM:
                afternoon = False
        else:
            logging.info("Unknown date format: %s", text)
            return None

        if afternoon is not None:
            hour = hour % 12 + (12 if afternoon else 0)
        try:
            return datetime.datetime(year, month, day, hour, minute)
        except ValueError as e:
            logging.info("Invalid date %s: %s", text, e)
            return None

    def __str__(self) -> str:
        names = (
            "fileVersion", "chunkyVersion", "randomStart", "highResources",
            "VPCount", "matchType", "localDateString", "localDate",
            "unknownDate", "replayName", "gameVersion", "modName", "mapName",
            "mapDescription", "mapFileName", "mapWidth", "mapHeight",
            "playerList")
        return "Data:\n" + "".join(
            f"{name} : {getattr(self, name)}\n" for name in names)
