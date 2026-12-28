"""What to put in a complaint, problem by problem.

Two to four short general points for each problem page: the numbers and dates that identify the claim, what the
company did and what the person asked for, and the papers that show it. General information only. Nothing here
says what a policy covers or what anyone is owed.
"""

DAMAGE = ("The claim number and the date you found or reported the damage.",
          "What the company decided or offered, and what you asked for.")

TIPS = {
    "lowball-offer": (
        "The claim number and the date of the loss.",
        "The amount the company offered and the amount you asked for.",
        "What your figure is based on, such as repair estimates, receipts or prices for similar items.",
    ),
    "claim-delay": (
        "The claim number and the date the claim was made.",
        "Each date you asked for an answer, and what you were told.",
        "What is still unpaid or undecided.",
    ),
    "claim-denied": (
        "The claim number and the date of the denial.",
        "The reason the company gave. Attach the denial letter if you have it.",
        "The part of the policy you think applies, if you have found it, and papers that support the claim.",
    ),
    "claim-handling": (
        "The claim number and the date of each contact with the company.",
        "What you asked for and what answer, if any, you got.",
        "Copies of letters, emails or messages.",
    ),
    "adjuster-handling": (
        "The claim number and the adjuster's name or office, if you know it.",
        "The dates of visits, calls and messages, and what was said.",
        "What you asked the company to do, such as a second inspection or an answer in writing.",
    ),
    "fault-dispute": (
        "The claim number, and the date and place of the crash.",
        "What the company decided about fault, and when it told you.",
        "Anything that shows what happened, such as a police report, photos or witness statements.",
    ),
    "total-loss": (
        "The claim number, and the year, make, model and mileage of the vehicle.",
        "The value the company put on the vehicle and the value you asked for.",
        "What your figure is based on, such as prices of similar vehicles for sale near you and records of recent repairs.",
    ),
    "actual-cash-value": (
        "The claim number and what was damaged or lost.",
        "The value the company set and the value you asked for.",
        "The company's valuation report if you have it, and prices for similar items.",
    ),
    "diminished-value": (
        "The claim number, the date of the crash and which insurer the claim is against.",
        "The amount you asked for and the company's answer.",
        "What your amount is based on, such as an appraisal and the repair records.",
    ),
    "loss-of-use": (
        "The claim number and the dates you were without the vehicle.",
        "What the company paid or offered for a rental, and what you asked for.",
        "Rental receipts or price quotes.",
    ),
    "damage-dispute": (
        "The claim number and the date of the loss.",
        "Which damage the company accepted and which it did not.",
        "Photos, repair estimates or inspection reports that show the damage.",
    ),
    "storage-fees": (
        "The claim number and where the vehicle is stored.",
        "The dates storage began and ended, and the daily charge.",
        "What the company paid or offered, with the storage bill.",
    ),
    "shared-fault": (
        "The claim number and the date of the crash.",
        "The share of fault the company put on you, and how much it took off the payment.",
        "Anything that shows what happened, such as a police report or photos.",
    ),
    "aftermarket-parts": (
        "The claim number and the repair shop's estimate.",
        "Which parts the company would pay for, and which parts you or the shop asked for.",
        "The company's estimate, so the two can be compared line by line.",
    ),
    "labor-rate": (
        "The claim number and the repair shop's estimate.",
        "The hourly rate the shop charges and the rate the company would pay.",
        "The company's estimate, and the dates you asked it to explain the difference.",
    ),
    "repair-choice": (
        "The claim number and the shop you chose.",
        "What the company told you about using that shop, and when.",
        "Any letters, emails or messages about it.",
    ),
    "driver-not-cooperating": (
        "The claim number and the date of the crash.",
        "What the company told you about its own customer not answering, and when.",
        "The dates you asked for a decision, and the police report if there is one.",
    ),
    "driver-not-covered": (
        "The claim number and the date of the crash.",
        "The reason the company gave for saying the driver was not covered.",
        "Anything that shows who was driving and which policy applied, such as a police report.",
    ),
    "roof": (
        "The claim number, the date of the storm or other damage, and the age of the roof if you know it.",
        "What the company decided or offered, and what you asked for.",
        "Photos, a roofer's estimate and any inspection report.",
    ),
    "water-damage": DAMAGE + ("Photos, repair estimates and any plumber's or inspection report.",),
    "hail": DAMAGE + ("The date of the storm, with photos and repair estimates.",),
    "wind": DAMAGE + ("The date of the storm, with photos and repair estimates.",),
    "plumbing": DAMAGE + ("The plumber's report or bill, with photos of the leak and the damage.",),
    "deductible": (
        "The claim number and the deductible the company applied.",
        "The deductible you expected, and where your policy papers show it.",
        "The declarations page of the policy.",
    ),
    "appraisal": (
        "The claim number and the date you or the company asked for an appraisal.",
        "Where the appraisal stands, and any decision so far.",
        "Letters about the appraisal and any written award.",
    ),
    "depreciation": (
        "The claim number and the amount the company held back for depreciation.",
        "Whether the repairs are done, and the dates.",
        "Receipts or invoices for finished work, and the company's estimate.",
    ),
    "mold": DAMAGE + ("Photos, test or inspection reports and repair estimates.",),
    "foundation": DAMAGE + ("Photos, an engineer's or inspector's report if you have one, and repair estimates.",),
    "overhead-and-profit": (
        "The claim number and your contractor's estimate.",
        "Whether the company's estimate left out overhead and profit, and what it said about that.",
        "Both estimates, so the two can be compared.",
    ),
    "hurricane-beryl": DAMAGE + ("Photos, estimates and receipts for emergency repairs.",),
    "medical-necessity": (
        "The claim or reference number and the date of the service or request.",
        "The treatment or service that was denied, and the reason the plan gave.",
        "The denial letter, and any letter from your doctor about why the care was needed.",
    ),
    "prior-authorization": (
        "The reference number and the date approval was asked for.",
        "What was asked for, and the plan's answer or lack of one.",
        "Letters from the plan and from your doctor's office.",
    ),
    "balance-billing": (
        "The date of the service and who sent the bill.",
        "The amount billed, the amount the plan paid and the amount you were asked to pay.",
        "The bill and the plan's explanation of benefits.",
    ),
    "emergency-care": (
        "The claim number and the date of the emergency visit.",
        "What the plan paid or denied, and the reason it gave.",
        "The bill and the plan's explanation of benefits.",
    ),
    "cost-sharing": (
        "The claim number and the date of the service.",
        "The copay, deductible or coinsurance you were charged, and what you expected to pay.",
        "The explanation of benefits, and the page of the plan that sets out what you pay.",
    ),
    "network-access": (
        "The kind of care you needed and the dates you looked for it.",
        "The in-network providers you tried, and what happened.",
        "Any request you made to the plan for an exception, and its answer.",
    ),
    "provider-directory": (
        "The provider the plan listed and the date you checked the listing.",
        "What happened when you tried to use that provider.",
        "A copy or screenshot of the listing, and any bill that followed.",
    ),
    "prescriptions": (
        "The name of the drug and the date it was denied or delayed.",
        "The reason the plan or pharmacy gave.",
        "Letters from the plan and any note from your doctor.",
    ),
    "ground-ambulance": (
        "The date of the ride and the ambulance bill.",
        "The amount billed, the amount the plan paid and the amount left to you.",
        "The plan's explanation of benefits.",
    ),
    "air-ambulance": (
        "The date of the flight and the ambulance bill.",
        "The amount billed, the amount the plan paid and the amount left to you.",
        "The plan's explanation of benefits.",
    ),
    "cancer-care": (
        "The claim or reference number and the date of the service or request.",
        "What care was denied, delayed or paid short, and the reason given.",
        "Letters from the plan and from your doctor.",
    ),
    "mental-health": (
        "The claim or reference number and the dates of care.",
        "What was denied, limited or paid short, and the reason given.",
        "Letters from the plan and the explanation of benefits.",
    ),
    "lab-services": (
        "The claim number and the date of the lab work.",
        "The amount billed, the amount the plan paid and the reason for any denial.",
        "The lab's bill and the explanation of benefits.",
    ),
    "cash-value": (
        "The policy number and the date you asked about the cash value.",
        "The amount the company quoted or paid, and the amount you expected.",
        "Your latest yearly statement and any letters from the company.",
    ),
    "policy-service": (
        "The policy number and what you asked the company to do.",
        "The dates you asked, and what answer, if any, you got.",
        "Copies of forms, letters or messages you sent.",
    ),
    "premium-refund": (
        "The policy number and the date the policy ended or changed.",
        "The refund you expected, and what the company paid or said.",
        "Proof of what you paid, such as bank or card statements.",
    ),
    "premium-rating": (
        "The policy number, the old premium and the new one.",
        "The date of the change and the reason the company gave.",
        "The renewal notice or bill that shows the change.",
    ),
    "cancellation": (
        "The policy number and the date of the cancellation notice.",
        "The reason the company gave, and the date coverage ended.",
        "The notice, and proof of payment if the reason was a missed payment.",
    ),
    "non-renewal": (
        "The policy number and the date of the notice.",
        "The reason the company gave for not renewing.",
        "The notice itself.",
    ),
    "misrepresentation": (
        "The policy number and the date you bought the policy.",
        "What you were told the policy would do, and when you were told it.",
        "Sales papers, emails or notes from that time.",
    ),
}

# Where the same problem means something else in another line of insurance.
TIPS_BY_LINE = {
    ("home", "loss-of-use"): (
        "The claim number and the dates you could not live in the home.",
        "What the company paid or offered for living costs, and what you asked for.",
        "Receipts for lodging, meals and other extra costs.",
    ),
    ("health", "lowball-offer"): (
        "The claim number and the date of the service.",
        "The amount billed, the amount the plan paid and the amount you think it should have paid.",
        "The bill and the plan's explanation of benefits.",
    ),
    ("health", "claim-delay"): (
        "The claim number and the date the claim was sent to the plan.",
        "Each date you or your provider asked for an answer, and what you were told.",
        "What is still unpaid or undecided.",
    ),
    ("life", "claim-delay"): (
        "The policy number, the claim number if there is one and the date the claim was made.",
        "Each date you asked for an answer, and what you were told.",
        "What the company has asked you for, and the dates you sent it.",
    ),
    ("life", "claim-denied"): (
        "The policy number and the date of the denial.",
        "The reason the company gave. Attach the denial letter if you have it.",
        "The policy itself and any papers the company asked for.",
    ),
}


def tips(line_key, topic):
    return TIPS_BY_LINE.get((line_key, topic), TIPS[topic])
