# Sleeper Fantasy Football Championship Simulator

A Streamlit web application that analyzes Sleeper fantasy football leagues with two unique championship formats.

## Championship Formats

### Benjamin Button Championship
**What if time ran backwards?**

This format reverses the fantasy football season timeline:
- Week 17 becomes Benjamin Button Week 1
- Week 1 becomes the final week
- Champion determined by total points in reverse order

Experience your season from a completely new perspective!

### Weasel Championship
**Track the sneaky 0-point starters!**

This format tracks how many times each team started a player who scored 0 or fewer points:
- Count every starter who scored ≤0 points
- Team with the MOST weasels wins
- Hall of Shame for the worst performances
- Fun stats about the most "weaseled" players

## Features

- **Easy league lookup** - Just enter your Sleeper League ID
- **Multi-year support** - Analyze any season in your league's history
- **Interactive charts** - Beautiful Plotly visualizations
- **Mobile-friendly** - Works great on phones and tablets
- **Hall of Shame** - See every 0-point performance in detail
- **Week mapping** - Understand the Benjamin Button timeline

## How to Find Your League ID

1. Open your Sleeper app or go to [sleeper.com](https://sleeper.com)
2. Navigate to your fantasy football league
3. Look at the URL - it will look like: `https://sleeper.com/leagues/123456789012345678`
4. The number at the end is your League ID

## Local Development

### Prerequisites
- Python 3.9+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/sleeper-fantasy-simulator.git
cd sleeper-fantasy-simulator

# Create virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run streamlit_app.py
```

The app will open in your browser at `http://localhost:8501`

## Deployment to Streamlit Cloud

1. Push this repository to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your GitHub account
4. Select this repository
5. Set the main file path to `streamlit_app.py`
6. Click Deploy!

Your app will be available at `https://[your-app-name].streamlit.app`

## Project Structure

```
/
├── streamlit_app.py          # Main Streamlit application
├── requirements.txt          # Python dependencies
├── README.md                 # This file
├── utils/
│   ├── __init__.py          # Package initialization
│   ├── sleeper_api.py       # Sleeper API wrapper
│   ├── benjamin_button.py   # Benjamin Button calculations
│   ├── weasel_championship.py # Weasel calculations
│   └── visualizations.py    # Plotly chart functions
└── .streamlit/
    └── config.toml          # Streamlit theme configuration
```

## API Reference

This app uses the [Sleeper API](https://docs.sleeper.com), which is free and requires no authentication. Key endpoints:

- `/league/{league_id}` - League info
- `/league/{league_id}/rosters` - Team rosters
- `/league/{league_id}/users` - League members
- `/league/{league_id}/matchups/{week}` - Weekly matchups with player scores

## Technical Notes

### Weasel Detection
A "weasel" is defined as a player who:
1. Was in the **starting lineup** (not benched)
2. Scored **0 or fewer** fantasy points that week

The Sleeper API provides `starters` and `starters_points` arrays in matchup data, which we use to identify weasels accurately.

### Benjamin Button Calculation
The BB standings are calculated by:
1. Fetching all weekly matchup data
2. Reversing the week order (last week → BB Week 1)
3. Calculating cumulative points in the new order
4. Ranking teams by total points

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

MIT License - feel free to use this for your own fantasy football league!

## Acknowledgments

- [Sleeper](https://sleeper.com) for their excellent free API
- [Streamlit](https://streamlit.io) for making web apps easy
- [Plotly](https://plotly.com) for beautiful interactive charts
