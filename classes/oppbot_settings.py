"Settings that are shared by the whole program."

import copy
import ctypes
import ctypes.wintypes
import json
import logging
import os
import platform
import threading
import urllib.parse
import winreg

from classes.oppbot_files import write_text

SETTINGS_FILE = "data.json"

# The number that every individual steam64ID is offset from.
STEAM_ID64_BASE = 76561197960265728

GAME_FOLDER = r"steamapps\common\Company of Heroes Relaunch"
UCS_FILE = r"CoH\Engine\Locale\English\RelicCOH.English.ucs"
PLAYBACK_FOLDER = "\\My Games\\Company of Heroes Relaunch\\playback\\"

DEFAULTS = {
    'botUserName': "",
    'botOAuthKey': "",
    'whisperTo': "xcoinbetbot",
    'showOwn': False,
    'logErrorsToFile': False,
    'filePollInterval': 10,
    'showSteamProfile': False,
    'automaticTrigger': True,
    'clearOverlayAfterGameOver': True,
    'pollMethod': 0,
    'steamFolder': "",
    'cohPath': "",
    'cohUCSPath': "",
    'playbackPath': "",
    'raw_irc_console_display': False,
    'enable_overlay': True,
    'enable_twitch_bot': True,

    # local http server settings
    'http_server_enabled': False,
    'http_server_port': 8888,

    # overlay formats for the player's own team
    'overlay_default_left_pf': "$FACTIONICON$ $NAME$<BR>",
    'overlay_1v1_left_pf':
        "$NAME$ ($FLAGICON$) $LEVELICON$ $RANK$ $FACTIONICON$<BR>",
    'overlay_2v2_left_pf':
        "$NAME$ ($FLAGICON$) $LEVELICON$ $RANK$ $FACTIONICON$<BR>",
    'overlay_3v3_left_pf':
        "$NAME$ ($FLAGICON$) $LEVELICON$ $FACTIONICON$<BR>",
    'overlay_4v4_left_pf': "$NAME$ $FACTIONICON$<BR>",
    'overlay_custom_left_pf':
        "$NAME$ ($FLAGICON$) $LEVELICON$ $FACTIONICON$<BR>",
    'mirrorLeftToRightOverlay': True,

    # overlay formats for the opponent's team
    'overlay_default_right_pf': "$NAME$ $FACTIONICON$<BR>",
    'overlay_1v1_right_pf':
        "$FACTIONICON$ $RANK$ $LEVELICON$ ($FLAGICON$) $NAME$<BR>",
    'overlay_2v2_right_pf':
        "$FACTIONICON$ $RANK$ $LEVELICON$ ($FLAGICON$) $NAME$<BR>",
    'overlay_3v3_right_pf':
        "$FACTIONICON$ $LEVELICON$ ($FLAGICON$) $NAME$<BR>",
    'overlay_4v4_right_pf': "$FACTIONICON$ $NAME$<BR>",
    'overlay_custom_right_pf': "$FACTIONICON$ ($FLAGICON$) $NAME$<BR>",

    # format of the stats page
    'overlay_display_pf': (
        "Name : $NAME$<BR>\n"
        "Faction : $FACTION$<BR>\n"
        "Country : $COUNTRY$<BR>\n"
        "<BR>\n"
        "Match Type : $MATCHTYPE$<BR>\n"
        "<BR>\n"
        "Wins : $WINS$<BR>\n"
        "Losses : $LOSSES$<BR>\n"
        "Disputes : $DISPUTES$<BR>\n"
        "Streak : $STREAK$<BR>\n"
        "Drops : $DROPS$<BR>\n"
        "Rank : $RANK$<BR>\n"
        "Level : $LEVEL$<BR>\n"
        "W/L Ratio : $WLRATIO$<BR>\n"
        "<BR>\n"
        "Total Wins : $TOTALWINS$<BR>\n"
        "Total Losses : $TOTALLOSSES$<BR>\n"
        "Total Win/Loss Ratio : $TOTALWLRATIO$<BR>\n"
        "<BR>\n"
        "Flag : $FLAGICON$<BR>\n"
        "Faction : $FACTIONICON$<BR>\n"
        "Level : $LEVELICON$<BR>\n"
        "<BR>\n"
        "$COHSTATSLINK$<BR>\n"
        "$STEAMPROFILE$<BR>\n"
        "<BR>\n"
        "<BR>\n"),

    'css_style_custom': os.path.normpath("styles/overlay_style.css"),
    'css_style_display': os.path.normpath("styles/overlay_display_style.css"),

    # what to show on the stats page, -1 means all
    'display_match_type': -1,
    'display_faction': -1,

    # format of the twitch chat output
    'chat_custom_pf': (
        "$NAME$ : $COUNTRY$ : $FACTION$ : $MATCHTYPE$"
        " Rank $RANK$ : lvl $LEVEL$ : $STEAMPROFILE$"),

    'steamNumber': None,  # 17 digits
    'steamAlias': None,
    'channel': None,
    'stat_request_number': None,

    'useCustomPreFormat': True,
    'automaticSetBettingOdds': False,
    'writeIWonLostInChat': False,
    'writePlaceYourBetsInChat': False,
}

# The variables that can be used in the formats.
TEXT_VARIABLES = (
    '$NAME$', '$FACTION$', '$COUNTRY$', '$TOTALWINS$', '$TOTALLOSSES$',
    '$TOTALWLRATIO$', '$WINS$', '$LOSSES$', '$DISPUTES$', '$STREAK$',
    '$DROPS$', '$RANK$', '$LEVEL$', '$WLRATIO$', '$MATCHTYPE$',
    '$STEAMPROFILE$', '$COHSTATSLINK$', '$STEAMID$')
IMAGE_VARIABLES = ('$FLAGICON$', '$FACTIONICON$', '$LEVELICON$')


class Settings:
    """Shared settings, saved to and loaded from file.

    The program makes one of these and passes it around, so that a change
    made in one place is seen everywhere.
    """

    def __init__(self):
        self._lock = threading.RLock()
        self.data = copy.deepcopy(DEFAULTS)
        self.privatedata = {
            # Manually update for about box.
            'version_number': "5.3.1",
            'build_date': "07-JUL-2025",

            # The default username and password used to connect to IRC.
            # This is a multi-user throw away account, so that the bot works
            # without having to set up an account for it. Keep it here.
            'IRCnick': 'COHopponentBot',
            'IRCpassword': "oauth:6lwp9xs2oye948hx2hpv5hilldl68g",

            # devMode flag for extra options, False for normal operation.
            'devMode': False,

            'IRCserver': 'irc.chat.twitch.tv',
            'IRCport': 6697,
            'adminUserName': 'xcomreborn',

            # Append a steam64ID number
            'relicServerProxyStatRequest': (
                "https://xcoins.co.uk/relicLink.php?token=example"
                f"&comments={self._user_info()}"
                "&steamUserID="),
        }

        self.load()
        self._find_steam_number()
        if not self.data['cohPath'] or not self.data['cohUCSPath']:
            self._find_game()
        self._find_playback_folder()

    @staticmethod
    def _user_info() -> str:
        "User information that the stats server asks for."
        try:
            login = os.getlogin()
        except OSError:
            login = ""
        return urllib.parse.quote(
            ",".join((*platform.uname(), login)), safe=",()")

    # Loading and saving

    def load(self, filePath=SETTINGS_FILE) -> bool:
        """Loads the settings in a file. Settings that the file doesn't have
        keep their value, so files from other versions can be used."""
        if not os.path.isfile(filePath):
            return False
        try:
            with open(filePath, encoding="utf-8") as json_file:
                data = json.load(json_file)
            if not isinstance(data, dict):
                raise ValueError("not a settings file")
        except (OSError, ValueError):
            logging.exception("Could not load settings from %s", filePath)
            return False
        with self._lock:
            for key, value in data.items():
                if key in DEFAULTS:
                    self.data[key] = value
                else:
                    logging.info("Ignored unknown setting %s", key)
        return True

    def save(self, filePath=SETTINGS_FILE):
        "Saves the settings to a file."
        try:
            with self._lock:
                write_text(filePath, json.dumps(self.data))
        except OSError:
            logging.exception("Could not save settings to %s", filePath)

    def get_int(self, key) -> int:
        "Returns a setting as a number, or its default if it isn't one."
        try:
            return int(self.data[key])
        except (TypeError, ValueError):
            return DEFAULTS[key]

    # Finding values on this computer

    @staticmethod
    def _read_registry(root, path, name):
        "Returns a value from the registry, or None."
        try:
            with winreg.OpenKey(root, path) as key:
                return winreg.QueryValueEx(key, name)[0]
        except OSError:
            return None

    def _find_steam_number(self):
        "Uses the steam account that is signed in, if no number is set."
        if self.data['steamNumber']:
            return
        # 0 when nobody is signed in to steam
        account_id = self._read_registry(
            winreg.HKEY_CURRENT_USER,
            r"SOFTWARE\Valve\Steam\ActiveProcess",
            "ActiveUser")
        if account_id:
            steam_number = str(STEAM_ID64_BASE + int(account_id))
            self.data['steamNumber'] = steam_number
            self.data['stat_request_number'] = steam_number

    def _steam_libraries(self) -> list:
        "Returns all the folders that steam installs games in."
        for path in (r"SOFTWARE\WOW6432Node\Valve\Steam",
                     r"SOFTWARE\Valve\Steam"):
            folder = self._read_registry(
                winreg.HKEY_LOCAL_MACHINE, path, "InstallPath")
            if folder:
                self.data['steamFolder'] = folder
                break
        folder = self.data['steamFolder']
        if not folder:
            return []

        libraries = [folder]
        listing = os.path.join(folder, "steamapps", "libraryfolders.vdf")
        try:
            with open(listing, encoding="utf-8", errors="replace") as f:
                for line in f:
                    # A line looks like: "path"    "D:\\SteamLibrary"
                    parts = line.split('"')
                    if len(parts) >= 4 and parts[1] == "path":
                        libraries.append(parts[3].replace("\\\\", "\\"))
        except OSError as e:
            logging.info("Could not read the steam libraries: %s", e)
        return libraries

    def _find_game(self):
        "Finds where the game is installed."
        for library in self._steam_libraries():
            game_folder = os.path.join(library, GAME_FOLDER)
            game = os.path.join(game_folder, "RelicCOH.exe")
            if os.path.isfile(game):
                self.data['cohPath'] = game
                ucs = os.path.join(game_folder, UCS_FILE)
                if os.path.isfile(ucs):
                    self.data['cohUCSPath'] = ucs

    def _find_playback_folder(self):
        "Finds the folder where the game keeps its replays."
        CSIDL_PERSONAL = 5  # My Documents
        SHGFP_TYPE_CURRENT = 0  # the current, not the default, value
        documents = ctypes.create_unicode_buffer(ctypes.wintypes.MAX_PATH)
        ctypes.windll.shell32.SHGetFolderPathW(
            None, CSIDL_PERSONAL, None, SHGFP_TYPE_CURRENT, documents)
        self.data['playbackPath'] = documents.value + PLAYBACK_FOLDER
