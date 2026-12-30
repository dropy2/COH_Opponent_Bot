"The connection to twitch chat."

import logging
import queue
import select
import socket
import ssl
import threading
import time

from classes.oppbot_irc_channel import IRC_Channel

CONNECT_TIMEOUT = 10  # seconds
JOIN_TIMEOUT = 10
SEND_INTERVAL = 3  # seconds between messages, or twitch ignores them
# Twitch sends a PING about every 5 minutes, so the connection is lost if
# nothing arrives for longer than this.
SILENCE_TIMEOUT = 11 * 60
RECONNECT_WAITS = (5, 10, 20, 40, 60)  # seconds, the last one repeats


class LoginError(Exception):
    "Twitch did not accept the user name or OAuth key."


class IRC_Client(threading.Thread):
    """Keeps a connection to a twitch channel.

    Calls on_joined when the channel is joined, and on_closed when the
    connection has ended and won't be opened again. Both are called from this
    thread, with this client as the argument.
    """

    def __init__(self, settings, console, on_joined, on_closed):
        super().__init__(name="IRC_Client", daemon=True)
        self.settings = settings
        self.console = console
        self.on_joined = on_joined
        self.on_closed = on_closed

        private = settings.privatedata
        self.adminUserName = private.get('adminUserName')
        # The user's own bot account, or else the default one.
        self.nick = (settings.data.get('botUserName')
                     or private.get('IRCnick'))
        self.password = (settings.data.get('botOAuthKey')
                         or private.get('IRCpassword'))
        self.server = private.get('IRCserver')
        self.port = private.get('IRCport')
        self.channel = "#" + settings.data.get('channel').lower()

        self.running = True
        self.event = threading.Event()  # set when closing
        self.joined = threading.Event()
        self.socket = None
        # Sending and receiving at the same time is not safe with ssl.
        self.socket_lock = threading.Lock()
        self.messages = queue.Queue(maxsize=100)

        self.channelThread = IRC_Channel(self, settings)
        self.sender = threading.Thread(
            target=self._send_messages, name="IRC_Sender", daemon=True)

    def run(self):
        self.channelThread.start()
        self.sender.start()
        failures = 0
        ever_joined = False
        while self.running:
            reason = ""
            try:
                self._connect()
                self._receive()
            except LoginError as e:
                self.console.write(f"Twitch refused the connection: {e}\n")
                break
            except OSError as e:
                reason = str(e)
                logging.info("IRC connection ended: %s", e)
            finally:
                was_joined = self.joined.is_set()
                self.joined.clear()
                self._disconnect()
            if not self.running:
                break

            if was_joined:
                ever_joined = True
                failures = 0
            if not ever_joined:
                self.console.write(
                    f"Connection to {self.channel} timed out, was the channel"
                    f" spelt correctly and is port {self.port} open?"
                    f" ({reason})\n")
                break
            wait = RECONNECT_WAITS[min(failures, len(RECONNECT_WAITS) - 1)]
            failures += 1
            self.console.write(
                "Lost the connection to twitch, trying again in "
                f"{wait} seconds.\n")
            self.event.wait(wait)

        self.close()
        self.on_closed(self)
        logging.info("IRC_Client Exiting Main Loop!")

    def close(self):
        "Ends the connection. Doesn't wait for that, so it can't block."
        self.running = False
        self.event.set()
        self.joined.set()  # the sender may be waiting for this
        self.channelThread.close()
        try:
            self.messages.put_nowait(None)
        except queue.Full:
            pass  # then the sender isn't waiting for a message

    # The connection

    def _open_socket(self):
        plain = socket.create_connection(
            (self.server, self.port), timeout=CONNECT_TIMEOUT)
        try:
            return ssl.create_default_context().wrap_socket(
                plain, server_hostname=self.server)
        except OSError:
            plain.close()
            raise

    def _connect(self):
        self.socket = self._open_socket()
        for line in (
            # tags change how a PRIVMSG has to be read, and membership is
            # needed to see when the channel is joined
            "CAP REQ :twitch.tv/membership twitch.tv/tags twitch.tv/commands",
            f"PASS {self.password}",
            f"NICK {self.nick}",
            f"JOIN {self.channel}",
        ):
            self._send_line(line)

    def _disconnect(self):
        with self.socket_lock:
            if self.socket:
                self.socket.close()
                self.socket = None

    def _send_line(self, line):
        with self.socket_lock:
            if not self.socket:
                raise OSError("not connected")
            self.socket.settimeout(CONNECT_TIMEOUT)
            self.socket.sendall((line + "\r\n").encode("utf-8"))

    def _receive(self):
        "Handles what twitch sends, until the connection ends."
        join_deadline = time.monotonic() + JOIN_TIMEOUT
        last_received = time.monotonic()
        waiting = b""
        while self.running:
            select.select([self.socket], [], [], 1)
            received = self._read_available()
            now = time.monotonic()
            if received:
                last_received = now
                *lines, waiting = (waiting + received).split(b"\n")
                for line in lines:
                    line = line.decode("utf-8", "replace").strip()
                    if line:
                        self._handle_line(line)
            elif now - last_received > SILENCE_TIMEOUT:
                raise OSError("nothing received for a long time")
            if now > join_deadline and not self.joined.is_set():
                raise OSError("the channel was not joined in time")

    def _read_available(self) -> bytes:
        "Returns what has arrived without waiting for more."
        with self.socket_lock:
            self.socket.settimeout(0)
            try:
                received = self.socket.recv(16384)
            except (BlockingIOError, ssl.SSLWantReadError,
                    ssl.SSLWantWriteError):
                return b""
        if not received:
            raise OSError("closed by twitch")
        return received

    def _handle_line(self, line):
        logging.debug("IRC: %s", line)
        if self.settings.data.get('raw_irc_console_display'):
            self.console.write(line + "\n")

        # A line is: [@tags] [:source] COMMAND parameters [:text]
        rest = line
        source = ""
        if rest.startswith("@"):
            rest = rest.partition(" ")[2].lstrip()
        if rest.startswith(":"):
            source, _, rest = rest[1:].partition(" ")
        command, _, parameters = rest.partition(" ")
        text = parameters.partition(":")[2]
        user = source.partition("!")[0]

        if command == "PING":
            self._send_line(f"PONG {parameters}")
        elif command == "PRIVMSG":
            self.channelThread.add_message(user, text)
        elif command == "JOIN" and user == self.nick.lower():
            if not self.joined.is_set():
                self.joined.set()
                self._show_joined()
        elif command == "RECONNECT":
            raise OSError("twitch asked to connect again")
        elif command == "NOTICE" and not self.joined.is_set() and (
                "authentication failed" in text
                or "Improperly formatted auth" in text):
            raise LoginError(text)

    def _show_joined(self):
        self.console.write(f"Joined {self.channel} successfully.\n")
        self.console.write(
            f"You can type 'test' in the {self.channel[1:]} "
            "channel to say hello!\n")
        self.on_joined(self)

    # Sending messages

    def _send_messages(self):
        "Sends the waiting messages, no more than one every few seconds."
        while self.running:
            message = self.messages.get()
            self.joined.wait()
            if message is None or not self.running:
                break
            try:
                self._send_line(message)
            except OSError as e:
                logging.error("Could not send a message: %s", e)
            self.event.wait(SEND_INTERVAL)

    def _add_message(self, channel, message):
        # A line break would end the message and start a new command.
        text = " ".join(str(message).splitlines())
        try:
            self.messages.put_nowait(f"PRIVMSG {channel} :{text}")
        except queue.Full:
            logging.error("Too many messages are waiting to be sent")

    def send_private_message_to_IRC(self, message):
        "Sends a message to the channel."
        self._add_message(self.channel, message)

    def send_message_to_opponentbot_channel(self, message):
        "Sends a message to the bot's own channel."
        self._add_message(f"#{self.nick.lower()}", message)
