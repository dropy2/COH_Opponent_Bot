"The overlay and stats page options."

import os
import tkinter
import tkinter.filedialog
from tkinter import (
    DISABLED, E, END, N, NORMAL, S, W, IntVar, StringVar, messagebox, ttk
    )

from TkToolTip import ToolTip

from classes import oppbot_pages as pages
from classes.oppbot_gui_widgets import create_variable_buttons
from classes.oppbot_match_type import MatchType
from classes.oppbot_overlay_test import OverlayTest
from classes.oppbot_player import Player
from classes.oppbot_settings import IMAGE_VARIABLES, TEXT_VARIABLES
from classes.oppbot_stats_request import StatsRequest
from classes.oppbot_validation import is_steam_number

# The name in the settings, the label, the match type and the number of
# players for testing. Matches without a type of their own use the default.
FORMATS = (
    ("default", "Default / Replays", MatchType.COMPSTOMP, 8),
    ("1v1", "1v1", MatchType.ONES, 2),
    ("2v2", "2v2", MatchType.TWOS, 4),
    ("3v3", "3v3", MatchType.THREES, 6),
    ("4v4", "4v4", MatchType.FOURS, 8),
    ("custom", "Custom", MatchType.CUSTOM, 8),
)
LINE_BREAK = "<BR>"

# In the order of MatchType and Faction, after the choice for all of them.
MATCH_TYPE_CHOICES = [
    "All", "Custom", "1v1", "2v2", "3v3", "4v4", "Team 2v2", "Team 3v3",
    "Team 4v4", "Assault 2v2", "Assault Team 2v2", "Assault Team 3v3",
    "Panzerkrieg 2v2", "Panzerkrieg Team 2v2", "Panzerkrieg Team 3v3",
    "Compstomp", "Assault", "Panzerkrieg", "Stonewall"]
FACTION_CHOICES = ["All", "US", "Wehrmacht", "Commonwealth", "Panzer Elite"]


class OptionsOverlay:
    "Overlay options of the COH Opponent Bot."

    editing = False

    def __init__(self, main_window, options_window):
        self.main_window = main_window
        self.settings = main_window.settings
        self.save_later = options_window.save_later

        v = int(bool(self.settings.data.get('enable_overlay')))
        self.intvar_enable_overlay = IntVar(value=v)
        v = int(bool(self.settings.data.get('clearOverlayAfterGameOver')))
        self.intvar_clear_overlay_gameover = IntVar(value=v)
        # The text of each format, by its name in the settings.
        self.formats = {}

        self.frame = tkinter.LabelFrame(
            options_window.options_menu,
            text="Overlay Options",
            padx=5,
            pady=5)
        self.frame.grid()

        # Enable Overlay

        self.check_enable_overlay = tkinter.Checkbutton(
            self.frame,
            text="Enable Overlay",
            variable=self.intvar_enable_overlay,
            command=self.save_toggles)
        self.check_enable_overlay.grid(sticky=W)

        # TextVaribles

        self.frame_overlay_text = tkinter.LabelFrame(
            self.frame,
            text="Overlay Variables",
            padx=5,
            pady=5
            )
        self.frame_overlay_text.grid(sticky=N+W+E)

        create_variable_buttons(
            self.frame,
            self.frame_overlay_text,
            [(name, "gray62") for name in TEXT_VARIABLES]
            + [(name, "skyblue1") for name in IMAGE_VARIABLES],
            columns=8)

        self.check_clear_overlay_after_game = tkinter.Checkbutton(
            self.frame,
            text="Clear overlay after game over",
            variable=self.intvar_clear_overlay_gameover,
            command=self.save_toggles)
        self.check_clear_overlay_after_game.grid(sticky=W)

        # Overlay Preformats

        self.frame_overlay_pf = tkinter.LabelFrame(
                self.frame,
                text="Overlay Preformat Text",
                padx=5,
                pady=5)
        self.frame_overlay_pf.grid()

        self.label_left = tkinter.Label(self.frame_overlay_pf, text="Left - Your Team")
        self.label_left.grid(sticky=W, row=0, column=1)

        self.label_right = tkinter.Label(self.frame_overlay_pf, text="Right - Opponent Team")
        self.label_right.grid(sticky=W, row=0, column=2)

        for row, overlay_format in enumerate(FORMATS, 1):
            self._create_format_row(row, *overlay_format)

        # CSS File Location Frame

        self.frame_css_file_path = tkinter.LabelFrame(
            self.frame,
            text="CSS Format File",
            padx=5,
            pady=5)
        self.frame_css_file_path.grid(sticky=N+W+E)

        # CSS Label Custom

        self.label_css_custom = tkinter.Label(
            self.frame_css_file_path,
            text="Custom CSS Path"
        )
        self.label_css_custom.grid(row=0, column=0, sticky=W)

        # CSS Entry Custom

        self.entry_css_custom = tkinter.Entry(
            self.frame_css_file_path,
            width=49
        )
        self.entry_css_custom.grid(row=0, column=1)

        if(self.settings.data.get('css_style_custom')):
            self.entry_css_custom.insert(
                0,
                str(self.settings.data.get('css_style_custom')))

        self.entry_css_custom.config(state=DISABLED)

        # CSS Browse Button Custom

        self.button_css_custom_path = tkinter.Button(
            self.frame_css_file_path,
            text="Browse",
            command=lambda: self._browse_css(
                'css_style_custom', self.entry_css_custom))
        self.button_css_custom_path.config(width=10)
        self.button_css_custom_path.grid(row=0, column=2, sticky=W)

        # Stats Display PreFormat

        self.frame_stats_pf = tkinter.LabelFrame(
                self.frame,
                text="Stats Display Preformat Text",
                padx=5,
                pady=5)

        self.frame_stats_pf.grid(sticky=N+S+W+E)
        self.frame_stats_pf.grid_rowconfigure(0, weight=1)
        self.frame_stats_pf.grid_columnconfigure(0, weight=1)

        self.textbox_stats_pf = tkinter.Text(
            self.frame_stats_pf,
            height=10)
        self.textbox_stats_pf.grid(sticky="nsew", row=1, column=0, padx=2, pady=2)

        self.textbox_stats_pf.insert(
            END, self.settings.data.get("overlay_display_pf") or "")

        # create a Scrollbar and associate it with txt
        scrollbar = ttk.Scrollbar(self.frame_stats_pf, command=self.textbox_stats_pf.yview)
        scrollbar.grid(sticky='nsew', row=1, column=1)
        self.textbox_stats_pf['yscrollcommand'] = scrollbar.set

        # save button

        self.button_save = tkinter.Button(
            self.frame_stats_pf,
            text="Save",
            command=self.save_display
        )
        self.button_save.grid()

        # CSS File Location Stats Frame

        self.frame_css_file_path_display = tkinter.LabelFrame(
            self.frame,
            text="CSS Format File",
            padx=5,
            pady=5)
        self.frame_css_file_path_display.grid(sticky=N+W+E)


        # CSS Label Display

        self.label_css_display = tkinter.Label(
            self.frame_css_file_path_display,
            text="Stat Display CSS Path"
        )
        self.label_css_display.grid(row=3, column=0, sticky=W)

        # CSS Entry Display

        self.entry_css_display_file_path = tkinter.Entry(
            self.frame_css_file_path_display,
            width=49
        )
        self.entry_css_display_file_path.grid(row=3, column=1)

        if(self.settings.data.get('css_style_display')):
            self.entry_css_display_file_path.insert(
                0,
                str(self.settings.data.get('css_style_display')))

        self.entry_css_display_file_path.config(state=DISABLED)

        # CSS Browse Button Display

        self.button_css_display_path = tkinter.Button(
            self.frame_css_file_path_display,
            text="Browse",
            command=lambda: self._browse_css(
                'css_style_display', self.entry_css_display_file_path))
        self.button_css_display_path.config(width=10)
        self.button_css_display_path.grid(row=3, column=2, sticky=W)

        # Stat Request Frame
        self.frame_stat_request = tkinter.LabelFrame(
            self.frame,
            text="Stats Display Options"
        )
        self.frame_stat_request.grid(
            sticky=N+S+E+W,
            columnspan=3
        )
        self.frame_stat_request.grid_rowconfigure(0, weight=1)
        self.frame_stat_request.grid_columnconfigure(0, weight=1)

        # Label
        self.label_stat_request = tkinter.Label(
            self.frame_stat_request,
            text="Request Stat For : "
        )
        self.label_stat_request.grid(
            sticky=W,
            row=0,
            column=0)

        # Steam Number Entry
        self.entry_stat_request = tkinter.Entry(self.frame_stat_request, width=40)
        self.entry_stat_request.grid(
            sticky=W,
            row=0,
            column=1,
            padx=(5,5))

        steam_number = "Enter Your Steam Number Here (17 digits)"
        if self.settings.data.get('stat_request_number'):
            steam_number = self.settings.data.get('stat_request_number')
        self.entry_stat_request.insert(0, steam_number)

        self.entry_stat_request.config(state=DISABLED)


        # Steam Number Entry Edit Button

        self.button_stat_edit = tkinter.Button(
            self.frame_stat_request,
            text="Edit",
            command=self.edit_stat_request
        )
        self.button_stat_edit.grid(
            sticky=W,
            row=0,
            column=2
        )
        self.button_stat_edit.configure(width=10)


        # Display Stats Button

        self.button_display_stats = ttk.Button(
            self.frame_stat_request,
            text="Display Stats in Browser",
            style='Overlay.TButton',
            command=self.open_stats_browser)

        self.button_display_stats.config(width=20)
        self.button_display_stats.grid(
            sticky=W+E,
            row=3,
            column=3)

        # Connect Button Tool Tip

        self.tooltip_connect_button = ToolTip(
            self.button_display_stats,
            text="Show selected stats in your web-browser.",
            delay=1)

        # Clear Stats Button

        self.clear_overlay_button = tkinter.Button(
            self.frame_stat_request,
            text="Clear Stats",
            command=pages.clear_stats)

        self.clear_overlay_button.config(width=10)
        self.clear_overlay_button.grid(
            sticky=E+W,
            row=3,
            column=4)

        # Label
        self.label_match_type = tkinter.Label(
            self.frame_stat_request,
            text="Match Type : "
        )
        self.label_match_type.grid(
            sticky=W,
            row=1,
            column=0)

        self.combo_match_type = ttk.Combobox(
            self.frame_stat_request,
            state="readonly",
            values=MATCH_TYPE_CHOICES)
        self.combo_match_type.grid(
            sticky=N+S+E+W,
            row=1,
            column=1)
        # set current option
        self._select(self.combo_match_type, "display_match_type")

        self.combo_match_type.bind(
            "<<ComboboxSelected>>",
            self.combo_selection_changed)

        # Label
        self.label_faction = tkinter.Label(
            self.frame_stat_request,
            text="Faction : "
        )
        self.label_faction.grid(
            sticky=W,
            row=2,
            column=0)

        self.combo_factions = ttk.Combobox(
            self.frame_stat_request,
            state="readonly",
            values=FACTION_CHOICES)
        self.combo_factions.grid(
            sticky=N+S+E+W,
            row=2,
            column=1)
        # set current option
        self._select(self.combo_factions, "display_faction")

        self.combo_factions.bind(
            "<<ComboboxSelected>>",
            self.combo_selection_changed)

    def _create_format_row(self, row, name, label, match_type, players):
        "Creates the fields and buttons for the format of a match type."
        parent = self.frame_overlay_pf
        tkinter.Label(parent, text=label).grid(sticky=W, row=row, column=0)

        for column, side in enumerate(("left", "right"), 1):
            setting = f"overlay_{name}_{side}_pf"
            variable = StringVar(value=self.settings.data.get(setting) or "")
            variable.trace_add(
                "write",
                lambda *_, setting=setting: self._save_format(setting))
            self.formats[setting] = variable
            tkinter.Entry(
                parent,
                width=65,
                textvariable=variable).grid(sticky=W, row=row, column=column)

        tkinter.Button(
            parent,
            text="Mirror <=>",
            command=lambda: self.mirror_left_to_right(name)
            ).grid(sticky=E, row=row, column=3)
        tkinter.Button(
            parent,
            text="TEST",
            command=lambda: self.test_overlay(match_type, players)
            ).grid(sticky=E, row=row, column=4)

    def _save_format(self, setting):
        "Called for every change to a format."
        self.settings.data[setting] = self.formats[setting].get()
        self.save_later()

    def mirror_left_to_right(self, name):
        "Makes the format of the right side the reverse of the left side."
        text = self.formats[f"overlay_{name}_left_pf"].get().rstrip()
        # The line break has to stay at the end.
        line_break = ""
        if text.upper().endswith(LINE_BREAK):
            line_break = text[-len(LINE_BREAK):]
            text = text[:-len(LINE_BREAK)]
        mirrored = " ".join(reversed(text.split())) + line_break
        self.formats[f"overlay_{name}_right_pf"].set(mirrored)

    def _select(self, combo, setting):
        "Selects the current value, of which -1 is the first in the list."
        index = self.settings.get_int(setting) + 1
        if not 0 <= index < len(combo.cget('values')):
            index = 0
        combo.current(index)

    def combo_selection_changed(self, event=None):
        "Saves what the stats page has to show."
        self.settings.data['display_match_type'] = (
            self.combo_match_type.current() - 1)
        self.settings.data['display_faction'] = (
            self.combo_factions.current() - 1)
        self.settings.save()

    def edit_stat_request(self):
        "Starts editing whose stats to show, or saves it."
        if self.entry_stat_request.cget('state') == DISABLED:
            self.entry_stat_request.config(state=NORMAL)
            return
        steam_number = self.entry_stat_request.get().strip()
        if not is_steam_number(steam_number):
            messagebox.showerror(
                "Invalid Steam Number", "Please enter your steam number\n"
                "It Should be an integer 17 characters long")
            return
        self.entry_stat_request.config(state=DISABLED)
        self.settings.data['stat_request_number'] = steam_number
        self.settings.save()

    def _get_stats(self):
        """Gets the stats to show. Returns if the server allowed that, and
        the stats, which are None if there aren't any."""
        request = StatsRequest(self.settings)
        stats = request.return_stats(
            self.settings.data.get('stat_request_number')
            or self.settings.data.get('steamNumber'))
        denied, notices = request.server_notices()
        for notice in notices:
            self.main_window.ui.write(notice)
        return not denied, stats

    def open_stats_browser(self):
        "Creates the stats page and opens it."
        self.main_window.run_in_background(self._open_stats)

    def _open_stats(self):
        allowed, stats = self._get_stats()
        if not allowed:
            return
        if not stats:
            self.main_window.ui.write(
                "Unable to get data from the relic server.")
            return
        pages.write_stats(self.settings, Player(name=stats.alias, stats=stats))
        self.main_window.open_page(pages.STATS_PAGE)

    def test_overlay(self, match_type, players):
        "Shows the overlay with made up players."
        self.main_window.run_in_background(
            self._open_test, match_type, players)

    def _open_test(self, match_type, players):
        allowed, stats = self._get_stats()
        if allowed:
            OverlayTest(self.settings).show(match_type, players, stats)
        self.main_window.open_page(pages.OVERLAY_PAGE)

    def save_display(self):
        "save the display text"
        self.settings.data['overlay_display_pf'] = (
            self.textbox_stats_pf.get("1.0", "end-1c"))
        self.settings.save()

    def _browse_css(self, setting, entry):
        "Lets the user choose a style sheet."
        folder = os.getcwd()
        filename = tkinter.filedialog.askopenfilename(
            initialdir=folder,
            title="Select location of CSS file",
            filetypes=(("css file", "*.css"), ("all files", "*.*")))
        if not filename or not os.path.isfile(filename):
            return
        try:
            filename = os.path.relpath(filename, folder)
        except ValueError:
            # There is no relative path to another drive.
            filename = os.path.normpath(filename)
        self.settings.data[setting] = filename
        self.settings.save()
        entry.config(state=NORMAL)
        entry.delete(0, END)
        entry.insert(0, filename)
        entry.config(state=DISABLED)

    def save_toggles(self):
        "saves all toggles."
        self.settings.data.update({
            'clearOverlayAfterGameOver':
                bool(self.intvar_clear_overlay_gameover.get()),
            'enable_overlay': bool(self.intvar_enable_overlay.get()),
        })
        self.settings.save()
