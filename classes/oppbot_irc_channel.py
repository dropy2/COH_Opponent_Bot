"The commands that can be given in twitch chat."

import logging
import queue
import re
import threading

from classes.oppbot_game_data import GameData


class IRC_Channel(threading.Thread):
    """Answers the commands in the chat.

    This has its own thread because an answer can take a while, and the
    connection must be kept alive in the meantime.
    """

    def __init__(self, irc_client, settings):
        super().__init__(name="IRC_Channel", daemon=True)
        self.irc_client = irc_client
        self.settings = settings
        self.queue = queue.SimpleQueue()
        self.running = True
        self.game_data = GameData(settings=settings, irc_client=irc_client)

        self.commands = (
            (r"!?(opponent|opp)\??|!?place your bets", self.opponent),
            (r"!?gameinfo\??", self.game_info),
            (r"!?story\??", self.story),
            (r"!?debug\??", self.print_info_to_debug),
        )

    def run(self):
        while self.running:
            function, arguments = self.queue.get()
            if not self.running:
                break
            try:
                function(*arguments)
            except Exception:
                logging.exception("Problem with a chat command")
        self.game_data.close()
        logging.info("IRC_Channel Exiting Main Loop!")

    def close(self):
        "Stops answering."
        self.running = False
        self.queue.put((None, ()))  # wakes up the thread

    def add_message(self, user, message):
        "Handles a chat message, soon."
        self.queue.put((self.check_for_user_command, (user, message)))

    def add_test(self):
        "Shows the user's own stats in the console, soon."
        self.queue.put((self.test_output, ()))

    def reply(self, message):
        "Sends a message to the chat."
        self.irc_client.send_private_message_to_IRC(message)

    def check_for_user_command(self, user, message):
        "Compares a message to the known commands."
        user = user.lower()
        message = " ".join(message.lower().split())
        admin = self.settings.privatedata.get('adminUserName').lower()
        channel = (self.settings.data.get('channel') or "").lower()

        for pattern, function in self.commands:
            if re.fullmatch(pattern, message):
                function()
        if message == "test" and user in (admin, channel):
            self.reply(
                "I'm here! Pls give me mod to prevent twitch"
                " from autobanning me for spam if I have to send"
                " a few messages quickly.")
            self.irc_client.console.write(
                "Oh hi again, I heard you in the "
                f"{self.irc_client.channel[1:]} channel.")
        if message == "exit" and user == admin:
            self.irc_client.close()

    def opponent(self):
        "Outputs the opponent's stats."
        if self.game_data.get_data_from_game():
            self.game_data.output_opponent_data()
        else:
            self.reply("Can't find the opponent right now.")

    def game_info(self):
        "Outputs a summary of the current game."
        data = self.game_data
        if data.get_data_from_game():
            data.get_mapNameFull_from_UCS_file()
            self.reply(
                f"Map : {data.mapNameFull},"
                f" High Resources : {data.highResources},"
                f" Automatch : {data.automatch},"
                f" Slots : {data.slots},"
                f" Players : {data.numberOfPlayers}.")

    def story(self):
        "Outputs the description of the map."
        if self.game_data.get_data_from_game():
            self.game_data.get_mapDescriptionFull_from_UCS_file()
            self.reply(f"{self.game_data.mapDescriptionFull}.")

    def print_info_to_debug(self):
        "Writes everything about the game to the log file."
        self.game_data.get_data_from_game()
        self.game_data.get_mapDescriptionFull_from_UCS_file()
        self.game_data.get_mapNameFull_from_UCS_file()
        logging.info(self.game_data)
        self.reply("GameData saved to log file.")

    def test_output(self):
        "Shows the user's own stats in the console."
        data = GameData(
            settings=self.settings, console=self.irc_client.console)
        data.test_output()
