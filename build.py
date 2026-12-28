#!/usr/bin/env python3
"""Build the ComplaintOdds site.

    python build.py              download the state files, then write the site to dist/
    python build.py --offline    reuse the files already in data/
    python build.py --preview    write a one-page preview to dist-preview/

The build stops without writing anything if a state file looks wrong, so a bad download
never replaces good pages.
"""
import argparse
import csv
import io
import json
import shutil
import sys
import time
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from odds import connecticut, texas
from odds.config import STATES, WINDOW_MONTHS
from odds.render import Site

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
BUILDERS = {"tx": texas.build, "ct": connecticut.build}
MIN_ROWS = {"tx": 40000, "ct": 20000}        # a download smaller than this is treated as broken
MIN_COMPLAINTS = {"tx": 20000, "ct": 3000}   # same, after parsing


def download(code):
    """Fetch one state's records from a little before the window opens. Retries, then gives up loudly."""
    since = date.today() - timedelta(days=31 * (WINDOW_MONTHS + 3))
    url = STATES[code]["csv_url"].format(since=since.isoformat())
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ComplaintOdds site builder"})
            with urllib.request.urlopen(req, timeout=300) as resp:
                body = resp.read()
            (DATA / f"{code}.csv").write_bytes(body)
            return
        except Exception as exc:        # network errors are retried, anything else surfaces on the last try
            last = exc
            time.sleep(5 * (attempt + 1))
    raise SystemExit(f"{code}: download failed: {last}")


def load(code):
    text = (DATA / f"{code}.csv").read_text(encoding="utf-8")
    rows = list(csv.DictReader(io.StringIO(text)))
    if len(rows) < MIN_ROWS[code]:
        raise SystemExit(f"{code}: only {len(rows)} rows, expected at least {MIN_ROWS[code]}")
    state = BUILDERS[code](rows)
    total = sum(ln["all"].n for ln in state["lines"].values())
    if total < MIN_COMPLAINTS[code] or not state["lines"]:
        raise SystemExit(f"{code}: only {total} complaints after parsing")
    if (date.today() - state["to"]).days > 120:
        raise SystemExit(f"{code}: newest record is {state['to']}, more than 120 days old")
    for ln in state["lines"].values():
        for key in state["metrics"]:
            if not 0 <= ln["all"].m[key] <= ln["all"].n:
                raise SystemExit(f"{code}/{ln['key']}: impossible count for {key}")
        if len(ln["companies"]) < 5:
            raise SystemExit(f"{code}/{ln['key']}: only {len(ln['companies'])} companies")
    return state


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", help="reuse data/*.csv instead of downloading")
    ap.add_argument("--preview", action="store_true", help="write a one-page preview to dist-preview/")
    args = ap.parse_args()
    DATA.mkdir(exist_ok=True)
    if not args.offline:
        for code in STATES:
            download(code)
    states = [load(code) for code in STATES]
    site = Site(states, date.today(), preview=args.preview)
    pages = site.build()

    out = ROOT / ("dist-preview" if args.preview else "dist")
    if out.exists():
        shutil.rmtree(out)
    for path, html in pages.items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")
    shutil.copytree(ROOT / "assets", out / "assets")
    if not args.preview:
        (out / ".nojekyll").write_text("", encoding="utf-8")      # the host serves the files as they are
        if (ROOT / "CNAME").exists():                             # the site's own domain, when it has one
            shutil.copy(ROOT / "CNAME", out / "CNAME")
        key_file = ROOT / "indexnow.key"                          # lets search engines accept our change notices
        if key_file.exists():
            key = key_file.read_text(encoding="utf-8").strip()
            (out / f"{key}.txt").write_text(key, encoding="utf-8")
        status = {"built": date.today().isoformat(), "states": {
            st["code"]: {"records_through": st["to"].isoformat(), "lines": {
                k: {"complaints": ln["all"].n, "companies": len(ln["companies"]),
                    st["primary"]: round(ln["all"].rate(st["primary"]), 2)} for k, ln in st["lines"].items()}}
            for st in states}}
        (ROOT / "status.json").write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
    for st in states:
        for ln in st["lines"].values():
            print(f"{st['name']:12} {ln['name']:15} {ln['all'].n:6,} complaints  {len(ln['companies']):3} companies  "
                  f"{len(ln['topic_pages']):2} topic pages  through {st['to']}")
    print(f"wrote {len(pages)} files to {out.name}/")


if __name__ == "__main__":
    sys.exit(main())
