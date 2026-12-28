"""Site-wide settings, labels and the mapping from each state's vocabulary to ours."""
import os
from collections import OrderedDict

SITE_NAME = "ComplaintOdds"
SITE_URL = os.environ.get("SITE_URL", "https://complaintodds.com").rstrip("/")
CONTACT_EMAIL = "complaintodds@proton.me"     # printed for corrections and press
WHO_RUNS = "Run by Kevin John, built with an AI coding assistant."      # the About page only; no other page names a person
# The tables and counts this site makes are free to reuse with credit. The records behind them belong to the states.
LICENSE_NAME = "Creative Commons Attribution 4.0 licence"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"

# ---- Revenue switches. An empty value means off, and a switch that is off changes no page by a single byte. ----
# Google AdSense: the publisher id, "ca-pub-" and its digits. While it is set, every page carries Google's AdSense
# script in its head, the build writes /ads.txt for that publisher, the privacy page says the site shows
# advertising through Google and how to turn off personalised ads, and the About page says how the site is paid.
ADSENSE_CLIENT = "ca-pub-6021398757825825"
# Paid links to a site where a reader can ask for insurance quotes: a line of insurance ("auto", "home") -> an
# https address. Company pages and line pages of that line, in every state, then show one box marked "Paid link"
# under the main figures. The box names no insurer. The About page says how the site is paid. Off: no address yet.
QUOTE_LINKS = {}
# ---- Counting visits. An empty value means off: no tag on any page, and the privacy page says nothing about it. ----
# The Google tag of the Google Analytics property "complaintodds.com" (web stream "ComplaintOdds", measurement id
# G-7G3XYPDVPJ). While it is set, every page carries Google's tag in its head and the privacy page says what is
# counted. In the property itself, form interactions, site search and video are switched off, and the "c" and "s"
# parts of a page address (the insurer and state a link hands to the summary builder) are redacted before sending.
GOOGLE_TAG = "GTM-T6HGJ6M3"
WINDOW_MONTHS = 48          # rolling window of closed complaints
CELL_MIN = 20               # smallest group we print a percentage for
TITLE_MAX = 70              # longest page title we aim for; a very long company name can still push past it

LINES = OrderedDict([
    ("auto", {"name": "Auto insurance", "slug": "auto-insurance", "adj": "auto"}),
    ("home", {"name": "Home insurance", "slug": "home-insurance", "adj": "home"}),
    ("health", {"name": "Health insurance", "slug": "health-insurance", "adj": "health",
                "find": "Find your claim number and the plan's full name. Both are on the explanation of benefits or the denial letter."}),
    ("life", {"name": "Life insurance and annuities", "slug": "life-insurance", "adj": "life",
              "find": "Find your policy or claim number and the company's full name. Both are on the policy and on the company's letters."}),
])
FIND_DEFAULT = "Find your claim number and the company's full name. Both are on the adjuster's letter or your policy declarations page."

# topic key -> (label, group). "problem" = what the company did; "issue" = what the claim was about.
TOPICS = OrderedDict([
    ("lowball-offer", ("Lowball settlement offers", "problem")),
    ("claim-delay", ("Claim delays", "problem")),
    ("claim-denied", ("Denied claims", "problem")),
    ("claim-handling", ("Poor claim service", "problem")),
    ("adjuster-handling", ("Adjuster handling", "problem")),
    ("fault-dispute", ("Disputes over fault", "problem")),
    ("total-loss", ("Total loss", "issue")),
    ("actual-cash-value", ("Actual cash value", "issue")),
    ("diminished-value", ("Diminished value", "issue")),
    ("loss-of-use", ("Rental car and loss of use", "issue")),
    ("damage-dispute", ("Disputes over the damage", "issue")),
    ("storage-fees", ("Storage fees", "issue")),
    ("shared-fault", ("Shared-fault deductions", "issue")),
    ("aftermarket-parts", ("Aftermarket parts", "issue")),
    ("labor-rate", ("Body shop labor rates", "issue")),
    ("repair-choice", ("Choice of repair shop", "issue")),
    ("driver-not-cooperating", ("Insured driver not cooperating", "issue")),
    ("driver-not-covered", ("Driver not covered", "issue")),
    ("roof", ("Roof claims", "issue")),
    ("water-damage", ("Water damage", "issue")),
    ("hail", ("Hail damage", "issue")),
    ("wind", ("Wind damage", "issue")),
    ("plumbing", ("Plumbing leaks", "issue")),
    ("deductible", ("Deductibles", "issue")),
    ("appraisal", ("Appraisal", "issue")),
    ("depreciation", ("Depreciation", "issue")),
    ("mold", ("Mold", "issue")),
    ("foundation", ("Foundation damage", "issue")),
    ("overhead-and-profit", ("Contractor overhead and profit", "issue")),
    ("hurricane-beryl", ("Hurricane Beryl", "issue")),
    ("medical-necessity", ("Medical necessity", "issue")),
    ("prior-authorization", ("Prior authorization", "issue")),
    ("balance-billing", ("Balance bills", "issue")),
    ("emergency-care", ("Emergency care", "issue")),
    ("cost-sharing", ("Cost sharing and out-of-pocket limits", "issue")),
    ("network-access", ("Access to in-network care", "issue")),
    ("provider-directory", ("Wrong provider listings", "issue")),
    ("prescriptions", ("Prescription drugs and pharmacies", "issue")),
    ("ground-ambulance", ("Ground ambulance", "issue")),
    ("air-ambulance", ("Air ambulance", "issue")),
    ("cancer-care", ("Cancer care", "issue")),
    ("mental-health", ("Mental health care", "issue")),
    ("lab-services", ("Lab services", "issue")),
    ("cash-value", ("Cash value", "issue")),
    ("policy-service", ("Policy service and delays", "problem")),
    ("premium-refund", ("Premium refunds", "issue")),
    ("premium-rating", ("Premiums and rates", "issue")),
    ("cancellation", ("Cancelled policies", "issue")),
    ("non-renewal", ("Non-renewals", "issue")),
    ("misrepresentation", ("Misrepresentation of the policy", "issue")),
])
TOPIC_LABEL_BY_LINE = {
    ("home", "loss-of-use"): "Living expenses and loss of use",
    ("health", "lowball-offer"): "Low claim payments",
}

TX_REASONS = {
    "Unsatisfactory Settle/Offer": "lowball-offer",
    "Delays (Claims Handling)": "claim-delay",
    "Denial Of Claim": "claim-denied",
    "Cust Service Claim Handling": "claim-handling",
    "Liability Dispute": "fault-dispute",
    "Claim Underpayment": "lowball-offer",
    "Medical Necessity": "medical-necessity",
    "Balance Billing": "balance-billing",
    "Authorization Dispute": "prior-authorization", "Prior Authorization": "prior-authorization",
    "Delays In Authorization": "prior-authorization", "Delayed Authorization": "prior-authorization",
    "Access to Care": "network-access", "Participating Provider Avail.": "network-access",
    "Inaccurate Provider Listing": "provider-directory",
    "Maximum Out of Pocket": "cost-sharing",
    "Denial Of Pymt For Emerg Care": "emergency-care",
    "Cash Value": "cash-value",
    "Cust Srvc Policy Holder Srvcs": "policy-service", "Delays (Policyholder Service)": "policy-service",
    "Refund Of Premium": "premium-refund",
    "Premium and Rating": "premium-rating",
    "Cancellation": "cancellation",
    "Non-Renewal": "non-renewal",
    "Misrepresentation": "misrepresentation",
}
TX_KEYWORDS = {
    "ADJUSTER'S HANDLING": "adjuster-handling", "TOTAL LOSS": "total-loss", "ACV": "actual-cash-value",
    "DIMINISHED VALUE": "diminished-value", "LOSS OF USE": "loss-of-use", "DAMAGE DISPUTE": "damage-dispute",
    "STORAGE FEE": "storage-fees", "COMPARATIVE NEGLIGENCE": "shared-fault", "AFTERMARKET PARTS": "aftermarket-parts",
    "LABOR RATE": "labor-rate", "REPAIR CHOICE": "repair-choice", "UNCOOPERATIVE INSURED": "driver-not-cooperating",
    "DRIVER NOT COVERED": "driver-not-covered", "ROOF": "roof", "WATER DAMAGE": "water-damage", "HAIL": "hail",
    "WIND": "wind", "PLUMBING": "plumbing", "DEDUCTIBLE": "deductible", "APPRAISAL": "appraisal",
    "DEPRECIATION": "depreciation", "MOLD": "mold", "FOUNDATION": "foundation",
    "OVERHEAD AND PROFIT": "overhead-and-profit", "2024 Hurricane Beryl": "hurricane-beryl",
    "EMERGENCY CARE": "emergency-care", "PRESCRIPTION": "prescriptions", "PHARMACY": "prescriptions",
    "PHARMACY BENEFIT MANAGEMENT": "prescriptions", "COST SHARING RESPONSIBILITY": "cost-sharing",
    "GROUND AMBULANCE": "ground-ambulance", "AIR AMBULANCE": "air-ambulance", "CANCER": "cancer-care",
    "Network Adequacy": "network-access", "LAB SERVICES": "lab-services", "Mental Health Condition": "mental-health",
}
TX_LINES = {"Automobile": "auto", "Homeowners": "home", "Accident and Health": "health", "Life & Annuity": "life"}
TX_INSURER_ROLES = ("Ins Co", "U.S. Domiciled Insurer", "TWIA", "Texas Fair Insurance Plan")
# Health plans that are not licensed as insurance companies but do the same job for the person covered.
TX_INSURER_ROLES_EXTRA = {"health": ("Health Maintenance Org", "Exclusive Provider Org")}
# Texas closing labels that mean a refund, or a policy put back, rather than a claim payment.
TX_FIXED = frozenset(["Premium Refunded", "Cash Surrender Paid", "Policy Issued/Restored", "Cancellation Withdrawn",
                      "Non-Renewal Rescinded", "Rate Problem Resolved"])
TX_ROLES = OrderedDict([
    ("Insured", "Policyholders"),
    ("Third Party", "Third parties, claiming against someone else's insurer"),
    ("Attorney", "Attorneys"),
    ("Adjuster", "Public adjusters"),
    ("Lienholder", "Lienholders"),
    ("Relative", "Relatives of the policyholder"),
])
TX_ROLES_EXTRA = {
    "health": OrderedDict([
        ("Provider", "Doctors, hospitals and other providers"), ("Hospital", "Doctors, hospitals and other providers"),
        ("Third Party Billing Service", "Billing services, filing for providers"),
    ]),
    "life": OrderedDict([("Beneficiary", "Beneficiaries")]),
}

CT_SUBREASONS = {
    "Unsatisfactory Settlement/Offer": "lowball-offer", "Unsatisfactory Settlement": "lowball-offer",
    "Unsatisfactory Offer": "lowball-offer",
    "Claim Delay": "claim-delay", "Claim Delays": "claim-delay",
    "Claim Denial": "claim-denied", "Denial": "claim-denied",
    "Adjuster Handling": "adjuster-handling",
    "Actual Cash Value Dispute": "actual-cash-value", "Loss of Use": "loss-of-use",
    "Diminished Value": "diminished-value", "Labor Rate": "labor-rate", "Storage Fees": "storage-fees",
    "Contributory Comparative Negligence": "shared-fault",
    "After Market Parts/Unsatisfactory Settlement": "aftermarket-parts",
    "Medical Necessity Denial": "medical-necessity", "UR MEDICALLY NECESSARY DENIAL": "medical-necessity",
    "Medical Necessity": "medical-necessity", "Medically Necessary": "medical-necessity",
    "Surprise Billing": "balance-billing", "No Surprise Billing Act": "balance-billing",
    "Authorization Dispute": "prior-authorization",
    "Co-pay, Deductible, and Co-Insurance Issues": "cost-sharing",
    "Provider Listing Dispute": "provider-directory",
    "Pharmacy Benefits": "prescriptions",
    "Mental Health Parity": "mental-health",
    "Participating Provider Availability/Timely Access to Care": "network-access", "In-network Exception": "network-access",
}
# Connecticut files health complaints under three coverage labels: the market (group, individual) or plain "A & H".
CT_LINES = {"Individual Private Passenger": "auto", "Homeowners": "home", "A & H": "health", "Group": "health", "Individual": "health"}
CT_SEGMENTS = OrderedDict([
    ("Liability", "Liability, a claim against another driver's policy"),
    ("Collision", "Collision"),
    ("Comprehensive", "Comprehensive"),
])
CT_SEGMENTS_BY_LINE = {
    "auto": CT_SEGMENTS,
    "health": OrderedDict([
        ("Health Exchange", "Health exchange plans"), ("Exchange", "Health exchange plans"),
        ("Self Funded/ERISA", "Self-funded employer plans"),
        ("Long Term Care", "Long-term care"),
        ("Dental", "Dental"), ("Dental Exchange", "Dental"),
        ("Medicare Supplement(Policies or Certs)", "Medicare supplement"), ("Medicare Supplement Plan N", "Medicare supplement"),
        ("Medicare Supplement Plan G", "Medicare supplement"), ("Medicare Supplement Plan F", "Medicare supplement"),
        ("Medicare Select", "Medicare supplement"),
        ("Disability Income", "Disability income"),
    ]),
}

STATES = OrderedDict([
    ("tx", {
        "code": "tx", "name": "Texas", "slug": "texas",
        "regulator": "Texas Department of Insurance",
        "source_title": "Texas Department of Insurance: Insurance complaints, all data",
        "source_url": "https://data.texas.gov/dataset/Insurance-complaints-All-data/ubdr-4uff",
        "csv_url": "https://data.texas.gov/resource/ubdr-4uff.csv?$where=closed_date%3E%27{since}%27&$limit=5000000",
        "file_url": "https://www.tdi.texas.gov/tips/ways-we-can-help.html",
        "file_label": "the Texas Department of Insurance complaint page",
        "file_extra": "",
        "primary": "either",
        "metrics": OrderedDict([
            ("either", "Settled or more money paid or due"), ("settled", "Claim settled"),
            ("more", "More money paid or due"), ("fixed", "Refund or policy restored"), ("confirmed", "Confirmed by the state"),
        ]),
        "short": {"either": "Settled or more money paid or due", "settled": "Settled", "more": "More money paid or due",
                  "fixed": "Refund or restored", "confirmed": "Confirmed"},
        "primary_phrase": "ended with the claim settled, more money paid or due, or both",
        "title_phrase": "settled or more money",        # the same outcome in the fewest accurate words, for page titles
        # Complaints that are not about a claim are led by the outcome that fits them.
        "topic_lead": dict.fromkeys(["premium-refund", "premium-rating", "cancellation", "non-renewal", "cash-value",
                                     "policy-service", "misrepresentation"], "fixed"),
        "phrases": {"fixed": "ended with a refund, the cash value paid, or the policy put back in force"},
        "segment_title": "Who filed",
        "min_company": 40, "rank_floor": 150, "min_topic": 150, "min_topic_page": 300, "min_topic_company": 25,
        # A second Texas file: the complaints the state confirmed against each company in a year, and the company's
        # policies in force at the end of that year. Only auto and home are used. For health and for life and
        # annuities the state's "policies" mix kinds of coverage, one group policy can cover thousands of people,
        # and in the 2025 file a single company holds most of the policies listed, so a rate per policy would mislead.
        "policies": {
            "title": "Texas Department of Insurance: Complaint indexes and policy counts for insurance companies",
            "url": "https://data.texas.gov/dataset/Complaint-indexes-and-policy-counts-for-insurance-/pa9u-9s9w",
            "csv_url": "https://data.texas.gov/resource/pa9u-9s9w.csv?$limit=5000000",
            "lines": OrderedDict([("auto", "Automobile"), ("home", "Homeowners")]),     # our line -> the file's label
            "min_policies": 25000,      # smallest book of policies we print a rate for
            "left_out": "Texas publishes the same counts for health insurance and for life insurance and annuities. This site "
                        "does not use them. In those lines one group policy can cover thousands of people, and the count "
                        "mixes very different kinds of coverage, so policies do not measure a company's size the way they "
                        "do for auto and home insurance.",
        },
        "definitions": [
            ("Claim settled", "Texas closed the complaint with the label Claim Settled."),
            ("More money paid or due", "Texas closed the complaint with the label Additional Monies Received or Additional Payment "
             "Expected. Other sites may count only money already received, so their figure can be lower."),
            ("Settled or more money paid or due", "Either of the two measures above. A complaint with both is counted once."),
            ("Refund or policy restored", "Texas closed the complaint with one of these labels: Premium Refunded, Cash Surrender Paid, "
             "Policy Issued/Restored, Cancellation Withdrawn, Non-Renewal Rescinded or Rate Problem Resolved."),
            ("Confirmed by the state", "Texas marked the complaint confirmed, meaning the regulator found that the company broke a law, a rule or a policy term, or was otherwise in error."),
        ],
        "method_note": "For health insurance, health maintenance organizations and exclusive provider plans are counted "
                       "along with insurance companies. Complaints against agents, adjusters and self-funded employer plans are not counted.",
        "line_notes": {
            "health": "Doctors, hospitals and their billing services file many of these complaints, usually over what a plan paid them. "
                      "The table of who filed shows them apart from policyholders. Complaints against self-funded employer plans "
                      "are not counted, because the state does not regulate those plans.",
            "life": "This ledger covers life insurance and annuities together.",
        },
        # What the department's own pages say happens to a complaint, in our words. Every page listed was read for
        # this site in December 2026. Each step names the page it comes from. Nothing here is quoted at length.
        "process": {
            "read": "December 2026",
            "pages": OrderedDict([
                ("help", ("Five ways the department can help", "https://www.tdi.texas.gov/tips/ways-we-can-help.html")),
                ("auto", ("Auto insurance complaints", "https://www.tdi.texas.gov/consumer/auto-insurance-complaint.html")),
                ("home", ("Homeowners and renters insurance complaints",
                          "https://www.tdi.texas.gov/consumer/homeowners-renters-insurance-complaint.html")),
                ("health", ("Filing a health insurance complaint", "https://www.tdi.texas.gov/consumer/file-health-cmplnt.html")),
                ("life", ("Life insurance and annuity complaints",
                          "https://www.tdi.texas.gov/consumer/annuity-life-insurance-complaint.html")),
            ]),
            "summary": "The department sends your complaint to the company, reviews the company's response and tells you "
                       "what it means for your complaint.",
            "steps": [
                ("Take the problem to the company or your agent first. The department says many problems are fixed that way.", "auto"),
                ("File through the department's online complaint system. You can add papers such as letters and photos.", "auto"),
                ("For a health plan, check first that Texas regulates it. The department says to look for TDI or DOI on "
                 "your insurance card. It also asks you to sign a form that lets it share your details with the company.", "health"),
                ("The department contacts the company and asks it to respond to your complaint.", "help"),
                ("For auto and home complaints, the company has 15 days to respond and can ask for 10 more.", "auto"),
                ("The department reviews the response and tells you what it means for your complaint. If it needs more "
                 "from you, it asks.", "auto"),
                ("If you are still not satisfied, the department's page links to information on finding legal help.", "home"),
            ],
            "limits": [
                ("It cannot make a company pay a claim unless not paying breaks a law or the policy.", "auto"),
                ("It does not decide who was at fault in a crash. It says it probably cannot help when another driver's "
                 "insurer will not accept fault.", "auto"),
                ("It does not settle disagreements about the facts, such as whether a storm or normal wear caused damage.", "home"),
                ("For health plans, it does not decide whether care was medically necessary. It does not regulate most "
                 "health plans or Medicare.", "health"),
                ("For life insurance and annuities, it cannot make a company give back charges that the policy sets out.", "life"),
            ],
            # The pages read give no expected time for a whole complaint. This is the time limit they do state.
            "time": ("One part of the wait has a stated limit: the department says auto and home insurers have 15 days "
                     "to respond to it and can ask for 10 more.", "auto"),
        },
        # The claim deadline check, a page that counts the days Texas law gives an insurer on a first-party claim.
        # The numbers and the section behind each one are in odds/deadlines.py. Every page listed here was read for
        # this site in December 2026: reread them before changing a number or a sentence on that page.
        "deadlines": {
            "slug": "claim-deadline-check",
            "read": "December 2026",
            "lines": ["auto", "home"],      # the delay problem pages of these lines link to the tool
            "law": OrderedDict([
                ("542", ("Texas Insurance Code, chapter 542, subchapter B", "https://tcss.legis.texas.gov/resources/IN/htm/IN.542.htm")),
                ("542A", ("Texas Insurance Code, chapter 542A", "https://tcss.legis.texas.gov/resources/IN/htm/IN.542A.htm")),
                ("311", ("Texas Government Code, chapter 311", "https://tcss.legis.texas.gov/resources/GV/htm/GV.311.htm")),
                ("662", ("Texas Government Code, chapter 662", "https://tcss.legis.texas.gov/resources/GV/htm/GV.662.htm")),
                ("304", ("Texas Finance Code, chapter 304", "https://tcss.legis.texas.gov/resources/FI/htm/FI.304.htm")),
            ]),
            "department": OrderedDict([
                ("paid", ("Steps to getting your home or car insurance claim paid",
                          "https://www.tdi.texas.gov/tips/getting-your-insurance-claim-paid.html")),
                ("deadlines", ("Insurance companies must meet deadlines to respond to Texas claims",
                               "https://www.tdi.texas.gov/blog/insurance-claim-deadlines.html")),
                ("beryl", ("Bulletin B-0014-24, on Hurricane Beryl claims", "https://tdi.texas.gov/bulletins/2024/B-0014-24.html")),
            ]),
        },
        # The page on complaints against another driver's insurer. Texas records who filed each complaint, so the page
        # counts the ones filed by third parties. Every sentence under "different" and "options" is a plain-words summary
        # of the department page named beside it, as read in December 2026: reread that page before changing a sentence.
        "third_party": {
            "slug": "complaint-against-other-drivers-insurance",
            "read": "December 2026",
            "line": "auto",
            "segment": "Third parties, claiming against someone else's insurer",
            "own": "Policyholders",
            "pages": OrderedDict([
                ("other", ("Accident not your fault? Here's how to deal with the other driver's insurance",
                           "https://www.tdi.texas.gov/tips/how-to-deal-with-the-other-drivers-insurance.html")),
                ("auto", ("Auto insurance complaints", "https://www.tdi.texas.gov/consumer/auto-insurance-complaint.html")),
                ("paid", ("Steps to getting your home or car insurance claim paid",
                          "https://www.tdi.texas.gov/tips/getting-your-insurance-claim-paid.html")),
            ]),
            "different": [
                ("You have no contract with the other driver's insurer. The department says that leaves you fewer options "
                 "than you have with your own company.", "other"),
                ("The state's deadlines for answering, deciding and paying a claim do not apply when another driver's "
                 "insurance is paying. The department says the company must still try to settle the claim quickly and fairly.",
                 "paid"),
                ("The department does not decide who was at fault. It says it probably cannot help when the other driver's "
                 "insurer will not accept fault.", "auto"),
                ("It cannot make a company pay a claim unless not paying breaks a law or the policy.", "auto"),
            ],
            "options": [
                ("If the other insurer denies payment, ask it for the reason in detail and in writing.", "other"),
                ("You can claim on your own policy. Collision coverage pays for repairs to your car. Uninsured and "
                 "underinsured motorist coverage applies when the driver at fault had no insurance or too little, or drove "
                 "away.", "other"),
                ("Your own insurer then tries to get its money back from the other driver's insurer. If it does, you may get "
                 "your deductible back.", "other"),
                ("A company named in a complaint must write back and explain why it denied the claim or how it worked out "
                 "the payment.", "other"),
                ("If your damage or medical bills are still not paid after that, the department says the next step is "
                 "legal help.", "other"),
            ],
        },
        # Names people know. Legal name as the state lists it -> (the name its policies are sold under, the page that says so).
        # Each page is on the website of the insurer or of its group, and was read in December 2026. Only companies whose
        # policies are sold under one such name. County mutuals and other carriers that write policies for several
        # unrelated programs are left out on purpose.
        "brands": OrderedDict([
            ("Health Care Service Corporation, a Mutual Legal Reserve Company",
             ("Blue Cross and Blue Shield of Texas", "https://www.bcbstx.com/")),
            ("Celtic Insurance Company", ("Ambetter from Superior HealthPlan", "https://www.ambetterhealth.com/en/tx/")),
            ("Garrison Property and Casualty Insurance Company", ("USAA", "https://www.usaa.com/")),
            ("Scott and White Health Plan", ("Baylor Scott & White Health Plan", "https://www.bswhealthplan.com/legal/terms")),
            ("Metropolitan Life Insurance Company", ("MetLife", "https://www.metlife.com/")),
            ("American General Life Insurance Company",
             ("Corebridge Financial", "https://investors.corebridgefinancial.com/news/news-details/2025/Corebridge-Financial-"
                                      "Announces-Availability-of-Life-Insurance-Products-Through-Allstate-Financial-Services/default.aspx")),
            ("Auto Club Indemnity Company", ("AAA Texas", "https://ace.aaa.com/insurance/auto-insurance/cmp/sem/tx.html")),
            ("Mid-Century Insurance Company of Texas", ("Farmers Insurance", "https://www.farmers.com/companies/state/")),
            ("MGA Insurance Company, Inc.", ("GAINSCO", "https://www.gainsco.com/")),
            ("Freedom Life Insurance Company of America", ("USHEALTH Group", "https://www.ushealthgroup.com/")),
            ("Government Employees Insurance Company", ("GEICO", "https://www.geico.com/about/corporate/")),
            ("Golden Rule Insurance Company", ("UnitedHealthcare", "https://www.uhone.com/")),
            ("Life Insurance Company of North America",
             ("New York Life Group Benefit Solutions", "https://www.newyorklife.com/group-benefit-solutions")),
            ("CMFG Life Insurance Company", ("TruStage", "https://www.trustage.com/")),
            ("American Family Life Assurance Company of Columbus", ("Aflac", "https://www.aflac.com/")),
        ]),
    }),
    ("ct", {
        "code": "ct", "name": "Connecticut", "slug": "connecticut",
        "regulator": "Connecticut Insurance Department",
        "source_title": "Connecticut Insurance Department: Insurance company complaints, resolutions, status and recoveries",
        "source_url": "https://data.ct.gov/d/t64r-mt64",
        "csv_url": "https://data.ct.gov/resource/t64r-mt64.csv?$where=closed%3E%27{since}%27&$limit=5000000",
        "file_url": "https://portal.ct.gov/cid",
        "file_label": "the Connecticut Insurance Department",
        "file_extra": " You can also email its Consumer Affairs Division at insurance@ct.gov or call 800-203-3447.",
        "primary": "money",
        "metrics": OrderedDict([("money", "Money recovered"), ("justified", "Found justified"),
                                ("overturned", "Company overturned, share of all complaints")]),
        "short": {"money": "Money recovered", "justified": "Justified", "overturned": "Overturned, of all complaints"},
        "primary_phrase": "ended with money recovered for the person who complained",
        "title_phrase": "recovered money",
        "segment_title": "Type of coverage",
        "min_company": 30, "min_topic": 60, "min_topic_page": 100, "min_topic_company": 10,
        "definitions": [
            ("Money recovered", "Connecticut recorded a dollar amount recovered for the person who complained."),
            ("Typical recovery", "The median of the dollar amounts recovered: the middle value when the recoveries are put in "
             "order from smallest to largest. Half of the recoveries were at least this much. A table gives it only for a "
             "group with at least five recoveries."),
            ("Found justified", "Connecticut closed the complaint with the conclusion Justified."),
            ("Company overturned, share of all complaints", "Connecticut closed the complaint with the disposition Company Position "
             "Overturned. This share is out of every complaint in the group, whatever its disposition. It is the figure in the "
             "bars, the tables and the files to download."),
            ("Company overturned, share of complaints upheld or overturned", "The same complaints, as a share of only those "
             "Connecticut closed with the disposition Company Position Substantiated (upheld) or Company Position Overturned. "
             "Complaints closed with neither label are left out, so this share is never the lower of the two. Sentences that "
             "give it always give the other share beside it."),
        ],
        "line_notes": {
            "health": "Some of these files are requests for an outside review of a denial, which Connecticut records with its complaints. "
                      "Files about self-funded employer plans are shown as their own group. Connecticut's file also holds a few thousand "
                      "closed records with no type of insurance and no outcome filled in, most of them naming health insurers. Those are left out.",
        },
        # What the department's own page says happens to a complaint, in our words. Read for this site in December 2026.
        # Its "File a complaint" page was read too and gives no steps after filing, so nothing here comes from it.
        "process": {
            "read": "December 2026",
            "pages": OrderedDict([
                ("process", ("The complaint process", "https://portal.ct.gov/cid/consumer-resource-library/the-complaint-process")),
            ]),
            "summary": "The department checks that the policy comes under Connecticut's authority, sends your complaint to "
                       "the company, reviews the response and sends you a written report.",
            "steps": [
                ("Send the complaint in writing: on the online form, by email, or on a paper form by mail or fax.", "process"),
                ("If you do not use the form, give your name and contact details, the company's name, the type of insurance, "
                 "your policy or ID number and a short account of the problem.", "process"),
                ("The complaint goes to an examiner. On the next business day the department sends a letter saying it has "
                 "the complaint.", "process"),
                ("The department checks whether the policy or plan comes under Connecticut's authority. If it does not, "
                 "the department points you to the agency that handles it.", "process"),
                ("If it does, the department sends the complaint to the insurance company. The company has two weeks to "
                 "respond and can ask for more time.", "process"),
                ("The department reviews the response. Where needed, it tells the company whether it broke the terms of "
                 "the policy or the law.", "process"),
                ("You get a written report of what the department found.", "process"),
            ],
            "limits": [
                ("It cannot make a company approve or pay for something the policy does not cover, or act where no rule "
                 "was broken.", "process"),
            ],
            "time": ("The department says the time a complaint takes depends on how complex it is, and that the company "
                     "has two weeks to respond and can ask for more.", "process"),
        },
        # Names people know. Legal name as the state lists it -> (the name its policies are sold under, the page that says so).
        # Each page is on the website of the insurer or of its group, and was read in December 2026. Only companies whose
        # policies are sold under one such name.
        "brands": OrderedDict([
            ("Anthem Health Plans, Inc", ("Anthem Blue Cross and Blue Shield", "https://www.anthem.com/")),
            ("The Standard Fire Insurance Company", ("Travelers", "https://www.travelers.com/about-travelers/subsidiaries")),
            ("American Strategic Insurance Corp.", ("Progressive Home", "https://www.progressive.com/locations/st-petersburg-fl/")),
            ("Trumbull Insurance Company", ("The Hartford", "https://www.thehartford.com/legal-notice")),
            ("Nutmeg Insurance Company", ("The Hartford", "https://www.thehartford.com/legal-notice")),
            ("CSAA General Insurance Company", ("AAA", "https://csaa-insurance.aaa.com/")),
            ("CSAA Affinity Insurance Company", ("AAA", "https://csaa-insurance.aaa.com/")),
            ("LM General Insurance Company", ("Liberty Mutual", "https://www.libertymutual.com/underwriting-companies")),
            ("Garrison Property and Casualty Insurance Company", ("USAA", "https://www.usaa.com/")),
            ("Metropolitan Life Insurance Company", ("MetLife", "https://www.metlife.com/")),
            ("Government Employees Insurance Company", ("GEICO", "https://www.geico.com/about/corporate/")),
            ("Economy Preferred Insurance Company", ("Farmers Insurance", "https://www.farmers.com/companies/state/")),
            ("Truck Insurance Exchange", ("Farmers Insurance", "https://www.farmers.com/companies/state/")),
        ]),
    }),
])
