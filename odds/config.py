"""Site-wide settings, labels and the mapping from each state's vocabulary to ours."""
import os
from collections import OrderedDict

SITE_NAME = "ComplaintOdds"
SITE_URL = os.environ.get("SITE_URL", "https://complaintodds.com").rstrip("/")
WINDOW_MONTHS = 48          # rolling window of closed complaints
CELL_MIN = 20               # smallest group we print a percentage for

LINES = OrderedDict([
    ("auto", {"name": "Auto insurance", "slug": "auto-insurance", "adj": "auto"}),
    ("home", {"name": "Home insurance", "slug": "home-insurance", "adj": "home"}),
])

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
])
TOPIC_LABEL_BY_LINE = {("home", "loss-of-use"): "Living expenses and loss of use"}

TX_REASONS = {
    "Unsatisfactory Settle/Offer": "lowball-offer",
    "Delays (Claims Handling)": "claim-delay",
    "Denial Of Claim": "claim-denied",
    "Cust Service Claim Handling": "claim-handling",
    "Liability Dispute": "fault-dispute",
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
}
TX_LINES = {"Automobile": "auto", "Homeowners": "home"}
TX_INSURER_ROLES = ("Ins Co", "U.S. Domiciled Insurer", "TWIA", "Texas Fair Insurance Plan")
TX_ROLES = OrderedDict([
    ("Insured", "Policyholders"),
    ("Third Party", "Third parties, claiming against someone else's insurer"),
    ("Attorney", "Attorneys"),
    ("Adjuster", "Public adjusters"),
    ("Lienholder", "Lienholders"),
    ("Relative", "Relatives of the policyholder"),
])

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
}
CT_LINES = {"Individual Private Passenger": "auto", "Homeowners": "home"}
CT_SEGMENTS = OrderedDict([
    ("Liability", "Liability, a claim against another driver's policy"),
    ("Collision", "Collision"),
    ("Comprehensive", "Comprehensive"),
])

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
            ("either", "Settled or more money"), ("settled", "Claim settled"),
            ("more", "More money"), ("confirmed", "Confirmed by the state"),
        ]),
        "short": {"either": "Settled or more money", "settled": "Settled", "more": "More money", "confirmed": "Confirmed"},
        "primary_phrase": "ended with the claim settled, more money, or both",
        "segment_title": "Who filed",
        "min_company": 75, "min_topic": 150, "min_topic_page": 300, "min_topic_company": 25,
        "definitions": [
            ("Claim settled", "Texas closed the complaint with the label Claim Settled."),
            ("More money", "Texas closed the complaint with the label Additional Monies Received or Additional Payment Expected."),
            ("Settled or more money", "Either of the two labels above. A complaint with both is counted once."),
            ("Confirmed by the state", "Texas marked the complaint confirmed, meaning the regulator found that the company broke a law, a rule or a policy term, or was otherwise in error."),
        ],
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
        "metrics": OrderedDict([("money", "Money recovered"), ("justified", "Found justified")]),
        "short": {"money": "Money recovered", "justified": "Justified"},
        "primary_phrase": "ended with money recovered for the person who complained",
        "segment_title": "Type of coverage",
        "min_company": 30, "min_topic": 60, "min_topic_page": 100, "min_topic_company": 10,
        "definitions": [
            ("Money recovered", "Connecticut recorded a dollar amount recovered for the person who complained."),
            ("Found justified", "Connecticut closed the complaint with the conclusion Justified."),
        ],
    }),
])
