"Watches the game in the background."

import logging
import threading

from classes import oppbot_pages as pages
from classes.oppbot_game_data import GameData

# After a few quick tries, looking up the players is tried less often. It
# searches all of the game's memory, which should not go on during a match.
QUICK_TRIES = 3
LONGEST_WAIT = 120  # seconds


class MemoryMonitor(threading.Thread):
    "Checks when COH1 game has started/ended."

    def __init__(self, settings, poll_interval=10, console=None):
        super().__init__(name="MemoryMonitor", daemon=True)
        self.settings = settings
        self.poll_interval = max(1, poll_interval)
        self.irc_client = None
        self.event = threading.Event()
        self.running = True

        self.gameData = GameData(settings=settings, console=console)
        # The game that was last reported as started, if it isn't over yet.
        self.reported_game = None
        self.failed_tries = 0
        self.polls_to_skip = 0

    def run(self):
        logging.info("Memory Monitor Started!")
        while self.running:
            try:
                self.check_game()
            except Exception:
                # Whatever goes wrong, keep watching for the next game.
                logging.exception("Problem while checking the game")
            self.event.wait(self.poll_interval)
        self.gameData.close()
        logging.info("Memory Monitor Exiting Main Loop!")

    def check_game(self):
        "Compares the state of the game to that of the last check."
        self.gameData.irc_client = self.irc_client
        if not self.gameData.check_for_game():
            self.failed_tries = 0
            self.polls_to_skip = 0
            if self.reported_game:
                self.reported_game = None
                self.game_over()
            return

        if self.polls_to_skip:
            self.polls_to_skip -= 1
            return
        if not self.gameData.get_data_from_game():
            self.failed_tries += 1
            wait = self.poll_interval * 2 ** min(
                max(0, self.failed_tries - QUICK_TRIES), 10)
            self.polls_to_skip = max(
                0, min(wait, LONGEST_WAIT) // self.poll_interval - 1)
            return

        self.failed_tries = 0
        if self.gameData.game_id != self.reported_game:
            self.reported_game = self.gameData.game_id
            self.game_started()

    def game_started(self):
        "Shows the players, and tells the opponent bot channel."
        if self.settings.data.get('automaticTrigger'):
            self.gameData.output_opponent_data()
        if not self.irc_client:
            return
        channel = self.settings.data.get('channel')
        steam_number = self.settings.data.get('steamNumber')
        self.irc_client.send_message_to_opponentbot_channel(
            f"!setsteam,{channel},{steam_number}")
        description = self.gameData.get_game_description_string()
        if description:
            self.irc_client.send_message_to_opponentbot_channel(description)
        if self.settings.data.get('writePlaceYourBetsInChat'):
            self.irc_client.send_private_message_to_IRC("!startbets")

    def game_over(self):
        "Clears the overlay."
        if self.settings.data.get('clearOverlayAfterGameOver'):
            pages.clear_overlay()

    def close(self):
        "Stops watching."
        logging.info("Memory Monitor Closing!")
        self.running = False
        self.event.set()
