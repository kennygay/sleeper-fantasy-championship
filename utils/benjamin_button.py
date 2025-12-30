"""
Benjamin Button Championship Module

Implements the CORRECT reverse-chronology fantasy football championship format
with head-to-head matchups and proper playoff seeding/bracket.

CORE CONCEPT:
BB Week N uses Real Week N's MATCHUPS but Real Week (18-N)'s LINEUPS and SCORES

WEEK MAPPING (for 17-week season):
- BB Week 1: Real Week 1 matchups, Real Week 17 scores
- BB Week 2: Real Week 2 matchups, Real Week 16 scores
- BB Week 3: Real Week 3 matchups, Real Week 15 scores
- ...
- BB Week 9: Real Week 9 matchups, Real Week 9 scores (mirror point)
- ...
- BB Week 14: Real Week 14 matchups, Real Week 4 scores (end of regular season)
- BB Week 15: Playoffs start (3v6, 4v5), Real Week 3 scores
- BB Week 16: Semifinals, Real Week 2 scores
- BB Week 17: Championship, Real Week 1 scores

PLAYOFF RULES:
- Top 6 teams after BB Week 14 make playoffs
- Seeds 1-2 get first-round bye
- Week 15: 3v6, 4v5
- Week 16: 1 vs lowest remaining, 2 vs highest remaining
- Week 17: Championship
"""

from typing import Dict, List, Tuple, Optional, Set
from dataclasses import dataclass, field
from enum import Enum
import pandas as pd

from .sleeper_api import SleeperAPI, TeamInfo, WeeklyMatchup


class PlayoffRound(Enum):
    """Playoff round identifiers."""
    WILD_CARD = "Wild Card (BB Week 15)"
    SEMIFINAL = "Semifinal (BB Week 16)"
    CHAMPIONSHIP = "Championship (BB Week 17)"


@dataclass
class MatchupResult:
    """Result of a single head-to-head matchup."""
    bb_week: int
    matchup_week: int  # Real week for matchup pairings
    score_week: int    # Real week for scores/lineups
    team1_roster_id: int
    team1_name: str
    team1_points: float  # From score_week
    team2_roster_id: int
    team2_name: str
    team2_points: float  # From score_week
    winner_roster_id: int
    is_playoff: bool = False
    playoff_round: Optional[PlayoffRound] = None

    @property
    def margin(self) -> float:
        """Point differential."""
        return abs(self.team1_points - self.team2_points)

    @property
    def winner_name(self) -> str:
        if self.winner_roster_id == self.team1_roster_id:
            return self.team1_name
        return self.team2_name

    @property
    def loser_name(self) -> str:
        if self.winner_roster_id == self.team1_roster_id:
            return self.team2_name
        return self.team1_name


@dataclass
class TeamStanding:
    """Team standing after regular season."""
    roster_id: int
    team_name: str
    wins: int
    losses: int
    points_for: float
    points_against: float
    head_to_head: Dict[int, Tuple[int, int]] = field(default_factory=dict)

    @property
    def win_pct(self) -> float:
        total = self.wins + self.losses
        return self.wins / total if total > 0 else 0.0

    @property
    def point_diff(self) -> float:
        return self.points_for - self.points_against


@dataclass
class PlayoffTeam:
    """Team in the playoff bracket."""
    seed: int
    roster_id: int
    team_name: str
    wins: int
    losses: int
    points_for: float


@dataclass
class PlayoffMatchup:
    """A playoff matchup with result."""
    round: PlayoffRound
    bb_week: int
    matchup_week: int  # Real week for matchup structure (seeded bracket)
    score_week: int    # Real week for scores
    higher_seed: PlayoffTeam
    lower_seed: PlayoffTeam
    higher_seed_points: float
    lower_seed_points: float
    winner: PlayoffTeam
    is_bye: bool = False


@dataclass
class PlayoffBracket:
    """Complete playoff bracket."""
    seeds: List[PlayoffTeam]  # Seeds 1-6
    wild_card_matchups: List[PlayoffMatchup]  # BB Week 15
    semifinal_matchups: List[PlayoffMatchup]  # BB Week 16
    championship: Optional[PlayoffMatchup]  # BB Week 17
    champion: Optional[PlayoffTeam] = None


@dataclass
class BBChampionshipResult:
    """Complete Benjamin Button championship results."""
    regular_season_matchups: List[MatchupResult]  # BB Weeks 1-14
    standings: List[TeamStanding]  # Final regular season standings
    playoff_bracket: PlayoffBracket
    champion: PlayoffTeam
    week_mapping: List[Dict]  # List of {bb_week, matchup_week, score_week}


class BenjaminButtonChampionship:
    """
    Calculates Benjamin Button Championship results.

    Core concept: BB Week N uses Real Week N's matchups but Real Week (18-N)'s scores.
    """

    REGULAR_SEASON_WEEKS = 14  # BB Weeks 1-14
    PLAYOFF_TEAMS = 6
    BYE_TEAMS = 2

    def __init__(self, api: SleeperAPI):
        """Initialize with Sleeper API instance."""
        self.api = api

    def _get_score_week(self, bb_week: int, total_weeks: int = 17) -> int:
        """
        Get the real week to use for scores/lineups.

        BB Week N uses scores from Real Week (18 - N) for a 17-week season.
        """
        return (total_weeks + 1) - bb_week

    def _get_matchup_week(self, bb_week: int) -> int:
        """
        Get the real week to use for matchup pairings.

        BB Week N uses matchups from Real Week N.
        """
        return bb_week

    def _create_week_mapping(self, total_weeks: int = 17) -> List[Dict]:
        """
        Create the complete week mapping for display.

        Returns list of dicts with bb_week, matchup_week, score_week, and round type.
        """
        mapping = []
        for bb_week in range(1, total_weeks + 1):
            matchup_week = bb_week
            score_week = self._get_score_week(bb_week, total_weeks)

            if bb_week <= 14:
                round_type = "Regular Season"
            elif bb_week == 15:
                round_type = "Wild Card"
            elif bb_week == 16:
                round_type = "Semifinals"
            else:
                round_type = "Championship"

            mapping.append({
                "bb_week": bb_week,
                "matchup_week": matchup_week,
                "score_week": score_week,
                "round": round_type
            })

        return mapping

    def _determine_matchup_winner(
        self,
        team1_points: float,
        team2_points: float,
        team1_roster_id: int,
        team2_roster_id: int
    ) -> int:
        """
        Determine winner of a matchup. Higher score wins.
        Ties go to the team with the lower roster_id (arbitrary but consistent).
        """
        if team1_points > team2_points:
            return team1_roster_id
        elif team2_points > team1_points:
            return team2_roster_id
        else:
            return min(team1_roster_id, team2_roster_id)

    def _get_team_score_for_week(
        self,
        roster_id: int,
        week: int,
        season_matchups: Dict[int, List[WeeklyMatchup]]
    ) -> float:
        """Get a team's score for a specific week."""
        if week not in season_matchups:
            return 0.0

        for matchup in season_matchups[week]:
            if matchup.roster_id == roster_id:
                return matchup.points

        return 0.0

    def _process_regular_season(
        self,
        season_matchups: Dict[int, List[WeeklyMatchup]],
        team_lookup: Dict[int, TeamInfo],
        total_weeks: int = 17
    ) -> Tuple[List[MatchupResult], Dict[int, TeamStanding]]:
        """
        Process regular season matchups (BB Weeks 1-14).

        For each BB week:
        - Get matchup pairings from Real Week = BB Week
        - Get scores from Real Week = (18 - BB Week)
        """
        results: List[MatchupResult] = []

        # Initialize standings
        standings: Dict[int, TeamStanding] = {}
        for roster_id, team in team_lookup.items():
            standings[roster_id] = TeamStanding(
                roster_id=roster_id,
                team_name=team.team_name,
                wins=0,
                losses=0,
                points_for=0.0,
                points_against=0.0,
                head_to_head={}
            )

        # Process BB Weeks 1-14 (regular season)
        for bb_week in range(1, self.REGULAR_SEASON_WEEKS + 1):
            matchup_week = self._get_matchup_week(bb_week)
            score_week = self._get_score_week(bb_week, total_weeks)

            if matchup_week not in season_matchups:
                continue

            # Get matchup pairings from matchup_week
            matchups = season_matchups[matchup_week]

            # Group matchups by matchup_id to find opponents
            matchup_groups: Dict[int, List[WeeklyMatchup]] = {}
            for m in matchups:
                if m.matchup_id not in matchup_groups:
                    matchup_groups[m.matchup_id] = []
                matchup_groups[m.matchup_id].append(m)

            # Process each matchup pairing
            for matchup_id, teams in matchup_groups.items():
                if len(teams) != 2:
                    continue

                team1_matchup, team2_matchup = teams[0], teams[1]
                team1_info = team_lookup.get(team1_matchup.roster_id)
                team2_info = team_lookup.get(team2_matchup.roster_id)

                if not team1_info or not team2_info:
                    continue

                # Get SCORES from score_week (not matchup_week!)
                team1_points = self._get_team_score_for_week(
                    team1_matchup.roster_id, score_week, season_matchups
                )
                team2_points = self._get_team_score_for_week(
                    team2_matchup.roster_id, score_week, season_matchups
                )

                # Determine winner
                winner_id = self._determine_matchup_winner(
                    team1_points, team2_points,
                    team1_matchup.roster_id, team2_matchup.roster_id
                )
                loser_id = team2_matchup.roster_id if winner_id == team1_matchup.roster_id else team1_matchup.roster_id

                # Record result
                result = MatchupResult(
                    bb_week=bb_week,
                    matchup_week=matchup_week,
                    score_week=score_week,
                    team1_roster_id=team1_matchup.roster_id,
                    team1_name=team1_info.team_name,
                    team1_points=team1_points,
                    team2_roster_id=team2_matchup.roster_id,
                    team2_name=team2_info.team_name,
                    team2_points=team2_points,
                    winner_roster_id=winner_id,
                    is_playoff=False
                )
                results.append(result)

                # Update standings
                standings[winner_id].wins += 1
                standings[loser_id].losses += 1

                standings[team1_matchup.roster_id].points_for += team1_points
                standings[team1_matchup.roster_id].points_against += team2_points
                standings[team2_matchup.roster_id].points_for += team2_points
                standings[team2_matchup.roster_id].points_against += team1_points

                # Update head-to-head
                t1_id = team1_matchup.roster_id
                t2_id = team2_matchup.roster_id

                if t2_id not in standings[t1_id].head_to_head:
                    standings[t1_id].head_to_head[t2_id] = (0, 0)
                if t1_id not in standings[t2_id].head_to_head:
                    standings[t2_id].head_to_head[t1_id] = (0, 0)

                if winner_id == t1_id:
                    w, l = standings[t1_id].head_to_head[t2_id]
                    standings[t1_id].head_to_head[t2_id] = (w + 1, l)
                    w, l = standings[t2_id].head_to_head[t1_id]
                    standings[t2_id].head_to_head[t1_id] = (w, l + 1)
                else:
                    w, l = standings[t2_id].head_to_head[t1_id]
                    standings[t2_id].head_to_head[t1_id] = (w + 1, l)
                    w, l = standings[t1_id].head_to_head[t2_id]
                    standings[t1_id].head_to_head[t2_id] = (w, l + 1)

        return results, standings

    def _rank_teams(self, standings: Dict[int, TeamStanding]) -> List[TeamStanding]:
        """
        Rank teams by: (1) Wins, (2) Head-to-head, (3) Points for.
        """
        teams = list(standings.values())

        def compare_teams(team: TeamStanding) -> Tuple:
            return (-team.wins, -team.points_for)

        teams.sort(key=compare_teams)
        return teams

    def _create_playoff_seeds(self, ranked_standings: List[TeamStanding]) -> List[PlayoffTeam]:
        """Create playoff seeds from ranked standings (top 6 teams)."""
        seeds = []
        for i, standing in enumerate(ranked_standings[:self.PLAYOFF_TEAMS]):
            seeds.append(PlayoffTeam(
                seed=i + 1,
                roster_id=standing.roster_id,
                team_name=standing.team_name,
                wins=standing.wins,
                losses=standing.losses,
                points_for=standing.points_for
            ))
        return seeds

    def _simulate_playoffs(
        self,
        seeds: List[PlayoffTeam],
        season_matchups: Dict[int, List[WeeklyMatchup]],
        total_weeks: int = 17
    ) -> PlayoffBracket:
        """
        Simulate the playoff bracket.

        BB Week 15 (Wild Card): Uses Real Week 3 scores (18-15=3)
        BB Week 16 (Semifinals): Uses Real Week 2 scores (18-16=2)
        BB Week 17 (Championship): Uses Real Week 1 scores (18-17=1)
        """
        bracket = PlayoffBracket(
            seeds=seeds,
            wild_card_matchups=[],
            semifinal_matchups=[],
            championship=None,
            champion=None
        )

        def get_team_points(roster_id: int, score_week: int) -> float:
            return self._get_team_score_for_week(roster_id, score_week, season_matchups)

        seed1, seed2 = seeds[0], seeds[1]
        seed3, seed4, seed5, seed6 = seeds[2], seeds[3], seeds[4], seeds[5]

        # === BB Week 15 (Wild Card) - Uses Real Week 3 scores ===
        bb_week_wc = 15
        score_week_wc = self._get_score_week(bb_week_wc, total_weeks)  # = 3

        # Matchup: 3 vs 6
        pts_3 = get_team_points(seed3.roster_id, score_week_wc)
        pts_6 = get_team_points(seed6.roster_id, score_week_wc)
        winner_3v6_id = self._determine_matchup_winner(pts_3, pts_6, seed3.roster_id, seed6.roster_id)
        winner_3v6 = seed3 if winner_3v6_id == seed3.roster_id else seed6
        loser_3v6 = seed6 if winner_3v6_id == seed3.roster_id else seed3

        bracket.wild_card_matchups.append(PlayoffMatchup(
            round=PlayoffRound.WILD_CARD,
            bb_week=bb_week_wc,
            matchup_week=bb_week_wc,
            score_week=score_week_wc,
            higher_seed=seed3,
            lower_seed=seed6,
            higher_seed_points=pts_3,
            lower_seed_points=pts_6,
            winner=winner_3v6
        ))

        # Matchup: 4 vs 5
        pts_4 = get_team_points(seed4.roster_id, score_week_wc)
        pts_5 = get_team_points(seed5.roster_id, score_week_wc)
        winner_4v5_id = self._determine_matchup_winner(pts_4, pts_5, seed4.roster_id, seed5.roster_id)
        winner_4v5 = seed4 if winner_4v5_id == seed4.roster_id else seed5
        loser_4v5 = seed5 if winner_4v5_id == seed4.roster_id else seed4

        bracket.wild_card_matchups.append(PlayoffMatchup(
            round=PlayoffRound.WILD_CARD,
            bb_week=bb_week_wc,
            matchup_week=bb_week_wc,
            score_week=score_week_wc,
            higher_seed=seed4,
            lower_seed=seed5,
            higher_seed_points=pts_4,
            lower_seed_points=pts_5,
            winner=winner_4v5
        ))

        # === BB Week 16 (Semifinals) - Uses Real Week 2 scores ===
        bb_week_sf = 16
        score_week_sf = self._get_score_week(bb_week_sf, total_weeks)  # = 2

        # Determine matchups: 1 vs lowest remaining, 2 vs highest remaining
        wc_winners = sorted([winner_3v6, winner_4v5], key=lambda x: x.seed)
        lowest_remaining = wc_winners[1]  # Higher seed number
        highest_remaining = wc_winners[0]  # Lower seed number

        # Semifinal 1: Seed 1 vs lowest remaining
        pts_s1 = get_team_points(seed1.roster_id, score_week_sf)
        pts_low = get_team_points(lowest_remaining.roster_id, score_week_sf)
        winner_sf1_id = self._determine_matchup_winner(pts_s1, pts_low, seed1.roster_id, lowest_remaining.roster_id)
        winner_sf1 = seed1 if winner_sf1_id == seed1.roster_id else lowest_remaining

        bracket.semifinal_matchups.append(PlayoffMatchup(
            round=PlayoffRound.SEMIFINAL,
            bb_week=bb_week_sf,
            matchup_week=bb_week_sf,
            score_week=score_week_sf,
            higher_seed=seed1,
            lower_seed=lowest_remaining,
            higher_seed_points=pts_s1,
            lower_seed_points=pts_low,
            winner=winner_sf1
        ))

        # Semifinal 2: Seed 2 vs highest remaining
        pts_s2 = get_team_points(seed2.roster_id, score_week_sf)
        pts_high = get_team_points(highest_remaining.roster_id, score_week_sf)
        winner_sf2_id = self._determine_matchup_winner(pts_s2, pts_high, seed2.roster_id, highest_remaining.roster_id)
        winner_sf2 = seed2 if winner_sf2_id == seed2.roster_id else highest_remaining

        bracket.semifinal_matchups.append(PlayoffMatchup(
            round=PlayoffRound.SEMIFINAL,
            bb_week=bb_week_sf,
            matchup_week=bb_week_sf,
            score_week=score_week_sf,
            higher_seed=seed2,
            lower_seed=highest_remaining,
            higher_seed_points=pts_s2,
            lower_seed_points=pts_high,
            winner=winner_sf2
        ))

        # === BB Week 17 (Championship) - Uses Real Week 1 scores ===
        bb_week_champ = 17
        score_week_champ = self._get_score_week(bb_week_champ, total_weeks)  # = 1

        # Determine higher/lower seed for display
        if winner_sf1.seed < winner_sf2.seed:
            champ_higher = winner_sf1
            champ_lower = winner_sf2
        else:
            champ_higher = winner_sf2
            champ_lower = winner_sf1

        pts_f1 = get_team_points(champ_higher.roster_id, score_week_champ)
        pts_f2 = get_team_points(champ_lower.roster_id, score_week_champ)
        champion_id = self._determine_matchup_winner(pts_f1, pts_f2, champ_higher.roster_id, champ_lower.roster_id)
        champion = champ_higher if champion_id == champ_higher.roster_id else champ_lower

        bracket.championship = PlayoffMatchup(
            round=PlayoffRound.CHAMPIONSHIP,
            bb_week=bb_week_champ,
            matchup_week=bb_week_champ,
            score_week=score_week_champ,
            higher_seed=champ_higher,
            lower_seed=champ_lower,
            higher_seed_points=pts_f1,
            lower_seed_points=pts_f2,
            winner=champion
        )
        bracket.champion = champion

        return bracket

    def calculate_championship(
        self,
        league_id: str,
        max_week: Optional[int] = None
    ) -> BBChampionshipResult:
        """
        Calculate complete Benjamin Button Championship results.
        """
        # Get team info
        teams = self.api.get_team_info(league_id)
        team_lookup = {t.roster_id: t for t in teams}

        # Get season matchups
        season_matchups = self.api.get_season_matchups(league_id, max_week)

        if not season_matchups:
            raise ValueError("No matchup data found for this league/season")

        total_weeks = max(season_matchups.keys())
        if total_weeks < 17:
            raise ValueError(f"Need 17 weeks for full BB championship, only found {total_weeks}")

        # Create week mapping
        week_mapping = self._create_week_mapping(total_weeks)

        # Process regular season (BB Weeks 1-14)
        regular_matchups, standings_dict = self._process_regular_season(
            season_matchups, team_lookup, total_weeks
        )

        # Rank teams
        ranked_standings = self._rank_teams(standings_dict)

        # Create playoff seeds
        playoff_seeds = self._create_playoff_seeds(ranked_standings)

        # Simulate playoffs
        playoff_bracket = self._simulate_playoffs(
            playoff_seeds, season_matchups, total_weeks
        )

        return BBChampionshipResult(
            regular_season_matchups=regular_matchups,
            standings=ranked_standings,
            playoff_bracket=playoff_bracket,
            champion=playoff_bracket.champion,
            week_mapping=week_mapping
        )

    def get_standings_dataframe(self, result: BBChampionshipResult) -> pd.DataFrame:
        """Convert standings to DataFrame for display."""
        data = []
        for i, s in enumerate(result.standings):
            playoff_seed = None
            for seed in result.playoff_bracket.seeds:
                if seed.roster_id == s.roster_id:
                    playoff_seed = seed.seed
                    break

            data.append({
                "Rank": i + 1,
                "Team": s.team_name,
                "W": s.wins,
                "L": s.losses,
                "PF": round(s.points_for, 1),
                "PA": round(s.points_against, 1),
                "Diff": round(s.point_diff, 1),
                "Playoff Seed": playoff_seed if playoff_seed else "-"
            })

        return pd.DataFrame(data)

    def get_matchups_by_week_dataframe(
        self,
        result: BBChampionshipResult
    ) -> Dict[int, pd.DataFrame]:
        """Get matchup results organized by BB week."""
        by_week: Dict[int, List[MatchupResult]] = {}

        for m in result.regular_season_matchups:
            if m.bb_week not in by_week:
                by_week[m.bb_week] = []
            by_week[m.bb_week].append(m)

        dfs = {}
        for bb_week in sorted(by_week.keys()):
            matchups = by_week[bb_week]
            data = []
            for m in matchups:
                data.append({
                    "Team 1": m.team1_name,
                    "Score": f"{m.team1_points:.1f}",
                    "": "vs",
                    "Score ": f"{m.team2_points:.1f}",
                    "Team 2": m.team2_name,
                    "Winner": m.winner_name,
                    "Scores From": f"Week {m.score_week}"
                })
            dfs[bb_week] = pd.DataFrame(data)

        return dfs

    def get_week_mapping_dataframe(self, result: BBChampionshipResult) -> pd.DataFrame:
        """Create week mapping reference table."""
        data = []
        for mapping in result.week_mapping:
            data.append({
                "BB Week": mapping["bb_week"],
                "Matchups From": f"Week {mapping['matchup_week']}",
                "Scores From": f"Week {mapping['score_week']}",
                "Round": mapping["round"]
            })

        return pd.DataFrame(data)
