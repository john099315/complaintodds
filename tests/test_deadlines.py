"""Tests for the Texas claim deadline arithmetic. Run: python -m unittest discover -s tests

The page's script (assets/deadline.js) does the arithmetic in the browser. The same rules are written a second
time in Python (odds/deadlines.py). Three kinds of test here:

  1. Worked examples, each counted by hand on a calendar from the statute's wording, against the Python rules.
  2. A day-by-day count against a list of holiday dates typed out by hand, so that a slip in "the third Monday"
     cannot hide.
  3. Where Node is installed, the same examples and many random claims run through the script itself, and the
     script must give exactly what the Python rules give.
"""
import json
import random
import re
import shutil
import subprocess
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from odds import deadlines as D                       # noqa: E402

SCRIPT = Path(__file__).resolve().parent.parent / "assets" / "deadline.js"
NODE = shutil.which("node")

# Holiday dates typed from a calendar, not worked out by the code under test.
NATIONAL = {
    2024: ["01-01", "01-15", "02-19", "05-27", "07-04", "09-02", "11-11", "11-28", "12-25"],
    2025: ["01-01", "01-20", "02-17", "05-26", "07-04", "09-01", "11-11", "11-27", "12-25"],
    2026: ["01-01", "01-19", "02-16", "05-25", "07-04", "09-07", "11-11", "11-26", "12-25"],
    2027: ["01-01", "01-18", "02-15", "05-31", "07-04", "09-06", "11-11", "11-25", "12-25"],
}
STATE = {
    2024: ["01-19", "03-02", "04-21", "06-19", "08-27", "11-29", "12-24", "12-26"],
    2025: ["01-19", "03-02", "04-21", "06-19", "08-27", "11-28", "12-24", "12-26"],
    2026: ["01-19", "03-02", "04-21", "06-19", "08-27", "11-27", "12-24", "12-26"],
    2027: ["01-19", "03-02", "04-21", "06-19", "08-27", "11-26", "12-24", "12-26"],
}
OFF = {date.fromisoformat(f"{year}-{day}") for year, days in NATIONAL.items() for day in days}


def by_key(result):
    return {s["key"]: s for s in result["steps"]}


def alts(step):
    return {a["why"]: a["date"] for a in step["alts"]}


def check(today, **entry):
    return by_key(D.check(entry, date.fromisoformat(today)))


# Worked examples. Each is a claim and the day it is looked at. The comments give the count made by hand.
EXAMPLES = [
    # 1. No weekend and no holiday in the way.
    ("2025-06-01", dict(notice="2025-03-03", ack="2025-03-20", items="2025-03-10", decision="2025-04-02", paid="2025-04-09")),
    # 2. A count that ends on a Saturday, the Fourth of July, and a state holiday (June 19) inside a count.
    ("2025-08-01", dict(notice="2025-05-30", ack="2025-06-18", items="2025-06-02", decision="2025-06-30", paid="2025-07-10")),
    # 3. A surplus lines insurer.
    ("2025-06-01", dict(notice="2025-03-03", ack="2025-04-14", items="2025-03-10", decision="2025-03-31", paid="2025-04-29", surplus=True)),
    # 4. The insurer said in time that it needed more time.
    ("2025-06-01", dict(notice="2025-03-03", items="2025-03-10", more="2025-03-28", decision="2025-05-13")),
    # 5. A catastrophe: 15 more days on every limit (Hurricane Beryl, July 2024).
    ("2024-12-01", dict(notice="2024-07-08", items="2024-07-15", decision="2024-08-20", paid="2024-09-30", catastrophe=True)),
    # 6. A count that ends on Christmas Day, with state holidays either side.
    ("2026-01-05", dict(notice="2025-12-10")),
    # 7. Payment that waited on something from the claimant.
    ("2026-01-05", dict(decision="2025-12-01", act="2025-12-19", paid="2025-12-30")),
    # 8. A rejected claim, and dates in the wrong order.
    ("2025-06-01", dict(notice="2025-03-03", ack="2025-03-01", items="2025-03-02", more="2025-03-01", decision="2025-03-20", outcome="reject")),
]


class HolidayTests(unittest.TestCase):
    def test_holidays_fall_on_the_dates_a_calendar_gives(self):
        for year in NATIONAL:
            self.assertEqual([D.holiday_date(year, h).strftime("%m-%d") for h in D.NATIONAL], NATIONAL[year], year)
            self.assertEqual([D.holiday_date(year, h).strftime("%m-%d") for h in D.STATE], STATE[year], year)
        # the nine national holidays of Government Code 662.003(a) and the eight state holidays of 662.003(b)
        self.assertEqual((len(D.NATIONAL), len(D.STATE)), (9, 8))
        self.assertEqual(D.holidays(2025)[date(2025, 11, 27)], "Thanksgiving Day")
        self.assertNotIn(date(2025, 6, 19), D.holidays(2025))           # a state holiday is not skipped by the tool's own count
        self.assertEqual(D.holidays(2025, True)[date(2025, 6, 19)], "Emancipation Day in Texas")
        # January 19, 2026 is both: it keeps the national holiday's name
        self.assertEqual(D.holidays(2026, True)[date(2026, 1, 19)], "Martin Luther King, Jr., Day")

    def test_a_holiday_on_a_weekend_is_not_moved(self):
        # July 4, 2026 is a Saturday. Friday the 3rd and Monday the 6th are working days.
        self.assertEqual(date(2026, 7, 4).weekday(), 5)
        self.assertFalse(D.is_off(date(2026, 7, 3)))
        self.assertFalse(D.is_off(date(2026, 7, 6)))
        self.assertTrue(D.is_off(date(2026, 7, 4)))

    def test_business_days_against_a_count_made_one_day_at_a_time(self):
        def slow(start, count):
            d = start
            while count:
                d += timedelta(1)
                if d.weekday() < 5 and d not in OFF:
                    count -= 1
            return d

        start = date(2024, 1, 1)
        while start < date(2027, 10, 1):
            for count in (5, 15, 20, 30):
                raw, due, skipped = D.count_days(start, {"count": count, "kind": "business"})
                self.assertEqual((raw, due, skipped), (slow(start, count),) * 2 + ([],), (start, count))
            start += timedelta(1)

    def test_plain_days_move_off_a_weekend_or_a_holiday(self):
        start = date(2024, 1, 1)
        while start < date(2027, 10, 1):
            for count in (15, 45, 60):
                want = raw = start + timedelta(count)
                while want.weekday() >= 5 or want in OFF:
                    want += timedelta(1)
                self.assertEqual(D.count_days(start, {"count": count, "kind": "day"})[:2], (raw, want), (start, count))
            start += timedelta(1)
        # the first day is left out and the last is counted: 15 days after March 3 is March 18
        self.assertEqual(D.count_days(date(2025, 3, 3), D.RULES["ack"])[1], date(2025, 3, 18))

    def test_state_holidays_are_listed_only_where_they_were_stepped_over(self):
        rule = {"count": 15, "kind": "business"}
        self.assertEqual(D.count_days(date(2025, 6, 2), rule, 0, True), (date(2025, 6, 24),) * 2 + ([date(2025, 6, 19)],))
        self.assertEqual(D.count_days(date(2025, 6, 2), rule)[2], [])
        # a count in plain days passes June 19 without stopping on it, so the holiday changes nothing
        self.assertEqual(D.count_days(date(2025, 6, 10), {"count": 15, "kind": "day"}, 0, True), (date(2025, 6, 25),) * 2 + ([],))
        # but one that ends on it moves on
        self.assertEqual(D.count_days(date(2025, 6, 4), {"count": 15, "kind": "day"}, 0, True)[1:],
                         (date(2025, 6, 20), [date(2025, 6, 19)]))


class RuleTests(unittest.TestCase):
    def test_the_numbers_are_the_ones_read_in_the_statute(self):
        """A change to any number has to be made here too, after rereading the section named beside it."""
        r = D.RULES
        self.assertEqual((r["ack"]["count"], r["ack"]["kind"]), (15, "day"))                                # 542.055(a)
        self.assertEqual((r["ack"]["surplus"]["count"], r["ack"]["surplus"]["kind"]), (30, "business"))     # 542.055(a)
        self.assertEqual((r["decide"]["count"], r["decide"]["kind"]), (15, "business"))                     # 542.056(a)
        self.assertEqual((r["decide"]["arson"]["count"], r["decide"]["arson"]["kind"]), (30, "day"))        # 542.056(b)
        self.assertEqual((r["decide"]["more"]["count"], r["decide"]["more"]["kind"]), (45, "day"))          # 542.056(d)
        self.assertEqual((r["pay"]["count"], r["pay"]["kind"]), (5, "business"))                            # 542.057(a), (b)
        self.assertEqual((r["pay"]["surplus"]["count"], r["pay"]["surplus"]["kind"]), (20, "business"))     # 542.057(c)
        self.assertEqual((r["limit"]["count"], r["limit"]["kind"]), (60, "day"))                            # 542.058(a)
        self.assertEqual((r["limit"]["life"]["count"], r["limit"]["life"]["kind"]), (90, "day"))            # 542.058(c)
        self.assertEqual(r["catastrophe"], 15)                                                              # 542.059(b)
        self.assertEqual((r["interest"], r["interest_added"]), (18, 5))                                     # 542.060(a), (c)
        # how the department's consumer pages describe the first step
        self.assertEqual((r["ack"]["department"]["count"], r["ack"]["department"]["kind"]), (15, "business"))
        json.dumps(r)                                                   # the page prints the rules for the script

    def test_every_number_is_recorded_with_its_section(self):
        doc = D.__doc__
        for section in ("542.051(1)", "542.055(a)", "542.056(a)", "542.056(b)", "542.056(d)", "542.057(a)", "542.057(b)",
                        "542.057(c)", "542.058(a)", "542.059(b)", "542.060(a)", "542.060(c)", "311.014", "662.003(a)"):
            self.assertIn(section, doc)
        self.assertIn("https://tcss.legis.texas.gov/resources/IN/htm/IN.542.htm", doc)


class WorkedExamples(unittest.TestCase):
    def test_1_plain(self):
        s = check(*EXAMPLES[0][:1], **EXAMPLES[0][1])
        # notice Monday March 3: the 15th day is March 18. Fifteen business days end on Monday March 24.
        self.assertEqual((s["ack"]["due"], alts(s["ack"])), ("2025-03-18", {"department": "2025-03-24"}))
        self.assertEqual((s["ack"]["status"], s["ack"]["days"]), ("between", 2))       # acknowledged March 20
        # everything in on Monday March 10: business days 11-14, 17-21, 24-28 and the 31st make fifteen
        self.assertEqual((s["decide"]["due"], s["decide"]["alts"]), ("2025-03-31", []))
        self.assertEqual((s["decide"]["status"], s["decide"]["days"]), ("late", 2))    # decided April 2
        # accepted Wednesday April 2: April 3, 4, 7, 8 and 9
        self.assertEqual((s["pay"]["due"], s["pay"]["origin"], s["pay"]["status"]), ("2025-04-09", "decision", "ok"))
        # 60 days after March 10: 21 days to March 31, 30 to April 30, 9 more
        self.assertEqual((s["limit"]["due"], s["limit"]["status"]), ("2025-05-09", "ok"))

    def test_2_weekend_holiday_and_state_holiday(self):
        s = check(*EXAMPLES[1][:1], **EXAMPLES[1][1])
        # notice Friday May 30: the 15th day is Saturday June 14, so Monday June 16
        self.assertEqual((s["ack"]["raw"], s["ack"]["raw_why"], s["ack"]["due"]), ("2025-06-14", "Saturday", "2025-06-16"))
        # fifteen business days: June 2-6, 9-13, 16-20. With June 19 skipped as well, one day more.
        self.assertEqual(alts(s["ack"]), {"department": "2025-06-20", "department_state": "2025-06-23"})
        self.assertEqual((s["ack"]["status"], s["ack"]["latest"]), ("between", "2025-06-23"))      # acknowledged June 18
        # everything in on Monday June 2: June 3-6, 9-13, 16-20 and the 23rd
        self.assertEqual((s["decide"]["due"], alts(s["decide"])), ("2025-06-23", {"state": "2025-06-24"}))
        self.assertEqual(s["decide"]["alts"][0]["days"], [{"date": "2025-06-19", "name": "Emancipation Day in Texas"}])
        self.assertEqual((s["decide"]["status"], s["decide"]["days"]), ("late", 7))                # decided June 30
        # accepted Monday June 30: July 1, 2, 3, then the 4th is a holiday, then July 7 and 8
        self.assertEqual((s["pay"]["due"], s["pay"]["status"], s["pay"]["days"]), ("2025-07-08", "late", 2))
        # 60 days after June 2: 28 days to June 30, 31 to July 31, 1 more
        self.assertEqual((s["limit"]["due"], s["limit"]["status"]), ("2025-08-01", "ok"))

    def test_3_surplus_lines(self):
        s = check(*EXAMPLES[2][:1], **EXAMPLES[2][1])
        # thirty business days after Monday March 3 end on Monday April 14. The department's count is not shown.
        self.assertEqual((s["ack"]["due"], s["ack"]["count"], s["ack"]["kind"], s["ack"]["surplus"]), ("2025-04-14", 30, "business", True))
        self.assertEqual((s["ack"]["alts"], s["ack"]["status"]), ([], "ok"))
        self.assertEqual((s["decide"]["due"], s["decide"]["surplus"], s["decide"]["status"]), ("2025-03-31", False, "ok"))
        # twenty business days after Monday March 31 end on Monday April 28. April 21 is San Jacinto Day.
        self.assertEqual((s["pay"]["due"], s["pay"]["count"], alts(s["pay"])), ("2025-04-28", 20, {"state": "2025-04-29"}))
        self.assertEqual((s["pay"]["status"], s["pay"]["days"]), ("between", 1))                   # paid April 29
        self.assertEqual(s["limit"]["due"], "2025-05-09")                                           # no other limit for surplus lines

    def test_4_more_time(self):
        s = check(*EXAMPLES[3][:1], **EXAMPLES[3][1])["decide"]
        # the first limit is March 31. The insurer asked on March 28. 45 days on: 3 to March 31, 30 to April 30, 12 more.
        self.assertEqual((s["first"], s["origin"], s["due"], s["notes"]), ("2025-03-31", "more", "2025-05-12", ["more_in_time"]))
        self.assertEqual((s["count"], s["kind"], s["status"], s["days"]), (45, "day", "late", 1))  # decided May 13
        # asked a day after the first limit ran out: the 45 days are not added
        late = check("2025-06-01", items="2025-03-10", more="2025-04-01", decision="2025-05-13")["decide"]
        self.assertEqual((late["origin"], late["due"], late["notes"], late["days"]), ("items", "2025-03-31", ["more_late"], 43))
        # asked on the last day: in time
        self.assertEqual(check("2025-06-01", items="2025-03-10", more="2025-03-31")["decide"]["origin"], "more")
        # 45 days after Wednesday March 26 is Saturday May 10, so Monday May 12
        moved = check("2025-06-01", items="2025-03-10", more="2025-03-26")["decide"]
        self.assertEqual((moved["raw"], moved["due"]), ("2025-05-10", "2025-05-12"))

    def test_5_catastrophe(self):
        s = check(*EXAMPLES[4][:1], **EXAMPLES[4][1])
        # notice Monday July 8, 2024: the 15th day is July 23, and 15 more make August 7
        self.assertEqual((s["ack"]["due"], s["ack"]["extra"], alts(s["ack"])), ("2024-08-07", 15, {"department": "2024-08-13"}))
        self.assertEqual((s["ack"]["status"], s["ack"]["days"]), ("open_late", 116))               # no date entered, seen December 1
        # everything in on Monday July 15: fifteen business days end on August 5, and 15 more make August 20
        self.assertEqual((s["decide"]["due"], s["decide"]["status"]), ("2024-08-20", "ok"))
        # accepted Tuesday August 20: August 21, 22, 23, 26 and 27, then 15 more. August 27 is a state holiday.
        self.assertEqual((s["pay"]["due"], alts(s["pay"])), ("2024-09-11", {"state": "2024-09-12"}))
        self.assertEqual((s["pay"]["status"], s["pay"]["days"]), ("late", 19))                     # paid September 30
        # 60 days after July 15 is September 13. 15 more is Saturday September 28, so Monday September 30.
        self.assertEqual((s["limit"]["raw"], s["limit"]["due"], s["limit"]["status"]), ("2024-09-28", "2024-09-30", "ok"))

    def test_6_christmas(self):
        s = check(*EXAMPLES[5][:1], **EXAMPLES[5][1])["ack"]
        # 15 days after Wednesday December 10 is Christmas Day, so Friday December 26
        self.assertEqual((s["raw"], s["raw_why"], s["due"]), ("2025-12-25", "Christmas Day", "2025-12-26"))
        # December 26 is a state holiday, then a weekend. The department's fifteen business days run to January 2.
        self.assertEqual(alts(s), {"state": "2025-12-29", "department": "2026-01-02", "department_state": "2026-01-06"})
        self.assertEqual([d["date"] for d in s["alts"][2]["days"]], ["2025-12-24", "2025-12-26"])
        self.assertEqual((s["status"], s["latest"]), ("open_between", "2026-01-06"))               # seen January 5

    def test_7_payment_that_waited_on_the_claimant(self):
        s = check(*EXAMPLES[6][:1], **EXAMPLES[6][1])["pay"]
        # the form went back on Friday December 19: December 22, 23, 24, then Christmas, then the 26th and the 29th
        self.assertEqual((s["origin"], s["start"], s["due"], alts(s)), ("act", "2025-12-19", "2025-12-29", {"state": "2025-12-31"}))
        self.assertEqual(s["status"], "between")                                                    # paid December 30
        # something done before the insurer said it would pay does not move the start
        early = check("2026-01-05", decision="2025-12-01", act="2025-11-20")["pay"]
        self.assertEqual((early["origin"], early["due"]), ("decision", "2025-12-08"))

    def test_8_rejected_and_out_of_order(self):
        result = D.check(EXAMPLES[7][1], date.fromisoformat(EXAMPLES[7][0]))
        s = by_key(result)
        self.assertEqual(result["problems"], ["items_before_notice", "more_before_items"])
        self.assertEqual((s["pay"]["ready"], s["pay"]["notes"]), (False, ["rejected"]))
        self.assertEqual(s["ack"]["status"], "order")                   # acknowledged before notice was given
        self.assertEqual((s["decide"]["origin"], s["decide"]["notes"], s["decide"]["more"]), ("items", [], None))
        self.assertEqual((s["limit"]["due"], s["limit"]["notes"]), ("2025-05-01", ["rejected"]))    # 60 days after March 2

    def test_nothing_entered_and_dates_that_are_not_dates(self):
        s = check("2025-06-01")
        self.assertEqual([(k, v["ready"], v["needs"]) for k, v in s.items()],
                         [("ack", False, "notice"), ("decide", False, "items"), ("pay", False, "decision"), ("limit", False, "items")])
        self.assertFalse(check("2025-06-01", notice="2025-02-30", items="soon")["ack"]["ready"])
        ahead = check("2025-03-10", notice="2025-03-03")["ack"]
        self.assertEqual((ahead["status"], ahead["days"]), ("open_ok", 8))


def random_claims(count, seed=11):
    rng, out = random.Random(seed), []

    def near(base, lo, hi, chance):
        return (base + timedelta(rng.randint(lo, hi))).isoformat() if rng.random() < chance else ""

    for _ in range(count):
        notice = date(2019, 1, 1) + timedelta(rng.randint(0, 3400))
        items = notice + timedelta(rng.randint(-2, 30))
        decision = items + timedelta(rng.randint(-5, 80))
        entry = {"notice": notice.isoformat() if rng.random() < 0.9 else "", "ack": near(notice, -3, 40, 0.8),
                 "items": items.isoformat() if rng.random() < 0.9 else "", "more": near(items, -3, 30, 0.4),
                 "decision": decision.isoformat() if rng.random() < 0.8 else "", "act": near(decision, -5, 20, 0.3),
                 "paid": near(decision, -10, 60, 0.7), "outcome": "reject" if rng.random() < 0.15 else "pay",
                 "surplus": rng.random() < 0.25, "catastrophe": rng.random() < 0.3}
        out.append(((notice + timedelta(rng.randint(-10, 200))).isoformat(), entry))
    return out


HARNESS = """
const tool = require(process.argv[1]);
let text = "";
process.stdin.on("data", c => text += c);
process.stdin.on("end", () => {
  const job = JSON.parse(text);
  process.stdout.write(JSON.stringify(job.cases.map(c => {
    const result = tool.compute(c[1], c[0], job.rules);
    return { result: result, words: result.steps.map(s => tool.sentences(s, job.rules)) };
  })));
});
"""


def run_script(cases):
    """The page's own script, run by Node on the same claims: [{"result": ..., "words": [...]}, ...]."""
    done = subprocess.run([NODE, "-e", HARNESS, str(SCRIPT)], input=json.dumps({"rules": D.RULES, "cases": cases}),
                          capture_output=True, text=True, timeout=120)
    if done.returncode:
        raise AssertionError(done.stderr[-2000:])
    return json.loads(done.stdout)


@unittest.skipUnless(NODE, "Node is not installed, so the script itself was not run")
class ScriptTests(unittest.TestCase):
    """The script must give what the Python rules give: for the worked examples, and for many random claims."""

    def test_the_script_gives_the_same_dates(self):
        cases = [(today, entry) for today, entry in EXAMPLES] + random_claims(1500)
        got = run_script(cases)
        self.assertEqual(len(got), len(cases))
        for (today, entry), found in zip(cases, got):
            self.assertEqual(found["result"], D.check(entry, date.fromisoformat(today)), (today, entry))

    def test_the_dates_handed_to_the_summary_builder_are_what_was_entered_and_nothing_else(self):
        entry = {"notice": "2025-05-30", "ack": "2025-06-20", "items": "", "more": "", "decision": "2025-07-10", "act": "",
                 "paid": "not a date", "outcome": "reject"}
        code = "const tool = require(process.argv[1]); process.stdout.write(JSON.stringify(tool.timeline(JSON.parse(process.argv[2]))));"
        done = subprocess.run([NODE, "-e", code, str(SCRIPT), json.dumps(entry)], capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr[-500:])
        self.assertEqual(json.loads(done.stdout), ["The insurer got notice of my claim on May 30, 2025.",
                                                   "It acknowledged the claim on June 20, 2025.",
                                                   "It rejected the claim on July 10, 2025."])
        for word in ("late", "deadline", "law", "542"):
            self.assertNotIn(word, done.stdout)

    def test_the_words_say_may_have_and_give_no_advice(self):
        cases = [(today, entry) for today, entry in EXAMPLES] + random_claims(300, seed=5)
        seen = set()
        for found in run_script(cases):
            for step, words in zip(found["result"]["steps"], found["words"]):
                said = " ".join([words["verdict"]] + words["lines"] + [words.get("rule", ""), words["what"]])
                seen.add(step.get("status", "wait"))
                rejected_and_unpaid = step["key"] == "limit" and "rejected" in step["notes"] and not step.get("entered")
                if step.get("status") in ("late", "open_late") and not rejected_and_unpaid:
                    self.assertIn("may have", words["verdict"], words)
                else:
                    self.assertNotIn("may have", words["verdict"], words)
                if rejected_and_unpaid:         # a rejected claim: the limit is shown, and nothing is said about lateness
                    self.assertIn("This limit matters only for a claim the insurer owes.", words["verdict"])
                for never in (" has missed", " has violated", "violat", "broke the law", "you should", "lawsuit", "sue ", "attorney",
                              "undefined", "NaN", "null"):
                    self.assertNotIn(never, said, said)
        self.assertEqual(seen, {"ok", "between", "late", "order", "open_ok", "open_between", "open_late", "wait"})
        # the second worked example, as a reader sees it
        words = run_script([EXAMPLES[1]])[0]["words"]
        self.assertEqual(words[0]["date"], "Monday, June 16, 2025")
        self.assertEqual(words[0]["rule"], "15 days after the insurer got notice of the claim on May 30, 2025.")
        self.assertIn("The count ends on Saturday, June 14, 2025, so the date moves to the next working day.", words[0]["lines"])
        self.assertIn("describe this step as 15 business days, not 15 days. Counted that way, the date is Friday, June 20, 2025.",
                      " ".join(words[0]["lines"]))
        self.assertEqual(words[1]["verdict"], "You entered June 30, 2025. That is 7 days after June 23, 2025, and after the later date "
                                              "above too. The insurer may have been late in accepting or rejecting the claim.")
        self.assertIn("Emancipation Day in Texas (June 19, 2025) is a Texas state holiday in this count. The tool did not skip it.",
                      " ".join(words[1]["lines"]))
        self.assertEqual(words[2]["verdict"], "You entered July 10, 2025. That is 2 days after July 8, 2025. The insurer may have paid late.")
        self.assertEqual(words[3]["verdict"], "You entered July 10, 2025. That is on or before August 1, 2025.")


class ScriptSourceTests(unittest.TestCase):
    """What can be checked in the script without running it."""

    def setUp(self):
        self.source = SCRIPT.read_text(encoding="utf-8")

    def test_no_number_of_days_is_written_in_the_script(self):
        # the limits come from the page's rules block, which the builder prints from odds/deadlines.py
        code = re.sub(r"/\*.*?\*/", "", self.source, flags=re.S)
        self.assertEqual(re.findall(r"\b(?:15|30|45|60|90|18|20)\b", code), [])
        self.assertIn('getElementById("dl-rules")', code)

    def test_every_sentence_about_lateness_says_may_have(self):
        for sentence in re.findall(r'"([^"]*(?:missed|late in|paid late|gone past)[^"]*)"', self.source):
            self.assertIn("may have", sentence)
        self.assertNotIn("has missed", self.source)

    def test_the_script_sends_nothing(self):
        for word in ("fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "localStorage", "document.cookie", ".src =",
                     "navigator.", "location.search", "location.hash", "location.assign", "window.open"):
            self.assertNotIn(word, self.source)
        # One exception, and only one: a reader can carry the dates to the site's own summary builder. The script keeps
        # them in that browser tab's storage under one name and then opens the address the page gave it. Nothing goes
        # into the address and nothing leaves the browser.
        self.assertEqual(self.source.count("sessionStorage"), 1)
        self.assertIn('root.sessionStorage.setItem("co-claim-dates", JSON.stringify({ lines: timeline(read()) }))', self.source)
        self.assertEqual(self.source.count("location.href"), 1)
        self.assertIn('root.location.href = send.getAttribute("data-to");', self.source)


if __name__ == "__main__":
    unittest.main()
