"""Unit tests for the parsers and the page writer. Run: python -m unittest discover -s tests"""
import copy
import re
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from odds import config, connecticut, texas          # noqa: E402
from odds.model import Tally, clean_name, slugify, unique_slugs, window_start   # noqa: E402
from odds.render import ABOUT, Site                   # noqa: E402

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
                self.assertIn(target, pages, f"{path} links to missing {href}")
            self.assertNotIn("None", re.sub(r"<script.*?</script>", "", html, flags=re.S))

    def test_preview_is_one_page_without_links(self):
        states = [texas.build(TexasTests.rows(None)), connecticut.build(ConnecticutTests.rows(None))]
        pages = Site(states, date(2026, 12, 27), preview=True).build()
        self.assertEqual(list(pages), ["index.html"])
        self.assertNotIn('href="texas/', pages["index.html"])
        self.assertIn('id="lb-out"', pages["index.html"])


if __name__ == "__main__":
    unittest.main()
