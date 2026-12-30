"Gets player statistics."

import json
import logging
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from classes.oppbot_player_stat import PlayerStat

REQUEST_TIMEOUT = 10  # seconds
CACHE_TIME = 60  # seconds


class StatsRequest:
    "Contacts Relic COH1 server via proxy to get steam player data."

    # Responses are shared by all requests for a short time, because the same
    # player is often needed more than once in a row.
    _cache = {}
    _cache_lock = threading.Lock()

    def __init__(self, settings):
        self.settings = settings
        self.userStatCache = None
        # What the server says about this program, such as DENIED or OUTOFDATE.
        self.info = None
        self.message = None
        self.reason = None

    def return_stats(self, steam64ID) -> PlayerStat | None:
        "Returns the stats of a player, or None if there are none."
        self.userStatCache = response = self._get_response(steam64ID)
        if not response:
            return None
        self.info = response.get('info')
        self.message = response.get('message')
        self.reason = response.get('reason')
        try:
            if response['result']['message'] == "SUCCESS":
                return PlayerStat(response, steam64ID)
        except (AttributeError, KeyError, TypeError, ValueError):
            logging.exception("Unexpected answer from the stats server")
        return None

    def server_notices(self) -> tuple[bool, list]:
        """Returns if the server refused to answer, and what the user should
        be told about that or about a new version."""
        info = self.info or ""
        if "DENIED" in info:
            notices = ["Unable to get data from the relic server.",
                       self.reason, self.message]
            return True, [str(notice) for notice in notices if notice]
        if "OUTOFDATE" in info and self.message:
            return False, [str(self.message)]
        return False, []

    def _get_response(self, steam64ID) -> dict | None:
        steam64ID = str(steam64ID)
        if len(steam64ID) != 17 or not steam64ID.isdecimal():
            logging.error("Not a steam number: %s", steam64ID)
            return None

        now = time.monotonic()
        with self._cache_lock:
            for key, (expires, _) in list(self._cache.items()):
                if expires < now:
                    del self._cache[key]
            if steam64ID in self._cache:
                return self._cache[steam64ID][1]

        query = urllib.parse.urlencode({
            'steamNumber': self.settings.data.get('steamNumber'),
            'version': self.settings.privatedata.get('version_number')})
        url = (self.settings.privatedata.get('relicServerProxyStatRequest')
               + f"{steam64ID}&{query}")
        try:
            response = json.loads(self._read(url))
        except (OSError, ValueError) as e:
            # OSError covers a server that is down as well as a timeout.
            logging.error("Could not get stats for %s: %s", steam64ID, e)
            return None
        if not isinstance(response, dict):
            logging.error("Unexpected answer from the stats server")
            return None

        with self._cache_lock:
            self._cache[steam64ID] = (now + CACHE_TIME, response)
        return response

    @staticmethod
    def _read(url) -> bytes:
        try:
            with urllib.request.urlopen(url, timeout=REQUEST_TIMEOUT) as reply:
                return reply.read()
        except urllib.error.URLError as e:
            if not isinstance(e.reason, ssl.SSLCertVerificationError):
                raise
        # This program has never required a valid certificate, so carry on
        # without one instead of failing, but for this request only.
        logging.warning("The stats server's certificate is not valid.")
        context = ssl._create_unverified_context()
        with urllib.request.urlopen(
                url, timeout=REQUEST_TIMEOUT, context=context) as reply:
            return reply.read()
