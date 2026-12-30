"The main window."

import base64
import logging
import os
import re
import tempfile
import threading
import tkinter
import tkinter.filedialog
import webbrowser
from tkinter import (
    DISABLED,
    END,
    N,
    E,
    NORMAL,
    S,
    W,
    Menu,
    messagebox,
    ttk
    )

from TkToolTip import ToolTip

from classes import oppbot_pages as pages
from classes.oppbot_console import UIQueue
from classes.oppbot_game_data import GameData
from classes.oppbot_gui_options_window import GUIOptionsWindow
from classes.oppbot_http_server import OppBotHttpServer
from classes.oppbot_icon import Icon
from classes.oppbot_irc_client import IRC_Client
from classes.oppbot_memory_monitor import MemoryMonitor
from classes.oppbot_settings import Settings
from classes.oppbot_stats_request import StatsRequest
from classes.oppbot_validation import is_steam_number, is_twitch_name

STEAM_NAME_HINT = "Enter Your Steam Name Here"
STEAM_NUMBER_HINT = "Enter Your Steam Number Here (17 digits)"
UCS_FILE = "\\CoH\\Engine\\Locale\\English\\RelicCOH.English.ucs"

# The Won and Yen signs, which Korean and Japanese paths have as separators
FOREIGN_SEPARATORS = re.compile("[\u20A9\uFFE6\u00A5\uFFE5]")
SETTINGS_FILE_TYPES = [('Json', '*.json'), ('All Files', '*.*')]


class GUIMainWindow:
    "Graphical User Interface for the COH Opponent Bot."

    def __init__(self, settings: Settings):
        self.settings = settings
        self.irc_twitch_client = None
        self.coh_memory_monitor = None
        self.http_server = None
        self.options_menu = None

        self.master = tkinter.Tk()
        self.style = ttk.Style()
        self.master.title("COH Opponent Bot")

        self._create_information_frame()
        self._create_twitch_frame()
        self._create_overlay_frame()
        self._create_console()
        self._set_icon()
        self._create_menu()

        self.master.protocol("WM_DELETE_WINDOW", self.on_closing)

    def run(self):
        "Starts everything, and returns when the window is closed."
        self.start_coh_monitor()
        if self.settings.data.get('http_server_enabled'):
            self.http_server_start()
        self.run_in_background(self._find_user_name)
        self.master.mainloop()

    # Creating the window

    def _create_information_frame(self):
        "Creates the fields for the user's steam name, number and game."
        self.frame_game_info = tkinter.LabelFrame(
            self.master,
            text="Required Information"
        )
        self.frame_game_info.grid(sticky=N+S+E+W)
        self.frame_game_info.grid_rowconfigure(0, weight=1)
        self.frame_game_info.grid_columnconfigure(0, weight=1)

        # Labels

        tkinter.Label(
            self.frame_game_info,
            text="Steam Name"
            ).grid(row=0, sticky=W)
        tkinter.Label(
            self.frame_game_info,
            text="Steam64ID Number"
            ).grid(row=1, sticky=W)
        tkinter.Label(
            self.frame_game_info,
            text="RelicCOH.exe path"
            ).grid(row=2, sticky=W)

        # Entry Widgets

        self.entry_steam_name = tkinter.Entry(self.frame_game_info, width=70)
        self.entry_steam_name.grid(row=0, column=1)
        self.entry_steam64id_number = tkinter.Entry(self.frame_game_info, width=70)
        self.entry_steam64id_number.grid(row=1, column=1)
        self.entry_relic_coh_path = tkinter.Entry(self.frame_game_info, width=70)
        self.entry_relic_coh_path.grid(row=2, column=1)
        self.show_information()

        # Edit Buttons

        # Steam Name Button

        self.button_steam_name = tkinter.Button(
            self.frame_game_info,
            text="edit",
            command=self.edit_steam_name)

        self.button_steam_name.config(width=10)
        self.button_steam_name.grid(row=0, column=2)

        # SteamID Button

        self.button_steam64id_number = tkinter.Button(
            self.frame_game_info,
            text="edit",
            command=self.edit_steam_number)

        self.button_steam64id_number.config(width=10)
        self.button_steam64id_number.grid(row=1, column=2)

        # COH Location Button

        self.button_coh_browse = tkinter.Button(
            self.frame_game_info,
            text="browse",
            command=self.locate_coh)

        self.button_coh_browse.config(width=10)
        self.button_coh_browse.grid(row=2, column=2)

    def _create_twitch_frame(self):
        "Creates the button to connect to twitch."
        self.frame_twitch = tkinter.LabelFrame(
            self.master,
            text="Twitch"
        )
        self.frame_twitch.grid(sticky=N+S+W+E)
        self.frame_twitch.grid_rowconfigure(0, weight=1)
        self.frame_twitch.grid_columnconfigure(0, weight=1)

        # Connect Button

        self.button_connect = ttk.Button(
            self.frame_twitch,
            text="Connect",
            style='Connect.TButton',
            command=self.connect_irc
            )

        self.style.configure(
            'Connect.TButton',
            font='calibri',
            size=10,
            foreground='red')

        self.button_connect.grid(
            sticky=W+E+N+S,
            padx=30,
            pady=30,
            row=0,
            column=0)

        self.update_connect_button()

        # Connect Button Tool Tip

        self.tooltip_connect_button = ToolTip(
            self.button_connect,
            text="Press to connect to twitch. (optional)",
            delay=1)

        # Options Button

        self.button_options = tkinter.Button(
            self.frame_twitch,
            text="options",
            command=self.create_twitch_options_menu)

        self.button_options.config(width=10)
        self.button_options.grid(
            sticky=E,
            row=0,
            column= 1)

        # test output button

        self.button_test = None
        if self.settings.privatedata.get("devMode"):

            self.button_test = tkinter.Button(
                self.frame_twitch,
                text="Test Output",
                command=self.test_stats)

            self.button_test.config(width=10)
            self.button_test.grid(
                sticky=E,
                row=1,
                column=1)
            self.button_test.config(state=DISABLED)

        #Add in extra entry field for sending messages to twitch chat as the bot.
        if self.settings.privatedata.get('devMode'):

            # Frame messaage

            self.frame_message = tkinter.LabelFrame(
                self.frame_twitch,
                text="Send To Chat"
            )
            self.frame_message.grid(sticky=N+S+W+E, columnspan=2)
            self.frame_message.grid_rowconfigure(0, weight=1)
            self.frame_message.grid_columnconfigure(0, weight=1)

            #create entry field

            self.entry_send_message = tkinter.Entry(
                self.frame_message,
                width=70)
            self.entry_send_message.grid(sticky=W, row=0)
            self.entry_send_message.bind(
                '<Return>',
                self.send_to_chat)

            #create send button

            self.button_send = tkinter.Button(
            self.frame_message, text="send",
            command=self.send_to_chat)
            self.button_send.config(width=10)
            self.button_send.grid(sticky=E, row=0, column=1)

    def _create_overlay_frame(self):
        "Creates the buttons for the overlay."
        self.frame_overlay = tkinter.LabelFrame(
            self.master,
            text="Overlay"
        )

        self.frame_overlay.grid(sticky=N+S+W+E)
        self.frame_overlay.grid_rowconfigure(0, weight=1)
        self.frame_overlay.grid_columnconfigure(0, weight=1)

        # Overlay Options Button

        self.button_options = tkinter.Button(
            self.frame_overlay,
            text="options",
            command=self.create_overlay_options_menu)

        self.button_options.config(width=10)
        self.button_options.grid(
            sticky=E+W,
            row=0,
            column= 1)

        # Open Overlay Button

        self.button_open_overlay = ttk.Button(
            self.frame_overlay,
            text="Open Overlay in Browser",
            style='Overlay.TButton',
            command=self.open_overlay_browser)

        self.button_open_overlay.config(width=20)
        self.button_open_overlay.grid(
            sticky=W+E,
            row=0,
            column=0,
            padx=30,
            pady=30)

        self.style.configure(
            'Overlay.TButton',
            font='calibri',
            size=10,
            foreground='blue')

        # Tooltip Overlay Button

        self.tooltip_overlay_button = ToolTip(
            self.button_open_overlay,
            text="Display Overlay in your Web-browser, will be blank \n"
                 "until the COH game has started.",
            delay=1
        )

        # Clear Overlay Button

        self.clear_overlay_button = tkinter.Button(
            self.frame_overlay,
            text="Clear Overlay",
            command=pages.clear_overlay)

        self.clear_overlay_button.config(width=10)
        self.clear_overlay_button.grid(
            sticky=E,
            row=1,
            column=1,
            pady=(0,5))

    def _create_console(self):
        "Creates the text field that messages are shown in."
        self.frame_console = tkinter.LabelFrame(
            self.master,
            text="Console Output:"
            )
        self.frame_console.grid()

        # Text Console

        self.txt_console = tkinter.Text(
            self.frame_console,
            height=10)
        self.txt_console.grid(sticky="nsew", row=1, column=0, padx=2, pady=2)

        # create a Scrollbar and associate it with txt
        scrollbar = ttk.Scrollbar(self.frame_console, command=self.txt_console.yview)
        scrollbar.grid(sticky='nsew', row=1, column=1)
        self.txt_console['yscrollcommand'] = scrollbar.set

        # copy from console window
        # Create a menu

        self.the_menu = tkinter.Menu(self.master, tearoff=0)
        self.the_menu.add_command(label="Cut")
        self.the_menu.add_command(label="Copy")
        self.the_menu.add_command(label="Paste")

        # Bind a func to right click
        self.txt_console.bind_class("Text" , '<Button-3>', self.show_menu)
        self.master.bind_class("Entry", '<Button-3>', self.show_menu)

        # Lets every thread show messages and update the window.
        self.ui = UIQueue(self.master, self.txt_console)

    def _set_icon(self):
        "Sets the icon, which tkinter can only read from a file."
        handle, path = tempfile.mkstemp(suffix=".ico")
        try:
            with os.fdopen(handle, "wb") as icon_file:
                icon_file.write(base64.b64decode(Icon.icon))
            self.master.wm_iconbitmap(path)
        except (OSError, tkinter.TclError):
            logging.exception("Could not set the icon")
        finally:
            os.remove(path)

    def _create_menu(self):
        "Creates the menu bar."
        self.menu_bar = Menu(self.master)
        self.menu_file = Menu(self.menu_bar, tearoff=0)

        # File Menu

        self.menu_bar.add_cascade(label="File", menu=self.menu_file)

        self.menu_file.add_command(
            label="Load Preferences",
            command=self.load_preferences)
        self.menu_file.add_command(
            label="Save Preferences",
            command=self.save_preferences)
        self.menu_file.add_separator()

        self.menu_file.add_command(label="Exit", command=self.on_closing)

        # Edit Menu

        self.menu_edit = Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label="Edit", menu=self.menu_edit)

        self.menu_edit.add_command(
            label="Cut",
            command=lambda: self.edit_focused('<<Cut>>')
        )
        self.menu_edit.add_command(
            label="Copy",
            command=lambda: self.edit_focused('<<Copy>>')
        )
        self.menu_edit.add_command(
            label="Paste",
            command=lambda: self.edit_focused('<<Paste>>')
        )


        # Setting Menu

        self.menu_settings = Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label="Settings", menu=self.menu_settings)

        self.menu_settings.add_command(
            label="Settings",
            command=self.create_general_options_menu)

        # Help Menu

        self.menu_help = Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label="Help", menu=self.menu_help)

        self.menu_help.add_command(
            label="About...",
            command=self.show_about_dialogue)

        self.master.config(menu=self.menu_bar)

    # Showing things

    def show_information(self):
        "Shows the settings in the fields at the top."
        for entry, text in (
            (self.entry_steam_name,
             self.settings.data.get('steamAlias') or STEAM_NAME_HINT),
            (self.entry_steam64id_number,
             self.settings.data.get('steamNumber') or STEAM_NUMBER_HINT),
            (self.entry_relic_coh_path,
             self.settings.data.get('cohPath') or ""),
        ):
            entry.config(state=NORMAL)
            entry.delete(0, END)
            entry.insert(0, str(text))
            entry.config(state=DISABLED)

    def _find_user_name(self):
        "Asks the stats server for the user's name, if it isn't known."
        data = self.settings.data
        if data.get('channel') or data.get('steamAlias'):
            return
        if not data.get('steamNumber'):
            return
        stats = StatsRequest(self.settings).return_stats(data['steamNumber'])
        if stats and stats.alias:
            data['channel'] = data['steamAlias'] = stats.alias
            self.ui.call(self._show_user_name)

    def _show_user_name(self):
        if self.entry_steam_name.cget('state') == DISABLED:
            self.show_information()

    @staticmethod
    def run_in_background(function, *arguments):
        "Runs something slow without making the window unresponsive."
        def run():
            try:
                function(*arguments)
            except Exception:
                logging.exception("Problem in the background")

        threading.Thread(target=run, daemon=True).start()

    @staticmethod
    def open_page(page):
        "Opens one of the pages in the browser."
        webbrowser.open(os.path.abspath(page), new=2)

    def open_overlay_browser(self):
        "Updates the overlay and opens it."
        self.run_in_background(self._open_overlay)

    def _open_overlay(self):
        game_data = GameData(settings=self.settings)
        if game_data.get_data_from_game():
            game_data.output_opponent_data()
        game_data.close()
        self.open_page(pages.OVERLAY_PAGE)

    def edit_focused(self, event):
        "Cuts, copies or pastes in the field that has the cursor."
        widget = self.master.focus_get()
        if widget:
            widget.event_generate(event)

    def show_menu(self, e):
        "Cut Copy Paste."
        w = e.widget
        self.the_menu.entryconfigure("Cut",
        command=lambda: w.event_generate("<<Cut>>"))
        self.the_menu.entryconfigure("Copy",
        command=lambda: w.event_generate("<<Copy>>"))
        self.the_menu.entryconfigure("Paste",
        command=lambda: w.event_generate("<<Paste>>"))
        self.the_menu.tk.call("tk_popup", self.the_menu, e.x_root, e.y_root)

    def send_to_chat(self, e=None):
        "send to chat."
        if self.irc_twitch_client:
            message = self.entry_send_message.get()
            self.irc_twitch_client.send_private_message_to_IRC(message)
            self.entry_send_message.delete(0, END)

    def save_preferences(self):
        "Save preferences drop down."
        filename = tkinter.filedialog.asksaveasfilename(
            initialdir=os.getcwd(),
            initialfile="data.json",
            title="Save Preferences File",
            filetypes=SETTINGS_FILE_TYPES)
        if filename:
            self.settings.save(FOREIGN_SEPARATORS.sub("/", filename))

    def load_preferences(self):
        "load preferences drop down."
        filename = tkinter.filedialog.askopenfilename(
            initialdir=os.getcwd(),
            initialfile="data.json",
            title="Load Preferences File",
            filetypes=SETTINGS_FILE_TYPES)
        if not filename:
            return
        # The options window would still show the previous settings.
        if self.options_menu:
            self.options_menu.on_close_options()
        if self.settings.load(FOREIGN_SEPARATORS.sub("/", filename)):
            self.settings.save()
            self.show_information()
            self.update_connect_button()

    def show_about_dialogue(self):
        "shows about dialogue."
        private = self.settings.privatedata
        messagebox.showinfo(
            "Information",
            f"Version : {private.get('version_number')}\n\n"
            f"Build Date : {private.get('build_date')}\n\n"
            "Created by : XcomReborn\n\n"
            "Special thanks : AveatorReborn")

    # Options

    def _open_options(self, kind):
        if self.options_menu:
            self.options_menu.on_close_options()
        self.options_menu = GUIOptionsWindow(self, kind)

    def create_general_options_menu(self):
        "creates general option menu."
        self._open_options("general")

    def create_twitch_options_menu(self):
        "creates twitch option menu."
        self._open_options("twitch")

    def create_overlay_options_menu(self):
        "creates overlay option menu."
        self._open_options("overlay")

    # Editing the information

    def disable_everything(self):
        "disable all other widgets while something is edited."
        self.button_steam_name.config(state=DISABLED)
        self.button_steam64id_number.config(state=DISABLED)
        self.button_coh_browse.config(state=DISABLED)
        self.button_connect.config(state=DISABLED)

        self.entry_steam64id_number.config(state=DISABLED)
        self.entry_relic_coh_path.config(state=DISABLED)

    def enable_buttons(self):
        "enable buttons."
        self.button_steam_name.config(state=NORMAL)
        self.button_steam64id_number.config(state=NORMAL)
        self.button_coh_browse.config(state=NORMAL)
        self.update_connect_button()

    def update_connect_button(self):
        "The connect button is only enabled if the twitch bot is."
        enabled = bool(self.settings.data.get('enable_twitch_bot'))
        self.button_connect.config(state=NORMAL if enabled else DISABLED)

    def edit_steam_number(self):
        "Starts editing the steam number, or saves it."
        if self.entry_steam64id_number.cget('state') == DISABLED:
            self.disable_everything()
            self.button_steam64id_number.config(state=NORMAL)
            self.entry_steam64id_number.config(state=NORMAL)
            return

        steam_number = self.entry_steam64id_number.get().strip()
        if not is_steam_number(steam_number):
            messagebox.showerror(
                "Invalid Steam Number", "Please enter your steam number\n"
                "It Should be an integer 17 characters long")
            return
        self.entry_steam64id_number.config(state=DISABLED)
        self.enable_buttons()
        self.settings.data['steamNumber'] = steam_number
        self.settings.save()

    def edit_steam_name(self):
        "Starts editing the steam name, or saves it."
        if self.entry_steam_name.cget('state') == DISABLED:
            self.disable_everything()
            self.entry_steam_name.config(state=NORMAL)
            self.button_steam_name.config(state=NORMAL)
            return

        self.entry_steam_name.config(state=DISABLED)
        self.enable_buttons()
        self.settings.data['steamAlias'] = self.entry_steam_name.get()
        self.settings.save()

    def locate_coh(self):
        "locate COH."
        self.disable_everything()
        filename = tkinter.filedialog.askopenfilename(
            initialdir="/",
            title="Select location of RelicCOH.exe file",
            filetypes=(("RelicCOH", "*.exe"), ("all files", "*.*")))
        if filename and os.path.isfile(filename):
            self.settings.data['cohPath'] = filename
            ucs_path = os.path.dirname(filename) + UCS_FILE
            if os.path.isfile(ucs_path):
                self.settings.data['cohUCSPath'] = ucs_path
            self.settings.save()
            self.show_information()
        self.enable_buttons()

    # Twitch

    def test_stats(self):
        "tests the stats output."
        if self.irc_twitch_client:
            self.irc_twitch_client.channelThread.add_test()

    def connect_irc(self):
        "Connects to twitch, or disconnects."
        if self.irc_twitch_client:
            self.irc_twitch_client.close()
            self._irc_closed(self.irc_twitch_client)
            return

        if not (
            is_steam_number(self.settings.data.get('steamNumber'))
            and is_twitch_name(self.settings.data.get('channel'))
        ):
            messagebox.showerror(
                "Invalid details",
                "Please check that your twitch username and "
                "Steam Number are valid.")
            return

        self.disable_everything()
        self.button_connect.config(text="Disconnect")
        if self.button_test:
            self.button_test.config(state=NORMAL)
        # The client runs on another thread, so its news goes via the queue.
        self.irc_twitch_client = IRC_Client(
            self.settings,
            console=self.ui,
            on_joined=lambda client: self.ui.call(self._irc_joined, client),
            on_closed=lambda client: self.ui.call(self._irc_closed, client))
        self.irc_twitch_client.start()
        # lets the memory monitor send messages
        if self.coh_memory_monitor:
            self.coh_memory_monitor.irc_client = self.irc_twitch_client

    def _irc_joined(self, client):
        if client is self.irc_twitch_client:
            self.enable_buttons()

    def _irc_closed(self, client):
        if client is not self.irc_twitch_client:
            return  # another connection was made since then
        self.irc_twitch_client = None
        if self.coh_memory_monitor:
            self.coh_memory_monitor.irc_client = None
        if self.button_test:
            self.button_test.config(state=DISABLED)
        self.enable_buttons()
        self.button_connect.config(text="Connect")

    # Starting and stopping

    def start_coh_monitor(self):
        "Starts to watch the game."
        self.coh_memory_monitor = MemoryMonitor(
            settings=self.settings,
            poll_interval=self.settings.get_int('filePollInterval'),
            console=self.ui)
        self.coh_memory_monitor.start()

    def http_server_start(self) -> bool:
        "Starts the HTTP server. Returns if it is running."
        if self.http_server:
            return True
        port = self.settings.get_int('http_server_port')
        try:
            self.http_server = OppBotHttpServer(port=port)
        except (OSError, OverflowError) as e:
            logging.error("Could not start the HTTP server: %s", e)
            self.ui.write(
                f"Could not start the HTTP server on port {port}, "
                "it may be in use by another program.")
            return False
        self.http_server.start()
        return True

    def http_server_stop(self):
        "Stops the HTTP server."
        if self.http_server:
            self.http_server.stop()
            self.http_server = None

    def on_closing(self):
        "Stops everything and closes the window."
        logging.info("In on_closing program (Closing)")
        if self.options_menu:
            self.options_menu.on_close_options()
        if self.irc_twitch_client:
            self.irc_twitch_client.close()
        if self.coh_memory_monitor:
            self.coh_memory_monitor.close()
        self.http_server_stop()
        # Threads that are still busy don't keep the program running.
        self.master.destroy()
