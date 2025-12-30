"""
Visualization Module

Creates Plotly charts for both championship formats.
All charts are designed to be responsive and mobile-friendly.
"""

from typing import List, Dict, Optional
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .benjamin_button import (
    BBChampionshipResult, TeamStanding, PlayoffBracket,
    PlayoffMatchup, PlayoffTeam, PlayoffRound
)
from .weasel_championship import WeaselStanding


# Color palettes
BB_COLORS = [
    "#667eea",  # Purple-blue
    "#764ba2",  # Purple
    "#f093fb",  # Pink
    "#f5576c",  # Coral
    "#4facfe",  # Light blue
    "#00f2fe",  # Cyan
    "#43e97b",  # Green
    "#38f9d7",  # Teal
    "#fa709a",  # Rose
    "#fee140",  # Yellow
    "#30cfd0",  # Aqua
    "#c471ed",  # Violet
]

WEASEL_COLORS = [
    "#d35400",  # Orange
    "#c0392b",  # Red
    "#8e44ad",  # Purple
    "#2980b9",  # Blue
    "#27ae60",  # Green
    "#f39c12",  # Yellow
    "#1abc9c",  # Teal
    "#e74c3c",  # Light red
    "#9b59b6",  # Light purple
    "#3498db",  # Light blue
    "#2ecc71",  # Light green
    "#e67e22",  # Light orange
]


class ChampionshipVisualizer:
    """
    Creates visualizations for championship standings and progressions.
    """

    def __init__(self, mode: str = "benjamin_button"):
        """
        Initialize visualizer with color scheme based on mode.

        Args:
            mode: "benjamin_button" or "weasel"
        """
        self.mode = mode
        self.colors = BB_COLORS if mode == "benjamin_button" else WEASEL_COLORS

    # =============================================================
    # Benjamin Button Visualizations (Updated for H2H format)
    # =============================================================

    def create_bb_standings_chart(
        self,
        result: BBChampionshipResult
    ) -> go.Figure:
        """
        Create a horizontal bar chart showing W-L record and points.

        Args:
            result: BBChampionshipResult with standings

        Returns:
            Plotly Figure object
        """
        standings = result.standings

        # Reverse for horizontal bar (top team at top)
        display_standings = list(reversed(standings))

        teams = [s.team_name for s in display_standings]
        wins = [s.wins for s in display_standings]

        # Color by playoff status
        colors = []
        playoff_roster_ids = {s.roster_id for s in result.playoff_bracket.seeds}

        for s in display_standings:
            if s.roster_id == result.champion.roster_id:
                colors.append("#FFD700")  # Gold for champion
            elif s.roster_id in playoff_roster_ids:
                colors.append("#667eea")  # Blue for playoff teams
            else:
                colors.append("#95a5a6")  # Gray for non-playoff

        fig = go.Figure(go.Bar(
            x=wins,
            y=teams,
            orientation='h',
            marker_color=colors,
            text=[f"{w}W" for w in wins],
            textposition='outside',
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Wins: %{x}<br>"
                "<extra></extra>"
            )
        ))

        fig.update_layout(
            title=dict(
                text="<b>BB Regular Season Standings</b><br>"
                     "<sup>Gold = Champion | Blue = Playoff Teams</sup>",
                x=0.5,
                xanchor='center'
            ),
            xaxis_title="Wins",
            yaxis_title="",
            template='plotly_white',
            height=max(400, len(standings) * 35),
            margin=dict(l=150)
        )

        return fig

    def create_bb_playoff_bracket(
        self,
        result: BBChampionshipResult
    ) -> go.Figure:
        """
        Create an interactive playoff bracket visualization.

        Args:
            result: BBChampionshipResult with playoff bracket

        Returns:
            Plotly Figure object
        """
        bracket = result.playoff_bracket

        # Create figure with custom layout for bracket
        fig = go.Figure()

        # Layout configuration
        # X positions: Wild Card (0), Semifinals (1), Championship (2)
        # Y positions based on matchup slots

        # Colors
        winner_color = "#27ae60"  # Green
        loser_color = "#e74c3c"  # Red
        bye_color = "#3498db"  # Blue
        champion_color = "#FFD700"  # Gold

        def add_matchup_box(x, y, matchup: PlayoffMatchup, width=0.8, height=0.35):
            """Add a matchup box to the figure."""
            is_championship = matchup.round == PlayoffRound.CHAMPIONSHIP

            # Higher seed
            higher_won = matchup.winner.roster_id == matchup.higher_seed.roster_id
            higher_color = winner_color if higher_won else loser_color

            # Lower seed
            lower_won = matchup.winner.roster_id == matchup.lower_seed.roster_id
            lower_color = winner_color if lower_won else loser_color

            # For championship, champion gets dark purple background with gold border
            # This is more readable than yellow background with white text
            if is_championship:
                if higher_won:
                    higher_color = "#2c1654"  # Dark purple for champion
                else:
                    lower_color = "#2c1654"   # Dark purple for champion

            # Text colors - champion gets gold text, others get white
            higher_text_color = "#FFD700" if (is_championship and higher_won) else "white"
            lower_text_color = "#FFD700" if (is_championship and lower_won) else "white"

            # Champion gets gold border
            higher_border = champion_color if (is_championship and higher_won) else "white"
            lower_border = champion_color if (is_championship and lower_won) else "white"
            higher_border_width = 4 if (is_championship and higher_won) else 2
            lower_border_width = 4 if (is_championship and lower_won) else 2

            # Add rectangles for teams
            # Higher seed (top)
            fig.add_shape(
                type="rect",
                x0=x - width/2, x1=x + width/2,
                y0=y + 0.02, y1=y + height,
                fillcolor=higher_color,
                line=dict(color=higher_border, width=higher_border_width),
                opacity=0.9
            )

            # Lower seed (bottom)
            fig.add_shape(
                type="rect",
                x0=x - width/2, x1=x + width/2,
                y0=y - height, y1=y - 0.02,
                fillcolor=lower_color,
                line=dict(color=lower_border, width=lower_border_width),
                opacity=0.9
            )

            # Add team names and scores
            higher_text = f"({matchup.higher_seed.seed}) {matchup.higher_seed.team_name[:15]}"
            lower_text = f"({matchup.lower_seed.seed}) {matchup.lower_seed.team_name[:15]}"

            # Add trophy emoji to champion name
            if is_championship and higher_won:
                higher_text = f"🏆 {higher_text}"
            if is_championship and lower_won:
                lower_text = f"🏆 {lower_text}"

            # Higher seed annotation - champion gets larger, bolder font
            fig.add_annotation(
                x=x - width/2 + 0.05, y=y + height/2 + 0.02,
                text=higher_text,
                showarrow=False,
                font=dict(
                    size=11 if (is_championship and higher_won) else 10,
                    color=higher_text_color,
                    weight="bold" if (is_championship and higher_won) else "normal"
                ),
                xanchor="left"
            )
            fig.add_annotation(
                x=x + width/2 - 0.05, y=y + height/2 + 0.02,
                text=f"{matchup.higher_seed_points:.1f}",
                showarrow=False,
                font=dict(size=10, color=higher_text_color, weight="bold"),
                xanchor="right"
            )

            # Lower seed annotation
            fig.add_annotation(
                x=x - width/2 + 0.05, y=y - height/2 - 0.02,
                text=lower_text,
                showarrow=False,
                font=dict(
                    size=11 if (is_championship and lower_won) else 10,
                    color=lower_text_color,
                    weight="bold" if (is_championship and lower_won) else "normal"
                ),
                xanchor="left"
            )
            fig.add_annotation(
                x=x + width/2 - 0.05, y=y - height/2 - 0.02,
                text=f"{matchup.lower_seed_points:.1f}",
                showarrow=False,
                font=dict(size=10, color=lower_text_color, weight="bold"),
                xanchor="right"
            )

        def add_bye_box(x, y, team: PlayoffTeam, width=0.8, height=0.25):
            """Add a bye indicator box."""
            fig.add_shape(
                type="rect",
                x0=x - width/2, x1=x + width/2,
                y0=y - height/2, y1=y + height/2,
                fillcolor=bye_color,
                line=dict(color="white", width=2),
                opacity=0.8
            )
            fig.add_annotation(
                x=x, y=y,
                text=f"({team.seed}) {team.team_name[:15]} - BYE",
                showarrow=False,
                font=dict(size=10, color="white"),
            )

        # Add round labels
        fig.add_annotation(x=0, y=2.5, text="<b>Wild Card</b><br>(BB Week 15)",
                          showarrow=False, font=dict(size=12))
        fig.add_annotation(x=1.5, y=2.5, text="<b>Semifinals</b><br>(BB Week 16)",
                          showarrow=False, font=dict(size=12))
        fig.add_annotation(x=3, y=2.5, text="<b>Championship</b><br>(BB Week 17)",
                          showarrow=False, font=dict(size=12))

        # Seeds 1 and 2 get byes (show on left side)
        add_bye_box(0, 2.0, bracket.seeds[0])  # Seed 1
        add_bye_box(0, 0.5, bracket.seeds[1])  # Seed 2

        # Wild Card matchups (BB Week 3)
        if len(bracket.wild_card_matchups) >= 2:
            add_matchup_box(0, 1.4, bracket.wild_card_matchups[0])  # 3 vs 6
            add_matchup_box(0, -0.1, bracket.wild_card_matchups[1])  # 4 vs 5

        # Semifinals (BB Week 2)
        if len(bracket.semifinal_matchups) >= 2:
            add_matchup_box(1.5, 1.7, bracket.semifinal_matchups[0])  # 1 vs winner
            add_matchup_box(1.5, 0.2, bracket.semifinal_matchups[1])  # 2 vs winner

        # Championship (BB Week 1)
        if bracket.championship:
            add_matchup_box(3, 0.95, bracket.championship)

        # Add connector lines
        # Wild Card to Semifinals
        fig.add_shape(type="line", x0=0.4, x1=1.1, y0=1.4, y1=1.7,
                     line=dict(color="#666", width=2))
        fig.add_shape(type="line", x0=0.4, x1=1.1, y0=2.0, y1=1.7,
                     line=dict(color="#666", width=2))
        fig.add_shape(type="line", x0=0.4, x1=1.1, y0=-0.1, y1=0.2,
                     line=dict(color="#666", width=2))
        fig.add_shape(type="line", x0=0.4, x1=1.1, y0=0.5, y1=0.2,
                     line=dict(color="#666", width=2))

        # Semifinals to Championship
        fig.add_shape(type="line", x0=1.9, x1=2.6, y0=1.7, y1=0.95,
                     line=dict(color="#666", width=2))
        fig.add_shape(type="line", x0=1.9, x1=2.6, y0=0.2, y1=0.95,
                     line=dict(color="#666", width=2))

        # Layout
        fig.update_layout(
            title=dict(
                text="<b>Benjamin Button Playoff Bracket</b>",
                x=0.5,
                xanchor='center'
            ),
            showlegend=False,
            template='plotly_white',
            height=500,
            xaxis=dict(
                showgrid=False, zeroline=False, showticklabels=False,
                range=[-0.6, 3.6]
            ),
            yaxis=dict(
                showgrid=False, zeroline=False, showticklabels=False,
                range=[-0.8, 2.8]
            ),
            margin=dict(l=20, r=20, t=60, b=20)
        )

        return fig

    def create_bb_win_loss_chart(
        self,
        result: BBChampionshipResult
    ) -> go.Figure:
        """
        Create a diverging bar chart showing wins and losses for each team.

        Args:
            result: BBChampionshipResult

        Returns:
            Plotly Figure object
        """
        standings = result.standings

        # Sort by wins descending
        sorted_standings = sorted(standings, key=lambda x: (-x.wins, -x.points_for))

        teams = [s.team_name for s in sorted_standings]
        wins = [s.wins for s in sorted_standings]
        losses = [-s.losses for s in sorted_standings]  # Negative for left side

        fig = go.Figure()

        # Wins (right side - green)
        fig.add_trace(go.Bar(
            y=teams,
            x=wins,
            orientation='h',
            name='Wins',
            marker_color='#27ae60',
            text=wins,
            textposition='outside'
        ))

        # Losses (left side - red)
        fig.add_trace(go.Bar(
            y=teams,
            x=losses,
            orientation='h',
            name='Losses',
            marker_color='#e74c3c',
            text=[abs(l) for l in losses],
            textposition='outside'
        ))

        fig.update_layout(
            title=dict(
                text="<b>BB Regular Season Record</b>",
                x=0.5,
                xanchor='center'
            ),
            barmode='relative',
            xaxis=dict(
                title="← Losses | Wins →",
                zeroline=True,
                zerolinecolor='black',
                zerolinewidth=2
            ),
            yaxis=dict(title=""),
            template='plotly_white',
            height=max(400, len(standings) * 35),
            margin=dict(l=150),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.2,
                xanchor="center",
                x=0.5
            )
        )

        return fig

    def create_bb_points_comparison(
        self,
        result: BBChampionshipResult
    ) -> go.Figure:
        """
        Create a grouped bar chart comparing Points For vs Points Against.

        Args:
            result: BBChampionshipResult

        Returns:
            Plotly Figure object
        """
        standings = result.standings[:8]  # Top 8 teams

        teams = [s.team_name for s in standings]
        pf = [s.points_for for s in standings]
        pa = [s.points_against for s in standings]

        fig = go.Figure()

        fig.add_trace(go.Bar(
            name='Points For',
            x=teams,
            y=pf,
            marker_color='#27ae60'
        ))

        fig.add_trace(go.Bar(
            name='Points Against',
            x=teams,
            y=pa,
            marker_color='#e74c3c'
        ))

        fig.update_layout(
            title=dict(
                text="<b>Points For vs Points Against</b><br>"
                     "<sup>Top 8 Teams by Record</sup>",
                x=0.5,
                xanchor='center'
            ),
            xaxis_title="Team",
            yaxis_title="Points",
            barmode='group',
            template='plotly_white',
            height=450,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.3,
                xanchor="center",
                x=0.5
            )
        )

        return fig

    # =============================================================
    # Weasel Championship Visualizations
    # =============================================================

    def create_weasel_progression_chart(
        self,
        standings: List[WeaselStanding],
        metadata: Dict
    ) -> go.Figure:
        """
        Create a line chart showing cumulative weasel accumulation for ALL teams.

        Args:
            standings: List of WeaselStanding objects
            metadata: Metadata dict

        Returns:
            Plotly Figure object
        """
        weeks = metadata["weeks_played"]
        # Show ALL teams, not just top N
        all_teams = standings

        fig = go.Figure()

        for i, team in enumerate(all_teams):
            fig.add_trace(go.Scatter(
                x=weeks,
                y=team.cumulative_progression,
                mode='lines+markers',
                name=team.team_name,
                line=dict(color=self.colors[i % len(self.colors)], width=2),
                marker=dict(size=6),
                hovertemplate=(
                    f"<b>{team.team_name}</b><br>"
                    "Week %{x}<br>"
                    "Total Weasels: %{y}<br>"
                    "<extra></extra>"
                )
            ))

        fig.update_layout(
            title=dict(
                text="<b>Weasel Accumulation Race</b><br>"
                     f"<sup>All {len(all_teams)} teams - Cumulative 0-point starters</sup>",
                x=0.5,
                xanchor='center'
            ),
            xaxis_title="Week",
            yaxis_title="Cumulative Weasels",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.3,
                xanchor="center",
                x=0.5
            ),
            hovermode='x unified',
            template='plotly_white',
            height=500,
            margin=dict(b=100)
        )

        return fig

    def create_weasel_standings_chart(
        self,
        standings: List[WeaselStanding]
    ) -> go.Figure:
        """
        Create a horizontal bar chart of weasel standings.

        Args:
            standings: List of WeaselStanding objects

        Returns:
            Plotly Figure object
        """
        # Reverse for display
        display_standings = list(reversed(standings))

        teams = [s.team_name for s in display_standings]
        weasels = [s.total_weasels for s in display_standings]

        # Color champion with weasel orange
        colors = []
        for s in display_standings:
            if s.rank == 1:
                colors.append("#d35400")  # Weasel orange (champion)
            elif s.rank == 2:
                colors.append("#e67e22")  # Light orange
            elif s.rank == 3:
                colors.append("#f39c12")  # Yellow-orange
            else:
                colors.append("#95a5a6")  # Gray

        fig = go.Figure(go.Bar(
            x=weasels,
            y=teams,
            orientation='h',
            marker_color=colors,
            text=weasels,
            textposition='outside',
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Total Weasels: %{x}<br>"
                "<extra></extra>"
            )
        ))

        fig.update_layout(
            title=dict(
                text="<b>Weasel Championship Standings</b>",
                x=0.5,
                xanchor='center'
            ),
            xaxis_title="Total Weasels (0-Point Starters)",
            yaxis_title="",
            template='plotly_white',
            height=max(400, len(standings) * 40),
            margin=dict(l=150)
        )

        return fig

    def create_weekly_weasel_chart(
        self,
        standings: List[WeaselStanding],
        metadata: Dict
    ) -> go.Figure:
        """
        Create a stacked bar chart showing weekly weasel distribution.

        Args:
            standings: List of WeaselStanding objects
            metadata: Metadata dict

        Returns:
            Plotly Figure object
        """
        weeks = metadata["weeks_played"]

        fig = go.Figure()

        for i, team in enumerate(standings):
            fig.add_trace(go.Bar(
                name=team.team_name,
                x=[f"Wk {w}" for w in weeks],
                y=team.weekly_weasels,
                marker_color=self.colors[i % len(self.colors)]
            ))

        fig.update_layout(
            title=dict(
                text="<b>Weekly Weasel Distribution</b><br>"
                     "<sup>Which weeks produced the most 0-point starters?</sup>",
                x=0.5,
                xanchor='center'
            ),
            xaxis_title="Week",
            yaxis_title="Number of Weasels",
            barmode='stack',
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.4,
                xanchor="center",
                x=0.5
            ),
            template='plotly_white',
            height=500,
            margin=dict(b=120)
        )

        return fig

    def create_weasel_by_position_chart(
        self,
        standings: List[WeaselStanding]
    ) -> go.Figure:
        """
        Create a pie chart showing weasels by position.

        Args:
            standings: List of WeaselStanding objects

        Returns:
            Plotly Figure object
        """
        # Count weasels by position
        position_counts: Dict[str, int] = {}

        for s in standings:
            for w in s.weasel_instances:
                pos = w.position
                if pos not in position_counts:
                    position_counts[pos] = 0
                position_counts[pos] += 1

        if not position_counts:
            # Return empty figure with message
            fig = go.Figure()
            fig.add_annotation(
                text="No weasels found!",
                xref="paper", yref="paper",
                x=0.5, y=0.5,
                showarrow=False,
                font=dict(size=20)
            )
            return fig

        positions = list(position_counts.keys())
        counts = list(position_counts.values())

        fig = go.Figure(data=[go.Pie(
            labels=positions,
            values=counts,
            hole=0.4,
            marker_colors=self.colors[:len(positions)],
            textinfo='label+percent',
            hovertemplate=(
                "<b>%{label}</b><br>"
                "Weasels: %{value}<br>"
                "%{percent}<br>"
                "<extra></extra>"
            )
        )])

        fig.update_layout(
            title=dict(
                text="<b>Weasels by Position</b>",
                x=0.5,
                xanchor='center'
            ),
            template='plotly_white',
            height=400,
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.2,
                xanchor="center",
                x=0.5
            )
        )

        return fig

    def create_team_weasel_breakdown(
        self,
        standing: WeaselStanding,
        metadata: Dict
    ) -> go.Figure:
        """
        Create a detailed breakdown chart for a single team's weasels.

        Args:
            standing: WeaselStanding for one team
            metadata: Metadata dict

        Returns:
            Plotly Figure object
        """
        weeks = metadata["weeks_played"]

        # Create a heatmap-style view of weasels per week by position
        positions = list(set(w.position for w in standing.weasel_instances))
        positions.sort()

        # Build matrix
        data = {pos: [0] * len(weeks) for pos in positions}

        for w in standing.weasel_instances:
            week_idx = weeks.index(w.week)
            data[w.position][week_idx] += 1

        fig = go.Figure()

        for pos in positions:
            fig.add_trace(go.Bar(
                name=pos,
                x=[f"Wk {w}" for w in weeks],
                y=data[pos]
            ))

        fig.update_layout(
            title=dict(
                text=f"<b>{standing.team_name} - Weasel Breakdown</b>",
                x=0.5,
                xanchor='center'
            ),
            xaxis_title="Week",
            yaxis_title="Weasels",
            barmode='stack',
            template='plotly_white',
            height=350
        )

        return fig
