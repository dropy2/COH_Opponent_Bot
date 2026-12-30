"The statistics of one player."

import logging

from classes.oppbot_faction_result import FactionResult
from classes.oppbot_leaderboard_data import LEADERBOARDS


class PlayerStat:
    "Human player stats."

    def __init__(self, statdata, steamNumber):
        # steamNumber is required in addition to statData to find the right
        # profile, because the data can contain other profiles as well.
        self.leaderboardData = {}
        self.totalWins = 0
        self.totalLosses = 0
        self.totalWLRatio = "-"
        self.steamNumber = str(steamNumber)
        self.profile_id = None
        self.alias = None
        self.country = None
        self.steamString = None
        self.steamProfileAddress = None
        self.cohstatsLink = None

        self._read_profile(statdata)
        self._read_leaderboards(statdata)

    def _read_profile(self, statdata):
        steam_string = f"/steam/{self.steamNumber}"
        for group in statdata.get('statGroups') or ():
            for member in group.get('members') or ():
                if member.get('name') == steam_string:
                    self.profile_id = member.get('profile_id')
                    self.alias = member.get('alias')
                    self.steamString = steam_string
                    self.country = member.get('country')
        if self.steamString:
            self.steamProfileAddress = (
                f"steamcommunity.com/profiles/{self.steamNumber}")
            self.cohstatsLink = f"cohstats.com/i?d={self.steamNumber}"

    def _read_leaderboards(self, statdata):
        for index, stat in enumerate(statdata.get('leaderboardStats') or ()):
            leaderboard = LEADERBOARDS.get(stat.get('leaderboard_id'))
            if not leaderboard:
                logging.info("Unknown leaderboard in %s", stat)
                continue
            result = FactionResult(
                faction=leaderboard.faction,
                matchType=leaderboard.match_type,
                name=leaderboard.name,
                leaderboard_id=stat.get('leaderboard_id'),
                wins=stat.get('wins'),
                losses=stat.get('losses'),
                streak=stat.get('streak'),
                disputes=stat.get('disputes'),
                drops=stat.get('drops'),
                rank=stat.get('rank'),
                rankLevel=stat.get('ranklevel'),
                lastMatch=stat.get('lastMatchDate'))
            self.leaderboardData[index] = result
            self.totalWins += int(result.wins)
            self.totalLosses += int(result.losses)

        if self.totalLosses:
            self.totalWLRatio = str(
                round(self.totalWins / self.totalLosses, 2))
        elif self.totalWins:
            self.totalWLRatio = "Undefeated"

    def result_for(self, match_type, faction) -> FactionResult | None:
        "Returns the results for one type of match and one faction."
        found = None
        for result in self.leaderboardData.values():
            if result.matchType is match_type and result.faction is faction:
                found = result
        return found

    def __str__(self):
        output = "".join(map(str, self.leaderboardData.values()))
        output += f"steamNumber : {self.steamNumber}\n"
        output += f"profile_id : {self.profile_id}\n"
        output += f"alias : {self.alias}\n"
        output += f"country : {self.country}\n"
        output += f"steamString : {self.steamString}\n"
        output += f"steamProfileAddress : {self.steamProfileAddress}\n"
        output += f"cohstatsLink : {self.cohstatsLink}\n"
        output += "Totals\n"
        output += f"Wins : {self.totalWins}\n"
        output += f"Losses : {self.totalLosses}\n"
        output += f"W/L Ratio : {self.totalWLRatio}\n"
        return output
