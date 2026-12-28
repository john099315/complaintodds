"""Texas Department of Insurance complaint records -> tallies.

The file has one row per complaint per named party. Reason, disposition and keyword are
semicolon-separated lists, and each named party carries its own disposition.
"""
from collections import defaultdict

from .config import (STATES, TX_FIXED, TX_INSURER_ROLES, TX_INSURER_ROLES_EXTRA, TX_KEYWORDS, TX_LINES, TX_REASONS,
                     TX_ROLES, TX_ROLES_EXTRA, WINDOW_MONTHS)
from .model import parse_date, window_start
from .shape import RawLine, add, assemble


def _tokens(s):
    return {t.strip() for t in (s or "").split(";") if t.strip()}


def _flags(row):
    disp = _tokens(row["disposition"])
    f = set()
    if "Claim Settled" in disp:
        f.add("settled")
    if any(t.startswith("Additional ") for t in disp):
        f.add("more")
    if f:
        f.add("either")
    if disp & TX_FIXED:
        f.add("fixed")
    if row["complaint_confirmed_code"].strip() == "Yes":
        f.add("confirmed")
    return f


def _topics(row):
    t = {TX_REASONS[x] for x in _tokens(row["reason"]) if x in TX_REASONS}
    t |= {TX_KEYWORDS[x] for x in _tokens(row["keyword"]) if x in TX_KEYWORDS}
    return t


def build(rows):
    cfg = STATES["tx"]
    kept = []
    latest = None
    for r in rows:
        closed = parse_date(r["closed_date"])
        line = TX_LINES.get(r["coverage_type"])
        if closed is None or line is None:
            continue
        if not r["respondent_role"].startswith(TX_INSURER_ROLES + TX_INSURER_ROLES_EXTRA.get(line, ())):
            continue
        kept.append((line, closed, r))
        if latest is None or closed > latest:
            latest = closed
    if latest is None:
        raise ValueError("Texas: no usable rows")
    start = window_start(latest, WINDOW_MONTHS)

    cut = (latest.month, latest.day)       # a complaint closed by this day of its own year is in the "early" part
    raw = defaultdict(RawLine)
    complaints = {}     # (line, complaint number) -> merged complaint-level record
    for line, closed, r in kept:
        if closed < start:
            continue
        early = (closed.month, closed.day) <= cut
        flags, topics = _flags(r), _topics(r)
        seg = TX_ROLES_EXTRA.get(line, {}).get(r["complainant_role"]) or TX_ROLES.get(r["complainant_role"])
        segs = [seg] if seg else []
        received = parse_date(r["received_date"])
        days = (closed - received).days if received else None
        company = raw[line].company(r["respondent_id"])
        company["names"][r["respondent_name"]] += 1
        add(company, flags, topics, segs, closed.year, days, None, early)
        key = (line, r["complaint_number"])
        c = complaints.get(key)
        if c is None:
            complaints[key] = {"flags": set(flags), "topics": set(topics), "segs": segs, "year": closed.year, "days": days,
                               "early": early}
        else:
            c["flags"] |= flags
            c["topics"] |= topics
    for (line, _), c in complaints.items():
        add(raw[line], c["flags"], c["topics"], c["segs"], c["year"], c["days"], None, c["early"])
    order = list(TX_ROLES.values()) + [label for extra in TX_ROLES_EXTRA.values() for label in extra.values()]
    return assemble(cfg, start, latest, raw, list(dict.fromkeys(order)))
