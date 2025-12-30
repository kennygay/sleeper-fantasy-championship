"""
Sleeper Fantasy Football Championship Simulator

A Streamlit application that analyzes Sleeper fantasy football leagues
with two unique championship formats:
- Benjamin Button: Reverse-chronology championship with H2H matchups
- Weasel Championship: 0-point player tracker

Author: Fantasy Football Tools
Version: 2.0.0
"""

import streamlit as st
import pandas as pd
from typing import Optional, Tuple, Dict, List

# Local imports
from utils.sleeper_api import SleeperAPI, SleeperAPIError
from utils.benjamin_button import BenjaminButtonChampionship, BBChampionshipResult
from utils.weasel_championship import WeaselChampionship
from utils.visualizations import ChampionshipVisualizer


# =============================================================================
# Page Configuration
# =============================================================================

st.set_page_config(
    page_title="Sleeper Fantasy Simulator",
    page_icon="🏈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .champion-box {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 15px;
        text-align: center;
        color: white;
        margin: 20px 0;
    }
    .weasel-champion-box {
        background: linear-gradient(135deg, #d35400 0%, #e67e22 100%);
        padding: 20px;
        border-radius: 15px;
        text-align: center;
        color: white;
        margin: 20px 0;
    }
    .stat-card {
        background: #f8f9fa;
        padding: 15px;
        border-radius: 10px;
        text-align: center;
        margin: 10px 0;
    }
    .playoff-seed {
        background: #667eea;
        color: white;
        padding: 2px 8px;
        border-radius: 4px;
        font-weight: bold;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        padding: 10px 20px;
        font-size: 16px;
    }

    /* Tecmo Bowl Retro Styling */
    .tecmo-intro {
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        border: 4px solid #e94560;
        border-radius: 0px;
        padding: 30px 20px;
        margin: 20px 0;
        text-align: center;
        font-family: 'Courier New', monospace;
        box-shadow: 0 0 20px rgba(233, 69, 96, 0.5), inset 0 0 40px rgba(0, 0, 0, 0.3);
    }
    .tecmo-title {
        font-size: 2.5em;
        font-weight: bold;
        color: #ffd700;
        text-shadow: 3px 3px 0px #e94560, 6px 6px 0px #0f3460;
        letter-spacing: 4px;
        margin-bottom: 10px;
        animation: pulse 2s infinite;
    }
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.8; }
    }
    .tecmo-subtitle {
        font-size: 1.2em;
        color: #00ff88;
        text-shadow: 2px 2px 0px #0f3460;
        margin-bottom: 20px;
        letter-spacing: 2px;
    }
    .tecmo-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
        gap: 15px;
        margin: 20px 0;
    }
    .tecmo-team {
        background: linear-gradient(135deg, #1f4068 0%, #162447 100%);
        border: 2px solid #e94560;
        padding: 15px 10px;
        border-radius: 0px;
        transition: all 0.3s ease;
    }
    .tecmo-team:hover {
        transform: scale(1.05);
        box-shadow: 0 0 15px rgba(233, 69, 96, 0.7);
    }
    .tecmo-team-icon {
        font-size: 2em;
        margin-bottom: 5px;
    }
    .tecmo-team-name {
        color: #ffffff;
        font-weight: bold;
        font-size: 0.9em;
        margin-bottom: 3px;
        text-shadow: 1px 1px 0px #000;
    }
    .tecmo-team-owner {
        color: #00ff88;
        font-size: 0.75em;
    }
    .tecmo-footer {
        margin-top: 25px;
        color: #e94560;
        font-size: 1.1em;
        text-shadow: 1px 1px 0px #000;
        animation: blink 1.5s infinite;
    }
    @keyframes blink {
        0%, 49% { opacity: 1; }
        50%, 100% { opacity: 0.3; }
    }
    .tecmo-scanlines {
        position: relative;
    }
</style>
""", unsafe_allow_html=True)


# =============================================================================
# Background Image Functions
# =============================================================================

def set_background_image(mode: str):
    """
    Set a themed background image based on championship mode.

    Args:
        mode: Either "weasel" or "benjamin_button"
    """
    if mode == "weasel":
        # Weasel mode: Orange/brown gradient with subtle paw print pattern
        # SVG pattern of paw prints
        paw_svg = '''
        <svg xmlns="http://www.w3.org/2000/svg" width="60" height="60" viewBox="0 0 60 60">
            <circle cx="30" cy="35" r="8" fill="rgba(211,84,0,0.08)"/>
            <circle cx="20" cy="22" r="5" fill="rgba(211,84,0,0.08)"/>
            <circle cx="40" cy="22" r="5" fill="rgba(211,84,0,0.08)"/>
            <circle cx="15" cy="32" r="4" fill="rgba(211,84,0,0.08)"/>
            <circle cx="45" cy="32" r="4" fill="rgba(211,84,0,0.08)"/>
        </svg>
        '''
        # Encode SVG for use in CSS
        import base64
        svg_encoded = base64.b64encode(paw_svg.encode()).decode()

        bg_css = f"""
        <style>
        .stApp {{
            background:
                linear-gradient(135deg, rgba(255,248,240,0.97) 0%, rgba(255,243,230,0.97) 100%),
                url("data:image/svg+xml;base64,{svg_encoded}");
            background-attachment: fixed;
        }}
        /* Subtle orange accent on sidebar */
        [data-testid="stSidebar"] {{
            background: linear-gradient(180deg, rgba(255,237,213,0.5) 0%, rgba(255,248,240,0.3) 100%);
        }}
        </style>
        """
    else:  # benjamin_button mode
        # BB mode: Blue/purple gradient with clock/time pattern
        # SVG pattern of clock faces and arrows
        clock_svg = '''
        <svg xmlns="http://www.w3.org/2000/svg" width="80" height="80" viewBox="0 0 80 80">
            <!-- Clock circle -->
            <circle cx="40" cy="40" r="18" fill="none" stroke="rgba(102,126,234,0.08)" stroke-width="2"/>
            <!-- Clock hands -->
            <line x1="40" y1="40" x2="40" y2="28" stroke="rgba(102,126,234,0.1)" stroke-width="2"/>
            <line x1="40" y1="40" x2="48" y2="40" stroke="rgba(102,126,234,0.1)" stroke-width="1.5"/>
            <!-- Reverse arrow -->
            <path d="M 60 15 Q 70 25 60 35" fill="none" stroke="rgba(118,75,162,0.08)" stroke-width="2"/>
            <polygon points="58,12 63,18 56,18" fill="rgba(118,75,162,0.08)"/>
        </svg>
        '''
        import base64
        svg_encoded = base64.b64encode(clock_svg.encode()).decode()

        bg_css = f"""
        <style>
        .stApp {{
            background:
                linear-gradient(135deg, rgba(245,243,255,0.97) 0%, rgba(240,245,255,0.97) 100%),
                url("data:image/svg+xml;base64,{svg_encoded}");
            background-attachment: fixed;
        }}
        /* Subtle purple accent on sidebar */
        [data-testid="stSidebar"] {{
            background: linear-gradient(180deg, rgba(230,220,255,0.4) 0%, rgba(245,243,255,0.2) 100%);
        }}
        </style>
        """

    st.markdown(bg_css, unsafe_allow_html=True)


# =============================================================================
# Caching Functions
# =============================================================================

@st.cache_data(ttl=300)
def get_league_years(league_id: str) -> List[Dict]:
    """Cache league years lookup."""
    api = SleeperAPI()
    return api.get_all_league_years(league_id)


@st.cache_data(ttl=300)
def get_league_info(league_id: str) -> Dict:
    """Cache league info lookup."""
    api = SleeperAPI()
    return api.get_league_info(league_id)


@st.cache_data(ttl=300)
def calculate_bb_championship(league_id: str, max_week: Optional[int] = None) -> BBChampionshipResult:
    """Cache BB championship calculation."""
    api = SleeperAPI()
    bb = BenjaminButtonChampionship(api)
    return bb.calculate_championship(league_id, max_week)


@st.cache_data(ttl=300)
def calculate_weasel_standings(league_id: str, max_week: Optional[int] = None):
    """Cache Weasel standings calculation."""
    api = SleeperAPI()
    weasel = WeaselChampionship(api)
    return weasel.calculate_standings(league_id, max_week)


# =============================================================================
# Helper Functions
# =============================================================================

def get_rank_emoji(rank: int) -> str:
    """Get medal emoji for top 3 ranks."""
    if rank == 1:
        return "🏆"
    elif rank == 2:
        return "🥈"
    elif rank == 3:
        return "🥉"
    return ""


def get_seed_emoji(seed: int) -> str:
    """Get seed indicator."""
    if seed == 1:
        return "🥇"
    elif seed == 2:
        return "🥈"
    elif seed <= 6:
        return "🏈"
    return ""


# =============================================================================
# Main Application
# =============================================================================

def main():
    """Main application entry point."""

    # Header
    st.title("🏈 Sleeper Fantasy Championship Simulator")
    st.markdown("*Analyze your league with unique championship formats*")

    # Sidebar
    with st.sidebar:
        st.header("⚙️ Settings")

        # League ID Input
        league_id = st.text_input(
            "League ID",
            placeholder="Enter your Sleeper League ID",
            help="Find this in your Sleeper league URL"
        )

        # Help expander
        with st.expander("📖 How to find your League ID"):
            st.markdown("""
            1. Open your Sleeper app or go to sleeper.com
            2. Navigate to your fantasy football league
            3. Look at the URL - it will look like:
               `https://sleeper.com/leagues/123456789012345678`
            4. The number at the end is your League ID
            5. Copy and paste it above!
            """)

        st.divider()

        # Year selector (only show if valid league)
        selected_year = None
        selected_league_id = None

        if league_id and league_id.strip():
            try:
                with st.spinner("Loading league years..."):
                    years = get_league_years(league_id.strip())

                if years:
                    year_options = [f"{y['year']} Season" for y in years]
                    selected_idx = st.selectbox(
                        "Select Season",
                        range(len(year_options)),
                        format_func=lambda x: year_options[x]
                    )
                    selected_year = years[selected_idx]["year"]
                    selected_league_id = years[selected_idx]["league_id"]

                    st.success(f"✅ {years[0]['name']}")
            except SleeperAPIError as e:
                st.error(f"❌ {str(e)}")
            except Exception as e:
                st.error(f"❌ Error loading league: {str(e)}")

        st.divider()

        # Championship mode selector
        st.subheader("Championship Mode")
        mode = st.radio(
            "Select Format",
            ["weasel", "benjamin_button"],
            format_func=lambda x: "🦊 Weasel Championship" if x == "weasel" else "🎬 Benjamin Button",
            label_visibility="collapsed"
        )

        # Mode description
        if mode == "weasel":
            st.info("""
            **Weasel Championship**

            Find the sneaky weasels!

            This format tracks how many times each team started a player
            who scored 0 or fewer points. Most weasels wins!

            **Week 17 Rule:** Weasels count as **0.5** instead of 1.0
            (NFL teams rest starters, so 0-pointers are less shameful!)
            """)
        else:
            st.info("""
            **Benjamin Button Championship**

            What if time ran backwards?

            - BB Week N = Real Week N matchups
            - But with Real Week (18-N) scores!
            - BB Weeks 1-14: Regular season
            - BB Weeks 15-17: Playoffs
            - BB Week 17 = Championship!
            """)

    # Apply themed background based on selected mode
    set_background_image(mode)

    # Main content area
    if not league_id or not league_id.strip():
        # Welcome screen
        st.markdown("---")
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("""
            ### 🦊 Weasel Championship

            **Track the sneaky 0-point starters!**

            Ever started a player who gave you nothing? We track that!
            - Count every starter who scored ≤0 points
            - Team with the MOST weasels wins
            - Hall of Shame for the worst performances

            Celebrate the art of the bad start!
            """)

        with col2:
            st.markdown("""
            ### 🎬 Benjamin Button Championship

            **What if time ran backwards?**

            This unique format reverses the scoring timeline:
            - BB Week N uses Real Week N matchups
            - But players score from Real Week (18-N)!
            - BB Weeks 1-14: Regular season
            - BB Weeks 15-17: Playoffs (seeds 1-2 get byes)
            - BB Week 17 uses Week 1 scores = Championship!

            Experience your season from a completely new perspective!
            """)

        st.markdown("---")
        st.markdown("### 👈 Enter your League ID in the sidebar to get started!")

        return

    if not selected_league_id:
        st.warning("Please enter a valid League ID to continue.")
        return

    # Load and display championship results
    st.markdown("---")

    try:
        if mode == "benjamin_button":
            render_benjamin_button(selected_league_id, selected_year)
        else:
            render_weasel_championship(selected_league_id, selected_year)

    except SleeperAPIError as e:
        st.error(f"❌ API Error: {str(e)}")
        st.info("Please check your League ID and try again.")
    except ValueError as e:
        st.error(f"❌ {str(e)}")
    except Exception as e:
        st.error(f"❌ An unexpected error occurred: {str(e)}")
        st.info("Please try again or check if the season has 17 weeks of matchup data.")


# =============================================================================
# Benjamin Button Render Functions
# =============================================================================

def render_benjamin_button(league_id: str, season: str):
    """Render Benjamin Button Championship results with H2H matchups and playoffs."""

    st.header("🎬 Benjamin Button Championship")
    st.caption(f"Season: {season} | Head-to-Head Format with Playoffs")

    with st.spinner("Calculating Benjamin Button results..."):
        result = calculate_bb_championship(league_id)

    if not result:
        st.warning("No championship data available.")
        return

    # Get champion
    champion = result.champion

    # Champion callout
    st.markdown(f"""
    <div class="champion-box">
        <h1>🏆 Benjamin Button Champion 🏆</h1>
        <h2>{champion.team_name}</h2>
        <h3>Seed #{champion.seed} | {champion.wins}W-{champion.losses}L</h3>
        <p>Victorious through reversed time!</p>
    </div>
    """, unsafe_allow_html=True)

    # Key stats row
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Regular Season",
            f"{champion.wins}W-{champion.losses}L",
            help="BB regular season record (BB Weeks 1-14)"
        )

    with col2:
        st.metric(
            "Playoff Seed",
            f"#{champion.seed}",
            help="Seeding for BB playoffs"
        )

    with col3:
        bracket = result.playoff_bracket
        finals = bracket.championship
        if finals:
            st.metric(
                "Championship Score",
                f"{max(finals.higher_seed_points, finals.lower_seed_points):.1f}",
                f"vs {min(finals.higher_seed_points, finals.lower_seed_points):.1f}",
                help="BB Week 17 championship game (uses Real Week 1 scores)"
            )

    with col4:
        # Find runner-up
        if finals:
            runner_up = finals.lower_seed if finals.winner.roster_id == finals.higher_seed.roster_id else finals.higher_seed
            st.metric(
                "Runner-Up",
                runner_up.team_name[:15],
                f"Seed #{runner_up.seed}"
            )

    st.markdown("---")

    # Visualizations
    viz = ChampionshipVisualizer(mode="benjamin_button")

    # Tabs for different views
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🏆 Playoff Bracket", "📊 Standings", "📈 Records", "🏈 Weekly Matchups", "🗺️ Week Mapping"
    ])

    with tab1:
        st.subheader("BB Playoff Bracket")
        st.caption("Green = Winner | Red = Eliminated | Gold = Champion | Blue = Bye")

        fig = viz.create_bb_playoff_bracket(result)
        st.plotly_chart(fig, use_container_width=True)

        # Playoff summary
        st.markdown("### Playoff Path to Championship")

        bracket = result.playoff_bracket

        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("**Wild Card Round (BB Week 15)**")
            st.markdown("*Uses Real Week 3 scores*")
            st.markdown(f"🏈 Seeds 1 & 2: **BYE**")
            for m in bracket.wild_card_matchups:
                winner_marker = "✅" if m.winner.seed == m.higher_seed.seed else ""
                loser_marker = "✅" if m.winner.seed == m.lower_seed.seed else ""
                st.markdown(f"""
                ({m.higher_seed.seed}) {m.higher_seed.team_name[:12]} {winner_marker} **{m.higher_seed_points:.1f}**
                ({m.lower_seed.seed}) {m.lower_seed.team_name[:12]} {loser_marker} **{m.lower_seed_points:.1f}**
                """)

        with col2:
            st.markdown("**Semifinals (BB Week 16)**")
            st.markdown("*Uses Real Week 2 scores*")
            for m in bracket.semifinal_matchups:
                winner_marker = "✅" if m.winner.seed == m.higher_seed.seed else ""
                loser_marker = "✅" if m.winner.seed == m.lower_seed.seed else ""
                st.markdown(f"""
                ({m.higher_seed.seed}) {m.higher_seed.team_name[:12]} {winner_marker} **{m.higher_seed_points:.1f}**
                ({m.lower_seed.seed}) {m.lower_seed.team_name[:12]} {loser_marker} **{m.lower_seed_points:.1f}**
                """)

        with col3:
            st.markdown("**Championship (BB Week 17)**")
            st.markdown("*Uses Real Week 1 scores*")
            if bracket.championship:
                m = bracket.championship
                champ_marker = "🏆" if m.winner.seed == m.higher_seed.seed else ""
                runner_marker = "🏆" if m.winner.seed == m.lower_seed.seed else ""
                st.markdown(f"""
                ({m.higher_seed.seed}) {m.higher_seed.team_name[:12]} {champ_marker} **{m.higher_seed_points:.1f}**
                ({m.lower_seed.seed}) {m.lower_seed.team_name[:12]} {runner_marker} **{m.lower_seed_points:.1f}**
                """)

    with tab2:
        st.subheader("BB Regular Season Standings")
        st.caption("Based on BB Weeks 1-14 (matchups use scores from Real Weeks 17-4)")

        col1, col2 = st.columns([1, 1])

        with col1:
            fig = viz.create_bb_standings_chart(result)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            api = SleeperAPI()
            bb = BenjaminButtonChampionship(api)
            df = bb.get_standings_dataframe(result)

            st.dataframe(
                df,
                hide_index=True,
                use_container_width=True,
                height=450
            )

    with tab3:
        st.subheader("Win-Loss Records")

        col1, col2 = st.columns([1, 1])

        with col1:
            fig = viz.create_bb_win_loss_chart(result)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            fig = viz.create_bb_points_comparison(result)
            st.plotly_chart(fig, use_container_width=True)

    with tab4:
        st.subheader("Weekly Matchup Results")
        st.caption("Expand each week to see matchup details. Note: Matchups from Real Week N, scores from Real Week (18-N)")

        api = SleeperAPI()
        bb = BenjaminButtonChampionship(api)
        matchups_by_week = bb.get_matchups_by_week_dataframe(result)

        # Show weeks in BB order (1 to 14 for regular season)
        for bb_week in sorted(matchups_by_week.keys()):
            score_week = 18 - bb_week
            week_type = "Regular Season" if bb_week <= 14 else ("Wild Card" if bb_week == 15 else ("Semifinals" if bb_week == 16 else "Championship"))

            with st.expander(f"BB Week {bb_week}: Matchups from Week {bb_week}, Scores from Week {score_week} - {week_type}"):
                df = matchups_by_week[bb_week]
                st.dataframe(df, hide_index=True, use_container_width=True)

    with tab5:
        st.subheader("Week Mapping Reference")
        st.markdown("""
        **The Benjamin Button Scoring Formula:**
        - BB Week N uses **Real Week N matchups** (who plays who)
        - But uses **Real Week (18-N) scores** (what they scored)

        For example: BB Week 1 = Week 1 matchups with Week 17 scores!
        """)

        api = SleeperAPI()
        bb = BenjaminButtonChampionship(api)
        mapping_df = bb.get_week_mapping_dataframe(result)

        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.dataframe(mapping_df, hide_index=True, use_container_width=True)


# =============================================================================
# Weasel Championship Render Functions
# =============================================================================

def render_weasel_tecmo_intro(standings, stats):
    """Render Tecmo Bowl style intro for Weasel Championship using native Streamlit."""

    # Team icons for variety
    team_icons = ["🦊", "🐍", "🦅", "🐺", "🦁", "🐻", "🦈", "🐯", "🦇", "🐉", "🦖", "🐊"]

    # Header section with retro styling
    st.markdown("---")

    # Title block
    col1, col2, col3 = st.columns([1, 3, 1])
    with col2:
        st.markdown(
            """
            <div style="background: linear-gradient(180deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
                        border: 4px solid #e94560; padding: 25px; text-align: center;
                        font-family: 'Courier New', monospace; margin-bottom: 20px;">
                <h1 style="color: #ffd700; text-shadow: 3px 3px 0px #e94560; letter-spacing: 4px; margin: 0;">
                    🦊 WEASEL BOWL 🦊
                </h1>
                <h3 style="color: #00ff88; text-shadow: 2px 2px 0px #0f3460; letter-spacing: 2px; margin-top: 10px;">
                    ★ ★ ★ HALL OF SHAME AWAITS ★ ★ ★
                </h3>
            </div>
            """,
            unsafe_allow_html=True
        )

    # Team grid using native Streamlit columns
    st.markdown("#### 🏈 THE CONTENDERS")

    # Create rows of 4 teams each
    num_cols = 4
    for row_start in range(0, len(standings), num_cols):
        cols = st.columns(num_cols)
        for col_idx, team_idx in enumerate(range(row_start, min(row_start + num_cols, len(standings)))):
            team = standings[team_idx]
            icon = team_icons[team_idx % len(team_icons)]
            short_name = team.team_name[:14] + ".." if len(team.team_name) > 14 else team.team_name

            with cols[col_idx]:
                st.markdown(
                    f"""
                    <div style="background: linear-gradient(135deg, #1f4068 0%, #162447 100%);
                                border: 2px solid #e94560; padding: 12px 8px; text-align: center;
                                border-radius: 5px; margin: 5px 0;">
                        <div style="font-size: 1.8em;">{icon}</div>
                        <div style="color: #ffffff; font-weight: bold; font-size: 0.85em; margin-top: 5px;">
                            {short_name}
                        </div>
                        <div style="color: #00ff88; font-size: 0.7em; margin-top: 3px;">🦊 × ?</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    # Footer
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown(
            """
            <div style="text-align: center; padding: 15px; background: #1a1a2e; border: 2px solid #e94560;">
                <span style="color: #e94560; font-size: 1.2em; font-family: 'Courier New', monospace;">
                    ▶ PRESS START TO REVEAL WEASELS ◀
                </span>
            </div>
            """,
            unsafe_allow_html=True
        )


def render_weasel_championship(league_id: str, season: str):
    """Render Weasel Championship results."""

    st.header("🦊 Weasel Championship")
    st.caption(f"Season: {season} | Week 17 weasels count as 0.5 (NFL rests starters)")

    with st.spinner("Hunting for weasels... 🦊"):
        standings, metadata, stats = calculate_weasel_standings(league_id)

    if not standings:
        st.warning("No standings data available.")
        return

    # Show Tecmo Bowl intro with session state to track reveal
    if 'weasel_revealed' not in st.session_state:
        st.session_state.weasel_revealed = False

    if not st.session_state.weasel_revealed:
        # Show intro screen
        render_weasel_tecmo_intro(standings, stats)

        # Reveal button
        if st.button("🎮 REVEAL THE WEASELS!", type="primary", use_container_width=True, key="reveal_btn"):
            st.session_state.weasel_revealed = True
            st.rerun()
        return

    # Get champion
    champion = standings[0]

    # Champion callout - format weasels with 1 decimal place for fractional Week 17 values
    weasel_display = f"{champion.total_weasels:.1f}" if champion.total_weasels % 1 != 0 else f"{int(champion.total_weasels)}"
    st.markdown(f"""
    <div class="weasel-champion-box">
        <h1>🦊 Weasel Champion 🦊</h1>
        <h2>{champion.team_name}</h2>
        <h3>{weasel_display} Weasels!</h3>
        <p>Master of the 0-point starter!</p>
    </div>
    """, unsafe_allow_html=True)

    # Fun Stats Row
    st.subheader("📊 Fun Stats")
    col1, col2, col3, col4 = st.columns(4)

    # Format weasel counts - show decimal only if fractional
    def fmt_weasels(val):
        return f"{val:.1f}" if val % 1 != 0 else f"{int(val)}"

    with col1:
        st.metric(
            "Total League Weasels",
            fmt_weasels(stats.total_weasels_league),
            help="Total 0-point starters across all teams (Week 17 = 0.5 each)"
        )

    with col2:
        st.metric(
            "Avg Weasels/Team",
            f"{stats.average_weasels_per_team:.1f}",
            help="Average weasels per team"
        )

    with col3:
        st.metric(
            "Worst Single Week",
            f"Week {stats.worst_week_league}",
            f"{fmt_weasels(stats.worst_week_league_count)} weasels",
            help="Week with most total weasels"
        )

    with col4:
        st.metric(
            "Most Weaseled Player",
            stats.most_weaseled_player,
            f"{stats.most_weaseled_player_count} times",
            help="Player with most 0-point starts"
        )

    st.markdown("---")

    # Visualizations
    viz = ChampionshipVisualizer(mode="weasel")

    # Tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📈 Weasel Race", "🏅 Standings", "📊 Weekly Distribution",
        "💀 Hall of Shame", "🎯 By Position"
    ])

    with tab1:
        st.subheader("Weasel Accumulation Race")
        fig = viz.create_weasel_progression_chart(standings, metadata)
        st.plotly_chart(fig, use_container_width=True)

    with tab2:
        st.subheader("Final Standings")

        col1, col2 = st.columns([1, 1])

        with col1:
            fig = viz.create_weasel_standings_chart(standings)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            api = SleeperAPI()
            weasel = WeaselChampionship(api)
            df = weasel.get_standings_dataframe(standings, metadata)

            # Add emoji for champion
            df["Rank"] = df["Rank"].apply(
                lambda x: f"🦊 {x}" if x == 1 else (get_rank_emoji(x) + f" {x}" if get_rank_emoji(x) else str(x))
            )

            st.dataframe(
                df,
                hide_index=True,
                use_container_width=True,
                height=400
            )

    with tab3:
        st.subheader("Weekly Weasel Distribution")
        fig = viz.create_weekly_weasel_chart(standings, metadata)
        st.plotly_chart(fig, use_container_width=True)

        st.caption("""
        This chart shows how weasels were distributed across the season.
        Some weeks are more brutal than others!
        """)

    with tab4:
        st.subheader("💀 Hall of Shame")
        st.caption("Every 0-point starter in gory detail")

        api = SleeperAPI()
        weasel = WeaselChampionship(api)
        shame_df = weasel.get_hall_of_shame_dataframe(standings)

        if not shame_df.empty:
            # Add filters
            col1, col2, col3 = st.columns(3)

            with col1:
                team_filter = st.multiselect(
                    "Filter by Team",
                    options=shame_df["Team"].unique(),
                    default=[]
                )

            with col2:
                position_filter = st.multiselect(
                    "Filter by Position",
                    options=shame_df["Position"].unique(),
                    default=[]
                )

            with col3:
                week_filter = st.multiselect(
                    "Filter by Week",
                    options=sorted(shame_df["Week"].unique()),
                    default=[]
                )

            # Apply filters
            filtered_df = shame_df.copy()
            if team_filter:
                filtered_df = filtered_df[filtered_df["Team"].isin(team_filter)]
            if position_filter:
                filtered_df = filtered_df[filtered_df["Position"].isin(position_filter)]
            if week_filter:
                filtered_df = filtered_df[filtered_df["Week"].isin(week_filter)]

            st.dataframe(
                filtered_df,
                hide_index=True,
                use_container_width=True,
                height=500
            )

            st.info(f"Showing {len(filtered_df)} of {len(shame_df)} weasel instances")
        else:
            st.success("🎉 No weasels found! Everyone made good starts!")

    with tab5:
        st.subheader("Weasels by Position")

        col1, col2 = st.columns([1, 1])

        with col1:
            fig = viz.create_weasel_by_position_chart(standings)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.markdown("### Most Weaseled Players")
            api = SleeperAPI()
            weasel = WeaselChampionship(api)
            player_df = weasel.get_player_weasel_counts(standings)

            if not player_df.empty:
                st.dataframe(
                    player_df.head(15),
                    hide_index=True,
                    use_container_width=True
                )
            else:
                st.info("No player data available")


# =============================================================================
# Entry Point
# =============================================================================

if __name__ == "__main__":
    main()
