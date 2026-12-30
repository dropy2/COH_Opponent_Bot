"One player in a game."

from classes.oppbot_faction import Faction
from classes.oppbot_player_stat import PlayerStat

FACTIONS = {
    "axis": Faction.WM,
    "allies": Faction.US,
    "allies_commonwealth": Faction.CW,
    "axis_panzer_elite": Faction.PE,
}

PLAYER_TYPES = {
    0: "human",
    1: "computer",
    2: "remote human",
    5: "empty slot",
}


class Player:
    "COH1 player, name and faction can be CPU, humans link to stats."

    def __init__(
        self,
        name=None,
        faction_name=None,
        team=None,
        player_type=None,
        faction: Faction = None,
        stats: PlayerStat = None
    ):
        self.name = name
        self.faction_name = faction_name
        self.faction = FACTIONS.get(faction_name, faction)
        self.team = team  # 0, 1
        self.player_type = player_type
        self.player_type_name = PLAYER_TYPES.get(player_type)
        self.is_human = player_type == 0
        self.is_computer = player_type == 1
        self.is_remote_human = player_type == 2
        self.is_empty_slot = player_type == 5
        # None for computers
        self.stats = stats

    def __str__(self):
        output = f"name : {self.name}\n"
        output += f"faction_name : {self.faction_name}\n"
        output += f"faction : {self.faction}\n"
        output += f"team : {self.team}\n"
        output += f"player_type : {self.player_type}\n"
        output += f"player_type_name : {self.player_type_name}\n"
        output += f"stats : {self.stats}\n"
        return output

    def __repr__(self):
        return str(self)
