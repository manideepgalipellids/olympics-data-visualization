"""Export the notebook to HTML with interactive charts.

Usage:  python notebook/export_html.py   (after running the notebook)

A plain nbconvert would only show the saved pictures of the charts.
"""
from pathlib import Path

import nbformat
import plotly.graph_objects as go
from nbconvert import HTMLExporter

PLOTLY = "application/vnd.plotly.v1+json"
notebook = Path(__file__).with_name("olympics_analysis.ipynb")

nb = nbformat.read(notebook, as_version=4)
for cell in nb.cells:
    for output in cell.get("outputs", []):
        chart = output.get("data", {}).get(PLOTLY)
        if chart:
            fig = go.Figure(data=chart["data"], layout=chart["layout"])
            output["data"] = {"text/html": fig.to_html(full_html=False, include_plotlyjs="cdn")}

html, _ = HTMLExporter().from_notebook_node(nb, resources={"metadata": {"name": notebook.stem}})
notebook.with_suffix(".html").write_text(html, encoding="utf-8")
print("Saved", notebook.with_suffix(".html").name)
