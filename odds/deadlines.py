"""Texas claim deadlines: the numbers, the section each one comes from, and the date arithmetic.

The page at /texas/claim-deadline-check/ does this arithmetic in the reader's browser (assets/deadline.js). The
same rules are written here a second time, in Python, so that they can be tested, and so that the page's
sentences and the script take their numbers from one place: RULES, below, is printed into the page for the
script to read. tests/test_deadlines.py checks worked examples against this file and, where Node is installed,
checks that the script gives the same dates.

WHERE EVERY NUMBER COMES FROM

Read in December 2026 in the statute text the Texas Legislature publishes. Nothing here is from memory.

  Insurance Code chapter 542, subchapter B, "Prompt Payment of Claims"
      https://tcss.legis.texas.gov/resources/IN/htm/IN.542.htm
  Insurance Code chapter 542A      https://tcss.legis.texas.gov/resources/IN/htm/IN.542A.htm
  Insurance Code chapter 30        https://tcss.legis.texas.gov/resources/IN/htm/IN.30.htm
  Government Code chapter 311      https://tcss.legis.texas.gov/resources/GV/htm/GV.311.htm
  Government Code chapter 662      https://tcss.legis.texas.gov/resources/GV/htm/GV.662.htm
  Finance Code chapter 304         https://tcss.legis.texas.gov/resources/FI/htm/FI.304.htm

"Day" below means a plain day of the calendar. "Business day" is the statute's own term.

  Section 542.051(1)  A business day is a day other than a Saturday, a Sunday or a holiday recognized by the state.
  Section 542.051(2)  A claim is a first-party claim: made by an insured or policyholder, or by a beneficiary the
                      policy names, and paid by the insurer directly to that person.
  Section 542.051(4)  Notice of claim is written notice that reasonably tells the insurer the facts of the claim.
  Section 542.053     Left out: workers' compensation, mortgage guaranty, title insurance, fidelity, surety and
                      guaranty bonds, marine insurance, health maintenance organizations (with one exception) and
                      claims that chapter 1301, subchapter C governs.
  Section 542.055(a)  Acknowledge the claim, begin to investigate and ask for what is needed: the 15th DAY after
                      the insurer receives notice of the claim. An eligible surplus lines insurer: the 30th
                      BUSINESS DAY.
  Section 542.056(a)  Accept or reject in writing: the 15th BUSINESS DAY after the insurer receives every item,
                      statement and form it required. No other period for surplus lines insurers.
  Section 542.056(b)  Where the insurer has a reasonable basis to believe the loss was arson: the 30th DAY. The
                      page states this. The tool does not work it out.
  Section 542.056(c)  A rejection must give the reasons.
  Section 542.056(d)  More time: within that same first period the insurer tells the claimant the reasons it needs
                      more time. It then accepts or rejects by the 45th DAY after the day it gave that notice. The
                      subsection does not say that this notice must be in writing.
  Section 542.057(a)  Pay: the 5th BUSINESS DAY after the day the insurer gives notice that it will pay the claim
                      or part of it.
  Section 542.057(b)  Where payment depends on an act by the claimant: the 5th BUSINESS DAY after the act is done.
  Section 542.057(c)  An eligible surplus lines insurer: the 20th BUSINESS DAY after the notice or the act.
  Section 542.058(a)  Delay in payment of more than 60 DAYS after the insurer receives all it reasonably asked for
                      and required under 542.055 (unless another statute sets the period) brings the damages of 542.060.
  Section 542.058(b)  Not where arbitration or a court finds the claim invalid.
  Section 542.058(c)  A life insurer told of a rival claim to the money: 90 DAYS to pay or to bring the question
                      to a court. The page states this. The tool does not work it out.
  Section 542.059(b)  After a weather-related catastrophe or major natural disaster, as the commissioner defines
                      it, the claim-handling deadlines of the subchapter are extended for 15 more DAYS.
  Section 542.060(a)  An insurer that is liable for the claim and did not follow the subchapter owes interest on
                      the claim at 18 PERCENT a year as damages, and reasonable and necessary attorney's fees.
  Section 542.060(c)  In an action that chapter 542A covers, the interest is simple interest at the rate of
                      Finance Code section 304.003 on the day of judgment plus FIVE PERCENT, from the day the
                      claim had to be paid. Section 304.003 is the judgment interest rate.
  Chapter 542A        Lawsuits over first-party claims for damage to real property from forces of nature (hail,
                      wind, hurricane, flood and others). It sets no deadline for handling a claim.
  Government Code 311.014  Counting a period of days: the first day is left out and the last is counted. A last
                      day that is a Saturday, Sunday or legal holiday moves the period to the next day that is
                      none of these. Insurance Code 30.002 applies chapter 311 to Title 5, where chapter 542 sits.
  Government Code 662.003(a)  The nine national holidays in NATIONAL below. 662.003(b): the eight state
                      holidays in STATE below. Section 662.021 counts the national holidays and the first six
                      state holidays as legal holidays.

The Texas Department of Insurance's consumer pages, also read in December 2026, describe the first step as
15 business days, not the statute's 15th day:
  https://www.tdi.texas.gov/tips/getting-your-insurance-claim-paid.html
  https://www.tdi.texas.gov/blog/insurance-claim-deadlines.html
The tool gives the statute's date and shows the department's as a second, later date.

CHOICES MADE HERE, WHICH THE PAGE STATES PLAINLY

  - Chapter 542 does not say which holidays the state "recognizes". The tool skips Saturdays, Sundays and the
    nine national holidays. It does not skip the eight state holidays. Where one of them would move a date, the
    result also gives the later date.
  - A holiday that falls on a Saturday or Sunday is not moved to a weekday. The statutes name the date itself.
  - The 15 extra days after a catastrophe are added to every deadline, the 60-day limit included. The statute
    says "claim-handling deadlines" and does not list them.
  - A count in plain days that ends on a Saturday, Sunday or holiday is moved to the next day that is none of these.
"""
from datetime import date, timedelta

# Weekdays are numbered as JavaScript numbers them, 0 for Sunday to 6 for Saturday, because the script reads this.
SUNDAY, MONDAY, THURSDAY, SATURDAY = 0, 1, 4, 6

NATIONAL = [                                                    # Government Code 662.003(a)
    {"name": "New Year's Day", "month": 1, "day": 1},
    {"name": "Martin Luther King, Jr., Day", "month": 1, "weekday": MONDAY, "nth": 3},
    {"name": "Presidents' Day", "month": 2, "weekday": MONDAY, "nth": 3},
    {"name": "Memorial Day", "month": 5, "weekday": MONDAY, "nth": -1},      # the last Monday
    {"name": "Independence Day", "month": 7, "day": 4},
    {"name": "Labor Day", "month": 9, "weekday": MONDAY, "nth": 1},
    {"name": "Veterans Day", "month": 11, "day": 11},
    {"name": "Thanksgiving Day", "month": 11, "weekday": THURSDAY, "nth": 4},
    {"name": "Christmas Day", "month": 12, "day": 25},
]
STATE = [                                                       # Government Code 662.003(b)
    {"name": "Confederate Heroes Day", "month": 1, "day": 19},
    {"name": "Texas Independence Day", "month": 3, "day": 2},
    {"name": "San Jacinto Day", "month": 4, "day": 21},
    {"name": "Emancipation Day in Texas", "month": 6, "day": 19},
    {"name": "Lyndon Baines Johnson Day", "month": 8, "day": 27},
    {"name": "the Friday after Thanksgiving Day", "month": 11, "weekday": THURSDAY, "nth": 4, "plus": 1},
    {"name": "December 24", "month": 12, "day": 24},
    {"name": "December 26", "month": 12, "day": 26},
]

RULES = {
    "ack": {"count": 15, "kind": "day",                          # 542.055(a)
            "surplus": {"count": 30, "kind": "business"},        # 542.055(a)
            "department": {"count": 15, "kind": "business"}},    # the department's consumer pages, not the statute
    "decide": {"count": 15, "kind": "business",                  # 542.056(a)
               "more": {"count": 45, "kind": "day"},             # 542.056(d)
               "arson": {"count": 30, "kind": "day"}},           # 542.056(b), stated on the page only
    "pay": {"count": 5, "kind": "business",                      # 542.057(a) and (b)
            "surplus": {"count": 20, "kind": "business"}},       # 542.057(c)
    "limit": {"count": 60, "kind": "day",                        # 542.058(a)
              "life": {"count": 90, "kind": "day"}},             # 542.058(c), stated on the page only
    "catastrophe": 15,                                           # 542.059(b), plain days
    "interest": 18,                                              # 542.060(a), percent a year
    "interest_added": 5,                                         # 542.060(c), percent added to the judgment rate
    "national": NATIONAL,
    "state": STATE,
}
FIELDS = ("notice", "ack", "items", "more", "decision", "act", "paid")       # the dates a reader can enter


def _weekday(d):
    return (d.weekday() + 1) % 7


def holiday_date(year, h):
    """The day a holiday falls on in a year. The statutes name the date itself, so a weekend holiday is not moved."""
    if "day" in h:
        return date(year, h["month"], h["day"])
    if h["nth"] > 0:
        first = date(year, h["month"], 1)
        d = first + timedelta((h["weekday"] - _weekday(first)) % 7 + 7 * (h["nth"] - 1))
    else:                                                       # the last such weekday of the month
        last = date(year + h["month"] // 12, h["month"] % 12 + 1, 1) - timedelta(1)
        d = last - timedelta((_weekday(last) - h["weekday"]) % 7)
    return d + timedelta(h.get("plus", 0))


_YEARS = {}


def holidays(year, state=False):
    """date -> name for the national holidays of a year, and the state holidays too when `state` is set."""
    key = (year, state)
    if key not in _YEARS:
        found = {}
        for h in RULES["national"] + (RULES["state"] if state else []):
            found.setdefault(holiday_date(year, h), h["name"])          # a national holiday keeps its name
        _YEARS[key] = found
    return _YEARS[key]


def is_off(d, state=False):
    """Not a business day: a Saturday, a Sunday or a holiday."""
    return _weekday(d) in (SUNDAY, SATURDAY) or d in holidays(d.year, state)


def count_days(start, rule, extra=0, state=False):
    """The last day a rule allows, counted from `start`, with `extra` plain days added after a catastrophe.

    Returns (the day the count lands on, the deadline, the state holidays skipped on the way). The first day is
    left out and the last is counted. A count in business days steps over Saturdays, Sundays and holidays. A
    deadline that lands on one of those, as a count in plain days or the extra days can, moves to the next day
    that is none of them. State holidays are stepped over only when `state` is set, and are then listed.
    """
    skipped = []

    def off(d):
        if is_off(d):
            return True
        if state and d in holidays(d.year, True):
            skipped.append(d)
            return True
        return False

    d = start
    if rule["kind"] == "business":
        left = rule["count"]
        while left > 0:
            d += timedelta(1)
            if not off(d):
                left -= 1
    else:
        d = start + timedelta(rule["count"])
    raw = due = d + timedelta(extra)
    while off(due):
        due += timedelta(1)
    return raw, due, skipped


def _parse(value):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _iso(d):
    return d.isoformat() if d else None


def _named(days):
    return [{"date": d.isoformat(), "name": holidays(d.year, True)[d]} for d in sorted(set(days))]


def why_off(d):
    """Why a day is not a working day: "Saturday", "Sunday" or the national holiday's name."""
    return {SATURDAY: "Saturday", SUNDAY: "Sunday"}.get(_weekday(d)) or holidays(d.year)[d]


def _status(entered, floor, due, latest, today):
    """How a date stands against a deadline: (status, a number of days).

    ok: on or before the deadline. between: after it, but not after the latest of the other dates the page shows.
    late: after all of them. order: before the day the claim began, so one of the two dates was mistyped.
    With no date entered the same three are judged against today and are named open_ok, open_between, open_late.
    The number is the days still to go for ok, and the days past the deadline for the rest.
    """
    if entered and floor and entered < floor:
        return "order", 0
    on = entered or today
    where = "ok" if on <= due else "between" if on <= latest else "late"
    return (where if entered else "open_" + where), abs((on - due).days)


def check(entry, today):
    """Every step of a Texas claim on the reader's own policy, set against the dates the reader entered.

    `entry` holds dates as "YYYY-MM-DD" text, or nothing, under notice, ack, items, more, decision, act and paid.
    It also holds outcome ("pay" or "reject"), surplus and catastrophe. Returns {"steps": [...], "problems": [...]}.
    The script's compute() returns the same structure, and the tests hold the two against each other.
    """
    got = {k: _parse(entry.get(k)) for k in FIELDS}
    notice, items, more, decision = got["notice"], got["items"], got["more"], got["decision"]
    surplus, extra = bool(entry.get("surplus")), RULES["catastrophe"] if entry.get("catastrophe") else 0
    rejected = entry.get("outcome") == "reject"
    problems = []
    if notice and items and items < notice:
        problems.append("items_before_notice")
    if more and items and more < items:
        problems.append("more_before_items")
        more = None

    def other(why, start, rule, state=False, also=()):
        """A later date that another way of counting would give: (why, the date, the state holidays behind it)."""
        _, due, skipped = count_days(start, rule, extra, state)
        return why, due, list(also) + skipped

    def step(key, start, origin, rule, entered, others, notes=(), for_surplus=False):
        """One step under the tool's own count, with the later dates the other counts would give."""
        raw, due, _ = count_days(start, rule, extra)
        alts = [{"why": why, "date": _iso(d), "days": _named(days)} for why, d, days in others if d > due]
        latest = max([due] + [d for _, d, _ in others])
        status, days = _status(entered, notice, due, latest, today)
        return {"key": key, "ready": True, "start": _iso(start), "origin": origin, "count": rule["count"],
                "kind": rule["kind"], "extra": extra, "surplus": for_surplus, "raw": _iso(raw),
                "raw_why": None if raw == due else why_off(raw), "due": _iso(due), "alts": alts,
                "latest": _iso(latest), "entered": _iso(entered), "status": status, "days": days,
                "notes": list(notes)}

    def waiting(key, needs, notes=()):
        return {"key": key, "ready": False, "needs": needs, "notes": list(notes)}

    steps = []

    # 1. Acknowledge the claim: 542.055(a).
    if notice:
        if surplus:
            rule = RULES["ack"]["surplus"]
            others = [other("state", notice, rule, True)]
        else:
            rule, dept = RULES["ack"], RULES["ack"]["department"]
            others = [other("state", notice, rule, True), other("department", notice, dept),
                      other("department_state", notice, dept, True)]
            if others[2][1] == others[1][1]:
                others.pop()
        steps.append(step("ack", notice, "notice", rule, got["ack"], others, for_surplus=surplus))
    else:
        steps.append(waiting("ack", "notice"))

    # 2. Accept or reject: 542.056(a), and the further 45 days of 542.056(d) when the insurer asked in time.
    if items:
        def decide(state):
            _, first, skipped = count_days(items, RULES["decide"], extra, state)
            if more and more <= first:
                return more, "more", RULES["decide"]["more"], first, skipped
            return items, "items", RULES["decide"], first, []

        start, origin, rule, first, _ = decide(False)
        s_start, s_origin, s_rule, _, s_first = decide(True)
        notes = ["more_in_time" if origin == "more" else "more_late"] if more else []
        # Where a state holiday is all that puts the insurer's request inside the first period, it is named too.
        also = s_first if s_origin != origin else []
        s = step("decide", start, origin, rule, decision, [other("state", s_start, s_rule, True, also)], notes)
        s["first"], s["more"] = _iso(first), _iso(more)
        steps.append(s)
    else:
        steps.append(waiting("decide", "items"))

    # 3. Pay: 542.057. Only where the insurer said it would pay all or part of the claim.
    if rejected:
        steps.append(waiting("pay", None, ["rejected"]))
    elif decision:
        act = got["act"]
        start, origin = (act, "act") if act and act >= decision else (decision, "decision")
        rule = RULES["pay"]["surplus"] if surplus else RULES["pay"]
        steps.append(step("pay", start, origin, rule, got["paid"], [other("state", start, rule, True)], for_surplus=surplus))
    else:
        steps.append(waiting("pay", "decision"))

    # 4. The outside limit on delay in paying: 542.058(a).
    if items:
        rule = RULES["limit"]
        steps.append(step("limit", items, "items", rule, got["paid"], [other("state", items, rule, True)],
                          ["rejected"] if rejected else []))        # the limit is about a claim the insurer owes
    else:
        steps.append(waiting("limit", "items"))
    return {"steps": steps, "problems": problems}
