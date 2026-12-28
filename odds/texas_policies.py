"""Texas Department of Insurance policy counts -> confirmed complaints per policy.

The file has one row per company, line of insurance and year: the complaints Texas confirmed against the
company that year, its policies in force on December 31 of that year, and the state's complaint index.
"""
import re

from .config import STATES
from .model import clean_name, per_100k, slugify

FIELDS = ("org_id", "company_name", "col1", "col2", "col3", "year", "type_cd")      # the columns read here
FULL_YEAR = 0.9     # a newest year with less than this share of the year before's policies is still being loaded


def _int(s):
    """'4040188' or '4040188.0' -> 4040188. Returns None for a blank or anything that is not a whole number."""
    m = re.fullmatch(r"(\d+)(?:\.0*)?", (s or "").strip())
    return int(m.group(1)) if m else None


def _index(s):
    try:
        x = float(s)
    except (TypeError, ValueError):
        return None
    return x if 0 <= x < float("inf") else None


def name_key(name):
    """One key for every spelling of a company name: case, punctuation and a trailing The do not count."""
    return slugify(clean_name(name))


def build(rows):
    """Rows of the policy file -> {line: {"year", "complaints", "policies", "companies": {company number: record}}}.

    Each line uses the newest year the state has finished loading. The totals cover every company the state
    lists for that line and year, which is how the state sets the average for its own index.
    """
    cfg = STATES["tx"]["policies"]
    line_of = {label: key for key, label in cfg["lines"].items()}
    years = {}      # (line, year) -> totals and companies
    for r in rows:
        line, year, policies = line_of.get((r["type_cd"] or "").strip()), _int(r["year"]), _int(r["col2"])
        if line is None or year is None or not policies:
            continue
        y = years.setdefault((line, year), {"year": year, "complaints": 0, "policies": 0, "companies": {}, "twice": set()})
        complaints = _int(r["col1"])        # blank when the state gives no count for the company
        y["policies"] += policies
        y["complaints"] += complaints or 0
        number = (r["org_id"] or "").strip()
        if number in y["companies"]:
            y["twice"].add(number)
        y["companies"][number] = {
            "name": (r["company_name"] or "").strip(), "complaints": complaints, "policies": policies,
            "rate": None if complaints is None else per_100k(complaints, policies), "index": _index(r["col3"])}
    out = {}
    for line in cfg["lines"]:
        have = sorted((y for (ln, _), y in years.items() if ln == line), key=lambda y: -y["year"])
        for newer, older in zip(have, have[1:] + [None]):
            counted = sum(1 for c in newer["companies"].values() if c["rate"] is not None)
            if counted * 2 < len(newer["companies"]):       # policy counts are in, most complaint counts are not yet
                continue
            if older is None or newer["policies"] >= FULL_YEAR * older["policies"]:
                for number in newer.pop("twice"):       # listed twice: no way to tell which row is right
                    del newer["companies"][number]
                out[line] = newer
                break
    return out


def attach(state, rows):
    """Add the rates to a state made by texas.build: to each line, and to each company the policy file also lists.

    A company is matched on the number Texas gives it, which both files carry, and only when the two files
    also agree on its name. Any other company is left without a rate.
    """
    floor = state["policies"]["min_policies"]
    for key, y in build(rows).items():
        ln = state["lines"].get(key)
        if ln is None:
            continue
        matched = {}
        for co in ln["companies"]:
            rec = y["companies"].get(co["id"])
            if rec and rec["rate"] is not None and name_key(rec["name"]) in {name_key(n) for n in co["aka"]}:
                matched[co["id"]] = co
        listed = []         # every insurer with enough policies to compare, whether or not it has a page here
        for number, rec in y["companies"].items():
            if rec["rate"] is None or rec["policies"] < floor:
                continue
            co = matched.get(number)
            listed.append(dict(rec, name=co["name"] if co else clean_name(rec["name"]), co=co))
        if len(listed) < 2:         # nothing to compare: the line goes without the measure
            continue
        listed.sort(key=lambda r: (r["rate"], -r["policies"], r["name"]))
        for number, co in matched.items():
            co["policy"] = y["companies"][number]
        ln["rates"] = {"year": y["year"], "complaints": y["complaints"], "policies": y["policies"],
                       "rate": per_100k(y["complaints"], y["policies"]), "floor": floor,
                       "matched": len(matched), "rows": listed}
        ln["rates"]["agree"] = recount(ln)


def recount(ln):
    """How many matched companies have, in the policy file, the confirmed count the complaint records give for that year.

    The two should agree, since the state counts the confirmed complaints it closed in the year. If most do not,
    the match or the meaning of the file has changed, and the build stops.
    """
    year, same = ln["rates"]["year"], 0
    for co in ln["companies"]:
        if "policy" in co:
            ours = co["years"][year].m["confirmed"] if year in co["years"] else 0
            same += ours == co["policy"]["complaints"]
    return same
