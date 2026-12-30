"The twitch chat options."

import tkinter
from tkinter import (
    DISABLED, E, N, NORMAL, S, W, IntVar, StringVar, messagebox
    )

from classes.oppbot_gui_widgets import create_variable_buttons
from classes.oppbot_settings import TEXT_VARIABLES
from classes.oppbot_validation import is_twitch_name


class OptionsTwitchChat:
    "Twitch chat options of the COH Opponent Bot."

    def __init__(self, main_window, options_window):
        self.main_window = main_window
        self.settings = main_window.settings
        self.save_later = options_window.save_later
        # If a field is being edited, for which other buttons are disabled.
        self.editing = False

        self.frame = tkinter.LabelFrame(
            options_window.options_menu,
            text="Twitch Chat Options",
            padx=5,
            pady=5)

        self.frame.grid(sticky=N+S+W+E)
        self.frame.grid_rowconfigure(0, weight=1)
        self.frame.grid_columnconfigure(0, weight=1)

        v = int(bool(self.settings.data.get('showOwn')))
        self.intvar_show_own = IntVar(value=v)
        v = int(bool(self.settings.data.get('writePlaceYourBetsInChat')))
        self.intvar_place_bets = IntVar(value=v)
        v = int(bool(self.settings.data.get('enable_twitch_bot')))
        self.intvar_enable_twitch_bot = IntVar(value=v)

        self.stringvar_twitch_chat_pf = StringVar()

        # enable check

        self.check_enable_twitch_bot = tkinter.Checkbutton(
            self.frame,
            text="Enable Twitch Bot",
            variable=self.intvar_enable_twitch_bot,
            command=self.toggle_enable_twitch)

        self.check_enable_twitch_bot.grid(sticky=W)

        # label Frame
        self.frame_twitch_channel = tkinter.LabelFrame(
            self.frame,
            text="Twitch Channel",
            padx=5,
            pady=5)
        self.frame_twitch_channel.grid(sticky=W+E)
        self.frame_twitch_channel.grid_rowconfigure(0, weight=1)
        self.frame_twitch_channel.grid_columnconfigure(0, weight=1)

        # twitch channel label
        tkinter.Label(
            self.frame_twitch_channel,
            text="Connect To Channel"
            ).grid(row=0, column=0, sticky=W)

        # twitch entry

        self.entry_twitch_channel = tkinter.Entry(self.frame_twitch_channel, width=100)
        self.entry_twitch_channel.grid(row=0, column=1)

        twitch_name = "Enter Your Twitch Channel Name Here"
        if self.settings.data.get('channel'):
            twitch_name = self.settings.data.get('channel')
        self.entry_twitch_channel.insert(0, twitch_name)

        self.entry_twitch_channel.config(state="disabled")

        # twitch button

        self.button_twitch_channel = tkinter.Button(
            self.frame_twitch_channel, text="edit", command=self.edit_twitch_name)
        self.button_twitch_channel.config(width=10)
        self.button_twitch_channel.grid(row=0, column=2)

        # show own stats check

        self.check_own = tkinter.Checkbutton(
            self.frame,
            text="Show Own Stats",
            variable=self.intvar_show_own,
            command=self.save_toggles)

        self.check_own.grid(sticky=W)


        # write start bets check

        self.check_start_bets = tkinter.Checkbutton(
            self.frame,
            text="Write !startbets in Chat on game start",
            variable=self.intvar_place_bets,
            command=self.save_toggles)

        self.check_start_bets.grid(sticky=W)

        # Text Variables

        self.frame_overlay_text = tkinter.LabelFrame(
            self.frame,
            text="Text Variables",
            padx=5,
            pady=5
            )
        self.frame_overlay_text.grid(sticky=N+W+E)

        create_variable_buttons(
            self.frame,
            self.frame_overlay_text,
            [(name, "gray62") for name in TEXT_VARIABLES],
            columns=7)

        # Entry

        self.label_chat_preformat = tkinter.Label(
            self.frame,
            text="Chat Output Pre-Format")
        self.label_chat_preformat.grid(sticky=W)

        self.entry_chat_custom = tkinter.Entry(
            self.frame,
            width=120,
            textvariable=self.stringvar_twitch_chat_pf)

        self.stringvar_twitch_chat_pf.set(
            self.settings.data.get('chat_custom_pf') or "")
        self.stringvar_twitch_chat_pf.trace_add(
            "write", self.save_custom_chat_preformat)

        self.entry_chat_custom.grid(sticky=W)

        # CustomBotCredientials

        # label Frame
        self.frame_optional_bot_credentials = tkinter.LabelFrame(
            self.frame,
            text="Optional Bot Credentials",
            padx=5,
            pady=5)
        self.frame_optional_bot_credentials.grid(sticky=W+E)
        self.frame_optional_bot_credentials.grid_rowconfigure(0, weight=1)
        self.frame_optional_bot_credentials.grid_columnconfigure(0, weight=1)

        # entry
        self.label_botacc = tkinter.Label(
            self.frame_optional_bot_credentials,
            text="Bot Account Name")
        self.label_botacc.grid(sticky=W, row=0, column=0)

        self.entry_bot_account_name = tkinter.Entry(
            self.frame_optional_bot_credentials,
            width=100)

        self.entry_bot_account_name.grid(sticky=E, row=0, column=1)

        if (self.settings.data.get('botUserName')):
            self.entry_bot_account_name.insert(
                0,
                str(self.settings.data.get('botUserName')))

        self.entry_bot_account_name.config(state="disabled")

        # button
        self.button_bot_account_name = tkinter.Button(
            self.frame_optional_bot_credentials,
            text="edit",
            command=self.edit_bot_name)
        self.button_bot_account_name.config(width=10)
        self.button_bot_account_name.grid(sticky=E, row=0, column=2)


        # label

        self.label_botkey = tkinter.Label(
            self.frame_optional_bot_credentials,
            text="Bot oAuth Key")
        self.label_botkey.grid(sticky=W, row=1, column=0)

        # entry

        self.entry_bot_oAuthKey = tkinter.Entry(
            self.frame_optional_bot_credentials,
            width=100)

        self.entry_bot_oAuthKey.grid(sticky=E, row=1, column=1)

        if (self.settings.data.get('botOAuthKey')):
            self.entry_bot_oAuthKey.insert(
                0,
                str(self.settings.data.get('botOAuthKey')))

        self.entry_bot_oAuthKey.config(show="*")
        self.entry_bot_oAuthKey.config(state="disabled")

        # button

        self.button_bot_OAuthKey = tkinter.Button(
            self.frame_optional_bot_credentials,
            text="edit",
            command=self.edit_oauth_key)
        self.button_bot_OAuthKey.config(width=10)
        self.button_bot_OAuthKey.grid(sticky=E, row=1, column=2)

    def save_custom_chat_preformat(self, *_):
        "Called for every change to the chat format."
        self.settings.data['chat_custom_pf'] = (
            self.stringvar_twitch_chat_pf.get())
        self.save_later()

    def save_toggles(self):
        "saves all toggles."
        self.settings.data.update({
            'showOwn': bool(self.intvar_show_own.get()),
            'writePlaceYourBetsInChat': bool(self.intvar_place_bets.get()),
            'enable_twitch_bot': bool(self.intvar_enable_twitch_bot.get()),
        })
        self.settings.save()

    def toggle_enable_twitch(self):
        "Enables or disables connecting to twitch."
        self.save_toggles()
        self.main_window.update_connect_button()

    def _edit(self, entry, button, setting, is_valid, title, explanation):
        "Starts editing a field, or saves it if it was being edited."
        if entry.cget('state') == DISABLED:
            self.editing = True
            self.main_window.disable_everything()
            entry.config(state=NORMAL)
            button.config(state=NORMAL)
            return

        value = entry.get().strip()
        if value and not is_valid(value):
            messagebox.showerror(title, explanation)
            return
        entry.config(state=DISABLED)
        self.settings.data[setting] = value
        self.settings.save()
        # Several fields can be edited at the same time.
        self.editing = NORMAL in (
            self.entry_twitch_channel.cget('state'),
            self.entry_bot_account_name.cget('state'),
            self.entry_bot_oAuthKey.cget('state'))
        self.main_window.enable_buttons()

    def edit_twitch_name(self):
        "edit twitch name."
        self._edit(
            self.entry_twitch_channel, self.button_twitch_channel,
            'channel', is_twitch_name,
            "Invalid Twitch channel",
            "That doesn't look like a valid channel name\n"
            "Twitch user names should be 4-24 characters long\n"
            "and only contain letters numbers and underscores.")

    def edit_bot_name(self):
        "edit bot name."
        self._edit(
            self.entry_bot_account_name, self.button_bot_account_name,
            'botUserName', is_twitch_name,
            "Invalid Twitch channel",
            "That doesn't look like a valid Twitch user name\n"
            "Twitch user names should be 4-24 characters long\n"
            "and only contain letters numbers and underscores.")

    def edit_oauth_key(self):
        "edit oauth key."
        self._edit(
            self.entry_bot_oAuthKey, self.button_bot_OAuthKey,
            'botOAuthKey', lambda key: key.startswith("oauth:"),
            "Invalid OAuth Key",
            "Please enter your bots OAuth Key\n"
            "It should be 36 characters long and "
            "start with oauth:\n"
            "You can find it here https://twitchapps.com/tmi/")
