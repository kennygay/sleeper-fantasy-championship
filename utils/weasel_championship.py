"""
Weasel Championship Module

Implements the "0-point player" championship format where teams are ranked
by how many players scored 0 or fewer points while in their starting lineup.

The Weasel Championship celebrates the art of the bad start - finding those
sneaky weasels who slipped into your lineup and contributed nothing!

A "weasel" is defined as:
- A player who was STARTED (not benched)
- Who scored 0 or fewer fantasy points that week
"""

from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
import pandas as pd

from .sleeper_api import SleeperAPI, TeamInfo, WeeklyMatchup


@dataclass
class WeaselInstance:
    """A single weasel occurrence (0-point starter)."""
    week: int
    roster_id: int
    team_name: str
    player_id: str
    player_name: str
    position: str
    points: float


@dataclass
class WeeklyWeaselCount:
    """Weasel count for a team in a single week."""
    week: int
    roster_id: int
    team_name: str
    weasel_count: float  # Changed to float for Week 17 = 0.5 rule
    cumulative_weasels: float  # Changed to float
    weasel_players: List[WeaselInstance]


@dataclass
class WeaselStanding:
    """Final standing for a team in Weasel Championship."""
    rank: int
    roster_id: int
    team_name: str
    total_weasels: float  # Changed to float for Week 17 = 0.5 rule
    weekly_weasels: List[float]  # Weasels per week (float for 0.5 values)
    cumulative_progression: List[float]  # Running total per week (float)
    weasel_instances: List[WeaselInstance]  # All individual weasel occurrences


@dataclass
class WeaselStats:
    """Fun statistics about weasels in the league."""
    most_weasels_single_week_team: str
    most_weasels_single_week_count: float  # Changed to float
    most_weasels_single_week_week: int
    worst_week_league: int  # Week with most total weasels
    worst_week_league_count: float  # Changed to float
    most_weaseled_player: str  # Player with most 0-point starts
    most_weaseled_player_count: int
    total_weasels_league: float  # Changed to float
    average_weasels_per_team: float


class WeaselChampionship:
    """
    Calculates Weasel Championship results.

    This championship format tracks how many times each team started
    a player who scored 0 or fewer points. Most weasels wins!

    WEEK 17 RULE: Week 17 weasels count as 0.5 instead of 1.0
    because NFL teams often rest starters, making 0-point performances
    more common and less "shameful."
    """

    # Threshold for what counts as a weasel (points <= this value)
    WEASEL_THRESHOLD = 0.0

    # Week 17 weasels count as half (NFL teams rest starters)
    WEEK_17_MULTIPLIER = 0.5
    NORMAL_MULTIPLIER = 1.0
    WEEK_17 = 17

    def __init__(self, api: SleeperAPI):
        """
        Initialize the Weasel Championship calculator.

        Args:
            api: SleeperAPI instance for data fetching
        """
        self.api = api
        self._players_cache: Optional[Dict] = None

    def _get_players(self) -> Dict:
        """Get player database with caching."""
        if self._players_cache is None:
            self._players_cache = self.api.get_players()
        return self._players_cache

    def _get_weasel_multiplier(self, week: int) -> float:
        """
        Get the weasel multiplier for a given week.

        Week 17 weasels count as 0.5 because NFL teams rest starters.
        All other weeks count as 1.0.

        Args:
            week: The week number

        Returns:
            Multiplier (0.5 for Week 17, 1.0 otherwise)
        """
        return self.WEEK_17_MULTIPLIER if week == self.WEEK_17 else self.NORMAL_MULTIPLIER

    def _is_weasel(self, points: float) -> bool:
        """
        Determine if a player's score qualifies as a weasel.

        Args:
            points: The player's fantasy points

        Returns:
            True if the player is a weasel (scored <= threshold)
        """
        return points <= self.WEASEL_THRESHOLD

    def calculate_standings(
        self,
        league_id: str,
        max_week: Optional[int] = None
    ) -> Tuple[List[WeaselStanding], Dict, WeaselStats]:
        """
        Calculate Weasel Championship standings.

        Args:
            league_id: The Sleeper league ID
            max_week: Optional maximum week to include

        Returns:
            Tuple of:
                - List of WeaselStanding objects (sorted by rank, 1st = most weasels)
                - Metadata dict
                - WeaselStats with fun league statistics
        """
        # Get team info
        teams = self.api.get_team_info(league_id)
        team_lookup = {t.roster_id: t for t in teams}

        # Get player database for names
        players = self._get_players()

        # Get all season matchups
        season_matchups = self.api.get_season_matchups(league_id, max_week)

        if not season_matchups:
            raise ValueError("No matchup data found for this league/season")

        # Filter to only include weeks 1-17 (Week 18 is not part of regular fantasy season)
        MAX_REGULAR_WEEK = 17
        weeks = sorted([w for w in season_matchups.keys() if w <= MAX_REGULAR_WEEK])
        num_weeks = len(weeks)

        # Track weasels per team (now using floats for Week 17 = 0.5 rule)
        team_weasels: Dict[int, List[WeaselInstance]] = {}
        team_weekly_counts: Dict[int, Dict[int, float]] = {}

        # Track stats for fun (floats for fractional weasels)
        weekly_league_weasels: Dict[int, float] = {}
        player_weasel_counts: Dict[str, int] = {}

        for roster_id in team_lookup.keys():
            team_weasels[roster_id] = []
            team_weekly_counts[roster_id] = {}

        # Process each week
        for week in weeks:
            matchups = season_matchups[week]
            weekly_league_weasels[week] = 0.0

            # Get the multiplier for this week (0.5 for Week 17, 1.0 otherwise)
            weasel_multiplier = self._get_weasel_multiplier(week)

            for matchup in matchups:
                roster_id = matchup.roster_id
                team = team_lookup.get(roster_id)
                team_name = team.team_name if team else f"Team {roster_id}"

                week_weasel_count = 0.0
                starters = matchup.starters or []
                starters_points = matchup.starters_points or []
                players_points = matchup.players_points or {}

                # Check each starter
                for i, player_id in enumerate(starters):
                    if not player_id:
                        continue

                    # Get points - try starters_points first, then players_points
                    if i < len(starters_points):
                        points = starters_points[i] or 0
                    else:
                        points = players_points.get(player_id, 0) or 0

                    # Check if weasel
                    if self._is_weasel(points):
                        # Apply Week 17 multiplier (0.5 for Week 17, 1.0 otherwise)
                        week_weasel_count += weasel_multiplier
                        weekly_league_weasels[week] += weasel_multiplier

                        # Track player weasel counts (raw count, not multiplied)
                        if player_id not in player_weasel_counts:
                            player_weasel_counts[player_id] = 0
                        player_weasel_counts[player_id] += 1

                        # Get player info
                        player_name = self.api.get_player_name(player_id, players)
                        position = self.api.get_player_position(player_id, players)

                        weasel = WeaselInstance(
                            week=week,
                            roster_id=roster_id,
                            team_name=team_name,
                            player_id=player_id,
                            player_name=player_name,
                            position=position,
                            points=points
                        )
                        team_weasels[roster_id].append(weasel)

                team_weekly_counts[roster_id][week] = week_weasel_count

        # Build standings
        standings_data: List[WeaselStanding] = []

        for roster_id, weasel_list in team_weasels.items():
            team = team_lookup.get(roster_id)
            team_name = team.team_name if team else f"Team {roster_id}"

            # Get weekly counts in order
            weekly = [team_weekly_counts[roster_id].get(w, 0) for w in weeks]

            # Calculate cumulative
            cumulative = []
            running_total = 0
            for count in weekly:
                running_total += count
                cumulative.append(running_total)

            standings_data.append(WeaselStanding(
                rank=0,
                roster_id=roster_id,
                team_name=team_name,
                total_weasels=cumulative[-1] if cumulative else 0.0,  # Sum of multiplied weasels
                weekly_weasels=weekly,
                cumulative_progression=cumulative,
                weasel_instances=weasel_list
            ))

        # Sort by total weasels (descending - most weasels wins!)
        standings_data.sort(key=lambda x: x.total_weasels, reverse=True)
        for i, standing in enumerate(standings_data):
            standing.rank = i + 1

        # Calculate fun stats
        # Most weasels in a single week by a team
        most_single_week = 0
        most_single_week_team = ""
        most_single_week_week = 0

        for s in standings_data:
            for i, count in enumerate(s.weekly_weasels):
                if count > most_single_week:
                    most_single_week = count
                    most_single_week_team = s.team_name
                    most_single_week_week = weeks[i]

        # Worst week for the league
        worst_week = max(weekly_league_weasels.keys(), key=lambda k: weekly_league_weasels[k])
        worst_week_count = weekly_league_weasels[worst_week]

        # Most weaseled player
        most_weaseled_player_id = max(player_weasel_counts.keys(),
                                       key=lambda k: player_weasel_counts[k]) if player_weasel_counts else None
        most_weaseled_player_name = self.api.get_player_name(most_weaseled_player_id, players) if most_weaseled_player_id else "N/A"
        most_weaseled_player_count = player_weasel_counts.get(most_weaseled_player_id, 0) if most_weaseled_player_id else 0

        # Total league weasels
        total_weasels = sum(s.total_weasels for s in standings_data)
        avg_weasels = total_weasels / len(standings_data) if standings_data else 0

        stats = WeaselStats(
            most_weasels_single_week_team=most_single_week_team,
            most_weasels_single_week_count=most_single_week,
            most_weasels_single_week_week=most_single_week_week,
            worst_week_league=worst_week,
            worst_week_league_count=worst_week_count,
            most_weaseled_player=most_weaseled_player_name,
            most_weaseled_player_count=most_weaseled_player_count,
            total_weasels_league=total_weasels,
            average_weasels_per_team=round(avg_weasels, 1)
        )

        # Metadata
        metadata = {
            "num_weeks": num_weeks,
            "weeks_played": weeks,
            "league_id": league_id,
            "weasel_threshold": self.WEASEL_THRESHOLD
        }

        return standings_data, metadata, stats

    def get_standings_dataframe(
        self,
        standings: List[WeaselStanding],
        metadata: Dict
    ) -> pd.DataFrame:
        """
        Convert standings to a pandas DataFrame for display.

        Args:
            standings: List of WeaselStanding objects
            metadata: Metadata dict

        Returns:
            DataFrame with Rank, Team, Total Weasels, and per-week columns
        """
        weeks = metadata["weeks_played"]
        data = []

        for s in standings:
            row = {
                "Rank": s.rank,
                "Team": s.team_name,
                "Total Weasels": s.total_weasels
            }

            # Add weekly weasel columns
            for i, week in enumerate(weeks):
                row[f"Wk {week}"] = s.weekly_weasels[i]

            data.append(row)

        return pd.DataFrame(data)

    def get_progression_dataframe(
        self,
        standings: List[WeaselStanding],
        metadata: Dict,
        top_n: int = 6
    ) -> pd.DataFrame:
        """
        Get cumulative weasel progression for charting.

        Args:
            standings: List of WeaselStanding objects
            metadata: Metadata dict
            top_n: Number of top teams to include

        Returns:
            DataFrame with Week as rows, teams as columns
        """
        weeks = metadata["weeks_played"]
        top_teams = standings[:top_n]

        data = []
        for i, week in enumerate(weeks):
            row = {"Week": week}
            for team in top_teams:
                row[team.team_name] = team.cumulative_progression[i]
            data.append(row)

        return pd.DataFrame(data)

    def get_hall_of_shame_dataframe(
        self,
        standings: List[WeaselStanding]
    ) -> pd.DataFrame:
        """
        Get all weasel instances as a Hall of Shame table.

        Args:
            standings: List of WeaselStanding objects

        Returns:
            DataFrame with all 0-point performances
        """
        all_weasels = []
        for s in standings:
            all_weasels.extend(s.weasel_instances)

        # Sort by week, then team
        all_weasels.sort(key=lambda x: (x.week, x.team_name))

        data = []
        for w in all_weasels:
            data.append({
                "Week": w.week,
                "Team": w.team_name,
                "Player": w.player_name,
                "Position": w.position,
                "Points": w.points
            })

        return pd.DataFrame(data)

    def get_weekly_breakdown_dataframe(
        self,
        standings: List[WeaselStanding],
        metadata: Dict
    ) -> pd.DataFrame:
        """
        Get weekly weasel totals by team for a stacked bar chart.

        Args:
            standings: List of WeaselStanding objects
            metadata: Metadata dict

        Returns:
            DataFrame formatted for charting
        """
        weeks = metadata["weeks_played"]

        data = []
        for week_idx, week in enumerate(weeks):
            for s in standings:
                data.append({
                    "Week": f"Week {week}",
                    "Team": s.team_name,
                    "Weasels": s.weekly_weasels[week_idx]
                })

        return pd.DataFrame(data)

    def get_champion(self, standings: List[WeaselStanding]) -> WeaselStanding:
        """
        Get the Weasel Champion (team with most weasels).

        Args:
            standings: List of WeaselStanding objects

        Returns:
            The WeaselStanding object for the champion
        """
        for s in standings:
            if s.rank == 1:
                return s
        return standings[0] if standings else None

    def get_player_weasel_counts(
        self,
        standings: List[WeaselStanding]
    ) -> pd.DataFrame:
        """
        Get count of weasel appearances by player.

        Args:
            standings: List of WeaselStanding objects

        Returns:
            DataFrame with player weasel counts
        """
        player_counts: Dict[str, Dict] = {}

        for s in standings:
            for w in s.weasel_instances:
                key = f"{w.player_name}|{w.position}"
                if key not in player_counts:
                    player_counts[key] = {
                        "Player": w.player_name,
                        "Position": w.position,
                        "Count": 0,
                        "Teams": set()
                    }
                player_counts[key]["Count"] += 1
                player_counts[key]["Teams"].add(w.team_name)

        data = []
        for info in player_counts.values():
            data.append({
                "Player": info["Player"],
                "Position": info["Position"],
                "Weasel Count": info["Count"],
                "Teams Affected": ", ".join(info["Teams"])
            })

        df = pd.DataFrame(data)
        if not df.empty:
            df = df.sort_values("Weasel Count", ascending=False)

        return df
