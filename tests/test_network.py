import http.client
import pathlib
import queue
import socket
import threading
from unittest import mock

from classes import oppbot_irc_client
from classes.oppbot_http_server import OppBotHttpServer
from classes.oppbot_irc_client import IRC_Client
from tests.helpers import FolderTest


class HttpServerTest(FolderTest):

    def setUp(self):
        super().setUp()
        for name in ("data.json", "overlay.html", "log.log"):
            pathlib.Path(name).write_text(name)
        pathlib.Path("styles").mkdir()
        pathlib.Path("styles", "a.css").write_text("css")
        self.server = OppBotHttpServer("127.0.0.1", 0)
        self.server.start()
        self.addCleanup(self.server.stop)

    def status(self, path):
        connection = http.client.HTTPConnection(
            "127.0.0.1", self.server.httpd.server_port, timeout=5)
        self.addCleanup(connection.close)
        connection.request("GET", path)
        return connection.getresponse().status

    def test_only_pages_are_served(self):
        for path in ("/", "/overlay.html", "/overlay.html?t=1",
                     "/styles/a.css"):
            self.assertEqual(self.status(path), 200, path)
        for path in ("/data.json", "/DATA.JSON", "/data.json?a.css", "/log.log",
                     "/styles/", "/styles", "/data.json%3a%3a$DATA",
                     "/data.json.", "/../data.json", "/x/%2e%2e/data.json",
                     "/missing.html"):
            self.assertEqual(self.status(path), 404, path)

    def test_idle_connection_does_not_block_others(self):
        idle = socket.create_connection(
            ("127.0.0.1", self.server.httpd.server_port))
        self.addCleanup(idle.close)
        self.assertEqual(self.status("/overlay.html"), 200)

    def test_port_in_use(self):
        blocker = socket.create_server(("127.0.0.1", 0))
        self.addCleanup(blocker.close)
        with self.assertRaises(OSError):
            OppBotHttpServer("127.0.0.1", blocker.getsockname()[1])


class FakeTwitch:
    "A server that one client can connect to more than once."

    def __init__(self):
        self.listener = socket.create_server(("127.0.0.1", 0))
        self.listener.settimeout(5)
        self.connection = None
        self.file = None

    def accept(self):
        self.close_connection()
        self.connection, _ = self.listener.accept()
        self.connection.settimeout(5)
        self.file = self.connection.makefile("r", encoding="utf-8")

    def send(self, data):
        if isinstance(data, str):
            data = (data + "\r\n").encode("utf-8")
        self.connection.sendall(data)

    def read_until(self, start):
        for line in self.file:
            if line.startswith(start):
                return line.strip()
        raise AssertionError(f"No {start}")

    def join(self):
        self.accept()
        self.read_until("JOIN #me_ttv")
        self.send(":cohopponentbot!cohopponentbot@cohopponentbot"
                  ".tmi.twitch.tv JOIN #me_ttv")

    def close_connection(self):
        if self.connection:
            self.file.close()
            self.connection.close()
            self.connection = None

    def close(self):
        self.close_connection()
        self.listener.close()


class IRCTest(FolderTest):

    def setUp(self):
        super().setUp()
        self.twitch = FakeTwitch()
        self.addCleanup(self.twitch.close)
        for name, value in (
                ("SEND_INTERVAL", 0.05), ("RECONNECT_WAITS", (0.05,)),
                ("JOIN_TIMEOUT", 2)):
            patch = mock.patch.object(oppbot_irc_client, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        address = self.twitch.listener.getsockname()
        patch = mock.patch.object(
            IRC_Client, "_open_socket",
            lambda client: socket.create_connection(address, timeout=5))
        patch.start()
        self.addCleanup(patch.stop)

        self.console = queue.Queue()
        self.console.write = self.console.put
        self.joined = threading.Semaphore(0)
        self.closed = threading.Event()
        self.settings.data["channel"] = "Me_TTV"
        self.client = IRC_Client(
            self.settings, self.console,
            on_joined=lambda client: self.joined.release(),
            on_closed=lambda client: self.closed.set())
        self.addCleanup(self.client.close)
        self.client.start()

    def say(self, user, message):
        self.twitch.send(
            f"@badges=;color= :{user}!{user}@{user}.tmi.twitch.tv "
            f"PRIVMSG #me_ttv :{message}")

    def test_login(self):
        self.twitch.accept()
        password = self.settings.privatedata["IRCpassword"]
        self.assertEqual(
            self.twitch.read_until("PASS"), f"PASS {password}")
        self.assertEqual(
            self.twitch.read_until("NICK"), "NICK COHopponentBot")

    def test_chat(self):
        self.twitch.join()
        self.assertTrue(self.joined.acquire(timeout=5))
        self.twitch.send("PING :tmi.twitch.tv")
        self.assertEqual(
            self.twitch.read_until("PONG"), "PONG :tmi.twitch.tv")
        self.say("me_ttv", "test")
        self.assertIn("I'm here!", self.twitch.read_until("PRIVMSG"))
        with mock.patch.object(
                self.client.channelThread.game_data, "get_data_from_game",
                return_value=False):
            self.say("someone", "!OPP?")
            self.assertEqual(
                self.twitch.read_until("PRIVMSG"),
                "PRIVMSG #me_ttv :Can't find the opponent right now.")

    def test_message_in_pieces(self):
        self.twitch.join()
        self.joined.acquire(timeout=5)
        line = ("@a= :me_ttv!x@x PRIVMSG #me_ttv :test\r\n"
                ":å!x@x PRIVMSG #me_ttv :한국\r\nPING :x\r\n").encode("utf-8")
        for index in range(len(line)):
            self.twitch.send(line[index:index + 1])
        self.twitch.read_until("PONG")

    def test_messages_can_not_contain_commands(self):
        self.twitch.join()
        self.client.send_private_message_to_IRC("a\r\nQUIT")
        self.assertEqual(
            self.twitch.read_until("PRIVMSG"), "PRIVMSG #me_ttv :a QUIT")

    def test_reconnects(self):
        self.twitch.join()
        self.assertTrue(self.joined.acquire(timeout=5))
        self.twitch.send(":tmi.twitch.tv RECONNECT")
        self.twitch.join()
        self.assertTrue(self.joined.acquire(timeout=5))
        self.client.send_private_message_to_IRC("still here")
        self.assertIn("still here", self.twitch.read_until("PRIVMSG"))
        self.assertFalse(self.closed.is_set())

    def test_login_refused(self):
        self.twitch.accept()
        self.twitch.send(
            ":tmi.twitch.tv NOTICE * :Login authentication failed")
        self.assertTrue(self.closed.wait(5))
        self.assertIn("authentication failed", self.console.get(timeout=5))

    def test_channel_does_not_exist(self):
        self.twitch.accept()
        self.assertTrue(self.closed.wait(5))
        self.assertIn("timed out", self.console.get(timeout=5))

    def test_close(self):
        self.twitch.join()
        self.joined.acquire(timeout=5)
        self.client.close()
        for thread in (self.client, self.client.channelThread,
                       self.client.sender):
            thread.join(5)
            self.assertFalse(thread.is_alive(), thread.name)
