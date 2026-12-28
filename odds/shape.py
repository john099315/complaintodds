"""Turns raw per-line tallies into the structure the pages are rendered from."""
from collections import Counter, OrderedDict, defaultdict

from .config import LINES, TOPICS, TOPIC_LABEL_BY_LINE
from .model import Tally, clean_name, name_key, unique_slugs


class RawLine:
    """Mutable tallies for one state and one line of insurance, filled by a state parser."""

    def __init__(self):
        self.all = Tally()
        self.topics = defaultdict(Tally)
        self.segments = defaultdict(Tally)
        self.years = defaultdict(Tally)
        self.seg_topics = defaultdict(lambda: defaultdict(Tally))     # segment -> problem -> tally
        self.seg_years = defaultdict(lambda: defaultdict(Tally))      # segment -> year closed -> tally
        self.companies = {}

    def company(self, key):
        c = self.companies.get(key)
        if c is None:
            c = self.companies[key] = {"names": Counter(), "all": Tally(), "topics": defaultdict(Tally),
                                       "segments": defaultdict(Tally), "years": defaultdict(Tally)}
        return c


def add(target, flags, topics, segments, year, days, amount):
    """Record one complaint in a RawLine or in one company's dict of tallies."""
    get = (lambda k: getattr(target, k)) if isinstance(target, RawLine) else target.__getitem__
    get("all").add(flags, days, amount)
    for t in topics:
        get("topics")[t].add(flags, None, amount)
    for s in segments:
        get("segments")[s].add(flags, days, amount)
        if isinstance(target, RawLine):         # the two-way counts are kept for a whole line, not company by company
            for t in topics:
                target.seg_topics[s][t].add(flags, None, amount)
            target.seg_years[s][year].add(flags, None, amount)
    get("years")[year].add(flags, None, amount)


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
                "years": OrderedDict(sorted(c["years"].items())),
            })
        state["lines"][key] = {
            "key": key, "name": meta["name"], "slug": meta["slug"], "adj": meta["adj"], "find": meta.get("find", ""),
            "note": cfg.get("line_notes", {}).get(key, ""),
            "all": raw.all, "topics": topics, "segments": segments,
            "segment_topics": {s: OrderedDict((t, raw.seg_topics[s][t]) for t in topics if raw.seg_topics[s][t].n > 0)
                               for s in segments},
            "segment_years": {s: OrderedDict(sorted(raw.seg_years[s].items())) for s in segments},
            "years": OrderedDict(sorted(raw.years.items())),
            "companies": companies, "companies_total": len(raw.companies),
            "topic_pages": [t for t, tally in topics.items() if tally.n >= cfg["min_topic_page"]
                            and sum(1 for c in companies if c["topics"].get(t) and c["topics"][t].n >= cfg["min_topic_company"]) >= 5],
        }
    state["brands_unused"] = [legal for legal in cfg.get("brands", {}) if legal not in used]
    return state
