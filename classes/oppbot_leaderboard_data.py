"The leaderboards that the stats server knows."

from typing import NamedTuple

from classes.oppbot_faction import Faction
from classes.oppbot_match_type import MatchType


class Leaderboard(NamedTuple):
    "What a leaderboard is about."

    name: str
    match_type: MatchType
    faction: Faction


# Leaderboards for arranged teams are shared by the two factions on a side.
# They are listed under the first of the two.
LEADERBOARDS = {
    0: Leaderboard("CustomAmerican", MatchType.CUSTOM, Faction.US),
    1: Leaderboard("CustomWehrmacht", MatchType.CUSTOM, Faction.WM),
    2: Leaderboard("CustomBritish", MatchType.CUSTOM, Faction.CW),
    3: Leaderboard("CustomPanzer", MatchType.CUSTOM, Faction.PE),
    4: Leaderboard("1v1American", MatchType.ONES, Faction.US),
    5: Leaderboard("1v1Wehrmacht", MatchType.ONES, Faction.WM),
    6: Leaderboard("1v1British", MatchType.ONES, Faction.CW),
    7: Leaderboard("1v1Panzer", MatchType.ONES, Faction.PE),
    8: Leaderboard("2v2American", MatchType.TWOS, Faction.US),
    9: Leaderboard("2v2Wehrmacht", MatchType.TWOS, Faction.WM),
    10: Leaderboard("2v2British", MatchType.TWOS, Faction.CW),
    11: Leaderboard("2v2Panzer", MatchType.TWOS, Faction.PE),
    12: Leaderboard("3v3American", MatchType.THREES, Faction.US),
    13: Leaderboard("3v3Wehrmacht", MatchType.THREES, Faction.WM),
    14: Leaderboard("3v3British", MatchType.THREES, Faction.CW),
    15: Leaderboard("3v3Panzer", MatchType.THREES, Faction.PE),
    16: Leaderboard("4v4American", MatchType.FOURS, Faction.US),
    17: Leaderboard("4v4Wehrmacht", MatchType.FOURS, Faction.WM),
    18: Leaderboard("4v4British", MatchType.FOURS, Faction.CW),
    19: Leaderboard("4v4Panzer", MatchType.FOURS, Faction.PE),
    20: Leaderboard("2v2TeamAllies", MatchType.TEAM_2V2, Faction.US),
    21: Leaderboard("2v2TeamAxis", MatchType.TEAM_2V2, Faction.WM),
    22: Leaderboard("3v3TeamAllies", MatchType.TEAM_3V3, Faction.US),
    23: Leaderboard("3v3TeamAxis", MatchType.TEAM_3V3, Faction.WM),
    24: Leaderboard("4v4TeamAllies", MatchType.TEAM_4V4, Faction.US),
    25: Leaderboard("4v4TeamAxis", MatchType.TEAM_4V4, Faction.WM),
    26: Leaderboard("2v2AssaultAmerican", MatchType.ASSAULT_2V2, Faction.US),
    27: Leaderboard("2v2AssaultWehrmacht", MatchType.ASSAULT_2V2, Faction.WM),
    28: Leaderboard("2v2AssaultBritish", MatchType.ASSAULT_2V2, Faction.CW),
    29: Leaderboard("2v2AssaultPanzer", MatchType.ASSAULT_2V2, Faction.PE),
    30: Leaderboard(
        "2v2AssaultTeamAllies", MatchType.ASSAULT_TEAM_2V2, Faction.US),
    31: Leaderboard(
        "2v2AssaultTeamAxis", MatchType.ASSAULT_TEAM_2V2, Faction.WM),
    32: Leaderboard(
        "3v3AssaultTeamAllies", MatchType.ASSAULT_TEAM_3V3, Faction.US),
    33: Leaderboard(
        "3v3AssaultTeamAxis", MatchType.ASSAULT_TEAM_3V3, Faction.WM),
    34: Leaderboard(
        "2v2PanzerkriegAmerican", MatchType.PANZERKRIEG_2v2, Faction.US),
    35: Leaderboard(
        "2v2PanzerkriegWehrmacht", MatchType.PANZERKRIEG_2v2, Faction.WM),
    36: Leaderboard(
        "2v2PanzerkriegBritish", MatchType.PANZERKRIEG_2v2, Faction.CW),
    37: Leaderboard(
        "2v2PanzerkriegPanzer", MatchType.PANZERKRIEG_2v2, Faction.PE),
    38: Leaderboard(
        "2v2PanzerkriegTeamAllies", MatchType.PANZERKRIEG_TEAM_2v2, Faction.US),
    39: Leaderboard(
        "2v2PanzerkriegTeamAxis", MatchType.PANZERKRIEG_TEAM_2v2, Faction.WM),
    40: Leaderboard(
        "3v3PanzerkriegTeamAllies", MatchType.PANZERKRIEG_TEAM_3v3, Faction.US),
    41: Leaderboard(
        "3v3PanzerkriegTeamAxis", MatchType.PANZERKRIEG_TEAM_3v3, Faction.WM),
    42: Leaderboard("CompStompAmerican", MatchType.COMPSTOMP, Faction.US),
    43: Leaderboard("CompStompWehrmacht", MatchType.COMPSTOMP, Faction.WM),
    44: Leaderboard("CompStompBritish", MatchType.COMPSTOMP, Faction.CW),
    45: Leaderboard("CompStompPanzer", MatchType.COMPSTOMP, Faction.PE),
    46: Leaderboard("AssaultAmerican", MatchType.ASSAULT, Faction.US),
    47: Leaderboard("AssaultWehrmacht", MatchType.ASSAULT, Faction.WM),
    48: Leaderboard("AssaultBritish", MatchType.ASSAULT, Faction.CW),
    49: Leaderboard("AssaultPanzer", MatchType.ASSAULT, Faction.PE),
    50: Leaderboard("PanzerKriegAmerican", MatchType.PANZERKRIEG, Faction.US),
    51: Leaderboard("PanzerKriegWehrmacht", MatchType.PANZERKRIEG, Faction.WM),
    52: Leaderboard("PanzerKriegBritish", MatchType.PANZERKRIEG, Faction.CW),
    53: Leaderboard("PanzerKriegPanzer", MatchType.PANZERKRIEG, Faction.PE),
    54: Leaderboard("StoneWallAmerican", MatchType.STONEWALL, Faction.US),
    55: Leaderboard("StoneWallWehrmacht", MatchType.STONEWALL, Faction.WM),
    56: Leaderboard("StoneWallBritish", MatchType.STONEWALL, Faction.CW),
    57: Leaderboard("StoneWallPanzer", MatchType.STONEWALL, Faction.PE),
}
