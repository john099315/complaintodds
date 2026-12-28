"""Small shared helpers: tallies, percentages, names and slugs."""
import re
import statistics
import unicodedata
from collections import Counter
from datetime import date


def pct(a, b):
    return a / b * 100 if b else 0.0


def per_100k(a, b):
    return a / b * 100000 if b else 0.0


def parse_date(s):
    """'2023-01-02T00:00:00.000' -> date. Returns None for blanks."""
    s = (s or "").strip()
    if len(s) < 10:
        return None
    try:
        return date(int(s[0:4]), int(s[5:7]), int(s[8:10]))
    except ValueError:
        return None


def window_start(latest, months):
    """First day of the month that opens a `months`-long window ending in `latest`'s month."""
    idx = latest.year * 12 + (latest.month - 1) - (months - 1)
    return date(idx // 12, idx % 12 + 1, 1)


def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"['\u2019.]", "", s.lower()).replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


KEEP_UPPER = {"USAA", "GEICO", "AAA", "ACCC", "MGA", "LLC", "LP", "LLP", "II", "III", "IV", "USA", "US", "CSAA",
              "AIG", "AIU", "ASI", "CNA", "FCCI", "NGM", "QBE", "RLI", "SBLI", "TIAA", "LM", "AARP", "IDS", "EMC",
              "TWIA", "HMO", "PPO", "ACE", "AXA", "RSUI", "GA", "TX", "NA", "UFG", "ICW", "AMCO", "USF&G", "HDI"}
SMALL = {"of", "and", "the", "for", "in", "a", "an", "at", "by", "on", "to", "dba"}


def _cap(word):
    return re.sub(r"[A-Za-z]+(?:'[A-Za-z]+)?", lambda m: m.group(0)[0].upper() + m.group(0)[1:].lower(), word)


def clean_name(s):
    """Tidy a company name as a regulator typed it: collapse spaces, fix ALL CAPS, move a trailing The to the front."""
    s = re.sub(r"\s+", " ", s or "").strip()
    m = re.match(r"^(.*?)(?:\s+\(The\)|,\s*The)$", s, re.I)
    if m:
        s = "The " + m.group(1)
    letters = [c for c in s if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.9:
        out = []
        for i, w in enumerate(s.split(" ")):
            core = re.sub(r"[^A-Za-z&]", "", w)
            if core.upper() in KEEP_UPPER:
                out.append(w.upper())
            elif core.lower() in SMALL and i > 0:
                out.append(w.lower())
            else:
                out.append(_cap(w))
        s = " ".join(out)
    return s


def name_key(name):
    """One key for every spelling of a company name: case, punctuation and a trailing The do not count."""
    return slugify(clean_name(name))


def name_forms(name):
    """Shorter forms of a company's name for a tight page title: (close forms, looser forms), longest first.

    Only whole words are dropped, only from the end, and at least two words are kept. The close forms are the name
    itself, then the name without a closing ", a Mutual ..." clause, without Inc., and without Company or Corporation
    where the word before already says what the company is. The looser form also drops a final Insurance.
    """
    close = [name]
    s = re.sub(r",\s+an?\s[^,]*$", "", name)
    for pattern in (r"^(.+?),?\s+(?:Inc\.?|Incorporated)$",
                    r"^(.+\b(?:Insurance|Assurance|Casualty|Indemnity))\s+(?:Company|Corporation|Corp\.?)$"):
        close.append(s)
        m = re.match(pattern, s)
        if m and len(m.group(1).split()) >= 2:
            s = m.group(1)
    close.append(s)
    close = list(dict.fromkeys(close))
    m = re.match(r"^(.+)\s+Insurance$", s)
    return close, [m.group(1)] if m and len(m.group(1).split()) >= 2 else []


class Tally:
    """Counts complaints, how many carried each outcome, and the days and dollars attached."""

    __slots__ = ("n", "m", "days", "amounts")

    def __init__(self):
        self.n = 0
        self.m = Counter()
        self.days = []
        self.amounts = []

    def add(self, flags, days=None, amount=None):
        self.n += 1
        for k in flags:
            self.m[k] += 1
        if days is not None and days >= 0:
            self.days.append(days)
        if amount:
            self.amounts.append(amount)

    def rate(self, key):
        return pct(self.m[key], self.n)

    def median_days(self):
        return statistics.median(self.days) if self.days else None

    def timed(self):
        """How many of the complaints carry both a filing date and a closing date."""
        return len(self.days)

    def closed_within(self, limit):
        """How many of the timed complaints were closed within `limit` days of being filed."""
        return sum(1 for d in self.days if d <= limit)

    def money(self):
        a = sorted(self.amounts)
        if not a:
            return None
        q = statistics.quantiles(a, n=4) if len(a) >= 4 else [a[0], statistics.median(a), a[-1]]
        return {"count": len(a), "total": sum(a), "median": statistics.median(a), "p25": q[0], "p75": q[2], "max": a[-1]}


def merged(tallies):
    """One Tally for the complaints of several: the counts added, the days and the dollars pooled."""
    out = Tally()
    for t in tallies:
        out.n += t.n
        out.m.update(t.m)
        out.days.extend(t.days)
        out.amounts.extend(t.amounts)
    return out


def unique_slugs(names):
    """name -> slug, with -2, -3 suffixes if two names collapse to the same slug."""
    seen, out = Counter(), {}
    for name in names:
        base = slugify(name) or "company"
        seen[base] += 1
        out[name] = base if seen[base] == 1 else "%s-%d" % (base, seen[base])
    return out
