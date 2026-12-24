"""Build slides/olympics_slides.pdf from the notebook's own charts.

Run from the project folder:  python slides/build_slides.py
Needs the packages in requirements.txt plus kaleido, and Google Chrome.
"""
import base64
import contextlib
import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import nbformat
import plotly.graph_objects as go
import plotly.io as pio

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "slides"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
LIVE = "olympics-data-visualization.streamlit.app"
REPO = "github.com/manideepgalipellids/olympics-data-visualization"
NAME = "<b>Galipelli Manideep</b><br>"      # shown on the title slide


def notebook_figures():
    """Run the notebook's code and collect every chart it shows, in order."""
    figures = []
    original, go.Figure.show = go.Figure.show, lambda self, *a, **k: figures.append(self)
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    scope = {}
    with contextlib.redirect_stdout(io.StringIO()):
        for cell in nbformat.read(ROOT / "notebook/olympics_analysis.ipynb", 4).cells:
            if cell.cell_type == "code":
                exec(cell.source, scope)
    go.Figure.show = original
    return figures


def for_slide(fig, width, height, **margin):
    """Same chart, without its title block: the slide has its own title, subtitle and source."""
    fig = go.Figure(fig)
    fig.layout.annotations = fig.layout.annotations[:-3]
    fig.update_layout(width=width, height=height, margin=margin)
    return fig


def image(data, kind):
    return f"data:image/{kind};base64,{base64.b64encode(data).decode()}"


def o(text):
    return f"<b class='o'>{text}</b>"


# ---------- Charts ----------
f = notebook_figures()
SIZES = {   # name: (position in notebook, width, height, margins)
    "q1": (2, 950, 610, dict(l=125, r=115, t=24, b=28)),
    "q2": (3, 760, 480, dict(l=45, r=115, t=10, b=30)),
    "q4": (5, 800, 510, dict(l=45, r=20, t=75, b=72)),
    "q5": (6, 860, 590, dict(l=135, r=20, t=32, b=30)),
    "q6": (7, 760, 490, dict(l=75, r=30, t=10, b=50)),
    "q8": (8, 800, 520, dict(l=125, r=115, t=10, b=30)),
    "q10": (10, 960, 590, dict(l=20, r=20, t=10, b=30)),
}
figs = [for_slide(f[i], w, h, **m) for i, w, h, m in SIZES.values()]
CHARTS = dict(zip(SIZES, figs))
# The slides are smaller than the notebook charts, so a few labels need more room
for text, shift in {"Oceania 51%": 25, "Americas 49%": 10, "Europe 48%": -5, "Asia 48%": -20}.items():
    CHARTS["q2"].update_annotations(yshift=shift, selector=dict(text=text))
CHARTS["q6"].layout.annotations = [a for a in CHARTS["q6"].layout.annotations
                                   if a.text not in ("Great Britain 2012", "Soviet Union 1980")]
with tempfile.TemporaryDirectory() as tmp:
    paths = [Path(tmp) / f"{name}.svg" for name in SIZES]
    pio.write_images(figs, paths)
    CHART = {name: image(p.read_bytes(), "svg+xml") for name, p in zip(SIZES, paths)}
SHOT = {n: image((OUT / f"dashboard_{n}.png").read_bytes(), "png") for n in ["overview", "gender", "medals"]}


# ---------- Slides ----------
SOURCE = "Source: olympicAthletes R package (sports-reference.com, olympedia.org)."
slides = []


def slide(body, kind="", source=""):
    number = len(slides) + 1
    foot = "" if kind == "cover" else f"<footer><span>{source}</span><span>{number}</span></footer>"
    slides.append(f"<section class='{kind}'>{body}{foot}</section>")


def chart_slide(part, title, how, chart, number, meaning, points, note=""):
    items = "".join(f"<li>{p}</li>" for p in points)
    slide(f"""<div class='part'>{part}</div><h1>{title}</h1><p class='how'>{how}</p>
      <div class='main'><div class='chart'><img src='{CHART[chart]}'></div>
      <aside><div class='big'>{number}</div><div class='meaning'>{meaning}</div><ul>{items}</ul></aside></div>""",
          source=f"{SOURCE} {note}")


slide(f"""<div class='cover-in'><h1>Olympic Participation<br>and <span class='o'>Performance</span></h1>
  <p class='q'>A Data Visualization Analysis</p>
  <p>Who gets to compete, and who gets to win?<br>130 years of the Olympic Games, from Athens 1896 to Milan-Cortina 2026</p>
  <p class='small'>{NAME}Final individual project<br>Data Visualization, Winter 2026/27</p></div>""", "cover")

slide(f"""<div class='part'>The data</div><h1>One dataset covers 130 years, but it needed careful cleaning</h1>
  <div class='three'><div><div class='big ink'>154,641</div>athletes</div><div><div class='big ink'>55</div>Games: 30 Summer, 25 Winter</div>
  <div><div class='big o'>476</div>head coaches wrongly listed as athletes, found and removed</div></div>
  <div class='two'><div><h2>What I changed</h2><ul>
  <li>Removed the coaches: women's volleyball in Paris seemed to include 12 men</li>
  <li>Left out the unofficial 1906 Games and the art competitions</li>
  <li>Joined direct successors only, such as the Soviet Union and Russia. East Germany stays separate</li></ul></div>
  <div><h2>What the data cannot do</h2><ul>
  <li>Relays, doubles and crews have no athlete medals from 2018 on, so some questions stop at 2016</li>
  <li>About one in ten athletes since 2020 has no country</li>
  <li>Heights are only reliable from 1960 to 2016</li></ul></div></div>""", source=SOURCE)

ONE, TWO = "Who gets to compete?", "Who gets to win?"

chart_slide(ONE, "Almost half of athletes are women, but most sports got there only after 1990",
            f"Women's share of competitors by sport. <b>Darker grey = higher share</b>, {o('orange = parity (at least 48%)')}, blank = not held",
            "q1", "49%", "women in Paris 2024, up from 26% in 1988 and 2% in 1900",
            ["22 of 29 Summer sports reached parity only after 1990", "Six sports got there together at Tokyo 2020",
             "Not yet: water polo, football, equestrian and wrestling"], "Sports on the 2024 programme with at least five Games.")

chart_slide(ONE, "Africa caught up fast until 2012, but is still behind the other regions",
            f"Women's share of Summer athletes from {o('Africa')} and from the <b>other four regions</b>",
            "q2", "44%", "of African athletes in Paris were women, against 48–51% elsewhere",
            ["In 1988, Africa was 15 points below the average of the other regions", "Since 2012 the gap has stayed at about 6 to 8 points",
             "Africa passed 40% women in 2020; Asia and Oceania did in 2000"], "About one in ten athletes in 2020 and 2024 has no country and is left out.")

chart_slide(ONE, "Boycotts cut the Games from 121 to 80 teams, and each hit different regions",
            f"National teams at the Summer Games, and the share of regular teams {o('missing at each boycotted Games')}",
            "q4", "48%", "of the medals in 1976 had gone to the 10 teams missing in 1984",
            ["1976: 29 regular teams missing, mostly African", "1980: 52 missing, the widest boycott",
             "1984: only 10 missing, but among the strongest. Counting teams alone hides this"],
            "Regulars = the 113 teams that competed in both 1972 and 1988.")

chart_slide(TWO, "Hosting pays off: 35 of 39 hosts won a larger share of medals at home",
            f"Share of all medals {o('when hosting')} and on <b>average at the Games before and after</b>, hosts since 1948",
            "q5", "+33%", "typical boost for a Summer host;<br>+64% for a Winter host",
            ["18 of 19 Summer hosts and 17 of 20 Winter hosts did better", "In points it is modest: +1.3 in Summer, +2.7 in Winter",
             "Canada 1976 is the only Summer host that did worse"], "Typical = median. *Hit by boycotts; without them the typical Summer boost is 27%.")

chart_slide(TWO, "But hosts win more mainly because they send more athletes",
            "Each dot is a host since 1948. Win rate = share of medals divided by share of athletes",
            "q6", "33 of 33", "hosts had a larger share of the athletes at home",
            ["The share of athletes was typically about 50% larger", "Only 15 of 33 also won more per athlete",
             "A likely reason: hosts get extra places in sports they are weaker in"], "Hosts whose next Games were in 2016 or earlier.")

chart_slide(TWO, "The Eastern bloc held 5 of the top 10 places in 1988; since 1996, only Russia",
            f"Rank by total medals at the Summer Games: {o('Eastern bloc countries')} and <b>everyone else</b> in the top 12",
            "q8", "7th to 2nd", "China's rise from 1988 to 2024",
            ["The United States has been first at every Summer Games since 1996", "Great Britain climbed from 9th to 3rd",
             "Russia is missing in 2024 because it was banned, not because it won too little"], "Ties broken by gold medals.")

chart_slide(TWO, "Men's sports now pick different bodies: the height gap grew from 20 to 32 cm",
            f"Average height of male athletes in 19 Summer sports, with the {o('tallest and shortest')} sport marked",
            "q10", "+12 cm", "basketball players since 1960, while gymnasts stayed at 168 cm",
            ["In 1960, the sport explained 35% of the height differences between men; in 2016, 50%",
             "Most of the change was complete by 2000", "In the six women's sports I could compare, there is no such lasting trend"], "1960–2016, when most heights are recorded.")

slide(f"""<div class='part'>The dashboard</div><h1>The dashboard lets anyone explore the story by decade, sport and country</h1>
  <div class='main dash'><img class='shot' src='{SHOT['overview']}'>
  <aside><h2>Overview tab</h2><ul><li>Four headline figures first</li><li>A medal map with a decade slider</li>
  <li>A switch for Summer and Winter</li><li>Titles change to state the finding for your selection</li></ul>
  <p class='link'>{LIVE}</p></aside></div>""", source="Screenshot of the live dashboard.")

slide(f"""<div class='part'>The dashboard</div><h1>Two more tabs answer &ldquo;what about my sport?&rdquo; and &ldquo;what about my country?&rdquo;</h1>
  <div class='pair'><figure><figcaption><b>Gender:</b> football has never reached parity<br><span>Filter by Games, sport and region. Grey shows all athletes for comparison</span></figcaption><img class='shot' src='{SHOT['gender']}'></figure>
  <figure><figcaption><b>Medals by country:</b> Japan's two best results were both in Tokyo<br><span>Host years are circled. Up to three other countries can be added</span></figcaption><img class='shot' src='{SHOT['medals']}'></figure></div>""",
      source="Screenshots of the live dashboard: football, and Japan at the Summer Games since 1948.")

slide(f"""<div class='part'>Conclusions</div><h1>Taking part opened up first. Winning is following, but more slowly</h1>
  <div class='three tall'><div><h2>Who gets to compete?</h2><div class='big ink'>2% to 49%</div><p>women among Summer athletes, 1900 to 2024.</p>
  <p>Teams grew from 59 in 1948 to 206, but Africa is still behind on women, and politics can undo progress quickly.</p></div>
  <div><h2>Who gets to win?</h2><div class='big ink'>45%</div><p>of Summer teams won a medal in 2024. It was 64% in 1948 and 33% in 1988.</p>
  <p>The Eastern bloc has gone from the top, yet more than half of all teams still go home without a medal.</p></div>
  <div><h2>What connects the two?</h2><div class='big o'>Being there</div><p>Hosts win more mainly because they send more athletes.</p>
  <p>Who is allowed and able to compete shapes who can win.</p></div></div>""", source=SOURCE)

slide(f"""<div class='part'>Links and limits</div><h1>Explore it yourself, and read it with care</h1>
  <div class='two links'><div><h2>Live dashboard</h2><p class='link'><a href='https://{LIVE}'>{LIVE}</a></p>
  <h2>Code, data and notebook</h2><p class='link'><a href='https://{REPO}'>{REPO}</a></p>
  <p>The notebook answers four more questions: women and medals, the medal map, medalists' age, and Winter against Summer.</p></div>
  <div><h2>Keep in mind</h2><ul><li>The charts show what goes together, not what causes it</li>
  <li>Parity at 48% is my choice. Any cut-off from 45% to 50% gives at most five sports at parity by 1990</li>
  <li>Joining the Soviet Union with Russia is also a choice: the Soviet team included 14 other republics</li>
  <li>Total medals count gold and bronze the same</li></ul></div></div>""",
      source="Data: olympicAthletes 0.5.10 by Chester Ismay (CC BY 4.0), based on sports-reference.com and olympedia.org.")

CSS = """
@page{size:1280px 720px;margin:0} *{box-sizing:border-box;margin:0;padding:0}
body{font-family:Arial,Helvetica,sans-serif;color:#222;-webkit-print-color-adjust:exact}
section{width:1280px;height:720px;padding:34px 56px 0;position:relative;overflow:hidden;break-after:page;display:flex;flex-direction:column}
figcaption span{color:#6B6B6B;font-size:15px;line-height:1.7}
section:last-child{break-after:auto}
.part{font-size:15px;color:#6B6B6B;margin-bottom:6px} h1{font-size:29px;line-height:1.2;letter-spacing:-.3px}
h2{font-size:19px;margin-bottom:10px} .how{font-size:16px;color:#555;margin-top:8px} .how b{color:#6B6B6B} .o,.how b.o{color:#D55E00}
.main{display:flex;gap:36px;flex:1;min-height:0;margin:14px 0 50px} .chart{width:840px;height:100%;display:flex;align-items:center}
.chart img{width:100%;height:100%;object-fit:contain;object-position:left center} aside{flex:1;align-self:center}
.big{font-size:52px;font-weight:700;color:#D55E00;line-height:1.05;white-space:nowrap} .big.ink{color:#222}
.meaning{font-size:18px;line-height:1.35;margin:8px 0 22px} ul{list-style:none} li{font-size:17px;line-height:1.38;color:#444;margin-bottom:13px;padding-left:16px;position:relative}
li:before{content:'';position:absolute;left:0;top:9px;width:6px;height:6px;background:#A6A6A6;border-radius:3px}
footer{position:absolute;left:56px;right:56px;bottom:18px;display:flex;justify-content:space-between;font-size:12px;color:#6B6B6B}
.cover{justify-content:center;padding-left:96px} .cover h1{font-size:66px;line-height:1.12;letter-spacing:-1.5px} .cover p{font-size:24px;color:#555;margin-top:30px} .cover p{line-height:1.45} .cover .q{font-size:30px;color:#222;margin-bottom:-14px} .cover .small{font-size:18px;line-height:1.5;margin-top:90px}
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:44px;margin-top:52px;font-size:19px;line-height:1.4;color:#444} .three .big{margin-bottom:8px}
.tall{margin-top:110px} .tall .big{font-size:44px;margin:6px 0 14px} .tall p{font-size:19px;line-height:1.45;margin-bottom:16px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:56px;margin-top:64px} .two li{font-size:19px} .two h2{font-size:21px} .links{margin-top:100px;grid-template-columns:1.15fr 1fr} .links p{font-size:18px;line-height:1.45;color:#444}
p.link{font-size:17px!important;color:#D55E00!important;font-weight:700;margin-bottom:34px;overflow-wrap:anywhere} .link a{color:inherit;text-decoration:none}
.shot{border:1px solid #D9D9D9;display:block} .dash .shot{height:100%;width:auto} aside .link{margin-top:26px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:28px;margin-top:44px} .pair img{width:100%} figcaption{font-size:18px;margin-bottom:12px;color:#444}
"""
html = f"<!doctype html><html lang='en'><meta charset='utf-8'><title>Olympic Participation and Performance: A Data Visualization Analysis</title><style>{CSS}</style><body>{''.join(slides)}</body></html>"
with tempfile.TemporaryDirectory() as tmp:
    page = Path(tmp) / "slides.html"
    page.write_text(html)
    subprocess.run([CHROME, "--headless=new", f"--user-data-dir={tmp}/profile", "--no-pdf-header-footer",
                    f"--print-to-pdf={OUT / 'olympics_slides.pdf'}", page.as_uri()], check=True, stderr=subprocess.DEVNULL, timeout=90)
print(len(slides), "slides written to slides/olympics_slides.pdf")
