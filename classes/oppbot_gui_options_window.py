"The window that shows one of the groups of options."

import logging
import tkinter

from classes.oppbot_gui_options_general import OptionsGeneral
from classes.oppbot_gui_options_overlay import OptionsOverlay
from classes.oppbot_gui_options_twitch_chat import OptionsTwitchChat

SAVE_DELAY = 500  # milliseconds

OPTIONS = {
    "general": OptionsGeneral,
    "twitch": OptionsTwitchChat,
    "overlay": OptionsOverlay,
}


class GUIOptionsWindow:
    "Graphical User Interface Options Window for the COH Opponent Bot."

    def __init__(self, main_window, kind="general"):
        self.main_window = main_window
        self.settings = main_window.settings
        self.waiting_save = None

        self.options_menu = tkinter.Toplevel(main_window.master)
        self.options_menu.protocol("WM_DELETE_WINDOW", self.on_close_options)
        self.options_menu.title("Options")
        self.frame = OPTIONS[kind](main_window, self)
        self.options_menu.focus()

    def save_later(self):
        "Saves the settings once the user stops typing for a moment."
        if self.waiting_save:
            self.options_menu.after_cancel(self.waiting_save)
        self.waiting_save = self.options_menu.after(SAVE_DELAY, self._save)

    def _save(self):
        self.waiting_save = None
        self.settings.save()

    def on_close_options(self):
        "on close options destroy window."
        if self.waiting_save:
            self.options_menu.after_cancel(self.waiting_save)
            self._save()
        self.options_menu.destroy()
        self.main_window.options_menu = None
        # In case the window is closed in the middle of an edit, which
        # disables the buttons of the main window.
        if self.frame.editing:
            self.main_window.enable_buttons()
        logging.info("Options Window Closed")
