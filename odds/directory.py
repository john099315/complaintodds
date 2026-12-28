"""Every state's insurance department: where to file a complaint, its consumer phone line, and what it publishes about complaints.

WHERE THIS COMES FROM

Read in December 2026. For each state the complaint page named here is the department's own, and it was read for
this site, either directly or, where a department's site refuses automated readers, in the search results that
quote it. Phone numbers come from that page too, except where "phones_from" says "naic": those are from the NAIC's
directory of state insurance departments, read the same month. "says" holds only what a department's own page
states, in our words. "publishes" lists the complaint figures a department puts out that we found and the page
they are on. "totals" holds a department's own latest yearly count of complaints and of money recovered, in its
words, with the page it is on.

The search for those was done twice in December 2026. First: each department's home page and complaint page,
four searches of the catalog of state open-data portals (api.us.socrata.com), and two web searches. Then, state
by state: searches of each department's own site for complaint ratio, complaint index and complaint comparison
reports, and for its annual report or news release with the year's complaints and recoveries. Every figure and
every page listed here was then read again at its source before it went in. Where a department's site refuses
automated readers (Arizona's news pages, New Hampshire, Ohio, South Carolina), the figure is as quoted in the
search results for that department's own site, and the entry says so ("quoted"). A state with nothing listed is
a state where that search found nothing, which is not proof that nothing exists. Virginia's and West Virginia's
sites could not be read at all. Reread a department's page before changing its entry.

Each department counts in its own way: complaints received or closed, complaints alone or with inquiries, a
calendar year or a fiscal year, money from complaints alone or from all its work. The words beside each number
say which. The numbers cannot be compared state to state.

Texas and Connecticut publish a record of every complaint. Their figures are worked out from those records by the
rest of this program, and their entries here only place them in the list of states.
"""
from collections import OrderedDict

READ = "December 2026"
# False while a state-by-state search for each department's reports is still under way: the pages then say "so far".
CHECKED = True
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


def _t(period, said, source, url, count=None, count_what="", count_text="", money=None, money_text="", money_what="",
       old=False, quoted=False):
    """A department's own yearly totals. "count" and "money" are for sorting; the texts are what a reader sees.
    "old" marks a period that ended before 2024. "quoted" marks a figure read in search results that quote the
    department's own page, because its site refuses automated readers."""
    return {"period": period, "said": said, "source": source, "url": url, "count": count, "count_what": count_what,
            "count_text": count_text or (f"{count:,}" if count is not None else ""), "money": money, "money_text": money_text,
            "money_what": money_what, "old": old, "quoted": quoted}


TOTALS = {
    "al": _t("2025", "The department says its Consumer Services division handled more than 8,800 complaints and inquiries in 2025, "
             "and recovered more than $3.8 million beyond what insurers had first offered.",
             "Department news release, February 18, 2026", "https://aldoi.gov/currentnewsitem.aspx?ID=1354",
             count=8800, count_text="More than 8,800", count_what="complaints and inquiries handled",
             money=3.8e6, money_text="More than $3.8 million", money_what="recovered beyond what insurers first offered"),
    "ak": _t("2024", "The division says it received 248 complaints in 2024 and recovered $762,851 for the people who filed them.",
             "Division of Insurance annual report, 2025", "https://www.commerce.alaska.gov/web/Portals/11/Pub/AnnualReport_2025.pdf",
             count=248, count_what="complaints received", money=762851, money_text="$762,851",
             money_what="recovered for people who complained"),
    "az": _t("fiscal year 2025", "The department says it closed 4,077 insurance complaint cases and health care appeals in fiscal year "
             "2025. It gives $18,045,655 as recovered for consumers, a figure that also covers 577 complaints about banks and other "
             "financial businesses.", "Department announcement on fiscal year 2025",
             "https://difi.az.gov/announcementnews/difi-consumer-assistance-results-over-24-million-restitution-provided-arizona",
             count=4077, count_what="insurance complaint cases and health care appeals closed", money=18045655,
             money_text="$18,045,655", money_what="recovered, including complaints about financial businesses", quoted=True),
    "ar": _t("2019", "The newest figures we found are for 2019: the department's Consumer Services Division received 2,264 "
             "complaints, closed 2,320 cases and recovered $3,005,606.", "Department news release on 2019",
             "https://insurance.arkansas.gov/consumer-services-recovers-over-3m-arkansans/",
             count=2264, count_what="complaints received", money=3005606, money_text="$3,005,606",
             money_what="recovered for consumers", old=True),
    "ca": _t("2025", "The department says it closed 62,286 complaints in 2025 and recovered $319,154,554 for consumers. The dollar "
             "figure counts market conduct examinations as well as complaints.", "2025 Annual Report of the Insurance Commissioner",
             "https://www.insurance.ca.gov/0400-news/0200-studies-reports/0700-commissioner-report/upload/"
             "2025-Annual-Report-of-the-Commissioner-2.pdf",
             count=62286, count_what="complaints closed", money=319154554, money_text="$319,154,554",
             money_what="recovered through complaints and market conduct examinations"),
    "co": _t("July 2024 to June 2025", "The division says it recovered $17,607,341 for consumers from July 2024 to June 2025: "
             "$10,430,250 on property and casualty complaints and $7,176,838 on life and health complaints. It gives no count of "
             "complaints.", "Division news release on its report for July 2024 to June 2025",
             "https://doi.colorado.gov/news-releases-consumer-advisories/report-colorado-division-of-insurance-puts-176-million-back-in",
             money=17607341, money_text="$17,607,341", money_what="recovered on complaints"),
    "de": _t("2025", "The department says its Consumer Services staff processed 4,616 complaints and inquiries in 2025 and recovered "
             "nearly $7 million for consumers.", "Department news release, February 2, 2026",
             "https://news.delaware.gov/2026/02/02/department-of-insurance-releases-2025-data/",
             count=4616, count_what="complaints and inquiries processed", money=6.99e6, money_text="Nearly $7 million",
             money_what="recovered for consumers"),
    "dc": _t("fiscal year 2021", "The newest insurance figure we found is for fiscal year 2021: the department told the DC Council "
             "it received 632 insurance complaints.", "Department's answers to the DC Council's oversight questions, 2023",
             "https://dccouncil.gov/wp-content/uploads/2023/02/DISB-FY22-23-POH-Pre-Hearing-Questions-Final-2.1.23-Final-3.pdf",
             count=632, count_what="insurance complaints received", old=True),
    "ga": _t("fiscal year 2023", "A state budget report gives $21,381,250 returned to Georgia consumers through complaint resolution "
             "in fiscal year 2023, and an average of 39 days to resolve a complaint. It gives no count of complaints.",
             "Governor's Office of Planning and Budget, performance measures report",
             "https://opb.georgia.gov/document/performance-measure-reports/fy-2025-performance-measures-report/download",
             money=21381250, money_text="$21,381,250", money_what="returned to consumers through complaint resolution", old=True),
    "hi": _t("July 2024 to June 2025", "The division says its Compliance and Enforcement Branch received 617 complaints in the year "
             "to June 30, 2025, and its Health Branch another 129. It gives $4,346,823.55 as saved or recovered for consumers and "
             "the insurance industry together.", "2025 Annual Report of the Insurance Commissioner",
             "https://cca.hawaii.gov/wp-content/uploads/2026/02/2025-Annual-Report-of-the-Insurance-Commissioner.pdf",
             count=617, count_what="complaints received by its Compliance and Enforcement Branch", money=4346823.55,
             money_text="$4,346,823.55", money_what="saved or recovered for consumers and the industry"),
    "id": _t("2024", "The department says it took in 1,064 new consumer complaints in 2024, closed 1,086 and recovered $1,238,766.",
             "Department annual report, 2024", "https://doi.idaho.gov/wp-content/uploads/ID/Publications/2024-annual-report_FINAL_for-web.pdf",
             count=1086, count_what="complaints closed", money=1238766, money_text="$1,238,766", money_what="recovered on complaints"),
    "il": _t("2025", "The department counts 10,113 complaints in 2025: 7,556 about property and casualty insurance, 1,686 about "
             "health insurance and 871 about life insurance, annuities and long-term care.",
             "2025 Consumer Complaint Composite and Summary",
             "https://idoi.illinois.gov/content/dam/soi/en/web/insurance/reports/reports/2025-complaint-ratio-report.pdf",
             count=10113, count_what="complaints"),
    "ia": _t("2025", "The division's Market Regulation Bureau closed 1,667 Iowa complaints in 2025. We found no total for money "
             "recovered.", "Consumer Advocacy Officer's annual report, January 15, 2026",
             "https://www.legis.iowa.gov/docs/publications/DF/1596234.pdf", count=1667, count_what="complaints closed"),
    "ks": _t("2024", "The department says it closed 3,661 complaints in 2024, of which 3,093 were within its authority, and "
             "recovered $12,491,218.32 for consumers.", "Complaint Index, 2024 report",
             "https://insurance.ks.gov/documents/department/publications/complaint-index-report-2024.pdf",
             count=3661, count_what="complaints closed", money=12491218.32, money_text="$12,491,218.32",
             money_what="recovered for consumers"),
    "la": _t("July 2024 to June 2025", "The department's Office of Consumer Services received 3,960 complaints from July 2024 to "
             "June 2025 and recovered $10,716,746 in benefits and funds.", "Department annual report for July 2024 to June 2025",
             "https://www.ldi.la.gov/docs/default-source/documents/publicaffairs/annualreports/ar_fy2025_web.pdf",
             count=3960, count_what="complaints received", money=10716746, money_text="$10,716,746",
             money_what="in benefits and funds recovered"),
    "me": _t("2025", "The bureau says it investigated 614 complaints in 2025 and recovered more than $4.5 million for Maine "
             "residents and businesses.", "Bureau news release, March 31, 2026",
             "https://www.maine.gov/pfr/insurance/sites/maine.gov.pfr.insurance/files/inline-files/"
             "BOI%20Release%20-%202025%20Consumer%20Recoveries%2003.31.26.pdf",
             count=614, count_what="complaints investigated", money=4.5e6, money_text="More than $4.5 million",
             money_what="recovered for residents and businesses"),
    "md": _t("2025", "The administration says that in 2025 it closed 8,480 formal property and casualty complaints, 3,958 life and "
             "health complaints and 2,207 informal ones. It gives more than $70 million as recovered across all its units, which "
             "includes fraud restitution and market conduct work.", "Administration news release, January 29, 2026",
             "https://insurance.maryland.gov/Pages/newscenter/MIA-recovers-2025.aspx",
             count=12438, count_what="formal complaints closed, two kinds added together", money=70e6,
             money_text="More than $70 million", money_what="recovered across all units, not complaints alone"),
    "ma": _t("2025", "The division's Consumer Services Unit investigated and closed 2,167 complaints in 2025. We found no figure "
             "for money recovered.", "Division of Insurance annual report, 2025", "https://www.mass.gov/info-details/2025-annual-report",
             count=2167, count_what="complaints investigated and closed"),
    "mi": _t("2025", "The department says it received 8,800 insurance complaints in 2025 and recovered $15,965,948 for consumers.",
             "Department annual report, 2025",
             "https://www.michigan.gov/difs/-/media/Project/Websites/difs/Annual_Report/DIFS_Annual_Report_2025.pdf",
             count=8800, count_what="insurance complaints received", money=15965948, money_text="$15,965,948",
             money_what="in insurance recoveries"),
    "ms": _t("March 2024 to February 2025", "The department's Consumer Services division counted 1,296 formal complaints from "
             "March 2024 to February 2025 and recovered $8,825,286 for consumers.", "Department annual report, 2024",
             "https://www.mid.ms.gov/wp-content/uploads/2025/05/2024-ANNUAL-REPORT.pdf",
             count=1296, count_what="formal complaints", money=8825286, money_text="$8,825,286", money_what="recovered for consumers"),
    "mo": _t("2025", "The department's Consumer Affairs Division handled 4,405 formal complaints in 2025 and recovered "
             "$46.2 million.", "Department news release, February 2, 2026",
             "https://insurance.mo.gov/insurance-news/missouri-department-commerce-and-insurance-announces-over-129-million-recoveries",
             count=4405, count_what="formal complaints handled", money=46.2e6, money_text="$46.2 million",
             money_what="recovered by Consumer Affairs"),
    "mt": _t("2021", "The newest figures we found are for 2021: 761 property and casualty complaints and 750 life and health "
             "complaints, with $4.4 million and $1.4 million recovered.", "Commissioner's annual report, 2021",
             "https://csimt.gov/wp-content/uploads/2022/11/CSI_Annual_Report_2021.pdf",
             count=1511, count_what="complaints, two kinds added together", money=5.8e6, money_text="About $5.8 million",
             money_what="recovered, two kinds added together", old=True),
    "ne": _t("2024", "The department's Insurance Complaint Division closed 2,224 cases in 2024. Consumers received $1,466,486.42 "
             "after, or as a result of, its involvement.", "Summary of Insurance Business in Nebraska, 2024",
             "https://doi.nebraska.gov/sites/default/files/doc/2024%20Summary%20FINAL%20Website%20Version.pdf",
             count=2224, count_what="cases closed", money=1466486.42, money_text="$1,466,486.42", money_what="received by consumers"),
    "nv": _t("2025", "The division says its Consumer Services team investigated and closed 3,719 complaint cases in 2025 and "
             "recovered more than $9.6 million.", "Division news release, January 8, 2026",
             "https://doi.nv.gov/News_Notices/Press_Releases/"
             "January_8,_2026_-_Nevada_Division_of_Insurance_Recovers_Over_$9_6_Million_for_Nevadans/",
             count=3719, count_what="complaint cases closed", money=9.6e6, money_text="More than $9.6 million",
             money_what="recovered for consumers"),
    "nh": _t("fiscal year 2026", "The department says it recovered $3,347,135 for consumers in its fiscal year 2026: $1,721,193 on "
             "property and casualty claims and $1,625,942 on life and health claims. The newest count we found is for 2024, when "
             "its Consumer Services Unit processed 1,153 complaint investigations.", "Department news release, July 28, 2026",
             "https://www.insurance.nh.gov/news-and-media/new-hampshire-insurance-department-announces-1892-million-general-fund-contribution",
             count=1153, count_text="1,153 in 2024", count_what="complaint investigations processed", money=3347135,
             money_text="$3,347,135", money_what="recovered for consumers", quoted=True),
    "nm": _t("fiscal year 2022", "The newest figures we found are for fiscal year 2022: the office's Consumer Assistance Bureau "
             "received 1,038 complaints and saved or recovered $2,434,671.33.", "Office annual report, fiscal year 2022",
             "https://osi.state.nm.us/en/wp-content/uploads/nm-osi-annual-report-fy22.pdf",
             count=1038, count_what="complaints received", money=2434671.33, money_text="$2,434,671.33",
             money_what="saved or recovered", old=True),
    "ny": _t("2025", "The department's Consumer Assistance Unit received 39,443 insurance complaints in 2025 and closed 39,064. It "
             "recovered more than $121 million for consumers and health care providers.",
             "Consumer Protection and Financial Enforcement Division annual report, March 2026",
             "https://www.dfs.ny.gov/system/files/documents/2026/03/2025-CPFED-Annual-Report.pdf",
             count=39064, count_what="insurance complaints closed", money=121e6, money_text="More than $121 million",
             money_what="recovered for consumers and providers"),
    "nc": _t("2025", "The department says its Consumer Services Division helped policyholders receive $25.9 million in 2025. It "
             "gives no count of complaints.", "Department announcement, January 21, 2026",
             "https://www.ncdoi.gov/blog/2026/01/21/doi-employees-saved-north-carolinians-142-million-2025",
             money=25.9e6, money_text="$25.9 million", money_what="received by policyholders with the division's help"),
    "nd": _t("2024", "The department says 202 complaints were filed against insurance companies and agents in 2024, and that more "
             "than $2 million was returned to policyholders.", "Department news release, February 20, 2025",
             "https://www.insurance.nd.gov/news/north-dakota-insurance-department-assisted-over-1500-consumers-2024-recovering-over-2-million",
             count=202, count_what="complaints filed against companies and agents", money=2e6, money_text="More than $2 million",
             money_what="returned to policyholders"),
    "oh": _t("2021", "The newest figures we found are for 2021: the department handled 5,192 complaints, and its Office of "
             "Consumer Affairs saved or recovered $7,807,547.", "Department annual report, 2021",
             "https://insurance.ohio.gov/static/AboutODI/AR/Documents/2021AnnualReport.pdf",
             count=5192, count_what="complaints handled", money=7807547, money_text="$7,807,547", money_what="saved or recovered",
             old=True, quoted=True),
    "ok": _t("2025", "The department counts 3,379 complaints to its Consumer Assistance and Claims division in 2025, and "
             "$10,856,381 recovered on them.", "Department annual report, 2025",
             "https://www.oid.ok.gov/wp-content/uploads/2026/02/2025_AnnualReport_Final.pdf",
             count=3379, count_what="complaints", money=10856381, money_text="$10,856,381", money_what="recovered on complaints"),
    "or": _t("2025", "The division's consumer advocates handled 4,480 insurance complaints in 2025, of which 3,473 were against "
             "companies the division regulates. It gives $7,039,774 as recovered across all the areas it covers, not insurance "
             "alone.", "Division news release, February 24, 2026",
             "https://dfr.oregon.gov/news/news2026/Pages/20260224-oregon-consumer-advocates-recover-millions-in-2025.aspx",
             count=4480, count_what="insurance complaints handled", money=7039774, money_text="$7,039,774",
             money_what="recovered across all areas, not insurance alone"),
    "pa": _t("2025", "The department says it received more than 15,500 complaints in 2025 and recovered $16.4 million in "
             "restitution.", "Department news release, January 29, 2026",
             "https://www.pa.gov/agencies/insurance/newsroom/pid-returns-nearly-133-million-pa-families-consumers-2025",
             count=15500, count_text="More than 15,500", count_what="complaints received", money=16.4e6,
             money_text="$16.4 million", money_what="in restitution"),
    "sc": _t("2025", "The department's yearly summaries count 1,194 auto insurance complaints received in 2025, of which it "
             "confirmed 194, and 1,101 homeowners insurance complaints, of which it confirmed 141.",
             "2025 complaint summary for auto insurance", "https://doi.sc.gov/DocumentCenter/View/14999/2025-PPA-Complaints-Summary?bidId=",
             count_text="1,194 auto, 1,101 homeowners", count_what="complaints received, by type of insurance", quoted=True),
    "sd": _t("fiscal year 2025", "The division closed 505 consumer complaints in fiscal year 2025. We found no figure for money "
             "recovered.", "Department of Labor and Regulation annual report, fiscal year 2025",
             "https://dlr.sd.gov/publications/documents/annrpt25.pdf", count=505, count_what="complaints closed"),
    "tn": _t("2025", "The department says its Consumer Insurance Services team fielded 5,199 complaints in 2025 and returned "
             "$15.67 million to consumers through mediation and restitution.", "Department news release, March 5, 2026",
             "https://www.tn.gov/commerce/news/2026/3/5/tdci-returned-over-15m-to-tn-insurance-consumers-in-2025.html",
             count=5199, count_what="complaints", money=15.67e6, money_text="$15.67 million",
             money_what="returned through mediation and restitution"),
    "ut": _t("fiscal year 2024", "The department told a legislative committee that it helped consumers recover $4.1 million in "
             "fiscal year 2024. It gave no count of complaints.", "Department presentation to a legislative committee, January 24, 2025",
             "https://le.utah.gov/interim/2025/pdf/00000337.pdf",
             money=4.1e6, money_text="$4.1 million", money_what="recovered with the department's help"),
    "vt": _t("five years to early 2025", "The department told a legislative committee in early 2025 that its Insurance Division "
             "had received 1,744 complaints over the last five years and returned $741,044 to Vermonters.",
             "Department budget presentation, February 2025",
             "https://legislature.vermont.gov/Documents/2026/Workgroups/Senate%20Appropriations/FY%202026%20Budget/Natural%20Resources/"
             "W~Sandra%20Bigglestone~DFR%20FY26%20Budget%20Presentation~2-25-2025.pdf",
             count=1744, count_text="1,744 over five years", count_what="complaints received", money=741044,
             money_text="$741,044 over five years", money_what="returned to Vermonters"),
    "wa": _t("fiscal year 2025", "The office says it processed 11,233 consumer complaints in fiscal year 2025 and recovered more "
             "than $56.6 million.", "Office of the Insurance Commissioner annual report, 2025",
             "https://www.insurance.wa.gov/sites/default/files/2026-07/oic-annual-report-2025.pdf",
             count=11233, count_what="complaints processed", money=56.6e6, money_text="More than $56.6 million",
             money_what="recovered for consumers"),
    "wi": _t("2025", "The office says it received 4,094 complaints in 2025 and closed 4,007, and recovered just over $6.7 million "
             "for consumers.", "Wisconsin Insurance Report, 2025", "https://oci.wi.gov/Documents/AboutOCI/2025_WIR_web.pdf",
             count=4007, count_what="complaints closed", money=6.7e6, money_text="Just over $6.7 million",
             money_what="recovered for consumers"),
    "wy": _t("2022", "The newest figures we found are for 2022: the department handled 398 consumer complaints, of which it "
             "confirmed 160.", "Department summary for a legislative committee, 2023",
             "https://wyoleg.gov/InterimCommittee/2023/07-2023053015-01aDOI-Agencysummary.pdf",
             count=398, count_what="complaints handled", old=True),
}

# What the second, state-by-state search found. Each list replaces the state's "publishes".
PUBLISHES = {
    "ak": [("index", "Its annual report lists each company with five or more complaints, with the number expected for its share of the "
            "Alaska market beside the actual number. All types of insurance are counted together. The newest report covers 2024.",
            "https://www.commerce.alaska.gov/web/Portals/11/Pub/AnnualReport_2025.pdf")],
    "az": [("index", "Its yearly Premium Comparison and Complaint Ratios for Automobile Insurance gives a complaint ratio for each auto "
            "insurer, from the written complaints the department received and the number of vehicles the insurer covers. The newest "
            "edition is for 2025.", "https://difi.az.gov/sites/default/files/2026-08/2025_Auto_Premium_Comparison.pdf")],
    "ca": [("index", "Its Consumer Complaint Study ranks 50 large auto insurers, 50 large homeowners insurers and 50 large life insurers "
            "by justified complaints for every 100,000 vehicles, homes or policies insured, for 2023 to 2025, with each company's count.",
            "https://www.insurance.ca.gov/01-consumers/120-company/03-concmplt/index.cfm")],
    "fl": [("index", "The Office of Insurance Regulation's annual report gives a complaint index for each company by type of insurance, "
            "beside its share of complaints and its share of premiums. The 2024 report uses complaints from 2023.",
            "https://floir.gov/docs-sf/default-source/annual-reports/oir-annual-report-20242f6c0a648432431c8809cc1f76411943.pdf?Status=Master")],
    "hi": [("index", "Its yearly Motor Vehicle Customer Complaint Ratios gives complaints for every 1,000 autos insured, for 20 auto "
            "insurers. The newest covers 2024. The division notes that the count does not show whether a complaint was justified.",
            "https://cca.hawaii.gov/wp-content/uploads/2026/02/2024-Complaint-Ratios.pdf")],
    "id": [("index", "Its Consumer Complaint Comparison Tables give each company's premium, market share, number of complaints and "
            "index, for auto, homeowners and health insurance. The newest year on the page is 2020.",
            "https://doi.idaho.gov/information/public/reports/complaint-index/")],
    "il": [("index", "Its yearly Consumer Complaint Composite and Summary gives a complaint ratio for each company with five or more "
            "complaints: complaints for every $1 million of premium for auto and homeowners insurance, and for every 10,000 policies "
            "for life and health insurance. The newest covers 2025.",
            "https://idoi.illinois.gov/content/dam/soi/en/web/insurance/reports/reports/2025-complaint-ratio-report.pdf"),
           ("index", "Its Consumer Complaint Reports page lists the yearly reports from 2001 on.",
            "https://idoi.illinois.gov/reports/consumer-complaint.html")],
    "in": [("index", "Its Company Complaint Index sets each company's share of closed complaints against its share of Indiana premium, "
            "for auto, homeowners, health, life and annuities. The newest files are for 2025.",
            "https://www.in.gov/idoi/consumer-services/complaint-index/company-complaint-index/")],
    "ks": [("index", "Its yearly Complaint Index report sets each company's share of complaints against its share of Kansas business, for "
            "auto, health, homeowners and renters, life, annuities and long-term care insurance. The newest covers 2024.",
            "https://insurance.ks.gov/documents/department/publications/complaint-index-report-2024.pdf")],
    "la": [("index", "Its Complaint Index tool sets each company's complaints against the premium it wrote, compared with other "
            "companies, for health, auto, homeowners and life insurance. It covers 2015 to 2025. A score of 1 means an average "
            "number of complaints.", "https://ldi.la.gov/onlineservices/complaintindex/")],
    "me": [("index", "Its Personal Auto Insurance Complaint Comparison gives each insurer group's complaint index, premium and number "
            "of complaints. The copy we read covered 2022.",
            "https://www.maine.gov/pfr/insurance/sites/maine.gov.pfr.insurance/files/inline-files/personal_auto_complaint_comparison.pdf"),
           ("index", "Its Homeowners Insurance Complaint Comparison gives the same figures for homeowners insurers. The copy we read "
            "covered 2022.",
            "https://www.maine.gov/pfr/insurance/sites/maine.gov.pfr.insurance/files/inline-files/homeowners_complaint_comparison.pdf")],
    "md": [("index", "Its annual report has complaint index tables for each company: number of complaints, share of complaints, share of "
            "the Maryland market and premiums, by type of insurance. The report for fiscal year 2025 uses complaints from 2024.",
            "https://insurance.maryland.gov/Consumer/Appeals%20and%20Grievances%20Reports/"
            "Maryland-Insurance-Administration-Annual-Report-FY-2025.pdf"),
           ("other", "It also publishes reports on appeals and grievances, which cover health plans' decisions on care.",
            "https://insurance.maryland.gov/Consumer/Pages/AppealsAndGrievancesReports.aspx")],
    "ma": [("other", "Its 2024 annual report names the five companies with the most complaints that year, without counts.",
            "https://www.mass.gov/doc/division-of-insurance-2024-annual-report/download")],
    "mi": [("index", "Its Insurance Complaint Statistics and Ratios tool gives complaints for every $1 million of premium for each "
            "company, with totals and reasons, for health, annuity, auto, homeowners and life insurance. It covers 2023 to 2025 and "
            "lists only companies with more than $1 million of premium in a year.", "https://difs.state.mi.us/ComplaintStats/")],
    "mo": [("index", "Its Consumer Complaint Index sets three years of complaints against each company's premium, for homeowners, auto, "
            "health, life and annuities, HMOs, Medicare supplement and long-term care insurance. A score of 100 means the expected "
            "number of complaints. The lookup offers years from 2000 to 2025.",
            "https://insurance.mo.gov/consumer-complaints/consumer-complaint-index")],
    "nj": [("index", "Its yearly Auto Insurance Consumer Information Report gives valid complaints, vehicles insured, a complaint ratio "
            "and a complaint index for each auto insurer with at least 10,000 vehicles. The newest is for 2025.",
            "https://www.nj.gov/dobi/division_consumers/pdf/2025autoconsumerrpt.pdf")],
    "ny": [("index", "It ranks auto insurers each year by upheld complaints for every $1 million of premium. The report dated December "
            "2025 ranks 128 insurers on complaints closed in 2024.",
            "https://www.dfs.ny.gov/consumers/auto_insurance/auto_insurance_complaint_ranking"),
           ("index", "It publishes the auto rankings from 2009 on as open data: each company's upheld complaints, complaints not upheld "
            "and complaints that turned on a disputed fact, with its premium and rank.", "https://data.ny.gov/d/h2wd-9xfe"),
           ("index", "Its yearly Consumer Guide to Health Insurers ranks health insurers and HMOs on complaints. The newest edition is "
            "for 2026.", "https://www.dfs.ny.gov/consumers/health_insurance/health_insurance_complaint_rankings")],
    "oh": [("index", "It publishes complaint ratios, which set a company's share of complaints against its share of premium. Its site "
            "does not let automated readers in, so we could not open them. The newest file that search results on its site showed "
            "was for 2019.", "https://insurance.ohio.gov/about-us/complaint-center/complaint-center")],
    "or": [("index", "Its yearly complaint statistics give each company's premium, total complaints, confirmed complaints and complaint "
            "index, for auto, homeowners, health, life, annuities and long-term care insurance. The newest are for 2025.",
            "https://dfr.oregon.gov/business/reg/dfr-market-regulation/pages/dfr-consumer-advocacy.aspx")],
    "pa": [("index", "Its Consumer Complaint Comparison Tool lists the complaints lodged against insurance companies, by year and type "
            "of insurance. We read the department's description of the tool, not the tool itself.",
            "https://www.pa.gov/agencies/insurance/consumer-help-center/insurance-company-and-agent-research")],
    "sc": [("index", "Its yearly Consumer Complaint Summary lists, for each company with more than $100,000 of premium, the complaints "
            "the department received, how many it confirmed and the company's premium, by type of insurance. The newest are for "
            "2025. This is the summary for auto insurance.",
            "https://doi.sc.gov/DocumentCenter/View/14999/2025-PPA-Complaints-Summary?bidId="),
           ("index", "The 2025 summary for homeowners insurance.",
            "https://doi.sc.gov/DocumentCenter/View/14994/2025-HO-Complaints-Summary?bidId=")],
    "wa": [("index", "Its complaint comparison tool gives several years of complaint counts, confirmed complaints and market share for "
            "auto, homeowner and business insurers. A confirmed complaint is one where the office's review led the company to change "
            "its position, settle or compromise, or led to a referral for possible enforcement.",
            "https://www.insurance.wa.gov/complaint-comparison-tool")],
    "wi": [("other", "Its yearly Wisconsin Insurance Report gives the complaints received and closed and the money recovered, without a "
            "table for each company.", "https://oci.wi.gov/Documents/AboutOCI/2025_WIR_web.pdf"),
           ("other", "It published complaint summaries for each company for 2011 to 2017, and says later years are in the Insurance "
            "Report.", "https://oci.wi.gov/Pages/Consumers/PI-030.aspx")],
}

# Departments whose sites refuse automated readers. What we know of their pages is what search results quote from them.
BLOCKED = ("oh", "sc", "va", "wv")

for _code, _entry in DIRECTORY.items():
    _entry["totals"] = TOTALS.get(_code)
    _entry["blocked"] = _code in BLOCKED
    if _code in PUBLISHES:
        _entry["publishes"] = list(PUBLISHES[_code])


def kind(entry):
    """The most a reader can count from what a state publishes: a key of KINDS, or None when we found nothing."""
    found = {k for k, _, _ in entry["publishes"]}
    return next((k for k in KINDS if k in found), None)


def place(entry):
    """A state's name as it reads inside a sentence: "Ohio", "the District of Columbia"."""
    return ("the " if entry["name"].startswith("District") else "") + entry["name"]
