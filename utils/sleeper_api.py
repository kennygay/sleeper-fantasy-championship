"""
Sleeper API Wrapper Module

Handles all API interactions with the Sleeper Fantasy Football API.
API Documentation: https://docs.sleeper.com

Key endpoints used:
- /league/{league_id} - League info
- /league/{league_id}/rosters - Team rosters
- /league/{league_id}/users - League members
- /league/{league_id}/matchups/{week} - Weekly matchups with player scores
"""

from typing import Optional, Dict, List, Any, Tuple
import requests
from dataclasses import dataclass
import time


# Base URL for Sleeper API
BASE_URL = "https://api.sleeper.app/v1"

# Cache for player info (loaded once per session)
_player_cache: Optional[Dict[str, Any]] = None


@dataclass
class TeamInfo:
    """Represents a team/roster in a league."""
    roster_id: int
    owner_id: Optional[str]
    team_name: str
    display_name: str
    wins: int
    losses: int
    ties: int
    total_points: float


@dataclass
class WeeklyMatchup:
    """Represents a team's matchup data for a single week."""
    roster_id: int
    matchup_id: int
    points: float
    starters: List[str]  # Player IDs of starters
    players: List[str]  # All player IDs on roster
    starters_points: List[float]  # Points for each starter
    players_points: Dict[str, float]  # All player points {player_id: points}
    custom_points: Optional[float] = None


class SleeperAPIError(Exception):
    """Custom exception for Sleeper API errors."""
    pass


class SleeperAPI:
    """
    Wrapper for the Sleeper Fantasy Football API.

    Provides methods to fetch league, roster, user, and matchup data.
    Implements caching and rate limiting best practices.
    """

    def __init__(self, cache_ttl: int = 300):
        """
        Initialize the Sleeper API wrapper.

        Args:
            cache_ttl: Cache time-to-live in seconds (default 5 minutes)
        """
        self.cache_ttl = cache_ttl
        self._cache: Dict[str, Tuple[float, Any]] = {}
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "SleeperFantasySimulator/1.0"
        })

    def _get_cached(self, key: str) -> Optional[Any]:
        """Get a value from cache if not expired."""
        if key in self._cache:
            timestamp, value = self._cache[key]
            if time.time() - timestamp < self.cache_ttl:
                return value
        return None

    def _set_cached(self, key: str, value: Any) -> None:
        """Set a value in cache with current timestamp."""
        self._cache[key] = (time.time(), value)

    def _make_request(self, endpoint: str) -> Any:
        """
        Make a request to the Sleeper API.

        Args:
            endpoint: API endpoint path (without base URL)

        Returns:
            JSON response data

        Raises:
            SleeperAPIError: If the request fails
        """
        # Check cache first
        cached = self._get_cached(endpoint)
        if cached is not None:
            return cached

        url = f"{BASE_URL}{endpoint}"

        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()

            data = response.json()

            # Handle null responses (invalid IDs, etc.)
            if data is None:
                raise SleeperAPIError(f"No data found for endpoint: {endpoint}")

            # Cache the response
            self._set_cached(endpoint, data)

            return data

        except requests.exceptions.Timeout:
            raise SleeperAPIError("Request timed out. Please try again.")
        except requests.exceptions.HTTPError as e:
            raise SleeperAPIError(f"HTTP error: {e}")
        except requests.exceptions.RequestException as e:
            raise SleeperAPIError(f"Request failed: {e}")
        except ValueError:
            raise SleeperAPIError("Invalid JSON response from API")

    def get_nfl_state(self) -> Dict[str, Any]:
        """
        Get current NFL state (season, week, etc.)

        Returns:
            Dict with keys: season, week, season_type, etc.
        """
        return self._make_request("/state/nfl")

    def get_league_info(self, league_id: str) -> Dict[str, Any]:
        """
        Get league configuration and metadata.

        Args:
            league_id: The Sleeper league ID

        Returns:
            League info dict with keys: name, season, total_rosters,
            roster_positions, scoring_settings, settings, previous_league_id, etc.
        """
        return self._make_request(f"/league/{league_id}")

    def get_rosters(self, league_id: str) -> List[Dict[str, Any]]:
        """
        Get all rosters in a league.

        Args:
            league_id: The Sleeper league ID

        Returns:
            List of roster dicts with keys: roster_id, owner_id, players,
            starters, settings (wins/losses/ties/fpts), etc.
        """
        return self._make_request(f"/league/{league_id}/rosters")

    def get_users(self, league_id: str) -> List[Dict[str, Any]]:
        """
        Get all users in a league.

        Args:
            league_id: The Sleeper league ID

        Returns:
            List of user dicts with keys: user_id, display_name, avatar,
            metadata (team_name), etc.
        """
        return self._make_request(f"/league/{league_id}/users")

    def get_matchups(self, league_id: str, week: int) -> List[Dict[str, Any]]:
        """
        Get matchup data for a specific week.

        Args:
            league_id: The Sleeper league ID
            week: Week number (1-18 for regular season)

        Returns:
            List of matchup dicts with keys: roster_id, matchup_id, points,
            starters, players, starters_points, players_points, custom_points
        """
        return self._make_request(f"/league/{league_id}/matchups/{week}")

    def get_players(self) -> Dict[str, Any]:
        """
        Get NFL player database (cached globally).

        Returns:
            Dict of player_id -> player info with name, position, team, etc.

        Note: This is a large payload (~5MB). It's cached for the session.
        """
        global _player_cache

        if _player_cache is not None:
            return _player_cache

        # This endpoint returns all NFL players - large payload
        # Use a longer cache for this
        data = self._make_request("/players/nfl")
        _player_cache = data

        return data

    def get_all_league_years(self, league_id: str) -> List[Dict[str, str]]:
        """
        Get all years/seasons for a league by following the previous_league_id chain.

        Args:
            league_id: The Sleeper league ID (any year)

        Returns:
            List of dicts with keys: year (season), league_id
            Sorted from newest to oldest.
        """
        years = []
        current_id = league_id
        visited = set()  # Prevent infinite loops

        while current_id and current_id not in visited:
            visited.add(current_id)

            try:
                info = self.get_league_info(current_id)
                years.append({
                    "year": info.get("season", "Unknown"),
                    "league_id": current_id,
                    "name": info.get("name", "Unknown League")
                })
                current_id = info.get("previous_league_id")
            except SleeperAPIError:
                break

        return years

    def get_team_info(self, league_id: str) -> List[TeamInfo]:
        """
        Get consolidated team information with names and stats.

        Args:
            league_id: The Sleeper league ID

        Returns:
            List of TeamInfo objects with team names and standings
        """
        rosters = self.get_rosters(league_id)
        users = self.get_users(league_id)

        # Build user lookup by user_id
        user_lookup = {u["user_id"]: u for u in users}

        teams = []
        for roster in rosters:
            owner_id = roster.get("owner_id")
            user = user_lookup.get(owner_id, {}) if owner_id else {}

            # Get team name from user metadata or display name
            metadata = user.get("metadata", {}) or {}
            team_name = metadata.get("team_name", "")
            display_name = user.get("display_name", f"Team {roster['roster_id']}")

            # Use team_name if available, otherwise display_name
            final_team_name = team_name if team_name else display_name

            # Get standings from roster settings
            settings = roster.get("settings", {}) or {}

            teams.append(TeamInfo(
                roster_id=roster["roster_id"],
                owner_id=owner_id,
                team_name=final_team_name,
                display_name=display_name,
                wins=settings.get("wins", 0),
                losses=settings.get("losses", 0),
                ties=settings.get("ties", 0),
                total_points=settings.get("fpts", 0) + settings.get("fpts_decimal", 0) / 100
            ))

        return teams

    def get_weekly_matchups(self, league_id: str, week: int) -> List[WeeklyMatchup]:
        """
        Get parsed matchup data for a specific week.

        Args:
            league_id: The Sleeper league ID
            week: Week number

        Returns:
            List of WeeklyMatchup objects with player-level scoring data
        """
        raw_matchups = self.get_matchups(league_id, week)

        matchups = []
        for m in raw_matchups:
            matchups.append(WeeklyMatchup(
                roster_id=m.get("roster_id", 0),
                matchup_id=m.get("matchup_id", 0),
                points=m.get("points", 0) or 0,
                starters=m.get("starters", []) or [],
                players=m.get("players", []) or [],
                starters_points=m.get("starters_points", []) or [],
                players_points=m.get("players_points", {}) or {},
                custom_points=m.get("custom_points")
            ))

        return matchups

    def get_season_matchups(
        self,
        league_id: str,
        max_week: Optional[int] = None
    ) -> Dict[int, List[WeeklyMatchup]]:
        """
        Get all matchup data for an entire season.

        Args:
            league_id: The Sleeper league ID
            max_week: Maximum week to fetch (default: auto-detect from league)

        Returns:
            Dict of week number -> list of WeeklyMatchup objects
        """
        # Get league info to determine settings
        league_info = self.get_league_info(league_id)
        settings = league_info.get("settings", {}) or {}

        # Determine number of weeks
        # playoff_week_start indicates when playoffs begin
        playoff_start = settings.get("playoff_week_start", 15)

        # For regular season analysis, we typically want all weeks played
        # Check current NFL state to see how many weeks have been played
        nfl_state = self.get_nfl_state()
        current_week = nfl_state.get("week", 1)
        current_season = nfl_state.get("season", "")
        league_season = league_info.get("season", "")

        # If this is a past season, assume full season
        if league_season != current_season:
            # Past season - check for 17 or 18 week format
            num_weeks = settings.get("last_scored_leg", 17)
            if max_week:
                num_weeks = min(num_weeks, max_week)
        else:
            # Current season - use current week
            num_weeks = current_week
            if max_week:
                num_weeks = min(num_weeks, max_week)

        # Fetch all weeks
        season_data: Dict[int, List[WeeklyMatchup]] = {}

        for week in range(1, num_weeks + 1):
            try:
                matchups = self.get_weekly_matchups(league_id, week)
                # Only include if there's actual data
                if matchups and any(m.points > 0 or m.players_points for m in matchups):
                    season_data[week] = matchups
            except SleeperAPIError:
                # Week might not exist or have no data
                continue

        return season_data

    def get_player_name(self, player_id: str, players: Optional[Dict[str, Any]] = None) -> str:
        """
        Get a player's display name.

        Args:
            player_id: The Sleeper player ID
            players: Optional pre-loaded players dict (for efficiency)

        Returns:
            Player name string (e.g., "Patrick Mahomes" or "KC" for defense)
        """
        if players is None:
            players = self.get_players()

        player = players.get(player_id, {})

        if not player:
            return f"Unknown ({player_id})"

        # Handle defense/special teams
        if player.get("position") == "DEF":
            return player.get("first_name", player_id)  # Team abbreviation

        first = player.get("first_name", "")
        last = player.get("last_name", "")

        return f"{first} {last}".strip() or player_id

    def get_player_position(self, player_id: str, players: Optional[Dict[str, Any]] = None) -> str:
        """
        Get a player's position.

        Args:
            player_id: The Sleeper player ID
            players: Optional pre-loaded players dict

        Returns:
            Position string (e.g., "QB", "RB", "WR", "TE", "K", "DEF")
        """
        if players is None:
            players = self.get_players()

        player = players.get(player_id, {})
        return player.get("position", "UNK")

    def validate_league_id(self, league_id: str) -> Tuple[bool, str]:
        """
        Validate that a league ID is valid and accessible.

        Args:
            league_id: The Sleeper league ID to validate

        Returns:
            Tuple of (is_valid, message)
        """
        # Basic format check
        if not league_id or not league_id.strip():
            return False, "League ID cannot be empty"

        league_id = league_id.strip()

        # Should be numeric
        if not league_id.isdigit():
            return False, "League ID should be a numeric value"

        # Try to fetch league info
        try:
            info = self.get_league_info(league_id)
            name = info.get("name", "Unknown League")
            season = info.get("season", "Unknown")
            return True, f"Found league: {name} ({season})"
        except SleeperAPIError as e:
            return False, f"Could not find league: {str(e)}"
