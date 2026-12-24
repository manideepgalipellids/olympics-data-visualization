"""Download the olympicAthletes data from CRAN and save it as CSV (no R needed).

Usage:  pip install pandas requests rdata
        python get_olympics_data.py

Writes data/olympic_athletes.csv, data/medal_table.csv, data/editions.csv
and data/SOURCE.txt next to this script.
"""
import io
import tarfile
from datetime import date
from pathlib import Path

import pandas as pd
import rdata
import requests

VERSION = "0.5.10"  # pinned, so everyone who runs this gets the same data
FILE = f"olympicAthletes_{VERSION}.tar.gz"
URLS = [
    f"https://cran.r-project.org/src/contrib/{FILE}",
    # CRAN moves a version here once a newer one is released
    f"https://cran.r-project.org/src/contrib/Archive/olympicAthletes/{FILE}",
]
TABLES = ["olympic_athletes", "medal_table", "editions"]
NEW_GAMES = ["2018 Winter", "2020 Summer", "2022 Winter", "2024 Summer", "2026 Winter"]
OUT = Path(__file__).resolve().parent / "data"


def download():
    for url in URLS:
        response = requests.get(url, timeout=60)
        if response.ok:
            return url, response.content
    raise SystemExit(f"Could not download {FILE} from CRAN")


def main():
    OUT.mkdir(exist_ok=True)
    url, content = download()
    tables = {}
    with tarfile.open(fileobj=io.BytesIO(content)) as tar:
        for name in TABLES:
            raw = tar.extractfile(f"olympicAthletes/data/{name}.rda").read()
            tables[name] = rdata.conversion.convert(rdata.parser.parse_data(raw))[name]

    # R stores dates as days since 1970-01-01
    for col in ["opening_ceremony", "closing_ceremony"]:
        values = tables["editions"][col]
        if pd.api.types.is_numeric_dtype(values):
            tables["editions"][col] = pd.to_datetime(values, unit="D").dt.date

    for name, df in tables.items():
        df.to_csv(OUT / f"{name}.csv", index=False)
        print(f"{name}: {len(df):,} rows, {df.shape[1]} columns")

    (OUT / "SOURCE.txt").write_text(
        f"R package olympicAthletes {VERSION} by Chester Ismay, licence CC BY 4.0\n"
        f"{url}\nDownloaded {date.today()}\n"
        "1896-2016: rgriff23/Olympic_history (sports-reference.com)\n"
        "2018-2026: olympedia.org\n", encoding="utf-8")

    missing = set(NEW_GAMES) - set(tables["olympic_athletes"]["games"])
    if missing:
        raise SystemExit(f"Missing Games: {sorted(missing)}")
    print("All five post-2016 Games are present.")


if __name__ == "__main__":
    main()
