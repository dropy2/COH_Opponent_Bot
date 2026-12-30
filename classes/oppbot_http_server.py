"Serves the overlay to a browser on this or another computer."

import http.server
import logging
import os
import threading
import urllib.parse

# Only what the pages are made of is served. The program's folder also has
# files that must stay private, such as data.json with the twitch OAuth key.
SERVED_TYPES = {
    ".html", ".css", ".js", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp",
    ".ico", ".woff", ".woff2", ".ttf", ".otf"}


class PageServer(http.server.ThreadingHTTPServer):
    "Handles each request on a thread of its own."

    # On Windows this would hide that another program uses the port.
    allow_reuse_address = os.name != "nt"

    def handle_error(self, request, client_address):
        "Called when a browser closes a connection early, for example."
        logging.debug("Problem with a request", exc_info=True)


class OppBotHttpServer(threading.Thread):
    "A simple HTTP server that serves the overlay and stats pages."

    def __init__(self, host='0.0.0.0', port=8888):
        "Raises an OSError if the port can't be used."
        super().__init__(name="HttpServer", daemon=True)
        self.httpd = PageServer((host, port), PageRequestHandler)

    def run(self):
        "Handles requests until the server is stopped."
        logging.info("HTTP server started on port %s", self.httpd.server_port)
        self.httpd.serve_forever(poll_interval=1)

    def stop(self):
        "Stops the server."
        self.httpd.shutdown()
        self.httpd.server_close()
        logging.info("HTTP server stopped.")


class PageRequestHandler(http.server.SimpleHTTPRequestHandler):
    "Serves the files that the pages need, and nothing else."

    timeout = 30  # seconds before an idle connection is closed
    # Otherwise these come from the registry, where programs can change them.
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".html": "text/html; charset=utf-8",
        ".css": "text/css",
        ".js": "text/javascript",
    }

    def send_head(self):
        "Called for both GET and HEAD requests."
        if self.path == "/":
            self.path = "/overlay.html"
        # The file that would be opened decides, rather than the address:
        # Windows ignores dots and spaces at the end of a name, for one.
        path = os.path.realpath(self.translate_path(self.path))
        name = urllib.parse.unquote(self.path).split("?")[0]
        extension = os.path.splitext(path)[1].lower()
        if (
            extension not in SERVED_TYPES
            or ":" in name  # alternate names for the content of a file
            or not os.path.isfile(path)
        ):
            self.send_error(404)
            return None
        return super().send_head()

    def end_headers(self):
        # Browsers have to ask if a page changed instead of assuming it isn't.
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, format, *args):
        "Leaves the log alone: an open overlay makes a request every 2s."
        logging.debug(format, *args)
