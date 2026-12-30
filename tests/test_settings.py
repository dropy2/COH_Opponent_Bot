import json
import os
import pathlib
from unittest import mock

from classes import oppbot_settings
from classes.oppbot_settings import DEFAULTS, Settings
from classes.oppbot_ucs import UCS
from classes.oppbot_validation import is_steam_number, is_twitch_name
from tests.helpers import FolderTest


def write(data):
    pathlib.Path("data.json").write_text(json.dumps(data), encoding="utf-8")


class SettingsTest(FolderTest):

    def test_file_of_another_version(self):
        write({"channel": "me", "removed_setting": 1})
        settings = Settings()
        self.assertEqual(settings.data["channel"], "me")
        self.assertEqual(settings.data["http_server_port"], 8888)
        self.assertNotIn("removed_setting", settings.data)

    def test_unusable_files(self):
        for text in ("", "{", "[]", "null"):
            pathlib.Path("data.json").write_text(text)
            with self.assertLogs(level="ERROR"):
                settings = Settings()
            self.assertIsNone(settings.data["channel"])

    def test_save(self):
        self.settings.data["steamAlias"] = "한국인"
        self.settings.save()
        self.assertEqual(Settings().data["steamAlias"], "한국인")
        self.assertEqual(os.listdir(), ["data.json"])

    def test_file_in_use(self):
        self.settings.save()
        self.settings.data["channel"] = "other"
        with mock.patch("os.replace", side_effect=PermissionError):
            self.settings.save()
        self.assertEqual(Settings().data["channel"], "other")
        self.assertEqual(os.listdir(), ["data.json"])

    def test_defaults_are_not_shared(self):
        self.settings.data["channel"] = "changed"
        self.assertIsNone(DEFAULTS["channel"])

    def test_get_int(self):
        self.settings.data["filePollInterval"] = None
        self.assertEqual(self.settings.get_int("filePollInterval"), 10)
        self.settings.data["filePollInterval"] = "5"
        self.assertEqual(self.settings.get_int("filePollInterval"), 5)

    def test_user_info_can_be_used_in_an_address(self):
        with mock.patch("os.getlogin", return_value="Åke & co"):
            info = Settings._user_info()
        self.assertTrue(info.isascii())
        self.assertNotIn("&", info)
        with mock.patch("os.getlogin", side_effect=OSError):
            Settings._user_info()

    def test_steam_number(self):
        for account, expected in ((0, None), (1234, "76561197960266962")):
            with mock.patch.object(
                    Settings, "_read_registry", return_value=account):
                settings = Settings.__new__(Settings)
                settings.data = dict(DEFAULTS)
                settings._find_steam_number()
                self.assertEqual(settings.data["steamNumber"], expected)

    def test_steam_libraries(self):
        os.mkdir("steamapps")
        pathlib.Path("steamapps", "libraryfolders.vdf").write_text(
            '"libraryfolders"\n{\n "0"\n {\n'
            '  "path"  "D:\\\\My Games\\\\Steam"\n  "label" ""\n }\n}\n')
        with mock.patch.object(Settings, "_read_registry", return_value="."):
            self.assertEqual(
                self.settings._steam_libraries(), [".", "D:\\My Games\\Steam"])

    def test_twitch_key_is_included(self):
        # The bot has to work without setting up an account for it.
        self.assertTrue(
            self.settings.privatedata["IRCpassword"].startswith("oauth:"))
        self.assertEqual(
            self.settings.privatedata["IRCnick"], "COHopponentBot")
        self.assertTrue(oppbot_settings.DEFAULTS["enable_twitch_bot"])


class UCSTest(FolderTest):

    def test_lookup(self):
        pathlib.Path("text.ucs").write_text(
            "99\tNinety nine\n100\tAngoville  Farms\n1000\tOther\n",
            encoding="utf16")
        ucs = UCS("text.ucs")
        self.assertEqual(ucs.compare_UCS("$100"), "Angoville Farms")
        self.assertEqual(ucs.compare_UCS("$5"), "$5")
        self.assertEqual(ucs.compare_UCS("My map"), "My map")
        self.assertIsNone(ucs.compare_UCS(None))
        self.assertEqual(UCS("missing").compare_UCS("$100"), "$100")


class ValidationTest(FolderTest):

    def test_names_and_numbers(self):
        self.assertTrue(is_twitch_name("some_name2"))
        for name in ("", None, "abc", "has space", "_abcd", "a" * 26, "åäöåä"):
            self.assertFalse(is_twitch_name(name), name)
        self.assertTrue(is_steam_number("76561190000000001"))
        self.assertTrue(is_steam_number(76561190000000001))
        for number in ("", None, "123", "7656119000000000x"):
            self.assertFalse(is_steam_number(number), number)
