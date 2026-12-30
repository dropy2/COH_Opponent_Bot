"Passes work from background threads to the window."

import logging
import queue
import tkinter

INTERVAL = 250  # milliseconds
MOST_LINES = 2000


class UIQueue:
    """Runs functions on the thread of the window.

    Tkinter can only be used from the thread that its main loop runs on, so
    background threads leave their work here. This also is the console: its
    write method can be called from any thread.
    """

    def __init__(self, master, text_widget: tkinter.Text):
        self.master = master
        self.text_widget = text_widget
        self.queue = queue.SimpleQueue()
        self._run_waiting()

    def call(self, function, *arguments):
        "Runs a function on the window's thread, soon."
        self.queue.put((function, arguments))

    def write(self, message):
        "Adds a message to the console."
        self.call(self._insert, message)

    def _run_waiting(self):
        while not self.queue.empty():
            function, arguments = self.queue.get()
            try:
                function(*arguments)
            except Exception:
                logging.exception("Problem while updating the window")
        self.master.after(INTERVAL, self._run_waiting)

    def _insert(self, message):
        self.text_widget.insert(tkinter.END, message + "\n")
        # Forget the oldest lines, so that memory use doesn't keep growing.
        lines = int(self.text_widget.index("end-1c").split(".")[0])
        if lines > MOST_LINES:
            self.text_widget.delete("1.0", f"{lines - MOST_LINES + 1}.0")
