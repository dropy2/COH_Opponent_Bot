"The log file."

import logging
import logging.handlers
import os

LOG_FILE = "COH_Opponent_Bot.log"
LARGEST_SIZE = 1024 * 1024


def start_logging():
    "Sends the log to a file, and keeps the file of the previous run."
    handler = logging.handlers.RotatingFileHandler(
        LOG_FILE, maxBytes=LARGEST_SIZE, backupCount=1, encoding="utf-8",
        delay=True)
    if os.path.isfile(LOG_FILE):
        try:
            handler.doRollover()
        except OSError:
            pass  # another copy of the program is using it
    logging.basicConfig(
        format='%(asctime)s (%(threadName)-10s) [%(levelname)s] %(message)s',
        handlers=[handler],
        level=logging.INFO)


def enable_logging(enabled):
    "Turns writing to the log on or off."
    logging.getLogger().disabled = not enabled
