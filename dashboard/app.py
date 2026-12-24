"""Olympic Participation and Performance: A Data Visualization Analysis.

Who gets to compete at the Olympics, and who gets to win?

Run from the project folder:  streamlit run dashboard/app.py
The data in data/dashboard/ is written by the last section of the notebook.
"""
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT))
from plot_style import GREY, HIGHLIGHT, INK, LIGHT, TEXT, colored, label

st.set_page_config(page_title="Olympic Participation and Performance", page_icon="🏅", layout="wide")

DARK_GREY = "#767676"
PARITY = 48
REGIONS = ["Africa", "Americas", "Asia", "Europe", "Oceania"]
LINEAGE_NAMES = {"RUS": "Russia / Soviet Union", "GER": "Germany / West Germany"}
# Map steps, light to dark: lower limit in %, color, text for the key
STEPS = [(0, "#FBE3D3", "under 0.5%"), (0.5, "#F3B48B", "0.5–2%"), (2, "#E58642", "2–5%"),
         (5, "#C25400", "5–10%"), (10, "#7A3300", "over 10%")]


# ---------- Data ----------

def data_version():
    """Changes whenever a data file changes, so the app never keeps old data in memory."""
    return tuple(f.stat().st_mtime for f in sorted((ROOT / "data").rglob("*.csv")))


@st.cache_data
def load(version):
    read = dict(keep_default_na=False, na_values=[""])
    folder = ROOT / "data/dashboard"
    tables = {name: pd.read_csv(folder / f"{name}.csv", **read) for name in ["gender", "history", "map_medals", "medals"]}
    regions = pd.read_csv(ROOT / "data/noc_regions.csv", **read)

    gender = tables["gender"]
    gender["share"] = gender["women"] / gender["competitors"] * 100

    history = tables["history"].sort_values(["season", "year", "total", "gold"], ascending=[True, True, False, False])
    history["rank"] = history.groupby(["season", "year"]).cumcount() + 1
    history.loc[history["total"] == 0, "rank"] = None        # no medals, no rank
    history["name"] = history["lineage"].map(regions.set_index("noc")["country"].to_dict() | LINEAGE_NAMES)
    return gender, history, tables["map_medals"], tables["medals"]


def host_boosts(history):
    """Medal share when hosting, and at the nearest Games before and after that the team took part in."""
    rows = []
    for h in history[history["hosted"].notna()].itertuples():
        own = history[(history["lineage"] == h.lineage) & (history["season"] == h.season)].set_index("year")["share"]
        before, after = own[own.index < h.year], own[own.index > h.year]
        rows.append(dict(lineage=h.lineage, season=h.season, year=h.year, city=h.hosted, home=h.share,
                         before=before.iloc[-1] if len(before) else None, after=after.iloc[0] if len(after) else None))
    boosts = pd.DataFrame(rows)
    boosts["away"] = (boosts["before"] + boosts["after"]) / 2
    return boosts


# ---------- Helpers ----------

def show(fig, title, subtitle, height, left=10, right=20, top=15, bottom=35):
    """Same look as the notebook. The title is page text, so it wraps on small screens."""
    st.markdown(f"<div style='font-size:1.2rem;font-weight:700;color:{INK};line-height:1.3'>{title}</div>"
                f"<div style='font-size:0.92rem;color:{TEXT};margin:2px 0 4px'>{subtitle}</div>", unsafe_allow_html=True)
    fig.update_layout(template="olympics", height=height, margin=dict(l=left, r=right, t=top, b=bottom))
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False, "scrollZoom": False})


def games_name(season, year):
    return f"{season} {year}"


def percent_axis(fig, top, steps):
    ticks = list(range(0, int(top) + 1, steps))
    fig.update_yaxes(range=[-top * 0.02, top * 1.08], tickvals=ticks, ticktext=[f"{t}%" for t in ticks])


gender, history, map_medals, medals = load(data_version())
boosts = host_boosts(history)

st.title("Olympic Participation and Performance")
st.markdown("**A Data Visualization Analysis.** Who gets to compete, and who gets to win? 130 years of the Olympic Games, from Athens 1896 to Milan-Cortina 2026")
overview, gender_tab, medals_tab = st.tabs(["Overview", "Gender", "Medals by country"])


# ---------- Overview ----------

with overview:
    everyone = gender[(gender["season"] == "Summer") & (gender["sport"] == "All sports") & (gender["region"] == "All regions")]
    women = everyone.set_index("year")["share"]
    summer = history[history["season"] == "Summer"]
    teams, winners = summer.groupby("year").size(), summer[summer["total"] > 0].groupby("year").size()
    past = boosts[(boosts["year"] >= 1948) & (boosts["season"] == "Summer") & boosts["away"].notna()]

    cols = st.columns(4)
    cols[0].metric("Women among athletes, Paris 2024", f"{women[2024]:.0f}%", f"+{women[2024] - women[1988]:.0f} points since 1988", delta_color="off")
    cols[1].metric("Teams in Paris 2024", f"{teams[2024]}", f"+{teams[2024] - teams[1948]} since 1948", delta_color="off")
    cols[2].metric("Teams that won a medal in Paris", f"{winners[2024]}", f"{winners[2024] / teams[2024] * 100:.0f}% of all teams", delta_color="off", delta_arrow="off")
    cols[3].metric("Typical Summer host boost", f"+{(past['home'] / past['away']).median() * 100 - 100:.0f}%",
                   "in share of medals, since 1948", delta_color="off", delta_arrow="off")
    st.divider()

    left, right = st.columns([3, 1])
    decade = left.select_slider("Decade", options=sorted(medals["decade"].unique()), value=2020, format_func=lambda d: f"{d}s")
    season_choice = right.segmented_control("Games", ["Both", "Summer", "Winter"], default="Both", key="map_season") or "Both"
    seasons = ["Summer", "Winter"] if season_choice == "Both" else [season_choice]
    chosen = medals[(medals["decade"] == decade) & medals["season"].isin(seasons)]

    if chosen.empty:
        st.info(f"There were no {season_choice} Games in the {decade}s. The first Winter Games were held in 1924.")
    else:
        total = chosen["total"].sum()
        by_region = chosen.groupby("region")["total"].sum().reindex(REGIONS).fillna(0) / total * 100
        by_team = chosen.groupby("country")["total"].sum().nlargest(8) / total * 100
        what = "medals" if season_choice == "Both" else f"{season_choice} medals"

        map_col, bar_col = st.columns([2.1, 1], gap="large")
        with map_col:
            d = map_medals[(map_medals["decade"] == decade) & map_medals["season"].isin(seasons)]
            d = d.groupby("iso")["total"].sum() / total * 100
            d = d[d > 0]
            step = pd.cut(d, [s[0] for s in STEPS] + [101], labels=False, right=False)
            scale = [p for i, s in enumerate(STEPS) for p in ([i / len(STEPS), s[1]], [(i + 1) / len(STEPS), s[1]])]
            fig = go.Figure(go.Choropleth(
                locations=d.index, z=step, zmin=-0.5, zmax=len(STEPS) - 0.5, colorscale=scale, showscale=False,
                marker_line=dict(color="white", width=0.5), customdata=d,
                hovertemplate="%{location}: %{customdata:.1f}% of medals<extra></extra>"))
            fig.update_geos(projection_type="natural earth", showframe=False, showcoastlines=False, showcountries=False,
                            showland=True, landcolor="#DDDDDD", bgcolor="white", lataxis_range=[-56, 80])
            fig.update_layout(dragmode=False)
            leader = by_region.idxmax()
            key = " ".join(f"<span style='white-space:nowrap'><span style='color:{c}'>■</span> {t}</span>"
                           for c, t in [("#DDDDDD", "none")] + [(s[1], s[2]) for s in STEPS])
            show(fig, f"In the {decade}s, {'the ' if leader == 'Americas' else ''}{leader} won {by_region[leader]:.0f}% of all {what}",
                 f"Share of medals: {key}", height=430, left=0, right=0, top=5, bottom=5)
        with bar_col:
            bars = by_team[::-1]
            fig = go.Figure(go.Bar(x=bars, y=bars.index, orientation="h", width=0.6, hoverinfo="skip",
                                   marker_color=[GREY] * (len(bars) - 1) + [HIGHLIGHT]))
            for name, v in bars.items():
                top_team = name == bars.index[-1]
                label(fig, v, name, f"<b>{v:.0f}%</b>" if top_team else f"{v:.0f}%", color=HIGHLIGHT if top_team else TEXT,
                      xanchor="left", xshift=5)
            fig.update_xaxes(showticklabels=False, range=[0, bars.max() * 1.18])
            fig.update_yaxes(tickfont_color=INK, automargin=True)
            show(fig, f"{bars.index[-1]} led with {bars.iloc[-1]:.0f}%", "Teams with the largest share of medals", height=430, bottom=10)

        trend = medals[medals["season"].isin(seasons)].groupby(["decade", "region"])["total"].sum().unstack()
        trend = trend.reindex(columns=[*REGIONS, "No region"]).fillna(0)      # no African team has won a Winter medal
        trend = (trend.div(trend.sum(axis=1), axis=0) * 100)[REGIONS]
        fig = go.Figure()
        for region in sorted(REGIONS, key=lambda r: r == "Asia"):
            focus = region == "Asia"
            fig.add_scatter(x=trend.index, y=trend[region], mode="lines", line=dict(color=HIGHLIGHT if focus else GREY, width=3.5 if focus else 1.8),
                            hovertemplate=region + ", %{x}s: %{y:.0f}%<extra></extra>")
        # End labels, pushed apart where lines end close together
        top, floor = max(20, trend.max().max()), -2.0
        for region, value in trend.iloc[-1].sort_values().items():
            focus = region == "Asia"
            y_pos = max(value, floor)
            floor = y_pos + top * 0.085
            text = f"{region} {value:.0f}%"
            label(fig, trend.index[-1], y_pos, f"<b>{text}</b>" if focus else text, color=HIGHLIGHT if focus else DARK_GREY, xanchor="left", xshift=8)
        fig.add_vline(x=decade, line=dict(color=LIGHT, width=8), layer="below")
        percent_axis(fig, top, 20)
        fig.update_xaxes(tickvals=list(trend.index)[::2], ticktext=[f"{d}s" for d in list(trend.index)[::2]],
                         range=[trend.index[0] - 2, trend.index[-1] + 1])
        show(fig, f"Asia's share of {what} grew from {trend['Asia'].loc[1960]:.0f}% in the 1960s to {trend['Asia'].iloc[-1]:.0f}% in the 2020s",
             "Share of medals by region. The grey band marks the decade shown on the map", height=300, left=45, right=110)

    st.caption("Medals of former states are shown on all of today's countries that belonged to them, for example all 15 former Soviet republics. "
               "The regional shares count them for Europe. The 2020s cover 2020 to 2026.")


# ---------- Gender ----------

with gender_tab:
    st.markdown("**Choose a sport and a region to see how far they are from gender parity.**")
    a, b, c = st.columns(3)
    season = a.segmented_control("Games", ["Summer", "Winter"], default="Summer", key="gender_season") or "Summer"
    in_season = gender[gender["season"] == season]
    latest = in_season["year"].max()
    # Sports on the latest programme with some history; artistic swimming is left out because all its competitors are women
    history_length = in_season[in_season["region"] == "All regions"].groupby("sport")["year"].nunique()
    current = set(in_season.loc[in_season["year"] == latest, "sport"])
    sports = sorted(s for s in current - {"All sports", "Synchronized Swimming"} if history_length[s] >= 5)
    sport = b.selectbox("Sport", ["All sports", *sports], key=f"sport_{season}")
    region = c.selectbox("Region", ["All regions", *REGIONS])

    base = in_season[(in_season["sport"] == "All sports") & (in_season["region"] == "All regions")].set_index("year")["share"]
    enough = in_season[in_season["competitors"] >= 10]       # tiny groups jump up and down by chance
    pick = enough[(enough["sport"] == sport) & (enough["region"] == region)].set_index("year")
    who = sport + ("" if region == "All regions" else f" in {'the ' if region == 'Americas' else ''}{region}")
    is_base = sport == "All sports" and region == "All regions"

    line_col, bar_col = st.columns([1.7, 1], gap="large")
    with line_col:
        if pick.empty:
            st.info(f"{who}: never more than 10 competitors at one Games, too few to show a share.")
        else:
            years = base.index                                # keep gaps for Games the sport missed
            line = pick["share"].reindex(years)
            fig = go.Figure()
            if not is_base:
                fig.add_scatter(x=years, y=base, mode="lines", line=dict(color=GREY, width=2), hovertemplate="All athletes, %{x}: %{y:.0f}%<extra></extra>")
            fig.add_scatter(x=years, y=line, mode="lines+markers", line=dict(color=HIGHLIGHT, width=3), marker=dict(size=6),
                            customdata=pick["competitors"].reindex(years),
                            hovertemplate=who + ", %{x}<br>Women: %{y:.0f}% of %{customdata} competitors<extra></extra>")
            fig.add_hline(y=50, line=dict(color=LIGHT, width=1.5), layer="below")
            label(fig, years[0], 50, "50%: equal numbers", color=DARK_GREY, size=12, xanchor="left", yshift=9)
            end_year, end = line.last_valid_index(), line.dropna().iloc[-1]
            close = not is_base and end_year == years[-1] and abs(end - base.iloc[-1]) < 6
            up = end >= base.iloc[-1]
            label(fig, end_year, end, f"<b>{end:.0f}%</b>", color=HIGHLIGHT, size=15, xanchor="left", xshift=8, yshift=(9 if up else -9) if close else 0)
            if not is_base:
                label(fig, years[-1], base.iloc[-1], f"All {base.iloc[-1]:.0f}%", color=DARK_GREY, xanchor="left", xshift=8, yshift=(-9 if up else 9) if close else 0)
            percent_axis(fig, max(60, line.max()), 20)
            fig.update_xaxes(range=[years[0] - 3, years[-1] + 2])
            reached = line[line >= PARITY]
            if sport == "All sports":
                group = "" if region == "All regions" else f" from {'the ' if region == 'Americas' else ''}{region}"
                title = f"Women made up {end:.0f}% of {season} athletes{group} in {end_year}" + (f", up from {line[1988]:.0f}% in 1988" if pd.notna(line[1988]) else "")
            elif len(reached):
                title = f"{who} first reached parity in {reached.index[0]}"
            else:
                title = f"{who} has never reached parity; it stood at {end:.0f}% in {end_year}"
            show(fig, title,
                 f"Women's share of competitors: {colored(who)}" + ("" if is_base else f" and {colored('all athletes', DARK_GREY)}")
                 + f". Parity = at least {PARITY}%", height=380, left=45, right=70)
    with bar_col:
        now = enough[(enough["sport"] == sport) & (enough["region"] != "All regions")]
        now = now[now["year"] == now["year"].max()] if len(now) else now
        if now.empty:
            st.info("Not enough competitors to compare regions for this sport.")
        else:
            bars = now.set_index("region")["share"].sort_values()
            focus = region if region in bars.index else bars.index[0]
            fig = go.Figure(go.Bar(x=bars, y=bars.index, orientation="h", width=0.55, customdata=now.set_index("region")["competitors"].reindex(bars.index),
                                   marker_color=[HIGHLIGHT if r == focus else GREY for r in bars.index],
                                   hovertemplate="%{y}: %{x:.0f}% of %{customdata} competitors<extra></extra>"))
            for name, v in bars.items():
                label(fig, v, name, f"<b>{v:.0f}%</b>" if name == focus else f"{v:.0f}%", color=HIGHLIGHT if name == focus else TEXT, xanchor="left", xshift=5)
            fig.update_xaxes(showticklabels=False, range=[0, max(60, bars.max() * 1.18)])
            fig.update_yaxes(tickfont_color=INK, automargin=True)
            place = bars.rank(ascending=False, method="min")[focus]
            title = (f"{focus} has the lowest share of women" if focus == bars.index[0] and len(bars) > 1 else
                     f"{focus} has the highest share of women" if place == 1 else f"{focus} ranks {place:.0f} of {len(bars)} regions")
            show(fig, title, f"{sport}, {season} {now['year'].iloc[0]}. Regions with at least 10 competitors", height=380, bottom=10)

    st.divider()
    grid = enough[enough["sport"].isin(sports) & (enough["region"] == region) & (enough["year"] >= 1900)].pivot(index="sport", columns="year", values="share")
    first = grid.ge(PARITY).idxmax(axis=1).where(grid.ge(PARITY).any(axis=1))
    last = grid.ffill(axis=1).iloc[:, -1]
    grid = grid.loc[pd.DataFrame({"f": first.fillna(9999), "l": -last}).sort_values(["f", "l"]).index]
    cut = PARITY / 100
    x = [str(y) for y in grid.columns]
    fig = go.Figure(go.Heatmap(z=grid.values, x=x, y=list(grid.index), zmin=0, zmax=100, showscale=False, xgap=2, ygap=2, hoverongaps=False,
                               colorscale=[[0, "#F0F0F0"], [cut, "#8C8C8C"], [cut, HIGHLIGHT], [1, HIGHLIGHT]],
                               hovertemplate="%{y}, %{x}<br>Women: %{z:.0f}% of competitors<extra></extra>"))
    for s in grid.index:
        known = pd.notna(first[s])
        label(fig, 1.005, s, f"<b>{first[s]:.0f}</b>" if known else f"not yet ({last[s]:.0f}%)", color=HIGHLIGHT if known else TEXT, xref="paper", xanchor="left")
    fig.update_yaxes(autorange="reversed", tickvals=list(grid.index), tickfont_color=INK, automargin=True,
                     ticktext=[f"<b>{s}</b>" if s == sport else s for s in grid.index])
    shown = [v for v in x if int(v) % 20 == 0 and int(v) < int(x[-1]) - 8] + [x[-1]] if season == "Summer" else x[::4]
    fig.update_xaxes(type="category", tickangle=0, tickvals=shown)
    never = int(first.loc[grid.index].isna().sum())
    where = "" if region == "All regions" else f" in {region}"
    show(fig, f"{len(grid) - never} of {len(grid)} {season} sports have reached gender parity{where}" + ("" if never == 0 else f", {never} {'has' if never == 1 else 'have'} not"),
         f"Darker grey = higher share of women, {colored(f'orange = parity (at least {PARITY}%)')}, blank = not held or under 10 competitors. "
         "The year on the right is the first Games at parity", height=70 + 27 * len(grid), right=105)
    st.caption("Each athlete counts once per sport and Games. About one in ten athletes in 2020–2026 has no country in the data; they count for \"All regions\" only.")


# ---------- Medals by country ----------

with medals_tab:
    st.markdown("**Choose a country to see its medal history and what happened when it hosted.**")
    names = history[history["total"] > 0].groupby("lineage").agg(name=("name", "first"), total=("total", "sum"))
    names = names.drop(index=["MIX"], errors="ignore").sort_values("name")["name"]
    a, b, p, c = st.columns([1.2, 0.8, 0.9, 1.4])
    team = a.selectbox("Country", names.index, index=list(names.index).index("GBR"), format_func=names.get)
    options = [s for s in ["Summer", "Winter"] if history.loc[(history["lineage"] == team) & (history["season"] == s), "total"].sum() > 0]
    season = b.segmented_control("Games", options, default=options[0], key=f"medal_season_{'_'.join(options)}") or options[0]
    period = p.segmented_control("Chart shows", ["Since 1948", "All Games"], default="Since 1948", key="period",
                                 help="Before 1948 so few teams travelled that hosts won up to 89% of all medals") or "Since 1948"
    rivals = c.multiselect("Compare with (up to 3)", [t for t in names.index if t != team], format_func=names.get, max_selections=3)

    of_season = history[history["season"] == season]
    all_years = sorted(of_season["year"].unique())
    own = of_season[of_season["lineage"] == team].set_index("year")
    hosted = own[own["hosted"].notna()]
    best = own["rank"].min()
    best_year = own.index[own["rank"] == best][-1]

    cols = st.columns(4)
    cols[0].metric(f"{season} medals", f"{own['total'].sum():,}", f"{own['gold'].sum()} gold", delta_color="off", delta_arrow="off")
    cols[1].metric("Best rank by total medals", f"{best:.0f}", f"most recently in {best_year}", delta_color="off", delta_arrow="off")
    cols[2].metric("Games attended", f"{len(own)} of {len(all_years)}", f"first in {own.index.min()}", delta_color="off", delta_arrow="off")
    cols[3].metric(f"{season} Games hosted", len(hosted), ", ".join(f"{h.hosted} {y}" for y, h in hosted.iterrows()) or "none yet", delta_color="off", delta_arrow="off")

    start = 1948 if period == "Since 1948" else all_years[0]
    all_years = [y for y in all_years if y >= start]
    shown_hosted = hosted[hosted.index >= start]
    line = own["share"].reindex(all_years)
    fig = go.Figure()
    ends = [(team, line)]
    for r in rivals:
        other = of_season[of_season["lineage"] == r].set_index("year")["share"].reindex(all_years)
        ends.append((r, other))
        fig.add_scatter(x=all_years, y=other, mode="lines", line=dict(color=GREY, width=2), hovertemplate=names[r] + ", %{x}: %{y:.1f}%<extra></extra>")
    fig.add_scatter(x=all_years, y=line, mode="lines+markers", line=dict(color=HIGHLIGHT, width=3), marker=dict(size=5),
                    customdata=own[["total", "gold", "rank"]].reindex(all_years).fillna(0),
                    hovertemplate=names[team] + ", %{x}<br>%{y:.1f}% of medals (%{customdata[0]:.0f}, %{customdata[1]:.0f} gold)<extra></extra>")
    fig.add_scatter(x=shown_hosted.index, y=shown_hosted["share"], mode="markers", marker=dict(color="white", size=13, line=dict(color=HIGHLIGHT, width=3)), hoverinfo="skip")
    for y, h in shown_hosted.iterrows():
        label(fig, y, h["share"], f"<b>{h['hosted']}<br>{y}</b>", color=HIGHLIGHT, size=12, yanchor="bottom", yshift=9)
    if line.notna().sum() == 0:
        st.info(f"{names[team]} has not competed since 1948. Choose \"All Games\" to see its results.")
    else:
        # End labels, pushed apart where lines end close together
        top = max(l.max() for _, l in ends if l.notna().any())
        ends = sorted((l.dropna().iloc[-1], l.last_valid_index(), t) for t, l in ends if l.notna().any())
        floor = -1.0
        for value, year, t in ends:
            y_pos = max(value, floor)
            floor = y_pos + top * 0.075
            label(fig, year, y_pos, f"<b>{names[t]}</b>" if t == team else names[t], color=HIGHLIGHT if t == team else DARK_GREY, xanchor="left", xshift=11)
        step = next(s for s in (1, 2, 5, 10, 20) if top / s <= 6)
        percent_axis(fig, max(top * 1.12, step), step)
        fig.update_xaxes(range=[all_years[0] - 2, all_years[-1] + 1])
        last_year = line.last_valid_index()
        recent, peak_year = line[last_year], line.idxmax()
        since = " since 1948" if period == "Since 1948" else ""
        if line.max() == 0:
            title = f"{names[team]} has won no {season} medals{since}"
        elif recent == 0:
            title = f"{names[team]} won no {season} medals in {last_year}, after a peak of {line.max():.1f}% in {peak_year}"
        elif peak_year == last_year:
            title = f"{names[team]} won {recent:.1f}% of {season} medals in {last_year}, its best result{since}"
        else:
            title = f"{names[team]} won {recent:.1f}% of {season} medals in {last_year}, after a peak of {line.max():.1f}% in {peak_year}"
        show(fig, title, f"Share of all medals at each Games. {colored('Circles')} mark Games hosted; gaps are Games the team did not attend",
             height=430, left=45, right=170)

    st.divider()
    every = boosts[(boosts["lineage"] == team) & (boosts["season"] == season)]
    mine = every[every["year"] >= start]
    typical = boosts[(boosts["season"] == season) & (boosts["year"] >= 1948) & boosts["away"].notna()]
    gain = ((typical["home"] / typical["away"]).median() - 1) * 100
    host_col, table_col = st.columns([1.3, 1], gap="large")
    with host_col:
        if mine.empty:
            st.markdown(f"**{names[team]} has {'never' if every.empty else 'not'} hosted the {season} Games{'' if every.empty else ' since 1948'}.**")
            st.markdown(f"A typical {season} host since 1948 raised its share of medals by **{gain:.0f}%** compared with the Games before and after. "
                        f"Hosts to explore: {', '.join(sorted(set(names[t] for t in typical['lineage'])))}.")
        else:
            fig = go.Figure()
            biggest = mine[["before", "after", "home"]].max().max()
            order = [f"{m.city} {m.year}" for m in mine.itertuples()][::-1]
            for m in mine.itertuples():
                row = f"{m.city} {m.year}"
                points = {"Before": m.before, "After": m.after}
                known = [v for v in [*points.values(), m.home] if pd.notna(v)]
                fig.add_scatter(x=[min(known), max(known)], y=[row, row], mode="lines", line=dict(color=LIGHT, width=3), hoverinfo="skip")
                for name, v in points.items():
                    if pd.notna(v):
                        fig.add_scatter(x=[v], y=[row], mode="markers", marker=dict(color=GREY, size=11), hovertemplate=f"{name}: {v:.1f}%<extra></extra>")
                # Grey labels go below the line, the home label above, so they never touch
                if pd.notna(m.away) and abs(m.before - m.after) < biggest * 0.16:
                    label(fig, m.away, row, "before, after" if m.before <= m.after else "after, before", color=DARK_GREY, size=12, yshift=-16)
                else:
                    for name, v in points.items():
                        if pd.notna(v):
                            label(fig, v, row, name.lower(), color=DARK_GREY, size=12, yshift=-16)
                fig.add_scatter(x=[m.home], y=[row], mode="markers", marker=dict(color=HIGHLIGHT, size=13), hovertemplate=f"At home: {m.home:.1f}%<extra></extra>")
                label(fig, m.home, row, f"<b>at home {m.home:.1f}%</b>", color=HIGHLIGHT, yshift=17)
            fig.update_yaxes(categoryorder="array", categoryarray=order, tickfont_color=INK, automargin=True, range=[-0.6, len(order) - 0.4])
            fig.update_xaxes(range=[-biggest * 0.08, biggest * 1.15], ticksuffix="%", nticks=6)
            complete = mine[mine["away"].notna()]
            wins = int((complete["home"] > complete["away"]).sum())
            if len(complete):
                usual = "its average before and after"
                if len(complete) == 1:
                    title = f"{names[team]} did {'better' if wins else 'no better'} at home than {usual}"
                elif wins == len(complete):
                    title = f"{names[team]} beat {usual} every time it hosted"
                else:
                    title = f"{names[team]} beat {usual} at {wins} of {len(complete)} home Games"
            else:
                m = mine.iloc[-1]
                side, other = ("before", m["before"]) if pd.notna(m["before"]) else ("after", m["after"])
                title = f"{names[team]} won {m['home']:.1f}% of medals at home in {m['year']}, against {other:.1f}% at the Games {side}"
            show(fig, title, f"Share of {season} medals {colored('at home')} and at the {colored('Games before and after', DARK_GREY)}. "
                 f"The typical host since 1948 gained {gain:.0f}%", height=95 + 85 * len(order), bottom=30)
    with table_col:
        st.markdown(f"**All {season} results of {names[team]}**")
        table = own.sort_index(ascending=False).reset_index()[["year", "rank", "gold", "silver", "bronze", "total", "hosted"]]
        table["hosted"] = table["hosted"].fillna("")
        st.dataframe(table, hide_index=True, width="stretch", height=300, column_config={
            "year": st.column_config.NumberColumn("Year", format="%d"), "rank": st.column_config.NumberColumn("Rank", format="%d"),
            "gold": "Gold", "silver": "Silver", "bronze": "Bronze", "total": "Total", "hosted": "Host city"})
    st.caption("Germany includes the united team (1956–1964) and West Germany (1968–1988) but not East Germany, which has its own entry. Russia includes the Soviet Union, the Unified Team of 1992 "
               "and the 2018–2022 teams. The unofficial 1906 Games are left out.")

st.divider()
st.caption("Data: R package olympicAthletes 0.5.10 by Chester Ismay (CC BY 4.0), based on sports-reference.com and olympedia.org.")
