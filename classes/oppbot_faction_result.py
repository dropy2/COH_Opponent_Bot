"The results of one player for one leaderboard."

# What the names of the leaderboards end with, and the faction it stands for.
SHORT_NAMES = {
    "American": "US",
    "Wehrmacht": "WM",
    "British": "CW",
    "Panzer": "PE",
}


class FactionResult:
    "Contains Stat data for each COH1 game type and faction."

    def __init__(
        self, faction=None, matchType=None, name="", leaderboard_id=None,
        wins=0, losses=0, streak=0, disputes=0, drops=0, rank=-1,
        rankLevel=-1, lastMatch=None
    ):
        self.faction = faction
        self.matchType = matchType
        self.name = name
        self.nameShort = None
        self.id = leaderboard_id
        self.wins = wins or 0
        self.losses = losses or 0
        self.streak = streak
        self.disputes = disputes
        self.drops = drops
        self.rank = rank
        self.rankLevel = rankLevel
        self.lastMatch = lastMatch

        for text, short_name in SHORT_NAMES.items():
            if text in self.name:
                self.nameShort = short_name

        if self.losses:
            self.winLossRatio = round(int(self.wins) / int(self.losses), 2)
        elif self.wins:
            self.winLossRatio = "Undefeated"
        else:
            self.winLossRatio = 1

    def __str__(self):
        output = f"Name : {self.name}\n"
        output += f"Faction : {self.faction}\n"
        output += f"matchType : {self.matchType}\n"
        output += f"Short Name : {self.nameShort}\n"
        output += f"Wins : {self.wins}\n"
        output += f"Losses : {self.losses}\n"
        output += f"Streak : {self.streak}\n"
        output += f"Disputes : {self.disputes}\n"
        output += f"Drops : {self.drops}\n"
        output += f"Rank : {self.rank}\n"
        output += f"Level : {self.rankLevel}\n"
        output += f"Last Time : {self.lastMatch}\n"
        output += f"winLossRatio : {self.winLossRatio}\n"
        return output
