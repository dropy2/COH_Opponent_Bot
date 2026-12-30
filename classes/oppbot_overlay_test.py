"Shows the overlay without a game."

from classes.oppbot_faction import Faction
from classes.oppbot_game_data import GameData
from classes.oppbot_match_type import MatchType
from classes.oppbot_player import Player

ALLIES = (Faction.US, Faction.CW, Faction.US, Faction.CW)
AXIS = (Faction.WM, Faction.PE, Faction.WM, Faction.PE)
# Matches that are found by the game itself, instead of set up by players.
AUTOMATCHES = (
    MatchType.ONES, MatchType.TWOS, MatchType.THREES, MatchType.FOURS)


class OverlayTest:
    "Fills the overlay with test players."

    def __init__(self, settings):
        self.settings = settings

    def show(self, match_type, number_of_players, stats):
        "Shows a match in which all players have the same stats."
        team_size = number_of_players // 2
        game_data = GameData(settings=self.settings)
        game_data.matchType = match_type
        game_data.automatch = match_type in AUTOMATCHES
        # Only live games use the format of their match type.
        game_data.live_game = match_type != MatchType.COMPSTOMP
        game_data.playerList = [
            Player(name=f"Test Player {number}", faction=faction, stats=stats)
            for first, factions in ((1, ALLIES), (5, AXIS))
            for number, faction in enumerate(factions[:team_size], first)]
        game_data.output_opponent_data()
