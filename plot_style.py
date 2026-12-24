"""One Plotly style for every chart in the notebook and the dashboard.

Usage:
    from plot_style import HIGHLIGHT, GREY, finish, label
    fig = go.Figure(...)
    finish(fig, title="The takeaway", subtitle="How to read it", source="...")
"""
import plotly.graph_objects as go
import plotly.io as pio

# Vermillion comes from the Okabe-Ito palette, designed for colorblind readers.
# It also differs from the greys in hue, so it stands out for everyone.
HIGHLIGHT = "#D55E00"   # the one thing to look at
INK = "#222222"         # titles
TEXT = "#555555"        # subtitles, axis text, labels
GREY = "#A6A6A6"        # context marks
LIGHT = "#D9D9D9"       # connecting lines, axis lines
FONT = "Arial, Helvetica, sans-serif"

_axis = dict(showgrid=False, zeroline=False, showline=False, ticks="",
             tickfont=dict(size=13, color=TEXT), title_font=dict(size=13, color=TEXT))

pio.templates["olympics"] = go.layout.Template(layout=dict(
    font=dict(family=FONT, size=13, color=TEXT),
    paper_bgcolor="white", plot_bgcolor="white",
    colorway=[HIGHLIGHT, GREY],
    xaxis=_axis, yaxis=_axis,
    showlegend=False,
    hoverlabel=dict(bgcolor="white", bordercolor=LIGHT, font=dict(family=FONT, color=INK)),
))
pio.templates.default = "olympics"


def finish(fig, title, subtitle="", source="", width=1000, height=600,
           left=60, right=40, top=110, bottom=70):
    """Add the takeaway title, subtitle and source line in the same place every time."""
    fig.update_layout(template="olympics", width=width, height=height,
                      margin=dict(l=left, r=right, t=top, b=bottom))
    common = dict(xref="paper", yref="paper", showarrow=False, align="left",
                  xanchor="left", x=0, xshift=-left + 15)
    fig.add_annotation(text=f"<b>{title}</b>", y=1, yanchor="top", yshift=top - 12,
                       font=dict(size=21, color=INK), **common)
    if subtitle:
        fig.add_annotation(text=subtitle, y=1, yanchor="top", yshift=top - 42,
                           font=dict(size=14, color=TEXT), **common)
    if source:
        fig.add_annotation(text=source, y=0, yanchor="bottom", yshift=-bottom + 8,
                           font=dict(size=11, color="#767676"), **common)
    return fig


def label(fig, x, y, text, color=TEXT, size=13, **kwargs):
    """Write a direct label on the chart (used instead of a legend)."""
    fig.add_annotation(x=x, y=y, text=text, showarrow=False,
                       font=dict(size=size, color=color), **kwargs)
    return fig


def colored(text, color=HIGHLIGHT):
    """Color a word inside a title or subtitle, so it doubles as the legend."""
    return f"<span style='color:{color}'><b>{text}</b></span>"
