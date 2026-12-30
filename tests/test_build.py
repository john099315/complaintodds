"""Unit tests for the parsers and the page writer. Run: python -m unittest discover -s tests"""
import copy
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import build                                          # noqa: E402
from odds import config, connecticut, deadlines, directory, texas, texas_policies          # noqa: E402
from odds.model import Tally, clean_name, name_forms, name_key, per_100k, slugify, unique_slugs, window_start   # noqa: E402
from odds.render import (ABOUT, DEADLINE_NOTICE, PAID_LINK, RECOVER, Site, fit, gap, moved, moved_text, more_or_fewer, ordinal,    # noqa: E402
                         rate_text, up_or_down, year_change)
from odds.shape import reviews                       # noqa: E402
from odds.tips import TIPS, TIPS_BY_LINE, tips        # noqa: E402

TX_FIELDS = ["complaint_number", "respondent_name", "complainant_role", "reason", "complaint_confirmed_code", "disposition",
             "received_date", "closed_date", "complaint_type", "coverage_type", "coverage_level", "involved_party_type",
             "respondent_id", "respondent_role", "respondent_type", "complainant_type", "keyword"]


def tx_row(num, rid, name, disp, reason="Delays (Claims Handling)", kw="", conf="No", closed="2026-06-15",
           received="2026-05-01", cov="Automobile", role="Ins Co - Licensed/Active", who="Insured"):
    r = dict.fromkeys(TX_FIELDS, "")
    r.update(complaint_number=str(num), respondent_id=str(rid), respondent_name=name, disposition=disp, reason=reason,
             keyword=kw, complaint_confirmed_code=conf, closed_date=closed + "T00:00:00.000",
             received_date=received + "T00:00:00.000", coverage_type=cov, respondent_role=role, complainant_role=who)
    return r


def ct_row(file_no, company, rec=0, sub="Claim Delay", concl="", cov="Individual Private Passenger", subcov="Collision",
           closed="2026-06-15", opened="2026-05-15", status="Closed", disp=""):
    return {"company": company, "file_no": str(file_no), "opened": opened + "T00:00:00.000",
            "closed": (closed + "T00:00:00.000") if closed else "", "coverage": cov, "subcoverage": subcov,
            "reason": "Claim Handling", "subreason": sub, "disposition": disp, "conclusion": concl, "recovery": str(rec),
            "status": status}


def pol_row(org, name, complaints, policies, index="", year=2025, line="Automobile"):
    """One row of the Texas policy file: a company's confirmed complaints, policies and index for a line and year."""
    return {"org_id": str(org), "company_name": name, "naic_id": "", "col1": str(complaints), "col2": str(policies),
            "col3": str(index), "year": str(year), "type_cd": line}


def text(page):
    """A page, or a piece of one, as a reader sees it: no tags, no scripts, one space between words."""
    body = re.sub(r"<script.*?</script>", "", page.split("<body>", 1)[-1], flags=re.S)
    body = re.sub(r"</?(?:a|b|span)\b[^>]*>", "", body)           # words inside a sentence stay together
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body))).strip()


def title(page):
    return html.unescape(re.search(r"<title>(.*?)</title>", page, re.S).group(1))


def check_links(case, pages):
    """Every internal link in every page must point at a page or file that was built."""
    for path, html in pages.items():
        if not path.endswith(".html") or path == "404.html":
            continue
        base = path[: -len("index.html")]
        for href in re.findall(r'href="([^"#?]+)', html):
            if re.match(r"^(https?:|mailto:|tel:)", href) or href.endswith((".css", ".ico", ".svg", ".png", ".woff2")):
                continue                # the stylesheet, the icons and the typefaces are files in assets/, copied by build.py
            parts = [p for p in (base + href).split("/") if p not in ("", ".")]
            out = []
            for p in parts:
                out.pop() if p == ".." else out.append(p)
            target = "/".join(out)
            if not href.endswith(".csv"):
                target += ("/" if out else "") + "index.html"
            case.assertIn(target, pages, f"{path} links to missing {href}")
        case.assertNotIn("None", re.sub(r"<script.*?</script>", "", html, flags=re.S))


class Small(unittest.TestCase):
    """Thresholds lowered so a handful of rows makes companies and topics appear."""

    def setUp(self):
        self._saved = copy.deepcopy(config.STATES)
        self._switches = config.ADSENSE_CLIENT, dict(config.QUOTE_LINKS)
        self._tag, config.GOOGLE_TAG = config.GOOGLE_TAG, ""       # no visit counter unless a test turns it on
        for st in config.STATES.values():
            st.update(min_company=1, min_topic=1, min_topic_page=1, min_topic_company=1)
            st.pop("rank_floor", None)        # the real floor is far above a handful of test rows

    def tearDown(self):
        config.STATES.clear()
        config.STATES.update(self._saved)
        config.ADSENSE_CLIENT, config.QUOTE_LINKS = self._switches
        config.GOOGLE_TAG = self._tag


class TexasTests(Small):
    def rows(self):
        return [
            tx_row(1, 10, "ACME COUNTY MUTUAL INSURANCE COMPANY", "Claim Settled; Information Furnished", kw="TOTAL LOSS"),
            tx_row(2, 10, "ACME COUNTY MUTUAL INSURANCE COMPANY", "Additional Payment Expected; Claim Settled", conf="Yes"),
            tx_row(3, 10, "Acme County Mutual Insurance Company", "Company Position Upheld", reason="Denial Of Claim"),
            # one complaint naming two insurers, with different endings for each
            tx_row(4, 10, "ACME COUNTY MUTUAL INSURANCE COMPANY", "Question of Fact", who="Third Party"),
            tx_row(4, 11, "Beta Insurance Company", "Additional Monies Received", who="Third Party"),
            # an agent is not an insurer and must not count anywhere
            tx_row(5, 99, "SOME AGENCY LLC", "Claim Settled", role="Insurance Agency"),
            # outside the four-year window
            tx_row(6, 10, "ACME COUNTY MUTUAL INSURANCE COMPANY", "Claim Settled", closed="2021-01-10", received="2020-12-01"),
            # another line of insurance
            tx_row(7, 12, "Gamma Lloyds", "Claim Settled", cov="Homeowners", kw="ROOF; HAIL"),
            tx_row(8, 13, "Delta Life", "Cash Surrender Paid", cov="Life & Annuity", reason="Cash Value", who="Beneficiary"),
            # a health plan counts as an insurer for health complaints only
            tx_row(10, 20, "ALPHA HEALTH PLAN OF TEXAS", "Premium Refunded; Information Furnished", cov="Accident and Health",
                   role="Health Maintenance Org", who="Provider", reason="Medical Necessity; Refund Of Premium", kw="EMERGENCY CARE"),
            tx_row(11, 20, "ALPHA HEALTH PLAN OF TEXAS", "Claim Settled", role="Health Maintenance Org"),
            # a self-funded employer plan is outside the state's reach and is not counted
            tx_row(12, 21, "BIG EMPLOYER PLAN", "Claim Settled", cov="Accident and Health", role="Self-Funded / Erisa"),
        ]

    def test_counts(self):
        st = texas.build(self.rows())
        auto = st["lines"]["auto"]
        self.assertEqual(auto["all"].n, 4)                    # complaints 1-4
        self.assertEqual(auto["all"].m["settled"], 2)
        self.assertEqual(auto["all"].m["more"], 2)            # complaint 2 and complaint 4 (via Beta)
        self.assertEqual(auto["all"].m["either"], 3)          # complaint 2 carries both labels and counts once
        self.assertEqual(auto["all"].m["confirmed"], 1)
        acme = next(c for c in auto["companies"] if c["slug"].startswith("acme"))
        self.assertEqual(acme["name"], "Acme County Mutual Insurance Company")
        self.assertEqual(acme["all"].n, 4)
        self.assertEqual(acme["all"].m["either"], 2)          # complaint 4 ended with nothing for Acme
        beta = next(c for c in auto["companies"] if c["slug"].startswith("beta"))
        self.assertEqual((beta["all"].n, beta["all"].m["more"]), (1, 1))
        self.assertEqual(auto["topics"]["total-loss"].n, 1)
        self.assertEqual(auto["topics"]["claim-denied"].m["either"], 0)
        self.assertEqual(auto["segments"]["Third parties, claiming against someone else's insurer"].n, 1)
        self.assertEqual(st["lines"]["home"]["all"].n, 1)
        self.assertEqual(auto["all"].m["fixed"], 0)
        life = st["lines"]["life"]
        self.assertEqual((life["all"].n, life["all"].m["fixed"], life["all"].m["either"]), (1, 1, 0))
        self.assertEqual(life["topics"]["cash-value"].n, 1)
        self.assertEqual(life["segments"]["Beneficiaries"].n, 1)
        health = st["lines"]["health"]
        self.assertEqual((health["all"].n, health["all"].m["fixed"]), (1, 1))      # the plan, not the employer
        self.assertEqual([c["name"] for c in health["companies"]], ["Alpha Health Plan of Texas"])
        self.assertEqual(health["topics"]["medical-necessity"].n, 1)
        self.assertEqual(health["topics"]["emergency-care"].n, 1)
        self.assertEqual(health["topics"]["premium-refund"].m["fixed"], 1)
        self.assertEqual(health["segments"]["Doctors, hospitals and other providers"].n, 1)
        self.assertNotIn("Doctors, hospitals and other providers", auto["segments"])
        self.assertEqual(auto["all"].median_days(), 45)
        self.assertEqual(st["from"], date(2022, 7, 1))        # 48 months ending June 2026

    def test_newest_row_sets_the_window(self):
        st = texas.build(self.rows() + [tx_row(9, 11, "Beta Insurance Company", "Claim Settled", closed="2026-12-20")])
        self.assertEqual((st["from"], st["to"]), (date(2023, 1, 1), date(2026, 12, 20)))


class ConnecticutTests(Small):
    def rows(self):
        return [
            # one complaint, repeated once per reason and conclusion, same recovery on every row
            ct_row(1, "Acme Insurance Company", 1500, "Claim Delay", "Justified"),
            ct_row(1, "Acme Insurance Company", 1500, "Unsatisfactory Settlement/Offer", "Additional Money Received"),
            ct_row(1, "Acme Insurance Company", 1500, "Claim Delay", "Additional Money Received", subcov="Liability"),
            ct_row(2, "Acme Insurance Company", 0, "Claim Denial", disp="Company Position Substantiated"),
            ct_row(3, "Beta Insurance Company (The)", 250.5, "Diminished Value", disp="Company Position Overturned"),
            ct_row(4, "Beta Insurance Company (The)", 0, "Claim Delay", status="Open", closed=""),
            ct_row(5, "Gamma Mutual", 9000, "Claim Denial", cov="Homeowners", subcov="Hazard"),
            ct_row(6, "Delta Health", 700, "Medical Necessity Denial", cov="A & H", subcov="Health Exchange"),
            ct_row(6, "Delta Health", 700, "Denial", cov="Group", subcov="Health Only"),
        ]

    def test_counts(self):
        st = connecticut.build(self.rows())
        auto = st["lines"]["auto"]
        self.assertEqual(auto["all"].n, 3)                    # files 1, 2, 3; the open file is left out
        self.assertEqual(auto["all"].m["money"], 2)
        self.assertEqual(auto["all"].m["justified"], 1)
        self.assertEqual((auto["all"].m["overturned"], auto["all"].m["decided"]), (1, 2))   # file 1 has neither label
        money = auto["all"].money()
        self.assertEqual((money["count"], money["total"]), (2, 1750.5))   # 1500 counted once, not three times
        acme = next(c for c in auto["companies"] if c["slug"].startswith("acme"))
        self.assertEqual((acme["all"].n, acme["all"].m["money"]), (2, 1))
        self.assertEqual(auto["topics"]["claim-delay"].n, 1)
        self.assertEqual(auto["topics"]["lowball-offer"].n, 1)
        names = [c["name"] for c in auto["companies"]]
        self.assertIn("The Beta Insurance Company", names)
        self.assertEqual(st["lines"]["home"]["all"].money()["max"], 9000)
        self.assertEqual(set(st["lines"]), {"auto", "home", "health"})
        health = st["lines"]["health"]
        self.assertEqual((health["all"].n, health["all"].m["money"]), (1, 1))     # one file under two coverage labels
        self.assertEqual(health["topics"]["medical-necessity"].n, 1)
        self.assertEqual(health["segments"]["Health exchange plans"].n, 1)


class HelperTests(unittest.TestCase):
    def test_names_and_slugs(self):
        self.assertEqual(clean_name("USAA CASUALTY INSURANCE COMPANY"), "USAA Casualty Insurance Company")
        self.assertEqual(clean_name("ALLSTATE VEHICLE AND PROPERTY INSURANCE COMPANY"), "Allstate Vehicle and Property Insurance Company")
        self.assertEqual(clean_name("State Farm Lloyds"), "State Farm Lloyds")
        self.assertEqual(clean_name("TRAVELERS HOME AND MARINE INSURANCE COMPANY, THE"), "The Travelers Home and Marine Insurance Company")
        self.assertEqual(clean_name("Guardian Life Insurance Company of America, The"), "The Guardian Life Insurance Company of America")
        self.assertEqual(slugify("State Farm Fire & Casualty Company"), "state-farm-fire-and-casualty-company")
        self.assertEqual(unique_slugs(["A B", "A-B"]), {"A B": "a-b", "A-B": "a-b-2"})

    def test_window(self):
        self.assertEqual(window_start(date(2026, 12, 22), 48), date(2023, 1, 1))
        self.assertEqual(window_start(date(2027, 1, 3), 48), date(2023, 2, 1))

    def test_every_topic_has_its_sentence(self):
        self.assertEqual(set(config.TOPICS), set(ABOUT))
        for mapping in (config.TX_REASONS, config.TX_KEYWORDS, config.CT_SUBREASONS):
            self.assertLessEqual(set(mapping.values()), set(config.TOPICS))

    def test_tally(self):
        t = Tally()
        for amount in (100, 300, 500, 700):
            t.add({"money"}, days=10, amount=amount)
        t.add(set(), days=30)
        self.assertEqual((t.n, t.m["money"], t.median_days()), (5, 4, 10))
        self.assertEqual(t.money()["median"], 400)

    def test_tally_counts_days_to_close(self):
        t = Tally()
        for days in (5, 30, 31, 60, 90, 91, None, -3):
            t.add(set(), days=days)
        self.assertEqual((t.n, t.timed()), (8, 6))             # no date and a negative count are not timed
        self.assertEqual([t.closed_within(d) for d in (30, 60, 90)], [2, 4, 5])
        self.assertEqual((Tally().timed(), Tally().closed_within(30), Tally().median_days()), (0, 0, None))

    def test_name_forms_drop_whole_words_from_the_end(self):
        self.assertEqual(name_forms("Progressive County Mutual Insurance Company"),
                         (["Progressive County Mutual Insurance Company", "Progressive County Mutual Insurance"], ["Progressive County Mutual"]))
        self.assertEqual(name_forms("Health Care Service Corporation, a Mutual Legal Reserve Company"),
                         (["Health Care Service Corporation, a Mutual Legal Reserve Company", "Health Care Service Corporation"], []))
        self.assertEqual(name_forms("MGA Insurance Company, Inc."), (["MGA Insurance Company, Inc.", "MGA Insurance Company", "MGA Insurance"], []))
        self.assertEqual(name_forms("State Farm Fire and Casualty Company"), (["State Farm Fire and Casualty Company", "State Farm Fire and Casualty"], []))
        self.assertEqual(name_forms("Plymouth Rock Assurance Corporation"), (["Plymouth Rock Assurance Corporation", "Plymouth Rock Assurance"], []))
        for whole in ("United Services Automobile Association", "Mid-Century Insurance Company of Texas", "State Farm Lloyds",
                      "CaremarkPCS Health, L.L.C. dba CVS Caremark", "Texas Windstorm Insurance Association", "ConnectiCare Inc"):
            self.assertEqual(name_forms(whole), ([whole], []))
        self.assertEqual(name_key("TRAVELERS HOME AND MARINE INSURANCE COMPANY, THE"), name_key("The Travelers Home & Marine Insurance Company"))


class PolicyTests(Small):
    """The Texas policy file: its parser, the match to the complaint records, and the pages built from it."""

    def setUp(self):
        super().setUp()
        config.STATES["tx"]["policies"]["min_policies"] = 1000

    def rows(self):
        return [
            pol_row(10, "ACME COUNTY MUTUAL INSURANCE COMPANY", 3, 60000, 0.61),
            pol_row(11, "A DIFFERENT COMPANY", 1, 5000, 2.44),              # Beta's number under another name: no match
            pol_row(30, "BIG QUIET INSURANCE COMPANY, THE", 0, 40000, 0),   # no page on the site, still compared
            pol_row(31, "TINY INSURANCE COMPANY", 2, 500, 48.89),           # too few policies to compare
            pol_row(32, "NO COUNT INSURANCE COMPANY", "", 2000),            # the state gives no complaint count
            pol_row(33, "LISTED TWICE INSURANCE COMPANY", 1, 1000, 12.22),
            pol_row(33, "LISTED TWICE INSURANCE COMPANY", 2, 1500, 16.3),
            pol_row(34, "NO POLICIES INSURANCE COMPANY", 4, 0),
            pol_row(10, "ACME COUNTY MUTUAL INSURANCE COMPANY", 9, 50000, 1.5, year=2024),      # an older year
            pol_row(12, "GAMMA LLOYDS", 1, 20000, 0.83, line="Homeowners"),
            pol_row(35, "OTHER HOME INSURANCE COMPANY", 2, 30000, 1.11, line="Homeowners"),
            pol_row(20, "ALPHA HEALTH PLAN OF TEXAS", 5, 1000, 1, line="Accident and Health"),  # a line that is not used
        ]

    def state(self, complaints=(), policies=()):
        st = texas.build(TexasTests.rows(None) + list(complaints))
        texas_policies.attach(st, self.rows() + list(policies))
        return st

    def test_parser(self):
        out = texas_policies.build(self.rows())
        self.assertEqual(set(out), {"auto", "home"})
        auto = out["auto"]
        # the newest year, and totals over every row of it that has a policy count
        self.assertEqual((auto["year"], auto["complaints"], auto["policies"]), (2025, 9, 110000))
        self.assertEqual(set(auto["companies"]), {"10", "11", "30", "31", "32"})     # not the one listed twice
        acme = auto["companies"]["10"]
        self.assertEqual((acme["complaints"], acme["policies"], acme["rate"], acme["index"]), (3, 60000, 5.0, 0.61))
        self.assertEqual(auto["companies"]["30"]["rate"], 0.0)
        self.assertIsNone(auto["companies"]["32"]["rate"])
        self.assertIsNone(auto["companies"]["32"]["index"])
        self.assertEqual(out["home"]["companies"]["12"]["policies"], 20000)
        # numbers written with a decimal point are read; anything else is treated as missing
        odd = texas_policies.build([pol_row(1, "A", "2.0", "1000.0", "1.50"), pol_row(2, "B", "n/a", "3000", "x"),
                                    pol_row(3, "C", 1, "many")])["auto"]
        self.assertEqual((odd["complaints"], odd["policies"], set(odd["companies"])), (2, 4000, {"1", "2"}))
        self.assertEqual((odd["companies"]["1"]["index"], odd["companies"]["2"]["rate"]), (1.5, None))

    def test_a_year_still_being_loaded_is_not_used(self):
        early = [pol_row(10, "ACME COUNTY MUTUAL INSURANCE COMPANY", 1, 30000, 1, year=2026)]
        self.assertEqual(texas_policies.build(self.rows() + early)["auto"]["year"], 2025)
        full = early + [pol_row(30, "BIG QUIET INSURANCE COMPANY, THE", 2, 75000, 1, year=2026)]
        self.assertEqual(texas_policies.build(self.rows() + full)["auto"]["year"], 2026)
        # policy counts are in, but the state has not filled in the complaint counts yet
        blank = [pol_row(10 + i, f"COMPANY {i}", "", 40000, year=2026) for i in range(3)]
        self.assertEqual(texas_policies.build(self.rows() + blank)["auto"]["year"], 2025)

    def test_names_must_agree(self):
        same = texas_policies.name_key
        self.assertEqual(same("TRAVELERS HOME AND MARINE INSURANCE COMPANY, THE"), same("The Travelers Home & Marine Insurance Company"))
        self.assertEqual(same("ALLSTATE TEXAS LLOYD'S"), same("Allstate Texas Lloyds"))
        self.assertNotEqual(same("GEICO COUNTY MUTUAL INSURANCE COMPANY"), same("GEICO TEXAS COUNTY MUTUAL INSURANCE COMPANY"))

    def test_match(self):
        st = self.state()
        auto = st["lines"]["auto"]
        acme = next(c for c in auto["companies"] if c["slug"].startswith("acme"))
        beta = next(c for c in auto["companies"] if c["slug"].startswith("beta"))
        self.assertEqual((acme["id"], acme["policy"]["policies"], acme["policy"]["complaints"]), ("10", 60000, 3))
        self.assertNotIn("policy", beta)                      # same number, different name: never guessed
        rates = auto["rates"]
        self.assertEqual((rates["year"], rates["matched"], rates["floor"]), (2025, 1, 1000))
        self.assertAlmostEqual(rates["rate"], per_100k(9, 110000))
        # lowest rate first; the insurer under the floor and the one with no count are left out
        self.assertEqual([r["name"] for r in rates["rows"]],
                         ["The Big Quiet Insurance Company", "Acme County Mutual Insurance Company", "A Different Company"])
        self.assertIs(rates["rows"][1]["co"], acme)
        self.assertIsNone(rates["rows"][0]["co"])
        self.assertEqual(st["lines"]["home"]["companies"][0]["policy"]["policies"], 20000)
        self.assertNotIn("rates", st["lines"]["health"])
        self.assertNotIn("rates", st["lines"]["life"])

    def test_pages(self):
        # ten more insurers with two complaints each, so that the ranking page exists too
        more = [tx_row(100 + i, 100 + i // 2, f"Insurer Number {i // 2} Company", "Claim Settled") for i in range(20)]
        states = [self.state(more), connecticut.build(ConnecticutTests.rows(None))]
        pages = Site(states, date(2026, 12, 27)).build()
        check_links(self, pages)
        page = pages["texas/auto-insurance/complaint-rates/index.html"]
        self.assertIn("<h1>Texas auto insurers by complaints per policy</h1>", page)
        self.assertIn("counts 9 confirmed complaints against auto insurers and 110,000 active auto insurance policies", page)
        self.assertIn("<b>8.2</b> confirmed complaints for every 100,000 policies", page)
        self.assertIn("3 insurers had at least 1,000 policies. One of them, The Big Quiet Insurance Company, had no confirmed complaints.", page)
        self.assertIn("The highest rate was <b>20.0</b>, at A Different Company: 1 confirmed complaint and 5,000 policies.", page)
        self.assertIn("A low rate is not a guarantee.", page)
        self.assertIn('<a href="../../../texas/auto-insurance/acme-county-mutual-insurance-company/">Acme County Mutual Insurance Company</a>', page)
        self.assertNotIn("Tiny Insurance Company", page)
        self.assertNotIn("No Count Insurance Company", page)
        self.assertIn("pa9u-9s9w", page)                      # the source note names the policy file
        self.assertIn('aria-label="Breadcrumb"', page)
        self.assertTrue("texas/home-insurance/complaint-rates/index.html" in pages)
        self.assertFalse([p for p in pages if "complaint-rates" in p and not p.startswith(("texas/auto-", "texas/home-"))])
        self.assertIn("/texas/auto-insurance/complaint-rates/</loc>", pages["sitemap.xml"])
        # linked from the line page, the ranking page, the state page, the findings and the method page
        there = 'texas/auto-insurance/complaint-rates/"'
        self.assertIn('href="../../' + there, pages["texas/auto-insurance/index.html"])
        self.assertIn('href="../../../' + there, pages["texas/auto-insurance/rankings/index.html"])
        self.assertIn('href="../../../' + there, pages["texas/auto-insurance/beta-insurance-company/index.html"])
        self.assertIn('href="../' + there, pages["texas/index.html"])
        self.assertIn('href="../' + there, pages["findings/index.html"])
        self.assertIn('href="../' + there, pages["method/index.html"])
        self.assertIn("Confirmed complaints for every 100,000 policies.", pages["method/index.html"])
        self.assertNotIn("complaint-rates", pages["texas/health-insurance/index.html"])
        # the line page's new column, and each kind of company page
        line = pages["texas/auto-insurance/index.html"]
        self.assertIn("Confirmed per 100,000 policies, 2025</button></th>", line)
        self.assertIn('data-v="5.000"', line)
        acme = pages["texas/auto-insurance/acme-county-mutual-insurance-company/index.html"]
        self.assertIn("In 2025 Texas confirmed 3 auto insurance complaints against this company. It had 60,000 active auto insurance policies", acme)
        self.assertIn("<b>5.0</b> confirmed complaints for every 100,000 policies, against 8.2 for all auto insurers", acme)
        self.assertIn("complaint index for the company was 0.61", acme)
        self.assertIn("The count is small", acme)
        beta = pages["texas/auto-insurance/beta-insurance-company/index.html"]
        self.assertIn("do not list this company for auto insurance", beta)
        self.assertNotIn("for every 100,000 policies", beta)
        # the table to download carries the same figures at the end of each row
        sheet = pages["texas/auto-insurance/insurers.csv"].splitlines()
        self.assertTrue(sheet[0].endswith(",Source,Policy year,Confirmed complaints in policy year,Policies in force at year end,"
                                          "Confirmed complaints per 100000 policies,State complaint index,Policy count source"))
        self.assertIn(",2025,9,110000,8.18,,https://data.texas.gov/", sheet[1])
        acme_row = next(r for r in sheet if r.startswith("Texas,Auto insurance,Acme County Mutual"))
        self.assertIn(",2025,3,60000,5.00,0.61,https://data.texas.gov/", acme_row)
        beta_row = next(r for r in sheet if r.startswith("Texas,Auto insurance,Beta Insurance Company"))
        self.assertTrue(beta_row.endswith(",,,,,,"))
        self.assertNotIn("Policy year", pages["connecticut/auto-insurance/insurers.csv"])
        self.assertNotIn("Policy year", pages["texas/health-insurance/insurers.csv"])

    def test_small_books_get_counts_but_no_rate(self):
        config.STATES["tx"]["policies"]["min_policies"] = 100000
        big = [pol_row(40, "LARGE INSURANCE COMPANY", 30, 500000, 1), pol_row(41, "LARGER INSURANCE COMPANY", 80, 900000, 1.5)]
        st = self.state(policies=big)
        self.assertEqual([r["name"] for r in st["lines"]["auto"]["rates"]["rows"]], ["Large Insurance Company", "Larger Insurance Company"])
        self.assertNotIn("rates", st["lines"]["home"])        # fewer than two insurers to compare: no measure at all
        pages = Site([st], date(2026, 12, 27)).build()
        check_links(self, pages)
        self.assertFalse("texas/home-insurance/complaint-rates/index.html" in pages)
        acme = pages["texas/auto-insurance/acme-county-mutual-insurance-company/index.html"]
        self.assertIn("Texas lists 60,000 active auto insurance policies for this company at the end of 2025, and confirmed 3 complaints", acme)
        self.assertIn("only for insurers with at least 100,000 policies", acme)
        self.assertNotIn("for every 100,000 policies", acme)
        self.assertIn('data-v="">', pages["texas/auto-insurance/index.html"])      # a dash that sorts last

    def test_rate_text(self):
        self.assertEqual([rate_text(x) for x in (0, 16.477, 597.07, 1054.87, 0.0248)], ["0", "16.5", "597.1", "1,054.9", "0.02"])

    def test_a_bad_policy_file_stops_the_build(self):
        import csv
        import tempfile
        saved = build.DATA, dict(build.MIN_POLICY_ROWS)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                build.DATA = Path(tmp)
                build.MIN_POLICY_ROWS["tx"] = 5
                st = texas.build(TexasTests.rows(None))
                with self.assertRaises(SystemExit):                # no file yet
                    build.load_policies("tx", st)

                def write(rows, fields):
                    with open(Path(tmp) / "tx_policies.csv", "w", encoding="utf-8", newline="") as f:
                        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
                        w.writeheader()
                        w.writerows(rows)

                fields = list(pol_row(1, "x", 1, 1))
                write(self.rows()[:3], fields)
                with self.assertRaises(SystemExit):                # too few rows
                    build.load_policies("tx", st)
                write(self.rows(), [f for f in fields if f != "col2"])
                with self.assertRaises(SystemExit):                # a column was renamed or dropped
                    build.load_policies("tx", st)
                write(self.rows(), fields)
                with self.assertRaises(SystemExit):                # too few insurers to compare
                    build.load_policies("tx", texas.build(TexasTests.rows(None)))
                # a file that passes: both lines have ten insurers, and its counts for 2026 are the ones we count
                good = [pol_row(10, "ACME COUNTY MUTUAL INSURANCE COMPANY", 1, 60000, 1, year=2026),
                        pol_row(11, "BETA INSURANCE COMPANY", 0, 5000, 0, year=2026),
                        pol_row(12, "GAMMA LLOYDS", 0, 20000, 0, year=2026, line="Homeowners")]
                for i in range(10):
                    good += [pol_row(200 + i, f"FILLER {i} INSURANCE COMPANY", i, 9000, 1, year=2026, line=line)
                             for line in ("Automobile", "Homeowners")]
                write(good, fields)
                st = texas.build(TexasTests.rows(None))
                build.load_policies("tx", st)
                self.assertEqual((st["lines"]["auto"]["rates"]["year"], st["lines"]["auto"]["rates"]["matched"]), (2026, 2))
                self.assertEqual(texas_policies.recount(st["lines"]["auto"]), 2)
                # the same file with counts that are not the ones in the complaint records
                good[0], good[1] = dict(good[0], col1="7"), dict(good[1], col1="3")
                write(good, fields)
                with self.assertRaises(SystemExit):
                    build.load_policies("tx", texas.build(TexasTests.rows(None)))
        finally:
            build.DATA = saved[0]
            build.MIN_POLICY_ROWS.clear()
            build.MIN_POLICY_ROWS.update(saved[1])


class SiteTests(Small):
    def test_every_internal_link_points_at_a_page(self):
        states = [texas.build(TexasTests.rows(None)), connecticut.build(ConnecticutTests.rows(None))]
        pages = Site(states, date(2026, 12, 27)).build()
        self.assertIn("index.html", pages)
        self.assertIn("texas/auto-insurance/acme-county-mutual-insurance-company/index.html", pages)
        self.assertIn("texas/health-insurance/alpha-health-plan-of-texas/index.html", pages)
        self.assertIn("texas/life-insurance/index.html", pages)
        self.assertIn("sitemap.xml", pages)
        sheet = pages["connecticut/auto-insurance/insurers.csv"].splitlines()
        self.assertTrue(sheet[0].startswith("State,Insurance,Company,Known as,Complaints,Money recovered: complaints"))
        self.assertTrue(sheet[1].startswith("Connecticut,Auto insurance,All auto insurers,,3,2,66.7,"))
        self.assertIn('"@type": "FAQPage"', pages["texas/index.html"])
        self.assertIn('"@type": "Dataset"', pages["texas/auto-insurance/index.html"])
        check_links(self, pages)
        # without the policy file, nothing mentions complaints per policy
        self.assertFalse([p for p in pages if "complaint-rates" in p])
        self.assertNotIn("per policy", pages["texas/auto-insurance/index.html"] + pages["method/index.html"]
                         + pages["texas/auto-insurance/acme-county-mutual-insurance-company/index.html"])
        self.assertTrue(pages["texas/auto-insurance/insurers.csv"].splitlines()[0].endswith(",Closed through,Source"))

    def test_preview_is_one_page_without_links(self):
        states = [texas.build(TexasTests.rows(None)), connecticut.build(ConnecticutTests.rows(None))]
        pages = Site(states, date(2026, 12, 27), preview=True).build()
        self.assertEqual(list(pages), ["index.html"])
        self.assertNotIn('href="texas/', pages["index.html"])
        self.assertIn('id="lb-out"', pages["index.html"])


ACME = "ACME COUNTY MUTUAL INSURANCE COMPANY"
HCSC = "HEALTH CARE SERVICE CORPORATION, A MUTUAL LEGAL RESERVE COMPANY"


def bigger_texas():
    """Enough Texas rows for percentages, a ranking, two full years and a company the config knows by another name.

    Auto: 100 complaints, 62 of them settled or with more money. Acme has 60 (30 a year, 12 then 18 ending that way),
    Beta Lloyds 20 and ten small insurers 2 each. Health: 30 complaints, all naming the Blue Cross company.
    """
    rows, number = [], iter(range(1000, 9999))

    def add(count, rid, name, disp, **kw):
        rows.extend(tx_row(next(number), rid, name, disp, **kw) for _ in range(count))

    add(12, 10, ACME, "Claim Settled", closed="2025-06-15", received="2025-06-05")                             # 10 days
    add(18, 10, ACME, "Company Position Upheld", closed="2025-06-15", received="2025-05-01", reason="Denial Of Claim")  # 45 days
    add(18, 10, ACME, "Additional Payment Expected", closed="2026-06-15", received="2026-06-05")               # 10 days
    add(12, 10, ACME, "Company Position Upheld", closed="2026-06-15", received="2026-03-07", reason="Denial Of Claim")  # 100 days
    add(20, 11, "Beta Lloyds", "Claim Settled")                                                                # 45 days
    for i in range(10):
        add(2, 100 + i, f"Insurer Number {i} Company", "Claim Settled" if i < 6 else "Company Position Upheld")
    add(25, 20, HCSC, "Claim Settled", cov="Accident and Health", reason="Denial Of Claim")
    add(5, 20, "Blue Cross and Blue Shield of Texas, A Division of Health Care Service Corporation", "Information Furnished",
        cov="Accident and Health")
    add(3, 12, "Gamma Lloyds", "Claim Settled", cov="Homeowners", kw="ROOF")
    return rows


def bigger_connecticut():
    """Connecticut health: 40 files against Anthem. 10 overturned with money back, 15 upheld, 15 with neither label."""
    rows = [ct_row(i, "Anthem Health Plans, Inc", 500, "Claim Denial", cov="A & H", subcov="A & H", disp="Company Position Overturned")
            for i in range(10)]
    rows += [ct_row(10 + i, "Anthem Health Plans, Inc", 0, "Claim Denial", cov="A & H", subcov="A & H", disp="Company Position Substantiated")
             for i in range(15)]
    rows += [ct_row(25 + i, "Anthem Health Plans, Inc", 0, "Claim Delay", cov="A & H", subcov="A & H") for i in range(15)]
    rows += [ct_row(50 + i, "Standard Fire Insurance Company (The)", 900 if i < 2 else 0, closed="2026-06-20") for i in range(4)]
    return rows


class ConfigTests(Small):
    """What the config and the tips promise, checked without building a page."""

    def test_every_brand_in_config_has_its_source(self):
        for st in config.STATES.values():
            keys = [name_key(legal) for legal in st["brands"]]
            self.assertEqual(len(keys), len(set(keys)))
            for legal, (brand, url) in st["brands"].items():
                self.assertTrue(brand and brand != legal)
                self.assertTrue(url.startswith("https://"), url)
                # County mutuals write for several unrelated programs, so they carry no such name. The one exception
                # is AAA's own: its page says this company provides AAA insurance for Texas residents.
                if legal != "Auto Club County Mutual Insurance Company":
                    self.assertNotIn("county mutual", legal.lower())
                close, loose = name_forms(legal)                        # a short form is the name with whole words off the end
                for form in close + loose:
                    self.assertTrue(legal.startswith(form) and (form == legal or legal[len(form)] in " ,"), (legal, form))
                    self.assertGreaterEqual(len(form.split()), 2)

    def test_brand_is_read_from_config(self):
        tx, ct = texas.build(bigger_texas()), connecticut.build(bigger_connecticut())
        health = tx["lines"]["health"]["companies"][0]
        self.assertEqual(health["name"], "Health Care Service Corporation, a Mutual Legal Reserve Company")
        self.assertEqual((health["brand"], health["brand_source"]), ("Blue Cross and Blue Shield of Texas", "https://www.bcbstx.com/"))
        acme = tx["lines"]["auto"]["companies"][0]
        self.assertEqual((acme["name"], acme["brand"], acme["brand_source"]), ("Acme County Mutual Insurance Company", "", ""))
        # matched on any spelling the state uses, and a name in the config that matches no company is reported
        fire = ct["lines"]["auto"]["companies"][0]
        self.assertEqual((fire["name"], fire["brand"]), ("The Standard Fire Insurance Company", "Travelers"))
        self.assertIn("Celtic Insurance Company", tx["brands_unused"])
        self.assertNotIn("Health Care Service Corporation, a Mutual Legal Reserve Company", tx["brands_unused"])
        auto = tx["lines"]["auto"]["all"]
        self.assertEqual((auto.timed(), auto.closed_within(30), auto.closed_within(60), auto.median_days()), (100, 30, 88, 45))

    def test_the_regulators_steps_name_the_pages_they_come_from(self):
        for code, host in (("tx", "https://www.tdi.texas.gov/"), ("ct", "https://portal.ct.gov/cid/")):
            proc = config.STATES[code]["process"]
            self.assertTrue(proc["summary"].endswith(".") and proc["read"])
            for key, (label, url) in proc["pages"].items():
                # every page is the department's own; the Texas complaint system is kept for it at another address
                self.assertTrue(label and (url.startswith(host) or (key == "portal" and url == config.TDI_PORTAL)), url)
            used = set()
            for said, key in proc["steps"] + proc["limits"] + [proc["time"]] + [proc[k] for k in ("time_whole",) if k in proc]:
                self.assertIn(key, proc["pages"])
                self.assertTrue(said.endswith("."), said)
                used.add(key)
            self.assertEqual(used, set(proc["pages"]))          # no page is listed that nothing was read from

    def test_measure_names_say_what_is_counted(self):
        tx, ct = config.STATES["tx"], config.STATES["ct"]
        self.assertEqual((tx["metrics"]["more"], tx["short"]["more"]), ("More money paid or due", "More money paid or due"))
        self.assertEqual(tx["metrics"]["either"], "Settled or more money paid or due")
        self.assertIn("Other sites may count only money already received", dict(tx["definitions"])["More money paid or due"])
        self.assertEqual((ct["metrics"]["overturned"], ct["short"]["overturned"]),
                         ("Company overturned, share of all complaints", "Overturned, of all complaints"))
        self.assertEqual([k for k, _ in ct["definitions"]], ["Money recovered", "Typical recovery", "Found justified",
                                                             "Company overturned, share of all complaints",
                                                             "Company overturned, share of complaints upheld or overturned"])

    def test_every_problem_has_its_points(self):
        self.assertEqual(set(TIPS), set(config.TOPICS))
        for key, points in list(TIPS.items()) + list(TIPS_BY_LINE.items()):
            self.assertTrue(2 <= len(points) <= 4, key)
            for point in points:
                self.assertTrue(point.endswith(".") and len(point) <= 130, point)
        for line_key, topic in TIPS_BY_LINE:
            self.assertIn(line_key, config.LINES)
            self.assertNotEqual(tips(line_key, topic), TIPS[topic])
        self.assertEqual(tips("auto", "loss-of-use"), TIPS["loss-of-use"])


class SearchFixTests(Small):
    """The question pages, familiar names, titles, company sentences, rankings, footer dates, labels and problem tips."""

    def setUp(self):
        super().setUp()
        self.states = [texas.build(bigger_texas()), connecticut.build(bigger_connecticut())]
        self.site = Site(self.states, date(2026, 12, 27))
        self.pages = self.site.build()
        self.acme = "texas/auto-insurance/acme-county-mutual-insurance-company/index.html"
        self.blue = "texas/health-insurance/health-care-service-corporation-a-mutual-legal-reserve-company/index.html"
        self.anthem = "connecticut/health-insurance/anthem-health-plans-inc/index.html"

    def test_links(self):
        check_links(self, self.pages)

    # ---- 1. question pages ----
    def test_question_pages_exist_and_are_linked(self):
        for slug, regulator in (("texas", "Texas Department of Insurance"), ("connecticut", "Connecticut Insurance Department")):
            name = slug.capitalize()
            asked = {f"{slug}/does-a-complaint-work/": f"Does filing a complaint with the {regulator} work?",
                     f"{slug}/how-long-does-a-complaint-take/": f"How long does a {name} insurance complaint take?",
                     f"{slug}/what-happens-after-you-file/": f"What happens after you file a {name} insurance complaint?"}
            for path, question in asked.items():
                self.assertIn(f"<h1>{question}</h1>", self.pages[path + "index.html"])
                self.assertIn(f"/{path}</loc>", self.pages["sitemap.xml"])
                self.assertIn(f'href="{path}"', self.pages["index.html"])                              # the home page
                self.assertIn(f'href="../{path}"', self.pages[f"{slug}/index.html"])                    # the state page
            # the footer of that state's pages, and only that state's
            foot = self.pages[self.acme if slug == "texas" else self.anthem].split('<footer class="foot">')[1]
            other = "connecticut" if slug == "texas" else "texas"
            for path in asked:
                self.assertIn(f'href="../../../{path}"', foot)
            self.assertNotIn(f"{other}/does-a-complaint-work/", foot)
        self.assertNotIn("does-a-complaint-work", self.pages["method/index.html"].split('<footer class="foot">')[1])

    def test_state_page_answers_in_one_sentence_each(self):
        page = self.pages["texas/index.html"]
        block = page.split("<h2>Common questions</h2>")[1].split("</section>")[0]
        answers = re.findall(r"<p>(.*?)</p>", block)
        self.assertEqual(len(answers), 4)                                  # the three every state has, and who draws the most
        for a in answers:
            said, link = a.split(" <a ", 1)
            self.assertEqual(said.count(". ") + said.count("? "), 0, said)       # one sentence, then the link
            self.assertIn("href=", link)
        said = text(block)
        self.assertIn("ran from 62% for auto insurance to 100% for home insurance", said)
        self.assertIn("Half of the complaints were closed within 45 days of being filed.", said)
        self.assertIn('"@type": "FAQPage"', page)

    def test_does_a_complaint_work(self):
        page = text(self.pages["texas/does-a-complaint-work/index.html"])
        # each line's share of the main outcome, in the table
        self.assertIn("Auto insurance 100 62%", page)
        self.assertIn("Health insurance 30 83%", page)
        # the problems with the highest and the lowest share, with their counts
        self.assertIn("Auto insurance. Highest share: claim delays, 89% of 70 complaints. Lowest share: denied claims, 0% of 30 complaints.", page)
        self.assertIn("A complaint that ended with payment does not prove the complaint caused the payment.", page.split("By type of insurance")[0])
        # no spread is printed from insurers too small for a percentage
        self.assertNotIn("From insurer to insurer", page)
        # Connecticut's page is led by its own main outcome
        self.assertIn("Health insurance 40 25%", text(self.pages["connecticut/does-a-complaint-work/index.html"]))

    def test_the_spread_between_insurers(self):
        config.STATES["tx"]["min_company"] = 10             # pages only for insurers with enough complaints to compare
        st = texas.build(bigger_texas())
        self.assertEqual([c["name"] for c in st["lines"]["auto"]["companies"]], ["Acme County Mutual Insurance Company", "Beta Lloyds"])
        pages = Site([st], date(2026, 12, 27)).build()
        check_links(self, pages)
        page = text(pages["texas/does-a-complaint-work/index.html"])
        self.assertIn("From insurer to insurer A high share is not a grade.", page)
        self.assertIn("Auto insurance. Among the 2 insurers with at least 10 complaints, the share ran from 50% at Acme County Mutual "
                      "Insurance Company to 100% at Beta Lloyds. See all 2 insurers.", page)
        # with ten or more insurers big enough to rank, the same sentence leads to the ranking
        config.STATES["tx"]["min_company"] = 1
        many = bigger_texas() + [tx_row(7000 + i, 200 + i // 20, f"Large Insurer {i // 20} Company",
                                        "Claim Settled" if i % 20 < i // 20 else "Question of Fact") for i in range(200)]
        config.STATES["tx"]["min_company"] = 10
        pages = Site([texas.build(many)], date(2026, 12, 27)).build()
        page = pages["texas/does-a-complaint-work/index.html"]
        self.assertIn("Among the 12 insurers with at least 20 complaints, the share ran from 0% at Large Insurer 0 Company to 100% at "
                      "Beta Lloyds.", text(page))
        self.assertIn('<a href="../../texas/auto-insurance/rankings/">See all 12, ranked</a>', page)

    def test_how_long_a_complaint_takes(self):
        raw = self.pages["texas/how-long-does-a-complaint-take/index.html"]
        page = text(raw)
        self.assertIn("Auto insurance 100 45 days 30% 88% 88%", page)          # median, then within 30, 60 and 90 days
        self.assertIn("Health insurance 30 45 days 0% 100% 100%", page)
        self.assertIn("Home insurance 3 45 days – – –", page)                   # under 20 complaints: no percentage
        self.assertIn('data-tip="30 of 100 complaints"', raw)
        # what the department's complaint system says about the wait, with a link to its sign-in page
        self.assertIn("The department's online complaint system says that after you file you will get a response or a status "
                      "on your complaint within 90 days. Source: Texas Department of Insurance, The department's online "
                      "complaint system, sign-in page.", page)
        self.assertIn(f'<a href="{html.escape(config.TDI_PORTAL)}">', raw)
        # the one time limit the regulator's own page states, with a link to that page
        self.assertIn("the department says auto and home insurers have 15 days to respond to it and can ask for 10 more.", page)
        self.assertIn('<a href="https://www.tdi.texas.gov/consumer/auto-insurance-complaint.html">', raw)
        self.assertIn("Only closed complaints are counted.", page)
        del self.states[0]["process"]["time"], self.states[0]["process"]["time_whole"]      # nothing read: nothing said
        again = Site(self.states, date(2026, 12, 27)).build()["texas/how-long-does-a-complaint-take/index.html"]
        self.assertNotIn("tdi.texas.gov", again.split("<main>")[1].split("</main>")[0])

    def test_what_happens_after_you_file(self):
        raw = self.pages["texas/what-happens-after-you-file/index.html"]
        steps = raw.split('<ol class="steps">')[1].split("</ol>")[0]
        self.assertEqual(steps.count("<li>"), len(config.STATES["tx"]["process"]["steps"]))
        for _, url in config.STATES["tx"]["process"]["pages"].values():
            self.assertIn(f'href="{html.escape(url)}"', raw)                    # every page that was read is linked
            self.assertTrue(url.startswith("https://www.tdi.texas.gov/") or url == config.TDI_PORTAL)
        page = text(raw)
        self.assertIn("The steps, as the department describes them", page)
        self.assertIn("What the department says it cannot do", page)
        self.assertIn("Nothing here is legal advice.", page)
        self.assertIn("What the records show about how complaints ended", page)
        self.assertIn("Auto insurance 100 62%", page)
        ct = self.pages["connecticut/what-happens-after-you-file/index.html"]
        self.assertIn('href="https://portal.ct.gov/cid/consumer-resource-library/the-complaint-process"', ct)
        # one page read: named once under the steps and once under the limits, not after every step
        self.assertEqual(ct.count('Source: <a href="https://portal.ct.gov/cid/consumer-resource-library/the-complaint-process">'), 2)
        # a page does not link to itself from its own filing steps
        self.assertNotIn("What happens after you file</a>", raw.split("<main>")[1].split("</main>")[0])
        # with no regulator page read, the page gives the records and a link to the regulator, and no steps
        del self.states[0]["process"]
        again = Site(self.states, date(2026, 12, 27)).build()
        check_links(self, again)
        bare = text(again["texas/what-happens-after-you-file/index.html"])
        self.assertNotIn("as the department describes them", bare)
        self.assertIn("For the steps, see the Texas Department of Insurance complaint page.", bare)
        self.assertIn("Auto insurance 100 62%", bare)
        self.assertIn("The department sends your complaint to the company and reviews its response.", text(again["texas/index.html"]))

    # ---- 2. names people know ----
    def test_brand_is_shown(self):
        raw = self.pages[self.blue]
        page = text(raw)
        self.assertEqual(title(raw), "Blue Cross and Blue Shield of Texas complaints: 83% settled or more money, Texas health")
        self.assertIn("<h1>Health Care Service Corporation, a Mutual Legal Reserve Company</h1>"
                      '<p class="aka">Sold as <b>Blue Cross and Blue Shield of Texas</b></p>', raw)
        self.assertIn("30 Texas health insurance complaints named this company, whose policies are sold as Blue Cross and Blue Shield of Texas.", page)
        self.assertIn('(Blue Cross and Blue Shield of Texas). 83% ended', raw.split('<meta name="description" content="')[1])
        # the lookup data and the file to download
        look = re.search(r'<script id="lookup-data" type="application/json">(.*?)</script>', self.pages["index.html"]).group(1)
        self.assertIn('"Blue Cross and Blue Shield of Texas"]', look)
        self.assertIn('{"either":30,"settled":12,"more":18,"fixed":0,"confirmed":0},null,null]', look)      # Acme: no other name
        sheet = self.pages["texas/health-insurance/insurers.csv"].splitlines()
        self.assertTrue(sheet[0].startswith("State,Insurance,Company,Known as,Complaints,"))
        self.assertTrue(sheet[2].startswith('Texas,Health insurance,"Health Care Service Corporation, a Mutual Legal Reserve Company",'
                                            "Blue Cross and Blue Shield of Texas,30,25,83.3,"))
        self.assertTrue(self.pages["texas/auto-insurance/insurers.csv"].splitlines()[2].startswith("Texas,Auto insurance,Acme County Mutual Insurance Company,,60,"))
        # tables name it under the legal name; the method page says where it was checked
        self.assertIn('<span class="aka-s">Blue Cross and Blue Shield of Texas</span>', self.pages["texas/health-insurance/index.html"])
        self.assertIn('Blue Cross and Blue Shield of Texas (<a href="https://www.bcbstx.com/">', self.pages["method/index.html"])
        self.assertNotIn("Sold as", self.pages[self.acme])

    # ---- 3. titles ----
    def test_company_titles(self):
        # "complaints" comes straight after the name, and the name is whole when the title stays within the limit
        self.assertEqual(title(self.pages["texas/auto-insurance/beta-lloyds/index.html"]),
                         "Beta Lloyds complaints: 100% settled or more money, Texas auto")
        self.assertEqual(title(self.pages[self.acme]), "Acme County Mutual Insurance complaints: 50% settled or more money, Texas auto")
        self.assertEqual(title(self.pages[self.anthem]),
                         "Anthem Blue Cross and Blue Shield complaints: 25% recovered money, Connecticut health")
        for path, page in self.pages.items():
            if re.fullmatch(r"(texas|connecticut)/[a-z-]+-insurance/[a-z0-9-]+/index\.html", path) and "/rankings/" not in path \
                    and "/complaint-rates/" not in path:
                self.assertIn("complaints", title(page), path)
        # under 20 complaints there is no percentage to lead with
        self.assertEqual(title(self.pages["texas/auto-insurance/insurer-number-0-company/index.html"]),
                         "Insurer Number 0 Company: Texas auto insurance complaints")
        self.assertEqual(title(self.pages["connecticut/auto-insurance/the-standard-fire-insurance-company/index.html"]),
                         "The Standard Fire (Travelers): Connecticut auto insurance complaints")
        # only a long company name, with the name people know it by, takes a title past the limit for company pages
        long = [title(html_) for path, html_ in self.pages.items() if path.endswith(".html") and len(title(html_)) > config.COMPANY_TITLE_MAX]
        self.assertEqual(len(long), 2, long)
        for t in long:
            self.assertTrue(t.startswith(("Blue Cross and Blue Shield of Texas complaints", "Anthem Blue Cross and Blue Shield complaints")))
        # and no other kind of page runs past the shorter limit
        for path, html_ in self.pages.items():
            if path.endswith(".html") and config.TITLE_MAX < len(title(html_)):
                self.assertRegex(title(html_), r" complaints(?: \(.+\))?: ", path)
        self.assertEqual(fit("a" * 71, "b" * 70, "c" * 10), "b" * 70)
        self.assertEqual(fit("a" * 90, "b" * 80), "b" * 80)
        self.assertEqual(title(self.pages["texas/index.html"]), "Texas insurance complaints: how they ended | ComplaintOdds")
        self.assertEqual(title(self.pages["connecticut/does-a-complaint-work/index.html"]),
                         "Does a complaint to the Connecticut Insurance Department work?")

    def test_a_short_name_must_still_point_at_one_company(self):
        rows = bigger_texas() + [tx_row(9000 + i, 30 + i // 30, name, "Claim Settled") for i, name in enumerate(
            ["Allstate Insurance Company"] * 30 + ["Allstate Fire and Casualty Insurance Company"] * 30 + ["Loya Insurance Company"] * 30)]
        pages = Site([texas.build(rows)], date(2026, 12, 27)).build()
        got = {title(pages[f"texas/auto-insurance/{slug}/index.html"]) for slug in (
            "allstate-insurance-company", "allstate-fire-and-casualty-insurance-company", "loya-insurance-company")}
        self.assertEqual(got, {"Allstate Insurance Company complaints: 100% settled or more money, Texas auto",
                               "Allstate Fire and Casualty complaints: 100% settled or more money, Texas auto",
                               "Loya Insurance Company complaints: 100% settled or more money, Texas auto"})
        # with a tighter limit the names shorten, but never to a form two companies would share
        limit, config.COMPANY_TITLE_MAX = config.COMPANY_TITLE_MAX, 64
        import odds.render as render
        kept, render.COMPANY_TITLE_MAX = render.COMPANY_TITLE_MAX, 64
        try:
            pages = Site([texas.build(rows)], date(2026, 12, 27)).build()
        finally:
            config.COMPANY_TITLE_MAX, render.COMPANY_TITLE_MAX = limit, kept
        got = {title(pages[f"texas/auto-insurance/{slug}/index.html"]) for slug in (
            "allstate-insurance-company", "allstate-fire-and-casualty-insurance-company", "loya-insurance-company")}
        self.assertEqual(got, {"Allstate Insurance Company complaints: 100% settled or more money, Texas auto",    # not "Allstate Insurance"
                               "Allstate Fire and Casualty complaints: 100% settled or more money, Texas auto",
                               "Loya Insurance complaints: 100% settled or more money, Texas auto"})

    # ---- 4. company pages ----
    def test_company_page_speaks_from_its_own_numbers(self):
        raw = self.pages[self.acme]
        page = text(raw)
        self.assertIn("60 Texas auto insurance complaints named this company. 50% ended with the claim settled, more money paid or due, "
                      "or both. That is 12 points below the 62% for all auto insurers in the state.", page)
        self.assertIn("Among the 12 Texas auto insurers with at least 2 complaints, that share ranks 8th, counting from the highest.", page)
        self.assertIn("In 2026 so far the share was 60% of 30 complaints, up 20 points from 40% of 30 in 2025.", page)
        self.assertIn("The problem named most often was a delayed claim, in 30 complaints (50%).", page)
        self.assertIn('<a href="../../../texas/auto-insurance/rankings/">ranks 8th, counting from the highest</a>', raw)
        self.assertIn('<a href="../../../texas/auto-insurance/problems/claim-delay/">a delayed claim</a>', raw)
        self.assertIn("2 groups had at least 20 complaints against this company.", page)
        steps = raw.split("<h2>File a complaint about this company</h2>")[1].split("</ol>")[0]
        self.assertEqual(steps.count("<li>"), 3)
        self.assertIn("file-a-complaint/?c=Acme+County+Mutual+Insurance+Company&amp;s=Texas", steps)
        self.assertIn("what-happens-after-you-file/", steps)
        # the highest share, and a company too small for a percentage
        self.assertIn("that share is the highest.", text(self.pages["texas/auto-insurance/beta-lloyds/index.html"]))
        small = text(self.pages["texas/auto-insurance/insurer-number-0-company/index.html"])
        for words in ("ranks", "In 2026", "named most often"):
            self.assertNotIn(words, small.split("How the complaints ended")[0])

    def test_year_change_needs_twenty_complaints_in_both_years(self):
        st = self.states[0]
        acme = st["lines"]["auto"]["companies"][0]
        self.assertTrue(year_change(st, acme["years"]).startswith("In 2026 so far the share was 60%"))
        beta = st["lines"]["auto"]["companies"][1]
        self.assertEqual((beta["name"], year_change(st, beta["years"])), ("Beta Lloyds", ""))      # one year only
        thin = dict(acme["years"])
        thin[2025] = Tally()
        self.assertEqual(year_change(st, thin), "")
        done = dict(st, to=date(2026, 12, 31))
        self.assertTrue(year_change(done, acme["years"]).startswith("In 2026 the share was 60%"))
        self.assertEqual((gap(43.6, 49.66), gap(50.4, 49.6), gap(51, 50)), ("6 points below", "the same as", "1 point above"))
        self.assertEqual([ordinal(n) for n in (1, 2, 3, 4, 11, 12, 13, 21, 22, 23)],
                         ["1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd", "23rd"])

    # ---- 5. rankings ----
    def test_ranking_lists_every_ranked_insurer_in_one_table(self):
        raw = self.pages["texas/auto-insurance/rankings/index.html"]
        self.assertEqual(raw.count("<table"), 1)
        self.assertIn('<table id="ranking" class="sortable" data-col="0" data-dir="asc">', raw)
        body = raw.split("<tbody>")[1].split("</tbody>")[0]
        self.assertEqual(body.count("<tr>"), 12)
        ranks = [int(v) for v in re.findall(r'<td class="num" data-l="Rank" data-v="(\d+)">', body)]
        self.assertEqual(ranks, list(range(1, 13)))
        self.assertIn('<th class="num" data-type="rank"><button type="button">Rank</button></th>', raw)
        self.assertIn("All 12 insurers, from the highest share to the lowest: 7 above the 62% for all auto insurers, 5 below it.", text(raw))
        script = (Path(__file__).resolve().parent.parent / "assets" / "app.js").read_text(encoding="utf-8")
        self.assertIn("t.dataset.col", script)              # the page script starts from the column the table names

    # ---- 6. footer dates ----
    def test_footer_gives_each_state_its_own_date(self):
        def foot(path):
            return text("<body>" + self.pages[path].split('<footer class="foot">')[1])
        for path in (self.acme, "texas/index.html", "texas/auto-insurance/index.html", "texas/auto-insurance/rankings/index.html",
                     "texas/auto-insurance/problems/claim-delay/index.html", "texas/how-long-does-a-complaint-take/index.html"):
            self.assertIn("Texas records through June 15, 2026. Pages built December 27, 2026.", foot(path))
            self.assertNotIn("Connecticut records", foot(path))
        self.assertIn("Connecticut records through June 20, 2026. Pages built", foot(self.anthem))
        self.assertNotIn("Texas records", foot(self.anthem))
        for path in ("index.html", "method/index.html", "findings/index.html", "file-a-complaint/index.html", "about/index.html", "404.html"):
            self.assertIn("Texas records through June 15, 2026. Connecticut records through June 20, 2026. Pages built", foot(path))

    # ---- 7. Connecticut: which "overturned" is which ----
    def test_connecticut_overturned_says_which_share(self):
        anthem = self.states[1]["lines"]["health"]["companies"][0]["all"]
        self.assertEqual((anthem.n, anthem.m["overturned"], anthem.m["decided"]), (40, 10, 25))
        both = ("Connecticut recorded the company's position as overturned in 10 complaints. That is 25% of all 40 complaints, "
                "and 40% of the 25 where it recorded the position as either upheld or overturned.")
        for path in (self.anthem, "connecticut/health-insurance/index.html", "connecticut/index.html", "findings/index.html"):
            self.assertIn(both, text(self.pages[path]), path)
        raw = self.pages[self.anthem]
        self.assertIn('<div class="mname">Company overturned, share of all complaints</div>', raw)
        self.assertIn("Overturned, of all complaints", self.pages["connecticut/health-insurance/index.html"])
        for page in self.pages.values():                    # no bare label is left anywhere
            self.assertIsNone(re.search(r">(Company overturned|Overturned)<", page))
        method = text(self.pages["method/index.html"])
        self.assertIn("Company overturned, share of all complaints. Connecticut closed", method)
        self.assertIn("Company overturned, share of complaints upheld or overturned. The same complaints", method)
        sheet = self.pages["connecticut/health-insurance/insurers.csv"].splitlines()
        self.assertIn('"Company overturned, share of all complaints: percent",Upheld or overturned: complaints,'
                      '"Company overturned, share of complaints upheld or overturned: percent"', sheet[0])
        self.assertIn(",10,25.0,25,40.0,", sheet[2])
        # under 20 complaints with either label, the second share is left out of the sentence and of the file
        self.assertNotIn("recorded the company's position", text(self.pages["connecticut/auto-insurance/index.html"]))
        self.assertIn(",0,0.0,0,,", self.pages["connecticut/auto-insurance/insurers.csv"].splitlines()[1])

    # ---- 8. Texas: more money paid or due ----
    def test_texas_more_money_is_paid_or_due(self):
        cfg = config.STATES["tx"]
        self.assertEqual((cfg["metrics"]["more"], cfg["short"]["more"]), ("More money paid or due", "More money paid or due"))
        st = self.states[0]
        acme = st["lines"]["auto"]["companies"][0]["all"]
        self.assertEqual((acme.m["settled"], acme.m["more"], acme.m["either"]), (12, 18, 30))       # the count itself is unchanged
        seen = "".join(html_ for path, html_ in self.pages.items() if path.startswith("texas/") or path in ("index.html", "method/index.html"))
        self.assertIn("More money paid or due", seen)
        # outside the page titles, which have room only for the short wording, the measure is never called just "more money"
        self.assertIsNone(re.search(r"[Mm]ore money(?! paid or due)", re.sub(r"<title>.*?</title>|og:title[^>]*>", "", seen)))
        method = text(self.pages["method/index.html"])
        self.assertIn("More money paid or due. Texas closed the complaint with the label Additional Monies Received or Additional Payment "
                      "Expected. Other sites may count only money already received", method)
        self.assertIn("More money paid or due: complaints,More money paid or due: percent", self.pages["texas/auto-insurance/insurers.csv"])

    # ---- 9. problem pages ----
    def test_problem_page_says_what_to_put_in_a_complaint(self):
        raw = self.pages["texas/auto-insurance/problems/claim-delay/index.html"]
        lead, rest = raw.split("<h2>What to put in a complaint about this</h2>")
        self.assertIn("auto insurance complaints were about a delayed claim.", text("<body>" + lead))
        self.assertNotIn("<h2>", lead.split("<main>")[1])       # nothing stands between the account of the problem and the points
        points = rest.split("</ul>")[0]
        self.assertEqual(points.count("<li>"), 3)
        self.assertIn("The claim number and the date the claim was made.", points)
        self.assertIn("not legal advice", rest.split("</section>")[0])


ANTHEM_PAGE = "connecticut/health-insurance/anthem-health-plans-inc/index.html"
ACME_PAGE = "texas/auto-insurance/acme-county-mutual-insurance-company/index.html"
TEST_ADS = "ca-pub-1234567890123456"
ADS_TAG = ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={}" '
           'crossorigin="anonymous"></script>')
CC_BY = "https://creativecommons.org/licenses/by/4.0/"


def built(ads="", quotes=None, preview=False, texas_rows=(), tag=""):
    """The site from the bigger test rows, with the two revenue switches and the visit counter set as given. Empty means off."""
    config.ADSENSE_CLIENT, config.QUOTE_LINKS, config.GOOGLE_TAG = ads, dict(quotes or {}), tag
    states = [texas.build(bigger_texas() + list(texas_rows)), connecticut.build(bigger_connecticut())]
    return Site(states, date(2026, 12, 27), preview=preview).build()


def main_of(page):
    return page.split("<main>")[1].split("</main>")[0]


def digest(page):
    return hashlib.sha256(page.encode("utf-8")).hexdigest()


class RevenueSwitchTests(Small):
    """ADSENSE_CLIENT and QUOTE_LINKS: nothing at all while empty; the code, the file, the box and the disclosures when set."""

    def test_with_both_switches_empty_company_pages_are_byte_for_byte_what_they_were(self):
        pages = built()
        check_links(self, pages)
        self.assertNotIn("ads.txt", pages)
        for path, page in pages.items():
            for word in ("adsbygoogle", "googlesyndication", "sponsored", "Paid link", PAID_LINK):
                self.assertNotIn(word, page, path)
        about, privacy = text(pages["about/index.html"]), text(pages["privacy/index.html"])
        self.assertIn("It is not a law firm, an insurer or a government agency, and it takes no money from insurers.", about)
        self.assertNotIn("Advertising", about + privacy)
        self.assertIn("Nothing. The site sets no cookies and runs no tracking scripts.", privacy)
        self.assertIn('content="ComplaintOdds sets no cookies and runs no tracking.', pages["privacy/index.html"])

    def test_adsense_puts_the_script_on_every_page_and_writes_ads_txt(self):
        pages = built(ads=TEST_ADS)
        tag = ADS_TAG.format(TEST_ADS)
        htmls = [path for path in pages if path.endswith(".html")]
        self.assertGreater(len(htmls), 30)
        for path in ("index.html", "404.html", ACME_PAGE, "file-a-complaint/index.html", "privacy/index.html"):
            self.assertIn(path, htmls)
        for path in htmls:                                              # every page, the 404 page too, once, in the head
            self.assertEqual(pages[path].count("adsbygoogle.js"), 1, path)
            self.assertIn(tag, pages[path].split("</head>")[0], path)
        self.assertEqual(pages["ads.txt"], "google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0\n")
        check_links(self, pages)
        # nothing else moves: a company page with the switch on is the page with it off, plus that one line in the head
        shipped, off = built(ads="ca-pub-6021398757825825"), built()
        line = ADS_TAG.format("ca-pub-6021398757825825") + "\n"
        for path in (ACME_PAGE, ANTHEM_PAGE):
            self.assertEqual(shipped[path].count(line), 1, path)
            self.assertEqual(digest(shipped[path].replace(line, "")), digest(off[path]), path)
        self.assertEqual(shipped["ads.txt"], "google.com, pub-6021398757825825, DIRECT, f08c47fec0942fa0\n")

    def test_adsense_is_disclosed_on_the_privacy_and_about_pages(self):
        pages = built(ads=TEST_ADS)
        raw = pages["privacy/index.html"]
        privacy = text(raw)
        self.assertNotIn("sets no cookies and runs no tracking", raw)            # no longer true, so no longer said
        self.assertIn("ComplaintOdds does not ask for, collect or store anything about you, and sets no cookies of its own. "
                      "The pages carry Google's advertising code, and Google may use cookies.", privacy)
        self.assertIn("This site uses Google AdSense to show advertising.", privacy)
        self.assertIn("Google and its partners may use cookies and similar technology to show and measure ads, including ads based "
                      "on your earlier visits to this and other sites.", privacy)
        self.assertIn('<a href="https://policies.google.com/technologies/partner-sites">how Google uses information from sites '
                      "that use its services</a>", raw)
        self.assertIn('<a href="https://adssettings.google.com/">Google\'s Ads Settings</a>', raw)
        self.assertIn("Advertising does not change any figure on this site.", privacy)
        self.assertIn('content="ComplaintOdds collects nothing about you. It shows advertising through Google, which may use cookies.', raw)
        self.assertNotIn("Paid link", raw)
        about = text(pages["about/index.html"])
        section = about.split("Advertising and paid links")[1].split("Who runs this")[0]
        self.assertIn("This is how the site is paid.", section)
        self.assertIn("Advertising. The pages show advertising through Google. Google chooses the ads and pays ComplaintOdds for "
                      "showing them. An ad can be for an insurance company.", section)
        self.assertIn("No one can pay to change, add or remove a figure.", section)
        self.assertNotIn("Paid links.", section)
        self.assertNotIn("takes no money", about)
        self.assertIn("It is not a law firm, an insurer or a government agency. How the site is paid is set out below.", about)

    def test_a_quote_link_shows_one_marked_box_under_the_main_figures(self):
        link = "https://quotes.example.com/start?line=auto&ref=complaintodds"
        pages = built(quotes={"auto": link})
        anchor = ('<a href="https://quotes.example.com/start?line=auto&amp;ref=complaintodds" rel="sponsored nofollow">'
                  "Compare auto insurance quotes</a>")
        boxes = set()
        with_box = [ACME_PAGE, "texas/auto-insurance/beta-lloyds/index.html", "texas/auto-insurance/index.html",
                    "connecticut/auto-insurance/the-standard-fire-insurance-company/index.html", "connecticut/auto-insurance/index.html"]
        for path in with_box:
            page = pages[path]
            self.assertEqual(page.count('<aside class="paid"'), 1, path)
            box = page.split('<aside class="paid"')[1].split("</aside>")[0]
            boxes.add(box)
            # after the main figures and before the next section of the page
            self.assertLess(page.index("<h2>How the complaints ended</h2>"), page.index('<aside class="paid"'), path)
            self.assertTrue(page.split("</aside>")[1].lstrip().startswith('<section class="sec">'), path)
            self.assertEqual(page.count("sponsored"), 1, path)
        self.assertEqual(len(boxes), 1)                                 # the same words on every page and for every company
        box = boxes.pop()
        self.assertIn('<span class="paid-tag">Paid link</span> ' + anchor, box)
        self.assertIn("ComplaintOdds may be paid when you ask for quotes through this link. That does not change any figure on this site.", box)
        self.assertEqual(PAID_LINK, "ComplaintOdds may be paid when you ask for quotes through this link. "
                                    "That does not change any figure on this site.")
        said = text("<body>" + box + "</aside>")
        self.assertEqual(said.split("> ")[-1], "Paid link Compare auto insurance quotes ComplaintOdds may be paid when you ask for quotes "
                                               "through this link. That does not change any figure on this site.")
        for word in ("Acme", "Beta", "Standard Fire", "Travelers", "best", "cheap", "save", "cover", "deductible", "%", "$"):
            self.assertNotIn(word, said)                                # no insurer, no praise, no policy terms, no figures
        # only the line that has a link, and only company pages and line pages
        for path, page in pages.items():
            if path not in with_box and not (path.startswith(("texas/auto-insurance/", "connecticut/auto-insurance/"))
                                             and path.count("/") == 3 and "/problems/" not in path and "/rankings/" not in path):
                self.assertNotIn("sponsored", page, path)
        for path in ("texas/home-insurance/index.html", "texas/health-insurance/index.html", ANTHEM_PAGE,
                     "texas/auto-insurance/rankings/index.html", "texas/auto-insurance/problems/claim-delay/index.html",
                     "texas/index.html", "index.html"):
            self.assertNotIn("Paid link", pages[path], path)
        self.assertNotIn("adsbygoogle", "".join(pages[p] for p in with_box))    # the other switch is still off
        self.assertNotIn("ads.txt", pages)
        check_links(self, pages)
        about = text(pages["about/index.html"])
        section = about.split("Advertising and paid links")[1].split("Who runs this")[0]
        self.assertIn("Paid links. The company pages and the pages that list insurers for auto insurance carry one box marked “Paid link”.", section)
        self.assertIn("ComplaintOdds may be paid when you ask for quotes through that link. The box names no insurance company.", section)
        self.assertNotIn("Advertising. The pages show advertising through Google.", section)
        self.assertNotIn("takes no money", about)
        self.assertIn("Some pages carry a link marked “Paid link”. If you follow it, you leave this site.", text(pages["privacy/index.html"]))
        # two lines, each with its own wording
        both = built(ads=TEST_ADS, quotes={"auto": link, "home": "https://quotes.example.com/home"})
        home = both["texas/home-insurance/gamma-lloyds/index.html"]
        self.assertIn('<a href="https://quotes.example.com/home" rel="sponsored nofollow">Compare home insurance quotes</a>', home)
        section = text(both["about/index.html"]).split("Advertising and paid links")[1].split("Who runs this")[0]
        self.assertIn("for auto insurance and home insurance carry one box", section)
        self.assertIn("Advertising. The pages show advertising through Google.", section)

    def test_a_switch_value_that_cannot_be_right_stops_the_build(self):
        for ads in ("pub-1234567890123456", "ca-pub-12", 'ca-pub-1234567890123456"><script>', "yes"):
            with self.assertRaises(ValueError):
                built(ads=ads)
        for quotes in ({"auto": "http://quotes.example.com/"}, {"boats": "https://quotes.example.com/"},
                       {"auto": 'https://quotes.example.com/"><b>'}, {"home": "quotes.example.com"}):
            with self.assertRaises(ValueError):
                built(quotes=quotes)
        self.assertNotIn("sponsored", "".join(built(quotes={"auto": "", "home": "  "}).values()))     # an empty address is off

    def test_the_preview_carries_no_advertising_and_no_paid_link(self):
        pages = built(ads=TEST_ADS, quotes={"auto": "https://quotes.example.com/"}, preview=True)
        self.assertEqual(list(pages), ["index.html"])
        self.assertNotIn("adsbygoogle", pages["index.html"])
        self.assertNotIn("Paid link", pages["index.html"])


class DeadlinePageTests(Small):
    """The Texas claim deadline check: what the page says, what it links to, and what links to it."""

    PATH = "texas/claim-deadline-check/"

    def setUp(self):
        super().setUp()
        # five more insurers with a delayed home claim and a delayed health claim, so both lines get a delay page
        rows = [tx_row(8000 + 10 * i + j, 300 + 10 * i + j, f"{kind} Carrier {i} Company", "Claim Settled", cov=cov)
                for i in range(5) for j, (kind, cov) in enumerate((("Home", "Homeowners"), ("Health", "Accident and Health")))]
        self.pages = built(texas_rows=rows)
        self.raw = self.pages[self.PATH + "index.html"]
        self.said = text(self.raw)

    def test_the_page_is_built_for_texas_and_is_in_the_sitemap(self):
        self.assertEqual(title(self.raw), "How long does an insurance company have to pay a claim in Texas?")
        self.assertLessEqual(len(title(self.raw)), config.TITLE_MAX)
        self.assertIn("<h1>Texas claim deadline check</h1>", self.raw)
        desc = re.search(r'<meta name="description" content="(.*?)">', self.raw).group(1)
        self.assertEqual(desc, "Free Texas claim deadline check. Enter your dates to see when state law says an insurer must "
                               "acknowledge, accept or reject, and pay a claim on your own policy.")
        self.assertLessEqual(len(desc), 160)
        self.assertIn(f"/{self.PATH}</loc>", self.pages["sitemap.xml"])
        self.assertIn(f'<link rel="canonical" href="{config.SITE_URL}/{self.PATH}">', self.raw)
        self.assertIn('"@type": "FAQPage"', self.raw)
        self.assertIn('aria-label="Breadcrumb"', self.raw)
        self.assertFalse([p for p in self.pages if "claim-deadline-check" in p and not p.startswith("texas/")])
        check_links(self, self.pages)

    def test_the_notice_stands_at_the_top_of_the_tool_and_beside_the_result(self):
        self.assertEqual(DEADLINE_NOTICE, "This tool gives general information about deadlines in Texas law. It is not legal advice "
                                          "and is not a substitute for the advice of an attorney.")
        box = f'<p class="notice">{DEADLINE_NOTICE}</p>'
        tool = self.raw.split('<div class="card" id="deadline">')[1].split('<script id="dl-rules"')[0]
        self.assertEqual(tool.count(box), 2)
        self.assertTrue(tool.startswith(box))                           # before the first box to fill in
        first, second = [m.start() for m in re.finditer(re.escape(box), tool)]
        self.assertLess(first, tool.index('id="dl-notice"'))
        self.assertLess(tool.index('id="dl-paid"'), second)             # after the form
        self.assertTrue(tool[second + len(box):].startswith('<div id="dl-out"'))        # and right beside the result
        css = (Path(__file__).resolve().parent.parent / "assets" / "site.css").read_text(encoding="utf-8")
        rule = re.search(r"\.notice\{([^}]*)\}", css).group(1)
        self.assertIn("font-weight:700", rule)
        self.assertIn("border:2px solid", rule)

    def test_the_form_has_what_the_script_reads(self):
        for name in ("deadline", "dl-notice", "dl-ack", "dl-items", "dl-more", "dl-decision", "dl-outcome", "dl-act", "dl-paid",
                     "dl-surplus", "dl-cat", "dl-clear", "dl-out", "dl-rules"):
            self.assertEqual(self.raw.count(f'id="{name}"'), 1, name)
        self.assertEqual(self.raw.count('<input type="date"'), 7)
        self.assertEqual(len(deadlines.FIELDS), 7)
        for field in deadlines.FIELDS:
            self.assertIn(f'<input type="date" id="dl-{field}">', self.raw)
        self.assertNotIn("<form", self.raw)                             # nothing to submit, nowhere to send it
        rules = json.loads(re.search(r'<script id="dl-rules" type="application/json">(.*?)</script>', self.raw).group(1))
        self.assertEqual(rules, deadlines.RULES)                        # the script counts with the numbers the tests check
        self.assertRegex(self.raw, r'<script src="\.\./\.\./assets/deadline\.js\?v=[0-9a-f]{8}" defer></script>')
        script = (Path(__file__).resolve().parent.parent / "assets" / "deadline.js").read_text(encoding="utf-8")
        for name in re.findall(r'getElementById\("([^"]+)"\)', script):
            self.assertIn(f'id="{name}"', self.raw, name)
        others = [p for p, page in self.pages.items() if "deadline.js" in page]
        self.assertEqual(others, [self.PATH + "index.html"])            # no other page loads the tool's script

    def test_the_page_says_what_it_covers_and_what_it_does_not(self):
        said = self.said
        for words in (
            "It covers a claim on your own policy.",
            "It does not cover a claim against another driver's insurer.",
            "It does not cover health claims.",
            "Health claims follow other rules.",
            "It does not cover workers' compensation.",
            "It does not cover lawsuits.",
            "The tool skips Saturdays, Sundays and these national holidays: New Year's Day, Martin Luther King, Jr., Day, "
            "Presidents' Day, Memorial Day, Independence Day, Labor Day, Veterans Day, Thanksgiving Day and Christmas Day.",
            "Texas law also lists state holidays: January 19, March 2, April 21, June 19, August 27, the Friday after "
            "Thanksgiving Day, December 24 and December 26. The tool does not skip them. A state holiday can move a date by a day.",
            "The statute says the 15th day. The Texas Department of Insurance's consumer pages say 15 business days. "
            "The tool gives both dates.",
            "A date that looks late means the insurer may have missed a deadline. It is not proof.",
            "The dates you enter stay in your browser. This page does not send them anywhere.",
            "This page cannot tell you whether an insurer owes your claim or owes interest. It only counts days.",
        ):
            self.assertIn(words, said)
        # a date that looks late is never stated as a fact, and the page gives no advice beyond the complaint steps
        for never in ("has missed", "missed the deadline", "broke the law.", "you should", "You should", "hire", "sue ", "entitled"):
            # the page's own words: the header's menu of states (New Hampshire) is not part of them
            own = text(main_of(self.raw))
            self.assertNotIn(never, own.replace("is not proof that the insurer broke the law.", ""))
        nxt = self.raw.split('<section class="sec" id="next">')[1].split("</section>")[0]
        self.assertIn('<ol class="steps">', nxt)                        # the same three steps the other pages give
        self.assertIn('href="../../file-a-complaint/"', nxt)
        self.assertIn("what-happens-after-you-file/", nxt)

    def test_the_time_limits_on_the_page_are_the_ones_in_the_rules(self):
        said = self.said
        for words in (
            "15 days to acknowledge it, 15 business days to accept or reject it once it has what it asked for, and "
            "5 business days to pay once it agrees to pay.",
            "15 days. For a surplus lines insurer, 30 business days",
            "Accept or reject the claim in writing 15 business days",
            "45 days more",
            "5 business days. For a surplus lines insurer, 20 business days",
            "Outside limit on delay in paying a claim the insurer owes 60 days",
            "15 days more on each limit",
            "it has 30 days to accept or reject the claim, not 15 business days",
            "has 90 days to pay or to take the question to a court",
            "it owes interest on the claim at 18 percent a year, and reasonable attorney's fees. That is section 542.060.",
            "5 percentage points above the state's interest rate for court judgments",
        ):
            self.assertIn(words, said)
        for section in ("Section 542.055", "Section 542.056", "Section 542.057", "Section 542.058", "Section 542.059"):
            self.assertIn(section, said)
        # every page that was read is linked: the statute, and the department's own pages
        tool = config.STATES["tx"]["deadlines"]
        for _, url in list(tool["law"].values()) + list(tool["department"].values()):
            self.assertIn(f'href="{url}"', self.raw)
        self.assertTrue(all(url.startswith("https://tcss.legis.texas.gov/resources/") for _, url in tool["law"].values()))
        self.assertIn("Sources, read in December 2026:", said)
        # a changed number changes the page: nothing on it is typed in twice
        saved = copy.deepcopy(deadlines.RULES)
        try:
            deadlines.RULES["pay"]["count"], deadlines.RULES["limit"]["count"] = 7, 75
            again = text(built()[self.PATH + "index.html"])
            self.assertIn("7 business days to pay once it agrees to pay", again)
            self.assertIn("Outside limit on delay in paying a claim the insurer owes 75 days", again)
            self.assertNotIn("60 days", again)
        finally:
            deadlines.RULES.clear()
            deadlines.RULES.update(saved)

    def test_the_pages_that_lead_to_the_tool(self):
        there = "texas/claim-deadline-check/"
        for path, up in (("texas/index.html", "../"), ("texas/how-long-does-a-complaint-take/index.html", "../../"),
                         ("texas/auto-insurance/problems/claim-delay/index.html", "../../../../"),
                         ("texas/home-insurance/problems/claim-delay/index.html", "../../../../"),
                         ("file-a-complaint/index.html", "../")):
            page = main_of(self.pages[path])
            self.assertEqual(page.count(f'href="{up}{there}"'), 1, path)
            self.assertIn("Texas law gives an insurer 15 days to acknowledge a claim on your own policy, 15 business days to accept "
                          "or reject it and 5 business days to pay once it agrees to.", text("<body>" + page), path)
        # a delay page still gives its points first, and the health delay page does not send people to a tool that is not for them
        delay = self.pages["texas/auto-insurance/problems/claim-delay/index.html"]
        self.assertLess(delay.index("<h2>What to put in a complaint about this</h2>"), delay.index("<h2>The time limits in Texas law</h2>"))
        self.assertLess(delay.index("<h2>The time limits in Texas law</h2>"), delay.index("<h2>How these complaints ended</h2>"))
        self.assertIn("texas/health-insurance/problems/claim-delay/index.html", self.pages)
        for path, page in self.pages.items():
            inside = main_of(page) if "<main>" in page else page
            if path.startswith(("connecticut/", "texas/health-insurance/", "texas/life-insurance/")) or path.count("/") == 3 \
                    and "/problems/" not in path:
                self.assertNotIn("claim-deadline-check", inside, path)
        # the tool leads back to the delay pages and to the builder
        self.assertIn('href="../../texas/auto-insurance/problems/claim-delay/"', self.raw)
        self.assertIn('href="../../texas/home-insurance/problems/claim-delay/"', self.raw)
        self.assertIn("The Texas claim deadline check works the same way. The dates you enter stay in your browser.",
                      text(self.pages["privacy/index.html"]))

    def test_the_dates_can_go_on_to_the_summary_builder_without_leaving_the_browser(self):
        self.assertIn('<p class="cta" id="dl-next" hidden><button class="btn solid" id="dl-send" type="button" '
                      'data-to="../../file-a-complaint/?s=Texas">Use these dates in a complaint summary</button></p>', self.raw)
        assets = Path(build.__file__).resolve().parent / "assets"
        tool, page = (assets / "deadline.js").read_text(encoding="utf-8"), (assets / "app.js").read_text(encoding="utf-8")
        self.assertIn('sessionStorage.setItem("co-claim-dates"', tool)      # kept in this browser tab, never put in the address
        self.assertIn('sessionStorage.getItem("co-claim-dates")', page)
        self.assertIn('sessionStorage.removeItem("co-claim-dates")', page)
        self.assertNotIn("location.search", tool)
        builder = text(self.pages["file-a-complaint/index.html"])
        self.assertIn("The summary is a draft for you to check and change. It is not legal advice and is not a substitute for the "
                      "advice of an attorney.", builder)

    def test_a_state_without_the_tool_gets_no_page_and_no_link(self):
        del config.STATES["tx"]["deadlines"]
        pages = built()
        self.assertFalse([p for p in pages if "claim-deadline-check" in p])
        self.assertNotIn("claim-deadline-check", "".join(pages.values()))
        self.assertNotIn("deadline check", text(pages["privacy/index.html"]))
        check_links(self, pages)


class OwnerAndReuseTests(Small):
    """Who runs the site, what a typical recovery is, and the terms for reusing the tables."""

    def setUp(self):
        super().setUp()
        self.pages = built()

    def test_about_says_who_runs_the_site_and_no_other_page_names_a_person(self):
        raw = self.pages["about/index.html"]
        self.assertIn('<section class="sec"><h2>Who runs this</h2><div class="prose"><p>Run by Kevin John, built with an AI coding '
                      'assistant.</p><p>Corrections, questions and press: <a href="mailto:complaintodds@proton.me">'
                      "complaintodds@proton.me</a></p></div></section>", raw)
        self.assertEqual(config.WHO_RUNS, "Run by Kevin John, built with an AI coding assistant.")
        self.assertEqual(raw.count("Kevin John"), 1)
        for path, page in self.pages.items():
            if path != "about/index.html":
                self.assertNotIn("Kevin", page, path)
        for switched in (built(ads=TEST_ADS, quotes={"auto": "https://quotes.example.com/"}),):
            self.assertEqual("".join(switched.values()).count("Kevin"), 1)

    def test_method_page_says_typical_recovery_is_the_median(self):
        method = text(self.pages["method/index.html"])
        self.assertIn("Typical recovery. The median of the dollar amounts recovered: the middle value when the recoveries are put in "
                      "order from smallest to largest. Half of the recoveries were at least this much.", method)
        self.assertLess(method.index("Money recovered. Connecticut recorded"), method.index("Typical recovery. The median"))

    def test_tables_are_free_to_reuse_with_credit(self):
        licence = f'<a href="{CC_BY}">Creative Commons Attribution 4.0 licence</a>'
        beside = (f'Download this table (CSV)</a> <span class="reuse">Free to reuse with credit to ComplaintOdds under the {licence}.'
                  "</span></p>")
        with_link = [p for p, page in self.pages.items() if "Download this table (CSV)" in page]
        self.assertIn("texas/auto-insurance/index.html", with_link)
        self.assertIn("texas/auto-insurance/rankings/index.html", with_link)
        self.assertIn("connecticut/health-insurance/index.html", with_link)
        for path in with_link:                                          # the terms stand beside every such link
            self.assertEqual(self.pages[path].count("Download this table (CSV)"), self.pages[path].count(beside), path)
        raw = self.pages["method/index.html"]
        method = text(raw)
        self.assertIn("The tables and counts on this site are free to reuse, with credit to ComplaintOdds, under the Creative Commons "
                      "Attribution 4.0 licence.", method)
        self.assertIn("The underlying records belong to the state agencies named above as the sources.", method)
        self.assertIn(licence, raw)
        self.assertIn(licence, self.pages["findings/index.html"])
        self.assertIn("The underlying records belong to the state agencies named as the sources.", text(self.pages["findings/index.html"]))
        # the structured data of every line page names the licence
        lines = [p for p, page in self.pages.items() if '"@type": "Dataset"' in page and p != "data/index.html"]
        self.assertEqual(len(lines), 5)                                 # Texas auto, home and health; Connecticut auto and health
        for path in lines:
            data = [json.loads(block) for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', self.pages[path])]
            dataset = next(d for d in data if d.get("@type") == "Dataset")
            self.assertEqual(dataset["license"], CC_BY, path)
            self.assertTrue(dataset["isAccessibleForFree"])
        self.assertEqual((config.LICENSE_URL, config.LICENSE_NAME), (CC_BY, "Creative Commons Attribution 4.0 licence"))

    def test_connecticut_overturned_is_called_a_share_of_all_complaints_wherever_it_is_a_label(self):
        label = "Company overturned, share of all complaints"
        self.assertIn(f'<div class="mname">{label}</div>', self.pages[ANTHEM_PAGE])
        self.assertIn(f'aria-label="{label}: 25%"', self.pages[ANTHEM_PAGE])
        look = re.search(r'<script id="lookup-data" type="application/json">(.*?)</script>', self.pages["index.html"]).group(1)
        self.assertIn(f'["overturned","{label}"]', look)                # the home page's lookup draws its bars from this
        for path, page in self.pages.items():
            if path.startswith("connecticut/") and path.endswith(".html"):
                for name in re.findall(r'<div class="mname">(.*?)</div>', page):
                    self.assertTrue("verturned" not in name or name == label, (path, name))


class ThirdPartyTests(Small):
    """The page on complaints against another driver's insurer: counted from who filed, sourced, and linked where it helps."""

    PATH = "texas/complaint-against-other-drivers-insurance/"
    SLUG = "complaint-against-other-drivers-insurance"

    def setUp(self):
        super().setUp()
        number = iter(range(20000, 29999))

        def filed(count, rid, name, disp, **kw):
            return [tx_row(next(number), rid, name, disp, who="Third Party", **kw) for _ in range(count)]

        # 40 complaints from third parties, 30 of them settled or with more money; the 100 others are from policyholders
        rows = (filed(24, 10, ACME, "Claim Settled") + filed(6, 10, ACME, "Company Position Upheld", reason="Liability Dispute")
                + filed(6, 11, "Beta Lloyds", "Additional Monies Received") + filed(4, 11, "Beta Lloyds", "Company Position Upheld"))
        self.pages = built(texas_rows=rows)
        self.raw = self.pages[self.PATH + "index.html"]
        self.said = text(self.raw)

    def test_the_page_counts_both_groups_from_the_records(self):
        self.assertIn("<h1>Can you file a complaint against the other driver's insurance in Texas?</h1>", html.unescape(self.raw))
        self.assertIn("It closed 40 of them about auto insurance", self.said)
        self.assertIn("75% of those complaints ended with the claim settled, more money paid or due, or both. "
                      "For the 100 complaints from policyholders, the figure was 62%.", self.said)
        self.assertIn("A complaint that ended with payment does not prove the complaint caused the payment.", self.said)
        self.assertIn("Half of these complaints were closed within 45 days of being filed.", self.said)
        self.assertIn(f"/{self.PATH}</loc>", self.pages["sitemap.xml"])
        check_links(self, self.pages)

    def test_problems_and_insurers_show_both_groups_side_by_side(self):
        problems = text(self.raw.split("<h2>Problem by problem</h2>")[1].split("</table>")[0])
        self.assertIn("Claim delays 34 88% 70 89%", problems)
        self.assertNotIn("Disputes over fault", problems)               # six complaints are too few for a percentage
        insurers = text(self.raw.split("<h2>By insurer</h2>")[1].split("</table>")[0])
        self.assertIn("Acme County Mutual Insurance Company 30 80% 60 50%", insurers)
        self.assertIn("Beta Lloyds 10 60% 20 100%", insurers)

    def test_the_gap_is_explained_only_when_the_records_show_it(self):
        self.assertNotIn("Most of that gap", self.said)                 # one shared problem is not five
        number, rows = iter(range(30000, 39999)), []
        for reason in ("Delays (Claims Handling)", "Denial Of Claim", "Liability Dispute", "Unsatisfactory Settle/Offer",
                       "Cust Service Claim Handling"):
            for who, settled in (("Third Party", 15), ("Insured", 14)):
                rows += [tx_row(next(number), 10, ACME, "Claim Settled", reason=reason, who=who) for _ in range(settled)]
                rows += [tx_row(next(number), 10, ACME, "Company Position Upheld", reason=reason, who=who) for _ in range(20 - settled)]
        rows += [tx_row(next(number), 10, ACME, "Company Position Upheld", reason="Not About A Claim") for _ in range(100)]
        states = [texas.build(rows), connecticut.build(bigger_connecticut())]
        said = text(Site(states, date(2026, 12, 27)).build()[self.PATH + "index.html"])
        self.assertIn("75% of those complaints ended with the claim settled, more money paid or due, or both. For the 200 complaints "
                      "from policyholders, the figure was 35%. Most of that gap comes from what the complaints were about. On each of "
                      "the five problems third parties named most often, the two groups were within 5 points of each other.", said)

    def test_every_sentence_about_the_department_names_the_page_it_comes_from(self):
        cfg = config.STATES["tx"]["third_party"]
        for words, key in cfg["different"] + cfg["options"]:
            self.assertIn(key, cfg["pages"])
            self.assertIn(words, self.said)
        for label, url in cfg["pages"].values():
            self.assertIn(f'href="{url}"', self.raw)
            self.assertIn(label, self.said)
        self.assertIn(f"These two lists are a summary of the department's pages as they read in {cfg['read']}.", self.said)
        self.assertIn("Nothing here is legal advice.", self.said)

    def test_the_pages_that_lead_to_it(self):
        self.assertIn(f'href="{self.PATH}"', self.pages["index.html"])
        state = self.pages["texas/index.html"]
        self.assertIn(f'href="../{self.PATH}"', state)
        answers = re.findall(r"<p>(.*?)</p>", state.split("<h2>Common questions</h2>")[1].split("</section>")[0])
        self.assertEqual(len(answers), 6)                                  # with who draws the most and what about
        self.assertEqual(answers[3].split(" <a ", 1)[0].count(". "), 0)          # one sentence, then the link
        for path in ("texas/auto-insurance/index.html", "texas/what-happens-after-you-file/index.html",
                     "texas/claim-deadline-check/index.html"):
            self.assertIn(self.SLUG, main_of(self.pages[path]), path)
        self.assertIn(self.SLUG, self.pages["texas/auto-insurance/index.html"].split('<footer class="foot">')[1])
        for path, page in self.pages.items():
            if path.startswith("connecticut/"):
                self.assertNotIn(self.SLUG, page, path)

    def test_a_state_whose_records_show_no_third_parties_gets_no_page_and_no_link(self):
        pages = built()
        self.assertNotIn(self.PATH + "index.html", pages)
        for path, page in pages.items():
            self.assertNotIn(self.SLUG, page, path)


class FinishingTests(Small):
    """The site icon, the plain-text map of the site, and the home page's lead to the claim deadline check."""

    def setUp(self):
        super().setUp()
        self.pages = built()

    def test_the_home_page_names_the_site_icon_and_the_files_are_in_assets(self):
        home = self.pages["index.html"]
        for tag in ('<link rel="icon" href="favicon.ico" sizes="48x48">', '<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">',
                    '<link rel="apple-touch-icon" href="apple-touch-icon.png">'):
            self.assertIn(tag, home)
        assets = Path(build.__file__).resolve().parent / "assets"
        for name in ("favicon.ico", "favicon.svg", "apple-touch-icon.png"):
            self.assertTrue((assets / name).exists(), name)
        self.assertNotIn('rel="icon"', self.pages[ACME_PAGE])              # browsers ask for /favicon.ico on their own

    def test_the_plain_text_map_lists_the_main_pages_and_how_to_read_a_figure(self):
        said = self.pages["llms.txt"]
        self.assertTrue(said.startswith("# ComplaintOdds\n"))
        self.assertIn("It is not a law firm, an insurer or a government agency, and nothing on it is legal advice.", said)
        self.assertIn("A complaint that ended with payment does not prove the complaint caused the payment", said)
        self.assertIn("Creative Commons Attribution 4.0 licence: https://creativecommons.org/licenses/by/4.0/", said)
        for path in re.findall(r"\]\(https://complaintodds\.com/([^)]*)\)", said):
            target = path if path.endswith(".csv") else path + "index.html"
            self.assertIn(target, self.pages, path)                       # every page the map names was built
        for path in ("texas/", "connecticut/", "texas/auto-insurance/", "texas/claim-deadline-check/", "method/", "findings/"):
            self.assertIn(f"(https://complaintodds.com/{path})", said)
        self.assertIn("- [Texas auto insurance complaints](https://complaintodds.com/texas/auto-insurance/): 100 complaints, 62% "
                      "ended with the claim settled, more money paid or due, or both;", said)

    def test_the_home_page_leads_to_the_deadline_check_before_the_filing_steps(self):
        home = main_of(self.pages["index.html"])
        self.assertIn("<h2>Has your Texas insurer taken too long?</h2>", home)
        self.assertIn('href="texas/claim-deadline-check/">Check a Texas claim deadline</a>', home)
        self.assertLess(home.index("Has your Texas insurer taken too long?"), home.index("<h2>File yours</h2>"))
        self.assertNotIn("Connecticut insurer taken too long", home)
        self.assertNotIn("taken too long", built(preview=True)["index.html"])


class VisitCountTests(Small):
    """GOOGLE_TAG: nothing at all while empty; Google's tag on every page and a plain account of it on the privacy page when set."""

    TAG = "GTM-TEST123"
    LOADER = '<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-TEST123"></script>'

    def test_with_the_switch_empty_no_page_carries_the_tag_or_mentions_counting(self):
        pages = built()
        for path, page in pages.items():
            for word in ("googletagmanager", "gtag(", "dataLayer", "Google Analytics", "Counting visits"):
                self.assertNotIn(word, page, path)

    def test_every_page_carries_the_tag_once_with_the_default_before_the_loader(self):
        pages = built(tag=self.TAG)
        html_pages = [p for p in pages if p.endswith(".html")]
        self.assertIn("404.html", html_pages)
        for path in html_pages:
            page = pages[path]
            self.assertEqual(page.count(self.LOADER), 1, path)
            self.assertEqual(page.count("gtag('js', new Date());"), 1, path)
            head = page.split("</head>")[0]
            default, signals = head.index("gtag('consent', 'default', {"), head.index("gtag('set', 'allow_ad_personalization_signals', false);")
            self.assertLess(default, signals)
            self.assertLess(signals, head.index("gtag('js', new Date());"))
            self.assertLess(head.index("gtag('js', new Date());"), head.index(self.LOADER))        # Google's order for a default
            self.assertLess(head.index(self.LOADER), head.index('<link rel="stylesheet"'))
            self.assertNotIn("gtag('config'", page, path)                # Google no longer supports it with this tag
        said = pages["index.html"]
        # the page itself decides who gets no cookies, from the device's time zone, and names no list of regions to Google
        self.assertIn("Intl.DateTimeFormat().resolvedOptions().timeZone", said)
        self.assertIn("if(!z||/^(Europe\\/|Atlantic\\/(Azores|Canary|Faroe|Madeira|Reykjavik)|", said)
        self.assertIn("'analytics_storage': 'denied'});})();gtag('set', 'allow_ad_personalization_signals', false);", said)
        self.assertNotIn("'region'", said)
        check_links(self, pages)

    def test_the_preview_carries_no_tag(self):
        page = built(tag=self.TAG, preview=True)["index.html"]
        self.assertNotIn("googletagmanager", page)
        self.assertNotIn("gtag(", page)

    def test_the_privacy_page_says_what_is_counted_and_how_to_stay_out(self):
        pages = built(tag=self.TAG)
        raw = pages["privacy/index.html"]
        said = text(raw)
        self.assertIn("ComplaintOdds does not ask for your name or your email, and nothing you type here is sent anywhere. "
                      "It counts visits with Google Analytics, which sets cookies in your browser.", said)
        self.assertIn("Counting visits This site uses Google Analytics to count visits.", said)
        self.assertIn("Nothing you type on this site goes to Google Analytics.", said)
        self.assertIn("that name is removed before the page address is recorded", said)
        self.assertIn("The counts are not used to personalise advertising.", said)
        self.assertIn("For a visitor whose device is set to a European time zone, the site tells Google Analytics not to set "
                      "those cookies. That takes in the European Economic Area, the United Kingdom and Switzerland.", said)
        self.assertNotIn("cannot work out", said)
        self.assertIn('<a href="https://tools.google.com/dlpage/gaoptout">Google\'s opt-out add-on for browsers</a>', html.unescape(raw))
        self.assertNotIn("sets no cookies", said)                        # no longer true once visits are counted
        self.assertNotIn("<h2>Advertising</h2>", raw)                    # counting visits alone is not advertising
        self.assertIn("The complaint summary builder runs entirely in your browser.", said)
        self.assertIn('content="ComplaintOdds counts visits with Google Analytics, which uses cookies. Nothing you type is sent '
                      'anywhere.', raw)

    def test_with_advertising_on_as_well_the_privacy_page_gives_both(self):
        raw = built(ads=TEST_ADS, tag=self.TAG)["privacy/index.html"]
        said = text(raw)
        self.assertIn("It counts visits with Google Analytics, which sets cookies in your browser. The pages also carry Google's "
                      "advertising code, and Google may use cookies for that too.", said)
        self.assertLess(raw.index("<h2>Counting visits</h2>"), raw.index("<h2>Advertising</h2>"))
        self.assertIn('content="ComplaintOdds counts visits with Google Analytics, which uses cookies, and shows advertising through '
                      'Google.', raw)

    def test_a_tag_that_cannot_be_right_stops_the_build(self):
        for bad in ("UA-12345-1", "gtm-abc1234", "GTM-", "https://www.googletagmanager.com/gtm.js?id=GTM-ABC1234"):
            with self.assertRaises(ValueError, msg=bad):
                built(tag=bad)

    def test_the_configured_tag_has_the_right_shape(self):
        self.assertRegex(self._tag, r"^(GTM|GT|G)-[A-Z0-9]{4,14}$")


SF_AUTO, SF_COUNTY, SF_LLOYDS = ("State Farm Mutual Automobile Insurance Company", "State Farm County Mutual Insurance Company of Texas",
                                 "State Farm Lloyds")


def state_farm_rows():
    """Three State Farm companies, and one that only shares the words.

    Auto: the mutual company 30 complaints, 15 of them settled; the county mutual 10, all settled. Home: the Lloyds 20, 5 settled.
    """
    rows, number = [], iter(range(20000, 29999))

    def add(count, rid, name, disp, **kw):
        rows.extend(tx_row(next(number), rid, name, disp, **kw) for _ in range(count))

    add(15, 301, SF_AUTO.upper(), "Claim Settled")
    add(15, 301, SF_AUTO, "Company Position Upheld", reason="Denial Of Claim")
    add(10, 302, SF_COUNTY, "Claim Settled")
    add(5, 303, SF_LLOYDS, "Claim Settled", cov="Homeowners", kw="ROOF")
    add(15, 303, SF_LLOYDS, "Company Position Upheld", cov="Homeowners", kw="ROOF")
    add(25, 304, "State Farmers Mutual of Nowhere", "Claim Settled")          # not on State Farm's list
    add(25, 305, "Allstate Insurance Company", "Claim Settled")               # one Allstate company alone
    return rows


class FamilyTests(Small):
    """An insurer that sells under one name through several companies gets a page that adds them up."""

    PATH = "texas/state-farm/index.html"

    def site(self, floor=1, policies=()):
        config.STATES["tx"]["min_company"] = floor
        state = texas.build(bigger_texas() + state_farm_rows())
        if policies:
            texas_policies.attach(state, list(policies))
        return state, Site([state, connecticut.build(bigger_connecticut())], date(2026, 12, 27)).build()

    def test_the_family_is_added_up_from_its_companies_and_only_from_them(self):
        state, pages = self.site()
        fam = next(f for f in state["families"] if f["slug"] == "state-farm")
        self.assertEqual((fam["count"], fam["companies"], fam["all"].n), (3, sorted([SF_AUTO, SF_COUNTY, SF_LLOYDS]), 60))
        auto, home = fam["lines"]["auto"], fam["lines"]["home"]
        self.assertEqual((auto["all"].n, auto["all"].m["either"], home["all"].n, home["all"].m["either"]), (40, 25, 20, 5))
        self.assertEqual(auto["topics"]["claim-denied"].n, 15)
        self.assertEqual(auto["years"][2026].n, 40)
        raw = pages[self.PATH]
        said = text(raw)
        self.assertEqual(title(raw), "State Farm complaints in Texas: all 3 companies, how they ended")
        self.assertIn("<h1>State Farm companies in Texas</h1>", raw)
        self.assertIn("This page adds up the 3 State Farm companies in the Texas Department of Insurance's records: 60 complaints", said)
        self.assertIn("Two State Farm companies drew 40 Texas auto insurance complaints. 63% ended with the claim settled, more money "
                      "paid or due, or both.", said)
        self.assertIn("One State Farm company, State Farm Lloyds, drew 20 Texas home insurance complaints. 25% ended", said)
        self.assertNotIn("Nowhere", said)                                   # shares the words, is not on the list
        self.assertIn("State Farm's privacy notice names each of them among the State Farm family of companies. Read in December 2026: "
                      "State Farm's list.", said)
        self.assertIn('<a href="https://www.statefarm.com/customer-care/privacy-security/privacy">', raw)
        self.assertIn("A complaint that names two of these companies is counted for each of them", said)
        self.assertIn("Name the company exactly as your policy does.", said)
        desc = re.search(r'<meta name="description" content="(.*?)">', raw).group(1)
        self.assertEqual(desc, "60 complaints against 3 State Farm companies, closed by the Texas Department of Insurance since "
                               "July 2022. Settled or more money: auto 63%, home 25%.")
        self.assertIn("/texas/state-farm/</loc>", pages["sitemap.xml"])
        self.assertIn("State Farm companies in Texas, added up", pages["llms.txt"])
        check_links(self, pages)

    def test_each_company_page_and_the_state_page_lead_to_it(self):
        _, pages = self.site()
        for slug in ("state-farm-mutual-automobile-insurance-company", "state-farm-county-mutual-insurance-company-of-texas"):
            page = pages[f"texas/auto-insurance/{slug}/index.html"]
            self.assertIn("One of 3 State Farm companies in the Texas records. See the State Farm companies together.", text(page))
            self.assertIn('href="../../../texas/state-farm/"', page)
        self.assertNotIn("companies together", pages[ACME_PAGE])                  # no family, no sentence
        state = text(pages["texas/index.html"])
        self.assertIn("One insurer, several companies", state)
        self.assertIn("State Farm 3 companies · 60 complaints", state)
        home = pages["index.html"]
        self.assertIn("Or start from the name on your card.", text(home))
        self.assertIn('href="texas/state-farm/"', home)

    def test_a_company_alone_or_a_look_alike_makes_no_family(self):
        state, pages = self.site()
        self.assertEqual([f["slug"] for f in state["families"]], ["state-farm"])
        self.assertNotIn("texas/allstate/index.html", pages)
        self.assertNotIn("companies together", pages["texas/auto-insurance/allstate-insurance-company/index.html"])
        self.assertNotIn("companies together", pages["texas/auto-insurance/state-farmers-mutual-of-nowhere/index.html"])

    def test_a_member_too_small_for_a_page_is_still_counted_and_named(self):
        state, pages = self.site(floor=15)                       # the county mutual has 10 complaints: no page of its own
        self.assertNotIn("texas/auto-insurance/state-farm-county-mutual-insurance-company-of-texas/index.html", pages)
        fam = next(f for f in state["families"] if f["slug"] == "state-farm")
        self.assertEqual((fam["count"], len(fam["companies"]), fam["lines"]["auto"]["all"].n), (3, 2, 40))
        said = text(pages[self.PATH])
        self.assertIn("Also counted above, with too few complaints for a page of their own: State Farm County Mutual Insurance "
                      "Company of Texas, 10 complaints.", said)

    def test_complaints_per_policy_add_up_across_the_companies_the_policy_file_lists(self):
        policies = [pol_row(301, SF_AUTO.upper(), 6, 60000, 0.5), pol_row(302, SF_COUNTY, 3, 40000, 0.4),
                    pol_row(10, ACME.upper(), 3, 60000, 0.61), pol_row(11, "BETA LLOYDS", 0, 30000, 0),
                    pol_row(100, "INSURER NUMBER 0 COMPANY", 9, 30000, 1.5)]
        _, pages = self.site(policies=policies)
        said = text(pages[self.PATH])
        self.assertIn("Two of the companies in this table are matched to the state's policy file. Between them they had 100,000 active auto insurance policies "
                      "at the end of 2025, and Texas confirmed 9 complaints against them that year. That is 9.0 confirmed "
                      "complaints for every 100,000 policies", said)

    def test_the_family_list_is_sound(self):
        seen = {}
        lines = {meta["slug"] for meta in config.LINES.values()}
        for slug, fam in config.FAMILIES.items():
            self.assertRegex(slug, r"^[a-z][a-z-]+$")
            self.assertNotIn(slug, lines | {"does-a-complaint-work", "how-long-does-a-complaint-take", "what-happens-after-you-file",
                                            "claim-deadline-check", "complaint-against-other-drivers-insurance"})
            self.assertTrue(fam["listed"].endswith("."), slug)
            self.assertGreaterEqual(len(fam["members"]), 2, slug)
            for url, words in fam["sources"]:
                self.assertRegex(url, r"^https://[^\s\"<>]+$")
                self.assertTrue(words)
            for name in fam["members"]:
                self.assertNotIn(name_key(name), seen, f"{name} is in {slug} and in {seen.get(name_key(name))}")
                seen[name_key(name)] = slug
        self.assertNotIn(name_key("Safeco Insurance Company of Illinois"), seen)       # not on Liberty Mutual's page
        self.assertNotIn(name_key("Utica First Insurance Company"), seen)


class SearchMarkupTests(Small):
    """What search engines read besides the words: the head of each page, the sitemap's dates, the typefaces."""

    def test_the_typefaces_are_files_of_the_site(self):
        pages = built()
        root = Path(__file__).resolve().parent.parent / "assets"
        css = (root / "site.css").read_text(encoding="utf-8")
        files = re.findall(r"url\((fonts/[^)]+\.woff2)\)", css)
        self.assertEqual(len(files), 4)
        for name in files:
            self.assertGreater((root / name).stat().st_size, 10000, name)
        self.assertEqual({p.name for p in (root / "fonts").glob("*.woff2")}, {name.split("/")[1] for name in files})   # no file unused
        self.assertEqual(css.count("font-display:swap"), 4)
        for licence in ("OFL-PublicSans.txt", "OFL-Newsreader.txt", "OFL-BarlowCondensed.txt", "OFL-IBMPlexMono.txt"):
            self.assertIn("SIL Open Font License", (root / "fonts" / licence).read_text(encoding="utf-8"))
        for path, page in pages.items():
            if path.endswith(".html"):
                self.assertNotIn("fonts.googleapis.com", page, path)
                self.assertNotIn("fonts.gstatic.com", page, path)
                head = page.split("</head>")[0]
                self.assertEqual(head.count('rel="preload"'), 2, path)
                for face in ("public-sans-latin", "newsreader-latin"):               # the text face and the title face
                    self.assertRegex(head, r'<link rel="preload" href="(\.\./)*assets/fonts/' + face + r'\.woff2" as="font" '
                                           r'type="font/woff2" crossorigin>')
        self.assertNotIn("Google Fonts", pages["privacy/index.html"])

    def test_listed_pages_allow_a_large_picture_and_the_rest_stay_out(self):
        pages = built()
        self.assertIn('<meta name="robots" content="max-image-preview:large">', pages["index.html"])
        self.assertIn('<meta name="robots" content="max-image-preview:large">', pages[ACME_PAGE])
        self.assertIn('<meta name="robots" content="noindex">', pages["404.html"])
        self.assertNotIn("max-image-preview", pages["404.html"])

    def test_the_home_page_names_the_site_and_the_project_for_search_engines(self):
        home = built()["index.html"]
        blocks = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', home, re.S)]
        kinds = {b["@type"]: b for b in blocks}
        self.assertEqual((kinds["WebSite"]["name"], kinds["WebSite"]["url"]), ("ComplaintOdds", "https://complaintodds.com/"))
        org = kinds["Organization"]
        self.assertEqual((org["name"], org["logo"], org["email"]),
                         ("ComplaintOdds", "https://complaintodds.com/apple-touch-icon.png", "complaintodds@proton.me"))
        self.assertNotIn("sameAs", org)                                    # nothing points at where the program is kept
        self.assertNotIn("Kevin", home)                                   # the About page alone names a person

    def test_the_about_page_says_how_the_pages_are_made_and_checked(self):
        raw = built()["about/index.html"]
        said = text(raw)
        self.assertIn("How the pages are made", said)
        self.assertIn("No figure is typed in by hand, and none is estimated.", said)
        self.assertIn("no text is generated when the pages are rebuilt", said)
        self.assertIn("The program and its wording were written with an AI coding assistant. The figures are not its work", said)
        self.assertIn("How it is checked", said)
        self.assertIn("nothing is published and the last good pages stay up", said)
        self.assertIn('Anyone can repeat the counts. Each table of insurers can be downloaded as a file, and the state files they '
                      'are counted from are linked under <a href="../method/">How to read these numbers</a>.', raw)
        self.assertIn("What it is ComplaintOdds is independent. It is not a law firm, an insurer or a government agency", said)

    def test_the_sitemap_dates_a_page_by_the_day_its_content_last_changed(self):
        states = lambda: [texas.build(bigger_texas()), connecticut.build(bigger_connecticut())]
        first = Site(states(), date(2026, 12, 20))
        pages = first.build()
        dates = json.loads(pages["page-dates.json"])
        self.assertEqual(set(dates), set(first.paths))
        self.assertEqual(first.changed, first.paths)                      # nothing to compare with: every page is new
        self.assertEqual({d["date"] for d in dates.values()}, {"2026-12-20"})
        self.assertNotIn("page-dates.json", pages["sitemap.xml"])
        # a week later with the same records: the footer's build date moves, the content does not, so no date moves
        second = Site(states(), date(2026, 12, 27), previous=dates)
        again = second.build()
        self.assertEqual(second.changed, [])
        self.assertEqual(again["sitemap.xml"].count("<lastmod>2026-12-20</lastmod>"), len(second.paths))
        self.assertIn("Pages built December 27, 2026.", again["index.html"])
        # one more complaint against one company: its page and the pages that count it change, the About page does not
        more = [texas.build(bigger_texas() + [tx_row(99999, 11, "Beta Lloyds", "Claim Settled")]), connecticut.build(bigger_connecticut())]
        third = Site(more, date(2027, 1, 3), previous=json.loads(again["page-dates.json"]))
        later = third.build()
        self.assertIn("texas/auto-insurance/beta-lloyds/", third.changed)
        self.assertIn("texas/auto-insurance/", third.changed)
        self.assertNotIn("about/", third.changed)
        self.assertNotIn("connecticut/", third.changed)
        self.assertIn("<loc>https://complaintodds.com/texas/auto-insurance/beta-lloyds/</loc><lastmod>2027-01-03</lastmod>", later["sitemap.xml"])
        self.assertIn("<loc>https://complaintodds.com/about/</loc><lastmod>2026-12-20</lastmod>", later["sitemap.xml"])
        # a record of dates that is not what the build wrote is ignored, page by page
        odd = Site(states(), date(2027, 1, 10), previous={"about/": {"print": dates["about/"]["print"], "date": "yesterday"}, "x": 3})
        odd.build()
        self.assertIn("about/", odd.changed)


def year_rows(scale=1):
    """Texas auto complaints over three years, with the newest record on November 20, 2026.

    Through November 20 of each year: 2024 has 20 complaints, 2025 has 40 (25 settled) and 2026 has 50 (14 settled).
    2025 has 10 more in December, which a count over the same days leaves out. `scale` multiplies every count.
    """
    rows, number = [], iter(range(30000, 39999))

    def add(count, rid, name, disp, **kw):
        rows.extend(tx_row(next(number), rid, name, disp, **kw) for _ in range(count * scale))

    add(20, 10, ACME, "Claim Settled", closed="2024-03-10", received="2024-02-09")                                       # 30 days
    add(15, 10, ACME, "Claim Settled", closed="2025-05-10", received="2025-03-01")                                       # 70 days
    add(15, 10, ACME, "Company Position Upheld", closed="2025-05-10", received="2025-03-01", reason="Denial Of Claim")   # 70 days
    add(10, 10, ACME, "Claim Settled", closed="2025-12-05", received="2025-11-05")                                       # after the cut
    add(10, 11, "Beta Lloyds", "Claim Settled", closed="2025-06-01", received="2025-05-02")                              # 30 days
    add(9, 10, ACME, "Claim Settled", closed="2026-11-20", received="2026-10-31")                                        # 20 days
    add(36, 10, ACME, "Company Position Upheld", closed="2026-11-20", received="2026-10-31", reason="Denial Of Claim")   # 20 days
    add(5, 11, "Beta Lloyds", "Claim Settled", closed="2026-06-01", received="2026-05-02")                               # 30 days
    return rows


class PlainWordsTests(Small):
    """Words a reader may not know are said plainly where they appear, and explained on a page of their own."""

    def setUp(self):
        super().setUp()
        self.pages = Site([texas.build(bigger_texas()), connecticut.build(bigger_connecticut())], date(2026, 12, 27)).build()
        self.acme = self.pages["texas/auto-insurance/acme-county-mutual-insurance-company/index.html"]

    def test_an_insurers_page_says_the_states_finding_plainly_and_explains_its_bars(self):
        said = text(self.acme)
        self.assertIn("The state found the company in the wrong in", said)
        self.assertNotIn("The state confirmed", said)
        self.assertIn("Dashed line: all auto insurers in Texas.", said)
        self.assertNotIn("Dashed tick", self.acme)
        self.assertIn('<details class="key"><summary>What these words mean</summary>', self.acme)
        self.assertIn("Confirmed by the state. The state found that the company broke a law, a rule or the policy, or made an error.", said)
        self.assertIn("on the first page of your policy, which lists what is covered (the declarations page)", said)
        self.assertIn('href="../../../words/"', self.acme)

    def test_the_page_of_words_covers_each_states_labels_and_the_everyday_terms(self):
        raw = self.pages["words/index.html"]
        said = text(raw)
        self.assertEqual(title(raw), "What the words mean | ComplaintOdds")
        for anchor in ("actual-cash-value", "third-party", "half-closed", "texas-confirmed-by-the-state", "connecticut-money-recovered"):
            self.assertIn(f'<li id="{anchor}">', raw)
        self.assertIn("In Texas it is the Texas Department of Insurance. In Connecticut it is the Connecticut Insurance Department.", said)
        self.assertIn("A policy or a law can define a word more narrowly", said)
        self.assertIn("Nothing here is legal advice.", said)
        self.assertEqual(len(set(re.findall(r'<li id="([^"]+)">', raw))), len(re.findall(r'<li id="', raw)))    # no address twice

    def test_every_page_leads_to_the_words_and_to_the_data(self):
        for path, page in self.pages.items():
            if path.endswith("index.html"):
                self.assertIn(">Words explained</a>", page, path)
                self.assertIn(">Use the data</a>", page, path)
        check_links(self, self.pages)
        for name in ("words/", "data/", "texas/complaint-guide/", "connecticut/complaint-guide/"):
            self.assertIn(f"<loc>https://complaintodds.com/{name}</loc>", self.pages["sitemap.xml"])

    def test_the_three_files_hold_the_same_counts_as_the_pages(self):
        import csv as _csv
        import io as _io
        read = lambda name: list(_csv.DictReader(_io.StringIO(self.pages[f"data/{name}"])))      # noqa: E731
        insurers, problems, years = read("insurers.csv"), read("problems.csv"), read("years.csv")
        acme = [r for r in insurers if r["company"] == "Acme County Mutual Insurance Company" and r["type_of_insurance"] == "Auto insurance"]
        self.assertEqual({r["complaints"] for r in acme}, {"60"})
        main = next(r for r in acme if r["outcome"] == "Settled or more money paid or due")
        self.assertEqual((main["complaints_with_outcome"], main["share_percent"], main["state"], main["records_through"]),
                         ("30", "50.0", "Texas", "2026-06-15"))
        self.assertEqual(len(acme), 5)                                     # one row for each outcome Texas records
        denied = next(r for r in problems if r["problem"] == "Denied claims" and r["type_of_insurance"] == "Auto insurance"
                      and r["outcome"] == "Settled or more money paid or due")
        self.assertEqual((denied["complaints"], denied["complaints_with_outcome"]), ("30", "0"))
        y25 = next(r for r in years if r["state"] == "Texas" and r["type_of_insurance"] == "Auto insurance"
                   and r["year_closed"] == "2025" and r["outcome"] == "Claim settled")
        self.assertEqual((y25["whole_year"], y25["complaints"], y25["complaints_with_outcome"], y25["half_closed_within_days"]),
                         ("yes", "30", "12", "45"))
        y26 = next(r for r in years if r["state"] == "Texas" and r["type_of_insurance"] == "Auto insurance" and r["year_closed"] == "2026")
        self.assertEqual(y26["whole_year"], "no")                          # the records stop in June of that year
        small = next(r for r in insurers if r["company"] == "Gamma Lloyds")
        self.assertEqual((small["complaints"], small["share_percent"]), ("3", ""))    # too few complaints for a percentage
        raw = self.pages["data/index.html"]
        self.assertIn("Reuse is free with credit to ComplaintOdds. You do not need to ask.", text(raw))
        ld = next(json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', raw, re.S)
                  if json.loads(b).get("@type") == "Dataset")
        self.assertEqual([d["contentUrl"] for d in ld["distribution"]],
                         [f"https://complaintodds.com/data/{n}" for n in ("insurers.csv", "problems.csv", "years.csv")])

    def test_the_guide_to_print_gives_the_steps_once_and_its_sources_once(self):
        raw = self.pages["texas/complaint-guide/index.html"]
        said = text(raw)
        self.assertIn("<h1>How to file an insurance complaint in Texas</h1>", raw)
        self.assertIn("Print this guide", said)
        self.assertIn("Take the problem to the company or your agent first.", said)
        self.assertNotIn("Source: Auto insurance complaints.", said)       # sources are named once, at the foot
        self.assertEqual(said.count("as they read in December 2026"), 1)
        self.assertIn("Free to print, copy and hand out, with credit to ComplaintOdds", said)
        self.assertIn(">A short guide to print and share</a>", self.pages["texas/index.html"])
        css = (Path(__file__).resolve().parent.parent / "assets" / "site.css").read_text()
        self.assertIn("@media print{", css)
        self.assertIn("body:has(.guide) .foot{display:none}", css)                 # the printed guide ends with its own sources


class WhoAndWhatTests(Small):
    """Two questions people type: who draws the most complaints, and what the complaints are about."""

    def setUp(self):
        super().setUp()
        state = texas.build(bigger_texas() + state_farm_rows())
        self.state = state
        self.pages = Site([state, connecticut.build(bigger_connecticut())], date(2026, 12, 27)).build()

    def test_an_insurer_with_several_companies_is_counted_once(self):
        raw = self.pages["texas/most-complaints/index.html"]
        said = text(raw)
        self.assertEqual(title(raw), "Which insurance companies get the most complaints in Texas?")
        # State Farm's three companies have 60 complaints between them, as many as Acme alone; the name settles the order
        self.assertIn("1 Acme County Mutual Insurance Company 60 one company 2 State Farm 60 3 companies, added up", said)
        self.assertNotIn("State Farm Lloyds 20 one company", said)                    # a member is not listed again by itself
        self.assertIn("Blue Cross and Blue Shield of Texas (Health Care Service Corporation, a Mutual Legal Reserve Company) 30 one company", said)
        self.assertIn("a bigger insurer draws more complaints", said)
        self.assertIn("so these lists show size as much as service", said)
        self.assertRegex(raw, r'href="[./]*texas/state-farm/">State Farm</a>')

    def test_the_line_page_names_who_drew_the_most_in_its_title_and_opening(self):
        raw = self.pages["texas/auto-insurance/index.html"]
        self.assertEqual(title(raw), "Texas auto insurance complaints by company: who gets the most")
        self.assertIn("The most complaints named Acme County Mutual Insurance Company (60), State Farm Mutual Automobile Insurance "
                      "Company (30) and ", text(raw))
        self.assertIn("A company that insures more people draws more complaints, so a count is not a grade.", text(raw))
        self.assertIn('content="Most complaints since July 2022: Acme County Mutual (60), State Farm Mutual Automobile (30), ', raw)

    def test_the_two_pages_are_built_only_where_there_is_a_list_to_show(self):
        check_links(self, self.pages)
        self.assertIn("<loc>https://complaintodds.com/texas/most-complaints/</loc>", self.pages["sitemap.xml"])
        self.assertIn("Which insurance companies get the most complaints in Texas?", text(self.pages["index.html"]))
        # the Connecticut test file names two insurers only, and each line has under three problems
        self.assertNotIn("connecticut/most-complaints/index.html", self.pages)
        self.assertNotIn("connecticut/most-common-complaints/index.html", self.pages)
        self.assertNotIn("most-complaints", self.pages["connecticut/index.html"])


class SideBySideTests(Small):
    """Two large insurers of a state, each with its companies added up, set side by side."""

    def rows(self, allstate=50):
        rows, number = [], iter(range(40000, 49999))

        def add(count, rid, name, disp, **kw):
            rows.extend(tx_row(next(number), rid, name, disp, **kw) for _ in range(count))

        add(60, 301, SF_AUTO, "Claim Settled")
        add(60, 302, SF_COUNTY, "Company Position Upheld", reason="Denial Of Claim")
        add(allstate, 401, "Allstate Fire and Casualty Insurance Company", "Claim Settled")
        add(allstate, 402, "Allstate County Mutual Insurance Company", "Claim Settled")
        return rows

    def site(self, allstate=50):
        state = texas.build(self.rows(allstate))
        return Site([state, connecticut.build(bigger_connecticut())], date(2026, 12, 27)).build()

    def test_the_larger_insurer_comes_first_and_both_are_set_beside_all_insurers(self):
        pages = self.site()
        raw = pages["texas/compare/state-farm-vs-allstate/index.html"]
        said = text(raw)
        self.assertEqual(title(raw), "State Farm vs Allstate: Texas insurance complaints compared")
        self.assertIn("<h1>State Farm vs Allstate in Texas</h1>", raw)
        self.assertIn("closed 120 complaints against the 2 State Farm companies and 100 against the 2 Allstate companies", said)
        self.assertIn("It does not say which is better.", said)
        self.assertIn("50% of the State Farm complaints ended with the claim settled, more money paid or due, or both, and 100% of the "
                      "Allstate complaints. The gap is 50 points. For all auto insurers in Texas the share is 73%.", said)
        self.assertIn("Measure State Farm Allstate All auto insurers Complaints 120 100 220", said)
        check_links(self, pages)
        self.assertIn(">State Farm vs Allstate</a>", pages["texas/state-farm/index.html"])
        self.assertIn(">State Farm vs Allstate</a>", pages["texas/allstate/index.html"])
        self.assertIn("<loc>https://complaintodds.com/texas/compare/state-farm-vs-allstate/</loc>", pages["sitemap.xml"])
        self.assertNotIn("allstate-vs-state-farm", "".join(pages))                    # one page for a pair, not two

    def test_an_insurer_with_under_100_complaints_in_a_line_is_not_paired(self):
        pages = self.site(allstate=40)                                                # 80 Allstate complaints in all
        self.assertFalse([p for p in pages if "/compare/" in p])
        self.assertNotIn("Side by side", pages["texas/state-farm/index.html"])


class AssetMarkTests(Small):
    """A stylesheet or script address carries a mark of the file's content, so a page never runs with a stale copy."""

    def test_the_mark_is_the_start_of_the_files_own_digest(self):
        pages = Site([texas.build(bigger_texas()), connecticut.build(bigger_connecticut())], date(2026, 12, 27)).build()
        assets = Path(__file__).resolve().parent.parent / "assets"
        for name in ("site.css", "app.js"):
            mark = hashlib.sha256((assets / name).read_bytes()).hexdigest()[:8]
            self.assertIn(f'assets/{name}?v={mark}"', pages["index.html"])
            self.assertIn(f'../assets/{name}?v={mark}"', pages["texas/index.html"])
        self.assertEqual(pages["index.html"].count("site.css"), 1)


class YearTests(Small):
    """A year set against the year before it: over the same days while the year is running, whole once it is over."""

    def site(self, scale=1):
        state = texas.build(year_rows(scale))
        return state, Site([state, connecticut.build(bigger_connecticut())], date(2026, 11, 22)).build()

    def test_which_years_get_a_page_and_how_each_is_counted(self):
        both = reviews(date(2022, 12, 1), date(2026, 11, 20))
        self.assertEqual(both, [{"year": 2026, "part": "early", "years": [2023, 2024, 2025, 2026]},
                                {"year": 2025, "part": "whole", "years": [2023, 2024, 2025]}])
        # before October the running year is too young for a page, and the newest page is last year's, counted whole
        self.assertEqual([(r["year"], r["part"]) for r in reviews(date(2022, 10, 1), date(2026, 9, 30))],
                         [(2025, "whole"), (2024, "whole")])
        # in January the year just ended is counted whole, and a year the window only partly holds is not shown
        january = reviews(date(2023, 2, 1), date(2027, 1, 5))
        self.assertEqual([(r["year"], r["part"], r["years"]) for r in january],
                         [(2026, "whole", [2024, 2025, 2026]), (2025, "whole", [2024, 2025])])
        # on the last day of the year there is nothing left to wait for
        self.assertEqual(reviews(date(2023, 1, 1), date(2026, 12, 31))[0]["part"], "whole")
        # a year is dropped when the year before it is not wholly in the window
        self.assertEqual([r["year"] for r in reviews(date(2025, 6, 1), date(2026, 11, 20))], [])

    def test_the_change_between_two_counts_reads_the_same_in_a_cell_and_in_words(self):
        self.assertEqual((moved(50, 40), moved(40, 50), moved(40, 40), moved(5, 0)), (25, -20, 0, None))
        self.assertEqual((moved_text(50, 40), moved_text(40, 50), moved_text(40, 40), moved_text(5, 0)),
                         ("+25%", "&minus;20%", "0%", "&ndash;"))
        self.assertEqual((more_or_fewer(50, 40), more_or_fewer(40, 50), more_or_fewer(40, 40), more_or_fewer(1001, 1000)),
                         ("25% more than", "20% fewer than", "the same number as", "almost the same number as"))
        self.assertEqual((up_or_down(50, 40), up_or_down(40, 50), up_or_down(40, 40)), ("up 25%", "down 20%", "unchanged"))

    def test_a_running_year_is_counted_over_the_same_days_as_the_year_before(self):
        state, pages = self.site()
        auto = state["lines"]["auto"]
        early, whole = auto["review"]["early"], auto["review"]["whole"]
        self.assertEqual((early[2026].n, early[2025].n, whole[2025].n, early[2024].n), (50, 40, 50, 20))
        self.assertEqual((early[2026].m["either"], early[2025].m["either"]), (14, 25))
        self.assertEqual((early[2026].median_days(), early[2025].median_days()), (20, 70))
        raw = pages["texas/2026/index.html"]
        said = text(raw)
        self.assertEqual(title(raw), "Texas insurance complaints in 2026: the year in numbers")
        self.assertIn("<h1>Texas insurance complaints in 2026</h1>", raw)
        self.assertIn("The Texas Department of Insurance closed 50 complaints against auto insurers between January 1 and "
                      "November 20, 2026. That is 25% more than in the same days of 2025, when it closed 40.", said)
        self.assertNotIn("By type of insurance:", said)                    # one line of insurance: nothing to list
        self.assertIn("Half of the auto insurance complaints closed in 2026 so far had been open 20 days or less. In the same days "
                      "of 2025 the figure was 70 days.", said)
        self.assertIn("The year is not over in the records, which run through November 20, 2026. Every year on this page is counted "
                      "over the same days, January 1 to November 20.", said)
        self.assertIn("28% ended with the claim settled, more money paid or due, or both, down 35 points from 63% in the same days "
                      "of 2025. Of the state's other labels, the one that moved most was claim settled: 14 complaints (28%), against "
                      "25 (63%).", said)
        self.assertIn("Complaints closed Auto insurance 2024 20 2025 40 2026 so far 50 ", said)            # the years side by side
        self.assertIn("Days within which half were closed Auto insurance 2024 30 days 2025 70 days 2026 so far 20 days", said)
        self.assertIn('aria-label="Auto insurance, 2026 so far: 50"', raw)
        self.assertIn('data-tip="50 auto complaints closed January 1 to November 20 of 2026"', raw)
        # the problems and the insurers, each against the same days
        self.assertRegex(said, r"Denied claims 36 15 \+140%")
        self.assertRegex(said, r"Claim delays 14 25 −44%")
        self.assertRegex(said, r"Acme County Mutual Insurance Company 45 30 \+15 \+50%")
        self.assertRegex(said, r"Beta Lloyds 5 10 −5 –")                  # too few the year before for a percentage
        self.assertIn("2026 is counted through November 20, 2026, the newest day in the records", said)
        self.assertIn("A change in how the department labels complaints shows up here in the same way as a change in what insurers did.", said)
        self.assertEqual(raw.count("<h1"), 1)

    def test_a_finished_year_is_counted_whole(self):
        _, pages = self.site()
        said = text(pages["texas/2025/index.html"])
        self.assertIn("The Texas Department of Insurance closed 50 complaints against auto insurers in 2025. That is 150% more than "
                      "in 2024, when it closed 20.", said)
        self.assertNotIn("same days", said)
        self.assertNotIn("so far", said)
        self.assertNotIn("The year is not over", said)
        self.assertIn("Texas · complaints closed in 2025", said)

    def test_the_year_pages_are_linked_listed_and_only_built_where_two_years_can_be_compared(self):
        _, pages = self.site()
        check_links(self, pages)
        self.assertIn("<loc>https://complaintodds.com/texas/2026/</loc>", pages["sitemap.xml"])
        self.assertIn("<loc>https://complaintodds.com/texas/2025/</loc>", pages["sitemap.xml"])
        state_page = text(pages["texas/index.html"])
        self.assertIn("Texas insurance complaints in 2026 50 complaints closed between January 1 and November 20, 2026, 25% more than "
                      "in the same days of 2025.", state_page)
        self.assertIn("Texas insurance complaints in 2025 50 complaints closed in 2025, 150% more than in 2024.", state_page)
        self.assertIn('href="texas/2026/"', pages["index.html"])
        self.assertIn("Texas · 2026 against the same days of 2025", text(pages["findings/index.html"]))
        self.assertIn("auto 28%, down 35 points from 63%", text(pages["findings/index.html"]))
        self.assertIn("https://complaintodds.com/texas/2026/", pages["llms.txt"])
        # the Connecticut test file holds one year only: no page, no link, no empty section
        self.assertFalse([p for p in pages if re.match(r"connecticut/\d{4}/", p)])
        self.assertNotIn("Year by year", text(pages["connecticut/index.html"]))
        # the one-page preview has none of this
        preview = Site([texas.build(year_rows())], date(2026, 11, 22), preview=True).build()
        self.assertNotIn("The year in numbers", preview["index.html"])

    def test_the_wait_is_given_for_the_newest_year_as_well_as_the_whole_window(self):
        _, pages = self.site(scale=3)                                      # 150 dated complaints in 2026: enough to say
        waits = text(pages["texas/how-long-does-a-complaint-take/index.html"])
        self.assertIn("For complaints closed in 2026 so far it was 20 days.", waits)
        self.assertIn("By the year the complaint was closed", waits)
        self.assertIn("Auto insurance 2024 30 days 2025 70 days 2026 so far 20 days", waits)
        self.assertIn("For complaints closed in 2026 so far it was 20 days.", text(pages["texas/index.html"]))
        # with too few dated complaints in the newest year, nothing is said about it
        _, few = self.site()
        self.assertNotIn("For complaints closed in", text(few["texas/how-long-does-a-complaint-take/index.html"]))


class SpanishGuideTests(Small):
    """Each state's guide in Spanish: its own words, the English guide's figures, and the two pages tied together."""

    def setUp(self):
        super().setUp()
        self.pages = Site([texas.build(bigger_texas()), connecticut.build(bigger_connecticut())], date(2026, 12, 27)).build()

    def test_each_state_has_a_guide_in_spanish_paired_with_the_english_one(self):
        for state in ("texas", "connecticut"):
            en, es = f"{state}/complaint-guide/", f"{state}/queja-de-seguros/"
            spanish, english = self.pages[es + "index.html"], self.pages[en + "index.html"]
            self.assertIn('<html lang="es">', spanish)
            self.assertIn('<html lang="en">', english)
            # each page names both languages and itself, and English is the default: the pair search engines ask for
            pair = [f'<link rel="alternate" hreflang="{code}" href="https://complaintodds.com/{to}">'
                    for code, to in (("en", en), ("es", es), ("x-default", en))]
            for page in (spanish, english):
                self.assertEqual(re.findall(r'<link rel="alternate"[^>]*>', page), pair)
            self.assertIn(f'<link rel="canonical" href="https://complaintodds.com/{es}">', spanish)
            self.assertIn(f"<loc>https://complaintodds.com/{es}</loc>", self.pages["sitemap.xml"])
            self.assertIn('hreflang="es" lang="es">Esta guía en español</a>', english)
            self.assertIn('hreflang="en" lang="en">This guide in English</a>', spanish)
            self.assertIn('hreflang="es" lang="es">Guía en español</a>', self.pages[f"{state}/index.html"])
            self.assertIn(f"https://complaintodds.com/{es}", self.pages["llms.txt"])
            self.assertLessEqual(len(title(spanish)), 70)
            desc = html.unescape(re.search(r'<meta name="description" content="(.*?)">', spanish).group(1))
            self.assertLessEqual(len(desc), 165)
        self.assertIn('hreflang="es" lang="es">en español</a>', self.pages["index.html"])
        self.assertIn('hreflang="es" lang="es">en español</a>', self.pages["data/index.html"])
        # no other page claims a second language
        self.assertEqual(len([p for p, page in self.pages.items() if p.endswith(".html") and 'rel="alternate"' in page]), 4)
        check_links(self, self.pages)
        css = (Path(__file__).resolve().parent.parent / "assets" / "site.css").read_text()
        self.assertIn(".guide~.sec .words{grid-template-columns:1fr 1fr", css)      # on paper the word list takes two columns

    def test_the_spanish_guide_gives_the_figures_of_the_english_guide(self):
        for state in ("texas", "connecticut"):
            spanish = text(main_of(self.pages[f"{state}/queja-de-seguros/index.html"]))
            english = text(main_of(self.pages[f"{state}/complaint-guide/index.html"]))
            en_share = re.search(r"Share of complaints that [^:]+: ([^.]+)\.", english).group(1)
            es_share = re.search(r"Porcentaje de las quejas que [^:]+: ([^.]+)\.", spanish).group(1)
            self.assertTrue(re.findall(r"\d+%", es_share))
            self.assertEqual(re.findall(r"\d+%", es_share), re.findall(r"\d+%", en_share))
            en_wait = re.search(r"Half of the complaints were closed within ([^.]+)\.", english).group(1)
            es_wait = re.search(r"La mitad de las quejas se cerraron en un plazo de ([^.]+)\.", spanish).group(1)
            self.assertEqual(re.findall(r"\d+", es_wait), re.findall(r"\d+", en_wait))
        tx = text(main_of(self.pages["texas/queja-de-seguros/index.html"]))
        self.assertIn("auto 62%", tx)                                       # the share the English pages give for Texas auto
        self.assertIn("quejas cerradas de julio de 2022 al 15 de junio de 2026", tx)       # the English guide: July 2022 to June 15, 2026

    def test_the_spanish_guide_is_in_spanish_and_says_what_is_in_english(self):
        raw = self.pages["texas/queja-de-seguros/index.html"]
        said = text(raw)
        self.assertIn("<h1>Cómo presentar una queja contra una aseguradora en Texas</h1>", raw)
        self.assertIn("Presentar una queja ante el Departamento de Seguros de Texas (TDI, por sus siglas en inglés) es gratis.", said)
        # what the department's complaint system shows on its sign-in page
        self.assertIn(f'<a href="{html.escape(config.TDI_PORTAL)}">sistema de quejas en línea</a>', raw)
        self.assertIn("elija «Spanish» para verlo en español", said)
        self.assertIn("crear una cuenta con un correo electrónico y una contraseña", said)
        self.assertIn("en un plazo de 90 días", said)
        self.assertIn("800-252-3439", said)
        # the claim deadlines, from the numbers in odds/deadlines.py
        self.assertIn("15 días para confirmar que recibió una reclamación", said)
        self.assertIn("15 días hábiles para aceptarla o rechazarla", said)
        self.assertIn("5 días hábiles para pagar una vez que acepta", said)
        self.assertIn("Settled or more money paid or due: reclamación resuelta, o más dinero pagado o por pagar.", said)
        for english in ("The department", "Filing a complaint", "Source:", "Records through", "is not a law firm"):
            self.assertNotIn(english, said)
        # the notice every page carries, in Spanish, and menus marked as English for a screen reader
        self.assertIn("No es un bufete de abogados, ni una aseguradora, ni una agencia del gobierno, y nada de lo que hay aquí "
                      "es asesoría legal.", said)
        self.assertIn("Registros de Texas hasta el 15 de junio de 2026. Páginas generadas el 27 de diciembre de 2026.", said)
        self.assertIn("El resto de este sitio está en inglés.", said)
        self.assertIn('<nav class="nav" aria-label="Menú principal, en inglés" lang="en">', raw)
        self.assertIn('<div lang="en"><div class="cols">', raw)                    # the menus at the foot are English too
        self.assertIn('<div class="pick" lang="en">', raw)
        self.assertIn('<a class="skip" href="#content">Ir al contenido</a>', raw)
        self.assertIn('<meta property="og:locale" content="es_US">', raw)
        ld = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', raw, re.S)]
        self.assertIn("es", [d.get("inLanguage") for d in ld])
        ct = text(self.pages["connecticut/queja-de-seguros/index.html"])
        self.assertIn("ante el Departamento de Seguros de Connecticut (CID, por sus siglas en inglés) es gratis", ct)
        self.assertIn("insurance@ct.gov", ct)
        self.assertIn("Money recovered: dinero recuperado para la persona que se quejó.", ct)
        self.assertNotIn("Cuánto tiempo tiene la aseguradora", ct)             # Connecticut has no claim deadline check
        # English pages are untouched by any of this
        self.assertNotIn("og:locale", self.pages["texas/complaint-guide/index.html"])
        self.assertIn('<nav class="nav" aria-label="Main">', self.pages["texas/complaint-guide/index.html"])

    def test_the_spanish_words_in_the_config_end_as_sentences_and_link_to_listed_pages(self):
        for code in ("tx", "ct"):
            es = config.STATES[code]["es"]
            for said in es["before"] + es["file"] + es["steps"] + es["limits"] + [es["summary"], es["note"]]:
                self.assertTrue(said.endswith("."), said)
                for key in re.findall(r"\]\((\w+)\)", said):
                    self.assertIn(key, es["pages"])
            for key in es["more"]:
                self.assertIn(key, es["pages"])
            for label, url in es["pages"].values():
                self.assertTrue(label and url.startswith("https://"), url)
        self.assertEqual([v["es"] for v in config.LINES.values()], ["auto", "vivienda", "salud", "vida"])

    def test_a_state_without_spanish_words_gets_no_spanish_page(self):
        del config.STATES["ct"]["es"]
        pages = Site([texas.build(bigger_texas()), connecticut.build(bigger_connecticut())], date(2026, 12, 27)).build()
        self.assertNotIn("connecticut/queja-de-seguros/index.html", pages)
        self.assertNotIn("hreflang", pages["connecticut/complaint-guide/index.html"])
        self.assertNotIn("español", pages["connecticut/index.html"])
        self.assertIn("texas/queja-de-seguros/index.html", pages)
        check_links(self, pages)


class EveryStateTests(Small):
    """Every state has a page and a place in the menu, whether or not it publishes complaint records."""

    def setUp(self):
        super().setUp()
        self.pages = Site([texas.build(bigger_texas()), connecticut.build(bigger_connecticut())], date(2026, 12, 27)).build()
        self.entries = list(directory.DIRECTORY.values())

    def test_the_directory_names_fifty_states_and_the_district_once_each(self):
        self.assertEqual(len(self.entries), 51)
        self.assertEqual(len({e["name"] for e in self.entries}), 51)
        self.assertEqual(len({e["slug"] for e in self.entries}), 51)
        self.assertEqual([e["name"] for e in self.entries], sorted(e["name"] for e in self.entries))
        taken = {p.split("/")[0] for p in self.pages if "/" in p} - {e["slug"] for e in self.entries}
        for e in self.entries:
            self.assertNotIn(e["slug"], taken)                               # a state's address is nobody else's
            self.assertRegex(e["slug"], r"^[a-z]+(-[a-z]+)*$")
            self.assertTrue(e["file_url"].startswith("https://"), e["name"])
            self.assertTrue(e["regulator"] and e["phones"], e["name"])
            for label, number in e["phones"]:
                self.assertTrue(label and re.search(r"\d{3}", number), (e["name"], label, number))
            self.assertIn(e["phones_from"], ("own", "naic"))
            for k, said, url in e["publishes"]:
                self.assertIn(k, directory.KINDS)
                self.assertTrue(said.endswith(".") and url.startswith("https://"), e["name"])
            for said in e["says"]:
                self.assertTrue(said.endswith("."), (e["name"], said))
        # the two states whose records this site counts are the two the directory says publish a record of every complaint
        self.assertEqual({e["slug"] for e in self.entries if directory.kind(e) == "records"}, set(config.STATES_BY_SLUG)
                         if hasattr(config, "STATES_BY_SLUG") else {"texas", "connecticut"})

    def test_each_state_without_records_has_a_page_that_says_where_to_file(self):
        seen_titles, seen_descs = set(), set()
        for e in self.entries:
            page = self.pages[e["slug"] + "/index.html"]
            if e["slug"] in ("texas", "connecticut"):
                self.assertIn("complaints", text(main_of(page)))             # these two keep their own pages
                continue
            main, said = main_of(page), text(main_of(page))
            self.assertEqual(len(re.findall(r"<h1[ >]", page)), 1)
            place = directory.place(e)
            self.assertIn(f"<h1>Insurance complaints in {html.escape(place)}</h1>", main)
            self.assertIn(f'<link rel="canonical" href="https://complaintodds.com/{e["slug"]}/">', page)
            self.assertIn(f"<loc>https://complaintodds.com/{e['slug']}/</loc>", self.pages["sitemap.xml"])
            self.assertLessEqual(len(title(page)), 70, title(page))
            desc = html.unescape(re.search(r'<meta name="description" content="(.*?)">', page).group(1))
            self.assertLessEqual(len(desc), 165, desc)
            seen_titles.add(title(page)), seen_descs.add(desc)
            # where to file: the department's own page, its phone lines, and the summary builder set to this state
            self.assertIn(f'<a href="{html.escape(e["file_url"])}">the {html.escape(e["regulator"])}</a>', main)
            for label, number in e["phones"]:
                self.assertIn(f"{label}: {number}", said)
            self.assertIn("Filing is free.", said)
            self.assertRegex(main, r'href="\.\./file-a-complaint/\?s=[A-Za-z+]+">complaint summary builder</a>')
            if e["phones_from"] == "naic":
                self.assertIn("Phone numbers are from the NAIC's directory of insurance departments.", said)
            else:
                self.assertNotIn("Phone numbers are from the NAIC", said)
            for what in e["says"]:
                self.assertIn(what, said)
            for k, what, url in e["publishes"]:
                self.assertIn(what, said)
                self.assertIn(f'href="{html.escape(url)}"', main)
            if not any(k in ("index", "files", "other") for k, _, _ in e["publishes"]):
                self.assertIn("We found no complaint figures for each company published by the " + e["regulator"], said)
            else:
                self.assertNotIn("We found no complaint figures", said)
            # the three things a reader came for, at the top: where to file, who to call, what is published
            facts = main.split('<div class="facts">')[1].split("</section>")[0]
            self.assertEqual(facts.count('<div class="fact">'), 3)
            self.assertIn(f'<a href="{html.escape(e["file_url"])}">The department\'s complaint page</a>', facts)
            by_company = directory.kind(e) in ("index", "files")
            t = e["totals"]
            self.assertIn("Figures for each company" if by_company else "A yearly total only" if t else "Nothing we could find", facts)
            # the department's own numbers, in its words, each with the page they are on
            if t:
                numbers = main.split('<section class="sec" id="numbers">')[1].split("</section>")[0]
                self.assertIn(html.escape(t["said"]), numbers)
                self.assertIn(f'<a href="{html.escape(t["url"])}">{html.escape(t["source"])}</a>', numbers)
                for value in (t["count_text"], t["money_text"]):
                    if value:
                        self.assertRegex(numbers, r'<div class="v(?: words)?">' + re.escape(html.escape(value)) + "</div>")
                self.assertIn("these figures cannot be set beside another state's", text(numbers))
                self.assertEqual("These are the newest figures we found." in text(numbers), t["old"], e["name"])
                self.assertEqual("search results that quote it" in text(numbers), t["quoted"], e["name"])
            else:
                self.assertNotIn('id="numbers"', main)
            self.assertIn(">All states</a> / ", page.split('<nav class="crumbs"')[1].split("</nav>")[0])
            # what records show elsewhere is offered as an example, never as this state's figure
            self.assertIn(f"another state's figures do not predict {place}'s.", said)
            self.assertIn("Nothing here is legal advice.", said)
            for never in ("you should", "You should", "we recommend", "best insurer", "worst insurer", "lawyer"):
                self.assertNotIn(never, said)
        self.assertEqual(len(seen_titles), 49)
        self.assertEqual(len(seen_descs), 49)
        self.assertEqual(sum(1 for e in self.entries if e["totals"]), 41)
        # a number a phone can dial is a link; one with letters stays as it is written
        self.assertIn('<a href="tel:+18006861526">800-686-1526</a>', self.pages["ohio/index.html"])
        self.assertIn("<b>1-800-INSURAK</b>", self.pages["alaska/index.html"])
        dc = text(main_of(self.pages["district-of-columbia/index.html"]))
        self.assertIn("File a complaint in the District of Columbia", dc)
        self.assertNotIn("in District of Columbia", dc)

    def test_the_summary_builder_takes_every_state_by_name(self):
        app = (Path(__file__).resolve().parent.parent / "assets" / "app.js").read_text()
        names = json.loads(re.search(r"var STATES = (\[.*?\]);", app).group(1))
        self.assertEqual(names, [e["name"] for e in self.entries])          # a state page's link to the builder sets its state
        self.assertIn('if (q.get("s") && STATES.indexOf(q.get("s")) >= 0) lbState.value = q.get("s");', app)

    def test_one_page_lists_every_state_and_counts_what_they_publish(self):
        page = self.pages["states/index.html"]
        main, said = main_of(page), text(main_of(page))
        self.assertIn("<h1>Insurance complaints, state by state</h1>", main)
        rows = re.findall(r"<tr>(.*?)</tr>", main.split("<tbody>")[1].split("</tbody>")[0], re.S)
        self.assertEqual(len(rows), 51)
        for e, row in zip(self.entries, rows):
            self.assertIn(f'<a href="../{e["slug"]}/">{html.escape(e["name"])}</a>', row)
            self.assertIn(html.escape(e["phones"][0][1]), row)
            t = e["totals"]
            if t and e["slug"] not in ("texas", "connecticut"):                # the department's own figures, with what they count
                for value, what in ((t["count_text"], t["count_what"]), (t["money_text"], t["money_what"])):
                    if value:
                        self.assertIn(f'{html.escape(value)} <span class="aka-s">{html.escape(what)}, {html.escape(t["period"])}</span>', row)
        kinds = [directory.kind(e) for e in self.entries]
        records, by_company = kinds.count("records"), kinds.count("files") + kinds.count("index")
        totals_only = sum(1 for e, k in zip(self.entries, kinds) if k not in ("records", "files", "index") and e["totals"])
        nothing = 51 - records - by_company - totals_only
        self.assertEqual((records, by_company, totals_only, nothing), (2, 23, 21, 5))
        self.assertIn("Two states publish a record of every complaint. Connecticut and Texas.", said)
        self.assertIn("23 more publish complaint figures for each company. Alaska, Arizona, California,", said)
        self.assertIn("21 publish only the department's own yearly totals. Alabama, Arkansas, Delaware,", said)
        self.assertIn("For five we found nothing. Kentucky, Minnesota, Rhode Island, Virginia, West Virginia.", said)
        self.assertIn("They cannot be compared state to state.", said)
        self.assertIn("A record of every complaint, counted on this site", said)
        self.assertLessEqual(len(title(page)), 70)
        desc = html.unescape(re.search(r'<meta name="description" content="(.*?)">', page).group(1))
        self.assertLessEqual(len(desc), 165, desc)
        self.assertIn("<loc>https://complaintodds.com/states/</loc>", self.pages["sitemap.xml"])
        self.assertIn("https://complaintodds.com/states/", self.pages["llms.txt"])
        self.assertIn("https://complaintodds.com/wyoming/", self.pages["llms.txt"])

    def test_every_page_carries_the_menu_of_states(self):
        options = "".join(f'<option value="{{}}{e["slug"]}/">{html.escape(e["name"])}</option>' for e in self.entries)
        for path, page in self.pages.items():
            if not path.endswith(".html") or path == "404.html" or "<main>" not in page:
                continue
            depth = "../" * path.count("/")
            head = page.split("<main>")[0]
            self.assertEqual(head.count('<select class="go" aria-label="Go to a state" hidden>'), 1, path)
            self.assertIn('<optgroup label="Every state">' + options.replace("{}", depth) + "</optgroup>", head, path)
            here = ' aria-current="page"' if path == "states/index.html" else ""
            self.assertIn(f'<a href="{depth}states/"{here}>All states</a>', head.split("</select>")[1], path)   # the way in without script
            self.assertEqual(len(re.findall(r"<option value=\"[^\"]+\">", head)), 53, path)         # two with records, then all 51
        home = self.pages["index.html"]
        self.assertIn('<label for="go-state">Your state</label><select class="go" id="go-state"', home)
        app = (Path(__file__).resolve().parent.parent / "assets" / "app.js").read_text()
        self.assertIn('document.querySelectorAll("select.go")', app)
        self.assertIn("s.hidden = false", app)
        check_links(self, self.pages)

    def test_the_home_page_says_why_the_records_matter_with_figures_from_them(self):
        home = main_of(self.pages["index.html"])
        why = text(home.split("<h2>Why these records matter</h2>")[1].split("</section>")[0])
        self.assertIn("An insurance department will tell you how to file a complaint. It will not tell you how complaints like "
                      "yours usually end. Its records do.", why)
        tx = self.pages["texas/index.html"]
        auto = re.search(r"(\d+)% of auto insurance complaints", text(main_of(tx)) + text(home))
        self.assertIsNotNone(auto)
        self.assertIn(f"In Texas, {auto.group(1)}% of auto insurance complaints ended with the claim settled", why)
        self.assertIn("You can see what is kept out of view. We read the complaint pages of all 51 insurance departments, in 50 "
                      "states and the District of Columbia. Two publish a record of every complaint, which is what it takes to "
                      "count how complaints ended. 23 more publish complaint figures for each company. For 21 we found only the "
                      "department's own yearly totals, and for five we found nothing. See every state.", why)
        for corny in ("empower", "peace of mind", "fight back", "knowledge is power", "level the playing field", "!"):
            self.assertNotIn(corny, why)
        # the preview keeps to the two states it shows
        self.assertNotIn("Why these records matter", built(preview=True)["index.html"])


class FrameTests(Small):
    """What every page shares: the way around at the top, the map of the site at the foot, and the look."""

    def setUp(self):
        super().setUp()
        self.pages = Site([texas.build(bigger_texas()), connecticut.build(bigger_connecticut())], date(2026, 12, 27)).build()

    def test_every_page_has_the_same_top_and_foot(self):
        for path, page in self.pages.items():
            if not path.endswith(".html") or "<main>" not in page:
                continue
            top, rest = page.split("<main>")
            self.assertEqual(page.count('<a class="skip" href="#content">'), 1, path)        # past the menus in one step
            self.assertIn('<header class="top"><div class="wrap mast"><a class="brand" href="', top, path)
            self.assertIn('<div class="wrap" id="content">', top, path)
            self.assertEqual(top.count("<svg"), 1, path)                                      # the mark, once, beside the name
            menu = top.split('<nav class="nav"')[1].split("</nav>")[0]
            self.assertEqual(re.findall(r">([^<]+)</a>", menu), ["All states", "Find an insurer", "File a complaint", "How to read this"], path)
            self.assertIn('#lookup">Find an insurer</a>', menu, path)
            foot = rest.split('<footer class="foot">')[1]
            for label, links in (("Complaint records", ["Texas", "Connecticut", "All states"]),
                                 ("Tools", ["Find an insurer", "File a complaint", "Texas claim deadline check"]),
                                 ("About the numbers", ["How to read this", "Words explained", "Use the data", "Findings", "About", "Privacy"])):
                block = foot.split(f'<nav aria-label="{label}"><h2>{label}</h2>')[1].split("</nav>")[0]
                self.assertEqual(re.findall(r">([^<]+)</a>", block), links, path)
            self.assertEqual(page.count("</footer>"), 1, path)
            self.assertLess(page.index("</main>"), page.index('<footer class="foot">'), path)
        # the page a menu link leads to is marked as the one being read
        self.assertIn('/" aria-current="page">File a complaint</a>', self.pages["file-a-complaint/index.html"].split("<main>")[0])
        self.assertIn('/" aria-current="page">How to read this</a>', self.pages["method/index.html"].split("<main>")[0])
        self.assertNotIn("aria-current", self.pages["index.html"].split("<main>")[0])
        # the preview shows two states and no menus
        preview = built(preview=True)["index.html"]
        self.assertNotIn('class="skip"', preview)
        self.assertNotIn('<select class="go"', preview.split("<main>")[0])

    def test_the_look_is_one_set_of_rules(self):
        css = (Path(__file__).resolve().parent.parent / "assets" / "site.css").read_text(encoding="utf-8")
        for token in ("--plane:", "--surface:", "--ink:", "--ink-2:", "--line:", "--blue:", "--action:", "--title:", "--body:"):
            self.assertIn(token, css.split("*{box-sizing")[0])
        self.assertEqual(css.count("{color-scheme:dark"), 2)                   # the dark set, by the reader's setting and by choice
        self.assertIn("h1,h2{font-family:var(--title)", css)                    # titles in the serif, in sentence case
        heading = re.search(r"h1,h2\{([^}]*)\}", css).group(1)
        self.assertNotIn("uppercase", heading)
        self.assertIn(":focus-visible{outline:2px solid var(--blue)", css)
        self.assertIn("@media (prefers-reduced-motion:reduce)", css)
        self.assertNotIn("box-shadow", css)                                     # sheets and rules, no shadows
        self.assertNotIn("gradient(", css.replace("repeating-linear-gradient(to bottom,transparent 0 35px", ""))   # but for the ledger lines


class ProductTests(Small):
    """The site presents itself as a finished thing a reader uses, not as somebody's project with its workings on show."""

    def setUp(self):
        super().setUp()
        self.pages = Site([texas.build(bigger_texas()), connecticut.build(bigger_connecticut())], date(2026, 12, 27)).build()

    def test_nothing_the_site_serves_points_at_where_the_program_is_kept(self):
        self.assertFalse(hasattr(config, "REPO_URL"))
        for path, page in self.pages.items():                               # every page, table, feed and text file
            self.assertNotIn("github", page.lower(), path)
        root = Path(__file__).resolve().parent.parent / "assets"
        for name in ("site.css", "app.js"):
            self.assertNotIn("github", (root / name).read_text(encoding="utf-8").lower(), name)
        # the typefaces' licences are the one place a maker's own address stays, as each licence requires: they are kept unchanged
        for licence in ("OFL-PublicSans.txt", "OFL-Newsreader.txt", "OFL-BarlowCondensed.txt", "OFL-IBMPlexMono.txt"):
            self.assertIn("SIL OPEN FONT LICENSE", (root / "fonts" / licence).read_text(encoding="utf-8"), licence)

    def test_the_site_does_not_call_itself_a_project(self):
        for path, page in self.pages.items():
            if not path.endswith((".html", ".txt")):
                continue
            said = text(page) if path.endswith(".html") else page
            for never in ("independent project", "proyecto independiente", "side project", "open source", "open-source"):
                self.assertNotIn(never, said, path)
        for path in ("index.html", "texas/index.html", "states/index.html", "ohio/index.html", "about/index.html"):
            foot = text("<body>" + self.pages[path].split('<footer class="foot">')[1])
            self.assertIn("ComplaintOdds is independent. It is not a law firm, an insurer or a government agency, and nothing here "
                          "is legal advice.", foot, path)
        self.assertIn("ComplaintOdds es independiente. No es un bufete de abogados", text(self.pages["texas/queja-de-seguros/index.html"]))
        self.assertIn("ComplaintOdds is independent. It is not a law firm", self.pages["llms.txt"])
        # what stays is what a reader can check: who runs it, how it is paid, and how the figures are made
        about = text(self.pages["about/index.html"])
        for kept in ("Who runs this", "Advertising and paid links", "How it is checked", "No figure is typed in by hand"):
            self.assertIn(kept, about)


class DatasetMarkupTests(Small):
    """What search engines read about each downloadable table. Google's notes on dataset markup ask for a name, a description
    of 50 to 5,000 characters and, to say how the table may be reused, a licence whose address names its version."""

    def setUp(self):
        super().setUp()
        self.pages = Site([texas.build(bigger_texas()), connecticut.build(bigger_connecticut())], date(2026, 12, 27)).build()

    def datasets(self):
        """Every dataset described anywhere in any page's markup, however deep it sits, with the page it is on."""
        found = []

        def walk(thing, path):
            if isinstance(thing, dict):
                kind = thing.get("@type")
                if kind == "Dataset" or (isinstance(kind, list) and "Dataset" in kind):
                    found.append((path, thing))
                for value in thing.values():
                    walk(value, path)
            elif isinstance(thing, list):
                for value in thing:
                    walk(value, path)

        for path, page in self.pages.items():
            if path.endswith(".html"):
                for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
                    walk(json.loads(block), path)
        return found

    def test_every_dataset_names_its_licence_and_the_file_it_describes(self):
        found = self.datasets()
        self.assertEqual(sorted(path for path, _ in found),
                         ["connecticut/auto-insurance/index.html", "connecticut/health-insurance/index.html", "data/index.html",
                          "texas/auto-insurance/index.html", "texas/health-insurance/index.html", "texas/home-insurance/index.html"])
        for path, data in found:
            self.assertTrue(data["name"].strip(), path)
            self.assertTrue(50 <= len(data["description"]) <= 5000, (path, len(data["description"])))
            self.assertEqual(data["license"], config.LICENSE_URL, path)                       # never left out, on any page
            self.assertRegex(data["license"], r"^https://creativecommons\.org/licenses/[a-z-]+/\d+\.\d+/$", path)   # the version is named
            self.assertIs(data["isAccessibleForFree"], True, path)
            self.assertEqual(data["creator"]["name"], "ComplaintOdds", path)
            files = data["distribution"]
            self.assertTrue(files, path)
            for file in files:                                                               # and each file it points at exists
                self.assertEqual((file["@type"], file["encodingFormat"]), ("DataDownload", "text/csv"), path)
                self.assertTrue(file["contentUrl"].startswith("https://complaintodds.com/"), path)
                self.assertIn(file["contentUrl"][len("https://complaintodds.com/"):], self.pages, path)
        # the page itself says the same thing in words, so the markup claims nothing a reader cannot see
        for path, _ in found:
            self.assertIn('href="https://creativecommons.org/licenses/by/4.0/"', self.pages[path], path)


class MendedAddressTests(Small):
    """The not-found page sends a damaged address on to the page that was meant. On December 30, 2026 every "Page not
    found" view in the visit counts was one real page with the tail of a Google Alerts link glued on with "&"."""

    HOME = "https://complaintodds.com"
    PAGE = "/texas/auto-insurance/progressive-county-mutual-insurance-company/"
    ALERTS = "?utm_source=google_alerts&utm_medium=referral"

    def test_only_the_not_found_page_carries_the_script_and_it_comes_before_anything_loads_or_counts(self):
        for switches in ({}, {"tag": "GTM-TEST123"}, {"ads": TEST_ADS, "tag": "GTM-TEST123"}):
            pages = built(**switches)
            page = pages["404.html"]
            self.assertEqual(page.count(f"<script>{RECOVER}</script>"), 1, switches)
            head = page.split("</head>")[0]
            at = head.index(RECOVER)
            self.assertLess(head.index("</title>"), at)
            later = ["<base ", '<link rel="preload"', '<link rel="stylesheet"']
            later += ["window.dataLayer", "googletagmanager"] if switches.get("tag") else []
            later += ["adsbygoogle"] if switches.get("ads") else []
            for mark in later:
                self.assertLess(at, head.index(mark), (mark, switches))
            for other, html_ in pages.items():
                if other != "404.html":
                    self.assertNotIn("l.replace(", html_, other)
                    self.assertNotIn("<template>", html_, other)
        self.assertNotIn("l.replace(", "".join(built(preview=True).values()))            # the preview goes nowhere

    def test_the_script_can_sit_in_a_page_and_names_no_address_but_this_site(self):
        self.assertNotIn("</", RECOVER)                                  # nothing that would end the script early
        self.assertNotIn("http", RECOVER)                                # it goes to l.origin, wherever it is served
        self.assertIn("l.replace(l.origin+c+q+l.hash)", RECOVER)
        self.assertIn(r"if(c===p||!/^\/(?:[a-z0-9._-]+\/)*[a-z0-9._-]*$/.test(c))return;", RECOVER)
        self.assertLess(RECOVER.index("d.write('<template>')"), RECOVER.index("l.replace("))   # nothing runs on the way out

    def mended(self, cases):
        """Run the page's own script, as built, for each (path, query, fragment). Returns where each one is sent, or None."""
        page = built(tag="GTM-TEST123")["404.html"]
        script = re.search(r"</title>\n<script>(.*?)</script>", page, re.S).group(1)
        self.assertEqual(script, RECOVER)
        program = (
            "const [script, cases] = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
            "const out = cases.map(([pathname, search, hash]) => { let to = null, wrote = '';"
            "new Function('location', 'document', script)({pathname, search, hash, origin: '" + self.HOME + "',"
            " replace: u => { to = u; }}, {write: s => { wrote += s; }});"
            "return [to, wrote]; });"
            "process.stdout.write(JSON.stringify(out));")
        done = subprocess.run(["node", "-e", program], input=json.dumps([script, cases]), capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        results = json.loads(done.stdout)
        for (to, wrote), case in zip(results, cases):
            self.assertEqual(wrote, "<template>" if to else "", case)   # the rest of the page is put out of action only when it goes
        return [to for to, _ in results]

    @unittest.skipUnless(shutil.which("node"), "needs Node to run the page's script")
    def test_damaged_addresses_go_to_the_page_that_was_meant(self):
        home, page, alerts = self.HOME, self.PAGE, self.ALERTS
        cases = [
            # the two kinds seen in the visit counts
            ((page + "&ct=ga&cd=CAEYACoUMTg0MjUyMjQ1MDA5NDc0MDUwNzcyGmM5NmJlNjFjNjg2N2Q1ZDI6Y29tOmVuOlVT&usg=AOvVaw0SB5ChwRj-RKEQsxwaL1Mk", "", ""),
             home + page + alerts),
            ((page + "&source=alertsmail&hl=en&gl=US&msgid=MTg0MjUyMjQ1MDA5NDc0MDUwNzc&s=AB2Xq4jspk7z9pOG1-Z2Y_In4_JQLkpjiJopSDQ", "", ""),
             home + page + alerts),
            ((page + "%26ct=ga%26cd=X", "", ""), home + page + alerts),
            ((page + "%26ct%3Dga%26cd%3DX", "", ""), home + page),
            # any other tail: cut, with no claim about where the visit came from
            (("/texas/2026/&utm_source=newsletter", "", ""), home + "/texas/2026/"),
            (("/texas/2026/&fbclid=abc", "?x=1", "#top"), home + "/texas/2026/?x=1#top"),
            (("/texas/2026/&ct=gab", "", ""), home + "/texas/2026/"),
            (("/texas/2026/&ct=ga", "?utm_source=x", ""), home + "/texas/2026/?utm_source=x"),
            (("/&ct=ga", "", ""), home + "/" + alerts),
            (("/texas/2026/%3Futm_source=x", "", ""), home + "/texas/2026/"),
            (("/texas/2026/%23lookup", "", ""), home + "/texas/2026/"),
            # what a sentence leaves behind a link
            (("/texas/2026/.", "", ""), home + "/texas/2026/"),
            (("/texas/2026/).", "", ""), home + "/texas/2026/"),
            (("/texas/2026/,", "", ""), home + "/texas/2026/"),
            (("/texas/2026/%22", "", ""), home + "/texas/2026/"),
            (("/texas/2026/%E2%80%9D", "", ""), home + "/texas/2026/"),
            (("/texas/2026/%20", "", ""), home + "/texas/2026/"),
            (("/texas/2026/%3E", "", ""), home + "/texas/2026/"),
            (("/llms.txt.", "", ""), home + "/llms.txt"),
            # capitals and doubled slashes
            (("/Texas/2026/", "", "#numbers"), home + "/texas/2026/#numbers"),
            (("/texas//2026/", "", ""), home + "/texas/2026/"),
        ]
        sent = self.mended([case for case, _ in cases])
        for (case, want), got in zip(cases, sent):
            self.assertEqual(got, want, case)
        # mending twice changes nothing more, so a mended address that is also missing just shows the not-found page
        again = []
        for to in sent:
            rest = to[len(home):]
            path_, _, frag = rest.partition("#")
            path_, _, query = path_.partition("?")
            again.append((path_, "?" + query if query else "", "#" + frag if frag else ""))
        self.assertEqual(self.mended(again), [None] * len(again))

    @unittest.skipUnless(shutil.which("node"), "needs Node to run the page's script")
    def test_an_address_with_nothing_to_mend_stays_and_nothing_is_sent_off_the_site(self):
        stay = [("/texas/nope/", "", ""), ("/", "", ""), ("/404.html", "", ""), ("/texas/2026/", "?a=1", ""),
                ("/assets/fonts/missing.woff2", "", ""),
                # nothing it cannot read
                ("/texas/%C3%A9/&ct=ga", "", ""), ("/texas/a%2Fb/&x", "", ""), ("/%5Cevil.example/&x", "", ""),
                ("/\\evil.example/&x", "", ""), ("/@evil.example/&x", "", ""), ("/texas/<script>/&x", "", ""),
                ("/https:/evil.example/&x", "", ""), ("/a:b/&x", "", "")]
        self.assertEqual(self.mended(stay), [None] * len(stay))
        # a doubled slash at the front is a path on this site, never the name of another one
        front = [("//evil.example/&x", "", ""), ("//evil.example//", "", ""), ("///evil.example/.", "", "")]
        for got in self.mended(front):
            self.assertEqual(got, self.HOME + "/evil.example/")


if __name__ == "__main__":
    unittest.main()
