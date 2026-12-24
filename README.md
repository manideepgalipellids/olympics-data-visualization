# Olympic Participation and Performance: A Data Visualization Analysis

**Who gets to compete, and who gets to win?**

130 years of the Olympic Games in charts: gender, geography, athletes' bodies and the host effect.
By Galipelli Manideep. Final project for a Data Visualization course, winter term 2026/27.

**Live dashboard:** https://olympics-data-visualization.streamlit.app/

## Contents

| Path | What it is |
|---|---|
| `notebook/olympics_analysis.ipynb` | Exploration, cleaning and the analytical questions (also as `.html`) |
| `dashboard/app.py` | Streamlit dashboard with three tabs: Overview, Gender, Medals by country |
| `slides/olympics_slides.pdf` | The presentation. `slides/build_slides.py` builds it from the notebook's charts |
| `plot_style.py` | One Plotly style, used by every chart in the notebook and the dashboard |
| `data/` | Source data; `data/dashboard/` holds the small summary tables the dashboard reads |
| `get_olympics_data.py` | Downloads the source data again |

## Run it

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

For the notebook, install `requirements.txt` instead. Running it also rewrites the tables in `data/dashboard/`.

## Data

R package [olympicAthletes](https://cran.r-project.org/package=olympicAthletes) 0.5.10 by Chester Ismay (CC BY 4.0),
based on sports-reference.com and olympedia.org. The cleaning steps and known gaps are described in the notebook.
