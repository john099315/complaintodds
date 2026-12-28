"""Connecticut Insurance Department complaint records -> tallies.

The file repeats each complaint once per combination of coverage, reason, disposition and
conclusion, so a complaint is first rebuilt from its rows. Recovery is recorded per company.
"""
from collections import defaultdict

from .config import CT_LINES, CT_SEGMENTS_BY_LINE, CT_SUBREASONS, STATES, WINDOW_MONTHS
from .model import parse_date, window_start
from .shape import RawLine, add, assemble


def _amount(s):
    try:
        return max(float(s or 0), 0.0)
    except ValueError:
        return 0.0


def build(rows):
    cfg = STATES["ct"]
    pairs = {}      # (file number, company, line) -> record
    latest = None
    for r in rows:
        closed = parse_date(r["closed"])
        line = CT_LINES.get(r["coverage"])
        if closed is None or line is None or r["status"].strip() != "Closed":
            continue
        if latest is None or closed > latest:
            latest = closed
        key = (r["file_no"], r["company"], line)
        p = pairs.get(key)
        if p is None:
            p = pairs[key] = {"closed": closed, "opened": parse_date(r["opened"]), "topics": set(), "segs": set(),
                              "justified": False, "overturned": False, "upheld": False, "amount": 0.0}
        t = CT_SUBREASONS.get(r["subreason"])
        if t:
            p["topics"].add(t)
        s = CT_SEGMENTS_BY_LINE.get(line, {}).get(r["subcoverage"])
        if s:
            p["segs"].add(s)
        if r["conclusion"].strip() == "Justified":
            p["justified"] = True
        disposition = r["disposition"].strip()
        if disposition == "Company Position Overturned":
            p["overturned"] = True
        elif disposition == "Company Position Substantiated":
            p["upheld"] = True
        p["amount"] = max(p["amount"], _amount(r["recovery"]))
    if latest is None:
        raise ValueError("Connecticut: no usable rows")
    start = window_start(latest, WINDOW_MONTHS)

    cut = (latest.month, latest.day)       # a complaint closed by this day of its own year is in the "early" part
    raw = defaultdict(RawLine)
    files = {}      # (line, file number) -> merged complaint-level record
    for (file_no, company_name, line), p in pairs.items():
        if p["closed"] < start:
            continue
        early = (p["closed"].month, p["closed"].day) <= cut
        flags = set()
        if p["amount"] > 0:
            flags.add("money")
        if p["justified"]:
            flags.add("justified")
        if p["overturned"]:
            flags.add("overturned")
        if p["overturned"] or p["upheld"]:
            flags.add("decided")       # the base for "overturned when the state took a side"
        days = (p["closed"] - p["opened"]).days if p["opened"] else None
        company = raw[line].company(company_name)
        company["names"][company_name] += 1
        add(company, flags, p["topics"], p["segs"], p["closed"].year, days, p["amount"], early)
        key = (line, file_no)
        f = files.get(key)
        if f is None:
            files[key] = {"flags": set(flags), "topics": set(p["topics"]), "segs": set(p["segs"]),
                          "year": p["closed"].year, "days": days, "amount": p["amount"], "early": early}
        else:
            f["flags"] |= flags
            f["topics"] |= p["topics"]
            f["segs"] |= p["segs"]
            f["amount"] += p["amount"]
    for (line, _), f in files.items():
        add(raw[line], f["flags"], f["topics"], f["segs"], f["year"], f["days"], f["amount"], f["early"])
    order = [label for segs in CT_SEGMENTS_BY_LINE.values() for label in segs.values()]
    return assemble(cfg, start, latest, raw, list(dict.fromkeys(order)))
