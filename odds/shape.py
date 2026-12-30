"""Turns raw per-line tallies into the structure the pages are rendered from."""
from collections import Counter, OrderedDict, defaultdict
from datetime import date

from .config import FAMILIES, LINES, TOPICS, TOPIC_LABEL_BY_LINE
from .model import Tally, clean_name, merged, name_key, unique_slugs

# The two ways a year is counted for the year pages: the whole calendar year, and only its days up to the month and
# day of the newest record. The second lets a year that is still running be set against the same days of earlier years.
PARTS = ("whole", "early")


class RawLine:
    """Mutable tallies for one state and one line of insurance, filled by a state parser."""

    def __init__(self):
        self.all = Tally()
        self.topics = defaultdict(Tally)
        self.segments = defaultdict(Tally)
        self.years = defaultdict(Tally)
        self.seg_topics = defaultdict(lambda: defaultdict(Tally))     # segment -> problem -> tally
        self.seg_years = defaultdict(lambda: defaultdict(Tally))      # segment -> year closed -> tally
        self.review = {p: defaultdict(Tally) for p in PARTS}          # part of the year -> year closed -> tally, with days
        self.review_topics = {p: defaultdict(lambda: defaultdict(Tally)) for p in PARTS}      # part -> year -> problem -> tally
        self.companies = {}

    def company(self, key):
        c = self.companies.get(key)
        if c is None:
            c = self.companies[key] = {"names": Counter(), "all": Tally(), "topics": defaultdict(Tally),
                                       "segments": defaultdict(Tally), "years": defaultdict(Tally),
                                       "seg_topics": defaultdict(lambda: defaultdict(Tally)),    # segment -> problem -> tally
                                       "review": {p: defaultdict(Tally) for p in PARTS}}
        return c


def add(target, flags, topics, segments, year, days, amount, early=False):
    """Record one complaint in a RawLine or in one company's dict of tallies.

    `early` says the complaint was closed on or before the month and day of the newest record, whatever its year.
    """
    get = (lambda k: getattr(target, k)) if isinstance(target, RawLine) else target.__getitem__
    get("all").add(flags, days, amount)
    for t in topics:
        get("topics")[t].add(flags, None, amount)
    for s in segments:
        get("segments")[s].add(flags, days, amount)
        for t in topics:                        # who filed and about what, together: for a line and for each company
            get("seg_topics")[s][t].add(flags, None, amount)
        if isinstance(target, RawLine):         # the years by who filed are kept for a whole line only
            target.seg_years[s][year].add(flags, None, amount)
    get("years")[year].add(flags, None, amount)
    for part in (PARTS if early else PARTS[:1]):
        get("review")[part][year].add(flags, days, amount)
        if isinstance(target, RawLine):
            for t in topics:
                target.review_topics[part][year][t].add(flags, None, amount)


def reviews(start, latest):
    """The years that get a page of their own, newest first, each with the way it is counted.

    The newest is the year of the newest record once that year has reached October. Before that it is the year
    before, so a page never rests on a few weeks of a new year. A year that is still running is counted through the
    month and day of the newest record, and so is every year it is set against. A finished year is counted whole.
    A year is kept only when the year before it lies wholly inside the window, so there is always a year to set it
    against. `years` lists every year the page can show, oldest first.
    """
    newest = latest.year if latest.month >= 10 else latest.year - 1
    out = []
    for y in (newest, newest - 1):
        if date(y - 1, 1, 1) < start:
            continue
        running = y == latest.year and (latest.month, latest.day) != (12, 31)
        out.append({"year": y, "part": "early" if running else "whole",
                    "years": [x for x in range(start.year, y + 1) if date(x, 1, 1) >= start]})
    return out


def topic_label(line_key, topic):
    return TOPIC_LABEL_BY_LINE.get((line_key, topic), TOPICS[topic][0])


def assemble(cfg, start, latest, raw_lines, segment_order):
    """Apply the size thresholds, name and slug the companies, and order everything for display."""
    state = dict(cfg)
    state["from"], state["to"] = start, latest
    state["lines"] = OrderedDict()
    brands = {name_key(legal): (legal, brand, url) for legal, (brand, url) in cfg.get("brands", {}).items()}
    used = set()        # the configured names that matched a company with a page
    for key, meta in LINES.items():
        raw = raw_lines.get(key)
        if raw is None or raw.all.n == 0:
            continue
        topics = OrderedDict((t, raw.topics[t]) for t in TOPICS if raw.topics[t].n >= cfg["min_topic"])
        segments = OrderedDict((s, raw.segments[s]) for s in segment_order if raw.segments[s].n >= cfg["min_topic"])
        kept = [(cid, c) for cid, c in raw.companies.items() if c["all"].n >= cfg["min_company"]]
        kept.sort(key=lambda kv: (-kv[1]["all"].n, kv[0]))
        named = [(clean_name(c["names"].most_common(1)[0][0]), cid, c) for cid, c in kept]
        slugs = unique_slugs([n for n, _, _ in named])
        companies = []
        for name, cid, c in named:
            # A familiar name applies when any spelling the state uses for the company is the legal name in the config.
            known = next((brands[k] for k in sorted({name_key(n) for n in c["names"]}) if k in brands), None)
            if known:
                used.add(known[0])
            companies.append({
                "name": name, "slug": slugs[name], "all": c["all"],
                "brand": known[1] if known else "", "brand_source": known[2] if known else "",
                "id": cid, "aka": sorted(c["names"]),      # the state's key for the company, and every spelling of its name
                "topics": OrderedDict((t, c["topics"][t]) for t in topics if c["topics"][t].n > 0),
                "segments": OrderedDict((s, c["segments"][s]) for s in segments if c["segments"][s].n > 0),
                "segment_topics": {s: OrderedDict((t, c["seg_topics"][s][t]) for t in topics if c["seg_topics"][s][t].n > 0)
                                   for s in segments if c["segments"][s].n > 0},
                "years": OrderedDict(sorted(c["years"].items())),
                "review": c["review"],
            })
        state["lines"][key] = {
            "key": key, "name": meta["name"], "slug": meta["slug"], "adj": meta["adj"], "find": meta.get("find", ""),
            "note": cfg.get("line_notes", {}).get(key, ""),
            "all": raw.all, "topics": topics, "segments": segments,
            "segment_topics": {s: OrderedDict((t, raw.seg_topics[s][t]) for t in topics if raw.seg_topics[s][t].n > 0)
                               for s in segments},
            "segment_years": {s: OrderedDict(sorted(raw.seg_years[s].items())) for s in segments},
            "years": OrderedDict(sorted(raw.years.items())),
            "review": raw.review, "review_topics": raw.review_topics,
            "companies": companies, "companies_total": len(raw.companies),
            "topic_pages": [t for t, tally in topics.items() if tally.n >= cfg["min_topic_page"]
                            and sum(1 for c in companies if c["topics"].get(t) and c["topics"][t].n >= cfg["min_topic_company"]) >= 5],
        }
    state["brands_unused"] = [legal for legal in cfg.get("brands", {}) if legal not in used]
    state["families"] = families(state, raw_lines)
    state["reviews"] = reviews(start, latest)
    return state


def families(state, raw_lines):
    """The insurers that sell under one name through several companies, each added up from its companies' tallies.

    A family is kept when at least two of its companies have a page in the state. Its totals take in every member
    the records name, the ones too small for a page of their own included. A complaint that names two companies of
    one family is counted for each, as it is on their own pages.
    """
    out = []
    for slug, cfg in FAMILIES.items():
        keys = {name_key(n) for n in cfg["members"]}
        lines, with_page, small = OrderedDict(), {}, []
        for key, ln in state["lines"].items():
            pages = {co["id"]: co for co in ln["companies"]}
            members = []
            for cid, raw in raw_lines[key].companies.items():
                if keys.isdisjoint(name_key(n) for n in raw["names"]):
                    continue
                co = pages.get(cid)
                name = co["name"] if co else clean_name(raw["names"].most_common(1)[0][0])
                members.append({"name": name, "all": raw["all"], "co": co, "raw": raw})
            if not members:
                continue
            members.sort(key=lambda m: (-m["all"].n, m["name"]))
            years = sorted({y for m in members for y in m["raw"]["years"]})
            lines[key] = {
                "line": ln, "members": members, "all": merged(m["all"] for m in members),
                "topics": OrderedDict((t, merged(m["raw"]["topics"][t] for m in members if t in m["raw"]["topics"]))
                                      for t in ln["topics"]),
                "years": OrderedDict((y, merged(m["raw"]["years"][y] for m in members if y in m["raw"]["years"])) for y in years),
            }
            for m in members:
                if m["co"]:
                    with_page.setdefault(m["name"], []).append(key)
                else:
                    small.append((m["name"], key, m["all"].n))
        if len(with_page) < 2:
            continue
        family = {"slug": slug, "name": cfg["name"], "listed": cfg["listed"], "sources": cfg["sources"], "lines": lines,
                  "all": merged(ln["all"] for ln in lines.values()),
                  "companies": sorted(with_page), "small": small,
                  "count": len(with_page) + len({name for name, _, _ in small} - set(with_page))}
        for ln in lines.values():
            for m in ln["members"]:
                del m["raw"]
                if m["co"]:
                    m["co"]["family"] = family
        out.append(family)
    out.sort(key=lambda f: (-f["all"].n, f["name"]))
    return out
