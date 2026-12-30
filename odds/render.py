"""Renders every page of the site from the assembled state structures."""
import calendar
import csv
import hashlib
import html
import io
import json
import re
from collections import Counter, OrderedDict
from datetime import date
from pathlib import Path
from urllib.parse import urlencode, urlparse

from . import config, deadlines, directory
from . import es as writer_es      # the complaint writer's Spanish words; `es` alone is a state's Spanish block
from .config import FAMILIES_READ
from .config import (SMALL_SAMPLE, CELL_MIN, COMPANY_TITLE_MAX, CONTACT_EMAIL, FIND_DEFAULT, LICENSE_NAME, LICENSE_URL, LINES, SITE_NAME,
                     SITE_URL, TITLE_MAX, TOPICS, WHO_RUNS)
from .model import Tally, name_forms, name_key, pct, per_100k
from .shape import topic_label
from .tips import TIPS, tips

esc = html.escape

ABOUT = {
    "lowball-offer": "a settlement offer the person called too low",
    "claim-delay": "a delayed claim",
    "claim-denied": "a denied claim",
    "claim-handling": "poor claim service",
    "adjuster-handling": "an adjuster's handling of the claim",
    "fault-dispute": "a dispute over who was at fault",
    "total-loss": "a total loss",
    "actual-cash-value": "actual cash value",
    "diminished-value": "diminished value",
    "loss-of-use": "a rental car or loss of use",
    "damage-dispute": "a dispute over the damage",
    "storage-fees": "storage fees",
    "shared-fault": "a deduction for shared fault",
    "aftermarket-parts": "aftermarket parts",
    "labor-rate": "body shop labor rates",
    "repair-choice": "the choice of repair shop",
    "driver-not-cooperating": "an insured driver who would not cooperate with the insurer",
    "driver-not-covered": "a driver the policy did not cover",
    "roof": "a roof claim",
    "water-damage": "water damage",
    "hail": "hail damage",
    "wind": "wind damage",
    "plumbing": "a plumbing leak",
    "deductible": "a deductible",
    "appraisal": "the appraisal process",
    "depreciation": "depreciation",
    "mold": "mold",
    "foundation": "foundation damage",
    "overhead-and-profit": "contractor overhead and profit",
    "hurricane-beryl": "Hurricane Beryl",
    "medical-necessity": "whether care was medically necessary",
    "prior-authorization": "prior authorization",
    "balance-billing": "a balance bill",
    "emergency-care": "emergency care",
    "cost-sharing": "cost sharing or the out-of-pocket maximum",
    "network-access": "access to care in the plan's network",
    "provider-directory": "an inaccurate provider listing",
    "prescriptions": "prescription drugs or a pharmacy",
    "ground-ambulance": "a ground ambulance",
    "air-ambulance": "an air ambulance",
    "cancer-care": "cancer care",
    "mental-health": "mental health care",
    "lab-services": "lab services",
    "cash-value": "a policy's cash value",
    "policy-service": "service on the policy, including delays",
    "premium-refund": "a premium refund",
    "premium-rating": "premiums or how they were set",
    "cancellation": "a cancelled policy",
    "non-renewal": "a policy the company declined to renew",
    "misrepresentation": "a claim that the policy was misrepresented",
}
MAIL = f'<a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>'
# Everyday meanings of the words these pages use: (the part of the address after #, the word, what it means).
# Each is a general meaning, kept to a sentence or two. A policy or a law can define the word more narrowly.
WORDS_PEOPLE = [
    ("insurer", "Insurer", "The insurance company. On these pages a company goes by its legal name, the one printed on the policy."),
    ("policyholder", "Policyholder", "The person or business that bought the policy. Insurance papers also say the insured."),
    ("third-party", "Third party", "Someone who is not the company's customer but has a claim against that customer. After a "
     "crash, you are a third party to the other driver's insurer."),
    ("adjuster", "Adjuster", "The person who looks into a claim and works out what the insurer will pay. Most work for the "
     "insurer. A public adjuster is hired by the policyholder."),
    ("agent", "Agent", "A person or business that sells policies. These pages count complaints against insurers, not against agents."),
    ("county-mutual", "County mutual", "A kind of insurance company found in Texas. Many well-known auto insurers issue their "
     "Texas policies through one, so its name is the one on the policy."),
    ("lloyds", "Lloyds", "Another kind of insurance company in Texas, used by several large home insurers. It is not Lloyd's of London."),
    ("surplus-lines", "Surplus lines insurer", "An insurer that is not licensed in the state but may sell coverage that licensed "
     "companies do not offer. The policy carries a printed notice saying so."),
    ("self-funded", "Self-funded plan", "A health plan where the employer pays the medical bills itself, often with an insurance "
     "company handling the paperwork. State insurance departments do not regulate most of these plans."),
]
WORDS_CLAIM = [
    ("claim", "Claim", "A request to the insurer to pay under the policy."),
    ("premium", "Premium", "The price of the policy."),
    ("deductible", "Deductible", "The part of a covered loss that you pay yourself. The insurer pays the rest, up to the policy's limit."),
    ("declarations-page", "Declarations page", "The first page of a policy. It names the company and the people insured, and lists "
     "what is covered, the limits, the deductibles and the price."),
    ("liability", "Liability", "Legal responsibility for harm done to someone else. Liability coverage pays the other person when "
     "the policyholder is at fault."),
    ("actual-cash-value", "Actual cash value", "What the damaged property was worth just before the loss: the cost to replace "
     "it, less an amount for age and wear."),
    ("replacement-cost", "Replacement cost", "What it costs to repair or replace the property with new materials of the same "
     "kind, with nothing taken off for age and wear."),
    ("depreciation", "Depreciation", "The amount taken off for age and wear."),
    ("total-loss", "Total loss", "The insurer decides a car costs too much to repair for what it was worth, and pays its value "
     "instead of fixing it."),
    ("diminished-value", "Diminished value", "The drop in what a car would sell for after a crash, even when the repairs are done well."),
    ("loss-of-use", "Loss of use", "For a car, the cost of going without it while it is repaired or replaced, usually a rental. "
     "For a home, the extra cost of living somewhere else while it cannot be lived in."),
    ("appraisal", "Appraisal", "A step written into many policies for settling a disagreement over the amount of a loss. Each side "
     "names an appraiser, and the two name an umpire. An amount that two of the three agree on settles it."),
    ("prior-authorization", "Prior authorization", "A health plan's approval, needed before some care or medicine, for the plan to pay for it."),
    ("medical-necessity", "Medical necessity", "A health plan's judgment of whether care is needed for the patient's condition. "
     "Plans do not pay for care they judge not medically necessary."),
    ("balance-bill", "Balance bill", "A bill from a doctor or hospital for the difference between what it charged and what the plan paid."),
    ("cost-sharing", "Cost sharing", "The part of covered care that you pay: deductibles, copays and coinsurance. The out-of-pocket "
     "maximum is the most you pay in a plan year for covered care in the plan's network."),
    ("network", "Network", "The doctors, hospitals and pharmacies that have a contract with the health plan."),
    ("cancellation", "Cancellation", "The policy is ended before its term is over."),
    ("non-renewal", "Non-renewal", "The insurer declines to renew the policy when its term ends."),
    ("rescission", "Rescission", "The insurer treats the policy as if it had never been issued, usually because it says the "
     "application left something out or got it wrong."),
    ("cash-value", "Cash value", "Money that builds up inside some life insurance policies. The owner can borrow against it, or "
     "take it by giving up the policy."),
    ("annuity", "Annuity", "A contract with an insurance company that pays out income, often in retirement."),
]
WORDS_NUMBERS = [
    ("complaint", "Complaint", "A complaint about an insurer that a person, or someone acting for them, filed with the state insurance department."),
    ("closed", "Closed", "The department finished its work on the complaint. These pages count a complaint by the day it was closed."),
    ("share", "Share and points", "A share is a percentage of the complaints in a group. A point is the gap between two "
     "percentages: 46% is 4 points below 50%."),
    ("half-closed", "Half were closed within", "Put the complaints in order from fastest to slowest. The one in the middle took this "
     "many days, so half took that long or less and half took longer. The usual name for it is the median."),
    ("per-policy", "For every 100,000 policies", "The complaints the state confirmed in a year, divided by the company's active "
     "policies, times 100,000. It lets a small company be set beside a large one."),
    ("active-policies", "Active policies", "Policies in effect on the last day of the year. The state calls them policies in force."),
    ("four-years", "The newest four years", "The pages count complaints closed in the newest four years of each state's records. "
     "The four years move forward every week."),
    ("at-least-20", f"At least {CELL_MIN} complaints", f"A percentage is given only for a group of at least {CELL_MIN} complaints. With "
     "fewer, one complaint would move it too much."),
]
ABOUT_BY_LINE = {
    ("home", "loss-of-use"): "living expenses or loss of use",
    ("health", "lowball-offer"): "a claim payment the person called too low",
}
ASSETS = Path(__file__).resolve().parent.parent / "assets"       # the stylesheet and scripts every page links to
BASE_PATH = urlparse(SITE_URL).path.rstrip("/") + "/"     # "/" on its own domain, "/name/" under a project address
HOME_TOPICS = ["lowball-offer", "claim-delay", "claim-denied", "total-loss", "diminished-value", "loss-of-use",
               "fault-dispute", "storage-fees"]
HOT = """<script type="module">const h=self.claude?.hot,$=i=>document.getElementById(i),v=e=>/checkbox|radio/.test(e.type)?e.checked:e.value,was={},t={},L=new Promise(r=>addEventListener('DOMContentLoaded',r)).then(()=>document.querySelectorAll('input,textarea,select').forEach(e=>{if(/^[cr]|-o/.test(e.type)||!/[^a-z](file|select-m.*|pass(wd|words?|code|phrase|port)?|pwd|[a-z]*(secret|token)|(api|private)[\\W_]*keys?|cc(n.*)?|(credit|debit)?card(n.*)?|cv[vc]|security[\\W_]*(code|num.*)|ssn|iban|pin(code)?|t?otp|(account|routing)[\\W_]*n(um(ber)?|o)|one-time)[^a-z]/i.test(['',e.type,e.id,e.name,e.autocomplete,e.ariaLabel,e.placeholder,e.labels?.[0]?.textContent,''].join().replace(/[A-Z]+/g,c=>' '+c)))was[e.id]=v(e)}));let n=0;for(const x of['keydown','pointerdown'])addEventListener(x,e=>e.isTrusted&&(n=0),true);addEventListener('input',e=>{t[e.target.id]=1;h?.snapshot(()=>({_:Object.keys(t).filter(i=>i in was&&$(i)).map(i=>[i,was[i],v($(i))]),n:n+1}))},true);h?.ready(async d=>{await L;if((n=d.n|0)<9)d._?.forEach(([i,a,b])=>{const e=$(i),c=e&&v(e);if(e&&was[i]===a&&c!==b)if(b===!!b)e.click();else if(e.value=b,e.value!==b)e.value=c;else for(const x of['input','change'])e.dispatchEvent(new Event(x,{bubbles:true}))})})</script>"""


# ---------- formatting ----------
def pc(x):
    return "%d%%" % int(x + 0.5)


def num(n):
    return f"{n:,}"


def usd(x):
    return "$" + f"{int(x + 0.5):,}"


def rate_text(x):
    """A rate for every 100,000 policies, to one decimal. A rate that is not zero never prints as 0.0."""
    if x == 0:
        return "0"
    s = f"{x:,.1f}"
    if s != "0.0":
        return s
    return f"{x:.2f}" if x >= 0.005 else "under 0.01"


def counted(n, one, many=None):
    """'no complaints', '1 complaint', '2,481 complaints'."""
    return f"{num(n) if n else 'no'} {one if n == 1 else many or one + 's'}"


def spelled(n):
    """A count that opens a sentence: Two ... Nine, then figures."""
    return ("Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine")[n - 2] if 2 <= n <= 9 else num(n)


def long_date(d):
    return f"{d:%B} {d.day}, {d.year}"


def month_year(d):
    return f"{d:%B} {d.year}"


MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")


def fecha(d):
    """A date in Spanish: '23 de diciembre de 2026'."""
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def mes(d):
    """A month in Spanish: 'enero de 2023'."""
    return f"{MESES[d.month - 1]} de {d.year}"


# English words a Spanish reader meets on a complaint form and on this site, each with its Spanish meaning.
PALABRAS = [
    ("Complaint", "queja. Es lo que usted presenta ante el departamento de seguros del estado."),
    ("Claim", "reclamación. Es lo que usted le pide a la aseguradora que pague."),
    ("Claim number, policy number", "número de reclamación, número de póliza."),
    ("Adjuster", "ajustador, la persona que revisa el daño y calcula el pago."),
    ("Insurer, insurance company", "aseguradora, compañía de seguros."),
    ("Denied", "negada o rechazada."),
]


def window(st):
    return f"complaints closed {month_year(st['from'])} to {long_date(st['to'])}"


def about(line_key, topic):
    return ABOUT_BY_LINE.get((line_key, topic), ABOUT[topic])


def points(d):
    """A gap between two percentages, in whole points: '1 point', '6 points'."""
    return f"{abs(d)} {'point' if abs(d) == 1 else 'points'}"


def gap(p, base):
    """How one share stands against another, in the whole points the page prints: '6 points below', 'the same as'."""
    d = int(p + 0.5) - int(base + 0.5)
    return "the same as" if d == 0 else f"{points(d)} {'above' if d > 0 else 'below'}"


def ordinal(n):
    """1st, 2nd, 3rd, 4th ... 11th, 12th, 13th ... 21st."""
    if 10 <= n % 100 <= 20:
        return f"{n}th"
    return f"{n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def days_text(d):
    """A median number of days, as the whole number the pages print."""
    return counted(int(d + 0.5), "day")


MARK = ('<svg viewBox="0 0 64 64" aria-hidden="true"><rect width="64" height="64" rx="12" fill="#1757ac"/><g fill="none" '
        'stroke="#fff" stroke-width="5.5"><circle cx="22" cy="22" r="6.5"/><circle cx="42" cy="42" r="6.5"/></g>'
        '<path d="M44.5 15.5 19.5 48.5" stroke="#fff" stroke-width="6.5" stroke-linecap="round"/></svg>')


def fit(*candidates, limit=TITLE_MAX):
    """The first candidate short enough for a page title, or the shortest of them when none is."""
    for c in candidates:
        if len(c) <= limit:
            return c
    return min(candidates, key=len)


def known(co):
    """A company's name with the name people know it by, when the config gives one: 'Legal Name (Brand)'."""
    return f"{co['name']} ({co['brand']})" if co.get("brand") else co["name"]


def year_change(st, years):
    """One sentence setting the newest year with enough complaints against the year before it, or nothing.

    Both years need at least CELL_MIN complaints. `years` maps the year a complaint was closed to its Tally.
    """
    prim = st["primary"]
    enough = {y for y, t in years.items() if t.n >= CELL_MIN}
    if not enough or max(enough) - 1 not in enough:
        return ""
    y = max(enough)
    now, before = years[y], years[y - 1]
    d = int(now.rate(prim) + 0.5) - int(before.rate(prim) + 0.5)
    move = "the same as the" if d == 0 else f"{'up' if d > 0 else 'down'} {points(d)} from"
    so_far = " so far" if y == st["to"].year and (st["to"].month, st["to"].day) != (12, 31) else ""
    return (f"In {y}{so_far} the share was {pc(now.rate(prim))} of {counted(now.n, 'complaint')}, {move} "
            f"{pc(before.rate(prim))} of {num(before.n)} in {y - 1}.")


def stamped(name):
    """The address of a stylesheet or script with a mark of its content: 'site.css?v=1a2b3c4d'.

    A browser keeps these files for a while. The mark changes when the file does, so a page that needs a new style or
    script never runs with the old one. The preview page is a single file with no assets beside it, and is left alone.
    """
    try:
        return f"{name}?v={hashlib.sha256((ASSETS / name).read_bytes()).hexdigest()[:8]}"
    except OSError:
        return name


def moved(now, before):
    """The change from one count to a later one as a whole percentage with its sign. None when there was nothing before."""
    if not before:
        return None
    p = int(abs(now - before) * 100 / before + 0.5)
    return p if now >= before else -p


def moved_text(now, before):
    """The same change for a table cell: '+26%', '&minus;13%', '0%'. A dash when there was nothing before."""
    p = moved(now, before)
    if p is None:
        return "&ndash;"
    return "0%" if p == 0 else f"{'+' if p > 0 else '&minus;'}{abs(p)}%"


def more_or_fewer(now, before):
    """The same change in words that lead into what it is set against: '26% more than', '13% fewer than'."""
    p = moved(now, before)
    if now == before:
        return "the same number as"
    if not p:
        return "almost the same number as" if p == 0 else "more than"
    return f"{abs(p)}% {'more' if p > 0 else 'fewer'} than"


def up_or_down(now, before):
    """The same change after a name, in a list: 'up 26%', 'down 13%', 'unchanged'."""
    p = moved(now, before)
    return "unchanged" if not p else f"{'up' if p > 0 else 'down'} {abs(p)}%"


def days_cell(tally, lab):
    """Half of a group's complaints were closed within this many days. A dash for a group too small to say."""
    d = tally.median_days()
    if d is None or tally.timed() < CELL_MIN:
        return td("&ndash;", "num", "", lab)
    return td(days_text(d), "num", f"{d:g}", lab)


# ---------- components ----------
def meter(value, label, tip, ref=None):
    r = f'<span class="ref" style="left:{ref:.1f}%"></span>' if ref is not None else ""
    return (f'<span class="meter" tabindex="0" role="img" aria-label="{esc(label)}" data-tip="{esc(tip)}">'
            f'<span class="track"><span class="fill" style="width:{min(max(value, 0), 100):.1f}%"></span>{r}</span></span>')


def mrow(name, count, total, avg_rate=None, avg_label=""):
    v = pct(count, total)
    tip = f"{num(count)} of {num(total)} complaints" + (f" · {avg_label} {pc(avg_rate)}" if avg_rate is not None else "")
    return (f'<div class="mrow"><div class="mname">{esc(name)}</div><div>{meter(v, f"{name}: {pc(v)}", tip, avg_rate)}</div>'
            f'<div class="mval">{pc(v)}</div></div>')


def metric_list(st, tally, avg=None, avg_label=""):
    rows = [mrow(label, tally.m[k], tally.n, avg.rate(k) if avg else None, avg_label) for k, label in st["metrics"].items()]
    return '<div class="meters">' + "".join(rows) + "</div>"


def year_bars(panels, share=False):
    """A few values over a few years as bars: one panel for each line of insurance, one bar a year, its value beside it.

    `panels` is [(heading, [(label, value, text, tip)])]. Every panel is drawn to one scale, so the panels can be
    compared. A share out of 100 keeps the track behind its bar. A count or a number of days has no whole to be a
    part of, so its bar stands alone. Each bar carries its value as text, so the chart is also its own table.
    """
    top = max((v for _, rows in panels for _, v, _, _ in rows), default=0) or 1
    out = []
    for heading, rows in panels:
        bars = "".join(
            # the spaces between the three parts keep "2024" and "30 days" apart for anything that reads the page as text
            f'<div class="ybrow"><span class="yy">{esc(label)}</span> '
            f'<span class="meter{"" if share else " mag"}" tabindex="0" role="img" aria-label="{esc(heading)}, {esc(label)}: {esc(shown)}" '
            f'data-tip="{esc(tip)}"><span class="track"><span class="fill" style="width:{(v if share else v * 100 / top):.1f}%">'
            f'</span></span></span> <span class="yv">{esc(shown)}</span></div>' for label, v, shown, tip in rows)
        out.append(f'<div class="yb"><h3>{esc(heading)}</h3>{bars}</div>')
    pairs = " two" if len(panels) in (2, 4) else ""        # four panels sit two by two, not three and one
    return f'<div class="ybars{pairs}">' + "".join(out) + "</div>"


def small_note(n):
    """What a small sample means, in the plainest true terms: how far one complaint moves the share."""
    return f"Small sample: each complaint moves this figure by about {int(100 / n + 0.5)} points."


def tick_note(text):
    return f'<p class="note"><span class="key"></span>{esc(text)}</p>'


def td(inner, cls="", v=None, lab=None):
    attrs = (f' class="{cls}"' if cls else "") + (f' data-l="{esc(lab)}"' if lab else "")
    attrs += f' data-v="{esc(str(v))}"' if v is not None else ""
    return f"<td{attrs}>{inner}</td>"


def bar_td(count, total, lab, ref=None, ref_label=""):
    v = pct(count, total)
    tip = f"{num(count)} of {num(total)} complaints" + (f" · {ref_label} {pc(ref)}" if ref is not None else "")
    inner = f'<span class="cellbar">{meter(v, f"{pc(v)} {lab.lower()}", tip, ref)}<span class="v">{pc(v)}</span></span>'
    return td(inner, "bar", f"{v:.3f}", lab)


def tally_heads(st, first):
    prim = st["primary"]
    heads = [(first, "", "text"), ("Complaints", "num", "num"), (st["short"][prim], "", "num")]
    heads += [(st["short"][k], "num", "num") for k in st["metrics"] if k != prim]
    if prim == "money":
        heads.append(("Typical recovery", "num", "num"))
    return heads


def tally_cells(st, tally, ref=None, ref_label=""):
    prim = st["primary"]
    cells = [td(num(tally.n), "num few" if tally.n < SMALL_SAMPLE else "num", tally.n, "Complaints"),
             bar_td(tally.m[prim], tally.n, st["short"][prim], ref, ref_label)]
    for k in st["metrics"]:              # "x" marks the figures a phone folds away until the reader asks for them
        if k != prim:
            cells.append(td(pc(tally.rate(k)), "num x", f"{tally.rate(k):.3f}", st["short"][k]))
    if prim == "money":
        m = tally.money()
        ok = m and m["count"] >= 5
        cells.append(td(usd(m["median"]) if ok else "&ndash;", "num x", f"{m['median']:.2f}" if ok else 0, "Typical recovery"))
    return cells


def table(caption, heads, rows, sortable=False, tid="", first=None, cap=0):
    """`first` is (column, "asc" or "desc") when the rows do not start out sorted by the second column, largest first.
    `cap` is how many rows a phone shows before "Show all": for a list that arrives largest first, so the top ones show."""
    ths = []
    for label, cls, typ in heads:
        inner = f'<button type="button">{esc(label)}</button>' if sortable else esc(label)
        ths.append(f'<th{" class=" + chr(34) + cls + chr(34) if cls else ""} data-type="{typ}">{inner}</th>')
    attrs = (f' id="{tid}"' if tid else "") + (' class="sortable"' if sortable else "")
    if sortable and first:
        attrs += f' data-col="{first[0]}" data-dir="{first[1]}"'
    if cap:
        attrs += f' data-cap="{cap}"'
    body = "".join("<tr>" + "".join(r) + "</tr>" for r in rows)
    return (f'<div class="scroll"><table{attrs}><caption>{esc(caption)}</caption><thead><tr>{"".join(ths)}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def extra_facts(st, tally, avg=None):
    out = []
    if st["code"] == "tx":
        s = f"The state found the company in the wrong in {pc(tally.rate('confirmed'))} of them"
        out.append(s + (f", against {pc(avg.rate('confirmed'))} for all insurers." if avg else "."))
    else:
        m = tally.money()
        if m and m["count"] >= 5:
            out.append(f"Where money came back, the typical recovery was {usd(m['median'])}, and the recoveries added up to {usd(m['total'])}.")
        s = f"{st['name']} found {pc(tally.rate('justified'))} of them justified"
        out.append(s + (f", against {pc(avg.rate('justified'))} for all insurers." if avg else "."))
        out.append(overturned_text(st, tally, avg))
    d = tally.median_days()
    if d is not None:
        out.append(f"Half were closed within {days_text(d)} of being filed.")
    return " ".join(x for x in out if x)


def overturned_text(st, tally, avg=None):
    """Connecticut's two "overturned" shares in one sentence, so that neither can be taken for the other.

    The count is the same in both. One share is out of every complaint in the group. The other is out of only the
    complaints where the state recorded the company's position as upheld or overturned.
    """
    over, dec = tally.m["overturned"], tally.m["decided"]
    if dec < CELL_MIN or tally.n < CELL_MIN:
        return ""
    s = (f"{st['name']} recorded the company's position as overturned in {counted(over, 'complaint')}. That is "
         f"{pc(pct(over, tally.n))} of all {num(tally.n)} complaints, and {pc(pct(over, dec))} of the {num(dec)} where it "
         "recorded the position as either upheld or overturned.")
    if avg and avg.m["decided"] >= CELL_MIN:
        s += (f" For all insurers the two shares are {pc(avg.rate('overturned'))} and "
              f"{pc(pct(avg.m['overturned'], avg.m['decided']))}.")
    return s


BUILDER = """<div class="card" id="builder">
<p class="found" id="lb-found" hidden>A draft <span id="lb-found-what"></span> is saved on this device. <button type="button" class="linkish" id="lb-found-open">Open it</button> <button type="button" class="linkish" id="lb-found-drop">Delete it</button></p>
<div class="lb-in"><div class="form">
<div><label for="lb-state">Your state</label><select id="lb-state"></select></div>
<div><label for="lb-insurer">Insurance company</label><input type="text" id="lb-insurer" autocomplete="off"></div>
<div><label for="lb-claim">Claim number</label><input type="text" id="lb-claim" autocomplete="off"></div>
<div><label for="lb-role">You are</label><select id="lb-role"><option value="own">The company's policyholder</option><option value="third">Not its customer. It insures the other driver</option><option value="family">Filing for a family member</option></select></div>
<div><label for="lb-reported">Date you reported the claim</label><input type="date" id="lb-reported"></div>
<div><label for="lb-dol">Date of the loss or service (optional)</label><input type="date" id="lb-dol"></div>
<div class="wide"><span class="lab">What went wrong</span><div class="checks">
<label for="lb-p-delay"><input type="checkbox" id="lb-p-delay">The claim is taking too long</label>
<label for="lb-p-noresp"><input type="checkbox" id="lb-p-noresp">No one returns my calls or messages</label>
<label for="lb-p-low"><input type="checkbox" id="lb-p-low">The offer is too low</label>
<label for="lb-p-deny"><input type="checkbox" id="lb-p-deny">The claim was denied</label>
</div></div>
<div class="when-low"><label for="lb-offer">Their offer, if any</label><input type="text" id="lb-offer" inputmode="decimal" autocomplete="off"></div>
<div class="when-low"><label for="lb-mine">Your documented amount</label><input type="text" id="lb-mine" inputmode="decimal" autocomplete="off"></div>
<div class="wide"><label for="lb-details">Anything else the department should know (optional)</label><textarea id="lb-details"></textarea></div>
<div class="wide"><label for="lb-ask">What you want the company to do (optional)</label><textarea id="lb-ask"></textarea></div>
<div><label for="lb-name">Your name</label><input type="text" id="lb-name" autocomplete="name"></div>
<div><label for="lb-contact">Phone or email (optional)</label><input type="text" id="lb-contact" autocomplete="off"></div>
<div class="wide keep"><div class="checks one"><label for="lb-keep"><input type="checkbox" id="lb-keep">Keep this draft on this device</label></div>
<p class="hint">Off, nothing is kept when you leave this page. On, your answers stay in this browser until you clear them, so you can come back. Leave it off on a shared computer. <button type="button" class="linkish" id="lb-clear">Clear everything</button></p></div>
</div></div>
<div class="lb-side"><div class="out-head"><label class="lab" for="lb-out">Your complaint summary</label><div class="out-acts"><button class="btn solid" id="lb-copy" type="button">Copy summary</button><button class="btn" id="lb-print" type="button">Print or save as PDF</button></div></div>
<textarea id="lb-out" spellcheck="true" rows="16"></textarea>
<p class="hint" id="lb-count"></p>
<p class="hint" id="lb-blanks"></p>
<p class="hint" id="lb-edited" hidden>You changed the wording. Your answers above no longer rewrite it. <button type="button" class="linkish" id="lb-rebuild">Rebuild it from my answers</button></p>
<p class="hint" id="lb-status" role="status"></p>
<h3 class="have">What to have ready</h3>
<ul class="have" id="lb-have"></ul>
<p class="where" id="lb-where"></p></div>
<p class="note">Nothing you type here is sent anywhere. This page keeps it in your browser only, and loads no advertising and no visit counter. The summary is a draft for you to check and change. It is not legal advice and is not a substitute for the advice of an attorney.</p>
<pre id="lb-paper" aria-hidden="true"></pre>
</div>"""

# Wherever figures from two states stand side by side. The states do not record the same thing, so a higher figure in
# one is not a better result than a lower figure in the other.
APART = ("Each state records its own thing, so a figure from one state cannot be set against a figure from another. "
         "Compare insurers within a state.")
# The claim deadline check carries this notice at the top of the tool and again beside the result. Keep the words as they are.
DEADLINE_NOTICE = ("This tool gives general information about deadlines in Texas law. It is not legal advice and is not a "
                   "substitute for the advice of an attorney.")
PAID_LINK = f"{SITE_NAME} may be paid when you ask for quotes through this link. That does not change any figure on this site."
ADSENSE_SCRIPT = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js"
GOOGLE_PARTNER_SITES = "https://policies.google.com/technologies/partner-sites"     # how Google uses data from sites that use its services
GOOGLE_AD_SETTINGS = "https://adssettings.google.com/"
GOOGLE_TAG_SCRIPT = "https://www.googletagmanager.com/gtm.js"
GOOGLE_ANALYTICS_OPTOUT = "https://tools.google.com/dlpage/gaoptout"       # Google's browser add-on that stops Analytics counting a visitor
# Where a visitor has to agree before a site may set cookies that count visits: the European Economic Area, the United
# Kingdom and Switzerland. Nobody is asked, so nobody there is to be cookied. The page decides this itself, from the
# time zone the visitor's device is set to, before Google's tag loads: a European time zone, or none that can be read,
# and the tag is told to set no cookies. The list takes in every zone under Europe/ and the European zones filed
# elsewhere (the Atlantic islands, Cyprus, Ceuta, Svalbard and the French overseas departments).
#
# Google's own way, a default tied to a list of regions, is not used. On December 28, 2026 it was seen to hold back
# cookies from any visitor whose region Google could not place, wherever they were, so real visits went uncounted.
CONSENT_BY_ZONE = (
    "(function(){var z='';try{z=Intl.DateTimeFormat().resolvedOptions().timeZone||''}catch(e){}"
    "if(!z||/^(Europe\\/|Atlantic\\/(Azores|Canary|Faroe|Madeira|Reykjavik)|Arctic\\/Longyearbyen|Asia\\/(Nicosia|Famagusta)|"
    "Africa\\/Ceuta|America\\/(Cayenne|Guadeloupe|Marigot|Martinique|St_Barthelemy)|Indian\\/(Mayotte|Reunion))/.test(z))"
    "gtag('consent', 'default', {'ad_storage': 'denied', 'ad_user_data': 'denied', 'ad_personalization': 'denied', "
    "'analytics_storage': 'denied'});})();")

# The not-found page mends an address that arrived damaged, and sends the visitor on to the page that was meant.
# Seen in the visit counts on December 30, 2026: every "Page not found" view was one real page with the tail of a
# Google Alerts link glued on with "&" where "?" belongs (/texas/auto-insurance/<company>/&ct=ga&cd=...), which is
# what mail and feed programs do when they unwrap such a link carelessly. The script, which runs before anything
# else on the page:
#   - cuts the address at the first "&" (or a "?" or "#" that arrived in its encoded form), since no page of this
#     site has one in its path;
#   - drops what a sentence leaves behind a link (a full stop, a comma, a closing bracket or quote, a space);
#   - joins doubled slashes and puts capitals in lower case, as every page path here is.
# It goes only if that changed something, and only to an address made of lower-case letters, digits, dots, hyphens
# and single slashes on this same site, so it cannot be used to send anyone elsewhere. A mended address that is
# also missing shows the not-found page as before: mending it twice gives the same address, so there is no loop.
# The rest of the page is then read into a <template>, where nothing runs: no visit is counted for the damaged
# address and nothing is drawn. A visit that came from a Google Alerts link says so, which the counts would
# otherwise file under "direct".
RECOVER = (
    "(function(l,d){var p=l.pathname,m=/^(.*?)(?:&|%26|%3F|%23)(.*)$/i.exec(p),"
    "c=(m?m[1]:p).replace(/(?:%(?:20|22|27|29|2C|3E|5D|7D|C2%A0|E2%80%9[9D])|[.,;:!)\\]}>'\"*])+$/i,'')"
    ".replace(/\\/{2,}/g,'/').toLowerCase(),q=l.search;"
    "if(c===p||!/^\\/(?:[a-z0-9._-]+\\/)*[a-z0-9._-]*$/.test(c))return;"
    "if(m&&/(?:^|&|%26)(?:ct=ga|source=alertsmail)(?:&|%26|$)/i.test(m[2])&&!/[?&]utm_source=/.test(q))"
    "q+=(q?'&':'?')+'utm_source=google_alerts&utm_medium=referral';"
    "d.write('<template>');l.replace(l.origin+c+q+l.hash);})(location,document);")


def span(rule):
    """A time limit in words: '15 days', '15 business days'."""
    return f"{rule['count']} {'business days' if rule['kind'] == 'business' else 'days'}"


STEPS = """<ol class="steps">
<li><span>Find your claim number and the company's full name. Both are on the adjuster's letter, or on the first page of your policy, which lists what is covered (the declarations page).</span></li>
<li><span>Write down dates: when you reported the claim, when you last asked for an answer, and what you were told.</span></li>
<li><span>Fill in the summary and copy it into your state insurance department's complaint form. The department forwards your complaint to the company and reviews its response.</span></li>
</ol>"""


class Site:
    def __init__(self, states, built, preview=False, previous=None):
        self.states = states
        self.built = built
        self.preview = preview
        self.pages = {}
        self.paths = []
        # What was published last time: page path -> {"print": a fingerprint of its content, "date": the day it last
        # changed}. A page whose content is the same keeps its date in the sitemap. Nothing given: every page is new.
        self.previous = previous or {}
        self.changed = []           # the paths whose content differs from last time, filled in by build()
        self._ranked = {}           # (state, line) -> the insurers big enough to rank
        self._title_names = {}      # state -> company name -> the forms of it a page title may use
        self._pairs = {}            # state -> the pairs of insurers set side by side
        # The revenue switches, read from the config when the site is built. Empty means off, and nothing is added.
        self.adsense = (config.ADSENSE_CLIENT or "").strip()
        if self.adsense and not re.fullmatch(r"ca-pub-\d{10,20}", self.adsense):
            raise ValueError(f"ADSENSE_CLIENT must look like ca-pub-1234567890123456, not {self.adsense!r}")
        self.quote_links = {key: url.strip() for key, url in (config.QUOTE_LINKS or {}).items() if url and url.strip()}
        for key, url in self.quote_links.items():
            if key not in LINES or not re.fullmatch(r"https://[^\s\"'<>]+", url):
                raise ValueError(f"QUOTE_LINKS: {key!r} must be a line of insurance and its value an https address, not {url!r}")
        self.paid = bool(self.adsense or self.quote_links) and not preview
        # The visit counter, read from the config the same way. Empty means no tag on any page.
        self.google_tag = (config.GOOGLE_TAG or "").strip()
        if self.google_tag and not re.fullmatch(r"(GTM|GT|G)-[A-Z0-9]{4,14}", self.google_tag):
            raise ValueError(f"GOOGLE_TAG must look like GTM-ABC1234, not {self.google_tag!r}")

    # ---------- paths and links ----------
    @staticmethod
    def p_state(st):
        return f"{st['slug']}/"

    @staticmethod
    def p_line(st, ln):
        return f"{st['slug']}/{ln['slug']}/"

    @staticmethod
    def p_company(st, ln, co):
        return f"{st['slug']}/{ln['slug']}/{co['slug']}/"

    @staticmethod
    def p_topic(st, ln, topic):
        return f"{st['slug']}/{ln['slug']}/problems/{topic}/"

    @staticmethod
    def p_rank(st, ln):
        return f"{st['slug']}/{ln['slug']}/rankings/"

    @staticmethod
    def p_rates(st, ln):
        return f"{st['slug']}/{ln['slug']}/complaint-rates/"

    @staticmethod
    def p_family(st, fam):
        return f"{st['slug']}/{fam['slug']}/"

    @staticmethod
    def p_review(st, year):
        return f"{st['slug']}/{year}/"

    @staticmethod
    def p_works(st):
        return f"{st['slug']}/does-a-complaint-work/"

    @staticmethod
    def p_time(st):
        return f"{st['slug']}/how-long-does-a-complaint-take/"

    @staticmethod
    def p_after(st):
        return f"{st['slug']}/what-happens-after-you-file/"

    @staticmethod
    def p_deadline(st):
        """The claim deadline check of a state that has one, or None."""
        tool = st.get("deadlines")
        return f"{st['slug']}/{tool['slug']}/" if tool else None

    def third(self, st):
        """What the page on complaints against another driver's insurer is built from, or None for a state without one.

        Returns (the page's settings, the line of insurance, the tally of complaints from third parties, the tally of
        complaints from policyholders). A state gets the page when its records say who filed and both groups are big enough.
        """
        cfg = st.get("third_party")
        ln = st["lines"].get(cfg["line"]) if cfg else None
        if not ln:
            return None
        other, own = ln["segments"].get(cfg["segment"]), ln["segments"].get(cfg["own"])
        if not other or not own or min(other.n, own.n) < st["min_topic_page"]:
            return None
        return cfg, ln, other, own

    def p_third(self, st):
        return f"{st['slug']}/{st['third_party']['slug']}/" if self.third(st) else None

    @staticmethod
    def third_question(st):
        return f"Can you file a complaint against the other driver's insurance in {st['name']}?"

    def third_answer(self, st):
        """One sentence on complaints against another driver's insurer: (question, answer, words for the link, the page)."""
        cfg, ln, T, O = self.third(st)
        prim = st["primary"]
        said = (f"Yes: the {st['regulator']} closed {num(T.n)} {ln['adj']} insurance complaints from people claiming against "
                f"someone else's insurer, and {pc(T.rate(prim))} of them {st['primary_phrase']}, against {pc(O.rate(prim))} of the "
                f"{num(O.n)} from policyholders.")
        return self.third_question(st), said, "See them by problem and by insurer", self.p_third(st)

    def asked(self, st):
        """Every question page of a state: the three each state has, the ones only some states have, then who and what."""
        return (self.questions(st) + ([(self.third_question(st), self.p_third(st))] if self.p_third(st) else [])
                + ([(self.most_question(st), self.p_most(st))] if self.has_most(st) else [])
                + ([(self.common_question(st), self.p_common(st))] if self.has_common(st) else []))

    def has_most(self, st):
        """A list of who draws the most complaints needs at least three insurers to be a list."""
        return not self.preview and len(self.insurers_by_count(st)) >= 3

    def has_common(self, st):
        """The same for the most common problems: at least one line with three problems to set side by side."""
        return not self.preview and any(len(ln["topics"]) >= 3 for ln in st["lines"].values())

    @staticmethod
    def p_most(st):
        return f"{st['slug']}/most-complaints/"

    @staticmethod
    def p_common(st):
        return f"{st['slug']}/most-common-complaints/"

    @staticmethod
    def most_question(st):
        return f"Which insurance companies get the most complaints in {st['name']}?"

    @staticmethod
    def common_question(st):
        return f"What are the most common insurance complaints in {st['name']}?"

    def short_co(self, st, co):
        """A company in the fewest words that still point at it: the name its policies are sold under, or its shortest clear name."""
        close, loose = self.title_names(st)[co["name"]]
        return co.get("brand") or min(close + loose, key=len)

    def most_named(self, cur, st, ln):
        """One sentence naming the three companies of a line with the most complaints, and why a count is not a grade."""
        top = ln["companies"][:3]
        names = [f"{self.a(cur, self.p_company(st, ln, co), esc(known(co)))} ({num(co['all'].n)})" for co in top]
        more = (" " + self.rates_link(cur, st, ln, "See complaints per policy") + "." if ln.get("rates") else "")
        return (f"The most complaints named {names[0]}, {names[1]} and {names[2]}. A company that insures more people "
                f"draws more complaints, so a count is not a grade.{more}")

    # ---------- two insurers side by side ----------
    def compare_pairs(self, st):
        """The pairs of insurers set side by side: in each line, every two of the four insurers with the most complaints.

        Only insurers that sell through several companies have a page that adds them up, so only those are paired.
        The larger of the two comes first. Each pair is listed once, however many lines put it there.
        """
        found = self._pairs.get(st["code"])
        if found is None:
            found = {}
            for key in st["lines"]:
                top = sorted((f for f in st.get("families", ()) if key in f["lines"] and f["lines"][key]["all"].n >= 100),
                             key=lambda f: (-f["lines"][key]["all"].n, f["name"]))[:4]
                for i, one in enumerate(top):
                    for other in top[i + 1:]:
                        a, b = sorted((one, other), key=lambda f: (-f["all"].n, f["name"]))
                        found[(a["slug"], b["slug"])] = (a, b)
            found = self._pairs[st["code"]] = [] if self.preview else list(found.values())
        return found

    @staticmethod
    def p_compare(st, a, b):
        return f"{st['slug']}/compare/{a['slug']}-vs-{b['slug']}/"

    def compare_links(self, cur, st, fam=None):
        """Links to the side-by-side pages: the ones an insurer is in, or all of a state's. Nothing when there are none."""
        pairs = [(a, b) for a, b in self.compare_pairs(st) if fam is None or fam in (a, b)]
        pairs = [(a, b) for a, b in pairs if self.p_compare(st, a, b) != cur]
        if not pairs:
            return ""
        return ('<p class="famrow"><b>Side by side</b> '
                + " · ".join(self.a(cur, self.p_compare(st, a, b), esc(f"{a['name']} vs {b['name']}")) for a, b in pairs) + "</p>")

    def compare_page(self, st, a, b):
        """Two insurers' complaints set side by side for each type of insurance both sell, with every insurer beside them."""
        cur = self.p_compare(st, a, b)
        state, prim, reg = st["name"], st["primary"], st["regulator"]
        shared = [ln for key, ln in st["lines"].items()
                  if key in a["lines"] and key in b["lines"] and min(a["lines"][key]["all"].n, b["lines"][key]["all"].n) >= CELL_MIN]
        if not shared:
            return
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {window(st)}</p><h1>{esc(a["name"])} vs {esc(b["name"])} in {esc(state)}</h1>'
            f'<p class="lead">The {esc(reg)} closed <b>{num(a["all"].n)}</b> complaints against the {num(a["count"])} {esc(a["name"])} '
            f'companies and <b>{num(b["all"].n)}</b> against the {num(b["count"])} {esc(b["name"])} companies between '
            f'{month_year(st["from"])} and {long_date(st["to"])}. This page sets the two side by side.</p>'
            '<p class="lead">It does not say which is better. An insurer with more customers draws more complaints, and the '
            "records show how complaints ended, not why.</p></section>"]

        def problem(topics, total):
            found = [(t, x) for t, x in topics.items() if x.n >= CELL_MIN]
            if not found:
                return "&ndash;", ""
            t, x = max(found, key=lambda kv: kv[1].n)
            return f"{esc(topic_label(ln['key'], t))}, {pc(pct(x.n, total))}", t

        for ln in shared:
            pa, pb, A = a["lines"][ln["key"]], b["lines"][ln["key"]], ln["all"]
            cols = [(a["name"], pa["all"], pa["topics"]), (b["name"], pb["all"], pb["topics"]), (f"All {ln['adj']} insurers", A, ln["topics"])]
            heads = [("Measure", "", "text")] + [(name, "num", "num") for name, _, _ in cols]
            rows = [[td("Complaints", "name", "0")] + [td(num(t.n), "num", t.n, name) for name, t, _ in cols]]
            for k, label in st["metrics"].items():
                rows.append([td(esc(label), "name", label)] + [td(pc(t.rate(k)), "num", f"{t.rate(k):.3f}", name) for name, t, _ in cols])
            rows.append([td("Half closed within", "name", "days")] + [days_cell(t, name) for name, t, _ in cols])
            rows.append([td("Problem named most often", "name", "problem")]
                        + [td(problem(topics, t.n)[0], "num words-ok", "", name) for name, t, topics in cols])
            d = int(pa["all"].rate(prim) + 0.5) - int(pb["all"].rate(prim) + 0.5)
            said = (f"{pc(pa['all'].rate(prim))} of the {esc(a['name'])} complaints {st['primary_phrase']}, and "
                    f"{pc(pb['all'].rate(prim))} of the {esc(b['name'])} complaints. "
                    + ("The two shares are the same." if d == 0 else f"The gap is {points(d)}.")
                    + f" For all {ln['adj']} insurers in {esc(state)} the share is {pc(A.rate(prim))}.")
            body.append(f'<section class="sec"><h2>{esc(ln["name"])}</h2><p class="lead">{said}</p>'
                        + table(f"{a['name']} and {b['name']} · {state} · {ln['name']}", heads, rows)
                        + '<p class="more">' + self.a(cur, self.p_family(st, a), f"{a['name']}: company by company") + " · "
                        + self.a(cur, self.p_family(st, b), f"{b['name']}: company by company")
                        + (" · " + self.rates_link(cur, st, ln, f"{state} {ln['adj']} insurers by complaints per policy") if ln.get("rates") else "")
                        + "</p></section>")
        body.append('<section class="sec"><h2>How to read this page</h2><div class="prose"><ul>'
                    "<li>A count rises with the number of people a company insures. The shares do not depend on size.</li>"
                    f"<li>Each insurer is its companies added up: the {num(a['count'])} {esc(a['name'])} companies and the "
                    f"{num(b['count'])} {esc(b['name'])} companies in the state's records. "
                    + self.a(cur, self.p_family(st, a), f"The {a['name']} companies") + " · "
                    + self.a(cur, self.p_family(st, b), f"The {b['name']} companies") + ".</li>"
                    "<li>A complaint that names two companies is counted for each.</li>"
                    "<li>A complaint that ended with payment does not prove the complaint caused the payment. Past complaints "
                    "do not predict how a claim of yours will go.</li>"
                    f'<li>{self.a(cur, "words/", "What the words mean")} · {self.a(cur, "method/", "Definitions, sources and limits")}.</li>'
                    "</ul></div></section>")
        others = self.compare_links(cur, st, a) + self.compare_links(cur, st, b)
        if others:
            body.append(f'<section class="sec"><h2>More side by side</h2>{others}</section>')
        body.append(self.source_note(cur, st))
        title = fit(f"{a['name']} vs {b['name']}: {state} insurance complaints compared", f"{a['name']} vs {b['name']}: {state} complaints compared",
                    f"{a['name']} vs {b['name']} complaints, {state}")
        by_line = "; ".join(f"{ln['adj']} {pc(a['lines'][ln['key']]['all'].rate(prim))} against {pc(b['lines'][ln['key']]['all'].rate(prim))}"
                            for ln in shared[:3])
        desc = (f"{a['name']}: {num(a['all'].n)} complaints. {b['name']}: {num(b['all'].n)}. {st['title_phrase'].capitalize()}: {by_line}. "
                f"From the {reg}'s records.")
        self.emit(cur, title, desc, "\n".join(body), [(state, self.p_state(st)), (f"{a['name']} vs {b['name']}", cur)], st=st)

    def insurers_by_count(self, st):
        """A state's insurers with their complaints added up over every type of insurance, largest first.

        An insurer that sells through several companies counts once, as those companies together. Any other company
        counts by itself. Each is (name, a note on how it was counted, complaints, the page to open).
        """
        out = [(fam["name"], f"{fam['count']} companies, added up", fam["all"].n, self.p_family(st, fam)) for fam in st.get("families", ())]
        alone = {}
        for ln in st["lines"].values():
            for co in ln["companies"]:
                if co.get("family"):
                    continue
                label = f"{co['brand']} ({co['name']})" if co.get("brand") else co["name"]      # the name people know comes first
                e = alone.setdefault(co["name"], {"n": 0, "best": 0, "to": "", "label": label})
                e["n"] += co["all"].n
                if co["all"].n > e["best"]:
                    e["best"], e["to"] = co["all"].n, self.p_company(st, ln, co)
        out += [(e["label"], "one company", e["n"], e["to"]) for e in alone.values()]
        return sorted(out, key=lambda x: (-x[2], x[0]))

    def most_answer(self, st):
        """The question of who draws the most complaints, answered in a sentence: (question, answer, words for the link, the page)."""
        top = self.insurers_by_count(st)[:3]
        said = (f"Added up over every type of insurance, {top[0][0]} drew the most, {num(top[0][2])} complaints closed since "
                f"{month_year(st['from'])}, ahead of {top[1][0]} ({num(top[1][2])}) and {top[2][0]} ({num(top[2][2])}), though a "
                "bigger insurer draws more complaints.")
        return self.most_question(st), said, "See the lists by type of insurance", self.p_most(st)

    def common_answer(self, st):
        """The most common complaint of each line, in a sentence: (question, answer, words for the link, the page)."""
        parts = []
        for ln in st["lines"].values():
            if ln["topics"]:
                t, tally = max(ln["topics"].items(), key=lambda kv: kv[1].n)
                parts.append(f"{ln['adj']} insurance, {topic_label(ln['key'], t).lower()} ({pc(pct(tally.n, ln['all'].n))} of complaints)")
        said = "The problem named most often, by type of insurance: " + "; ".join(parts) + "."
        return self.common_question(st), said, "See the most common problems and how they ended", self.p_common(st)

    def most_page(self, st):
        """Which insurers draw the most complaints: added up by insurer, then company by company for each line."""
        cur = self.p_most(st)
        state, prim, reg = st["name"], st["primary"], st["regulator"]
        question, answer = self.most_answer(st)[:2]
        ranked = self.insurers_by_count(st)[:15]
        rated = [ln for ln in st["lines"].values() if ln.get("rates")]
        fair = ("An insurer with more customers draws more complaints, so these lists show size as much as service. "
                + (f"For {' and '.join(ln['adj'] for ln in rated)} insurance the state also publishes how many policies each "
                   "company has, which lets a small insurer be set beside a large one: "
                   + " · ".join(self.rates_link(cur, st, ln, f"{state} {ln['adj']} insurers by complaints per policy") for ln in rated) + "."
                   if rated else "The state does not publish how many policies each company has, so these counts cannot be set against size."))
        rows = [[td(f"{i}", "num", i, "Place"), td(self.a(cur, to, esc(name)), "name", name), td(num(n), "num", n, "Complaints"),
                 td(esc(how), "", how, "How it is counted")] for i, (name, how, n, to) in enumerate(ranked, 1)]
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {window(st)}</p><h1>{esc(question)}</h1>'
            f'<p class="lead">{esc(answer)}</p><p class="lead">{fair}</p></section>',
            '<section class="sec"><h2>By insurer, every type of insurance together</h2>'
            '<p class="sub">A well-known insurer often sells through several companies. Here each insurer is counted once, with '
            f"its companies added up. The {len(ranked)} with the most complaints.</p>"
            + table(f"{state} · insurers by complaints · {window(st)}",
                    [("Place", "num", "num"), ("Insurer", "", "text"), ("Complaints", "num", "num"), ("How it is counted", "", "text")], rows)
            + self.compare_links(cur, st) + "</section>"]
        for ln in st["lines"].values():
            A = ln["all"]
            rows = [[self.co_td(cur, st, ln, co)] + tally_cells(st, co["all"], A.rate(prim), f"{state} average") for co in ln["companies"][:10]]
            if len(rows) < 3:
                continue
            body.append(f'<section class="sec"><h2>{esc(ln["name"])}: the companies with the most complaints</h2>'
                        f'<p class="sub">Company by company, as the state lists them. {num(A.n)} {ln["adj"]} insurance complaints in all.</p>'
                        + table(f"{state} · {ln['name']} · the {len(rows)} companies with the most complaints", tally_heads(st, "Company"), rows)
                        + tick_note(f"Dashed line: all {ln['adj']} insurers in {state}.")
                        + '<p class="more">' + self.a(cur, self.p_line(st, ln), f"All {len(ln['companies'])} {ln['adj']} insurers")
                        + (" · " + self.a(cur, self.p_rank(st, ln), "Ranked by how complaints ended") if self.rank_group(st, ln) else "")
                        + "</p></section>")
        body.append('<section class="sec"><h2>How to read these lists</h2><div class="prose"><ul>'
                    "<li>A count is not a grade. It rises with the number of people a company insures.</li>"
                    "<li>The share beside each count says how the complaints ended, which does not depend on size.</li>"
                    "<li>A complaint that names two companies is counted for each of them.</li>"
                    f"<li>In the list by insurer, a company that stands alone is counted over each type of insurance where it has at "
                    f"least {st['min_company']} complaints. An insurer with several companies is counted over all of them.</li>"
                    f"<li>These are complaints the {esc(reg)} closed. Complaints made only to the company are not in the records.</li>"
                    f'<li>{self.a(cur, "method/", "Definitions, sources and limits")}.</li></ul></div></section>')
        body.append(self.more_questions(cur, st))
        body.append(self.source_note(cur, st))
        top = ", ".join(f"{name} {num(n)}" for name, _, n, _ in ranked[:3])
        desc = f"Counted from the {reg}'s records since {month_year(st['from'])}: {top}. By insurer and by type of insurance."
        self.emit(cur, fit(question, f"Insurance companies with the most complaints in {state}"), desc, "\n".join(body),
                  [(state, self.p_state(st)), ("Most complaints", cur)], st=st)

    def common_page(self, st):
        """What people complain about most: the problems named most often in each line, and how those complaints ended."""
        cur = self.p_common(st)
        state = st["name"]
        question, answer = self.common_answer(st)[:2]
        body = [f'<section class="head"><p class="kicker">{esc(state)} · {window(st)}</p><h1>{esc(question)}</h1>'
                f'<p class="lead">{esc(answer)}</p>'
                '<p class="lead">One complaint can be about more than one problem, so the shares add up to more than 100%.</p></section>']
        for ln in st["lines"].values():
            order = sorted(ln["topics"], key=lambda t: -ln["topics"][t].n)[:8]
            by_topic = {topic_label(ln["key"], t): i for i, t in enumerate(order)}
            rows = self.topic_rows(cur, st, ln, {t: ln["topics"][t] for t in order}, ln["topics"], f"all {ln['adj']} complaints")
            rows.sort(key=lambda r: by_topic[html.unescape(re.search(r'data-v="([^"]*)"', r[0]).group(1))])
            if len(rows) < 3:
                continue
            body.append(f'<section class="sec"><h2>{esc(ln["name"])}</h2>'
                        f'<p class="sub">The {spelled(len(rows)).lower()} problems named most often in {num(ln["all"].n)} {ln["adj"]} '
                        "insurance complaints, and how those complaints ended.</p>"
                        + table(f"{state} · {ln['name']} · the problems named most often", tally_heads(st, "Problem or claim type"), rows)
                        + '<p class="more">' + self.a(cur, self.p_line(st, ln), f"Every {ln['adj']} problem, and every insurer") + "</p></section>")
        body.append('<section class="sec"><h2>How to read these lists</h2><div class="prose"><ul>'
                    "<li>The problems are the state's own labels for what a complaint was about, grouped under plain names.</li>"
                    f"<li>The share beside each count is the share of those complaints that {st['primary_phrase']}.</li>"
                    "<li>The records show how a complaint ended, not why.</li>"
                    f'<li>{self.a(cur, "words/", "What the words mean")} · {self.a(cur, "method/", "Definitions, sources and limits")}.</li>'
                    "</ul></div></section>")
        body.append(self.more_questions(cur, st))
        body.append(self.source_note(cur, st))
        desc = (f"The problems people named most often in complaints to the {st['regulator']} since {month_year(st['from'])}, "
                "for each type of insurance, and how those complaints ended.")
        self.emit(cur, fit(question, f"The most common insurance complaints in {state}"), desc, "\n".join(body),
                  [(state, self.p_state(st)), ("Most common complaints", cur)], st=st)

    def questions(self, st):
        """A state's three question pages: (the question, its path)."""
        return [(f"Does filing a complaint with the {st['regulator']} work?", self.p_works(st)),
                (f"How long does a {st['name']} insurance complaint take?", self.p_time(st)),
                (f"What happens after you file a {st['name']} insurance complaint?", self.p_after(st))]

    def rank_group(self, st, ln):
        """Companies big enough to rank: twice the floor for a company page, and at least ten of them.

        Returns (the floor, the companies from the highest share to the lowest), or None when there are too few.
        """
        key = (st["code"], ln["key"])
        if key not in self._ranked:
            floor = st.get("rank_floor", st["min_company"] * 2)
            cos = [c for c in ln["companies"] if c["all"].n >= floor]
            cos.sort(key=lambda c: (-c["all"].rate(st["primary"]), c["name"]))
            self._ranked[key] = (floor, cos) if len(cos) >= 10 else None
        return self._ranked[key]

    def compared(self, st, ln):
        """The insurers a line's spread is read from: the ranked ones, or failing that every one with a page.

        Returns (the smallest number of complaints among them, the companies from the highest share to the lowest).
        """
        group = self.rank_group(st, ln)
        if group:
            return group
        cos = sorted(ln["companies"], key=lambda c: (-c["all"].rate(st["primary"]), c["name"]))
        return st["min_company"], cos

    def title_names(self, st):
        """For each company of a state, the forms of its name a page title may use: (close forms, looser forms).

        A short form must still point at one company. It is never used when two companies of the state would share
        it, or when it is down to two words and another company of the state begins with the same word, as
        "Allstate Insurance" would be beside the other Allstate companies.
        """
        names = self._title_names.get(st["code"])
        if names is None:
            forms = {co["name"]: name_forms(co["name"]) for ln in st["lines"].values() for co in ln["companies"]}
            shared = Counter(f for close, loose in forms.values() for f in close + loose)
            family = Counter(name.split()[0].lower() for name in forms)

            def clear(form):
                words = form.split()
                return shared[form] == 1 and not (len(words) == 2 and family[words[0].lower()] > 1)

            names = self._title_names[st["code"]] = {
                name: ([f for f in close if f == name or clear(f)], [f for f in loose if clear(f)])
                for name, (close, loose) in forms.items()}
        return names

    def company_title(self, st, ln, co):
        """The company, the word "complaints", the key figure, the state and the line.

        "Complaints" comes straight after the name, because that is what people type after an insurer's name. A
        company whose policies are sold under a better-known name leads with that name and gives its own in brackets,
        so the title says which company the complaints were against: "GEICO complaints (Government Employees)".
        The company's name is used in full when the title then stays within COMPANY_TITLE_MAX. If not, it loses its
        closing Inc. or Company, and last a closing Insurance. Past that the name alone is too long, and the title
        runs over.
        """
        state, adj, prim = st["name"], ln["adj"], st["primary"]
        brand = co.get("brand")
        close, loose = self.title_names(st)[co["name"]]
        if co["all"].n < CELL_MIN:          # too few complaints for a percentage
            aka = f" ({brand})" if brand else ""
            return fit(*[n + aka + t for t in (f": {state} {adj} insurance complaints", f": {state} {adj} complaints") for n in close + loose])
        tail = f": {pc(co['all'].rate(prim))} {st['title_phrase']}, {state} {adj}"
        heads = [f"{brand} complaints ({n})" if brand else f"{n} complaints" for n in close + loose]
        # Both names together can run far too long. Then the title keeps the one people search for, but only when no
        # other company of the line is sold under the same name, so that two pages never share a title.
        if brand and sum(1 for c in ln["companies"] if c.get("brand") == brand) == 1:
            heads.append(f"{brand} complaints")
        return fit(*[h + tail for h in heads], limit=COMPANY_TITLE_MAX)

    def co_td(self, cur, st, ln, co):
        """A table cell naming a company, linked to its page, with the name people know it by underneath."""
        name = self.a(cur, self.p_company(st, ln, co), esc(co["name"]))
        if co.get("brand"):
            name += f' <span class="aka-s">{esc(co["brand"])}</span>'
        return td(name, "name", co["name"])

    @staticmethod
    def rel(cur, to):
        return ("../" * cur.count("/") + to) or "./"

    def a(self, cur, to, text, cls=""):
        c = f' class="{cls}"' if cls else ""
        if self.preview:
            return f"<span{c}>{text}</span>"
        return f'<a{c} href="{self.rel(cur, to)}">{text}</a>'

    # ---------- every state ----------
    def on_site(self, entry):
        """The state of this site that an entry of the directory is, when the site counts its records. None otherwise."""
        return next((st for st in self.states if st["slug"] == entry["slug"]), None)

    def state_select(self, cur, first, ident=""):
        """A menu that goes to a state's page when the reader picks one. The page script shows it; without script
        it stays hidden, and the link to the list of states beside it does the same job."""
        with_records = [e for e in directory.DIRECTORY.values() if self.on_site(e)]
        opt = lambda e: f'<option value="{self.rel(cur, e["slug"] + "/")}">{esc(e["name"])}</option>'      # noqa: E731
        return (f'<select class="go"{" id=" + chr(34) + ident + chr(34) if ident else ""} aria-label="Go to a state" hidden>'
                f'<option value="" selected>{esc(first)}</option>'
                '<optgroup label="Complaint records counted here">' + "".join(opt(e) for e in with_records) + "</optgroup>"
                '<optgroup label="Every state">' + "".join(opt(e) for e in directory.DIRECTORY.values()) + "</optgroup></select>")

    def kinds_count(self):
        """How many of the departments publish what: (a record of every complaint, figures or files for each company,
        nothing for each company but its own yearly totals, nothing we found)."""
        entries = list(directory.DIRECTORY.values())
        kinds = [directory.kind(e) for e in entries]
        records = kinds.count("records")
        by_company = kinds.count("files") + kinds.count("index")
        totals_only = sum(1 for e, k in zip(entries, kinds) if k not in ("records", "files", "index") and e["totals"])
        return records, by_company, totals_only, len(entries) - records - by_company - totals_only

    def records_example(self, st):
        """One state's records in a sentence, for a page about a state that publishes none."""
        ln = next(iter(st["lines"].values()))
        said = f"In {st['name']}, {pc(ln['all'].rate(st['primary']))} of {ln['adj']} insurance complaints {st['primary_phrase']}."
        d = ln["all"].median_days()
        if d is not None:
            said += f" Half were closed within {days_text(d)} of being filed."
        return said

    def kept_from_view(self):
        """What the departments publish, counted, in two sentences."""
        records, by_company, totals_only, nothing = self.kinds_count()
        return (f"{spelled(records)} publish a record of every complaint, which is what it takes to count how complaints ended. "
                f"{spelled(by_company)} more publish complaint figures for each company. For {totals_only} we found only the "
                f"department's own yearly totals, and for {spelled(nothing).lower()} we found nothing.")

    def why_block(self, cur):
        """Why the records matter, in four plain points, each with a figure from the records themselves."""
        st0 = self.states[0]
        lines = list(st0["lines"].values())
        prim = st0["primary"]
        first, last = lines[0], lines[-1]
        points = [("You can see what usually happens before you spend the time.",
                   f"In {esc(st0['name'])}, {pc(first['all'].rate(prim))} of {first['adj']} insurance complaints {st0['primary_phrase']}."
                   + (f" For {last['adj']} insurance it was {pc(last['all'].rate(prim))}." if last is not first else ""))]
        if any(ln["all"].median_days() is not None for ln in lines):
            wait = self.wait_text(st0)
            points.append(("You can see how long it takes.", f"In {esc(st0['name'])}, {esc(wait[0].lower() + wait[1:])}"
                           + (f" {esc(self.recent_wait_text(st0))}" if self.recent_wait_text(st0) else "")))
        points.append(("You can check one insurer against the rest.", "The same records show how complaints against each "
                       "company ended, and which problems its customers complained about."))
        points.append(("You can see what is kept out of view.", f"We read the complaint pages of all {len(directory.DIRECTORY)} "
                       f"insurance departments, in 50 states and the District of Columbia. {self.kept_from_view()} "
                       + self.a(cur, "states/", "See every state") + "."))
        return ('<section class="sec"><h2>Why these records matter</h2><p class="sub">An insurance department will tell you how '
                "to file a complaint. It will not tell you how complaints like yours usually end. Its records do.</p>"
                '<div class="points">' + "".join(f"<div><h3>{esc(h)}</h3><p>{x}</p></div>" for h, x in points) + "</div></section>")

    @staticmethod
    def phone_link(number):
        """A phone number a phone can dial with one touch, when it is all figures."""
        digits = re.sub(r"\D", "", number)
        if re.search(r"[A-Za-z]", number) or len(digits) not in (10, 11):
            return esc(number)
        return f'<a href="tel:+{digits if len(digits) == 11 else "1" + digits}">{esc(number)}</a>'

    def totals_tiles(self, t):
        """A department's own yearly figures as one or two tiles: the number, what it counts, the period."""
        out = []
        for value, what in ((t["count_text"], t["count_what"]), (t["money_text"], t["money_what"])):
            if value:
                words = " words" if re.search(r"[A-Za-z]", value) else ""
                out.append(f'<div class="tile"><div class="t">{esc(what[0].upper() + what[1:])}</div>'
                           f'<div class="v{words}">{esc(value)}</div><div class="l">{esc(t["period"][0].upper() + t["period"][1:])}</div></div>')
        return '<div class="tiles few">' + "".join(out) + "</div>"

    def directory_page(self, e):
        """A state whose complaint records this site does not count: where to file, the department's own numbers and what it publishes."""
        cur = e["slug"] + "/"
        state, reg, k, t = e["name"], e["regulator"], directory.kind(e), e["totals"]
        place = directory.place(e)                  # the name inside a sentence: "the District of Columbia"
        Place = place[0].upper() + place[1:]
        by_company = k in ("index", "files")
        if by_company:
            lead = (f"{Place} publishes complaint figures for each insurance company, but not a record of every complaint. A "
                    "reader can compare insurers there, and still cannot count how complaints ended or how long they took.")
            has = "Figures for each company"
        elif t:
            lead = (f"{Place} publishes a yearly total of complaints, but nothing for each insurance company and no record of every "
                    "complaint. Nobody outside the department can count how complaints there ended or how long they took.")
            has = "A yearly total only"
        else:
            lead = (f"We looked for {place}'s complaint figures in {directory.READ} and found none published. Without them, nobody "
                    "outside the department can count how complaints there ended or how long they took.")
            has = "Nothing we could find"
        builder = (f'<a href="{self.rel(cur, "file-a-complaint/")}#{esc(urlencode({"s": state}))}">complaint summary builder</a>')
        phones = "".join(f"<li>{esc(label)}: <b>{self.phone_link(number)}</b></li>" for label, number in e["phones"])
        phone_note = (f' Phone numbers are from the <a href="{directory.NAIC_DIRECTORY}">NAIC\'s directory of insurance '
                      "departments</a>." if e["phones_from"] == "naic" else "")
        body = [
            f'<section class="head"><p class="kicker">{esc(reg)}</p><h1>Insurance complaints in {esc(place)}</h1>'
            f'<p class="lead">{esc(lead)}</p>'
            '<div class="facts">'
            f'<div class="fact"><h2>Where to file</h2><p class="big"><a href="{esc(e["file_url"])}">The department\'s complaint page</a></p>'
            '<p class="l">Filing is free. The steps are below.</p></div>'
            f'<div class="fact"><h2>Who to call</h2><ul>{phones}</ul></div>'
            f'<div class="fact"><h2>What {esc(place)} publishes</h2><p class="big">{has}</p>'
            '<p class="l"><a href="#published">What we found, with links</a></p></div>'
            "</div></section>",
        ]
        if t:
            newest = "" if not t["old"] else " These are the newest figures we found."
            quoted = (" The department's site does not let automated readers in, so we read this in search results that quote it."
                      if t["quoted"] else "")
            body.append(f'<section class="sec" id="numbers"><h2>The department\'s own numbers</h2>'
                        f'<p class="sub">{esc(t["said"])}</p>{self.totals_tiles(t)}'
                        f'<p class="note">Source: <a href="{esc(t["url"])}">{esc(t["source"])}</a>.{quoted}{newest} Each department '
                        "counts in its own way, so these figures cannot be set beside another state's. They say how much work "
                        "the department did. They do not say how complaints against any one insurer ended.</p></section>")
        body.append(
            f'<section class="sec" id="file"><h2>File a complaint in {esc(place)}</h2><ol class="steps">'
            f"<li><span>{esc(FIND_DEFAULT)}</span></li>"
            f"<li><span>Write a short summary with dates. The {builder} drafts one from your answers.</span></li>"
            f'<li><span>File it with <a href="{esc(e["file_url"])}">the {esc(reg)}</a>. Filing is free.'
            + (f" {esc(e['note'])}" if e["note"] else "") + "</span></li></ol>"
            + ('<h3>What the department says about its process</h3><div class="prose"><ul>'
               + "".join(f"<li>{esc(x)}</li>" for x in e["says"]) + "</ul></div>" if e["says"] else "")
            + "</section>")
        found = "".join(f'<li>{esc(text)} <a href="{esc(url)}">See it at the source</a>.</li>' for _, text, url in e["publishes"])
        if not any(kk in ("index", "files", "other") for kk, _, _ in e["publishes"]):
            blocked = (" Its site does not let automated readers in, so our search of it was limited to what search engines show."
                       if e["blocked"] else "")
            found = (f"<li>We found no complaint figures for each company published by the {esc(reg)}. We read its complaint page, "
                     "searched the catalog of state open-data portals and searched the department's site for complaint ratio, "
                     f"complaint index and complaint comparison reports.{blocked} If you know of a report we missed, write to "
                     f"{MAIL}.</li>") + found
        body.append(f'<section class="sec" id="published"><h2>What {esc(place)} publishes about complaints</h2><div class="prose"><ul>{found}'
                    "<li>The NAIC, the association of state insurance regulators, collects closed complaints from every state. Its "
                    f'<a href="{directory.NAIC_SEARCH}">Consumer Insurance Search</a> gives complaint figures for a company.</li>'
                    "</ul></div></section>")
        shown = "".join(f"<li>{esc(self.records_example(st))} " + self.a(cur, self.p_state(st), f"See {st['name']}") + ".</li>"
                        for st in self.states)
        body.append('<section class="sec"><h2>What the records show where a state publishes them</h2>'
                    '<p class="sub">A complaint that ended with payment does not prove the complaint caused the payment, and another '
                    f"state's figures do not predict {esc(place)}'s.</p>"
                    f'<div class="prose"><ul>{shown}<li>' + self.a(cur, "states/", "What every state publishes") + ".</li></ul></div></section>")
        body.append(f'<p class="note">Read in {directory.READ} on the department\'s own page: <a href="{esc(e["file_url"])}">'
                    f"{esc(reg)}</a>.{phone_note} Departments change their pages and their phone numbers, and theirs are the ones "
                    f"that count. Nothing here is legal advice. To cite this page: {SITE_NAME}, {SITE_URL}/{cur}.</p>")
        title = fit(f"{state} insurance complaints: where to file and what is published", f"{state} insurance complaints: where to file")
        if t and (t["count_text"] or t["money_text"]) and not t["old"]:
            figure = (f"{t['count_text'][0].lower() + t['count_text'][1:]} {t['count_what']}" if t["count_text"]
                      else f"{t['money_text'][0].lower() + t['money_text'][1:]} {t['money_what']}")
            desc = fit(f"Where to file an insurance complaint in {place}, who to call, and the department's own numbers: {figure} "
                       f"({t['period']}). Plus what {place} publishes about each insurer.",
                       f"Where to file an insurance complaint in {place}, who to call, and the department's own numbers: {figure} "
                       f"({t['period']}).",
                       f"Where to file an insurance complaint in {place}, who to call, the department's own numbers, and what it "
                       "publishes about complaints against insurers.", limit=160)
        else:
            desc = fit(f"Where to file an insurance complaint in {place}, the department's consumer phone line, and what {place} "
                       "publishes about complaints against insurers.",
                       f"Where to file an insurance complaint in {place}, the department's phone line, and what it publishes "
                       "about complaints against insurers.", limit=160)
        self.emit(cur, title, desc, "\n".join(body), [("All states", "states/"), (state, cur)])

    def states_page(self):
        """Every state on one page: its department's own yearly numbers, what it publishes about each insurer, and its phone line."""
        cur = "states/"
        records, by_company, totals_only, nothing = self.kinds_count()
        entries = list(directory.DIRECTORY.values())
        rows = []
        for e in entries:
            k, t, st = directory.kind(e), e["totals"], self.on_site(e)
            if st:
                # the last whole year in the records, so the figure sits beside the other states' yearly ones
                full = st["to"].year - 1
                n = sum(ln["years"][y].n for ln in st["lines"].values() for y in ln["years"] if int(y) == full)
                count = td(f'{num(n)} <span class="aka-s">closed in {full}, in the types of insurance counted on this site</span>',
                           "wide", n, "Complaints, counted from the state's records")
                money = td(self.a(cur, e["slug"] + "/", "How they ended, insurer by insurer"), "wide", -1, "On this site")
            else:
                count = (td(f'{esc(t["count_text"])} <span class="aka-s">{esc(t["count_what"])}, {esc(t["period"])}</span>', "wide",
                            t["count"] if t["count"] is not None else -1, "Complaints, the department's count")
                         if t and t["count_text"] else td('<span class="aka-s">No count found</span>', "", -1, "Complaints"))
                money = (td(f'{esc(t["money_text"])} <span class="aka-s">{esc(t["money_what"])}, {esc(t["period"])}</span>', "wide",
                            t["money"] if t["money"] is not None else -1, "Money recovered, the department's count")
                         if t and t["money_text"] else td('<span class="aka-s">No figure found</span>', "", -1, "Money recovered"))
            label = (directory.KINDS[k] if k in ("records", "files", "index") else "Nothing found")
            rank = (list(directory.KINDS).index(k) if k in ("records", "files", "index") else 9)
            rows.append([td(self.a(cur, e["slug"] + "/", esc(e["name"])), "name", e["name"]), count, money,
                         td(esc(label + (", counted on this site" if st else "")), "", rank, "Figures for each insurer"),
                         td(self.phone_link(e["phones"][0][1]), "num", None, "Consumer phone")])
        heads = [("State", "", "text"), ("Complaints, the department's count", "", "num"),
                 ("Money recovered, the department's count", "", "num"), ("Figures for each insurer", "", "num"),
                 ("Consumer phone", "num", "text")]
        names = lambda want: ", ".join(self.a(cur, e["slug"] + "/", esc(e["name"])) for e in entries if want(e))   # noqa: E731
        body = [
            '<section class="head"><p class="kicker">50 states and the District of Columbia</p>'
            "<h1>Insurance complaints, state by state</h1>"
            '<p class="lead">Every state has an insurance department that takes complaints against insurers. What each one publishes '
            f"about those complaints differs a great deal. We read every department's complaint page and searched its site for its "
            f"reports in {directory.READ}.</p>"
            f'<div class="controls one"><div><label for="go-state">Go to a state</label>{self.state_select(cur, "Choose a state", "go-state")}</div></div>'
            "</section>",
            '<section class="sec"><h2>What we found</h2><div class="points">'
            f"<div><h3>{spelled(records)} states publish a record of every complaint.</h3><p>"
            + names(lambda e: directory.kind(e) == "records").replace(", ", " and ")
            + ". Only records like these let anyone count how complaints ended and how long they took. This site counts them.</p></div>"
            f"<div><h3>{spelled(by_company)} more publish complaint figures for each company.</h3><p>"
            + names(lambda e: directory.kind(e) in ("files", "index"))
            + ". These let a reader compare insurers. Each state measures in its own way, so they cannot be set side by side.</p></div>"
            f"<div><h3>{spelled(totals_only)} publish only the department's own yearly totals.</h3><p>"
            + names(lambda e: directory.kind(e) not in ("records", "files", "index") and e["totals"])
            + ". A total says how much work the department did, not how complaints against any insurer ended.</p></div>"
            f"<div><h3>For {spelled(nothing).lower()} we found nothing.</h3><p>"
            + names(lambda e: directory.kind(e) not in ("records", "files", "index") and not e["totals"])
            + f". That is what our search found, not proof that nothing exists. If you know of a report we missed, write to {MAIL}.</p></div>"
            "</div></section>",
            '<section class="sec"><h2>Every state</h2><p class="sub">Each state\'s page says where to file, gives the department\'s '
            "phone lines and links to whatever it publishes. The numbers here are each department's own, counted its own way: "
            "complaints received or closed, a calendar year or a fiscal year, money from complaints alone or from all its work. "
            "They cannot be compared state to state.</p>"
            + table("What each state insurance department publishes about complaints", heads, rows, sortable=True, tid="states",
                    first=(0, "asc"))
            + "</section>",
            '<section class="sec"><h2>How we checked</h2><div class="prose"><ul>'
            "<li>We read each department's complaint page, and its home page where that led to it.</li>"
            "<li>We searched the catalog that lists the datasets of state open-data portals for complaints against insurers.</li>"
            "<li>We searched each department's own site for complaint ratio, complaint index and complaint comparison reports, and "
            "for the annual report or news release that gives its yearly complaints and recoveries.</li>"
            "<li>We read every figure again at its source before it went on a state's page, and each page links to that source.</li>"
            "<li>Four departments' sites do not let automated readers in. For Ohio and South Carolina we used the search results "
            "that quote their pages, and say so. Virginia's and West Virginia's we could not check.</li>"
            f'<li>Phone numbers are from each department\'s own page or, where a state\'s page says so, from the <a href="{directory.NAIC_DIRECTORY}">'
            "NAIC's directory of insurance departments</a>.</li>"
            "<li>The NAIC collects closed complaints from every state and publishes figures for each company in its "
            f'<a href="{directory.NAIC_SEARCH}">Consumer Insurance Search</a>. This site does not copy them.</li></ul></div></section>',
        ]
        desc = ("Where to file an insurance complaint in every state, each department's own yearly numbers, and which "
                f"states publish complaint figures for each insurer ({records + by_company} of {len(entries)} do).")
        self.emit(cur, "Insurance complaints by state: where to file and what is published", desc, "\n".join(body),
                  [("All states", cur)])

    # ---------- layout ----------
    def emit(self, path, title, desc, body, crumbs=(), listed=True, file_name="index.html", base="", ld=(), st=None, scripts=(),
             lang="en", alt=(), first="", quiet=False):
        """Write one page. `st` is the state the page is about, for the footer's date and links; None for the rest.

        `scripts` names the files in assets/ that only this page needs, loaded after the page script. `lang` is the
        language of the page's own words: a page in Spanish gets a Spanish footer, and its menus, which lead to
        English pages, are marked as English. `alt` lists the same page in each language, as (language code, path).
        `first` is markup for the head that has to come before everything that loads or counts.
        `quiet` is for the pages where people type about their own claim: the complaint writer and the claim deadline
        check. Such a page loads no visit counter and no advertising code at all.
        """
        pre = "../" * path.count("/")
        suffix = f" | {SITE_NAME}"         # the site's name goes after the title only when both fit
        full = title + suffix if path != "" and len(title) + len(suffix) <= TITLE_MAX else title
        def to(target, words, cls=""):
            """A link of the menus. The one that leads to this very page says so, for readers who cannot see the underline."""
            if self.preview:
                return f"<span>{words}</span>"
            here = ' aria-current="page"' if target == path else ""
            return f'<a{" class=" + chr(34) + cls + chr(34) if cls else ""} href="{self.rel(path, target)}"{here}>{words}</a>'

        # The last link gives way on a narrow screen, where the foot of the page still has it.
        # On a page about one state, the links to the complaint writer open it with that state chosen.
        here = "#" + esc(urlencode({"s": st["name"]})) if st and not self.preview else ""
        nav = (to("states/", "All states") + f'<a href="{self.rel(path, "")}#lookup">Find an insurer</a>'
               + (f'<a href="{self.rel(path, "file-a-complaint/")}{here}">File a complaint</a>' if here else to("file-a-complaint/", "File a complaint"))
               + to("method/", "How to read this", "x"))
        pick = f'<div class="pick"{" lang=" + chr(34) + "en" + chr(34) if lang == "es" else ""}>{self.state_select(path, "Your state")}</div>'
        if self.preview:
            nav = pick = ""
        head = [
            '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
            f"<title>{esc(full)}</title>",
        ]
        if first:
            head.append(first)
        if base:
            head.append(f'<base href="{base}">')
        if self.preview:
            head.append('<meta name="claude:search" content="ComplaintOdds is a lookup tool built on public state insurance '
                        'complaint records from Texas and Connecticut. Pick a state, a type of insurance and a company to see '
                        'how complaints against it ended: claim settled, more money paid or due, or money recovered. It also has tables by '
                        'problem, a complaint summary builder with a copy button, and source notes. It looks like a state '
                        'ledger: pale paper, blue ink, condensed headings and thin meters.">')
        else:
            if self.google_tag and not quiet:
                # Google's tag for counting visits. The order is Google's own for a site that sets a default: the small
                # script first, then the file it loads. The small script tells the tag to set no cookies for a visitor
                # on a European time zone, and the next line keeps the counts out of ad personalisation everywhere.
                head += ["<script>window.dataLayer = window.dataLayer || [];function gtag(){dataLayer.push(arguments);}"
                         + CONSENT_BY_ZONE
                         + "gtag('set', 'allow_ad_personalization_signals', false);gtag('js', new Date());</script>",
                         f'<script async src="{GOOGLE_TAG_SCRIPT}?id={esc(self.google_tag)}"></script>']
            head += [f'<meta name="description" content="{esc(desc)}">',
                     f'<link rel="canonical" href="{SITE_URL}/{path}">',
                     *[f'<link rel="alternate" hreflang="{code}" href="{SITE_URL}/{to}">' for code, to in alt],
                     f'<meta property="og:title" content="{esc(full)}">',
                     f'<meta property="og:description" content="{esc(desc)}">',
                     '<meta property="og:type" content="website">', f'<meta property="og:url" content="{SITE_URL}/{path}">',
                     f'<meta property="og:site_name" content="{SITE_NAME}">',
                     f'<meta property="og:image" content="{SITE_URL}/assets/og.png">',
                     '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
                     '<meta name="twitter:card" content="summary_large_image">']
            if lang == "es":
                head.append('<meta property="og:locale" content="es_US">')
            if self.adsense and not quiet:      # Google's own tag, as its help pages give it, in the head of a page
                head.append(f'<script async src="{ADSENSE_SCRIPT}?client={esc(self.adsense)}" crossorigin="anonymous"></script>')
            head += ['<script type="application/ld+json">' + json.dumps(d).replace("</", "<\\/") + "</script>" for d in ld]
            # A page that search engines may list lets them show its picture at full size. The rest are kept out.
            head.append('<meta name="robots" content="max-image-preview:large">' if listed else '<meta name="robots" content="noindex">')
            if path == "":      # search engines read the site's icon from the home page; browsers ask for /favicon.ico themselves
                head += ['<link rel="icon" href="favicon.ico" sizes="48x48">',
                         '<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">',
                         '<link rel="apple-touch-icon" href="apple-touch-icon.png">']
        # The typefaces are files of this site (assets/fonts/), so a page asks no other site for them. The two a
        # reader sees first, the text face and the heading face, are fetched early.
        head += [
            f'<link rel="preload" href="{pre}assets/fonts/public-sans-latin.woff2" as="font" type="font/woff2" crossorigin>',
            f'<link rel="preload" href="{pre}assets/fonts/newsreader-latin.woff2" as="font" type="font/woff2" crossorigin>',
            f'<link rel="stylesheet" href="{pre}assets/{stamped("site.css")}">',
        ]
        trail = ""
        if crumbs:
            items = [(SITE_NAME, "")] + list(crumbs)
            trail = (f'<nav class="crumbs" aria-label="{"Ruta" if lang == "es" else "Breadcrumb"}">'
                     + " / ".join(self.a(path, p, esc(n)) for n, p in items) + "</nav>")
            if not self.preview:
                ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "name": n, "item": f"{SITE_URL}/{p}"} for i, (n, p) in enumerate(items)]}
                head.append('<script type="application/ld+json">' + json.dumps(ld) + "</script>")
        brand = self.a(path, "", MARK + "<span>Complaint<b>Odds</b></span>", "brand")
        tag = '<span class="tag">Preview</span>' if self.preview else ""
        tools = [f'<a href="{self.rel(path, "")}#lookup">Find an insurer</a>',
                 f'<a href="{self.rel(path, "file-a-complaint/")}{here}">File a complaint</a>' if here else self.a(path, "file-a-complaint/", "File a complaint")]
        tools += [self.a(path, self.p_deadline(s_), f"{esc(s_['name'])} claim deadline check") for s_ in self.states if self.p_deadline(s_)]
        foot_nav = (
            '<div class="cols"><div>' + self.a(path, "", "<span>Complaint<b>Odds</b></span>", "brand")
            + '<p class="about">What happened to insurance complaints, counted from the states\' own records.</p></div>'
            '<nav aria-label="Complaint records"><h2>Complaint records</h2>'
            + "".join(self.a(path, self.p_state(s_), esc(s_["name"])) for s_ in self.states) + self.a(path, "states/", "All states") + "</nav>"
            '<nav aria-label="Tools"><h2>Tools</h2>' + "".join(tools) + "</nav>"
            '<nav aria-label="About the numbers"><h2>About the numbers</h2>'
            + self.a(path, "method/", "How to read this") + self.a(path, "words/", "Words explained")
            + self.a(path, "data/", "Use the data") + self.a(path, "findings/", "Findings") + self.a(path, "about/", "About")
            + self.a(path, "corrections/", "Corrections") + self.a(path, "terms/", "Terms of use")
            + self.a(path, "privacy/", "Privacy") + "</nav></div>")
        # Each state's records end on their own day. A page about one state gives that state's day and its question pages.
        through = " ".join(f"{esc(s['name'])} records through {long_date(s['to'])}." for s in ([st] if st else self.states))
        state_nav = ""
        if st and not self.preview:
            state_nav = (f'<nav class="asked" aria-label="{esc(st["name"])} questions"><h2>Questions about {esc(st["name"])} complaints</h2>'
                         + "".join(self.a(path, target, esc(q)) for q, target in self.asked(st)) + "</nav>")
        if self.preview:
            foot_nav = ""
        foot = (f'<footer class="foot"><div class="wrap">{foot_nav}{state_nav}<div class="legal"><p>{SITE_NAME} is independent. '
                "It is not a law firm, an insurer or a government "
                f"agency, and nothing here is legal advice. A complaint that ended with payment does not prove the complaint caused "
                f"the payment.</p><p>{through} Pages built {long_date(self.built)}.</p></div></div></footer>")
        main_nav = f'<nav class="nav" aria-label="Main">{nav}</nav>'
        if lang == "es":        # the same notice in Spanish; the menus lead to English pages and say so to a screen reader
            hasta = " ".join(f"Registros de {esc(s['name'])} hasta el {fecha(s['to'])}." for s in ([st] if st else self.states))
            foot = (f'<footer class="foot"><div class="wrap"><div lang="en">{foot_nav}</div><div class="legal"><p>{SITE_NAME} es '
                    "independiente. No es un bufete de abogados, ni una "
                    "aseguradora, ni una agencia del gobierno, y nada de lo que hay aquí es asesoría legal. Que una queja haya "
                    f"terminado con un pago no prueba que la queja haya causado el pago.</p><p>{hasta} Páginas generadas el "
                    f"{fecha(self.built)}.</p><p>El resto de este sitio está en inglés.</p></div></div></footer>")
            main_nav = f'<nav class="nav" aria-label="Menú principal, en inglés" lang="en">{nav}</nav>'
        doc = (
            f'<!DOCTYPE html>\n<html lang="{lang}">\n<head>\n' + "\n".join(head) + "\n</head>\n<body>\n"
            + ("" if self.preview else f'<a class="skip" href="#content">{"Ir al contenido" if lang == "es" else "Skip to the page"}</a>\n')
            + f'<header class="top"><div class="wrap mast">{brand}{pick}{main_nav}{tag}</div></header>\n'
            f'<div class="wrap" id="content">\n{trail}\n'
            f"<main>\n{body}\n</main>\n</div>\n"
            f"{foot}\n"
            f'<div id="tip" hidden></div>\n<script src="{pre}assets/{stamped("app.js")}" defer></script>\n'
            + "".join(f'<script src="{pre}assets/{stamped(name)}" defer></script>\n' for name in scripts)
            + (HOT + "\n" if self.preview else "") + "</body>\n</html>\n"
        )
        self.pages[path + file_name] = doc
        if listed and file_name == "index.html":
            self.paths.append(path)

    # ---------- shared blocks ----------
    def topic_rows(self, cur, st, ln, source, ref_from=None, ref_label="", largest_first=False):
        """Rows of the problems-and-claim-types table. `source` maps topic -> Tally. In the line's own order, or, for
        one insurer, with the problems it was named in most at the top (a sort that keeps the line's order for ties)."""
        rows = []
        for t in (sorted(ln["topics"], key=lambda t: -(source[t].n if t in source else 0)) if largest_first else ln["topics"]):
            tally = source.get(t)
            if tally is None or tally.n < CELL_MIN:
                continue
            label = esc(topic_label(ln["key"], t))
            name = self.a(cur, self.p_topic(st, ln, t), label) if t in ln["topic_pages"] else label
            ref = ref_from[t].rate(st["primary"]) if ref_from else None
            rows.append([td(name, "name", topic_label(ln["key"], t))] + tally_cells(st, tally, ref, ref_label))
        return rows

    def segment_rows(self, st, source, ref_from=None, ref_label=""):
        rows = []
        for s, tally in source.items():
            if tally.n < CELL_MIN:
                continue
            ref = ref_from[s].rate(st["primary"]) if ref_from and s in ref_from else None
            rows.append([td(esc(s), "name", s)] + tally_cells(st, tally, ref, ref_label))
        return rows

    def year_rows(self, st, years):
        return [[td(str(y), "name", y)] + tally_cells(st, t) for y, t in years.items() if t.n >= CELL_MIN]

    def file_block(self, cur, st, company=None, ln=None):
        """Three short steps. `company` fills in the summary builder's first box."""
        find = (ln or {}).get("find") or FIND_DEFAULT
        query = "" if self.preview or not company else "#" + esc(urlencode({"c": company, "s": st["name"]}))
        builder = (f'<a href="{self.rel(cur, "file-a-complaint/")}{query}">complaint summary builder</a>'
                   if not self.preview else "complaint summary builder")
        after = "" if cur == self.p_after(st) else " " + self.a(cur, self.p_after(st), "What happens after you file") + "."
        return (
            '<ol class="steps">'
            f"<li><span>{esc(find)}</span></li>"
            f"<li><span>Write a short summary with dates. The {builder} drafts one from your answers.</span></li>"
            f'<li><span>File it with <a href="{st["file_url"]}">{esc(st["file_label"])}</a>.{esc(st["file_extra"])} '
            f"Filing is free.{after}</span></li>"
            "</ol>"
        )

    def source_note(self, cur, st, ln=None):
        """The note that ends a page. Give the line when the page also shows complaints per policy."""
        cite = "" if self.preview else f' To cite this page: {SITE_NAME}, {SITE_URL}/{cur}, records through {long_date(st["to"])}.'
        second = ""
        if ln is not None and ln.get("rates"):
            second = (f' Complaints per policy: <a href="{st["policies"]["url"]}">{esc(st["policies"]["title"])}</a>, '
                      f'figures for {ln["rates"]["year"]}.')
        return (f'<p class="note">Source: <a href="{st["source_url"]}">{esc(st["source_title"])}</a>. '
                f'Records through {long_date(st["to"])}.{second} {self.a(cur, "method/", "How to read these numbers")}.{cite}</p>')

    def download(self, cur, st, ln):
        """The link to a line's company table, with the terms for reusing it beside the link."""
        if self.preview:
            return ""
        return ('<p class="more">' + self.a(cur, self.p_line(st, ln) + "insurers.csv", "Download this table (CSV)")
                + f' <span class="reuse">Free to reuse with credit to {SITE_NAME} under the '
                f'<a href="{LICENSE_URL}">{LICENSE_NAME}</a>.</span></p>')

    # ---- the revenue switches: a paid link to insurance quotes, off unless the config names an address ----
    def quote_box(self, ln):
        """One box, set apart from the figures, for a line of insurance that has a paid link. Nothing when it has none.

        The words are the same on every page and for every company. The box names no insurer and says nothing
        about any policy.
        """
        url = self.quote_links.get(ln["key"])
        if not url or self.preview:
            return ""
        return ('<aside class="paid" aria-label="Paid link"><p class="paid-row"><span class="paid-tag">Paid link</span> '
                f'<a href="{esc(url)}" rel="sponsored nofollow">Compare {ln["adj"]} insurance quotes</a></p>'
                f'<p class="note">{PAID_LINK}</p></aside>')

    # ---- the claim deadline check, for a state that has one ----
    def deadline_cta(self, cur, st, heading, words, button="Check a claim deadline"):
        """A short section that leads to the state's claim deadline check. Nothing for a state without one."""
        to = self.p_deadline(st)
        if not to or self.preview:
            return ""
        return (f'<section class="sec"><h2>{esc(heading)}</h2><p class="sub">{esc(words)}</p>'
                f'<div class="cta"><a class="btn solid" href="{self.rel(cur, to)}">{esc(button)}</a></div></section>')

    @staticmethod
    def deadline_short(st):
        """One sentence with the three time limits most people ask about, from the numbers in odds/deadlines.py."""
        r = deadlines.RULES
        return (f"{st['name']} law gives an insurer {span(r['ack'])} to acknowledge a claim on your own policy, "
                f"{span(r['decide'])} to accept or reject it and {span(r['pay'])} to pay once it agrees to.")

    # ---------- complaints per policy, for lines where the state also publishes policy counts ----------
    def rates_link(self, cur, st, ln, text=None):
        return self.a(cur, self.p_rates(st, ln), text or f"{st['name']} {ln['adj']} insurers by complaints per policy")

    @staticmethod
    def rate_td(rates, co):
        """One company's cell in the complaints-per-policy column. A dash where there is no rate to give."""
        lab, rec = f"Confirmed per 100,000 policies, {rates['year']}", co.get("policy")
        if rec is None:
            return td(f'<span data-tip="Not in the state\'s policy counts for {rates["year"]}">&ndash;</span>', "num", "", lab)
        basis = f"{counted(rec['complaints'], 'confirmed complaint')} in {rates['year']} · {counted(rec['policies'], 'policy', 'policies')}"
        if rec["policies"] < rates["floor"]:
            return td(f'<span data-tip="{esc(basis)}, too few for a rate">&ndash;</span>', "num", "", lab)
        return td(f'<span data-tip="{esc(basis)}">{rate_text(rec["rate"])}</span>', "num", f"{rec['rate']:.3f}", lab)

    @staticmethod
    def rate_spread(rates):
        """One or two sentences on how far apart the insurers with enough policies were."""
        rows = rates["rows"]
        lo, hi = rows[0], rows[-1]
        top = (f"<b>{rate_text(hi['rate'])}</b>, at {esc(hi['name'])}: {counted(hi['complaints'], 'confirmed complaint')} and "
               f"{num(hi['policies'])} policies")
        none = sum(1 for r in rows if r["complaints"] == 0)
        if none > 1:
            return f"{spelled(none)} of them had no confirmed complaints. The highest rate was {top}."
        if none:
            return f"One of them, {esc(lo['name'])}, had no confirmed complaints. The highest rate was {top}."
        return f"Among them the rate ran from <b>{rate_text(lo['rate'])}</b>, at {esc(lo['name'])}, to {top}."

    def rate_block(self, cur, st, ln, co):
        """The complaints-per-policy section of a company page."""
        rates = ln.get("rates")
        if not rates:
            return ""
        state, adj, year, rec = st["name"], ln["adj"], rates["year"], co.get("policy")
        if rec is None:
            text = (f'<p class="sub">The state\'s policy counts for {year} do not list this company for {adj} insurance, '
                    "so there is no figure for complaints per policy.</p>")
        elif rec["policies"] < rates["floor"]:
            text = (f'<div class="card"><p class="lead">{esc(state)} lists '
                    f'{counted(rec["policies"], f"active {adj} insurance policy", f"active {adj} insurance policies")} for this company '
                    f'at the end of {year}, and confirmed {counted(rec["complaints"], "complaint")} against it '
                    f'that year.</p><p class="note">This site gives a rate only for insurers with at least {num(rates["floor"])} policies. '
                    "With fewer, a handful of complaints would change the rate a lot.</p></div>")
        else:
            text = (f'<div class="card"><p class="lead">In {year} {esc(state)} confirmed '
                    f'{counted(rec["complaints"], f"{adj} insurance complaint")} against this company. It had {num(rec["policies"])} '
                    f'active {adj} insurance policies at the end of that year. ')
            if rec["complaints"]:
                text += (f'That is <b>{rate_text(rec["rate"])}</b> confirmed complaints for every 100,000 policies, against '
                         f'{rate_text(rates["rate"])} for all {adj} insurers in the state.</p>')
            else:
                text += (f'For all {adj} insurers in the state, there were {rate_text(rates["rate"])} confirmed complaints for '
                         "every 100,000 policies.</p>")
            index = ""
            if rec["index"] is not None and rec["complaints"]:
                shown = round(rec["index"], 2)
                side = "below" if shown < 1 else "above" if shown > 1 else "equal to"
                index = f"The state's own complaint index for the company was {shown:.2f}, {side} the average of 1.00. "
            few = ("The count is small, so one or two complaints more or fewer would change the rate noticeably. "
                   if 0 < rec["complaints"] < CELL_MIN else "")
            text += (f'<p class="note">{index}{few}These figures cover {year} only, and only the complaints the state '
                     "confirmed.</p></div>")
        return (f'<section class="sec"><h2>Complaints per policy</h2>{text}'
                f'<p class="more">{self.rates_link(cur, st, ln)}</p></section>')

    def rated(self):
        """(state, its lines that have policy counts) for every state with at least one such line."""
        found = [(st, [ln for ln in st["lines"].values() if ln.get("rates")]) for st in self.states]
        return [(st, lines) for st, lines in found if lines]

    def rates_method(self, cur, st):
        """The method page's account of complaints per policy, for a state that publishes policy counts."""
        rated = [ln for ln in st["lines"].values() if ln.get("rates")]
        if not rated:
            return ""
        pol, floor = st["policies"], num(st["policies"]["min_policies"])
        years = sorted({ln["rates"]["year"] for ln in rated})
        when = str(years[0]) if len(years) == 1 else "; ".join(f"{ln['adj']} {ln['rates']['year']}" for ln in rated)
        pages = " and ".join(self.a(cur, self.p_rates(st, ln), f"{ln['adj']} insurers") for ln in rated)
        matched, agree = sum(ln["rates"]["matched"] for ln in rated), sum(ln["rates"]["agree"] for ln in rated)
        return (
            '<h3 class="q">Complaints per policy</h3>'
            f'<p>Source: <a href="{pol["url"]}">{esc(pol["title"])}</a>.</p>'
            f'<p>For {" and ".join(ln["name"].lower() for ln in rated)}, {esc(st["name"])} also publishes, company by company, the '
            "complaints it confirmed in a year and the policies the company had active on December 31 of that year. The pages use "
            f"the newest year in that file: {when}. See the lists for {pages}.</p>"
            "<ul><li><b>Confirmed complaints for every 100,000 policies.</b> The state's count of confirmed complaints against the "
            "company for the year, divided by the state's count of its policies, times 100,000. The state's count is of confirmed "
            f"complaints it closed that year. For {num(agree)} of the {num(matched)} companies matched here, it is the same number "
            "this site counts from the complaint records.</li>"
            "<li><b>All insurers.</b> The same division, after adding up every company in the state's file for that line and year. "
            "A complaint confirmed against two companies is counted for each.</li>"
            "<li><b>State index.</b> The state's own complaint index, copied as published: the company's share of confirmed complaints "
            "divided by its share of policies. 1.00 is the average.</li>"
            f"<li><b>Which companies.</b> A rate is shown only for insurers with at least {floor} policies. At that size a single "
            f"complaint moves the rate by {rate_text(per_100k(1, pol['min_policies']))}, and for smaller insurers it moves the rate more. "
            "A company on this site is matched to the policy file by the number the state gives "
            "each company, and only when the two files also agree on its name. A company the policy file does not list has no rate.</li>"
            "<li><b>Limits.</b> The rate covers one year and only complaints the state confirmed. Policies are counted on a single day. "
            "A complaint can come from someone who is not the company's customer. A low rate is not a guarantee.</li></ul>"
            f'<p>{esc(pol["left_out"])}</p>')

    def companies_csv(self, st, ln):
        """The company table as a file a reader can download, check and cite."""
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        money = st["primary"] == "money"
        decided = "overturned" in st["metrics"]         # the state also records the company's position as upheld
        head = ["State", "Insurance", "Company", "Known as", "Complaints"]
        for label in st["metrics"].values():
            head += [f"{label}: complaints", f"{label}: percent"]
        if decided:
            head += ["Upheld or overturned: complaints", "Company overturned, share of complaints upheld or overturned: percent"]
        if money:
            head += ["Recoveries", "Dollars recovered", "Median recovery"]
        head += ["Median days to close", "Closed from", "Closed through", "Source"]
        rates = ln.get("rates")
        if rates:
            head += ["Policy year", "Confirmed complaints in policy year", "Policies in force at year end",
                     "Confirmed complaints per 100000 policies", "State complaint index", "Policy count source"]
        w.writerow(head)

        def row(name, t, rec=None, brand=""):
            out = [st["name"], ln["name"], name, brand, t.n]
            for key in st["metrics"]:
                out += [t.m[key], f"{pct(t.m[key], t.n):.1f}"]
            if decided:         # the second share only where the group is big enough to carry a percentage
                dec = t.m["decided"]
                out += [dec, f"{pct(t.m['overturned'], dec):.1f}" if dec >= CELL_MIN else ""]
            if money:
                m = t.money()
                out += [m["count"], f"{m['total']:.2f}", f"{m['median']:.2f}"] if m else [0, "0.00", ""]
            d = t.median_days()
            out += ["" if d is None else f"{d:g}", f"{st['from']:%Y-%m-%d}", f"{st['to']:%Y-%m-%d}", st["source_url"]]
            if rates and rec:       # the rate and the index only where the pages print them
                shown = rec["policies"] >= rates["floor"]
                out += [rates["year"], rec["complaints"], rec["policies"], f"{rec['rate']:.2f}" if shown else "",
                        f"{rec['index']:.2f}" if shown and rec.get("index") is not None else "", st["policies"]["url"]]
            elif rates:
                out += [""] * 6
            return out

        w.writerow(row(f"All {ln['adj']} insurers", ln["all"], rates))
        for co in ln["companies"]:
            w.writerow(row(co["name"], co["all"], co.get("policy"), co.get("brand", "")))
        return buf.getvalue()

    def dataset_ld(self, st, ln, desc):
        cur = self.p_line(st, ln)
        return {"@context": "https://schema.org", "@type": "Dataset",
                "name": f"{st['name']} {ln['adj']} insurance complaints by insurer: how they ended",
                "description": f"{desc} Counted from the {st['regulator']}'s public complaint records and recounted every week.",
                "url": f"{SITE_URL}/{cur}", "isAccessibleForFree": True, "license": LICENSE_URL,
                "creator": {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL},
                "isBasedOn": [st["source_url"], st["policies"]["url"]] if ln.get("rates") else st["source_url"],
                "temporalCoverage": f"{st['from']:%Y-%m-%d}/{st['to']:%Y-%m-%d}",
                "spatialCoverage": {"@type": "Place", "name": f"{st['name']}, United States"},
                "dateModified": f"{self.built:%Y-%m-%d}",
                "keywords": [f"{ln['adj']} insurance", "insurance complaints", st["name"], st["regulator"]],
                "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv",
                                  "contentUrl": f"{SITE_URL}/{cur}insurers.csv"}]}

    # ---------- pages ----------
    def rank_text(self, cur, st, ln, co):
        """Where the company's share stands among the ranked insurers of its line, in one sentence."""
        group = self.rank_group(st, ln)
        if not group or co["all"].n < CELL_MIN:
            return ""
        floor, cos = group
        here = next((i for i, c in enumerate(cos, 1) if c is co), None)
        if here is None:
            return (f"With fewer than {floor} complaints, it is not in the "
                    + self.a(cur, self.p_rank(st, ln), f"ranking of {esc(st['name'])} {ln['adj']} insurers") + ".")
        place = ("is the highest" if here == 1 else "is the lowest" if here == len(cos)
                 else f"ranks {ordinal(here)}, counting from the highest")
        return (f"Among the {len(cos)} {esc(st['name'])} {ln['adj']} insurers with at least {floor} complaints, that share "
                + self.a(cur, self.p_rank(st, ln), place) + ".")

    def problem_text(self, cur, st, ln, co):
        """The problem named most often in complaints against the company, in one sentence."""
        found = [(t, tally) for t, tally in co["topics"].items() if TOPICS[t][1] == "problem"] or list(co["topics"].items())
        if not found or co["all"].n < CELL_MIN:
            return ""
        t, tally = max(found, key=lambda kv: kv[1].n)
        what = esc(about(ln["key"], t))
        if t in ln["topic_pages"]:
            what = self.a(cur, self.p_topic(st, ln, t), what)
        return f"The problem named most often was {what}, in {counted(tally.n, 'complaint')} ({pc(pct(tally.n, co['all'].n))})."

    def writer_link(self, cur, st, company):
        """The address of the complaint writer with the company and state filled in.

        They go after a "#". That part of an address is read by the page itself and is not sent to any server, so
        which company a visitor is writing about is not recorded anywhere.
        """
        return self.rel(cur, "file-a-complaint/") + "#" + esc(urlencode({"c": company, "s": st["name"]}))

    def figures(self, cur, st, ln, co):
        """The insurer's key figures as a row of cards under the opening sentence: what the leading share is made
        of, how long complaints took, complaints per policy where the state counts policies, and the rank."""
        a_, A, state, adj = co["all"], ln["all"], st["name"], ln["adj"]
        everyone = f"All {adj} insurers in {state}"
        tiles = []

        def tile(label, value, sub="", words=False):
            tiles.append(f'<div class="tile"><div class="t">{label}</div><div class="v{" words" if words else ""}">{value}</div>'
                         + (f'<div class="l">{sub}</div>' if sub else "") + "</div>")

        parts = st["like"]["parts"]
        if parts and a_.n >= CELL_MIN:          # the two measures behind the leading share, the firmer one first
            first, second = parts
            tile(esc(st["metrics"][first]), pc(a_.rate(first)),
                 f'{everyone}: {pc(A.rate(first))}. {esc(st["metrics"][second])}: {pc(a_.rate(second))}, against {pc(A.rate(second))}.')
        else:
            m = a_.money()
            if m and m["count"] >= 5:
                tile("Typical recovery", usd(m["median"]),
                     f'Half of the {num(m["count"])} recoveries were at least this much. Together they came to {usd(m["total"])}.')
        days, all_days = a_.median_days(), A.median_days()
        if days is not None and a_.timed() >= CELL_MIN:
            d = int(days + 0.5)
            tile("Half were closed within", f'{num(d)} {"day" if d == 1 else "days"}',
                 "of being filed." + (f" {everyone}: {num(int(all_days + 0.5))}." if all_days is not None else ""))
        rates, rec = ln.get("rates"), co.get("policy")
        if rates and rec and rec["policies"] >= rates["floor"] and rec["complaints"]:
            tile(f'Confirmed complaints for every 100,000 policies, {rates["year"]}', rate_text(rec["rate"]),
                 f'{everyone}: {rate_text(rates["rate"])}.')
        elif "confirmed" in st["metrics"] and a_.n >= CELL_MIN:
            tile("The state found the company in the wrong", pc(a_.rate("confirmed")), f'{everyone}: {pc(A.rate("confirmed"))}.')
        elif "justified" in st["metrics"] and a_.n >= CELL_MIN:
            tile(esc(st["metrics"]["justified"]), pc(a_.rate("justified")), f'{everyone}: {pc(A.rate("justified"))}.')
        group = self.rank_group(st, ln)
        if group and a_.n >= CELL_MIN:
            floor, cos = group
            here = next((i for i, c in enumerate(cos, 1) if c is co), None)
            if here is not None:
                tile("Rank by its overall share", f"{ordinal(here)} of {len(cos)}",
                     f"Counting from the highest, among insurers with at least {floor} complaints. "
                     + self.a(cur, self.p_rank(st, ln), "See the ranking") + ".", words=True)
        if not tiles:
            return ""
        note = f'<p class="note">{esc(st["like"]["parts_note"])}</p>' if parts and st["like"]["parts_note"] and a_.n >= CELL_MIN else ""
        # Under the questions these cards are context, so they say what they count: every complaint, whatever was chosen above.
        cap = f'<h2 class="figs-cap">All {num(a_.n)} complaints against this company</h2>' if a_.n >= CELL_MIN and not self.preview else ""
        return f'{cap}<div class="tiles figs">{"".join(tiles)}</div>{note}'

    def actions(self, cur, st, ln, co):
        """The two things a reader in a dispute came to do, right under the opening sentence.

        The claim deadline check is offered only for the lines it was written for, with a line saying whose claims
        it covers, because many readers of an insurer's page are claiming against someone else's policy.
        """
        if self.preview:
            return ""
        out = f'<a class="btn solid" id="act-write" href="{self.writer_link(cur, st, co["name"])}">Write my complaint summary</a>'
        to, hint = self.p_deadline(st), ""
        if to and ln["key"] in st["deadlines"]["lines"]:
            out += f'<a class="btn" href="{self.rel(cur, to)}">Check a {esc(st["name"])} claim deadline</a>'
            hint = (f'<p class="hint">The deadline check is for a claim on your own {esc(st["name"])} policy. '
                    "Both tools are free and run in your browser.</p>")
        else:
            out += f'<a class="btn" href="{self.rel(cur, self.p_after(st))}">What happens after you file</a>'
        return f'<div class="cta">{out}</div>{hint}'

    def like_data(self, st, ln, co):
        """Everything "complaints like yours" needs, as counts: for this company and for the whole line, by problem,
        by who filed, and by the two together. The page works the shares out, so no percentage is stored twice."""
        keys = list(st["metrics"])

        def cell(t):
            return [t.n] + [t.m[k] for k in keys]

        def side(everything, topics, segments, seg_topics):
            out = {"": {"": cell(everything)}}
            out[""].update((t, cell(topics[t])) for t in ln["topics"] if t in topics and topics[t].n)
            for seg in ln["segments"]:
                if seg in segments and segments[seg].n:
                    out[seg] = {"": cell(segments[seg])}
                    out[seg].update((t, cell(tally)) for t, tally in seg_topics.get(seg, {}).items() if tally.n)
            return out

        like = st["like"]
        lead = {t: k for t, k in st.get("topic_lead", {}).items() if t in ln["topics"]}
        return {
            "min": CELL_MIN, "small": SMALL_SAMPLE, "keys": keys, "labels": dict(st["metrics"]), "prim": st["primary"],
            "phrase": st["primary_phrase"], "phrases": st.get("phrases", {}), "lead": lead, "parts": list(like["parts"]),
            "company": known(co), "name": co["name"], "state": st["name"], "adj": ln["adj"], "any": like["any"],
            "topics": [[t, topic_label(ln["key"], t), TOPICS[t][1]] for t in ln["topics"]],
            "segs": [[seg] + list(like["options"].get(seg, (seg, ""))) for seg in ln["segments"]],
            "own": side(co["all"], co["topics"], co["segments"], co["segment_topics"]),
            "all": side(ln["all"], ln["topics"], ln["segments"], ln["segment_topics"]),
        }

    def like_block(self, cur, st, ln, co):
        """"Complaints like yours": two questions, and the figures for the complaints that match the answers, for
        this company and for every insurer of the line. The page arrives showing all complaints, so it reads
        the same with scripts off. The choice is carried into the complaint writer and goes nowhere else."""
        if self.preview or co["all"].n < CELL_MIN:
            return ""
        like, state, adj, prim = st["like"], st["name"], ln["adj"], st["primary"]
        a_, A = co["all"], ln["all"]
        groups = (("What went wrong", "problem"), ("What the claim was about", "issue"))
        what = '<option value="">Any problem</option>' + "".join(
            f'<optgroup label="{label}">' + "".join(f'<option value="{t}">{esc(topic_label(ln["key"], t))}</option>'
                                                    for t in ln["topics"] if TOPICS[t][1] == kind) + "</optgroup>"
            for label, kind in groups if any(TOPICS[t][1] == kind for t in ln["topics"]))
        who = f'<option value="">{esc(like["any"])}</option>' + "".join(
            f'<option value="{esc(seg)}">{esc(like["options"].get(seg, (seg, ""))[0])}</option>' for seg in ln["segments"])
        second = (f'<div><label for="like-who">{esc(like["question"])}</label><select id="like-who" disabled>{who}</select></div>'
                  if ln["segments"] else "")
        few = a_.n < SMALL_SAMPLE
        parts = like["parts"]
        top = (
            f'<div class="like-top{" few" if few else ""}"><p class="fig like-big">{int(a_.rate(prim) + 0.5)}<small>%</small></p>'
            f'<div class="like-main"><p class="like-said">of the {num(a_.n)} complaints against this company {st["primary_phrase"]}.</p>'
            + meter(a_.rate(prim), f"This company: {pc(a_.rate(prim))}", f"{num(a_.m[prim])} of {num(a_.n)} complaints", A.rate(prim))
            + (f'<p class="like-few">{small_note(a_.n)}</p>' if few else "") + "</div></div>")
        ctx = (f'<ul class="like-ctx"><li><span class="like-name">All {adj} insurers in {esc(state)}</span><b>{pc(A.rate(prim))}</b>'
               f'<span class="like-of">of {num(A.n)} complaints.</span></li></ul>')
        made = (f'<p class="like-parts">This company: '
                + ", ".join(f"{esc(st['metrics'][k].lower())} {pc(a_.rate(k))}" for k in parts) + ". Some complaints had both.</p>") if parts else ""
        data = json.dumps(self.like_data(st, ln, co), separators=(",", ":")).replace("</", "<\\/")
        return (
            '<div class="card like" id="like"><h2>How complaints like yours ended</h2>'
            f'{self.like_range(st, ln, co)}'
            f'<div class="controls two"><div><label for="like-what">What happened</label>'
            f'<select id="like-what" disabled>{what}</select></div>{second}</div>'
            f'<div id="like-out" aria-live="polite"><h3 id="like-title">Every complaint against this company</h3>{top}{ctx}{made}</div>'
            '<p class="note">These complaints are already closed. How they ended does not predict how yours will. '
            + self.a(cur, "method/", "How these numbers are counted") + ".</p>"
            + tick_note(f"Dashed line: all {adj} insurers in {state}, for the same kind of complaint.")
            + '<noscript><p class="note">Choosing needs JavaScript. The tables below give the same figures.</p></noscript>'
            f'<script id="like-data" type="application/json">{data}</script></div>')

    def like_range(self, st, ln, co):
        """One or two sentences above the questions that show, before anything is chosen, how far the answer moves
        with the problem and with who filed. Each needs at least two groups big enough for a percentage."""
        prim, like, out = st["primary"], st["like"], []
        by = [(about(ln["key"], t), co["topics"][t]) for t in self.LOOKUP_PROBLEMS
              if t in co["topics"] and co["topics"][t].n >= CELL_MIN]
        if len(by) >= 2:
            out.append("It depends on what went wrong: " + ", ".join(f"<b>{pc(t.rate(prim))}</b> for {esc(words)}" for words, t in by) + ".")
        who = [(seg, co["segments"][seg]) for seg in like["options"] if seg in co["segments"] and co["segments"][seg].n >= CELL_MIN][:2]
        if len(who) == 2 and abs(int(who[0][1].rate(prim) + 0.5) - int(who[1][1].rate(prim) + 0.5)) >= 5:
            out.append(f"And on {like['by']}: " + ", ".join(f"<b>{pc(t.rate(prim))}</b> for {esc(seg[0].lower() + seg[1:])}" for seg, t in who) + ".")
        return f'<p class="like-range">{" ".join(out)} Say what happened to see the complaints that match yours.</p>'

    def company_page(self, st, ln, co, rank):
        cur = self.p_company(st, ln, co)
        a_, A = co["all"], ln["all"]
        prim = st["primary"]
        p, P = a_.rate(prim), A.rate(prim)
        state, adj, brand = st["name"], ln["adj"], co.get("brand", "")
        avg_label = f"{state} average"
        # What sets this company's page apart from the next one: its rank, its last two years and its commonest problem.
        own = " ".join(x for x in (self.rank_text(cur, st, ln, co), year_change(st, co["years"]),
                                   self.problem_text(cur, st, ln, co)) if x)
        lead = (f'<p class="lead">{num(a_.n)} {esc(state)} {adj} insurance complaints named this company'
                + (f", whose policies are sold as {esc(brand)}" if brand else "")
                + f'. <b>{pc(p)}</b> {st["primary_phrase"]}. That is {gap(p, P)} the {pc(P)} for all {adj} insurers in the state.</p>')
        like = self.like_block(cur, st, ln, co)
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {esc(ln["name"])} · {window(st)}</p>'
            f'<h1>{esc(co["name"])}</h1>'
            + (f'<p class="aka">Sold as <b>{esc(brand)}</b></p>' if brand else "")
            # With enough complaints for percentages, the questions come first: the figure a reader meets is the one
            # for complaints like theirs, not one average. The sentence with the overall share follows the figures.
            + (like + self.actions(cur, st, ln, co) + self.figures(cur, st, ln, co) + '<div class="prose after">' + lead if like
               else lead + self.actions(cur, st, ln, co) + self.figures(cur, st, ln, co) + '<div class="prose after">')
            + (f"<p>{own}</p>" if own else "")
            + f'<p>{esc(extra_facts(st, a_, A))}</p>{self.family_link(cur, st, co)}</div></section>',
            f'<section class="sec"><h2>How the complaints ended</h2><div class="card">{metric_list(st, a_, A, avg_label)}'
            f'{tick_note(f"Dashed line: all {adj} insurers in {state}.")}{self.words_key(cur, st)}</div></section>',
        ]
        box = self.quote_box(ln)        # a paid link, when the config names one for this line: right under the main figures
        if box:
            body.append(box)
        if ln.get("rates"):
            body.append(self.rate_block(cur, st, ln, co))
        rows = self.topic_rows(cur, st, ln, co["topics"], ln["topics"], avg_label, largest_first=True)
        if rows:
            body.append(
                '<section class="sec"><h2>By problem and type of claim</h2>'
                f'<p class="sub">{counted(len(rows), "group")} had at least {CELL_MIN} complaints against this company'
                + (", the largest first. " if len(rows) > 1 else ". ") + "One complaint can fall in more than one group.</p>"
                + table(f"{co['name']} · {state} · {ln['name']}", tally_heads(st, "Problem or claim type"), rows, cap=5)
                + tick_note(f"Dashed line: the same kind of complaint across all {adj} insurers in {state}.") + "</section>")
        rows = self.segment_rows(st, co["segments"], ln["segments"], avg_label)
        if rows:
            body.append(f'<section class="sec"><h2>{esc(st["segment_title"])}</h2>'
                        + table(f"{co['name']} · {state} · {ln['name']}", tally_heads(st, st["segment_title"]), rows) + "</section>")
        rows = self.year_rows(st, co["years"])
        if len(rows) > 1:
            body.append('<section class="sec"><h2>Year by year</h2>'
                        + table(f"{co['name']} · by the year the complaint was closed", tally_heads(st, "Year closed"), rows) + "</section>")
        body.append(f'<section class="sec"><h2>File a complaint about this company</h2>{self.file_block(cur, st, co["name"], ln)}</section>')
        near = ln["companies"][max(0, rank - 3):rank] + ln["companies"][rank + 1:rank + 4]
        if near:
            items = "".join(
                f'<li>{self.a(cur, self.p_company(st, ln, c), esc(known(c)))} <span class="n">{pc(c["all"].rate(prim))} of {num(c["all"].n)}</span></li>'
                for c in near)
            all_link = self.a(cur, self.p_line(st, ln), "All %d companies and every claim type" % len(ln["companies"]))
            body.append(f'<section class="sec"><h2>Other {adj} insurers in {esc(state)}</h2><ul class="links">{items}</ul>'
                        f'<p class="more">{all_link}</p></section>')
        body.append(self.source_note(cur, st, ln))
        desc = f"{num(a_.n)} {state} {adj} insurance complaints named {known(co)}. {pc(p)} {st['primary_phrase']}."
        if len(desc) <= 110:
            desc += " See the record by problem and how to file your own."
        self.emit(cur, self.company_title(st, ln, co), desc, "\n".join(x for x in body if x),
                  [(state, self.p_state(st)), (ln["name"], self.p_line(st, ln)), (co["name"], cur)], st=st,
                  scripts=() if self.preview or co["all"].n < CELL_MIN else ("like.js",))

    def topic_page(self, st, ln, topic):
        cur = self.p_topic(st, ln, topic)
        T, A = ln["topics"][topic], ln["all"]
        prim = st["primary"]
        label = topic_label(ln["key"], topic)
        state, adj = st["name"], ln["adj"]
        p = T.rate(prim)
        lead = st.get("topic_lead", {}).get(topic, prim)        # the outcome the opening sentence is about
        phrase = st["primary_phrase"] if lead == prim else st["phrases"][lead]
        lp, LP = T.rate(lead), A.rate(lead)
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {esc(ln["name"])} · {window(st)}</p><h1>{esc(label)}</h1>'
            f'<p class="lead">{num(T.n)} {esc(state)} {adj} insurance complaints were about {esc(about(ln["key"], topic))}. '
            f'<b>{pc(lp)}</b> {phrase}. For all {adj} complaints in the state the figure is {pc(LP)}.</p></section>',
            f'<section class="sec"><h2>How these complaints ended</h2><div class="card">{metric_list(st, T, A, f"all {adj} complaints")}'
            f'{tick_note(f"Dashed line: all {adj} insurance complaints in {state}.")}{self.words_key(cur, st)}</div></section>',
        ]
        # Right under the account of the problem: what a complaint about it usually needs to carry.
        body.insert(1, '<section class="sec"><h2>What to put in a complaint about this</h2><div class="prose"><ul>'
                    + "".join(f"<li>{esc(t)}</li>" for t in tips(ln["key"], topic)) + "</ul>"
                    '<p class="note">These are general points, not legal advice. Use the ones that fit your case, and say '
                    "what you are asking the company to do.</p></div></section>")
        if topic == "claim-delay" and ln["key"] in (st.get("deadlines") or {}).get("lines", ()):
            lead_to = self.deadline_cta(cur, st, f"The time limits in {state} law",
                                        f"{self.deadline_short(st)} The claim deadline check works out each date from yours.")
            if lead_to:
                body.insert(2, lead_to)
        rows = []
        for co in ln["companies"]:
            t = co["topics"].get(topic)
            if t and t.n >= st["min_topic_company"]:
                rows.append((t.n, [self.co_td(cur, st, ln, co)] + tally_cells(st, t, p, f"{state} average")))
        rows.sort(key=lambda r: -r[0])
        body.append(
            f'<section class="sec"><h2>By company</h2><p class="sub">Companies with at least {st["min_topic_company"]} complaints of this kind. '
            "Bigger companies draw more complaints, so compare the percentages. Sort by any column.</p>"
            + table(f"{label} · {state} · {ln['name']}", tally_heads(st, "Company"), [r for _, r in rows], sortable=True, tid="companies")
            + tick_note(f"Dashed line: all complaints of this kind in {state}.") + "</section>")
        others = [t for t in ln["topic_pages"] if t != topic]
        if others:
            items = "".join(f'<li>{self.a(cur, self.p_topic(st, ln, t), esc(topic_label(ln["key"], t)))} '
                            f'<span class="n">{pc(ln["topics"][t].rate(prim))} of {num(ln["topics"][t].n)}</span></li>' for t in others)
            body.append(f'<section class="sec"><h2>Other {adj} insurance problems in {esc(state)}</h2><ul class="links">{items}</ul></section>')
        body.append(f'<section class="sec"><h2>File yours</h2>{self.file_block(cur, st, None, ln)}</section>')
        body.append(self.source_note(cur, st))
        title = fit(f"{label}: {state} {adj} insurance complaints", f"{label}: {state} {adj} complaints")
        desc = (f"{num(T.n)} {state} {adj} insurance complaints were about {about(ln['key'], topic)}. {pc(lp)} "
                f"{phrase}. See the record by company and what to put in a complaint.")
        self.emit(cur, title, desc, "\n".join(body),
                  [(state, self.p_state(st)), (ln["name"], self.p_line(st, ln)), (label, cur)], st=st)

    def line_page(self, st, ln):
        cur = self.p_line(st, ln)
        A, prim = ln["all"], st["primary"]
        state, adj = st["name"], ln["adj"]
        P = A.rate(prim)
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {esc(ln["name"])} · {window(st)}</p>'
            f'<h1>{esc(state)} {adj} insurance complaints</h1>'
            f'<p class="lead">The {esc(st["regulator"])} closed {num(A.n)} {adj} insurance complaints against insurers between '
            f'{month_year(st["from"])} and {long_date(st["to"])}. <b>{pc(P)}</b> {st["primary_phrase"]}.</p>'
            f'<p class="lead">{esc(extra_facts(st, A))}</p>'
            + (f'<p class="lead">{self.most_named(cur, st, ln)}</p>' if len(ln["companies"]) >= 3 else "")
            + (f'<p class="sub">{esc(ln["note"])}</p>' if ln["note"] else "") + "</section>",
            f'<section class="sec"><h2>How the complaints ended</h2><div class="card">{metric_list(st, A)}{self.words_key(cur, st)}</div></section>',
        ]
        box = self.quote_box(ln)        # a paid link, when the config names one for this line: right under the main figures
        if box:
            body.append(box)
        rows = self.topic_rows(cur, st, ln, ln["topics"])
        if rows:
            body.append('<section class="sec"><h2>By problem and type of claim</h2>'
                        '<p class="sub">A complaint can fall in more than one group, so the rows overlap.</p>'
                        + table(f"{state} · {ln['name']} · all insurers", tally_heads(st, "Problem or claim type"), rows) + "</section>")
        rows = self.segment_rows(st, ln["segments"])
        if rows:
            third = self.third(st)
            more = ('<p class="more">' + self.a(cur, self.p_third(st), "Complaints against another driver's insurer, by problem and by insurer")
                    + "</p>" if third and third[1] is ln else "")
            body.append(f'<section class="sec"><h2>{esc(st["segment_title"])}</h2>'
                        + table(f"{state} · {ln['name']} · all insurers", tally_heads(st, st["segment_title"]), rows) + more + "</section>")
        rows = self.year_rows(st, ln["years"])
        if len(rows) > 1:
            body.append('<section class="sec"><h2>Year by year</h2>'
                        + table(f"{state} · {ln['name']} · by the year the complaint was closed", tally_heads(st, "Year closed"), rows) + "</section>")
        rows = [[self.co_td(cur, st, ln, co)] + tally_cells(st, co["all"], P, f"{state} average") for co in ln["companies"]]
        heads, rates = tally_heads(st, "Company"), ln.get("rates")
        per_policy = ""
        if rates:       # the state also publishes policy counts for this line
            heads = heads + [(f"Confirmed per 100,000 policies, {rates['year']}", "num", "num")]
            for row, co in zip(rows, ln["companies"]):
                row.append(self.rate_td(rates, co))
            per_policy = (f" The last column is the number of complaints the state confirmed in {rates['year']} for every 100,000 policies "
                          f"the company had active. A dash means the state lists no policy count for the company, or fewer than "
                          f"{num(rates['floor'])} policies.")
        body.append(
            f'<section class="sec"><h2>Every insurer with enough complaints to count</h2>'
            f'<p class="sub">{len(ln["companies"])} companies drew at least {st["min_company"]} complaints. Bigger companies draw more complaints, '
            f"so compare the percentages, not the counts. Sort by any column.{per_policy}</p>"
            + self.line_families(cur, st, ln)
            + table(f"{state} · {ln['name']} · {window(st)}", heads, rows, sortable=True, tid="companies")
            + tick_note(f"Dashed line: all {adj} insurers in {state}.")
            + ('<p class="more">' + self.a(cur, self.p_rank(st, ln), "See the ranked insurers in one table") + "</p>"
               if self.rank_group(st, ln) else "")
            + ('<p class="more">' + self.rates_link(cur, st, ln, "Compare insurers by complaints per policy") + "</p>" if rates else "")
            + self.download(cur, st, ln) + "</section>")
        body.append(f'<section class="sec"><h2>File yours</h2>{self.file_block(cur, st, None, ln)}</section>')
        body.append(self.source_note(cur, st, ln))
        title = fit(f"{state} {adj} insurance complaints by company: who gets the most",
                    f"{state} {adj} insurance complaints by company")
        top = ln["companies"][:3]
        desc = ((f"Most complaints since {month_year(st['from'])}: "
                 + ", ".join(f"{self.short_co(st, co)} ({num(co['all'].n)})" for co in top) + ". " if len(top) == 3 else "")
                + f"All {len(ln['companies'])} {state} {adj} insurers and how each one's complaints ended, from the state's own records.")
        if not self.preview:
            self.pages[cur + "insurers.csv"] = self.companies_csv(st, ln)
        self.emit(cur, title, desc, "\n".join(body), [(state, self.p_state(st)), (ln["name"], cur)],
                  ld=[self.dataset_ld(st, ln, desc)], st=st)

    def rank_page(self, st, ln):
        group = self.rank_group(st, ln)
        if not group:
            return
        floor, cos = group
        cur = self.p_rank(st, ln)
        prim, A = st["primary"], ln["all"]
        state, adj = st["name"], ln["adj"]
        P = A.rate(prim)
        heads = [("Rank", "num", "rank")] + tally_heads(st, "Company")
        rows = [[td(str(i), "num", i, "Rank"), self.co_td(cur, st, ln, c)] + tally_cells(st, c["all"], P, f"{state} average")
                for i, c in enumerate(cos, 1)]
        first, last = cos[0], cos[-1]
        over = sum(1 for c in cos if int(c["all"].rate(prim) + 0.5) > int(P + 0.5))
        under = sum(1 for c in cos if int(c["all"].rate(prim) + 0.5) < int(P + 0.5))
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {esc(ln["name"])} · {window(st)}</p>'
            f'<h1>{esc(state)} {adj} insurers, ranked by how complaints ended</h1>'
            f'<p class="lead">{len(cos)} {adj} insurers drew at least {floor} complaints. At {esc(known(first))}, '
            f'<b>{pc(first["all"].rate(prim))}</b> {st["primary_phrase"]}, the highest share. At {esc(known(last))} it was '
            f'<b>{pc(last["all"].rate(prim))}</b>, the lowest. Across all {adj} insurers in the state it was {pc(P)}.</p>'
            '<p class="sub">A high share is not a grade. It can mean a company fixes claims once the state asks, or that more of the '
            "complaints against it had merit.</p></section>",
            '<section class="sec"><h2>Every ranked insurer</h2>'
            f'<p class="sub">All {len(cos)} insurers, from the highest share to the lowest: {over} above the {pc(P)} for all {adj} '
            f"insurers, {under} below it. Sort by any column. Bigger companies draw more complaints, so compare the "
            "percentages, not the counts.</p>"
            + table(f"{state} · {ln['name']} · {st['short'][prim]} · {len(cos)} insurers with at least {floor} complaints",
                    heads, rows, sortable=True, tid="ranking", first=(0, "asc"))
            + tick_note(f"Dashed line: all {adj} insurers in {state}.")
            + '<p class="more">' + self.a(cur, self.p_line(st, ln), "All %d companies and every claim type" % len(ln["companies"]))
            + "</p>"
            + ('<p class="more">' + self.rates_link(cur, st, ln, f"See {adj} insurers by complaints per policy") + "</p>"
               if ln.get("rates") else "")
            + self.download(cur, st, ln) + "</section>",
            f'<section class="sec"><h2>File yours</h2>{self.file_block(cur, st, None, ln)}</section>',
            self.source_note(cur, st),
        ]
        title = f"{state} {adj} insurers ranked by how complaints ended"
        desc = (f"All {len(cos)} {state} {adj} insurers with at least {floor} complaints, ranked by how complaints against them "
                f"ended. Highest: {first['name']}, {pc(first['all'].rate(prim))}. Lowest: {last['name']}, {pc(last['all'].rate(prim))}.")
        self.emit(cur, title, desc, "\n".join(body),
                  [(state, self.p_state(st)), (ln["name"], self.p_line(st, ln)), ("Rankings", cur)], st=st)

    def rates_page(self, st, ln):
        """Insurers by confirmed complaints for every 100,000 policies, for a line where the state publishes both counts."""
        rates = ln.get("rates")
        if not rates:
            return
        cur = self.p_rates(st, ln)
        prim, A = st["primary"], ln["all"]
        state, adj, year, floor, listed = st["name"], ln["adj"], rates["year"], rates["floor"], rates["rows"]
        P, share = A.rate(prim), st["short"][prim]
        heads = [("Company", "", "text"), ("Policies", "num", "num"), (f"Confirmed complaints, {year}", "num", "num"),
                 ("Per 100,000 policies", "num", "num"), ("State index", "num", "num"), (share, "", "num")]
        rank = {id(r): 1 + sum(1 for o in listed if o["rate"] < r["rate"]) for r in listed}      # equal rates share a rank

        def cells(r):
            co = r["co"]
            index = td("&ndash;", "num", "", "State index") if r["index"] is None else td(f"{r['index']:.2f}", "num", r["index"], "State index")
            return [self.co_td(cur, st, ln, co) if co else td(esc(r["name"]), "name", r["name"]),
                    td(num(r["policies"]), "num", r["policies"], "Policies"),
                    td(num(r["complaints"]), "num", r["complaints"], f"Confirmed complaints, {year}"),
                    td(f"<b>{rate_text(r['rate'])}</b>", "num", f"{r['rate']:.3f}", "Per 100,000 policies"), index,
                    bar_td(co["all"].m[prim], co["all"].n, share, P, f"{state} average") if co else td("&ndash;", "num", "", share)]

        def ranked(rows):
            return [[td(str(rank[id(r)]), "num", rank[id(r)], "Rank")] + cells(r) for r in rows]

        k = min(10, len(listed) // 2)
        tied = len({r["rate"] for r in listed[:k]}) < k
        columns = (f"Policies are those active on December 31, {year}, which the state calls policies in force. State index is the {esc(st['regulator'])}'s own complaint index, "
                   f"where 1.00 is the average. {esc(share)} is the share of complaints closed {month_year(st['from'])} to "
                   f"{long_date(st['to'])} that {st['primary_phrase']}. A dash there means the company drew fewer than "
                   f"{st['min_company']} complaints in that time.")
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {esc(ln["name"])} · confirmed complaints and policies, {year}</p>'
            f'<h1>{esc(state)} {adj} insurers by complaints per policy</h1>'
            f'<p class="lead">For {year}, the {esc(st["regulator"])} counts {num(rates["complaints"])} confirmed complaints against {adj} '
            f'insurers and {num(rates["policies"])} active {adj} insurance policies at the end of the year. That is '
            f'<b>{rate_text(rates["rate"])}</b> confirmed complaints for every 100,000 policies.</p>'
            '<p class="lead">A confirmed complaint is one where the state found that the company broke a law, a rule or the '
            'policy, or made an error.</p>'
            f'<p class="lead">{len(listed)} insurers had at least {num(floor)} policies. {self.rate_spread(rates)}</p>'
            '<p class="sub">A low rate is not a guarantee. It counts only the complaints the state confirmed, in one year, and it cannot '
            "tell you how a claim of yours will go. Confirmed complaints are rare, so a few more or fewer in a year can move an insurer "
            "a long way up or down these lists.</p></section>",
            '<section class="sec"><h2>Lowest rates</h2>'
            f'<p class="sub">The fewest confirmed complaints in {year} for every 100,000 policies, among insurers with at least {num(floor)} '
            f'policies.{" Where rates are equal, the insurer with more policies is listed first." if tied else ""}</p>'
            + table(f"{state} · {ln['name']} · {year} · lowest rates", [("Rank", "num", "num")] + heads, ranked(listed[:k]))
            + f'<p class="note">{columns}</p>' + tick_note(f"Dashed line: all {adj} insurers in {state}.") + "</section>",
            '<section class="sec"><h2>Highest rates</h2>'
            f'<p class="sub">The most confirmed complaints in {year} for every 100,000 policies, among the same {len(listed)} insurers. '
            f"For all {adj} insurers the rate was {rate_text(rates['rate'])}.</p>"
            + table(f"{state} · {ln['name']} · {year} · highest rates", [("Rank", "num", "num")] + heads, ranked(listed[:-k - 1:-1]))
            + tick_note(f"Dashed line: all {adj} insurers in {state}.") + "</section>",
            f'<section class="sec"><h2>Every insurer with at least {num(floor)} policies</h2>'
            '<p class="sub">The largest come first. Sort by any column.</p>'
            + table(f"{state} · {ln['name']} · {year} · {len(listed)} insurers", heads,
                    [cells(r) for r in sorted(listed, key=lambda r: (-r["policies"], r["name"]))], sortable=True, tid="insurers")
            + '<p class="more">' + self.a(cur, self.p_line(st, ln), f"How {adj} insurance complaints ended, company by company") + "</p>"
            + ('<p class="more">' + self.a(cur, self.p_rank(st, ln), "Insurers ranked by how complaints ended") + "</p>"
               if self.rank_group(st, ln) else "") + "</section>",
            '<section class="sec"><h2>How to read these figures</h2><div class="prose"><ul>'
            "<li>Confirmed means the state found that the company broke a law, a rule or a policy term, or was otherwise in error. "
            "Complaints the state did not confirm are not in this count.</li>"
            f"<li>Complaints are counted over the whole of {year}. Policies are counted on one day, December 31. For a company that "
            "grew or shrank a lot during the year, the rate is less exact.</li>"
            "<li>A complaint can come from someone who is not the company's customer, such as a person making a claim against one of "
            "its policyholders. The rate is not the share of customers who complained.</li>"
            "<li>The state counts by legal company. One brand can sell policies through several companies, and each has its own rate.</li>"
            f"<li>Insurers with fewer than {num(floor)} policies are not listed. At that size a single complaint moves the rate by "
            f"{rate_text(per_100k(1, floor))}, and for smaller insurers it moves the rate more. Insurers the state's policy file does not "
            "list have no rate at all.</li></ul></div></section>",
            f'<section class="sec"><h2>File yours</h2>{self.file_block(cur, st, None, ln)}</section>',
            self.source_note(cur, st, ln),
        ]
        hi = listed[-1]
        title = f"{state} {adj} insurers by complaints per policy"
        desc = (f"Confirmed complaints for every 100,000 policies at {len(listed)} {state} {adj} insurers in {year}, from the state's "
                f"own counts. All insurers: {rate_text(rates['rate'])}. Highest: {hi['name']}, {rate_text(hi['rate'])}.")
        self.emit(cur, title, desc, "\n".join(body),
                  [(state, self.p_state(st)), (ln["name"], self.p_line(st, ln)), ("Complaints per policy", cur)], st=st)

    # ---------- an insurer that sells under one name through several companies ----------
    def family_link(self, cur, st, co):
        """One sentence on a company page that leads to the page adding up the companies of its family. Or nothing."""
        fam = co.get("family")
        if not fam or self.preview:
            return ""
        return (f'<p class="lead fam">One of {num(fam["count"])} {esc(fam["name"])} companies in the {esc(st["name"])} records. '
                + self.a(cur, self.p_family(st, fam), f"See the {esc(fam['name'])} companies together") + ".</p>")

    def family_rate(self, st, part):
        """One sentence setting a family's confirmed complaints against its policies, for a line that has policy counts."""
        ln = part["line"]
        rates = ln.get("rates")
        recs = [m["co"]["policy"] for m in part["members"] if m["co"] and m["co"].get("policy")]
        if not rates or not recs:
            return ""
        policies, complaints = sum(r["policies"] for r in recs), sum(r["complaints"] for r in recs)
        if policies < rates["floor"]:
            return ""
        if len(recs) > 1:
            which, them = f"{spelled(len(recs))} of the companies in this table are matched to the state's policy file. Between them they", "them"
        else:
            which, them = "One of the companies in this table is matched to the state's policy file. It", "it"
        return (f'<p class="lead">{which} had {num(policies)} active {ln["adj"]} insurance policies at the end of {rates["year"]}, and '
                f'{esc(st["name"])} confirmed {counted(complaints, "complaint")} against {them} that year. That is '
                f'<b>{rate_text(per_100k(complaints, policies))}</b> confirmed complaints for every 100,000 policies, against '
                f'{rate_text(rates["rate"])} for all {ln["adj"]} insurers in the state. '
                + self.rates_link(cur=self.p_family(st, part["family"]), st=st, ln=ln, text="Every insurer by complaints per policy") + ".</p>")

    def family_page(self, st, fam):
        cur = self.p_family(st, fam)
        state, prim, name = st["name"], st["primary"], fam["name"]
        short = name[4:] if name.startswith("The ") else name      # after a number or "the": "the 4 Hartford companies"
        shown = [part for part in fam["lines"].values() if part["all"].n >= CELL_MIN]       # the lines worth a section
        for part in fam["lines"].values():
            part["family"] = fam
        total = fam["all"]
        links = ", ".join(f'<a href="{esc(url)}">{esc(words)}</a>' for url, words in fam["sources"])
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {esc(name)} · {window(st)}</p>'
            f"<h1>{esc(name)} companies in {esc(state)}</h1>"
            f'<p class="lead">{esc(name)} sells insurance in {esc(state)} through more than one company, and the state files each '
            f"complaint under the company that wrote the policy. This page adds up the {num(fam['count'])} {esc(short)} companies in "
            f"the {esc(st['regulator'])}'s records: <b>{num(total.n)}</b> complaints closed between {month_year(st['from'])} and "
            f"{long_date(st['to'])}.</p>"
            f'<p class="lead">Your policy names one of these companies. Look on the first page of your policy (the declarations page) or on the adjuster\'s letter, '
            "then open that company's own page from the lists below.</p></section>"]
        # ---- every line side by side
        if len(shown) > 1:
            rows = [[td(self.a(cur, self.p_line(st, part["line"]), esc(part["line"]["name"])), "name", part["line"]["name"])]
                    + tally_cells(st, part["all"], part["line"]["all"].rate(prim), f"all {part['line']['adj']} insurers")
                    for part in shown]
            body.append('<section class="sec"><h2>By type of insurance</h2>'
                        + table(f"{name} companies · {state}", tally_heads(st, "Type of insurance"), rows)
                        + tick_note(f"Dashed line: every insurer in {state} for that type of insurance.") + "</section>")
        # ---- one section for each line
        for part in shown:
            ln, tally, adj = part["line"], part["all"], part["line"]["adj"]
            A = ln["all"]
            p, P = tally.rate(prim), A.rate(prim)
            members = part["members"]
            trend = year_change(st, part["years"])
            if len(members) > 1:
                drew = f"{spelled(len(members))} {esc(short)} companies drew {num(tally.n)} {esc(state)} {adj} insurance complaints"
            else:
                drew = f"One {esc(short)} company, {esc(members[0]['name'])}, drew {num(tally.n)} {esc(state)} {adj} insurance complaints"
            out = [f'<section class="sec"><h2>{esc(name)} {esc(ln["name"].lower())}</h2>'
                   f'<p class="lead">{drew}. <b>{pc(p)}</b> '
                   f'{st["primary_phrase"]}. That is {gap(p, P)} the {pc(P)} for all {adj} insurers in the state.'
                   + (f" {trend}" if trend else "") + "</p>"
                   f'<div class="card" style="margin:16px 0">{metric_list(st, tally, A, f"{state} average")}'
                   f'{tick_note(f"Dashed line: all {adj} insurers in {state}.")}</div>']
            rows = [[self.co_td(cur, st, ln, m["co"])] + tally_cells(st, m["all"], P, f"{state} average") for m in members if m["co"]]
            if rows:
                out.append(table(f"{name} companies · {state} · {ln['name']}", tally_heads(st, "Company"), rows))
            rest = [m for m in members if not m["co"]]
            if rest:
                out.append('<p class="note">Also counted above, with too few complaints for a page of their own: '
                           + "; ".join(f'{esc(m["name"])}, {counted(m["all"].n, "complaint")}' for m in rest) + ".</p>")
            rate = self.family_rate(st, part)
            if rate:
                out.append(rate)
            topics = OrderedDict(sorted(((t, x) for t, x in part["topics"].items() if x.n >= CELL_MIN), key=lambda kv: -kv[1].n)[:8])
            rows = self.topic_rows(cur, st, ln, topics, ln["topics"], f"{state} average")
            if len(rows) > 1:
                out.append(f'<h3 class="q">What the complaints were about</h3>'
                           f'<p class="sub">The {spelled(len(rows)).lower()} groups named most often. One complaint can fall in more than one group.</p>'
                           + table(f"{name} companies · {state} · {ln['name']}", tally_heads(st, "Problem or claim type"), rows)
                           + tick_note(f"Dashed line: the same kind of complaint across all {adj} insurers in {state}."))
            rows = self.year_rows(st, part["years"])
            if len(rows) > 1:
                out.append('<h3 class="q">Year by year</h3>'
                           + table(f"{name} companies · {ln['name']} · by the year the complaint was closed", tally_heads(st, "Year closed"), rows))
            body.append("".join(out) + "</section>")
        # ---- how the list of companies is known, and what the totals leave in and out
        minor = [part for part in fam["lines"].values() if part["all"].n < CELL_MIN]
        notes = [f"{esc(fam['listed'])} Read in {FAMILIES_READ}: {links}.",
                 "A complaint that names two of these companies is counted for each of them, as it is on their own pages."]
        if minor:
            notes.append("The total also takes in " + " and ".join(
                f'{counted(part["all"].n, "complaint")} about {esc(part["line"]["name"].lower())}' for part in minor)
                + ", too few to break out.")
        body.append('<section class="sec"><h2>Which companies are counted</h2><div class="prose"><ul>'
                    + "".join(f"<li>{n}</li>" for n in notes) + "</ul></div>" + self.compare_links(cur, st, fam) + "</section>")
        body.append(f'<section class="sec"><h2>File a complaint about a {esc(name)} company</h2>'
                    '<p class="sub">Name the company exactly as your policy does. The state looks the complaint up under that name.</p>'
                    f"{self.file_block(cur, st)}</section>")
        body.append(self.source_note(cur, st, next((part["line"] for part in shown if part["line"].get("rates")), None)))
        title = fit(f"{name} complaints in {state}: all {fam['count']} companies, how they ended",
                    f"{name} complaints in {state}: {fam['count']} companies, how they ended",
                    f"{name} complaints in {state}: how they ended")
        by_line = ", ".join(f"{part['line']['adj']} {pc(part['all'].rate(prim))}" for part in shown[:4])
        desc = (f"{num(total.n)} complaints against {num(fam['count'])} {short} companies, closed by the {st['regulator']} "
                f"since {month_year(st['from'])}. {st['title_phrase'].capitalize()}: {by_line}.")
        self.emit(cur, title, desc, "\n".join(body), [(state, self.p_state(st)), (f"{name} companies", cur)], st=st)

    def home_families(self, cur):
        """Under the home page's lookup: the well-known insurers of each state, each leading to the page that adds it up."""
        rows = "".join(
            f'<p class="famrow"><b>{esc(st["name"])}</b> '
            + " · ".join(self.a(cur, self.p_family(st, fam), esc(fam["name"])) for fam in st["families"]) + "</p>"
            for st in self.states if st.get("families"))
        if not rows or self.preview:
            return ""
        return ('<section class="sec"><h2>Insurers by the name on your card</h2><div class="fams"><p class="sub">In Texas the company '
                "on your policy is often a county mutual whose name differs from the brand on your card. One insurer often uses "
                f"several companies in a state, and these pages add them up.</p>{rows}</div></section>")

    def line_families(self, cur, st, ln):
        """Above a line's table of companies: the insurers that appear in it under more than one name."""
        found = [fam for fam in st.get("families", ()) if ln["key"] in fam["lines"]
                 and any(m["co"] for m in fam["lines"][ln["key"]]["members"])]
        if not found or self.preview:
            return ""
        return ('<p class="famrow"><b>Added up by insurer</b> '
                + " · ".join(self.a(cur, self.p_family(st, fam), esc(fam["name"])) for fam in found) + "</p>")

    def families_block(self, cur, st):
        """The state page's list of the insurers that are spread over several companies. Nothing when there are none."""
        if not st.get("families") or self.preview:
            return ""
        items = "".join(
            f'<li>{self.a(cur, self.p_family(st, fam), esc(fam["name"]))} <span class="n">{num(fam["count"])} companies · '
            f'{num(fam["all"].n)} complaints</span></li>' for fam in st["families"])
        return ('<section class="sec"><h2>One insurer, several companies</h2>'
                f'<p class="sub">The state files a complaint under the company that wrote the policy, so a well-known insurer is '
                "spread over several pages. These pages add each one up.</p>"
                f'<ul class="links">{items}</ul></section>')

    # ---------- plain words, the numbers to take away, and a page to print ----------
    def words_key(self, cur, st):
        """Under a page's main bars: what each one means in a sentence, folded away until asked for."""
        if self.preview:
            return ""
        items = "".join(f"<li><b>{esc(term)}.</b> {esc(meaning)}</li>" for term, meaning in st["plain"])
        return (f'<details class="key"><summary>What these words mean</summary><ul>{items}</ul>'
                f'<p>{self.a(cur, "words/", "More words explained")} · {self.a(cur, "method/", "The exact definitions")}</p></details>')

    def words_page(self):
        """Every word a reader may not know, in everyday language, with an address of its own to link to."""
        cur = "words/"

        def group(heading, sub_, rows):
            items = "".join(f'<li id="{anchor}"><b>{esc(term)}.</b> {esc(meaning)}</li>' for anchor, term, meaning in rows)
            return (f'<section class="sec"><h2>{esc(heading)}</h2>' + (f'<p class="sub">{sub_}</p>' if sub_ else "")
                    + f'<div class="prose"><ul class="words">{items}</ul></div></section>')

        offices = " ".join(f"In {st['name']} it is the {st['regulator']}." for st in self.states)
        people = WORDS_PEOPLE[:5] + [("department", "State insurance department",
                                      f"The state office that licenses insurers and takes complaints about them. {offices}")] + WORDS_PEOPLE[5:]
        parts = ['<section class="head"><p class="kicker">Plain words</p><h1>What the words mean</h1>'
                 '<p class="lead">Insurance has its own vocabulary, and so do complaint records. This page puts the words used on '
                 "this site into everyday language.</p>"
                 '<p class="lead">These are general meanings. A policy or a law can define a word more narrowly, and for your own '
                 "claim that wording is the one that counts. Nothing here is legal advice.</p></section>"]
        for st in self.states:
            rows = [(f"{st['slug']}-{re.sub('[^a-z]+', '-', term.lower()).strip('-')}", term, meaning) for term, meaning in st["plain"]]
            parts.append(group(f"How a complaint ended: {st['name']}",
                               f"The {esc(st['regulator'])} records how each complaint ended. These are its labels, as these pages use "
                               f'them. {self.a(cur, "method/", "The exact definitions")}.', rows))
        parts.append(group("People and companies", "", people))
        parts.append(group("Words on a policy and a claim", "", WORDS_CLAIM))
        parts.append(group("Words about the numbers", "", WORDS_NUMBERS))
        parts.append('<section class="sec"><h2>A word that is missing or wrong</h2><div class="prose">'
                     f"<p>Write to {MAIL}. This page is kept in step with the rest of the site.</p></div></section>")
        self.emit(cur, "What the words mean", "Insurance and complaint-record words in everyday language: confirmed complaint, "
                  "actual cash value, total loss, prior authorization, third party and more.", "\n".join(parts), [("Words explained", cur)])

    DATA_FILES = [
        ("insurers.csv", "One row for each insurer, type of insurance and outcome"),
        ("problems.csv", "One row for each problem, type of insurance and outcome"),
        ("years.csv", "One row for each year, type of insurance and outcome"),
    ]

    def data_files(self):
        """Every count on the site in three files of one shape, for anyone who wants to work with the numbers."""
        def sheet(head, rows):
            buf = io.StringIO()
            w = csv.writer(buf, lineterminator="\n")
            w.writerow(head)
            w.writerows(rows)
            return buf.getvalue()

        def outcomes(st, tally):
            """(outcome, complaints with it, its share to one decimal or nothing for a group under CELL_MIN)."""
            return [(label, tally.m[k], f"{tally.rate(k):.1f}" if tally.n >= CELL_MIN else "") for k, label in st["metrics"].items()]

        tail = ["complaints", "outcome", "complaints_with_outcome", "share_percent"]
        insurers, problems, years = [], [], []
        for st in self.states:
            through = st["to"].isoformat()
            for ln in st["lines"].values():
                for co in ln["companies"]:
                    insurers += [[st["name"], ln["name"], co["name"], co.get("brand", ""), co["all"].n, o, n, share, through]
                                 for o, n, share in outcomes(st, co["all"])]
                for t, tally in ln["topics"].items():
                    problems += [[st["name"], ln["name"], topic_label(ln["key"], t), tally.n, o, n, share, through]
                                 for o, n, share in outcomes(st, tally)]
                for y, tally in sorted(ln["review"]["whole"].items()):
                    if date(y, 1, 1) < st["from"]:
                        continue                    # a year the four years only partly hold
                    whole = "no" if y == st["to"].year and (st["to"].month, st["to"].day) != (12, 31) else "yes"
                    d = tally.median_days()
                    years += [[st["name"], ln["name"], y, whole, tally.n, o, n, share,
                               "" if d is None or tally.timed() < CELL_MIN else f"{d:g}", through] for o, n, share in outcomes(st, tally)]
        self.pages["data/insurers.csv"] = sheet(["state", "type_of_insurance", "company", "known_as"] + tail + ["records_through"], insurers)
        self.pages["data/problems.csv"] = sheet(["state", "type_of_insurance", "problem"] + tail + ["records_through"], problems)
        self.pages["data/years.csv"] = sheet(["state", "type_of_insurance", "year_closed", "whole_year"] + tail
                                             + ["half_closed_within_days", "records_through"], years)

    def data_page(self):
        """For people who work with the numbers: the files, what each column holds, how to cite, and what a group may print."""
        cur = "data/"
        self.data_files()
        states = " and ".join(st["name"] for st in self.states)
        files = "".join(f'<li><a href="{name}">{name}</a> <span class="n">{esc(what)}</span></li>' for name, what in self.DATA_FILES)
        columns = [
            ("state, type_of_insurance", "Where the complaint was filed and the kind of insurance."),
            ("company, known_as", "The company's legal name as the state lists it, and the better-known name its policies are sold under, where there is one."),
            ("problem", "What the complaint was about. One complaint can be about more than one problem."),
            ("year_closed, whole_year", "The year the state closed the complaint. whole_year is no for a year that is still running."),
            ("complaints", "Complaints in the group."),
            ("outcome", "One of the ways the state records a complaint as ending. Each outcome has its own row."),
            ("complaints_with_outcome", "How many of the group's complaints ended that way. One complaint can have more than one outcome."),
            ("share_percent", f"That count as a percentage of the group. Empty for a group of fewer than {CELL_MIN} complaints."),
            ("half_closed_within_days", "The number of days within which half of the group's complaints were closed, counted from filing."),
            ("records_through", "The newest day in the state's records when the file was made."),
        ]
        rows = [[td(f"<code>{esc(name)}</code>", "name", name), td(esc(what), "", None, "What it holds")] for name, what in columns]
        handouts = "".join(f"<li>{self.a(cur, self.p_handout(st), f'{st["name"]}: a short guide to filing a complaint')}"
                           + self.in_spanish(cur, st) + "</li>" for st in self.states if st.get("process"))
        lines_csv = "".join(
            f'<li>{self.a(cur, self.p_line(st, ln) + "insurers.csv", f"{st["name"]} {ln["adj"]} insurers")} '
            f'<span class="n">one row for each insurer, every outcome in a column</span></li>'
            for st in self.states for ln in st["lines"].values())
        through = "; ".join(f"{st['name']} through {long_date(st['to'])}" for st in self.states)
        parts = [
            '<section class="head"><p class="kicker">For researchers, reporters and community groups</p><h1>Use the data</h1>'
            f'<p class="lead">Every count on this site can be downloaded, checked and reused. The files cover {esc(states)} and are '
            "made again every week from each state's own records.</p>"
            f'<p class="lead">Reuse is free with credit to {SITE_NAME}. You do not need to ask.</p></section>',
            '<section class="sec"><h2>The files</h2>'
            '<p class="sub">Three files in the same shape. Each opens in any spreadsheet program. A row is one group of complaints and '
            f'one way they ended, so a group has a row for each outcome.</p><ul class="links">{files}</ul>'
            f'<p class="note">Records: {esc(through)}.</p></section>',
            '<section class="sec"><h2>What each column holds</h2>'
            + table("The columns of the three files", [("Column", "", "text"), ("What it holds", "", "text")], rows)
            + f'<p class="note">The outcomes are each state\'s own labels. {self.a(cur, "words/", "What they mean in plain words")} · '
            f'{self.a(cur, "method/", "The exact definitions, sources and limits")}</p></section>',
            '<section class="sec"><h2>One table for each type of insurance</h2>'
            '<p class="sub">The same counts laid out the way the pages show them: one row for each insurer.</p>'
            f'<ul class="links">{lines_csv}</ul></section>',
            '<section class="sec"><h2>How to cite</h2><div class="prose">'
            f"<p>{SITE_NAME}, {SITE_URL}/, with the address of the page or file you used and the date its records run through. "
            "Every page gives a line to copy at the bottom.</p>"
            f'<p>The files and tables are free to reuse under the <a href="{LICENSE_URL}">{LICENSE_NAME}</a>. The underlying '
            "records belong to the state agencies named as the sources.</p></div></section>",
            '<section class="sec"><h2>What the numbers can and cannot support</h2><div class="prose"><ul>'
            "<li>They show how complaints ended, as the state recorded it. They do not show why.</li>"
            "<li>A complaint that ended with payment does not prove the complaint caused the payment.</li>"
            "<li>A company that insures more people draws more complaints. Compare shares, or complaints for every 100,000 "
            "policies where the state publishes policy counts.</li>"
            "<li>A complaint that names two companies is counted for each. A complaint about two problems is counted under each.</li>"
            f'<li>{self.a(cur, "about/", "How the pages are made and checked")}.</li></ul></div></section>',
            ('<section class="sec"><h2>For community groups and clinics</h2>'
             '<p class="sub">Each guide prints on one sheet of paper, front and back: how to file, what happens next and what the state\'s records show. '
             f'Print it, copy it and hand it out.</p><ul class="links">{handouts}</ul>'
             '<p class="note">Any page on this site prints without its menus and buttons.</p></section>') if handouts else "",
            '<section class="sec"><h2>Ask for a count that is not here</h2><div class="prose">'
            f"<p>If your work needs a cut of these records that the pages do not show, write to {MAIL} and say what you need. "
            "Corrections are welcome at the same address.</p></div></section>",
        ]
        desc = (f"Download every count on {SITE_NAME} as CSV: how {states} insurance complaints ended, by insurer, problem and year. "
                "Free to reuse with credit.")
        ld = {"@context": "https://schema.org", "@type": "Dataset",
              "name": f"{SITE_NAME}: how state insurance complaints ended, by insurer, problem and year",
              "description": desc, "url": f"{SITE_URL}/{cur}", "license": LICENSE_URL, "isAccessibleForFree": True,
              "creator": {"@type": "Organization", "name": SITE_NAME, "url": f"{SITE_URL}/"},
              "temporalCoverage": f"{min(st['from'] for st in self.states).isoformat()}/{max(st['to'] for st in self.states).isoformat()}",
              "spatialCoverage": [st["name"] for st in self.states], "isBasedOn": [st["source_url"] for st in self.states],
              "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "name": what,
                                "contentUrl": f"{SITE_URL}/{cur}{name}"} for name, what in self.DATA_FILES]}
        self.emit(cur, "Use the data", desc, "\n".join(x for x in parts if x), [("Use the data", cur)], ld=[ld])

    @staticmethod
    def p_handout(st):
        return f"{st['slug']}/complaint-guide/"

    def in_spanish(self, cur, st):
        """A short link to a state's guide in Spanish, to sit after a link to the English one. Nothing without one."""
        to = self.p_guia(st)
        return f' <span class="n">· <a href="{self.rel(cur, to)}" hreflang="es" lang="es">en español</a></span>' if to else ""

    def handout_page(self, st):
        """A sheet to print and hand out: how to file in a state, what happens next and what its records show."""
        proc = st.get("process")
        if not proc:
            return
        cur = self.p_handout(st)
        state, reg, prim = st["name"], st["regulator"], st["primary"]
        # A page to hand out carries its sources once, at the foot, and not after every line.
        steps = "".join(f"<li><span>{esc(text)}</span></li>" for text, _ in proc["steps"])
        limits = "".join(f"<li>{esc(text)}</li>" for text, _ in proc["limits"])
        used = list(dict.fromkeys(key for _, key in list(proc["steps"]) + list(proc["limits"])))
        sources = "; ".join(f'<a href="{esc(proc["pages"][key][1])}">{esc(proc["pages"][key][0])}</a>' for key in used)
        shares = (f"<li>Share of complaints that {st['primary_phrase']}: "
                  + ", ".join(f"{ln['adj']} {pc(ln['all'].rate(prim))}" for ln in st["lines"].values()) + ".</li>")
        wait = " ".join(x for x in (self.wait_text(st), self.recent_wait_text(st)) if x)
        body = [
            f'<section class="head guide"><p class="kicker">{esc(state)} · a guide to print and share</p>'
            f"<h1>How to file an insurance complaint in {esc(state)}</h1>"
            f'<p class="lead">Filing a complaint with the {esc(reg)} is free. {esc(proc["summary"])}</p>'
            '<p class="cta"><button class="btn solid" type="button" onclick="window.print()">Print this guide</button>'
            + (f' <a class="btn" href="{self.rel(cur, self.p_guia(st))}" hreflang="es" lang="es">Esta guía en español</a>'
               if self.p_guia(st) else "") + "</p></section>",
            f'<section class="sec"><h2>Three things to do</h2>{self.file_block(cur, st)}</section>',
            f'<section class="sec"><h2>The steps, as the department describes them</h2><ol class="steps">{steps}</ol></section>',
            f'<section class="sec"><h2>What the department says it cannot do</h2><div class="prose"><ul>{limits}</ul></div></section>',
            f'<section class="sec"><h2>What happened to other people\'s complaints</h2>'
            f'<p class="sub">From the {esc(reg)}\'s own records, {window(st)}.</p>'
            f'<div class="prose"><ul>{shares}<li>{esc(wait)}</li>'
            "<li>A complaint that ended with payment does not prove the complaint caused the payment. Past complaints do not "
            "predict yours.</li></ul></div></section>",
        ]
        short = self.deadline_short(st) if self.p_deadline(st) else ""
        if short:
            body.append('<section class="sec"><h2>How long the insurer has on the claim itself</h2><div class="prose">'
                        f"<p>{esc(short)} " + self.a(cur, self.p_deadline(st), "Check your own dates") + ".</p></div></section>")
        body.append(f'<p class="note">The steps and limits are the department\'s own account, put in plain words, from these pages as '
                    f'they read in {esc(proc["read"])}: {sources}. The department\'s own words are the ones that count.</p>')
        body.append(f'<p class="note">Free to print, copy and hand out, with credit to {SITE_NAME}, {SITE_URL}/{cur}. {SITE_NAME} is '
                    "independent: it is not a law firm, an insurer or a government agency. Nothing here is legal advice. "
                    f"Records through {long_date(st['to'])}.</p>")
        title = fit(f"How to file an insurance complaint in {state}: a guide to print", f"How to file an insurance complaint in {state}")
        desc = (f"A short guide to filing a complaint with the {reg}: what to do, what happens next and how past complaints "
                "ended. Prints on one sheet. Free to copy and share.")
        self.emit(cur, title, desc, "\n".join(body), [(state, self.p_state(st)), ("Guide to print", cur)], st=st,
                  alt=self.guide_pair(st))

    # ---------- the guide in Spanish ----------
    @staticmethod
    def p_guia(st):
        """The address of a state's guide in Spanish. None for a state without one."""
        es = st.get("es")
        return f"{st['slug']}/{es['slug']}/" if es and st.get("process") else None

    def guide_pair(self, st):
        """A state's guide in each language, for the head of both pages: (language code, path). English is the default."""
        if not self.p_guia(st):
            return ()
        return (("en", self.p_handout(st)), ("es", self.p_guia(st)), ("x-default", self.p_handout(st)))

    @staticmethod
    def es_links(es, text):
        """A Spanish sentence from the config as HTML: [words](key) becomes a link to the page with that key."""
        return re.sub(r"\[([^\]]+)\]\((\w+)\)", lambda m: f'<a href="{esc(es["pages"][m[2]][1])}">{m[1]}</a>', esc(text))

    @staticmethod
    def dias(lo, hi):
        """A number of days, or a spread of them, in Spanish: '1 día', '45 días', '44 o 45 días', 'entre 21 y 33 días'."""
        if lo == hi:
            return "1 día" if lo == 1 else f"{lo} días"
        return f"{lo} o {hi} días" if hi - lo == 1 else f"entre {lo} y {hi} días"

    def espera(self, st):
        """How long complaints took, in Spanish: the whole window, then the newest year. The same figures as the English guide."""
        waits = sorted(int(d + 0.5) for d in (ln["all"].median_days() for ln in st["lines"].values()) if d is not None)
        if not waits:
            return ""
        said = (f"La mitad de las quejas se cerraron en un plazo de {self.dias(waits[0], waits[-1])} desde que se presentaron"
                + ("." if waits[0] == waits[-1] else ", según el tipo de seguro."))
        recent = self.recent_waits(st)
        if recent:
            year, running = recent[0][:4], recent[0].endswith("so far")
            lo, hi = recent[1][0], recent[1][-1]
            said += (f" Para las quejas cerradas {'en lo que va de' if running else 'en'} {year} "
                     f"{'fue' if lo == hi == 1 else 'fueron'} {self.dias(lo, hi)}.")
        return said

    @staticmethod
    def plazos(st):
        """The three time limits of the claim deadline check, in one Spanish sentence, from the numbers in odds/deadlines.py."""
        r = deadlines.RULES
        plazo = lambda rule: f"{rule['count']} {'días hábiles' if rule['kind'] == 'business' else 'días'}"      # noqa: E731
        return (f"La ley de {st['name']} le da a la aseguradora {plazo(r['ack'])} para confirmar que recibió una reclamación "
                f"hecha con la póliza de usted, {plazo(r['decide'])} para aceptarla o rechazarla, contados desde que recibe todo "
                f"lo que pidió, y {plazo(r['pay'])} para pagar una vez que acepta.")

    def guia_page(self, st):
        """A state's guide in Spanish: before filing, how to file, what happens next and what the records show.

        The words are this site's own, kept in the config beside the English ones. The figures are the ones the
        English guide gives, worked out from the same records.
        """
        cur = self.p_guia(st)
        if not cur:
            return
        es, state, prim = st["es"], st["name"], st["primary"]
        reg = es["regulator"]
        steps = lambda items: '<ol class="steps">' + "".join(f"<li><span>{x}</span></li>" for x in items) + "</ol>"      # noqa: E731
        builder = (f'<a href="{self.rel(cur, writer_es.WRITER_PATH)}">herramienta en español que arma el resumen con sus '
                   "respuestas</a>")
        before = [self.es_links(es, x) for x in es["before"]] + [
            "Busque su número de reclamación (en inglés, «claim number») y el nombre completo de la compañía. Los dos están en "
            "las cartas de la compañía o en la primera página de su póliza, la que dice qué está cubierto («declarations page»).",
            "Escriba un resumen corto con fechas: cuándo reportó la reclamación, cuándo pidió una respuesta por última vez y "
            f"qué le dijeron. Junte copias de las cartas, las fotos y los presupuestos de reparación. Este sitio tiene una {builder}.",
        ]
        shares = (f"<li>Porcentaje de las quejas que {esc(es['primary_phrase'])}: "
                  + ", ".join(f"{LINES[ln['key']]['es']} {pc(ln['all'].rate(prim))}" for ln in st["lines"].values()) + ".</li>")
        wait = self.espera(st)
        words = PALABRAS + [es["primary_word"]]
        body = [
            f'<section class="head guide"><p class="kicker">{esc(state)} · guía en español para imprimir y compartir</p>'
            f"<h1>Cómo presentar una queja contra una aseguradora en {esc(state)}</h1>"
            f'<p class="lead">Presentar una queja ante el {esc(reg)} ({esc(es["short"])}, por sus siglas en inglés) es gratis. '
            f'{esc(es["summary"])}</p>'
            '<p class="cta"><button class="btn solid" type="button" onclick="window.print()">Imprimir esta guía</button> '
            f'<a class="btn" href="{self.rel(cur, self.p_handout(st))}" hreflang="en" lang="en">This guide in English</a></p></section>',
            f'<section class="sec"><h2>Antes de presentar la queja</h2>{steps(before)}</section>',
            f'<section class="sec"><h2>Cómo presentar la queja</h2>{steps(self.es_links(es, x) for x in es["file"])}</section>',
            f'<section class="sec"><h2>Qué pasa después, según el departamento</h2>'
            f'{steps(self.es_links(es, x) for x in es["steps"])}</section>',
            '<section class="sec"><h2>Lo que el departamento dice que no puede hacer</h2><div class="prose"><ul>'
            + "".join(f"<li>{self.es_links(es, x)}</li>" for x in es["limits"]) + "</ul></div></section>",
            '<section class="sec"><h2>Qué pasó con las quejas de otras personas</h2>'
            f'<p class="sub">Según los registros del propio {esc(reg)}: quejas cerradas de {mes(st["from"])} al {fecha(st["to"])}.</p>'
            f'<div class="prose"><ul>{shares}' + (f"<li>{esc(wait)}</li>" if wait else "")
            + "<li>Que una queja haya terminado con un pago no prueba que la queja haya causado el pago. Las quejas de otras personas "
            "no predicen cómo terminará la suya.</li><li>"
            + self.a(cur, self.p_state(st), f"Vea cómo terminaron las quejas contra su aseguradora en {esc(state)}")
            + " (páginas en inglés).</li></ul></div></section>",
        ]
        if self.p_deadline(st):
            body.append('<section class="sec"><h2>Cuánto tiempo tiene la aseguradora para la reclamación misma</h2><div class="prose">'
                        f"<p>{esc(self.plazos(st))} " + self.a(cur, self.p_deadline(st), "Revise sus propias fechas")
                        + " (página en inglés).</p></div></section>")
        body.append('<section class="sec"><h2>Palabras en inglés que va a encontrar</h2><div class="prose"><ul class="words">'
                    + "".join(f'<li><b lang="en">{esc(word)}</b>: {esc(meaning)}</li>' for word, meaning in words)
                    + "</ul></div></section>")
        body.append(f'<section class="sec"><h2>{esc(es["more_title"])}</h2><ul class="links">'
                    + "".join(f'<li><a href="{esc(es["pages"][key][1])}">{esc(es["pages"][key][0])}</a></li>' for key in es["more"])
                    + "</ul></section>")
        body.append(f'<p class="note">{esc(es["note"])} Lo que cuenta es lo que dice el propio departamento. '
                    f"Esta guía se puede imprimir, copiar y repartir gratis, dando crédito a {SITE_NAME}, "
                    f"{SITE_URL}/{cur}. {SITE_NAME} es independiente: no es un bufete de abogados, ni una aseguradora, "
                    f"ni una agencia del gobierno. Nada de lo que hay aquí es asesoría legal. Registros hasta el {fecha(st['to'])}.</p>")
        title = f"Cómo presentar una queja contra una aseguradora en {state}"
        desc = (f"Guía gratis en español para presentar una queja contra una aseguradora ante el {reg}: los pasos y cómo "
                "terminaron otras quejas.")
        ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": desc, "inLanguage": "es",
              "url": f"{SITE_URL}/{cur}", "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": f"{SITE_URL}/"}}
        self.emit(cur, title, desc, "\n".join(body), [(state, self.p_state(st)), ("Guía en español", cur)], st=st, ld=[ld],
                  lang="es", alt=self.guide_pair(st))

    # ---------- a year set against the years before it ----------
    @staticmethod
    def review_lines(st, rv):
        """The lines of a state with enough complaints in the year and in the year before it for the two to be compared."""
        counts = lambda ln: [ln["review"][rv["part"]].get(y, Tally()).n for y in (rv["year"], rv["year"] - 1)]      # noqa: E731
        return [ln for ln in st["lines"].values() if min(counts(ln)) >= CELL_MIN]

    @staticmethod
    def review_words(st, rv):
        """When the year's complaints were closed, and the same for the year before: two phrases that start with a preposition."""
        if rv["part"] == "early":
            return f"between January 1 and {long_date(st['to'])}", f"in the same days of {rv['year'] - 1}"
        return f"in {rv['year']}", f"in {rv['year'] - 1}"

    def review_total(self, st, rv):
        """Complaints closed in the year and in the year before it, over the lines the page compares."""
        tallies = [ln["review"][rv["part"]] for ln in self.review_lines(st, rv)]
        return sum(t[rv["year"]].n for t in tallies), sum(t[rv["year"] - 1].n for t in tallies)

    def review_sentence(self, st, rv):
        """A year in one sentence, for the pages that lead to its page."""
        now, before = self.review_total(st, rv)
        in_y, in_b = self.review_words(st, rv)
        return f"{num(now)} complaints closed {in_y}, {more_or_fewer(now, before)} {in_b}."

    def review_facts(self, cur, st, rv):
        """A year's main figures as plain statements for the findings page, each one also on the year's own page."""
        lines = self.review_lines(st, rv)
        Y, part, prim = rv["year"], rv["part"], st["primary"]
        in_y, in_b = self.review_words(st, rv)
        now, before = self.review_total(st, rv)
        pair = lambda ln: (ln["review"][part][Y], ln["review"][part][Y - 1])      # noqa: E731
        facts = [f"The {esc(st['regulator'])} closed <b>{num(now)}</b> complaints against insurers {in_y}, "
                 f"{more_or_fewer(now, before)} {in_b} ({num(before)})."]
        if len(lines) > 1:
            facts.append("By type of insurance: " + "; ".join(
                f"{ln['adj']} {up_or_down(pair(ln)[0].n, pair(ln)[1].n)}, {num(pair(ln)[0].n)} against {num(pair(ln)[1].n)}"
                for ln in lines) + ".")
        shares = []
        for ln in lines:
            t1, t0 = pair(ln)
            d = int(t1.rate(prim) + 0.5) - int(t0.rate(prim) + 0.5)
            shares.append(f"{ln['adj']} {pc(t1.rate(prim))}" + (", unchanged" if d == 0 else
                                                              f", {'up' if d > 0 else 'down'} {points(d)} from {pc(t0.rate(prim))}"))
        facts.append(f"Share that {st['primary_phrase']}: " + "; ".join(shares) + ".")
        waits = [(ln, pair(ln)) for ln in lines if min(pair(ln)[0].timed(), pair(ln)[1].timed()) >= CELL_MIN]
        if waits:
            facts.append("Days within which half of the complaints were closed, counted from filing: " + "; ".join(
                f"{ln['adj']} {int(t1.median_days() + 0.5)}, against {int(t0.median_days() + 0.5)}" for ln, (t1, t0) in waits) + ".")
        return facts

    def home_reviews(self, cur):
        """The home page's way in to each state's newest year page. Nothing when there are none."""
        found = [(st, rv) for st in self.states for rv in st.get("reviews", ())[:1] if self.review_lines(st, rv)]
        if not found or self.preview:
            return ""
        items = "".join(f'<li>{self.a(cur, self.p_review(st, rv["year"]), f"{st["name"]} insurance complaints in {rv["year"]}")} '
                        f'<span class="n">{esc(self.review_sentence(st, rv))}</span></li>' for st, rv in found)
        return ('<section class="sec"><h2>The year in numbers</h2><p class="sub">Each state\'s newest year set against the one '
                f'before it.</p><ul class="links">{items}</ul></section>')

    def reviews_block(self, cur, st):
        """The state page's way in to its year pages. Nothing when the state has none."""
        found = [rv for rv in st.get("reviews", ()) if self.review_lines(st, rv)]
        if not found or self.preview:
            return ""
        items = "".join(f'<li>{self.a(cur, self.p_review(st, rv["year"]), f"{st["name"]} insurance complaints in {rv["year"]}")} '
                        f'<span class="n">{esc(self.review_sentence(st, rv))}</span></li>' for rv in found)
        return ('<section class="sec"><h2>Year by year</h2>'
                '<p class="sub">Each year set against the one before it: how many complaints the state closed, how they ended, '
                f'what they were about and which insurers they named.</p><ul class="links">{items}</ul></section>')

    def review_page(self, st, rv):
        """One year of a state's complaints against the years before: how many, how they ended, about what, naming whom."""
        lines = self.review_lines(st, rv)
        if not lines:
            return
        cur = self.p_review(st, rv["year"])
        state, prim, reg, to = st["name"], st["primary"], st["regulator"], st["to"]
        Y, part = rv["year"], rv["part"]
        B, early = Y - 1, part == "early"
        in_y, in_b = self.review_words(st, rv)
        b_head = f"{B}, same days" if early else str(B)          # the column of the year before
        y_word = f"{Y} so far" if early else str(Y)
        days = f"January 1 to {to:%B} {to.day}"
        short = st["short"][prim]

        def T(ln, y):
            return ln["review"][part].get(y, Tally())

        now, before = self.review_total(st, rv)
        kinds = [ln["adj"] for ln in lines]
        kinds = kinds[0] if len(kinds) == 1 else ", ".join(kinds[:-1]) + " and " + kinds[-1]
        head = [f'<section class="head"><p class="kicker">{esc(state)} · complaints closed '
                f'{days + ", " + str(Y) if early else "in " + str(Y)}</p><h1>{esc(state)} insurance complaints in {Y}</h1>'
                f'<p class="lead">The {esc(reg)} closed <b>{num(now)}</b> complaints against {kinds} insurers {in_y}. That is '
                f"{more_or_fewer(now, before)} {in_b}, when it closed {num(before)}.</p>"]
        if len(lines) > 1:
            head.append('<p class="lead">By type of insurance: '
                        + ", ".join(f"{ln['adj']} {up_or_down(T(ln, Y).n, T(ln, B).n)}" for ln in lines) + ".</p>")
        first = lines[0]
        d1, d0 = T(first, Y).median_days(), T(first, B).median_days()
        if d1 is not None and d0 is not None and min(T(first, Y).timed(), T(first, B).timed()) >= CELL_MIN:
            same = int(d1 + 0.5) == int(d0 + 0.5)
            head.append(f'<p class="lead">Half of the {first["adj"]} insurance complaints closed in {y_word} had been open '
                        f"{days_text(d1)} or less. {in_b[0].upper() + in_b[1:]} the figure was "
                        f"{'the same' if same else days_text(d0)}.</p>")
        if early:
            head.append(f'<p class="lead">The year is not over in the records, which run through {long_date(to)}. Every year on '
                        f"this page is counted over the same days, {days}.</p>")
        body = ["".join(head) + "</section>"]

        # ---- how many
        rows = [[td(self.a(cur, self.p_line(st, ln), esc(ln["name"])), "name", ln["name"]),
                 td(num(T(ln, Y).n), "num", T(ln, Y).n, str(Y)), td(num(T(ln, B).n), "num", T(ln, B).n, b_head),
                 td(moved_text(T(ln, Y).n, T(ln, B).n), "num", moved(T(ln, Y).n, T(ln, B).n), "Change")] for ln in lines]
        if len(lines) > 1:
            rows.append([td("All of these", "name", "~"), td(num(now), "num", now, str(Y)), td(num(before), "num", before, b_head),
                         td(moved_text(now, before), "num", moved(now, before), "Change")])
        body.append('<section class="sec"><h2>How many complaints</h2>'
                    + table(f"{state} · complaints closed {days + ' of each year' if early else 'in each year'}",
                            [("Type of insurance", "", "text"), (str(Y), "num", "num"), (b_head, "num", "num"), ("Change", "num", "num")],
                            rows) + "</section>")

        # ---- how they ended, and how long they took
        rows, notes = [], []
        short = st["title_phrase"].capitalize()        # the outcome in the fewest accurate words, for column heads
        for ln in lines:
            t1, t0 = T(ln, Y), T(ln, B)
            rows.append([td(self.a(cur, self.p_line(st, ln), esc(ln["name"])), "name", ln["name"]),
                         bar_td(t1.m[prim], t1.n, f"{short}, {Y}", t0.rate(prim), b_head),
                         td(pc(t0.rate(prim)), "num", f"{t0.rate(prim):.3f}", f"{short}, {B}"),
                         days_cell(t1, f"Half closed within, {Y}"), days_cell(t0, f"Half closed within, {B}")])
            d = int(t1.rate(prim) + 0.5) - int(t0.rate(prim) + 0.5)
            went = "the same as" if d == 0 else f"{'up' if d > 0 else 'down'} {points(d)} from"
            note = (f"<b>{esc(ln['name'])}.</b> {pc(t1.rate(prim))} {st['primary_phrase']}, {went} "
                    f"{'' if d == 0 else pc(t0.rate(prim)) + ' '}{in_b}.")
            others = [(abs(t1.rate(k) - t0.rate(k)), k) for k in st["metrics"] if k != prim and max(t1.m[k], t0.m[k]) >= CELL_MIN]
            if others and max(others)[0] >= 3:
                k = max(others)[1]
                note += (f" Of the state's other labels, the one that moved most was {esc(st['metrics'][k].lower())}: "
                         f"{num(t1.m[k])} complaints ({pc(t1.rate(k))}), against {num(t0.m[k])} ({pc(t0.rate(k))}).")
            notes.append(f"<li>{note}</li>")
        body.append('<section class="sec"><h2>How they ended, and how long they took</h2>'
                    f'<p class="sub">The share that {st["primary_phrase"]}, and the number of days within which half of the '
                    f'complaints were closed, counted from the day each was filed.{" Both years are counted over the same days." if early else ""}</p>'
                    + table(f"{state} · {y_word} against {b_head}",
                            [("Type of insurance", "", "text"), (f"{short}, {Y}", "", "num"), (f"{short}, {B}", "num", "num"),
                             (f"Half closed within, {Y}", "num", "num"), (f"Half closed within, {B}", "num", "num")], rows)
                    + tick_note(f"Dashed line: the same share {in_b}.")
                    + f'<div class="prose" style="margin-top:16px"><ul>{"".join(notes)}</ul></div></section>')

        # ---- every whole year the window holds: bars, a panel for each line, each bar with its value
        shown = [y for y in rv["years"] if all(T(ln, y).n >= CELL_MIN for ln in lines)]
        if len(shown) > 1:
            label = lambda y: f"{y} so far" if early and y == Y else str(y)      # noqa: E731
            when = f"{days} of {{}}" if early else "{}"
            dated = all(T(ln, y).timed() >= CELL_MIN for ln in lines for y in shown)
            charts = [
                ("Complaints closed", False, [(ln["name"], [
                    (label(y), T(ln, y).n, num(T(ln, y).n), f"{num(T(ln, y).n)} {ln['adj']} complaints closed {when.format(y)}")
                    for y in shown]) for ln in lines]),
                (st["short"][prim], True, [(ln["name"], [
                    (label(y), T(ln, y).rate(prim), pc(T(ln, y).rate(prim)),
                     f"{num(T(ln, y).m[prim])} of {num(T(ln, y).n)} complaints closed {when.format(y)}")
                    for y in shown]) for ln in lines]),
            ]
            if dated:
                charts.append(("Days within which half were closed", False, [(ln["name"], [
                    (label(y), T(ln, y).median_days(), days_text(T(ln, y).median_days()),
                     f"Half of {num(T(ln, y).timed())} dated complaints closed {when.format(y)}")
                    for y in shown]) for ln in lines]))
            body.append('<section class="sec"><h2>Year by year</h2>'
                        f'<p class="sub">Each year these pages cover{", over the same days of each year" if early else ""}. '
                        "Within a chart every bar is drawn to the same scale. The page for each type of insurance gives every "
                        "outcome the state records, year by year.</p>"
                        + "".join(f'<h3 class="q">{esc(h)}</h3>{year_bars(panels, share)}' for h, share, panels in charts)
                        + "</section>")

        # ---- what the complaints were about
        out = []
        for ln in lines:
            t1, t0 = ln["review_topics"][part].get(Y, {}), ln["review_topics"][part].get(B, {})
            n = lambda src, t: src[t].n if t in src else 0      # noqa: E731
            found = sorted((t for t in ln["topics"] if max(n(t1, t), n(t0, t)) >= CELL_MIN), key=lambda t: -n(t1, t))[:8]
            rows = []
            for t in found:
                label = topic_label(ln["key"], t)
                name = self.a(cur, self.p_topic(st, ln, t), esc(label)) if t in ln["topic_pages"] else esc(label)
                rows.append([td(name, "name", label), td(num(n(t1, t)), "num", n(t1, t), str(Y)),
                             td(num(n(t0, t)), "num", n(t0, t), b_head),
                             td(moved_text(n(t1, t), n(t0, t)), "num", moved(n(t1, t), n(t0, t)), "Change")])
            if len(rows) > 1:
                out.append(f'<h3 class="q">{esc(ln["name"])}</h3>'
                           + table(f"{state} · {ln['name']} · the problems named most often in {y_word}",
                                   [("Problem or claim type", "", "text"), (str(Y), "num", "num"), (b_head, "num", "num"),
                                    ("Change", "num", "num")], rows))
        if out:
            body.append('<section class="sec"><h2>What the complaints were about</h2>'
                        f'<p class="sub">The problems named most often in {y_word}, each set against {in_b[3:]}. One complaint '
                        "can fall in more than one group, so the rows add up to more than the total.</p>" + "".join(out) + "</section>")

        # ---- the insurers whose counts moved most
        out = []
        for ln in lines:
            pairs = []
            for co in ln["companies"]:
                a, b = co["review"][part].get(Y, Tally()).n, co["review"][part].get(B, Tally()).n
                if max(a, b) >= st["min_company"] and a != b:
                    pairs.append((a - b, co, a, b))
            ups = sorted((x for x in pairs if x[0] > 0), key=lambda x: (-x[0], x[1]["name"]))[:5]
            downs = sorted((x for x in pairs if x[0] < 0), key=lambda x: (x[0], x[1]["name"]))[:5]
            rows = [[self.co_td(cur, st, ln, co), td(num(a), "num", a, str(Y)), td(num(b), "num", b, b_head),
                     td(f"{'+' if diff > 0 else '&minus;'}{num(abs(diff))}", "num", diff, "Change in complaints"),
                     # a percentage of a handful of complaints says little, so it is left out below CELL_MIN
                     td(moved_text(a, b) if b >= CELL_MIN else "&ndash;", "num", moved(a, b) if b >= CELL_MIN else "", "Change")]
                    for diff, co, a, b in ups + downs[::-1]]
            if len(rows) > 1:
                out.append(f'<h3 class="q">{esc(ln["name"])}</h3>'
                           + table(f"{state} · {ln['name']} · the largest rises and falls, {y_word} against {b_head}",
                                   [("Company", "", "text"), (str(Y), "num", "num"), (b_head, "num", "num"),
                                    ("Change in complaints", "num", "num"), ("Change", "num", "num")], rows)
                           + ('<p class="more">' + self.rates_link(cur, st, ln, f"{state} {ln['adj']} insurers by complaints per policy")
                              + "</p>" if ln.get("rates") else ""))
        if out:
            body.append('<section class="sec"><h2>Insurers with the largest rises and falls</h2>'
                        f'<p class="sub">Up to five companies with the largest rise in complaints and five with the largest fall, among '
                        f'those with at least {st["min_company"]} complaints in either year. A count is not a grade: a company that '
                        "insures more people draws more complaints, and these counts are not set against the number of policies. "
                        "A complaint that names two companies is counted for each.</p>" + "".join(out) + "</section>")

        # ---- how to read it
        notes = ["A complaint is counted in the year the department closed it, not the year it was filed. Complaints that are "
                 "still open are not in the records, and a year in which the department closes complaints faster takes in "
                 "some that would otherwise have closed the year after."]
        if early:
            notes.append(f"{Y} is counted through {long_date(to)}, the newest day in the records, and every other year over "
                         f"the same days, {days}. The figures on this page change as the last days of the year are added.")
        notes += ["A complaint about two types of insurance is counted under each.",
                  "The outcomes are the state's own labels on its own records. The records do not say why a share moved. A "
                  "change in how the department labels complaints shows up here in the same way as a change in what insurers did.",
                  "A complaint that ended with payment does not prove the complaint caused the payment. "
                  + self.a(cur, "method/", "How each outcome is defined") + "."]
        body.append('<section class="sec"><h2>How to read these figures</h2><div class="prose"><ul>'
                    + "".join(f"<li>{x}</li>" for x in notes) + "</ul></div></section>")
        others = [o for o in st["reviews"] if o is not rv and self.review_lines(st, o)]
        items = "".join(f'<li>{self.a(cur, self.p_review(st, o["year"]), f"{state} insurance complaints in {o["year"]}")}</li>' for o in others)
        items += "".join(f"<li>{self.a(cur, to_, esc(q))}</li>" for q, to_ in self.asked(st))
        items += "".join("<li>" + self.a(cur, self.p_line(st, ln), esc(f"{state} {ln['adj']} insurance complaints, insurer by insurer"))
                         + "</li>" for ln in st["lines"].values())
        body.append(f'<section class="sec"><h2>More on {esc(state)} complaints</h2><ul class="links">{items}</ul></section>')
        body.append(self.source_note(cur, st))
        title = fit(f"{state} insurance complaints in {Y}: the year in numbers", f"{state} insurance complaints in {Y}")
        desc = (f"The {reg} closed {num(now)} complaints against insurers {in_y}, {more_or_fewer(now, before)} {in_b}. "
                "By type of insurance, problem and insurer.")
        self.emit(cur, title, desc, "\n".join(body), [(state, self.p_state(st)), (str(Y), cur)], st=st)

    def state_page(self, st):
        cur = self.p_state(st)
        state, prim = st["name"], st["primary"]
        total = sum(ln["all"].n for ln in st["lines"].values())
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {window(st)}</p><h1>{esc(state)} insurance complaints</h1>'
            f'<p class="lead">These pages follow {num(total)} complaints against insurers that the {esc(st["regulator"])} closed between '
            f'{month_year(st["from"])} and {long_date(st["to"])}, and what happened to each one. The numbers come from the department\'s own records.</p></section>']
        for ln in st["lines"].values():
            A = ln["all"]
            rows = [[self.co_td(cur, st, ln, co)] + tally_cells(st, co["all"], A.rate(prim), f"{state} average")
                    for co in ln["companies"][:8]]
            body.append(
                f'<section class="sec"><h2>{esc(ln["name"])}</h2>'
                f'<p class="lead">{num(A.n)} complaints. <b>{pc(A.rate(prim))}</b> {st["primary_phrase"]}. {esc(extra_facts(st, A))}</p>'
                f'<div class="card" style="margin:16px 0">{metric_list(st, A)}</div>'
                + table(f"{state} · {ln['name']} · the eight companies with the most complaints", tally_heads(st, "Company"), rows)
                + '<p class="more">' + self.a(cur, self.p_line(st, ln), "All %d companies and every claim type" % len(ln["companies"]))
                + (" · " + self.rates_link(cur, st, ln, "Insurers by complaints per policy") if ln.get("rates") else "") + "</p></section>")
        body.append(self.families_block(cur, st))
        body.append(self.reviews_block(cur, st))
        qa = self.short_answers(st)
        if self.p_third(st):
            qa.append(self.third_answer(st))
        qa += ([self.most_answer(st)] if self.has_most(st) else []) + ([self.common_answer(st)] if self.has_common(st) else [])
        body.append('<section class="sec"><h2>Common questions</h2><div class="prose">'
                    + "".join(f'<h3 class="q">{esc(q)}</h3><p>{esc(a)} {self.a(cur, to, esc(more))}.</p>' for q, a, more, to in qa)
                    + "</div></section>")
        faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": f"{a} {more}: {SITE_URL}/{to}"}}
            for q, a, more, to in qa]}
        lead_to = self.deadline_cta(cur, st, "How long an insurer has to pay a claim",
                                    f"{self.deadline_short(st)} Enter your dates and the claim deadline check works out each one.")
        if lead_to:
            body.append(lead_to)
        guide = ('<p class="more">' + self.a(cur, self.p_handout(st), "A short guide to print and share")
                 + (f' · <a href="{self.rel(cur, self.p_guia(st))}" hreflang="es" lang="es">Guía en español</a>'
                    if self.p_guia(st) else "") + "</p>"
                 if st.get("process") and not self.preview else "")
        body.append(f'<section class="sec"><h2>File a complaint in {esc(state)}</h2>{self.file_block(cur, st)}{guide}</section>')
        body.append(self.source_note(cur, st))
        title = f"{state} insurance complaints: how they ended"
        desc = f"What happened to {num(total)} insurance complaints closed by the {st['regulator']}, by company and type of claim."
        self.emit(cur, title, desc, "\n".join(body), [(state, cur)], ld=[faq], st=st)

    # ---------- the three question pages of a state ----------
    def short_answers(self, st):
        """One sentence for each of a state's three questions: (question, answer, words for the link, the page)."""
        prim = st["primary"]
        by_share = sorted(st["lines"].values(), key=lambda ln: ln["all"].rate(prim))
        lo, hi = by_share[0], by_share[-1]
        if lo is hi:
            works = f"{pc(lo['all'].rate(prim))} of {lo['name'].lower()} complaints {st['primary_phrase']}, and the share changes with the problem."
        else:
            works = (f"It depends on the type of insurance and on the problem: the share of complaints that {st['primary_phrase']} "
                     f"ran from {pc(lo['all'].rate(prim))} for {lo['name'].lower()} to {pc(hi['all'].rate(prim))} for {hi['name'].lower()}.")
        took = " ".join(x for x in (self.wait_text(st), self.recent_wait_text(st)) if x)
        after = (st.get("process") or {}).get("summary") or "The department sends your complaint to the company and reviews its response."
        (q1, to1), (q2, to2), (q3, to3) = self.questions(st)
        return [(q1, works, "See the figures by problem and by insurer", to1),
                (q2, took, "See the share closed within 30, 60 and 90 days", to2),
                (q3, after, "See each step, and what the records show", to3)]

    @staticmethod
    def wait_text(st):
        """How long a complaint took over the whole window, in one sentence."""
        waits = sorted(int(d + 0.5) for d in (ln["all"].median_days() for ln in st["lines"].values()) if d is not None)
        if not waits:
            return "The records used here do not carry the dates needed to say."
        if waits[0] == waits[-1]:
            return f"Half of the complaints were closed within {counted(waits[0], 'day')} of being filed."
        span = "or" if waits[-1] - waits[0] == 1 else "to"
        return (f"Half of the complaints were closed within {waits[0]} {span} {waits[-1]} days of being filed, depending on "
                "the type of insurance.")

    @staticmethod
    def recent_waits(st):
        """The same wait for the newest year in which every line has at least 100 dated complaints.

        Returns (the year in words, each line's median in whole days, shortest first), or None.
        """
        to = st["to"]
        for y in (to.year, to.year - 1):
            tallies = [ln["review"]["whole"].get(y) for ln in st["lines"].values()]
            if tallies and all(t is not None and t.timed() >= 100 for t in tallies):
                running = y == to.year and (to.month, to.day) != (12, 31)
                return (f"{y} so far" if running else str(y)), sorted(int(t.median_days() + 0.5) for t in tallies)
        return None

    def recent_wait_text(self, st):
        """One sentence on the newest year's wait, to follow the sentence on the whole window. Nothing when it cannot be said."""
        recent = self.recent_waits(st)
        if not recent or not any(ln["all"].median_days() is not None for ln in st["lines"].values()):
            return ""
        lo, hi = recent[1][0], recent[1][-1]
        days = counted(lo, "day") if lo == hi else f"{lo} {'or' if hi - lo == 1 else 'to'} {hi} days"
        return f"For complaints closed in {recent[0]} it was {days}."

    def wait_years(self, st):
        """The time page's table of the wait by the year a complaint was closed, a column for each line. Nothing without two years."""
        lines = list(st["lines"].values())
        years = [y for y in range(st["from"].year, st["to"].year + 1) if date(y, 1, 1) >= st["from"]]
        running = (st["to"].month, st["to"].day) != (12, 31)
        kept = [y for y in years if any(ln["review"]["whole"].get(y, Tally()).timed() >= CELL_MIN for ln in lines)]
        if len(kept) < 2:
            return ""
        label = lambda y: f"{y} so far" if running and y == st["to"].year else str(y)      # noqa: E731
        panels = []
        for ln in lines:
            tallies = [(y, ln["review"]["whole"].get(y, Tally())) for y in kept]
            panels.append((ln["name"], [
                (label(y), t.median_days(), days_text(t.median_days()), f"Half of {num(t.timed())} dated complaints closed in {y}")
                for y, t in tallies if t.timed() >= CELL_MIN]))
        return ('<section class="sec"><h2>By the year the complaint was closed</h2>'
                '<p class="sub">The number of days within which half of the complaints were closed, counted from the day each was '
                "filed. The pace has not been the same from year to year, so the newest year says more about a complaint filed "
                "now than the four years together. Every bar is drawn to the same scale.</p>"
                + year_bars(panels) + "</section>")

    @staticmethod
    def src(st, key, full=False):
        """A link to the regulator page that a step or a limit was read from. `full` names the regulator too."""
        label, url = st["process"]["pages"][key]
        name = f"{st['regulator']}, {label}" if full else label
        return f'<span class="src">Source: <a href="{esc(url)}">{esc(name)}</a>.</span>'

    def sourced(self, st, items, tag="li", wrap=False):
        """A list of statements read from the regulator's pages: (the items as HTML, a note naming the source).

        When every statement comes from the same page, the page is named once under the list and not after each item.
        """
        one = len({key for _, key in items}) == 1
        inner = ("<span>{}</span>" if wrap else "{}")
        out = "".join(f"<{tag}>" + inner.format(esc(text) + ("" if one else " " + self.src(st, key))) + f"</{tag}>"
                      for text, key in items)
        return out, (" " + self.src(st, items[0][1], full=True) if one else "")

    def more_questions(self, cur, st):
        """Links from a question page to the state's other question pages and to its ledgers."""
        items = "".join(f"<li>{self.a(cur, to, esc(q))}</li>" for q, to in self.asked(st) if to != cur)
        items += "".join("<li>" + self.a(cur, self.p_line(st, ln), esc(f"{st['name']} {ln['adj']} insurance complaints, insurer by insurer"))
                         + "</li>" for ln in st["lines"].values())
        items += "".join(f'<li>{self.a(cur, self.p_review(st, rv["year"]), f"{st["name"]} insurance complaints in {rv["year"]}")}</li>'
                         for rv in st.get("reviews", ()) if self.review_lines(st, rv) and self.p_review(st, rv["year"]) != cur)
        if st.get("process") and cur != self.p_handout(st):
            items += "<li>" + self.a(cur, self.p_handout(st), f"How to file in {st['name']}: a short guide to print") + "</li>"
        return f'<section class="sec"><h2>More on {esc(st["name"])} complaints</h2><ul class="links">{items}</ul></section>'

    def outcome_table(self, cur, st, caption):
        """How complaints ended for each line of insurance in a state: one row a line, every outcome the state records."""
        rows = [[td(self.a(cur, self.p_line(st, ln), esc(ln["name"])), "name", ln["name"])] + tally_cells(st, ln["all"])
                for ln in st["lines"].values()]
        return table(caption, tally_heads(st, "Type of insurance"), rows)

    def claim_problems(self, st, ln):
        """The problems of a line that can be compared on the state's main outcome, from the highest share to the lowest.

        Problems that are not about a claim (a refund, a cancelled policy) are led by another outcome and are left out.
        """
        prim, other = st["primary"], st.get("topic_lead", {})
        pool = ln["topic_pages"] if len(ln["topic_pages"]) >= 2 else list(ln["topics"])
        found = [t for t in pool if other.get(t, prim) == prim and ln["topics"][t].n >= CELL_MIN]
        return sorted(found, key=lambda t: -ln["topics"][t].rate(prim))

    def works_page(self, st):
        """Does filing a complaint work? The main outcome by line, by problem and from insurer to insurer."""
        cur = self.p_works(st)
        state, prim, reg = st["name"], st["primary"], st["regulator"]
        lines = list(st["lines"].values())
        total = sum(ln["all"].n for ln in lines)
        question = self.questions(st)[0][0]
        by_share = sorted(lines, key=lambda ln: ln["all"].rate(prim))
        lo, hi = by_share[0], by_share[-1]
        spread = (f"For {esc(lo['name'].lower())} the share was <b>{pc(lo['all'].rate(prim))}</b>." if lo is hi else
                  f"The share ran from <b>{pc(lo['all'].rate(prim))}</b> for {esc(lo['name'].lower())} to "
                  f"<b>{pc(hi['all'].rate(prim))}</b> for {esc(hi['name'].lower())}.")
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {window(st)}</p><h1>{esc(question)}</h1>'
            '<p class="lead">It depends on the type of insurance and on the problem.</p>'
            f'<p class="lead">The {esc(reg)} closed {num(total)} complaints against insurers between {month_year(st["from"])} and '
            f'{long_date(st["to"])}. This page counts how many {st["primary_phrase"]}. {spread}</p>'
            '<p class="lead">A complaint that ended with payment does not prove the complaint caused the payment. Some of those '
            "claims would have been paid anyway.</p></section>",
            '<section class="sec"><h2>By type of insurance</h2>'
            f'<p class="sub">The first share is the one this site leads with: complaints that {st["primary_phrase"]}. '
            "The other columns are the other outcomes the state records.</p>"
            + self.outcome_table(cur, st, f"{state} · every type of insurance · {window(st)}") + "</section>",
        ]
        items = []
        for ln in lines:
            found = self.claim_problems(st, ln)
            if len(found) < 2:
                continue

            def one(t, ln=ln):
                label = esc(topic_label(ln["key"], t).lower())
                name = self.a(cur, self.p_topic(st, ln, t), label) if t in ln["topic_pages"] else label
                return f"{name}, {pc(ln['topics'][t].rate(prim))} of {counted(ln['topics'][t].n, 'complaint')}"

            items.append(f"<li><b>{esc(ln['name'])}.</b> Highest share: {one(found[0])}. Lowest share: {one(found[-1])}.</li>")
        if items:
            left_out = (" Problems that are not about a claim, such as refunds and cancelled policies, are left out of this comparison."
                        if st.get("topic_lead") else "")
            body.append('<section class="sec"><h2>By problem</h2>'
                        f'<p class="sub">The share that {st["primary_phrase"]} was not the same for every problem. A complaint can '
                        f"fall in more than one group.{left_out}</p>"
                        f'<div class="prose"><ul>{"".join(items)}</ul></div></section>')
        items = []
        for ln in lines:
            floor, cos = self.compared(st, ln)
            if len(cos) < 2 or cos[0]["all"].n < CELL_MIN or cos[-1]["all"].n < CELL_MIN:
                continue
            hi, lo = cos[0], cos[-1]
            more = (self.a(cur, self.p_rank(st, ln), f"See all {len(cos)}, ranked") if self.rank_group(st, ln)
                    else self.a(cur, self.p_line(st, ln), f"See all {len(ln['companies'])} insurers"))
            items.append(f"<li><b>{esc(ln['name'])}.</b> Among the {len(cos)} insurers with at least {floor} complaints, the share ran "
                         f"from {pc(lo['all'].rate(prim))} at {esc(known(lo).rstrip('.'))} to {pc(hi['all'].rate(prim))} at "
                         f"{esc(known(hi).rstrip('.'))}. {more}.</li>")
        if items:
            body.append('<section class="sec"><h2>From insurer to insurer</h2>'
                        '<p class="sub">A high share is not a grade. It can mean a company fixes claims once the state asks, or that '
                        "more of the complaints against it had merit.</p>"
                        f'<div class="prose"><ul>{"".join(items)}</ul></div></section>')
        body.append('<section class="sec"><h2>What these figures cannot tell you</h2><div class="prose"><ul>'
                    "<li>Past outcomes do not predict the outcome of your complaint.</li>"
                    "<li>The records show how a complaint ended, not why it ended that way.</li>"
                    "<li>The outcomes are the state's own labels on its own records. "
                    + self.a(cur, "method/", "How each one is defined") + ".</li></ul></div></section>")
        body.append(self.more_questions(cur, st))
        body.append(f'<section class="sec"><h2>File a complaint in {esc(state)}</h2>{self.file_block(cur, st)}</section>')
        body.append(self.source_note(cur, st))
        desc = (f"What the {reg}'s own records show about how complaints ended, by type of insurance, by problem and "
                "from insurer to insurer.")
        title = fit(question, f"Does a complaint to the {reg} work?")
        self.emit(cur, title, desc, "\n".join(body), [(state, self.p_state(st)), ("Does a complaint work?", cur)], st=st)

    def time_page(self, st):
        """How long does a complaint take? Median days from filing to closing, and the share closed within 30, 60 and 90."""
        cur = self.p_time(st)
        state, reg = st["name"], st["regulator"]
        question = self.short_answers(st)[1][0]
        answer, recent = self.wait_text(st), self.recent_wait_text(st)
        limits = (30, 60, 90)
        heads = ([("Type of insurance", "", "text"), ("Complaints with both dates", "num", "num"), ("Half closed within", "num", "num")]
                 + [(f"Closed within {d} days", "num", "num") for d in limits])
        rows = []
        for ln in st["lines"].values():
            t = ln["all"]
            n, d = t.timed(), t.median_days()
            row = [td(self.a(cur, self.p_line(st, ln), esc(ln["name"])), "name", ln["name"]),
                   td(num(n), "num", n, "Complaints with both dates"),
                   td(days_text(d) if d is not None else "&ndash;", "num", "" if d is None else f"{d:g}", "Half closed within")]
            for limit in limits:
                lab = f"Closed within {limit} days"
                if n >= CELL_MIN:       # a share only for a group big enough to carry one
                    k = t.closed_within(limit)
                    row.append(td(f'<span data-tip="{num(k)} of {num(n)} complaints">{pc(pct(k, n))}</span>', "num", f"{pct(k, n):.3f}", lab))
                else:
                    row.append(td("&ndash;", "num", "", lab))
            rows.append(row)
        said = (st.get("process") or {}).get("time")
        whole = (st.get("process") or {}).get("time_whole")
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {window(st)}</p><h1>{esc(question)}</h1>'
            f'<p class="lead">{esc(answer)} The other half took longer.</p>'
            + (f'<p class="lead">{esc(recent)}</p>' if recent else "")
            + (f'<p class="lead">{esc(whole[0])} {self.src(st, whole[1], full=True)}</p>' if whole else "")
            + (f'<p class="lead">{esc(said[0])} {self.src(st, said[1], full=True)}</p>' if said else "") + "</section>",
            '<section class="sec"><h2>By type of insurance</h2>'
            f'<p class="sub">Days from the date the {esc(reg)} recorded the complaint to the date it closed it, for complaints '
            f"closed {month_year(st['from'])} to {long_date(st['to'])}.</p>"
            + table(f"{state} · days from filing to closing · {window(st)}", heads, rows) + "</section>",
            self.wait_years(st),
            '<section class="sec"><h2>How to read these figures</h2><div class="prose"><ul>'
            "<li>The count starts when the department records the complaint. Time spent with the company before that is not in it.</li>"
            "<li>Only closed complaints are counted. Recent complaints that are still open will add to the longer times once "
            "they close, so the newest months can look faster than they turn out to be.</li>"
            "<li>These are past complaints. Yours may take more time or less.</li></ul></div></section>",
            self.deadline_cta(cur, st, "How long the insurer has on the claim itself",
                              "The figures on this page are about complaints to the state. The law also sets time limits on "
                              f"the claim itself. {self.deadline_short(st)}"),
            self.more_questions(cur, st),
            self.source_note(cur, st),
        ]
        body = [part for part in body if part]
        desc = (f"Days from filing to closing for {state} insurance complaints, and the share closed within 30, 60 and 90 days, "
                f"from the {reg}'s records.")
        self.emit(cur, question, desc, "\n".join(body), [(state, self.p_state(st)), ("How long it takes", cur)], st=st)

    def after_page(self, st):
        """What happens after you file? The regulator's own steps in plain words, then what its records show."""
        cur = self.p_after(st)
        state, reg, prim = st["name"], st["regulator"], st["primary"]
        proc = st.get("process")
        lines = list(st["lines"].values())
        total = sum(ln["all"].n for ln in lines)
        question = self.questions(st)[2][0]
        if proc:
            steps, steps_from = self.sourced(st, proc["steps"], wrap=True)
            limits, limits_from = self.sourced(st, proc["limits"])
            body = [
                f'<section class="head"><p class="kicker">{esc(state)} · {esc(reg)}</p><h1>{esc(question)}</h1>'
                f'<p class="lead">{esc(proc["summary"])}</p>'
                f'<p class="lead">The steps below are the department\'s own account, put in plain words. After them comes what '
                "its records show about how complaints ended.</p></section>",
                f'<section class="sec"><h2>The steps, as the department describes them</h2><ol class="steps">{steps}</ol>'
                f'<p class="note">This is a summary of the department\'s pages as they read in {esc(proc["read"])}. They may have '
                f"changed since, and the department's own words are the ones that count. Nothing here is legal advice.{steps_from}</p></section>",
                f'<section class="sec"><h2>What the department says it cannot do</h2><div class="prose"><ul>{limits}</ul>'
                + (f'<p class="note">{limits_from.strip()}</p>' if limits_from else "") + "</div></section>",
            ]
        else:       # no regulator page was read for this state: say only what the records show
            body = [
                f'<section class="head"><p class="kicker">{esc(state)} · {esc(reg)}</p><h1>{esc(question)}</h1>'
                f'<p class="lead">For the steps, see <a href="{st["file_url"]}">{esc(st["file_label"])}</a>. This page gives only '
                "what the department's records show about how complaints ended.</p></section>"]
        shown = [f'<p class="sub">{num(total)} complaints against insurers, closed {month_year(st["from"])} to {long_date(st["to"])}. '
                 "The columns are outcomes the state recorded. One complaint can count in more than one column.</p>",
                 self.outcome_table(cur, st, f"{state} · how complaints ended · {window(st)}")]
        notes = []
        for ln in lines:        # where the state records who filed: its own customers against everyone else's
            own = ln["segments"].get("Policyholders")
            other = next((t for name, t in ln["segments"].items() if name.startswith("Third parties")), None)
            if own and other and min(own.n, other.n) >= CELL_MIN:
                third = self.third(st)
                link = (" " + self.a(cur, self.p_third(st), "See them by problem and by insurer") + "."
                        if third and third[1] is ln else "")
                notes.append(f"<li>{counted(other.n, ln['adj'] + ' insurance complaint')} came from people claiming against someone "
                             f"else's insurer. {pc(other.rate(prim))} of those {st['primary_phrase']}, against {pc(own.rate(prim))} of the "
                             f"{num(own.n)} from policyholders.{link}</li>")
        took = self.short_answers(st)[1]
        notes.append(f"<li>{esc(took[1])} {self.a(cur, took[3], esc(took[2]))}.</li>")
        notes.append("<li>A complaint that ended with payment does not prove the complaint caused the payment. "
                     + self.a(cur, self.p_works(st), "See the figures by problem and by insurer") + ".</li>")
        body.append('<section class="sec"><h2>What the records show about how complaints ended</h2>' + "".join(shown)
                    + f'<div class="prose" style="margin-top:16px"><ul>{"".join(notes)}</ul></div></section>')
        body.append(self.more_questions(cur, st))
        body.append(f'<section class="sec"><h2>File a complaint in {esc(state)}</h2>{self.file_block(cur, st)}</section>')
        body.append(self.source_note(cur, st))
        desc = (f"The {reg}'s own steps for an insurance complaint, in plain words, and what its records show about how "
                f"{num(total)} complaints ended.")
        self.emit(cur, question, desc, "\n".join(body), [(state, self.p_state(st)), ("After you file", cur)], st=st)

    def third_party_page(self, st):
        """Complaints from people claiming against someone else's insurer: how they ended, by problem and by insurer.

        The counts come from the state's records. The sentences about what the department can and cannot do, and about
        a claimant's other options, are plain-words summaries of the department pages named in the config.
        """
        cur = self.p_third(st)
        cfg, ln, T, O = self.third(st)
        state, reg, prim, adj = st["name"], st["regulator"], st["primary"], ln["adj"]
        seg, own, short = cfg["segment"], cfg["own"], st["short"][st["primary"]]
        question = self.third_question(st)

        def src(key):
            label, url = cfg["pages"][key]
            return f'<span class="src">Source: <a href="{url}">{esc(label)}</a>.</span>'

        def listed(items):
            return "".join(f"<li>{esc(words)} {src(key)}</li>" for words, key in items)

        def count(tally, label):
            return td(num(tally.n) if tally else "0", "num", tally.n if tally else 0, label)

        def share(tally, label):
            """A share, printed only for a group big enough to carry one."""
            ok = tally is not None and tally.n >= CELL_MIN
            return td(pc(tally.rate(prim)) if ok else "&ndash;", "num", f"{tally.rate(prim):.3f}" if ok else 0, label)

        # The two groups complain about different things. When the five problems third parties name most often show a gap
        # no more than half as wide as the overall one, the page says so; otherwise it says nothing about the gap.
        TT, OT = ln["segment_topics"][seg], ln["segment_topics"][own]
        whole = lambda tally: int(tally.rate(prim) + 0.5)
        shared = [(a, OT[t]) for t, a in sorted(TT.items(), key=lambda kv: -kv[1].n)
                  if a.n >= CELL_MIN and t in OT and OT[t].n >= CELL_MIN][:5]
        overall = whole(T) - whole(O)
        widest = max((abs(whole(a) - whole(b)) for a, b in shared), default=0)
        closer = len(shared) == 5 and overall > 0 and widest * 2 <= overall
        narrows = (f" Most of that gap comes from what the complaints were about. On each of the five problems third parties "
                   f"named most often, the two groups were within {points(widest)} of each other." if closer else "")
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {esc(ln["name"])} · {window(st)}</p><h1>{esc(question)}</h1>'
            f"<p class=\"lead\">Yes. The {esc(reg)} takes complaints from people who are claiming against someone else's insurer. "
            f'It closed {num(T.n)} of them about {adj} insurance between {month_year(st["from"])} and {long_date(st["to"])}.</p>'
            f'<p class="lead"><b>{pc(T.rate(prim))}</b> of those complaints {st["primary_phrase"]}. For the {num(O.n)} complaints '
            f"from policyholders, the figure was {pc(O.rate(prim))}.{narrows}</p>"
            '<p class="lead">The department also says there is less it can do with these complaints, and it does not decide who '
            "was at fault. A complaint that ended with payment does not prove the complaint caused the payment.</p></section>",
        ]
        timed = ""
        if T.median_days() is not None and O.median_days() is not None:
            timed = (f'<p class="sub">Half of these complaints were closed within {days_text(T.median_days())} of being filed. For '
                     f"complaints from policyholders it was {days_text(O.median_days())}.</p>")
        body.append('<section class="sec"><h2>How these complaints ended</h2>'
                    f'<div class="card">{metric_list(st, T, O, "complaints from policyholders")}</div>'
                    + tick_note("Dashed line: complaints from policyholders.") + timed + "</section>")

        rows = []
        for t, a in sorted(TT.items(), key=lambda kv: -kv[1].n):
            if a.n < CELL_MIN:
                continue
            label, b = topic_label(ln["key"], t), OT.get(t)
            name = self.a(cur, self.p_topic(st, ln, t), esc(label)) if t in ln["topic_pages"] else esc(label)
            ref = b.rate(prim) if b is not None and b.n >= CELL_MIN else None
            rows.append([td(name, "name", label), count(a, "From third parties"),
                         bar_td(a.m[prim], a.n, short, ref, "policyholders"),
                         count(b, "From policyholders"), share(b, "Same outcome")])
        if rows:
            heads = [("Problem or claim type", "", "text"), ("From third parties", "num", "num"), (short, "", "num"),
                     ("From policyholders", "num", "num"), ("Same outcome, policyholders", "num", "num")]
            body.append('<section class="sec"><h2>Problem by problem</h2>'
                        '<p class="sub">The two groups do not complain about the same things. Policyholders also complain about their '
                        "own policies: service, premiums and cancellations. So this table compares the groups one problem at a time. "
                        "A complaint can fall in more than one group, so the rows overlap.</p>"
                        + table(f"{state} · {ln['name']} · complaints from third parties and from policyholders", heads, rows)
                        + tick_note("Dashed line: complaints from policyholders about the same problem.") + "</section>")

        rows = self.year_rows(st, ln["segment_years"][seg])
        if len(rows) > 1:
            body.append('<section class="sec"><h2>Year by year</h2>'
                        + table(f"{state} · {ln['name']} · complaints from third parties, by the year the complaint was closed",
                                tally_heads(st, "Year closed"), rows) + "</section>")

        floor = st["min_company"]
        cos = [co for co in ln["companies"] if seg in co["segments"] and co["segments"][seg].n >= floor]
        cos.sort(key=lambda co: (-co["segments"][seg].n, co["name"]))
        if len(cos) >= 2:
            rows = [[self.co_td(cur, st, ln, co), count(co["segments"][seg], "From third parties"),
                     bar_td(co["segments"][seg].m[prim], co["segments"][seg].n, short, T.rate(prim), "all complaints from third parties"),
                     count(co["segments"].get(own), "From its policyholders"),
                     share(co["segments"].get(own), "Same outcome")] for co in cos]
            heads = [("Company", "", "text"), ("From third parties", "num", "num"), (short, "", "num"),
                     ("From its policyholders", "num", "num"), ("Same outcome, its policyholders", "num", "num")]
            body.append(
                '<section class="sec"><h2>By insurer</h2>'
                f'<p class="sub">The {len(cos)} insurers that drew at least {floor} complaints from people claiming against them as '
                "someone else's insurer. A high share is not a grade. It can mean a company pays once the state asks, or that more "
                "of the complaints against it had merit. Sort by any column.</p>"
                + table(f"{state} · {ln['name']} · complaints from third parties, by insurer · {window(st)}", heads, rows,
                        sortable=True, tid="third")
                + tick_note("Dashed line: all complaints from third parties.") + "</section>")

        body.append("<section class=\"sec\"><h2>What is different about a claim against someone else's insurer</h2>"
                    f'<div class="prose"><ul>{listed(cfg["different"])}</ul></div></section>')
        tool = self.p_deadline(st)
        own_claim = ("<li>If you claim on your own policy, the state's deadlines apply to your insurer. "
                     + self.a(cur, tool, "Check a claim deadline") + ".</li>") if tool else ""
        body.append('<section class="sec"><h2>What you can do</h2>'
                    f'<div class="prose"><ul>{listed(cfg["options"])}{own_claim}</ul>'
                    f'<p class="note">These two lists are a summary of the department\'s pages as they read in {esc(cfg["read"])}. '
                    "They may have changed since, and the department's own words are the ones that count. Nothing here is legal "
                    "advice.</p></div></section>")
        body.append(f'<section class="sec"><h2>File a complaint in {esc(state)}</h2>{self.file_block(cur, st, None, ln)}</section>')
        body.append(self.more_questions(cur, st))
        body.append(self.source_note(cur, st))
        said = self.third_answer(st)[1]
        faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": question, "acceptedAnswer": {"@type": "Answer", "text": said}}]}
        title = fit(question, f"Complaint against another driver's insurer in {state}: how they ended")
        desc = (f"{num(T.n)} {state} {adj} insurance complaints came from people claiming against someone else's insurer. "
                f"{pc(T.rate(prim))} {st['primary_phrase']}. By problem and by insurer.")
        self.emit(cur, title, desc, "\n".join(body), [(state, self.p_state(st)), ("Against another driver's insurer", cur)],
                  ld=[faq], st=st)

    def deadline_page(self, st):
        """The claim deadline check: the time limits the state's law sets on a claim, and a form that counts the days.

        The numbers come from odds/deadlines.py, which records the section of the law behind each one. The page
        prints them into a data block, and assets/deadline.js does the counting in the reader's browser.
        """
        cur = self.p_deadline(st)
        tool, R = st["deadlines"], deadlines.RULES
        state, reg, read = st["name"], st["regulator"], tool["read"]
        ack, decide, pay, limit, extra = R["ack"], R["decide"], R["pay"], R["limit"], R["catastrophe"]
        third_link = (" " + self.a(cur, self.p_third(st), "How complaints against another driver's insurer ended") + "."
                      if self.p_third(st) else "")

        def law(key, text=None):
            label, url = tool["law"][key]
            return f'<a href="{url}">{esc(text or label)}</a>'

        def dept(key, text=None):
            label, url = tool["department"][key]
            return f'<a href="{url}">{esc(text or label)}</a>'

        def date_box(key, label, hint=""):
            return (f'<div><label for="dl-{key}">{esc(label)}</label><input type="date" id="dl-{key}">'
                    + (f'<p class="hint">{esc(hint)}</p>' if hint else "") + "</div>")

        notice = f'<p class="notice">{DEADLINE_NOTICE}</p>'
        rules_json = json.dumps(R, separators=(",", ":")).replace("</", "<\\/")
        counting = law("311", "the state's general rule for counting days")
        judgment_rate = law("304", "the state's interest rate for court judgments")
        form = (
            '<div class="card" id="deadline">' + notice + '<div class="form">'
            + date_box("notice", "Date the insurer got notice of your claim",
                       "The law counts from the day the insurer received notice of the claim in writing.")
            + date_box("ack", "Date the insurer acknowledged the claim")
            + date_box("items", "Date the insurer had everything it asked you for",
                       "The papers, statements and forms it said it needed. The law counts from the day the insurer "
                       "received them.")
            + date_box("more", "Date the insurer said it needed more time, if it did")
            + date_box("decision", "Date the insurer accepted or rejected the claim")
            + '<div><label for="dl-outcome">What the insurer decided</label><select id="dl-outcome">'
            '<option value="pay">It agreed to pay all or part of the claim</option>'
            '<option value="reject">It rejected the claim</option></select></div>'
            + date_box("act", "Date you did what the payment depended on, if anything",
                       "For example, the day you returned a form the insurer needed before it would pay.")
            + date_box("paid", "Date the insurer paid")
            + '<div class="wide"><span class="lab">Two things that change the time limits</span><div class="checks">'
            '<label for="dl-surplus"><input type="checkbox" id="dl-surplus">The insurer is a surplus lines insurer</label>'
            '<label for="dl-cat"><input type="checkbox" id="dl-cat">The state extended claim deadlines for the disaster '
            "behind this claim</label></div>"
            '<p class="hint">A surplus lines policy carries a printed notice that the insurer is not licensed in '
            f"{esc(state)}. If your policy has no such notice, leave the first box empty. Tick the second box only if the "
            f"{esc(reg)} named the storm or disaster a catastrophe for claim handling, for the dates and the county of your loss."
            "</p></div></div>"
            '<div class="out-head"><span class="lab">Your dates against the dates in the law</span>'
            '<button class="btn" id="dl-clear" type="button">Clear the dates</button></div>'
            + notice +
            '<div id="dl-out" aria-live="polite"><noscript><p class="note">This tool needs JavaScript to count the days. '
            "The time limits are listed below.</p></noscript></div>"
            f'<p class="cta" id="dl-next" hidden><button class="btn solid" id="dl-send" type="button" '
            f'data-to="{self.rel(cur, "file-a-complaint/")}#s={esc(state)}">Use these dates in a complaint summary</button>'
            '<button class="btn" id="dl-cal" type="button" hidden>Add the coming dates to my calendar</button></p>'
            '<p class="note">A date that looks late is not proof that the insurer broke the law. See '
            '<a href="#moves">what can move a date</a> and <a href="#next">the steps for a complaint</a>, below. '
            "The dates you enter stay in your browser. This page does not send them anywhere.</p>"
            f'<script id="dl-rules" type="application/json">{rules_json}</script>'
            "</div>")

        def row(step, time, start, where):
            return [td(esc(step), "name", lab="Step"), td(esc(time), lab="Time limit"), td(esc(start), lab="Counted from"),
                    td(esc(where), lab="Insurance Code")]

        rows = [
            row("Acknowledge the claim, start looking into it and ask for what it needs",
                f"{span(ack)}. For a surplus lines insurer, {span(ack['surplus'])}",
                "The day the insurer receives notice of the claim in writing", "Section 542.055"),
            row("Accept or reject the claim in writing", span(decide),
                "The day the insurer has every item, statement and form it required", "Section 542.056"),
            row("Take more time to decide, after giving its reasons within the limit above", f"{span(decide['more'])} more",
                "The day the insurer tells you it needs more time", "Section 542.056"),
            row("Pay, after saying it will pay all or part of the claim",
                f"{span(pay)}. For a surplus lines insurer, {span(pay['surplus'])}",
                "The day the insurer says it will pay, or the day you do what the payment depends on", "Section 542.057"),
            row("Outside limit on delay in paying a claim the insurer owes", span(limit),
                "The day the insurer has everything it reasonably asked for", "Section 542.058"),
            row("After a weather catastrophe or major natural disaster, as the insurance commissioner defines it",
                f"{extra} days more on each limit", "Added to the limits above", "Section 542.059"),
        ]
        heads = [("Step", "", "text"), ("Time limit", "", "text"), ("Counted from", "", "text"), ("Insurance Code", "", "text")]
        national = ", ".join(h["name"] for h in R["national"][:-1]) + " and " + R["national"][-1]["name"]
        # the state holidays by their dates, as the statute lists them; one has no date of its own and keeps its name
        days = [f"{calendar.month_name[h['month']]} {h['day']}" if "day" in h else h["name"] for h in R["state"]]
        state_days = ", ".join(days[:-1]) + " and " + days[-1]
        delay = []
        for key in tool["lines"]:           # how complaints about delay ended, from the state's records
            ln = st["lines"].get(key)
            if ln and "claim-delay" in ln["topic_pages"]:
                t, label = ln["topics"]["claim-delay"], f"Claim delays in {state} {ln['adj']} insurance complaints"
                delay.append(f'<li>{self.a(cur, self.p_topic(st, ln, "claim-delay"), esc(label))} '
                             f'<span class="n">{num(t.n)} complaints</span></li>')
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · Free tool · Claims on your own policy</p>'
            f'<h1>{esc(state)} claim deadline check</h1>'
            f'<p class="lead">How long does an insurance company have to pay a claim in {esc(state)}? State law sets a time limit '
            f"for each step of a claim on your own policy: <b>{span(ack)}</b> to acknowledge it, <b>{span(decide)}</b> to accept or "
            f"reject it once it has what it asked for, and <b>{span(pay)}</b> to pay once it agrees to pay.</p>"
            '<p class="lead">Enter your dates. For each step, this page shows the date the law points to and whether your date '
            "falls before or after it.</p></section>",
            '<section class="sec" id="check"><h2>Check your dates</h2>'
            '<p class="sub">Fill in the dates you know and leave the rest empty. The result updates as you go.</p>'
            + form + "</section>",
            f'<section class="sec"><h2>The time limits in {esc(state)} law</h2>'
            '<p class="sub">These are the limits for a claim on your own policy. A business day is any day except a Saturday, '
            "a Sunday or a holiday.</p>"
            + table(f"{state} · time limits for an insurer on a claim on your own policy", heads, rows)
            + f'<p class="note">Source: {law("542")}, sections 542.055 to 542.059, as read in {esc(read)}. The '
            f"{esc(reg)}'s consumer pages describe the first step as {span(ack['department'])}, where the statute says the "
            f'{ack["count"]}th day: {dept("paid")} and {dept("deadlines")}. The tool gives both dates.</p></section>',
            '<section class="sec"><h2>What this tool covers, and what it does not</h2><div class="prose"><ul>'
            "<li><b>It covers a claim on your own policy.</b> The law calls this a first-party claim: one you make as the "
            "policyholder, or as the beneficiary a policy names, and that the insurer pays to you.</li>"
            f"<li><b>It does not cover a claim against another driver's insurer.</b> The {esc(reg)} says these deadlines do not "
            f'apply when another driver\'s insurance is paying. Source: {dept("paid")}.{third_link}</li>'
            "<li><b>It does not cover health claims.</b> The law leaves out health maintenance organizations and the health "
            "plan claims that come under chapter 1301 of the Insurance Code. Health claims follow other rules.</li>"
            "<li><b>It does not cover workers' compensation.</b> The law leaves it out. It also leaves out title insurance, "
            "mortgage guaranty insurance, marine insurance, and fidelity, surety and guaranty bonds. These follow other rules.</li>"
            f'<li><b>It does not cover lawsuits.</b> {law("542A", "Chapter 542A of the Insurance Code")} has its own steps for a '
            "lawsuit over storm and other weather damage to property. This tool does not deal with them.</li>"
            f"<li><b>It uses the law as read in {esc(read)}.</b> An older claim may come under earlier wording, and the law "
            "may have changed since.</li></ul></div></section>",
            '<section class="sec" id="moves"><h2>What can move a date</h2><div class="prose"><ul>'
            "<li><b>Holidays.</b> The law says a business day is any day but a Saturday, a Sunday or a holiday the state "
            f"recognizes. The tool skips Saturdays, Sundays and these national holidays: {esc(national)}.</li>"
            f"<li><b>State holidays.</b> {esc(state)} law also lists state holidays: {esc(state_days)}. The tool does not skip "
            "them. A state holiday can move a date by a day. When one falls in a count, the result gives the later date as well.</li>"
            "<li><b>Holidays on a weekend.</b> When a holiday falls on a Saturday or Sunday, the tool does not treat the "
            "Friday before or the Monday after as a holiday.</li>"
            "<li><b>Limits counted in plain days.</b> When such a limit ends on a Saturday, a Sunday or a national holiday, "
            f"the tool moves it to the next day that is none of these. That follows {counting}.</li>"
            f"<li><b>The first step.</b> The statute says the {ack['count']}th day. The {esc(reg)}'s consumer pages say "
            f"{span(ack['department'])}. The tool gives both dates.</li>"
            f"<li><b>Payment that depends on you.</b> If the insurer needs something from you before it pays, the {span(pay)} "
            "run from the day you do it.</li>"
            f"<li><b>Catastrophes.</b> The {extra} extra days apply where the {esc(reg)} has named the event a catastrophe for "
            f'claim handling, for the dates and counties in its order. One example: {dept("beryl")}. The tool adds the '
            f"{extra} days to every limit, the {span(limit)} included.</li>"
            f"<li><b>Arson.</b> If the insurer has a reasonable basis to believe the loss was arson, it has "
            f"{span(decide['arson'])} to accept or reject the claim, not {span(decide)}. The tool does not work this out.</li>"
            f"<li><b>Life insurance with more than one claimant.</b> A life insurer told of a rival claim to the same money has "
            f"{span(limit['life'])} to pay or to take the question to a court. The tool does not work this out.</li>"
            f"<li><b>A claim found not payable.</b> The {limit['count']}-day limit does not apply to a claim that a court or an "
            "arbitrator finds invalid.</li></ul></div></section>",
            '<section class="sec"><h2>What the law says about late payment</h2><div class="prose">'
            f"<p>If an insurer owes a claim and does not follow these rules, the law says it owes interest on the claim at "
            f"{R['interest']} percent a year, and reasonable attorney's fees. That is section 542.060.</p>"
            f'<p>In a lawsuit over weather damage to property under chapter 542A, the rate is set another way: {R["interest_added"]} '
            f"percentage points above {judgment_rate}.</p>"
            "<p>This page cannot tell you whether an insurer owes your claim or owes interest. It only counts days.</p></div></section>",
            f'<section class="sec" id="next"><h2>If a date looks late</h2>'
            '<p class="sub">A date that looks late means the insurer may have missed a deadline. It is not proof. The insurer may have '
            f"had more time for a reason this tool does not know. This site has the steps for a complaint to the {esc(reg)}, and a "
            "builder that drafts a complaint summary from your answers.</p>"
            + self.file_block(cur, st) + "</section>",
        ]
        if delay:
            body.append('<section class="sec"><h2>Delay in the complaint records</h2>'
                        f'<p class="sub">How complaints about delayed claims ended, from the {esc(reg)}\'s own records.</p>'
                        f'<ul class="links">{"".join(delay)}</ul></section>')
        body.append(self.more_questions(cur, st))
        sources = "; ".join(law(k) for k in tool["law"]) + f". {esc(reg)}: " + "; ".join(dept(k) for k in tool["department"])
        body.append(f'<p class="note">Sources, read in {esc(read)}: {sources}. The law may have changed since, and the '
                    f"statute's own words are the ones that count. {DEADLINE_NOTICE}</p>")
        question = f"How long does an insurance company have to pay a claim in {state}?"
        faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in (
                (question,
                 f"For a claim on your own policy, {state} Insurance Code section 542.057 gives the insurer {span(pay)} to pay "
                 f"after it says it will pay all or part of the claim, or {span(pay['surplus'])} for a surplus lines insurer. "
                 f"Section 542.058 sets an outside limit of {span(limit)} from the day the insurer has everything it reasonably "
                 "asked for. This is general information, not legal advice."),
                (f"How long does a {state} insurer have to acknowledge a claim?",
                 f"Section 542.055 says by the {ack['count']}th day after it receives notice of the claim, or the "
                 f"{ack['surplus']['count']}th business day for a surplus lines insurer. The {reg}'s consumer pages describe "
                 f"this step as {span(ack['department'])}."),
                (f"How long does a {state} insurer have to accept or reject a claim?",
                 f"Section 542.056 gives it {span(decide)} after it has every item, statement and form it required. If it tells "
                 f"you within that time why it needs more time, it has {span(decide['more'])} more from that notice."))]}
        desc = (f"Free {state} claim deadline check. Enter your dates to see when state law says an insurer must acknowledge, "
                "accept or reject, and pay a claim on your own policy.")
        self.emit(cur, question, desc, "\n".join(body), [(state, self.p_state(st)), ("Claim deadline check", cur)],
                  ld=[faq], st=st, scripts=("deadline.js",), quiet=True)

    # The three problems most people arrive with. The home page's search gives an insurer's share for each one.
    LOOKUP_PROBLEMS = ("claim-delay", "claim-denied", "lowball-offer")

    def lookup_data(self):
        """What the home page's search finds and shows: every insurer with a page, with its counts; the insurers
        that sell through several companies; and, for three common problems, each insurer's count and outcome."""
        floors = ", or ".join(f'{st["min_company"]}{"" if i else " complaints against it"} in {st["name"]}' for i, st in enumerate(self.states))
        out = {"preview": self.preview, "states": [],
               "none": (f"An insurer gets a page once the records hold at least {floors}. "
                        "A smaller insurer, or one in another state, has none. The name on your policy can also differ from the "
                        "name on your card: check the first page of the policy."),
               "apart": APART, "small": SMALL_SAMPLE,
               "exact": "The exact company name is on the first page of your policy or on the adjuster's letter."}
        for st in self.states:
            prim = st["primary"]
            s = {"name": st["name"], "slug": st["slug"], "from": month_year(st["from"]), "to": long_date(st["to"]),
                 "phrase": st["primary_phrase"], "metrics": [[k, v] for k, v in st["metrics"].items()], "lines": [],
                 "families": [[f["name"], f["slug"], f["count"], f["all"].n] for f in st["families"]]}
            for ln in st["lines"].values():
                probs = [t for t in self.LOOKUP_PROBLEMS if t in ln["topics"]]
                cos = []
                for co in ln["companies"]:
                    m = co["all"].money()
                    by = [[co["topics"][t].n, co["topics"][t].m[prim]] if t in co["topics"] and co["topics"][t].n >= CELL_MIN else None
                          for t in probs]
                    main = name_key(co["name"])
                    other = [n for n in co.get("aka", ()) if name_key(n) != main]      # the state's other spellings of the name
                    fam = co.get("family")
                    cos.append([co["name"], co["slug"], co["all"].n, {k: co["all"].m[k] for k in st["metrics"]},
                                round(m["median"]) if m and m["count"] >= 5 else None, co.get("brand") or None, by, other,
                                [fam["name"], fam["slug"], fam["count"]] if fam else None])
                s["lines"].append({"name": ln["name"], "slug": ln["slug"], "adj": ln["adj"],
                                   "avg": {k: round(ln["all"].rate(k), 2) for k in st["metrics"]},
                                   "probs": [[t, topic_label(ln["key"], t), about(ln["key"], t)] for t in probs], "companies": cos})
            out["states"].append(s)
        return json.dumps(out, separators=(",", ":")).replace("</", "<\\/")

    def search_tries(self):
        """A few insurers to try, as buttons under the search box: the largest that sell through several companies."""
        best = {}
        for st in self.states:
            for f in st["families"]:
                best[f["name"]] = max(best.get(f["name"], 0), f["all"].n)
        names = sorted(best, key=lambda n: (-best[n], n))[:4]
        if not names:
            return ""
        return ('<p class="hint tries">Try ' + " ".join(f'<button type="button" class="try">{esc(n)}</button>' for n in names) + "</p>")

    def home_page(self):
        cur = ""
        st0 = self.states[0]
        ln0 = next(iter(st0["lines"].values()))
        A, prim = ln0["all"], st0["primary"]
        body = [
            # The first screen: the question, the state's answer, and the search itself. The figure is said once.
            '<section class="hero" id="lookup"><h1>Does complaining to the state get your claim paid?</h1>'
            f'<div class="answer"><div class="fig">{int(A.rate(prim) + 0.5)}<small>%</small></div>'
            f'<div class="stamp">{esc(st0["short"][prim])}<span>{st0["code"].upper()} · {ln0["adj"]} · {num(A.n)} complaints</span></div>'
            f'<p class="cap">{esc(st0["name"])} {ln0["adj"]} insurance complaints closed {month_year(st0["from"])} to '
            f'{long_date(st0["to"])}, from the {esc(st0["regulator"])}\'s records.</p></div>'
            '<p class="lead">That is every insurer together. It depends on the insurer and on what went wrong, so find yours.</p>'
            '<div class="finder"><label for="q">Your insurance company</label>'
            '<div class="combo"><input type="text" id="q" role="combobox" aria-autocomplete="list" aria-expanded="false" '
            'aria-controls="q-list" aria-describedby="q-status" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" disabled>'
            '<ul id="q-list" role="listbox" aria-label="Matching insurers" hidden></ul></div>'
            '<p class="hint" id="q-wait">The search needs JavaScript. Every insurer is also listed on each state\'s pages, below.</p>'
            f'{self.search_tries()}<p class="hint" id="q-status" role="status"></p></div>'
            '<div class="card" id="result" aria-live="polite" hidden><p class="kicker" id="r-kicker"></p><h2 id="r-name"></h2>'
            '<p class="lead" id="r-lead"></p><div class="meters" id="r-meters"></div><p class="note" id="r-note"></p>'
            '<div id="r-probs"></div><p class="note" id="r-fam"></p><div class="cta" id="r-more"></div></div>'
            '<div class="cta">'
            + (f'<a class="btn" href="{self.rel(cur, "file-a-complaint/")}">File a complaint</a>' if not self.preview
               else '<a class="btn" href="#file">File a complaint</a>') + "</div>"
            '<p class="elsewhere">Independent. Counted from the states\' own records. Past results do not predict yours.'
            + ("" if self.preview else
               " The search covers " + " and ".join(esc(st["name"]) for st in self.states) + ", the states that publish a record of every "
               'complaint. <a href="#states">Every other state has a page here too</a>.') + "</p>"
            f'<script id="lookup-data" type="application/json">{self.lookup_data()}</script></section>',
            self.home_families(cur),
        ]
        body = [part for part in body if part]
        if not self.preview:
            body.append('<section class="sec" id="states"><h2>Every state has a page</h2>'
                        '<p class="sub">Where to file a complaint, the department\'s phone line and what the state publishes about '
                        "complaints. For states that publish a record of every complaint, this site counts how they ended.</p>"
                        f'<div class="controls"><div><label for="go-state">Your state</label>{self.state_select(cur, "Choose a state", "go-state")}</div></div>'
                        '<p class="more">' + self.a(cur, "states/", "All states on one page") + "</p></section>")
            body.append(self.why_block(cur))
        groups = []
        for st in self.states:
            tiles = []
            for ln in st["lines"].values():
                t = ln["all"]
                inner = (f'<div class="t">{esc(ln["name"])}</div><div class="v">{pc(t.rate(st["primary"]))}</div>'
                         f'<div class="l">out of {num(t.n)} complaints</div>')
                tiles.append(f'<a class="tile" href="{self.rel(cur, self.p_line(st, ln))}">{inner}</a>' if not self.preview
                             else f'<div class="tile">{inner}</div>')
            groups.append(f'<h3 class="apart">{esc(st["name"])}: the share that {st["primary_phrase"]}</h3>'
                          f'<div class="tiles">{"".join(tiles)}</div>')
        body.append('<section class="sec"><h2>By state and type of insurance</h2><p class="sub">Each page covers every insurer with enough complaints to count, '
                    "broken out by problem and type of claim.</p>" + "".join(groups)
                    + (f'<p class="note">{APART} ' + self.a(cur, "method/", "Why") + ".</p>" if len(self.states) > 1 and not self.preview
                       else f'<p class="note">{APART}</p>' if len(self.states) > 1 else "") + "</section>")
        rows = self.topic_rows(cur, st0, ln0, {t: ln0["topics"][t] for t in HOME_TOPICS if t in ln0["topics"]})
        body.append('<section class="sec"><h2>What you complained about matters</h2>'
                    f'<p class="sub">{esc(st0["name"])} {ln0["adj"]} complaints against all insurers, by problem and type of claim. A complaint can fall in more than one group.</p>'
                    + table(f"{st0['name']} · {ln0['name']} · {window(st0)}", tally_heads(st0, "Problem or claim type"), rows) + "</section>")
        if ln0["segments"]:
            segs = list(ln0["segments"].items())
            third = next((t for s, t in segs if s.startswith("Third parties")), None)
            sub = (f"{esc(st0['name'])} takes complaints from people who are claiming against someone else's insurer, not only from policyholders."
                   + (f" Third parties filed {num(third.n)} of the {num(A.n)} complaints." if third else ""))
            body.append(f'<section class="sec"><h2>You don\'t have to be the customer</h2><p class="sub">{sub}</p>'
                        + table(f"{st0['name']} · {ln0['name']} · by who filed", tally_heads(st0, "Who filed"), self.segment_rows(st0, dict(segs[:3])))
                        + ('<p class="more">' + self.a(cur, self.p_third(st0), "How complaints against another driver's insurer ended") + "</p>"
                           if self.p_third(st0) else "")
                        + "</section>")
        money_states = [st for st in self.states if st["primary"] == "money"]
        for st in money_states:
            tl = []
            for ln in st["lines"].values():
                m = ln["all"].money()
                if not m:
                    continue
                tl.append(f'<div class="tile"><div class="t">{esc(ln["name"])} · typical recovery</div><div class="v">{usd(m["median"])}</div>'
                          f'<div class="l">Half of the {num(m["count"])} recoveries were at least this much. One in four topped {usd(m["p75"])}.</div></div>')
                tl.append(f'<div class="tile"><div class="t">{esc(ln["name"])} · total recovered</div><div class="v{" long" if len(usd(m["total"])) > 9 else ""}">{usd(m["total"])}</div>'
                          f'<div class="l">Largest single recovery: {usd(m["max"])}.</div></div>')
            first = next(iter(st["lines"].values()))
            fm = first["all"].money()
            body.append(f'<section class="sec"><h2>{esc(st["name"])} records the dollars</h2>'
                        f'<p class="sub">Of {num(first["all"].n)} {first["adj"]} complaints closed since {month_year(st["from"])}, {num(fm["count"])} ended with '
                        f'money recovered for the person who complained. That is {pc(first["all"].rate("money"))}.</p><div class="tiles">' + "".join(tl) + "</div></section>")
        for st in self.states:
            lead_to = self.deadline_cta(cur, st, f"Has your {st['name']} insurer taken too long?",
                                        f"{self.deadline_short(st)} Enter your dates and the claim deadline check works out each one.",
                                        f"Check a {st['name']} claim deadline")
            if lead_to:
                body.append(lead_to)
        if self.preview:
            body.append('<section class="sec" id="file"><h2>File yours</h2>' + STEPS + BUILDER + self.writer_data(cur) + "</section>")
        else:
            body.append('<section class="sec"><h2>File yours</h2><p class="sub">Filing with your state insurance department costs nothing. '
                        "The department forwards your complaint to the company and reviews its response.</p>"
                        f'<div class="cta"><a class="btn solid" href="{self.rel(cur, "file-a-complaint/")}">Write my complaint summary</a></div></section>')
        body.append(self.home_reviews(cur))
        if not self.preview:
            guides = "".join(f"<li>{self.a(cur, self.p_handout(st), f'{st["name"]}: a short guide to filing a complaint, to print and hand out')}"
                             + self.in_spanish(cur, st) + "</li>" for st in self.states if st.get("process"))
            body.append('<section class="sec"><h2>For community groups, reporters and researchers</h2>'
                        '<p class="sub">Everything here is free to print, quote and reuse with credit.</p><ul class="links">'
                        + guides
                        + f"<li>{self.a(cur, 'data/', 'Use the data')} <span class=\"n\">every count to download, and what each column holds</span></li>"
                        + f"<li>{self.a(cur, 'findings/', 'What the records show')} <span class=\"n\">the main figures on one page, ready to quote</span></li>"
                        + f"<li>{self.a(cur, 'words/', 'What the words mean')} <span class=\"n\">insurance terms in everyday language</span></li>"
                        + "</ul></section>")
        if not self.preview:
            asked = "".join(f"<li>{self.a(cur, to, esc(q))}</li>" for st in self.states for q, to in self.asked(st))
            body.append('<section class="sec"><h2>Common questions</h2><p class="sub">Answered from each state\'s own records, '
                        f'and from what its insurance department says about its steps.</p><ul class="links">{asked}</ul></section>')
        body.append('<section class="sec"><h2>How to read these numbers</h2><div class="prose"><ul>'
                    "<li>The outcomes are each state's own labels on its own records.</li>"
                    "<li>A complaint that ended with payment does not prove the complaint caused the payment. Past outcomes do not predict yours.</li>"
                    "<li>Bigger companies draw more complaints. Compare percentages, not counts.</li></ul>"
                    f'<p>{self.a(cur, "method/", "Definitions, sources and limits")}</p></div></section>')
        title = f"{SITE_NAME}: does a state insurance complaint get your claim paid?"
        desc = ("See how insurance complaints filed with state regulators ended, company by company: claim settled, more money "
                "paid or due, or money recovered. Built on public state records.")
        # The site's name and address, and who is behind it, in the form search engines read. Every value is on a page.
        about = "Shows how insurance complaints filed with state regulators ended, insurer by insurer, counted from the states' public records."
        site_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "alternateName": "Complaint Odds",
                   "url": f"{SITE_URL}/", "description": about, "inLanguage": "en-US"}
        org_ld = {"@context": "https://schema.org", "@type": "Organization", "name": SITE_NAME, "url": f"{SITE_URL}/",
                  "logo": f"{SITE_URL}/apple-touch-icon.png", "email": CONTACT_EMAIL, "description": about}
        self.emit(cur, title, desc, "\n".join(body), ld=[site_ld, org_ld],
                  scripts=("search.js", "writer.js") if self.preview else ("search.js",))

    def writer_data(self, cur, lang="en"):
        """What the complaint writer needs beside its form: every state by name; each other state's department, its
        complaint page, the state's page here and its name in a sentence; and, for each problem, its name and the
        points to include, which become the list of what to have ready.

        The Spanish page carries each problem's name in Spanish, the points in Spanish for the four problems its form
        asks about, and the English name third, for a summary written in English."""
        def block(ident, data):
            return f'<script id="{ident}" type="application/json">' + json.dumps(data, separators=(",", ":")).replace("</", "<\\/") + "</script>"
        depts = {} if self.preview else {
            e["name"]: [e["regulator"], e["file_url"], self.rel(cur, e["slug"] + "/"), directory.place(e)]
            for e in directory.DIRECTORY.values() if not self.on_site(e)}
        topics = ({t: [writer_es.TEMAS[t], list(writer_es.CONSEJOS.get(t, ())), label] for t, (label, _) in TOPICS.items()} if lang == "es"
                  else {t: [label, list(TIPS[t])] for t, (label, _) in TOPICS.items()})
        return (block("lb-states", [e["name"] for e in directory.DIRECTORY.values()]) + block("lb-depts", depts)
                + block("lb-topics", topics))

    WRITER_PAIR = (("en", "file-a-complaint/"), ("es", writer_es.WRITER_PATH), ("x-default", "file-a-complaint/"))

    def file_page(self):
        cur = "file-a-complaint/"
        where = "".join(f'<li><b>{esc(st["name"])}:</b> <a href="{st["file_url"]}">{esc(st["file_label"])}</a>.{esc(st["file_extra"])}</li>'
                        for st in self.states)
        where += ("<li><b>Every other state:</b> choose your state in the summary builder above and it names your insurance "
                  "department's complaint page. " + self.a(cur, "states/", "Each state's page") + " has the department's phone "
                  "lines too.</li>")
        guias = " · ".join(f'<a href="{self.rel(cur, self.p_guia(st))}" hreflang="es">{esc(st["name"])}</a>'
                           for st in self.states if self.p_guia(st))
        spanish = f'<p lang="es">Guías en español para presentar una queja: {guias}.</p>' if guias else ""
        body = [
            '<section class="head"><p class="kicker">Free · works for any state</p><h1>File a complaint about an insurance company</h1>'
            '<p class="lead">Every state has an insurance department that takes complaints about claims. Filing costs nothing. '
            "The department forwards your complaint to the company and reviews its response.</p>"
            + ("" if self.preview else f'<p class="cta"><a class="btn" href="{self.rel(cur, writer_es.WRITER_PATH)}" hreflang="es" lang="es" '
                                       'data-carry>Esta página en español</a></p>') + "</section>",
            '<section class="sec"><h2>Three steps</h2>' + STEPS + "</section>",
            '<section class="sec" id="write"><h2>Write your summary</h2><p class="sub">Answer what you can. The summary updates as you type. '
            "You can change its wording, copy it or print it.</p>"
            + BUILDER + self.writer_data(cur) + "</section>",
            f'<section class="sec"><h2>Where to file</h2><div class="prose"><ul>{where}</ul>{spanish}</div></section>',
        ]
        for st in self.states:      # a state with a claim deadline check: one way to it, between the builder and where to file
            lead_to = self.deadline_cta(cur, st, f"{st['name']}: is the claim past a deadline?",
                                        f"{self.deadline_short(st)} The claim deadline check works out each date from yours.",
                                        f"Check a {st['name']} claim deadline")
            if lead_to:
                body.insert(-1, lead_to.replace('<section class="sec">', f'<section class="sec" data-state="{esc(st["name"])}">', 1))
        self.emit(cur, "File a complaint about an insurance company",
                  "A free builder that turns your claim details into a short complaint summary for your state insurance department, plus where to file.",
                  "\n".join(body), [("File a complaint", cur)], scripts=("writer.js",), quiet=True, alt=self.WRITER_PAIR)

    def queja_page(self):
        """The complaint writer in Spanish. The same form and the same script as the English page; the summary comes
        out in Spanish or, if the reader asks, in English. Like the English one it loads no counter and no advertising."""
        cur = writer_es.WRITER_PATH
        steps = '<ol class="steps">' + "".join(f"<li><span>{esc(x)}</span></li>" for x in writer_es.PASOS) + "</ol>"
        where = "".join(
            f'<li><b>{esc(st["name"])}:</b> <a href="{self.rel(cur, self.p_guia(st))}">la guía en español de este sitio</a> explica cómo '
            f'presentarla ante el {esc(st["es"]["regulator"])}, paso a paso.</li>' for st in self.states if self.p_guia(st))
        where += ("<li><b>Los demás estados:</b> elija su estado en el formulario de arriba y verá la página de quejas de su "
                  "departamento de seguros. " + self.a(cur, "states/", "La página de cada estado")
                  + ' <span lang="es">(en inglés)</span> tiene también sus teléfonos.</li>')
        body = [
            '<section class="head"><p class="kicker">Gratis · sirve para cualquier estado</p>'
            "<h1>Presente una queja contra una compañía de seguros</h1>"
            '<p class="lead">Cada estado tiene un departamento de seguros que recibe quejas sobre reclamaciones. Presentar una queja '
            "no cuesta nada. El departamento envía su queja a la compañía y revisa la respuesta.</p>"
            f'<p class="cta"><a class="btn" href="{self.rel(cur, "file-a-complaint/")}" hreflang="en" lang="en" data-carry>This page in English</a></p>'
            "</section>",
            '<section class="sec"><h2>Tres pasos</h2>' + steps + "</section>",
            '<section class="sec" id="write"><h2>Escriba su resumen</h2><p class="sub">Conteste lo que pueda. El resumen cambia mientras '
            "usted escribe. Puede cambiar el texto, copiarlo o imprimirlo.</p>"
            + writer_es.FORMULARIO + self.writer_data(cur, "es") + "</section>",
        ]
        for st in self.states:      # a state with a claim deadline check: the way to it shows only while that state is chosen
            to = self.p_deadline(st)
            if to and st.get("es"):
                body.append(
                    f'<section class="sec" data-state="{esc(st["name"])}"><h2>{esc(st["name"])}: ¿ya pasó un plazo de la reclamación?</h2>'
                    f'<p class="sub">{esc(self.plazos(st))} La revisión de plazos calcula cada fecha a partir de las suyas.</p>'
                    f'<div class="cta"><a class="btn solid" href="{self.rel(cur, to)}" hreflang="en">Revisar un plazo de {esc(st["name"])} '
                    "(página en inglés)</a></div></section>")
        body.append(f'<section class="sec"><h2>Dónde presentar la queja</h2><div class="prose"><ul>{where}</ul></div></section>')
        self.emit(cur, "Presentar una queja contra una compañía de seguros",
                  "Herramienta gratis en español: conteste unas preguntas y obtenga el resumen de su queja para el departamento de "
                  "seguros de su estado, en español o en inglés.",
                  "\n".join(body), [("Presentar una queja", cur)], scripts=("writer.js",), quiet=True, lang="es", alt=self.WRITER_PAIR)

    def apart_text(self):
        """Why one state's leading figure cannot be set against another's: each state records its own thing."""
        each = "; ".join((f'{esc(st["name"])}\'s leading figure is the share of complaints that {st["primary_phrase"]}' if i == 0
                          else f'{esc(st["name"])}\'s is the share that {st["primary_phrase"]}') for i, st in enumerate(self.states))
        return (f"The states record different things. {each}. A figure from one state cannot be set against "
                "a figure from another. Compare insurers within a state.")

    def method_page(self):
        cur = "method/"
        parts = ['<section class="head"><p class="kicker">Definitions, sources and limits</p><h1>How to read these numbers</h1>'
                 '<p class="lead">Every figure on this site is counted from records that state insurance departments publish themselves. '
                 "Nothing is estimated or modeled.</p>"
                 f'<p class="lead">{self.a(cur, "words/", "The words in everyday language")} · '
                 f'{self.a(cur, "data/", "The numbers to download")}</p></section>',
                 '<section class="sec"><h2>What the numbers can and cannot tell you</h2><div class="prose"><ul>'
                 "<li>A complaint that ended with payment does not prove the complaint caused the payment. Some of those claims would have been paid anyway.</li>"
                 "<li>Past outcomes do not predict the outcome of your complaint.</li>"
                 + (f'<li id="states-apart">{self.apart_text()}</li>' if len(self.states) > 1 else "") +
                 "<li>Bigger companies draw more complaints. Compare percentages, not counts."
                 + "".join(f" For {esc(st['name'])} {' and '.join(ln['adj'] for ln in rated)} insurers, the pages also set confirmed "
                           "complaints against the number of policies." for st, rated in self.rated()) + "</li>"
                 "<li>A company name here is the legal company the state lists. One brand can sell policies through several companies. "
                 "Where a company's policies are sold under one better-known name, its page gives that name under the legal one. "
                 "Where an insurer names its companies on its own website, one page adds them up.</li>"
                 "<li>A complaint belongs to the year the state closed it. On the pages that set one year against another, a year "
                 "that is still running is counted through the newest day in the records, and the earlier years over the same days.</li>"
                 f"<li>Percentages are shown only for groups of at least {CELL_MIN} complaints. A group of fewer than {SMALL_SAMPLE} "
                 "is marked small sample: one complaint more or fewer moves its share by two points or more.</li></ul></div></section>"]
        for st in self.states:
            defs = "".join(f"<li><b>{esc(k)}.</b> {esc(v)}</li>" for k, v in st["definitions"])
            lines = ", ".join(ln["name"].lower() for ln in st["lines"].values())
            parts.append(
                f'<section class="sec"><h2>{esc(st["name"])}</h2><div class="prose">'
                f'<p>Source: <a href="{st["source_url"]}">{esc(st["source_title"])}</a>.</p>'
                f'<p>Covered here: {esc(lines)}. The pages count complaints against insurers that were closed between {long_date(st["from"])} and '
                f'{long_date(st["to"])}, a rolling four-year window. Companies with fewer than {st["min_company"]} complaints in a line are left out.'
                + (f' {esc(st["method_note"])}' if st.get("method_note") else "") + "</p>"
                f"<ul>{defs}</ul>{self.rates_method(cur, st)}{self.brands_method(st)}{self.families_method(cur, st)}</div></section>")
        parts.append('<section class="sec"><h2>Reusing these tables</h2><div class="prose">'
                     f"<p>The tables and counts on this site are free to reuse, with credit to {SITE_NAME}, under the "
                     f'<a href="{LICENSE_URL}">{LICENSE_NAME}</a>. That covers what this site makes: the counts, the tables and '
                     "the files to download.</p>"
                     "<p>The underlying records belong to the state agencies named above as the sources.</p></div></section>")
        parts.append('<section class="sec"><h2>Updates and corrections</h2><div class="prose">'
                     "<p>The pages are rebuilt from the state files every week. If a figure here ever differs from a state's own file, the state's file is right. "
                     f"To report an error, write to {MAIL}. " + self.a(cur, "corrections/", "Every correction is listed") + ".</p>"
                     "</div></section>")
        self.emit(cur, "How to read these numbers", "Definitions, sources, time window and limits for every figure on ComplaintOdds.",
                  "\n".join(parts), [("How to read this", cur)])

    def families_method(self, cur, st):
        """The method page's list of the insurers whose companies are added up, each with the list it was read from."""
        if not st.get("families"):
            return ""
        items = "".join(
            f'<li>{self.a(cur, self.p_family(st, fam), esc(fam["name"]))}: {num(fam["count"])} companies ('
            + ", ".join(f'<a href="{esc(url)}">{esc(words)}</a>' for url, words in fam["sources"]) + ")</li>"
            for fam in sorted(st["families"], key=lambda f: f["name"].lower()))
        return ('<h3 class="q">One insurer, several companies</h3>'
                "<p>A well-known insurer often writes its policies through several companies, and the state files each complaint "
                "under the company that wrote the policy. For the insurers below, one page adds those companies up. A company "
                "is counted with an insurer only when the insurer's own page names it, and a company that merely shares a word "
                f"with the name is left out. The pages were read in {FAMILIES_READ}. A complaint that names two companies of one "
                "insurer is counted for each.</p>"
                + f"<ul>{items}</ul>")

    @staticmethod
    def brands_method(st):
        """The method page's list of the names people know, each with the page it was checked on."""
        found = {}
        for ln in st["lines"].values():
            for co in ln["companies"]:
                if co.get("brand"):
                    found.setdefault(co["name"], co)
        if not found:
            return ""
        items = "".join(f'<li>{esc(name)}: {esc(co["brand"])} (<a href="{esc(co["brand_source"])}">where this was checked</a>)</li>'
                        for name, co in sorted(found.items(), key=lambda kv: kv[0].lower()))
        return ('<h3 class="q">Names people know</h3>'
                "<p>The state lists each insurer under its legal name. Where a company's policies are sold under one better-known "
                "name, the pages give that name too. Each name below was checked on the website of the insurer or of the group it "
                "belongs to. A company that writes policies for several unrelated brands is shown under its legal name only.</p>"
                + f"<ul>{items}</ul>")

    def findings_page(self):
        """The strongest plain facts in the records, written so a reporter can lift and check them."""
        cur = "findings/"
        parts = ['<section class="head"><p class="kicker">For reporters and researchers</p><h1>What the records show</h1>'
                 '<p class="lead">Every figure below is counted from a state insurance department\'s own complaint file and is recounted '
                 "every week. Use any of them, with a link to the page it comes from.</p>"
                 f'<p class="sub">Questions, corrections and interview requests: {MAIL}</p></section>']
        for st in self.states:
            for rv in st.get("reviews", ())[:1]:
                if not self.review_lines(st, rv):
                    continue
                before_words = self.review_words(st, rv)[1][3:]        # "the same days of 2025", "2025"
                parts.append(f'<section class="sec"><h2>{esc(st["name"])} · {rv["year"]} against {esc(before_words)}</h2>'
                             '<div class="prose"><ul>' + "".join(f"<li>{f}</li>" for f in self.review_facts(cur, st, rv)) + "</ul><p>"
                             + self.a(cur, self.p_review(st, rv["year"]),
                                      f"{st['name']} insurance complaints in {rv['year']}: by problem and by insurer") + "</p></div></section>")
        for st in self.states:
            prim = st["primary"]
            for ln in st["lines"].values():
                A, adj = ln["all"], ln["adj"]
                items = [f"{num(A.n)} {adj} insurance complaints were closed between {month_year(st['from'])} and {long_date(st['to'])}. "
                         f"<b>{pc(A.rate(prim))}</b> {st['primary_phrase']}."]
                group = self.rank_group(st, ln)
                if group:
                    hi, lo = group[1][0], group[1][-1]
                    items.append(f"Among the {len(group[1])} insurers with at least {group[0]} complaints, the share ran from "
                                 f"{pc(lo['all'].rate(prim))} at {esc(known(lo))} to {pc(hi['all'].rate(prim))} at {esc(known(hi).rstrip('.'))}. "
                                 + self.a(cur, self.p_rank(st, ln), "See the ranking") + ".")
                tops = sorted(ln["topic_pages"], key=lambda t: ln["topics"][t].rate(prim))
                if len(tops) >= 2:
                    lo_t, hi_t = tops[0], tops[-1]
                    items.append("What the complaint was about mattered: "
                                 + self.a(cur, self.p_topic(st, ln, hi_t), esc(topic_label(ln["key"], hi_t).lower()))
                                 + f" {pc(ln['topics'][hi_t].rate(prim))} of {num(ln['topics'][hi_t].n)}, "
                                 + self.a(cur, self.p_topic(st, ln, lo_t), esc(topic_label(ln["key"], lo_t).lower()))
                                 + f" {pc(ln['topics'][lo_t].rate(prim))} of {num(ln['topics'][lo_t].n)}.")
                # the two problems most people arrive with, side by side: a delay and a denial end very differently
                pair = [t for t in ("claim-delay", "claim-denied") if t in ln["topics"] and ln["topics"][t].n >= CELL_MIN]
                if len(pair) == 2:
                    def named(t):
                        words = esc(about(ln["key"], t))
                        return self.a(cur, self.p_topic(st, ln, t), words) if t in ln["topic_pages"] else words
                    delay, denial = (ln["topics"][t] for t in pair)
                    items.append(f"A delay against a denial: complaints about {named(pair[0])}, {pc(delay.rate(prim))} of {num(delay.n)}; "
                                 f"about {named(pair[1])}, {pc(denial.rate(prim))} of {num(denial.n)}.")
                segs = sorted(ln["segments"].items(), key=lambda kv: -kv[1].n)[:2]
                if len(segs) == 2:
                    items.append("; ".join(f"{esc(name)}: {pc(t.rate(prim))} of {num(t.n)}" for name, t in segs) + ".")
                m = A.money() if prim == "money" else None
                if m:
                    items.append(f"The {num(m['count'])} recoveries added up to {usd(m['total'])}. Half were at least {usd(m['median'])}, "
                                 f"and the largest was {usd(m['max'])}.")
                if overturned_text(st, A):       # one count, and the two shares it can be given as
                    items.append(esc(overturned_text(st, A)))
                rates = ln.get("rates")
                if rates:
                    items.append(f"For {rates['year']}, the state counts {num(rates['complaints'])} confirmed complaints against {adj} insurers, "
                                 f"or <b>{rate_text(rates['rate'])}</b> for every 100,000 active policies. {len(rates['rows'])} insurers had "
                                 f"at least {num(rates['floor'])} policies. {self.rate_spread(rates)} "
                                 + self.rates_link(cur, st, ln, "See complaints per policy") + ".")
                parts.append(f'<section class="sec"><h2>{esc(st["name"])} · {esc(ln["name"])}</h2><div class="prose"><ul>'
                             + "".join(f"<li>{i}</li>" for i in items) + "</ul><p>"
                             + self.a(cur, self.p_line(st, ln), "Every insurer and every problem") + " · "
                             + self.a(cur, self.p_line(st, ln) + "insurers.csv", "Company table (CSV)") + "</p></div></section>")
        parts.append('<section class="sec"><h2>How to read and cite these</h2><div class="prose">'
                     "<p>The outcomes are each state's own labels. A complaint that ended with payment does not prove the complaint caused "
                     f'the payment. {self.a(cur, "method/", "Definitions, sources and limits")}.</p>'
                     f"<p>The tables are free to reuse with credit to {SITE_NAME} under the "
                     f'<a href="{LICENSE_URL}">{LICENSE_NAME}</a>. The underlying records belong to the state agencies named '
                     "as the sources.</p></div></section>")
        self.emit(cur, "What the records show", "The strongest plain facts in state insurance complaint records: how complaints ended, "
                  "by state, type of insurance, insurer and problem.", "\n".join(parts), [("Findings", cur)])

    def paid_section(self):
        """How the site is paid, for the About page. Nothing unless one of the two revenue switches is on."""
        if not self.paid:
            return ""
        ways = []
        if self.adsense:
            ways.append(f"<li><b>Advertising.</b> The pages show advertising through Google. Google chooses the ads and pays "
                        f"{SITE_NAME} for showing them. An ad can be for an insurance company. An ad is not a recommendation "
                        "by this site.</li>")
        if self.quote_links:
            lines = " and ".join(LINES[key]["name"].lower() for key in LINES if key in self.quote_links)
            ways.append(f"<li><b>Paid links.</b> The company pages and the pages that list insurers for {lines} carry one box marked "
                        f"&ldquo;Paid link&rdquo;. It leads to another site where you can ask for insurance quotes. {SITE_NAME} "
                        "may be paid when you ask for quotes through that link. The box names no insurance company.</li>")
        return ('<section class="sec"><h2>Advertising and paid links</h2><div class="prose">'
                f"<p>This is how the site is paid.</p><ul>{''.join(ways)}</ul>"
                "<p>Being paid this way does not change any figure on this site. The figures are counted from state records by a program that "
                "treats every company the same way. No one can pay to change, add or remove a figure.</p></div></section>")

    def about_page(self):
        cur = "about/"
        # With advertising or paid links on, the page says how the site is paid and no longer says it takes no money.
        money = ". How the site is paid is set out below." if self.paid else ", and it takes no money from insurers."
        body = ('<section class="head"><p class="kicker">About</p><h1>Why this exists</h1>'
                '<p class="lead">It is easy to find out how many complaints an insurer gets. It is hard to find out what happened next. '
                "State insurance departments publish that too, in files few people open. This site reads those files and shows the endings.</p></section>"
                '<section class="sec"><h2>What it is</h2><div class="prose">'
                f"<p>{SITE_NAME} is independent. It is not a law firm, an insurer or a government agency{money}</p>"
                "<p>The pages are built by a program that counts the state records and writes the same sentences for every company, so no company gets special treatment.</p>"
                f'<p>{self.a(cur, "method/", "How to read these numbers")}</p></div></section>'
                '<section class="sec"><h2>How the pages are made</h2><div class="prose"><ul>'
                "<li>Every week the program downloads each state's complaint file, counts it and rebuilds every page. No figure is typed in by hand, and none is estimated.</li>"
                "<li>The sentences are fixed wording with the counted numbers filled in. A page is not written afresh each week, and no text is generated when the pages are rebuilt.</li>"
                "<li>The program and its wording were written with an AI coding assistant. The figures are not its work: they are ordinary counts of the state's records.</li>"
                "<li>What a state's insurance department does with a complaint, and what Texas law says about claim deadlines, are summaries of the department's own pages and of the statute. Each one links to the page it was read from.</li>"
                "</ul></div></section>"
                '<section class="sec"><h2>How it is checked</h2><div class="prose"><ul>'
                "<li>Before anything is published, the program runs its tests, rebuilds the site and checks every link. If a state's file is smaller than expected, out of date, or gives impossible counts, nothing is published and the last good pages stay up.</li>"
                "<li>For Texas auto and home insurers, the state's own yearly count of confirmed complaints is set against the count this site makes from the complaint records.</li>"
                "<li>Anyone can repeat the counts. Each table of insurers can be downloaded as a file, and the state files they are "
                f'counted from are linked under {self.a(cur, "method/", "How to read these numbers")}.</li>'
                f"<li>If a figure here ever differs from a state's own file, the state's file is right. Write to {MAIL} and it will be corrected. "
                f'{self.a(cur, "corrections/", "Every correction is listed")}.</li>'
                "</ul></div></section>"
                + self.paid_section() +
                f'<section class="sec"><h2>Who runs this</h2><div class="prose"><p>{esc(WHO_RUNS)}</p>'
                f"<p>Corrections, questions and press: {MAIL}</p></div></section>")
        self.emit(cur, "About", "ComplaintOdds shows how insurance complaints filed with state regulators ended, using the states' own records.",
                  body, [("About", cur)])

    def corrections_page(self):
        """What has been corrected, and how to report an error. The list is config.CORRECTIONS."""
        cur = "corrections/"
        if config.CORRECTIONS:
            listed = "<ul>" + "".join(f"<li><b>{esc(day)}.</b> {esc(what)}</li>" for day, what in config.CORRECTIONS) + "</ul>"
        else:
            listed = "<p>No corrections so far.</p>"
        body = ('<section class="head"><p class="kicker">Corrections</p><h1>What has been corrected</h1>'
                '<p class="lead">When a figure or a statement on this site turns out to be wrong, it is corrected, and the correction is '
                "listed here with the day and what changed.</p></section>"
                f'<section class="sec"><h2>Corrections</h2><div class="prose">{listed}'
                f"<p>This list was started on {esc(config.CORRECTIONS_SINCE)}. The site went up on {esc(config.SITE_SINCE)}.</p></div></section>"
                '<section class="sec"><h2>What counts as a correction</h2><div class="prose"><ul>'
                "<li>A figure that was counted wrongly.</li>"
                "<li>A definition, or a statement about a state's records, rules or deadlines, that was wrong.</li>"
                "<li>An insurer shown under a name, or among a group of companies, that it does not belong to.</li></ul>"
                "<p>The weekly recount is not a correction. Every figure is counted again each week from the states' files, so figures "
                "move as the states close more complaints. Clearer wording that changes no meaning is not listed either.</p>"
                "</div></section>"
                '<section class="sec"><h2>Report an error</h2><div class="prose">'
                f"<p>Write to {MAIL}. Say which page and which figure, and what the state's own file shows if you have looked. "
                "If a figure here differs from a state's file, the state's file is right.</p>"
                f'<p>{self.a(cur, "method/", "How the figures are counted")} · {self.a(cur, "about/", "How the pages are checked")}</p>'
                "</div></section>")
        self.emit(cur, "Corrections", f"Every correction made to a figure or statement on {SITE_NAME}, and how to report an error.",
                  body, [("Corrections", cur)])

    def terms_page(self):
        """The terms of use, in plain words. Written for this site, not taken from a template, and not reviewed by a lawyer."""
        cur = "terms/"
        ads = bool(self.adsense) and not self.preview
        tools = " and ".join(["the complaint summary builder"] + [f"the {st['name']} claim deadline check" for st in self.states if self.p_deadline(st)])
        body = ('<section class="head"><p class="kicker">Terms of use</p><h1>Terms of use</h1>'
                f'<p class="lead">{SITE_NAME} is free to use. These are the terms, in plain words.</p></section>'
                '<section class="sec"><h2>What this site is</h2><div class="prose">'
                f"<p>{SITE_NAME} publishes counts made from public state insurance complaint records, and tools for people with an "
                "insurance claim problem. It is independent. It is not a law firm, an insurer or a government agency.</p></div></section>"
                '<section class="sec"><h2>Not legal advice</h2><div class="prose">'
                "<p>Nothing on this site is legal advice, and using it does not make anyone your lawyer. "
                f"{tools[0].upper() + tools[1:]} give general information. They are not a substitute for the advice of an attorney.</p>"
                "</div></section>"
                '<section class="sec"><h2>What the figures are, and are not</h2><div class="prose"><ul>'
                "<li>The figures are counted from the files each state publishes. Where a state's file is wrong or incomplete, so is the count.</li>"
                "<li>The figures change. Every page is counted again each week as the states close more complaints.</li>"
                "<li>A complaint that ended with payment does not prove that the complaint caused the payment.</li>"
                "<li>How past complaints ended does not predict how yours will end.</li>"
                "<li>A company's figures describe the complaints filed against it. They are not a rating of the company, and this site "
                "does not call any insurer good or bad.</li></ul></div></section>"
                '<section class="sec"><h2>No promise that it is right</h2><div class="prose">'
                "<p>The site is offered as it is. It can be wrong, out of date or unavailable, and no one promises otherwise. Before you "
                "rely on a figure for a decision that matters, check it against the state's own file, which every page links to.</p>"
                f'<p>Errors that are found are corrected and {self.a(cur, "corrections/", "listed")}.</p></div></section>'
                '<section class="sec"><h2>Using what is here</h2><div class="prose"><ul>'
                f'<li>The tables are free to reuse under the <a href="{LICENSE_URL}">{LICENSE_NAME}</a>. Say they came from '
                f"{SITE_NAME} and link to the page.</li>"
                "<li>The complaint records belong to the states that publish them.</li>"
                "<li>Insurers are named only to say which company the records name. This site is not connected with any of them.</li>"
                "</ul></div></section>"
                + ('<section class="sec"><h2>Advertising and links</h2><div class="prose">'
                   "<p>Some pages carry advertising, which Google chooses. An ad is not a recommendation by this site. A link to another "
                   "site takes you to that site, which has its own terms and its own privacy policy.</p></div></section>" if ads else "")
                + '<section class="sec"><h2>Your information</h2><div class="prose">'
                f'<p>What this site does and does not record is set out on the {self.a(cur, "privacy/", "privacy page")}.</p></div></section>'
                '<section class="sec"><h2>Changes and questions</h2><div class="prose">'
                f"<p>These terms were last changed on {esc(config.TERMS_DATE)}. Questions: {MAIL}</p></div></section>")
        self.emit(cur, "Terms of use", f"The terms of use for {SITE_NAME}, in plain words: what the figures are, what they are not, and how they may be reused.",
                  body, [("Terms of use", cur)])

    def privacy_page(self):
        cur = "privacy/"
        ads = bool(self.adsense) and not self.preview
        counted = bool(self.google_tag) and not self.preview
        if counted:
            lead = (f"{SITE_NAME} does not ask for your name or your email, and nothing you type here is sent anywhere. "
                    "It counts visits with Google Analytics, which sets cookies in your browser."
                    + (" The pages also carry Google's advertising code, and Google may use cookies for that too." if ads else "")
                    + " The complaint summary builder and the claim deadline check load none of this.")
            desc = (f"{SITE_NAME} counts visits with Google Analytics, which uses cookies"
                    + (", and shows advertising through Google" if ads else "")
                    + ". Nothing you type is sent anywhere. The summary builder runs in your browser.")
        elif ads:
            lead = (f"{SITE_NAME} does not ask for, collect or store anything about you, and sets no cookies of its own. The "
                    "pages carry Google's advertising code, and Google may use cookies.")
            desc = (f"{SITE_NAME} collects nothing about you. It shows advertising through Google, which may use cookies. "
                    "The summary builder runs in your browser.")
        else:
            lead = "Nothing. The site sets no cookies and runs no tracking scripts."
            desc = "ComplaintOdds sets no cookies and runs no tracking. The complaint summary builder runs in your browser."
        tools = "".join(f"<p>The {esc(st['name'])} claim deadline check works the same way. The dates you enter stay in your browser. If you ask it to pass them to the summary builder, that browser tab holds them until the builder opens, and they are not sent anywhere.</p>"
                        for st in self.states if self.p_deadline(st))
        quiet = ("<p>Neither page loads a visit counter or advertising code. They are the two pages where people type about "
                 "their own claim, so nothing on them reports to anyone.</p>" if counted or ads else "")
        kept = ("<p>The builder can keep a draft on your device, and does so only if you tick the box that asks for it. The draft "
                "stays in that browser until you untick the box or clear it. It is not sent anywhere. Leave the box unticked on a "
                "shared computer.</p>"
                "<p>A link to the builder from an insurer's page fills in the insurer's name. The name travels in the part of the "
                "address after the # sign. A browser keeps that part to itself and does not send it to any site.</p>")
        body = ('<section class="head"><p class="kicker">Privacy</p><h1>What this site does with your information</h1>'
                f'<p class="lead">{lead}</p></section>'
                '<section class="sec"><h2>The summary builder</h2><div class="prose">'
                "<p>The complaint summary builder runs entirely in your browser. What you type is not sent to this site or to anyone else. "
                "It leaves your device only when you copy it and paste it somewhere yourself, or print it.</p>"
                f"{kept}{tools}{quiet}</div></section>")
        if counted:     # what is counted, what is not, and how a visitor can stay out of the count
            body += ('<section class="sec"><h2>Counting visits</h2><div class="prose">'
                     "<p>This site uses Google Analytics to count visits. Each page, apart from the summary builder and the claim "
                     "deadline check, loads a script from Google, and Google sets "
                     "cookies in your browser that tell one visit from the next. The counts show which pages were read, roughly "
                     "where in the world a visitor was, what kind of device and browser they used and which site sent them here. "
                     "They also show when a visitor reached the bottom of a page, followed a link to another site or downloaded "
                     "a table.</p>"
                     "<p>A few actions are counted as well: that the insurer search on the home page was used, with the state and the "
                     "type of insurance of the insurer chosen; that a search found nothing; and that the questions under "
                     "&ldquo;Complaints like yours&rdquo; were used. What you typed in the search and what you answered are never "
                     "part of the count.</p>"
                     "<p>Nothing you type on this site goes to Google Analytics. It is set not to record what happens in the "
                     "forms. The counts are not used to personalise advertising.</p>"
                     "<p>For a visitor whose device is set to a European time zone, the site tells Google Analytics not to set "
                     "those cookies. That takes in the European Economic Area, the United Kingdom and Switzerland. The page "
                     "reads the time zone in your browser to decide this, and that check sends nothing anywhere.</p>"
                     f'<p>You can stop Google Analytics from counting your visits, here and on other sites, with '
                     f'<a href="{GOOGLE_ANALYTICS_OPTOUT}">Google\'s opt-out add-on for browsers</a>.</p></div></section>')
        if ads:         # what Google asks a site that shows its ads to tell visitors, in our own words
            body += ('<section class="sec"><h2>Advertising</h2><div class="prose">'
                     "<p>This site uses Google AdSense to show advertising. To do that, each page, apart from the summary builder "
                     "and the claim deadline check, loads a script from Google. "
                     "Google and its partners may use cookies and similar technology to show and measure ads, including ads based "
                     "on your earlier visits to this and other sites.</p>"
                     f'<p>You can turn off personalised ads in <a href="{GOOGLE_AD_SETTINGS}">Google\'s Ads Settings</a>, and read '
                     f'<a href="{GOOGLE_PARTNER_SITES}">how Google uses information from sites that use its services</a>. '
                     "Advertising does not change any figure on this site.</p></div></section>")
        if self.quote_links and not self.preview:
            body += ('<section class="sec"><h2>Paid links</h2><div class="prose">'
                     "<p>Some pages carry a link marked &ldquo;Paid link&rdquo;. If you follow it, you leave this site. The site it "
                     "leads to has its own privacy policy, and what you enter there goes to that site, not to this one.</p></div></section>")
        self.emit(cur, "Privacy", desc, body, [("Privacy", cur)])

    def not_found(self):
        body = ('<section class="head"><p class="kicker">404</p><h1>That page is not here</h1>'
                f'<p class="lead">It may have moved when the records were rebuilt. {self.a("", "", "Start from the home page")}.</p></section>')
        self.emit("", "Page not found", "Page not found.", body, listed=False, file_name="404.html", base=BASE_PATH,
                  first="" if self.preview else f"<script>{RECOVER}</script>")

    # ---------- everything ----------
    def llms_txt(self):
        """A plain-text map of the site for programs that read it: what it is, how to read a figure, and the main pages."""
        def link(words, path, note=""):
            return f"- [{words}]({SITE_URL}/{path})" + (f": {note}" if note else "")

        regulators = " and ".join(f"the {st['regulator']}" for st in self.states)
        out = [f"# {SITE_NAME}", "",
               f"> How insurance complaints filed with state insurance departments ended, insurer by insurer and problem by "
               f"problem. Counted from the public records of {regulators}, and rebuilt every week.", "",
               f"{SITE_NAME} is independent. It is not a law firm, an insurer or a government agency, and nothing on it "
               "is legal advice. A complaint that ended with payment does not prove the complaint caused the payment, and past "
               "outcomes do not predict the outcome of any one complaint. The outcomes are each state's own labels on its own records.",
               "", f"The tables and counts are free to reuse with credit to {SITE_NAME} under the {LICENSE_NAME}: {LICENSE_URL}", ""]
        for st in self.states:
            state, prim = st["name"], st["primary"]
            total = sum(ln["all"].n for ln in st["lines"].values())
            out += [f"## {state}", "",
                    f"Complaints closed {month_year(st['from'])} to {long_date(st['to'])}. The share these pages lead with is the "
                    f"share of complaints that {st['primary_phrase']}.", "",
                    link(f"{state} insurance complaints", self.p_state(st), f"{num(total)} complaints, by company and type of claim")]
            for ln in st["lines"].values():
                out.append(link(f"{state} {ln['adj']} insurance complaints", self.p_line(st, ln),
                                f"{num(ln['all'].n)} complaints, {pc(ln['all'].rate(prim))} {st['primary_phrase']}; "
                                f"{len(ln['companies'])} insurers and every problem"))
                out.append(link(f"{state} {ln['adj']} insurers, the table as CSV", self.p_line(st, ln) + "insurers.csv"))
                if self.rank_group(st, ln):
                    out.append(link(f"{state} {ln['adj']} insurers ranked by that share", self.p_rank(st, ln)))
                if ln.get("rates"):
                    out.append(link(f"{state} {ln['adj']} insurers by confirmed complaints per 100,000 policies", self.p_rates(st, ln)))
            out += [link(f"{fam['name']} companies in {state}, added up", self.p_family(st, fam),
                         f"{num(fam['all'].n)} complaints against {fam['count']} companies") for fam in st.get("families", ())]
            out += [link(f"{state} insurance complaints in {rv['year']}, set against the year before", self.p_review(st, rv["year"]),
                         self.review_sentence(st, rv).rstrip(".")) for rv in st.get("reviews", ()) if self.review_lines(st, rv)]
            out += [link(q, to) for q, to in self.asked(st)]
            out += [link(f"{a['name']} vs {b['name']}: {state} complaints side by side", self.p_compare(st, a, b))
                    for a, b in self.compare_pairs(st)]
            if self.p_deadline(st):
                out.append(link(f"{state} claim deadline check", self.p_deadline(st),
                                "the time limits state law sets on a claim on your own policy, and a form that counts the days"))
            if st.get("process"):
                out.append(link(f"How to file an insurance complaint in {state}: a guide to print", self.p_handout(st)))
            if self.p_guia(st):
                out.append(link(f"Cómo presentar una queja contra una aseguradora en {state}", self.p_guia(st),
                                "the same guide in Spanish"))
            out.append("")
        records, by_company, totals_only, nothing = self.kinds_count()
        out += ["## Every state", "",
                link("Insurance complaints, state by state", "states/",
                     f"where to file in each of {len(directory.DIRECTORY)} jurisdictions, each department's own yearly numbers and "
                     f"what it publishes: {records} publish every complaint, {by_company} more publish figures by company, "
                     f"{totals_only} publish yearly totals only"), ""]
        out += [link(f"Insurance complaints in {e['name']}", e["slug"] + "/",
                     "where to file, the department's own numbers and what the state publishes")
                for e in directory.DIRECTORY.values() if not self.on_site(e)] + [""]
        out += ["## Reading the numbers", "",
                link("How to read these numbers", "method/", "definitions, sources and limits"),
                link("What the words mean", "words/", "insurance and complaint-record words in everyday language"),
                link("Use the data", "data/", "every count as CSV: by insurer, by problem and by year, with what each column holds"),
                link("Findings", "findings/", "the main figures for each state on one page"),
                link("File a complaint", "file-a-complaint/", "where to file in each state, and a builder that drafts the summary"),
                link("About", "about/", "who runs the site and how it is paid"), ""]
        return "\n".join(out)

    def build(self):
        self.home_page()
        if self.preview:
            return self.pages
        for st in self.states:
            self.state_page(st)
            self.works_page(st)
            self.time_page(st)
            self.after_page(st)
            if self.p_third(st):
                self.third_party_page(st)
            if self.p_deadline(st):
                self.deadline_page(st)
            for fam in st.get("families", ()):
                self.family_page(st, fam)
            for rv in st.get("reviews", ()):
                self.review_page(st, rv)
            self.handout_page(st)
            self.guia_page(st)
            for a, b in self.compare_pairs(st):
                self.compare_page(st, a, b)
            if self.has_most(st):
                self.most_page(st)
            if self.has_common(st):
                self.common_page(st)
            for ln in st["lines"].values():
                self.line_page(st, ln)
                self.rank_page(st, ln)
                self.rates_page(st, ln)
                for i, co in enumerate(ln["companies"]):
                    self.company_page(st, ln, co, i)
                for t in ln["topic_pages"]:
                    self.topic_page(st, ln, t)
        for e in directory.DIRECTORY.values():
            if not self.on_site(e):
                self.directory_page(e)
        self.states_page()
        self.file_page()
        if not self.preview:
            self.queja_page()
        self.method_page()
        self.words_page()
        self.data_page()
        self.findings_page()
        self.about_page()
        self.corrections_page()
        self.terms_page()
        self.privacy_page()
        self.not_found()
        # The sitemap gives each page the day its content last changed, not the day of this build. The content is the
        # page's title, its description and what sits inside <main>: its own words and figures, without the shared
        # head and footer.
        dates = {}
        for p in self.paths:
            doc = self.pages[p + "index.html"]
            own = [re.search(pattern, doc, re.S).group(1) for pattern in (
                r"<title>(.*?)</title>", r'<meta name="description" content="(.*?)">', r"<main>(.*)</main>")]
            mark = hashlib.sha256("\n".join(own).encode("utf-8")).hexdigest()[:16]
            before = self.previous.get(p) or {}
            same = before.get("print") == mark and re.fullmatch(r"\d{4}-\d\d-\d\d", str(before.get("date", "")))
            dates[p] = {"print": mark, "date": before["date"] if same else self.built.isoformat()}
            if not same:
                self.changed.append(p)
        urls = "".join(f"<url><loc>{SITE_URL}/{p}</loc><lastmod>{dates[p]['date']}</lastmod></url>" for p in self.paths)
        self.pages["sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                     + urls + "</urlset>\n")
        self.pages["page-dates.json"] = json.dumps(dates, separators=(",", ":")) + "\n"      # read back by the next build
        self.pages["robots.txt"] = f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n"
        self.pages["llms.txt"] = self.llms_txt()
        if self.adsense:        # the line Google asks a publisher to serve at /ads.txt: its id without the leading "ca-"
            self.pages["ads.txt"] = f"google.com, {self.adsense[3:]}, DIRECT, f08c47fec0942fa0\n"
        return self.pages
