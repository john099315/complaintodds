"""Unit tests for the parsers and the page writer. Run: python -m unittest discover -s tests"""
import copy
import re
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import build                                          # noqa: E402
from odds import config, connecticut, texas, texas_policies          # noqa: E402
from odds.model import Tally, clean_name, name_forms, name_key, per_100k, slugify, unique_slugs, window_start   # noqa: E402
from odds.render import ABOUT, Site, rate_text        # noqa: E402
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


def check_links(case, pages):
    """Every internal link in every page must point at a page or file that was built."""
    for path, html in pages.items():
        if not path.endswith(".html") or path == "404.html":
            continue
        base = path[: -len("index.html")]
        for href in re.findall(r'href="([^"#?]+)', html):
            if re.match(r"^(https?:|mailto:)", href) or href.endswith(".css"):
                continue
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
        for st in config.STATES.values():
            st.update(min_company=1, min_topic=1, min_topic_page=1, min_topic_company=1)

    def tearDown(self):
        config.STATES.clear()
        config.STATES.update(self._saved)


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
        self.assertIn("counts 9 confirmed complaints against auto insurers and 110,000 auto insurance policies", page)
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
        self.assertIn("In 2025 Texas confirmed 3 auto insurance complaints against this company. It had 60,000 auto insurance policies", acme)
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
        self.assertIn("Texas lists 60,000 auto insurance policies in force for this company at the end of 2025, and confirmed 3 complaints", acme)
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
        self.assertTrue(sheet[0].startswith("State,Insurance,Company,Complaints,Money recovered: complaints"))
        self.assertTrue(sheet[1].startswith("Connecticut,Auto insurance,All auto insurers,3,2,66.7,"))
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
                self.assertNotIn("county mutual", legal.lower())        # they write for several unrelated programs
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
            for label, url in proc["pages"].values():
                self.assertTrue(label and url.startswith(host), url)
            used = set()
            for said, key in proc["steps"] + proc["limits"] + [proc["time"]]:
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
        self.assertEqual([k for k, _ in ct["definitions"]][2:], ["Company overturned, share of all complaints",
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


if __name__ == "__main__":
    unittest.main()
