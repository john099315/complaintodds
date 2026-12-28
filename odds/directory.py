"""Every state's insurance department: where to file a complaint, its consumer phone line, and what it publishes about complaints.

WHERE THIS COMES FROM

Read in December 2026. For each state the complaint page named here is the department's own, and it was read for
this site, either directly or, where a department's site refuses automated readers, in the search results that
quote it. Phone numbers come from that page too, except where "phones_from" says "naic": those are from the NAIC's
directory of state insurance departments, read the same month. "says" holds only what a department's own page
states, in our words. "publishes" lists the complaint figures a department puts out that we found and the page
they are on. The search for those was: each department's home page and complaint page, four searches of the
catalog of state open-data portals (api.us.socrata.com), and two web searches for complaint index and complaint
ratio reports. A state with nothing listed is a state where that search found nothing, which is not proof that
nothing exists. Reread a department's page before changing its entry.

Texas and Connecticut publish a record of every complaint. Their figures are worked out from those records by the
rest of this program, and their entries here only place them in the list of states.
"""
from collections import OrderedDict

READ = "December 2026"
# False while a state-by-state search for each department's reports is still under way: the pages then say "so far".
CHECKED = False
NAIC_DIRECTORY = "https://content.naic.org/sites/default/files/publication-ins-ou-insurance-directory.pdf"
NAIC_SEARCH = "https://content.naic.org/cis_consumer_information.htm"
NAIC_HOW = "https://content.naic.org/consumer/how-to-file-complaint"

# What a department publishes about complaints, from the most a reader can count to the least.
KINDS = OrderedDict([
    ("records", "A record of every complaint"),
    ("files", "Yearly complaint files"),
    ("index", "Yearly figures for each company"),
    ("other", "Other figures"),
    ("naic", "Points to the NAIC's figures"),
])


def _s(name, slug, regulator, file_url, phones, says=(), publishes=(), phones_from="own", note=""):
    return {"name": name, "slug": slug, "regulator": regulator, "file_url": file_url, "phones": list(phones),
            "says": list(says), "publishes": list(publishes), "phones_from": phones_from, "note": note}


DIRECTORY = OrderedDict([
    ("al", _s("Alabama", "alabama", "Alabama Department of Insurance", "https://aldoi.gov/Consumers/FileComplaint.aspx",
              [("Main", "(334) 269-3550"), ("Toll-free in Alabama", "(800) 433-3966")], phones_from="naic")),
    ("ak", _s("Alaska", "alaska", "Alaska Division of Insurance", "https://www.commerce.alaska.gov/web/ins/Consumers/Complaints",
              [("Anchorage", "(907) 269-7900"), ("Toll-free in Alaska, outside Anchorage", "1-800-INSURAK")])),
    ("az", _s("Arizona", "arizona", "Arizona Department of Insurance and Financial Institutions", "https://difi.az.gov/consumers/insurance",
              [("Insurance consumer services", "(602) 364-2499"), ("In Spanish", "(602) 364-2977"), ("Toll-free", "(800) 325-2548")],
              says=["Consumer assistance is open Monday to Friday, 9 a.m. to 4 p.m., except state holidays."])),
    ("ar", _s("Arkansas", "arkansas", "Arkansas Insurance Department",
              "https://insurance.arkansas.gov/consumer-assistance/consumer-services/file-a-complaint/",
              [("Consumer line", "(800) 852-5494"), ("Main", "(501) 371-2600")], phones_from="naic")),
    ("ca", _s("California", "california", "California Department of Insurance", "https://www.insurance.ca.gov/01-consumers/101-help/",
              [("Consumer hotline", "1-800-927-4357")],
              says=["You can file online. Paper forms are available, and the department warns that they may take longer to process."],
              publishes=[("index", "Its Consumer Complaint Study ranks auto, homeowners and life insurers by justified complaints for "
                          "every 100,000 policies, for the past three years, with each company's complaint count.",
                          "https://www.insurance.ca.gov/01-consumers/120-company/03-concmplt/index.cfm")])),
    ("co", _s("Colorado", "colorado", "Colorado Division of Insurance", "https://doi.colorado.gov/for-consumers/file-a-complaint",
              [("Denver area", "303-894-7490"), ("Toll-free outside the Denver area", "800-930-3745")],
              says=["You file through the division's consumer portal, which asks for an account, or mail a form.",
                    "After filing you get a complaint number by email, and you can add documents and comments through the portal."],
              publishes=[("index", "Its insurance complaint reports give each company's complaints for every $1 million of premium and a "
                          "complaint index. The interactive reports also show how many complaints were confirmed.",
                          "https://doi.colorado.gov/for-consumers/consumer-resources/insurance-complaint-reports")])),
    ("ct", _s("Connecticut", "connecticut", "Connecticut Insurance Department",
              "https://portal.ct.gov/cid/consumer-resource-library/the-complaint-process",
              [("Consumer Affairs", "860-297-3900"), ("Toll-free", "800-203-3447")],
              publishes=[("records", "A record of every complaint, with the company, the type of insurance, the outcome and any money "
                          "recovered.", "https://data.ct.gov/d/t64r-mt64")])),
    ("de", _s("Delaware", "delaware", "Delaware Department of Insurance", "https://insurance.delaware.gov/services/filecomplaint/",
              [("Consumer Services Division", "1-800-282-8611")])),
    ("dc", _s("District of Columbia", "district-of-columbia", "District of Columbia Department of Insurance, Securities and Banking",
              "https://disb.dc.gov/complaints", [("Main", "(202) 727-8000")])),
    ("fl", _s("Florida", "florida", "Florida Department of Financial Services, Division of Consumer Services",
              "https://assistcon.myfloridacfo.gov/en-US", [("Consumer helpline, in Florida", "(877) 693-5236")], phones_from="naic",
              says=["You sign in to the Consumer Assistance Portal, or create an account, and then choose Request Assistance."],
              note="In Florida the Office of Insurance Regulation licenses insurers, and complaints go to the Department of "
                   "Financial Services.")),
    ("ga", _s("Georgia", "georgia", "Georgia Office of the Commissioner of Insurance and Safety Fire",
              "https://oci.georgia.gov/file-consumer-insurance-complaint", [("Main", "(404) 656-2070"), ("Toll-free", "(800) 656-2298")],
              says=["After you file, the office sends an acknowledgment with a case number, asks the company for a written response and "
                    "then sends you the outcome."])),
    ("hi", _s("Hawaii", "hawaii", "Hawaii Insurance Division", "https://cca.hawaii.gov/ins/filing-a-complaint/",
              [("Toll-free", "1-844-808-3222"), ("Honolulu", "(808) 587-6714")])),
    ("id", _s("Idaho", "idaho", "Idaho Department of Insurance", "https://doi.idaho.gov/consumers/file-a-complaint/",
              [("Consumer hotline", "1-800-721-3272")])),
    ("il", _s("Illinois", "illinois", "Illinois Department of Insurance", "https://idoi.illinois.gov/consumers/file-a-complaint.html",
              [("Chicago office", "(312) 814-2420"), ("Springfield office", "(217) 782-4515")],
              says=["You can file online through the department's help center, or send its form by email or mail."],
              publishes=[("index", "Its yearly Consumer Complaints Ratio Report gives complaints for every $1 million of premium, for "
                          "each company with five or more complaints, and the main reasons for them.",
                          "https://idoi.illinois.gov/content/dam/soi/en/web/insurance/reports/reports/2024-complaint-ratio-report.pdf")])),
    ("in", _s("Indiana", "indiana", "Indiana Department of Insurance",
              "https://www.in.gov/idoi/consumer-services/file-a-insurance-company-complaint/",
              [("Toll-free", "1-800-622-4461"), ("Indianapolis", "317-232-2395")],
              says=["The department says complaints are typically processed within 72 hours of receipt.",
                    "The insurer then has 20 business days to respond in writing."],
              publishes=[("index", "Its complaint index tables give each company's premium, number of complaints and complaint index, "
                          "for auto, homeowners, health, life and annuities, for every year from 2019 to 2025.",
                          "https://www.in.gov/idoi/consumer-services/complaint-index/company-complaint-index/")])),
    ("ia", _s("Iowa", "iowa", "Iowa Insurance Division", "https://iid.iowa.gov/consumers/filing-complaints", [("Main", "515-654-6600")])),
    ("ks", _s("Kansas", "kansas", "Kansas Department of Insurance", "https://insurance.kansas.gov/complaint/",
              [("Consumer hotline", "800-432-2484"), ("Topeka", "785-296-3071")],
              says=["After you file online you get a case number and can add documents.",
                    "The department's complaint index report says companies must respond to it within 15 working days."],
              publishes=[("index", "Its yearly Complaint Index Report sets each company's share of complaints against its share of the "
                          "market, for auto, health, homeowners and renters, annuities, life and long-term care insurance.",
                          "https://insurance.ks.gov/documents/department/publications/complaint-index-report-2024.pdf")])),
    ("ky", _s("Kentucky", "kentucky", "Kentucky Department of Insurance", "https://insurance.ky.gov/ppc/forms/complaints_home.aspx",
              [("Frankfort", "502-564-3630"), ("Toll-free", "800-595-6053")])),
    ("la", _s("Louisiana", "louisiana", "Louisiana Department of Insurance", "https://www.ldi.la.gov/onlineservices/ConsumerComplaintForm",
              [("Toll-free", "1-800-259-5300"), ("Baton Rouge", "(225) 342-5900")],
              says=["You can file online or mail a paper form, and you can attach documents after you submit."])),
    ("me", _s("Maine", "maine", "Maine Bureau of Insurance",
              "https://www.maine.gov/pfr/insurance/consumers/file-a-complaint-dispute/property-casualty-complaint-form",
              [("Toll-free in Maine", "(800) 300-5000"), ("Main", "(207) 624-8475")], phones_from="naic",
              says=["The bureau says an investigation usually takes at least thirty days, and that an investigator will contact you by mail."],
              note="The page linked here is the bureau's form for property and casualty insurance, such as auto and home.")),
    ("md", _s("Maryland", "maryland", "Maryland Insurance Administration", "https://insurance.maryland.gov/Consumer/Pages/FileAComplaint.aspx",
              [("Toll-free", "1-800-492-6116"), ("Auto and home complaints", "410-468-2340"), ("Life and health complaints", "410-468-2244")],
              says=["The administration says to allow 90 days for a decision on your complaint, and that most are resolved faster.",
                    "You can file through its online portal, or by mail or fax."],
              publishes=[("other", "It publishes reports on appeals and grievances, which cover health plans' decisions on care, but no "
                          "complaint figures by insurer that we found.",
                          "https://insurance.maryland.gov/Consumer/Pages/AppealsAndGrievancesReports.aspx")])),
    ("ma", _s("Massachusetts", "massachusetts", "Massachusetts Division of Insurance", "https://www.mass.gov/how-to/filing-an-insurance-complaint",
              [("Main", "(617) 521-7794"), ("Toll-free", "(877) 563-4467")])),
    ("mi", _s("Michigan", "michigan", "Michigan Department of Insurance and Financial Services", "https://difs.state.mi.us/Complaints/",
              [("Main", "(517) 284-8800")], phones_from="naic",
              says=["The online complaint page asks four questions and sends you to the form that fits."])),
    ("mn", _s("Minnesota", "minnesota", "Minnesota Department of Commerce", "https://mn.gov/commerce/consumer/file-a-complaint/",
              [("St. Paul", "651-539-1600"), ("Toll-free", "800-657-3602")],
              says=["During the investigation you can write to the investigator and add documents through the department's portal."])),
    ("ms", _s("Mississippi", "mississippi", "Mississippi Insurance Department", "https://www.mid.ms.gov/consumers/online-complaint.aspx",
              [("Jackson", "601-359-2453"), ("Toll-free", "(800) 562-2957")],
              says=["The department sends a copy of your complaint to the insurer or agent."])),
    ("mo", _s("Missouri", "missouri", "Missouri Department of Commerce and Insurance",
              "https://insurance.mo.gov/consumer-complaints/insurance-complaints", [("Main", "(573) 751-4126")], phones_from="naic",
              publishes=[("index", "Its complaint index sets three years of complaints against each company's premium, product by "
                          "product. The department says that the higher the index, the worse the complaint record.",
                          "https://insurance.mo.gov/compindx")])),
    ("mt", _s("Montana", "montana", "Montana Commissioner of Securities and Insurance", "https://csimt.gov/insurance-complaints-fraud/",
              [("Helena", "(406) 444-2040"), ("Toll-free", "(800) 332-6148")], phones_from="naic")),
    ("ne", _s("Nebraska", "nebraska", "Nebraska Department of Insurance", "https://doi.nebraska.gov/consumer/file-complaint",
              [("Complaint hotline, in Nebraska", "877-564-7323"), ("Main", "(402) 471-2201")],
              publishes=[("naic", "Its site sends readers to the NAIC for complaint figures on a company.", NAIC_SEARCH)])),
    ("nv", _s("Nevada", "nevada", "Nevada Division of Insurance", "https://doi.nv.gov/Consumers/File-A-Complaint/",
              [("Toll-free", "(888) 872-3234"), ("Carson City", "(775) 687-0700")], phones_from="naic",
              says=["The division says the insurer generally must respond within 20 business days.",
                    "If you have heard nothing within 30 days of the acknowledgment letter, it says to contact the investigator on your case."],
              publishes=[("files", "Its Consumer Complaint Report page has a spreadsheet for each year from 2015 to 2024 of the complaints "
                          "the division received and investigated, which can be sorted by date, company and reason.",
                          "https://doi.nv.gov/Consumers/Consumer_Complaint_Report/")])),
    ("nh", _s("New Hampshire", "new-hampshire", "New Hampshire Insurance Department", "https://www.insurance.nh.gov/",
              [("Consumer Services", "(603) 271-2261"), ("Toll-free in New Hampshire", "(800) 852-3416")],
              note="The address here is the department's home page. Its Consumer Services unit also answers at consumerservices@ins.nh.gov.")),
    ("nj", _s("New Jersey", "new-jersey", "New Jersey Department of Banking and Insurance",
              "https://www.nj.gov/dobi/consumer-information/assistance/", [("Hotline", "1-800-446-7467"), ("Trenton", "(609) 292-7272")],
              says=["You can file online, by phone, by mail or in person with the department's Consumer Inquiry and Response Center."],
              publishes=[("index", "Its yearly Auto Insurance Consumer Information Report gives valid complaints, vehicles insured, a "
                          "complaint ratio and a complaint index for each auto insurer with at least 10,000 vehicles.",
                          "https://www.nj.gov/dobi/division_consumers/pdf/2025autoconsumerrpt.pdf")])),
    ("nm", _s("New Mexico", "new-mexico", "New Mexico Office of Superintendent of Insurance", "https://www.osi.state.nm.us/en/complaints/",
              [("Toll-free", "855-427-5674")])),
    ("ny", _s("New York", "new-york", "New York State Department of Financial Services", "https://www.dfs.ny.gov/complaint",
              [("Consumer hotline", "(800) 342-3736")], phones_from="naic",
              says=["The department may share a copy of your complaint with the company, and you can check its status through the "
                    "department's portal."],
              publishes=[("index", "It ranks auto insurers each year by upheld complaints for every $1 million of premium, and publishes "
                          "the rankings from 2009 on as open data.", "https://data.ny.gov/d/h2wd-9xfe")])),
    ("nc", _s("North Carolina", "north-carolina", "North Carolina Department of Insurance",
              "https://www.ncdoi.gov/consumers/assistance-or-file-complaint", [("Toll-free", "855-408-1212")])),
    ("nd", _s("North Dakota", "north-dakota", "North Dakota Insurance Department", "https://www.insurance.nd.gov/complaints",
              [("Bismarck", "(701) 328-2440")],
              publishes=[("naic", "Its page on complaint information sends readers to the NAIC for figures on a company.", NAIC_SEARCH)])),
    ("oh", _s("Ohio", "ohio", "Ohio Department of Insurance", "https://insurance.ohio.gov/about-us/complaint-center/consumer-complaint-info",
              [("Consumer hotline", "800-686-1526")],
              says=["The department's guide says to call your company first, and to ask it for a written response."])),
    ("ok", _s("Oklahoma", "oklahoma", "Oklahoma Insurance Department", "https://www.oid.ok.gov/consumers/file-an-online-complaint/",
              [("Toll-free", "800-522-0071"), ("Oklahoma City", "405-521-2828")])),
    ("or", _s("Oregon", "oregon", "Oregon Division of Financial Regulation",
              "https://dfr.oregon.gov/help/complaints-licenses/Pages/file-complaint.aspx",
              [("Consumer hotline", "888-877-4894"), ("Salem", "503-378-4140")],
              publishes=[("index", "Its yearly complaint statistics give each company's premium, total complaints, confirmed complaints "
                          "and complaint index, for auto, homeowners, life and long-term care insurance.",
                          "https://dfr.oregon.gov/help/Documents/complaint-stats-2025/Complaint-AutoFull-2025.pdf")])),
    ("pa", _s("Pennsylvania", "pennsylvania", "Pennsylvania Insurance Department",
              "https://www.pa.gov/agencies/insurance/consumer-help-center/complaints-questions-help", [("Toll-free", "1-877-881-6388")])),
    ("ri", _s("Rhode Island", "rhode-island", "Rhode Island Department of Business Regulation, Insurance Division",
              "https://dbr.ri.gov/insurance-overview", [("Insurance Division", "(401) 462-9520")],
              says=["The division answers the phone from 8:30 a.m. to 4 p.m., Monday to Friday. Its page links to the online complaint form."])),
    ("sc", _s("South Carolina", "south-carolina", "South Carolina Department of Insurance", "https://doi.sc.gov/complaint",
              [("Office of Consumer Services", "803-737-6180"), ("Toll-free", "1-800-768-3467")],
              says=["The department asks you to contact the insurer first, and says most issues can be resolved within 30 days."])),
    ("sd", _s("South Dakota", "south-dakota", "South Dakota Division of Insurance", "https://dlr.sd.gov/insurance/doi_complaint.aspx",
              [("Pierre", "605-773-3563")],
              says=["You can file online or by mail. The division warns that wrong or irrelevant information may delay its review."])),
    ("tn", _s("Tennessee", "tennessee", "Tennessee Department of Commerce and Insurance",
              "https://www.tn.gov/content/tn/commerce/insurance/consumer-resources/file-a-complaint/complaint-instructions.html",
              [("Nashville", "(615) 741-2218"), ("Toll-free", "1-800-342-4029")])),
    ("tx", _s("Texas", "texas", "Texas Department of Insurance", "https://www.tdi.texas.gov/tips/ways-we-can-help.html",
              [("Help line", "800-252-3439")],
              publishes=[("records", "A record of every complaint, with the company, the type of insurance, the reason and the outcome.",
                          "https://data.texas.gov/dataset/Insurance-complaints-All-data/ubdr-4uff")])),
    ("ut", _s("Utah", "utah", "Utah Insurance Department", "https://insurance.utah.gov/complaint",
              [("Main", "801-957-9200"), ("Toll-free", "1-800-439-3805")],
              says=["The department sends your complaint to the company for a response, reviews the response and gives you its findings.",
                    "It says the process usually takes three to four weeks."])),
    ("vt", _s("Vermont", "vermont", "Vermont Department of Financial Regulation", "https://dfr.vermont.gov/consumers/file-complaint/insurance",
              [("Main", "(802) 828-3301")], phones_from="naic")),
    ("va", _s("Virginia", "virginia", "Virginia State Corporation Commission, Bureau of Insurance",
              "https://www.scc.virginia.gov/consumers/insurance/file-an-insurance-complaint/",
              [("Toll-free", "1-877-310-6560"), ("Life and health", "804-371-9691"), ("Property and casualty", "804-371-9185")],
              says=["The bureau does not take complaints by phone or email. Its page explains how to file each kind."])),
    ("wa", _s("Washington", "washington", "Washington State Office of the Insurance Commissioner",
              "https://www.insurance.wa.gov/file-complaint-or-check-your-complaint-status", [("Consumer Advocacy", "800-562-6900")],
              says=["The consumer line is open 8:30 a.m. to 4:30 p.m., Monday to Friday. The same page lets you check a complaint's status."],
              publishes=[("index", "Its complaint comparison tool sets several years of complaint figures for auto, homeowner and business "
                          "insurers side by side.", "https://www.insurance.wa.gov/complaint-comparison-tool")])),
    ("wv", _s("West Virginia", "west-virginia", "West Virginia Offices of the Insurance Commissioner", "https://www.wvinsurance.gov/",
              [("Consumer Services", "(304) 558-3386"), ("Toll-free", "1-888-879-9842")],
              note="The address here is the commissioner's home page, which lists the online complaint form and the paper forms.")),
    ("wi", _s("Wisconsin", "wisconsin", "Wisconsin Office of the Commissioner of Insurance",
              "https://oci.wi.gov/Pages/Consumers/Types-of-Complaints.aspx",
              [("Complaints, toll-free", "1-800-236-8517"), ("Madison", "(608) 266-0103")])),
    ("wy", _s("Wyoming", "wyoming", "Wyoming Department of Insurance", "https://doi.wyo.gov/consumers/information",
              [("Consumer Affairs", "(307) 777-7402"), ("Main", "(307) 777-7401")])),
])


def kind(entry):
    """The most a reader can count from what a state publishes: a key of KINDS, or None when we found nothing."""
    found = {k for k, _, _ in entry["publishes"]}
    return next((k for k in KINDS if k in found), None)


def place(entry):
    """A state's name as it reads inside a sentence: "Ohio", "the District of Columbia"."""
    return ("the " if entry["name"].startswith("District") else "") + entry["name"]
