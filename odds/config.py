"""Site-wide settings, labels and the mapping from each state's vocabulary to ours."""
import os
from collections import OrderedDict

SITE_NAME = "ComplaintOdds"
SITE_URL = os.environ.get("SITE_URL", "https://complaintodds.com").rstrip("/")
CONTACT_EMAIL = "complaintodds@proton.me"     # printed for corrections and press
WHO_RUNS = "Run by Kevin John, built with an AI coding assistant."      # the About page only; no other page names a person
# Every correction made to a figure or to a statement about a state's records or rules, newest first, as
# (the day it was corrected, what was wrong and what it says now). The weekly recount is not a correction.
# CORRECTIONS_SINCE is the day this list was started. The corrections page prints both.
CORRECTIONS = []
CORRECTIONS_SINCE = "December 30, 2026"
SITE_SINCE = "December 28, 2026"
TERMS_DATE = "December 30, 2026"            # the day the terms of use last changed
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
SMALL_SAMPLE = 50           # a group below this is marked "small sample": each complaint moves its share by two points or more
TITLE_MAX = 70              # longest page title we aim for; a very long company name can still push past it
COMPANY_TITLE_MAX = 80      # a company page's title always says "complaints" after the name, so it may run this long

LINES = OrderedDict([
    ("auto", {"name": "Auto insurance", "slug": "auto-insurance", "adj": "auto", "es": "auto"}),
    ("home", {"name": "Home insurance", "slug": "home-insurance", "adj": "home", "es": "vivienda"}),
    ("health", {"name": "Health insurance", "slug": "health-insurance", "adj": "health", "es": "salud",
                "find": "Find your claim number and the plan's full name. Both are on the explanation of benefits or the denial letter."}),
    ("life", {"name": "Life insurance and annuities", "slug": "life-insurance", "adj": "life", "es": "vida",
              "find": "Find your policy or claim number and the company's full name. Both are on the policy and on the company's letters."}),
])
FIND_DEFAULT = "Find your claim number and the company's full name. Both are on the adjuster's letter, or on the first page of your policy, which lists what is covered (the declarations page)."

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


# ---- Insurers that sell under one name through several companies ----
# A state files each complaint under the company that wrote the policy, so one well-known insurer is spread over
# several pages. Each family below gets one page per state that adds its companies up, when at least two of them
# have a page there.
#   name     what people call the insurer
#   listed   one sentence saying what the insurer's own page calls these companies
#   sources  the pages where every member below was read, by name, in December 2026: (address, words for the link)
#   members  the legal names, as the insurer's page gives them. A state's spelling may differ in case, punctuation
#            or "&" for "and". A spelling that differs by more than that is listed as well, with a note.
# Add a company only after reading its name on the insurer's own page. A company that merely shares a word with the
# family is not a member: Utica First is not part of Utica Mutual, and Ranchers and Farmers Mutual is not Farmers.
FAMILIES_READ = "December 2026"
FAMILIES = OrderedDict([
    ("state-farm", {
        "name": "State Farm",
        "listed": "State Farm's privacy notice names each of them among the State Farm family of companies.",
        "sources": [("https://www.statefarm.com/customer-care/privacy-security/privacy", "State Farm's list")],
        "members": ["State Farm Mutual Automobile Insurance Company", "State Farm County Mutual Insurance Company of Texas",
                    "State Farm Lloyds", "State Farm Fire and Casualty Company", "State Farm Life Insurance Company"],
    }),
    ("allstate", {
        "name": "Allstate",
        "listed": "Allstate names each of them among its underwriting companies.",
        "sources": [("https://www.allstate.com/underwriting-companies", "Allstate's list")],
        "members": ["Allstate County Mutual Insurance Company", "Allstate Fire and Casualty Insurance Company",
                    "Allstate Indemnity Company", "Allstate Insurance Company", "Allstate North American Insurance Company",
                    "Allstate Texas Lloyd's", "Allstate Vehicle and Property Insurance Company", "Esurance Insurance Company",
                    "Allstate Property and Casualty Insurance Company", "Allstate Northbrook Indemnity Company"],
    }),
    ("geico", {
        "name": "GEICO",
        "listed": "GEICO names each of them among the companies that market together under the GEICO name.",
        "sources": [("https://www.geico.com/about/corporate/corporate-ownership/", "GEICO's list")],
        "members": ["Government Employees Insurance Company", "GEICO Advantage Insurance Company", "GEICO Casualty Company",
                    "GEICO Choice Insurance Company", "GEICO County Mutual Insurance Company", "GEICO General Insurance Company",
                    "GEICO Indemnity Company", "GEICO Secure Insurance Company", "GEICO Texas County Mutual Insurance Company",
                    "GEICO Marine Insurance Company"],
    }),
    ("usaa", {
        "name": "USAA",
        "listed": "USAA names each of them among the companies that provide its property and casualty insurance.",
        "sources": [("https://www.usaa.com/", "USAA's list")],
        "members": ["United Services Automobile Association", "USAA Casualty Insurance Company",
                    "USAA General Indemnity Company", "Garrison Property and Casualty Insurance Company",
                    "USAA County Mutual Insurance Company"],
    }),
    ("progressive", {
        "name": "Progressive",
        "listed": "Progressive names each of them in its family of companies.",
        "sources": [("https://www.progressive.com/support/legal/privacy-jobs/", "Progressive's list")],
        "members": ["Progressive County Mutual Insurance Company", "Progressive Casualty Insurance Company",
                    "Progressive Direct Insurance Company", "American Strategic Insurance Corp.", "ASI Lloyds",
                    "United Financial Casualty Company", "Progressive Max Insurance Company", "Progressive Specialty Insurance Company",
                    "Progressive Northern Insurance Company", "Progressive Preferred Insurance Company",
                    "Progressive Advanced Insurance Company", "Progressive Select Insurance Company",
                    "Progressive Universal Insurance Company", "Progressive Paloverde Insurance Company",
                    "Progressive Premier Insurance Company of Illinois", "ASI Select Insurance Corp."],
    }),
    ("liberty-mutual", {
        "name": "Liberty Mutual",
        "listed": "Liberty Mutual names each of them among its underwriting companies.",
        "sources": [("https://www.libertymutual.com/underwriting-companies", "Liberty Mutual's list")],
        # Not on that page, so left out: Safeco Insurance Company of Illinois, Safeco Lloyds Insurance Company and Liberty
        # Surplus Insurance Corporation. Liberty National Life and Liberty Bankers Life belong to other groups.
        "members": ["Liberty County Mutual Insurance Company", "Liberty Insurance Corporation", "Liberty Mutual Fire Insurance Company",
                    "Liberty Mutual Insurance Company", "Liberty Mutual Personal Insurance Company", "LM General Insurance Company",
                    "Safeco Insurance Company of Indiana", "American Economy Insurance Company", "General Insurance Company of America",
                    "First National Insurance Company of America", "Liberty Lloyds of Texas Insurance Company", "LM Insurance Corporation",
                    "Safeco Insurance Company of America", "Safeco Insurance Company of Oregon", "The First Liberty Insurance Corporation",
                    "Liberty Personal Insurance Company", "American States Insurance Company",
                    "American States Preferred Insurance Company", "Peerless Insurance Company", "The Ohio Casualty Insurance Company",
                    "Wausau Underwriters Insurance Company"],
    }),
    ("farmers", {
        "name": "Farmers Insurance",
        "listed": "Farmers names each of them among its companies for the state.",
        "sources": [("https://www.farmers.com/companies/state/", "Farmers' list")],
        "members": ["Farmers Texas County Mutual Insurance Company", "Texas Farmers Insurance Company",
                    "Mid-Century Insurance Company of Texas", "Farmers Lloyds Insurance Company of Texas",
                    "Farmers Property and Casualty Insurance Company", "Farmers Casualty Insurance Company",
                    "Farmers Direct Property and Casualty Insurance Company", "Farmers Group Property and Casualty Insurance Company",
                    "Economy Preferred Insurance Company", "Truck Insurance Exchange", "Farmers New World Life Insurance Company",
                    "Foremost County Mutual Insurance Company", "Foremost Lloyds of Texas",
                    "Foremost Insurance Company Grand Rapids, Michigan", "Foremost Property and Casualty Insurance Company",
                    "Foremost Signature Insurance Company", "Economy Fire & Casualty Company", "Economy Premier Assurance Company",
                    "Farmers Insurance Exchange", "Fire Insurance Exchange", "Mid-Century Insurance Company", "Toggle Insurance Company",
                    "Bristol West Insurance Company", "Security National Insurance Company", "21st Century Casualty Company",
                    "21st Century Centennial Insurance Company", "21st Century Insurance Company",
                    "21st Century North America Insurance Company", "21st Century Premier Insurance Company"],
    }),
    ("texas-farm-bureau", {
        "name": "Texas Farm Bureau Insurance",
        "listed": "Texas Farm Bureau Insurance names each of them among its companies.",
        "sources": [("https://www.txfb-ins.com/about-us", "Texas Farm Bureau Insurance's list")],
        "members": ["Texas Farm Bureau Mutual Insurance Company", "Texas Farm Bureau Underwriters",
                    "Texas Farm Bureau Casualty Insurance Company", "Farm Bureau County Mutual Insurance Company of Texas",
                    "Southern Farm Bureau Life Insurance Company"],
    }),
    ("unitedhealthcare", {
        "name": "UnitedHealthcare",
        "listed": "UnitedHealthcare names each of them among the companies that provide or administer its coverage.",
        "sources": [("https://www.uhc.com/legal/legal-entities", "UnitedHealthcare's list"),
                    ("https://www.uhone.com/about-us", "its page on Golden Rule")],
        # The last name is Connecticut's spelling of Oxford Health Insurance, Inc.
        "members": ["UnitedHealthcare Insurance Company", "UnitedHealthcare of Texas, Inc.", "Golden Rule Insurance Company",
                    "Oxford Health Insurance, Inc.", "Oxford Health Plans (CT), Inc.", "Oxford Health Insurance, Incorporated",
                    "UnitedHealthcare Benefits of Texas, Inc.", "United HealthCare Services, Inc."],
    }),
    ("aetna", {
        "name": "Aetna",
        "listed": "Aetna names each of them among the Aetna companies.",
        "sources": [("https://www.aetna.com/legal-notices/privacy.html", "Aetna's list"),
                    ("https://www.aetna.com/content/dam/aetna/pdfs/aetnacom/healthcare-professionals/documents-forms/newyork-affiliates-list.pdf",
                     "its list of affiliates")],
        "members": ["Aetna Life Insurance Company", "Aetna Health Inc.", "Aetna Health and Life Insurance Company",
                    "Aetna Health Insurance Company", "Aetna Better Health Inc.", "Aetna Insurance Company"],
    }),
    ("cigna", {
        "name": "Cigna",
        "listed": "Cigna names each of them among the companies that provide Cigna Healthcare coverage.",
        "sources": [("https://www.cigna.com/legal/compliance/cigna-company-names", "Cigna's list")],
        "members": ["Cigna Health and Life Insurance Company", "Cigna HealthCare of Texas, Inc.",
                    "Cigna Dental Health of Texas, Inc.", "Cigna HealthCare of Connecticut, Inc."],
    }),
    ("humana", {
        "name": "Humana",
        "listed": "Humana names each of them among the Humana companies that offer or insure its plans.",
        "sources": [("https://www.humana.com/vision-insurance/vision-resources/how-to-choose-an-eye-doctor", "Humana's list")],
        "members": ["Humana Insurance Company", "Humana Health Plan of Texas, Inc.", "HumanaDental Insurance Company",
                    "Humana Insurance Company of Kentucky"],
    }),
    ("connecticare", {
        "name": "ConnectiCare",
        "listed": "ConnectiCare names each of them as a company that underwrites its coverage in Connecticut.",
        "sources": [("https://www.connecticare.com/en/-/media/Project/PWS/Microsites/ConnectiCare/PDFs/Members/Ct/2027/CTBrochure2027E.pdf",
                     "ConnectiCare's notice")],
        "members": ["ConnectiCare, Inc.", "ConnectiCare Benefits, Inc.", "ConnectiCare Insurance Company, Inc."],
    }),
    ("travelers", {
        "name": "Travelers",
        "listed": "Travelers names each of them among its wholly owned insurance subsidiaries.",
        "sources": [("https://www.travelers.com/about-travelers/subsidiaries", "Travelers' list")],
        # Travelers Excess and Surplus Lines Company is not on that page, so it is left out.
        "members": ["The Travelers Home and Marine Insurance Company", "Travelers Personal Insurance Company",
                    "The Standard Fire Insurance Company", "The Travelers Indemnity Company", "Travelers Lloyds of Texas Insurance Company",
                    "Travelers Property Casualty Company of America", "The Travelers Casualty Company",
                    "Travelers Personal Security Insurance Company", "Travelers Casualty Insurance Company of America",
                    "The Travelers Indemnity Company of America", "The Travelers Indemnity Company of Connecticut",
                    "Travelers Casualty Company of Connecticut", "The Automobile Insurance Company of Hartford, Connecticut",
                    "Travelers Casualty and Surety Company of America", "Travelers Casualty and Surety Company",
                    "Travelers Constitution State Insurance Company", "Travelers Commercial Insurance Company",
                    "The Charter Oak Fire Insurance Company", "The Phoenix Insurance Company", "Travelers Commercial Casualty Company"],
    }),
    ("the-hartford", {
        "name": "The Hartford",
        "listed": "The Hartford names each of them among its wholly owned insurance subsidiaries.",
        "sources": [("https://www.thehartford.com/legal-notice", "The Hartford's list")],
        # Not The Hartford's, whatever the name: Hartford Steam Boiler, and The Automobile Insurance Company of Hartford,
        # Connecticut, which Travelers lists as its own.
        "members": ["Trumbull Insurance Company", "Nutmeg Insurance Company", "Hartford Insurance Company of the Southeast",
                    "Hartford Life and Accident Insurance Company", "Twin City Fire Insurance Company", "Sentinel Insurance Company, Ltd.",
                    "Hartford Fire Insurance Company", "Hartford Accident and Indemnity Company", "Hartford Casualty Insurance Company",
                    "Hartford Insurance Company of the Midwest", "Property and Casualty Insurance Company of Hartford",
                    "Hartford Underwriters Insurance Company", "Hartford Insurance Company of Illinois",
                    "Hartford Lloyd's Insurance Company", "Pacific Insurance Company, Limited"],
    }),
    ("aaa-texas", {
        "name": "AAA Texas",
        "listed": "AAA says these two companies provide AAA insurance for Texas residents.",
        "sources": [("https://ace.aaa.com/insurance/auto-insurance/cmp/sem/tx.html", "AAA's notice")],
        "members": ["Auto Club County Mutual Insurance Company", "Auto Club Indemnity Company"],
    }),
    ("aaa", {
        "name": "AAA",
        "listed": "The CSAA Insurance Group, which sells AAA insurance, names each of them among the companies that provide it.",
        "sources": [("https://csaa-insurance.aaa.com/", "CSAA's notice")],
        "members": ["CSAA Affinity Insurance Company", "CSAA General Insurance Company", "CSAA Fire & Casualty Insurance Company",
                    "CSAA Insurance Exchange"],
    }),
    ("mercury", {
        "name": "Mercury Insurance",
        "listed": ("Mercury General's annual report names each of them among its insurance companies. It also says American Mercury "
                   "Lloyds Insurance Company took the name Mercury Insurance Company of Texas in August 2025."),
        "sources": [("https://www.mercuryinsurance.com/assets/pdf/Mercury-General-Corp-Annual-Report-2025.pdf", "Mercury's annual report")],
        "members": ["Mercury County Mutual Insurance Company", "American Mercury Insurance Company",
                    "American Mercury Lloyds Insurance Company", "Mercury Insurance Company of Texas"],
    }),
    ("germania", {
        "name": "Germania Insurance",
        "listed": "Germania names each of them among the Germania companies.",
        "sources": [("https://www.germaniainsurance.com/about", "Germania's page")],
        "members": ["Germania Farm Mutual Insurance Association", "Germania Select Insurance Company", "Germania Insurance Company",
                    "Germania Fire & Casualty Company"],
    }),
])

# The Texas Department of Insurance's online complaint system, at the address the department's own pages link to.
TDI_PORTAL = "https://gov.sircon.com/portalAccess.do?service=consumerPortal&authorization=_pEncaB8R3frwSnM="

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
        "phrases": {"fixed": "ended with a refund, the cash value paid, or the policy restored"},
        "segment_title": "Who filed",
        # "Complaints like yours" on an insurer's page asks two things: what happened, and this. Each group of the
        # who-filed table is offered as the reader would say it, with the complaint writer's word for who is filing
        # ("" where the writer has none). A group missing here is offered under its own name.
        "like": {
            "question": "You are",
            "any": "Anyone who filed",
            "by": "who filed",
            "options": {
                "Policyholders": ("The company's policyholder", "own"),
                "Third parties, claiming against someone else's insurer": ("Not its customer. My claim is against someone it insures", "third"),
                "Relatives of the policyholder": ("A relative of the policyholder", "family"),
                "Attorneys": ("An attorney for the person with the claim", ""),
                "Public adjusters": ("A public adjuster", ""),
                "Lienholders": ("A lienholder, such as the lender on a car", ""),
                "Doctors, hospitals and other providers": ("A doctor's office, hospital or other provider", ""),
                "Billing services, filing for providers": ("A billing service, filing for a provider", ""),
                "Beneficiaries": ("A beneficiary", ""),
            },
            # the two parts of the leading measure, given beside it so the reader sees what the one figure adds up
            "parts": ("more", "settled"),
            "parts_note": "Claim settled is the state's label. Its file does not say what the label covers.",
        },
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
        "plain": [
            ("Settled or more money paid or due", "Either of the next two. This is the figure these pages lead with."),
            ("Claim settled", "The state closed the complaint with its label Claim Settled. Its file does not say what the "
             "label covers, such as how much was paid."),
            ("More money paid or due", "After the complaint the company paid more, or the state expected it to."),
            ("Refund or policy restored", "The complaint ended with a premium refund, a policy's cash value paid out, a rate "
             "problem fixed, or a cancelled or dropped policy put back."),
            ("Confirmed by the state", "The state found that the company broke a law, a rule or the policy, or made an error. "
             "The pages also say this as: the state found the company in the wrong."),
        ],
        "definitions": [
            ("Claim settled", "Texas closed the complaint with the label Claim Settled. The state's file describes that "
             "column only as a brief description of how the complaint was resolved, and does not define the label. It does not "
             "show how much was paid or whether the person who complained was satisfied."),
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
            "life": "This page covers life insurance and annuities together.",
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
                # The sign-in page of the department's complaint system, opened in a browser on December 28, 2026. The
                # department's pages link to this address, which sends the reader on to the sign-in page.
                ("portal", ("The department's online complaint system, sign-in page", TDI_PORTAL)),
            ]),
            "summary": "The department sends your complaint to the company, reviews the company's response and tells you "
                       "what it means for your complaint.",
            "steps": [
                ("Take the problem to the company or your agent first. The department says many problems are fixed that way.", "auto"),
                ("File through the department's online complaint system. You can add papers such as letters and photos.", "auto"),
                ("To use that system you create an account with an email address and a password. A menu at the top of "
                 "its page shows it in Spanish.", "portal"),
                ("For a health plan, check first that Texas regulates it. The department says to look for TDI or DOI on "
                 "your insurance card. It also asks you to sign a form that lets it share your details with the company.", "health"),
                ("The department contacts the company and asks it to respond to your complaint.", "help"),
                ("For auto and home complaints, the company has 15 days to respond and can ask for 10 more.", "auto"),
                ("The department reviews the response and tells you what it means for your complaint. If it needs more "
                 "from you, it asks.", "auto"),
                ("The complaint system says you will get a response or a status on your complaint within 90 days, and that "
                 "all communication goes through that system.", "portal"),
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
            # The department's pages give no expected time for a whole complaint. The sign-in page of its complaint
            # system says when to expect a response or a status, and its pages state one time limit.
            "time_whole": ("The department's online complaint system says that after you file you will get a response or "
                           "a status on your complaint within 90 days.", "portal"),
            "time": ("One part of the wait has a stated limit: the department says auto and home insurers have 15 days "
                     "to respond to it and can ask for 10 more.", "auto"),
        },
        # The guide in Spanish: our own words, not a translation of the department's. The department's Spanish pages
        # listed here were read for this site on December 28, 2026. So was the sign-in page of its complaint system,
        # in a browser: the language menu, the boxes for an account and the sentence about 90 days are all on it.
        # In a sentence, [words](key) becomes a link to the page with that key.
        "es": {
            "slug": "queja-de-seguros",
            "regulator": "Departamento de Seguros de Texas",
            "short": "TDI",
            "read": "diciembre de 2026",
            "primary_phrase": "terminaron con la reclamación resuelta, con más dinero pagado o por pagar, o con las dos cosas",
            "primary_word": ("Settled or more money paid or due", "reclamación resuelta, o más dinero pagado o por pagar. "
                             "Es la cifra principal de este sitio para Texas."),
            "summary": "El departamento envía su queja a la compañía, revisa la respuesta y le dice qué significa para su queja.",
            "pages": OrderedDict([
                ("ayuda", ("Obtenga ayuda con una queja de seguros", "https://www.tdi.texas.gov/CONSUMER/get-help-with-an-insurance-complaint-sp.html")),
                ("auto", ("Quejas de seguro de automóvil", "https://tdi.texas.gov/CONSUMER/auto-insurance-complaint-sp.html")),
                ("home", ("Quejas de seguro de vivienda y de inquilinos",
                          "https://tdi.texas.gov/CONSUMER/homeowners-renters-insurance-complaint-sp.html")),
                ("health", ("Quejas de seguro de salud", "https://www.tdi.texas.gov/consumer/file-health-cmplntsp.html")),
                ("life", ("Quejas de seguro de vida y de anualidades",
                          "https://tdi.texas.gov/CONSUMER/annuity-life-insurance-complaint-sp.html")),
                ("proceso", ("Cómo ayuda el departamento con una queja", "https://tdi.texas.gov/tips/spanish/wayswecanhelp-sp.html")),
                ("legal", ("Cómo encontrar ayuda legal", "https://tdi.texas.gov/CONSUMER/legal-help-sp.html")),
                ("portal", ("El sistema de quejas en línea", TDI_PORTAL)),
            ]),
            "before": [
                "Hable primero con la compañía o con su agente. El departamento dice que muchos problemas se resuelven así.",
            ],
            "file": [
                "Use el [sistema de quejas en línea](portal) del departamento. Puede adjuntar documentos, como cartas y fotos.",
                "El sistema está en inglés. Arriba a la derecha tiene un menú que dice «Select Language»: elija «Spanish» "
                "para verlo en español. La traducción es automática, de Google.",
                "Para usarlo hay que crear una cuenta con un correo electrónico y una contraseña. El enlace dice «Create Account».",
                "Si su queja es sobre un plan de salud, confirme primero que Texas lo regula: el departamento dice que busque "
                "«TDI» o «DOI» en su tarjeta del seguro. También le pide firmar un formulario que le permite compartir sus "
                "datos con la compañía. Lo explica [esta página en español](health).",
                "¿Preguntas? Llame a la Línea de Ayuda del departamento, 800-252-3439, de lunes a viernes, de 8 a.m. a 5 p.m., "
                "hora del centro.",
            ],
            "steps": [
                "El departamento envía su queja a la compañía o al agente y le pide una respuesta.",
                "En las quejas de auto y de vivienda, la compañía tiene 15 días para responder y puede pedir 10 más.",
                "El departamento revisa la respuesta y le dice qué significa para su queja. Si necesita algo más de usted, se lo pide.",
                "El sistema de quejas dice que usted recibirá una respuesta o un aviso sobre el estado de su queja en un plazo "
                "de 90 días, y que toda la comunicación se hace por ese sistema.",
                "Si todavía no está conforme y quiere demandar a la aseguradora, el departamento tiene una "
                "[página en español con recursos para encontrar ayuda legal](legal).",
            ],
            "limits": [
                "No puede obligar a una compañía a pagar una reclamación, a menos que no pagarla viole una ley o la póliza.",
                "No decide quién tuvo la culpa en un choque. Dice que probablemente no podrá ayudar cuando la aseguradora del "
                "otro conductor no acepta la responsabilidad.",
                "No resuelve desacuerdos sobre los hechos, por ejemplo si el daño lo causó una tormenta o el desgaste normal.",
                "En los planes de salud, no decide si un tratamiento era médicamente necesario. No regula la mayoría de los "
                "planes de salud ni Medicare.",
                "En los seguros de vida y las anualidades, no puede hacer que una compañía devuelva cargos que están en la póliza.",
            ],
            "more_title": "Páginas del departamento en español",
            "more": ["ayuda", "auto", "home", "health", "life", "proceso", "legal"],
            "note": "Los pasos y los límites resumen, en palabras sencillas, lo que dicen las páginas del departamento, en "
                    "español y en inglés, y la página de entrada de su sistema de quejas, tal como estaban en diciembre de 2026.",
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
            # The same page says this county mutual provides AAA auto insurance for Texas residents, and nothing else.
            ("Auto Club County Mutual Insurance Company", ("AAA Texas", "https://ace.aaa.com/insurance/auto-insurance/cmp/sem/tx.html")),
            ("United Services Automobile Association", ("USAA", "https://www.usaa.com/")),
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
        "like": {
            "question": "The claim is under",
            "any": "Any coverage",
            "by": "the coverage",
            "options": {
                "Liability, a claim against another driver's policy": ("Another driver's liability coverage", "third"),
                "Collision": ("My own collision coverage", "own"),
                "Comprehensive": ("My own comprehensive coverage", "own"),
            },
            "parts": (), "parts_note": "",
        },
        "min_company": 30, "min_topic": 60, "min_topic_page": 100, "min_topic_company": 10,
        "plain": [
            ("Money recovered", "The state recorded a dollar amount that came back to the person who complained."),
            ("Typical recovery", "The middle amount. Half of the recoveries were at least this much."),
            ("Found justified", "The state closed the complaint with its conclusion Justified."),
            ("Overturned", "The state recorded that it overturned the company's position. The bars and tables give this as a "
             "share of all complaints."),
        ],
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
        # The guide in Spanish: our own words. The department's page on the complaint process was read again for this
        # site on December 28, 2026, in a browser, with its language button open: Spanish is one of the languages it
        # lists. The Spanish page the department used to have was gone that day, so nothing here comes from it.
        "es": {
            "slug": "queja-de-seguros",
            "regulator": "Departamento de Seguros de Connecticut",
            "short": "CID",
            "read": "diciembre de 2026",
            "primary_phrase": "terminaron con dinero recuperado para la persona que se quejó",
            "primary_word": ("Money recovered", "dinero recuperado para la persona que se quejó. Es la cifra principal de "
                             "este sitio para Connecticut."),
            "summary": "El departamento comprueba que la póliza esté bajo la autoridad de Connecticut, manda su queja a la "
                       "compañía, revisa la respuesta y le envía un informe por escrito.",
            "pages": OrderedDict([
                ("process", ("El proceso de quejas, explicado por el departamento",
                             "https://portal.ct.gov/cid/consumer-resource-library/the-complaint-process")),
            ]),
            "before": [],
            "file": [
                "Envíe la queja por escrito: en el formulario en línea, por correo electrónico a insurance@ct.gov, o en un "
                "formulario en papel que se manda por correo o por fax. Los formularios están en "
                "[esta página del departamento](process).",
                "Si no usa el formulario, escriba su nombre y sus datos de contacto, el nombre de la compañía, el tipo de "
                "seguro, su número de póliza o de identificación y un resumen corto del problema.",
                "Las páginas del departamento están en inglés. Arriba tienen un botón con un globo («Select a language»): "
                "elija «Spanish» para verlas en español.",
                "¿Preguntas sobre el proceso? El departamento dice que llame al 860-297-3900. También tiene una línea "
                "gratuita, 800-203-3447.",
            ],
            "steps": [
                "La queja se asigna a un examinador. Al siguiente día hábil, el departamento le manda una carta para avisarle "
                "que la tiene. Prefiere escribirle por correo electrónico.",
                "El departamento comprueba si la póliza o el plan está bajo la autoridad de Connecticut. Si no lo está, le "
                "indica qué agencia se encarga.",
                "Si lo está, manda la queja a la compañía de seguros. La compañía tiene dos semanas para responder y puede "
                "pedir más tiempo.",
                "El departamento revisa la respuesta. Si hace falta, le dice a la compañía si incumplió la póliza o la ley.",
                "Usted recibe un informe por escrito de lo que el departamento encontró.",
                "El departamento dice que el tiempo que toma una queja depende de lo complicada que sea.",
            ],
            "limits": [
                "No puede hacer que una compañía apruebe o pague algo que la póliza no cubre, ni actuar cuando no se "
                "incumplió ninguna regla.",
            ],
            "more_title": "La página del departamento",
            "more": ["process"],
            "note": "Los pasos y los límites resumen, en palabras sencillas, lo que dice la página del departamento sobre el "
                    "proceso de quejas, tal como estaba en diciembre de 2026. Esa página está en inglés.",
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
            ("United Services Automobile Association", ("USAA", "https://www.usaa.com/")),
            ("Metropolitan Life Insurance Company", ("MetLife", "https://www.metlife.com/")),
            ("Government Employees Insurance Company", ("GEICO", "https://www.geico.com/about/corporate/")),
            ("Economy Preferred Insurance Company", ("Farmers Insurance", "https://www.farmers.com/companies/state/")),
            ("Truck Insurance Exchange", ("Farmers Insurance", "https://www.farmers.com/companies/state/")),
        ]),
    }),
])
