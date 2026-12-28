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

from odds import connecticut, texas, texas_policies
from odds.config import SITE_URL, STATES, WINDOW_MONTHS
from odds.render import Site

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
BUILDERS = {"tx": texas.build, "ct": connecticut.build}
POLICIES = {"tx": texas_policies}            # states that also publish policy counts by company
MIN_ROWS = {"tx": 40000, "ct": 20000}        # a download smaller than this is treated as broken
MIN_COMPLAINTS = {"tx": 20000, "ct": 3000}   # same, after parsing
MIN_POLICY_ROWS = {"tx": 1500}               # same, for the policy file


def fetch(url, name, label):
    """Save one file to data/. Retries, then gives up loudly."""
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ComplaintOdds site builder"})
            with urllib.request.urlopen(req, timeout=300) as resp:
                body = resp.read()
            (DATA / name).write_bytes(body)
            return
        except Exception as exc:        # network errors are retried, anything else surfaces on the last try
            last = exc
            time.sleep(5 * (attempt + 1))
    raise SystemExit(f"{label}: download failed: {last}")


def download(code):
    """Fetch one state's records from a little before the window opens, and its policy counts if it has them."""
    since = date.today() - timedelta(days=31 * (WINDOW_MONTHS + 3))
    fetch(STATES[code]["csv_url"].format(since=since.isoformat()), f"{code}.csv", code)
    if code in POLICIES:
        fetch(STATES[code]["policies"]["csv_url"], f"{code}_policies.csv", f"{code} policies")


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
    if code in POLICIES:
        load_policies(code, state)
    return state


def load_policies(code, state):
    """Add the state's policy counts to its lines. The same rule holds: a file that looks wrong stops the build."""
    path = DATA / f"{code}_policies.csv"
    if not path.exists():
        raise SystemExit(f"{code} policies: {path.name} is not in data/. Run once without --offline.")
    rows = list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"))))
    if len(rows) < MIN_POLICY_ROWS[code]:
        raise SystemExit(f"{code} policies: only {len(rows)} rows, expected at least {MIN_POLICY_ROWS[code]}")
    missing = [f for f in POLICIES[code].FIELDS if f not in rows[0]]
    if missing:
        raise SystemExit(f"{code} policies: the file has no column named {', '.join(missing)}")
    POLICIES[code].attach(state, rows)
    for key in state["policies"]["lines"]:
        ln, where = state["lines"].get(key, {}), f"{code} policies/{key}"
        rates = ln.get("rates")
        if rates is None:
            raise SystemExit(f"{where}: no policy counts to compare")
        if state["to"].year - rates["year"] > 2:
            raise SystemExit(f"{where}: newest policy count is for {rates['year']}, too old")
        if not 0 < rates["complaints"] < rates["policies"] or len(rates["rows"]) < 10:
            raise SystemExit(f"{where}: impossible totals, or too few insurers to compare")
        if rates["matched"] * 2 < len(ln["companies"]):
            raise SystemExit(f"{where}: only {rates['matched']} of {len(ln['companies'])} companies found in the policy file")
        if rates["agree"] * 2 < rates["matched"]:       # the state's yearly count against our own from the complaint records
            raise SystemExit(f"{where}: the state's complaint counts agree with the complaint records for only "
                             f"{rates['agree']} of {rates['matched']} companies")


def last_published(offline):
    """What the live site says about its own pages: for each, a fingerprint of its content and the day it last changed.

    The build reads it so that a page whose content is the same keeps its date in the sitemap. The file is
    /page-dates.json on the live site, written by the build before this one. Offline, the copy saved in data/ is
    used. With neither, every page counts as changed today, which is right for a first publish.
    """
    saved = DATA / "page-dates.json"
    if not offline:
        try:
            req = urllib.request.Request(f"{SITE_URL}/page-dates.json", headers={"User-Agent": "ComplaintOdds site builder"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                saved.write_bytes(resp.read())
        except Exception as exc:        # not there yet, or the site cannot be reached: go on without it
            print(f"no page dates from the live site ({exc}); every page will be dated today")
            saved.unlink(missing_ok=True)
    try:
        dates = json.loads(saved.read_text(encoding="utf-8"))
        return dates if isinstance(dates, dict) else {}
    except (OSError, ValueError):
        return {}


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
    site = Site(states, date.today(), preview=args.preview, previous=None if args.preview else last_published(args.offline))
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
        for name in ("favicon.ico", "apple-touch-icon.png"):      # browsers look for these two at the top of the site
            shutil.copy(ROOT / "assets" / name, out / name)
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
        for st in states:
            for k, ln in st["lines"].items():
                if "rates" in ln:
                    status["states"][st["code"]]["lines"][k]["policy_year"] = ln["rates"]["year"]
                    status["states"][st["code"]]["lines"][k]["per_100k_policies"] = round(ln["rates"]["rate"], 2)
        (ROOT / "status.json").write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
        # The pages whose content changed since the last publish. The workflow tells search engines about these only.
        (ROOT / "changed-urls.txt").write_text("".join(f"{SITE_URL}/{p}\n" for p in site.changed), encoding="utf-8")
    for st in states:
        for ln in st["lines"].values():
            print(f"{st['name']:12} {ln['name']:15} {ln['all'].n:6,} complaints  {len(ln['companies']):3} companies  "
                  f"{len(ln['topic_pages']):2} topic pages  through {st['to']}")
            if "rates" in ln:
                r = ln["rates"]
                print(f"{'':12} {'':15} policy counts for {r['year']}: {r['matched']} of {len(ln['companies'])} companies matched, "
                      f"{len(r['rows'])} insurers with at least {r['floor']:,} policies")
    for st in states:       # a name in the brand list that no longer matches a company page: worth a look, not an error
        if st.get("brands_unused"):
            print(f"{st['name']}: the brand list names companies that have no page: {'; '.join(st['brands_unused'])}")
    if not args.preview:
        print(f"{len(site.changed)} of {len(site.paths)} pages changed since the last publish")
    print(f"wrote {len(pages)} files to {out.name}/")


if __name__ == "__main__":
    sys.exit(main())
