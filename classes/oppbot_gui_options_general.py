"The general options."

import logging
import tkinter
from tkinter import E, W, IntVar, messagebox

from classes.oppbot_logging import enable_logging
from classes.oppbot_settings import DEFAULTS


class OptionsGeneral:
    "General options of the COH Opponent Bot."

    editing = False

    def __init__(self, main_window, options_window):
        self.main_window = main_window
        self.settings = main_window.settings
        self.window = options_window.options_menu

        self.frame = tkinter.LabelFrame(
            self.window,
            text="General Options",
            padx=5,
            pady=5)
        self.frame.grid(sticky=W+E)

        self.intvar_automatic_trigger = self._create_check(
            'automaticTrigger', "Automatic Trigger", self.save_toggles)
        self.intvar_console_display_bool = self._create_check(
            'raw_irc_console_display', "Raw IRC Log To Console",
            self.save_toggles)
        self.intvar_log_errors_to_file = self._create_check(
            'logErrorsToFile', "Log Errors To File",
            self.toggle_log_errors_to_file)
        self.intvar_http_server_enabled = self._create_check(
            'http_server_enabled', "Enable HTTP Server",
            self.http_server_toggled)

        # HTTP Server Port

        self.intvar_http_server_port = IntVar(
            value=self.settings.get_int('http_server_port'))
        self.label_http_server_port = tkinter.Label(
            self.frame,
            text="HTTP Server Port (1024 to 65535):")
        self.label_http_server_port.grid(row=5, column=0, sticky=W)
        self.entry_http_server_port = tkinter.Entry(
            self.frame,
            textvariable=self.intvar_http_server_port,
            width=5)
        self.entry_http_server_port.bind("<Return>", self.save_port)
        self.entry_http_server_port.grid(row=5, column=1, sticky=W)

    def _create_check(self, setting, text, command) -> IntVar:
        "Creates the check box for a setting."
        variable = IntVar(value=int(bool(self.settings.data.get(setting))))
        check = tkinter.Checkbutton(
            self.frame,
            text=text,
            variable=variable,
            command=command)
        check.grid(sticky=W)
        return variable

    def save_port(self, event=None) -> bool:
        "Validate and save the HTTP Server Port."
        try:
            port = int(self.intvar_http_server_port.get())
        except (tkinter.TclError, ValueError):
            messagebox.showerror(
                "Invalid Input", "Please enter a valid port number.")
            self._restore_port()
            return False
        if not 1024 <= port <= 65535:
            messagebox.showerror(
                "Invalid Port", "Port must be between 1024 and 65535.")
            self._restore_port()
            return False

        self.settings.data['http_server_port'] = port
        self.settings.save()
        logging.info("HTTP Server Port set to %s", port)
        if self.intvar_http_server_enabled.get():
            messagebox.showinfo(
                "HTTP Server Port Updated",
                f"HTTP Server Port has been set to {port}.\n"
                "Toggle the HTTP Server off and on to apply changes.")
        self.window.focus()
        return True

    def _restore_port(self):
        "Shows the last valid port."
        port = self.settings.get_int('http_server_port')
        if not 1024 <= port <= 65535:
            port = DEFAULTS['http_server_port']
        self.intvar_http_server_port.set(port)

    def http_server_toggled(self):
        "Starts or stops the HTTP Server."
        if self.intvar_http_server_enabled.get():
            if not self.main_window.http_server_start():
                self.intvar_http_server_enabled.set(0)
        else:
            self.main_window.http_server_stop()
        self.save_toggles()

    def toggle_log_errors_to_file(self):
        "Change preference for logging errors to file."
        enable_logging(bool(self.intvar_log_errors_to_file.get()))
        self.save_toggles()

    def save_toggles(self):
        "saves all toggles."
        self.settings.data.update({
            'automaticTrigger': bool(self.intvar_automatic_trigger.get()),
            'logErrorsToFile': bool(self.intvar_log_errors_to_file.get()),
            'raw_irc_console_display':
                bool(self.intvar_console_display_bool.get()),
            'http_server_enabled':
                bool(self.intvar_http_server_enabled.get()),
        })
        self.settings.save()
