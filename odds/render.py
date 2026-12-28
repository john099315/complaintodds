"""Renders every page of the site from the assembled state structures."""
import csv
import html
import io
import json
from urllib.parse import urlencode, urlparse

from .config import CELL_MIN, CONTACT_EMAIL, FIND_DEFAULT, SITE_NAME, SITE_URL, TOPICS
from .model import pct, per_100k
from .shape import topic_label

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
ABOUT_BY_LINE = {
    ("home", "loss-of-use"): "living expenses or loss of use",
    ("health", "lowball-offer"): "a claim payment the person called too low",
}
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


def window(st):
    return f"complaints closed {month_year(st['from'])} to {long_date(st['to'])}"


def about(line_key, topic):
    return ABOUT_BY_LINE.get((line_key, topic), ABOUT[topic])


def compare(p, base):
    if p - base >= 3:
        return "above"
    if base - p >= 3:
        return "below"
    return "about the same as"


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
    cells = [td(num(tally.n), "num", tally.n, "Complaints"),
             bar_td(tally.m[prim], tally.n, st["short"][prim], ref, ref_label)]
    for k in st["metrics"]:
        if k != prim:
            cells.append(td(pc(tally.rate(k)), "num", f"{tally.rate(k):.3f}", st["short"][k]))
    if prim == "money":
        m = tally.money()
        ok = m and m["count"] >= 5
        cells.append(td(usd(m["median"]) if ok else "&ndash;", "num", f"{m['median']:.2f}" if ok else 0, "Typical recovery"))
    return cells


def table(caption, heads, rows, sortable=False, tid=""):
    ths = []
    for label, cls, typ in heads:
        inner = f'<button type="button">{esc(label)}</button>' if sortable else esc(label)
        ths.append(f'<th{" class=" + chr(34) + cls + chr(34) if cls else ""} data-type="{typ}">{inner}</th>')
    attrs = (f' id="{tid}"' if tid else "") + (' class="sortable"' if sortable else "")
    body = "".join("<tr>" + "".join(r) + "</tr>" for r in rows)
    return (f'<div class="scroll"><table{attrs}><caption>{esc(caption)}</caption><thead><tr>{"".join(ths)}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def extra_facts(st, tally, avg=None):
    out = []
    if st["code"] == "tx":
        s = f"The state confirmed {pc(tally.rate('confirmed'))} of them"
        out.append(s + (f", against {pc(avg.rate('confirmed'))} for all insurers." if avg else "."))
    else:
        m = tally.money()
        if m and m["count"] >= 5:
            out.append(f"Where money came back, the typical recovery was {usd(m['median'])}, and the recoveries added up to {usd(m['total'])}.")
        s = f"{st['name']} found {pc(tally.rate('justified'))} of them justified"
        out.append(s + (f", against {pc(avg.rate('justified'))} for all insurers." if avg else "."))
        dec = tally.m["decided"]
        if dec >= CELL_MIN:
            s = (f"Of the {num(dec)} where the state recorded the company's position as upheld or overturned, "
                 f"{pc(pct(tally.m['overturned'], dec))} were overturned")
            out.append(s + (f", against {pc(pct(avg.m['overturned'], avg.m['decided']))} for all insurers."
                            if avg and avg.m["decided"] >= CELL_MIN else "."))
    d = tally.median_days()
    if d is not None:
        out.append(f"Half were closed within {int(d + 0.5)} days of being filed.")
    return " ".join(out)


BUILDER = """<div class="card" id="builder">
<div class="form">
<div><label for="lb-state">Your state</label><select id="lb-state"></select></div>
<div><label for="lb-insurer">Insurance company</label><input type="text" id="lb-insurer" autocomplete="off"></div>
<div><label for="lb-claim">Claim number</label><input type="text" id="lb-claim" autocomplete="off"></div>
<div><label for="lb-role">You are</label><select id="lb-role"><option value="own">The company's policyholder</option><option value="third">Not its customer. It insures the other driver</option><option value="family">Filing for a family member</option></select></div>
<div><label for="lb-dol">Date of the loss or service</label><input type="date" id="lb-dol"></div>
<div><label for="lb-reported">Date you reported the claim</label><input type="date" id="lb-reported"></div>
<div class="wide"><span class="lab">What went wrong</span><div class="checks">
<label for="lb-p-delay"><input type="checkbox" id="lb-p-delay">The claim is taking too long</label>
<label for="lb-p-noresp"><input type="checkbox" id="lb-p-noresp">No one returns my calls or messages</label>
<label for="lb-p-low"><input type="checkbox" id="lb-p-low">The offer is too low</label>
<label for="lb-p-deny"><input type="checkbox" id="lb-p-deny">The claim was denied</label>
</div></div>
<div><label for="lb-offer">Their offer, if any</label><input type="text" id="lb-offer" inputmode="decimal" autocomplete="off"></div>
<div><label for="lb-mine">Your documented amount</label><input type="text" id="lb-mine" inputmode="decimal" autocomplete="off"></div>
<div class="wide"><label for="lb-details">Anything else the department should know</label><textarea id="lb-details"></textarea></div>
<div class="wide"><label for="lb-ask">What you want the company to do</label><textarea id="lb-ask"></textarea></div>
<div><label for="lb-name">Your name</label><input type="text" id="lb-name" autocomplete="name"></div>
<div><label for="lb-contact">Phone or email</label><input type="text" id="lb-contact" autocomplete="off"></div>
</div>
<div class="out-head"><span class="lab">Your complaint summary</span><button class="btn solid" id="lb-copy" type="button">Copy summary</button></div>
<pre id="lb-out" tabindex="0"></pre>
<p class="where" id="lb-where"></p>
<p class="note">Nothing you type here is sent anywhere. This page keeps it in your browser only.</p>
</div>"""

STEPS = """<ol class="steps">
<li><span>Find your claim number and the company's full name. Both are on the adjuster's letter or your policy declarations page.</span></li>
<li><span>Write down dates: when you reported the claim, when you last asked for an answer, and what you were told.</span></li>
<li><span>Fill in the summary and copy it into your state insurance department's complaint form. The department forwards your complaint to the company and reviews its response.</span></li>
</ol>"""


class Site:
    def __init__(self, states, built, preview=False):
        self.states = states
        self.built = built
        self.preview = preview
        self.pages = {}
        self.paths = []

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
    def rank_group(st, ln):
        """Companies big enough to rank: twice the floor for a company page, and at least ten of them."""
        floor = st["min_company"] * 2
        cos = [c for c in ln["companies"] if c["all"].n >= floor]
        cos.sort(key=lambda c: (-c["all"].rate(st["primary"]), c["name"]))
        return (floor, cos) if len(cos) >= 10 else None

    @staticmethod
    def rel(cur, to):
        return ("../" * cur.count("/") + to) or "./"

    def a(self, cur, to, text, cls=""):
        c = f' class="{cls}"' if cls else ""
        if self.preview:
            return f"<span{c}>{text}</span>"
        return f'<a{c} href="{self.rel(cur, to)}">{text}</a>'

    # ---------- layout ----------
    def emit(self, path, title, desc, body, crumbs=(), listed=True, file_name="index.html", base="", ld=()):
        pre = "../" * path.count("/")
        full = title if path == "" else f"{title} | {SITE_NAME}"
        latest = max(st["to"] for st in self.states)
        nav = "".join(self.a(path, self.p_state(st), esc(st["name"])) for st in self.states)
        nav += self.a(path, "file-a-complaint/", "File a complaint") + self.a(path, "method/", "How to read this")
        if self.preview:
            nav = ""
        head = [
            '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
            f"<title>{esc(full)}</title>",
        ]
        if base:
            head.append(f'<base href="{base}">')
        if self.preview:
            head.append('<meta name="claude:search" content="ComplaintOdds is a lookup tool built on public state insurance '
                        'complaint records from Texas and Connecticut. Pick a state, a type of insurance and a company to see '
                        'how complaints against it ended: claim settled, more money, or money recovered. It also has tables by '
                        'problem, a complaint summary builder with a copy button, and source notes. It looks like a state '
                        'ledger: pale paper, blue ink, condensed headings and thin meters.">')
        else:
            head += [f'<meta name="description" content="{esc(desc)}">',
                     f'<link rel="canonical" href="{SITE_URL}/{path}">',
                     f'<meta property="og:title" content="{esc(full)}">',
                     f'<meta property="og:description" content="{esc(desc)}">',
                     '<meta property="og:type" content="website">', f'<meta property="og:url" content="{SITE_URL}/{path}">',
                     f'<meta property="og:site_name" content="{SITE_NAME}">',
                     f'<meta property="og:image" content="{SITE_URL}/assets/og.png">',
                     '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
                     '<meta name="twitter:card" content="summary_large_image">']
            head += ['<script type="application/ld+json">' + json.dumps(d).replace("</", "<\\/") + "</script>" for d in ld]
            if not listed:
                head.append('<meta name="robots" content="noindex">')
        head += [
            '<link rel="preconnect" href="https://fonts.googleapis.com">',
            '<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700;800&display=swap" rel="stylesheet">',
            '<link href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;600;700;800&display=swap" rel="stylesheet">',
            '<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">',
            f'<link rel="stylesheet" href="{pre}assets/site.css">',
        ]
        trail = ""
        if crumbs:
            items = [(SITE_NAME, "")] + list(crumbs)
            trail = '<nav class="crumbs" aria-label="Breadcrumb">' + " / ".join(self.a(path, p, esc(n)) for n, p in items) + "</nav>"
            if not self.preview:
                ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "name": n, "item": f"{SITE_URL}/{p}"} for i, (n, p) in enumerate(items)]}
                head.append('<script type="application/ld+json">' + json.dumps(ld) + "</script>")
        brand = self.a(path, "", "Complaint<b>Odds</b>", "brand")
        tag = '<span class="tag">Preview</span>' if self.preview else ""
        foot_nav = (self.a(path, "method/", "How to read this") + self.a(path, "findings/", "Findings") + self.a(path, "about/", "About")
                    + self.a(path, "privacy/", "Privacy"))
        if self.preview:
            foot_nav = ""
        doc = (
            '<!DOCTYPE html>\n<html lang="en">\n<head>\n' + "\n".join(head) + "\n</head>\n<body>\n"
            f'<div class="wrap">\n<header class="mast">{brand}<nav class="nav" aria-label="Main">{nav}</nav>{tag}</header>\n{trail}\n'
            f"<main>\n{body}\n</main>\n"
            f'<footer class="foot"><p>{SITE_NAME} is an independent project. It is not a law firm, an insurer or a government '
            f"agency, and nothing here is legal advice. A complaint that ended with payment does not prove the complaint caused "
            f"the payment.</p><p>State records through {long_date(latest)}. Pages built {long_date(self.built)}.</p>"
            f"<nav>{foot_nav}</nav></footer>\n</div>\n"
            f'<div id="tip" hidden></div>\n<script src="{pre}assets/app.js" defer></script>\n'
            + (HOT + "\n" if self.preview else "") + "</body>\n</html>\n"
        )
        self.pages[path + file_name] = doc
        if listed and file_name == "index.html":
            self.paths.append(path)

    # ---------- shared blocks ----------
    def topic_rows(self, cur, st, ln, source, ref_from=None, ref_label=""):
        """Rows of the problems-and-claim-types table. `source` maps topic -> Tally."""
        rows = []
        for t in ln["topics"]:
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
        who = f" about {esc(company)}" if company else ""
        find = (ln or {}).get("find") or FIND_DEFAULT
        query = "" if self.preview or not company else "?" + esc(urlencode({"c": company, "s": st["name"]}))
        builder = (f'<a href="{self.rel(cur, "file-a-complaint/")}{query}">complaint summary builder</a>'
                   if not self.preview else "complaint summary builder")
        return (
            '<ol class="steps">'
            f"<li><span>{esc(find)}</span></li>"
            "<li><span>Write down dates: when you reported the claim, when you last asked for an answer, and what you were told.</span></li>"
            f"<li><span>Put it in a short, factual summary. The {builder} writes one from your answers.</span></li>"
            f'<li><span>File it{who} with <a href="{st["file_url"]}">{esc(st["file_label"])}</a>.{esc(st["file_extra"])} '
            "Filing costs nothing. The department forwards your complaint to the company and reviews its response.</span></li>"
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
        if self.preview:
            return ""
        return '<p class="more">' + self.a(cur, self.p_line(st, ln) + "insurers.csv", "Download this table (CSV)") + "</p>"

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
                    f'{counted(rec["policies"], f"{adj} insurance policy", f"{adj} insurance policies")} in force for this company '
                    f'at the end of {year}, and confirmed {counted(rec["complaints"], "complaint")} against it '
                    f'that year.</p><p class="note">This site gives a rate only for insurers with at least {num(rates["floor"])} policies. '
                    "With fewer, a handful of complaints would change the rate a lot.</p></div>")
        else:
            text = (f'<div class="card"><p class="lead">In {year} {esc(state)} confirmed '
                    f'{counted(rec["complaints"], f"{adj} insurance complaint")} against this company. It had {num(rec["policies"])} '
                    f'{adj} insurance policies in force at the end of that year. ')
            if rec["complaints"]:
                text += (f'That is <b>{rate_text(rec["rate"])}</b> confirmed complaints for every 100,000 policies, against '
                         f'{rate_text(rates["rate"])} for all {adj} insurers in the state.</p>')
            else:
                text += (f'For all {adj} insurers in the state, there were {rate_text(rates["rate"])} confirmed complaints for '
                         "every 100,000 policies.</p>")
            index = ("" if rec["index"] is None or not rec["complaints"] else
                     f'The state\'s own complaint index for the company was {rec["index"]:.2f}. An index of 1.00 is the average. '
                     "A lower index means fewer confirmed complaints for the company's share of policies, and a higher one means more. ")
            few = ("The count is small, so one or two complaints more or fewer would change the rate noticeably. "
                   if 0 < rec["complaints"] < CELL_MIN else "")
            text += (f'<p class="note">{index}{few}These figures cover one year and only the complaints the state confirmed. '
                     "They do not show how any one claim will go.</p></div>")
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
            "complaints it confirmed in a year and the policies the company had in force on December 31 of that year. The pages use "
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
        head = ["State", "Insurance", "Company", "Complaints"]
        for label in st["metrics"].values():
            head += [f"{label}: complaints", f"{label}: percent"]
        if money:
            head += ["Recoveries", "Dollars recovered", "Median recovery"]
        head += ["Median days to close", "Closed from", "Closed through", "Source"]
        rates = ln.get("rates")
        if rates:
            head += ["Policy year", "Confirmed complaints in policy year", "Policies in force at year end",
                     "Confirmed complaints per 100000 policies", "State complaint index", "Policy count source"]
        w.writerow(head)

        def row(name, t, rec=None):
            out = [st["name"], ln["name"], name, t.n]
            for key in st["metrics"]:
                out += [t.m[key], f"{pct(t.m[key], t.n):.1f}"]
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
            w.writerow(row(co["name"], co["all"], co.get("policy")))
        return buf.getvalue()

    def dataset_ld(self, st, ln, desc):
        cur = self.p_line(st, ln)
        return {"@context": "https://schema.org", "@type": "Dataset",
                "name": f"{st['name']} {ln['adj']} insurance complaints by insurer: how they ended",
                "description": f"{desc} Counted from the {st['regulator']}'s public complaint records and recounted every week.",
                "url": f"{SITE_URL}/{cur}", "isAccessibleForFree": True,
                "creator": {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL},
                "isBasedOn": [st["source_url"], st["policies"]["url"]] if ln.get("rates") else st["source_url"],
                "temporalCoverage": f"{st['from']:%Y-%m-%d}/{st['to']:%Y-%m-%d}",
                "spatialCoverage": {"@type": "Place", "name": f"{st['name']}, United States"},
                "dateModified": f"{self.built:%Y-%m-%d}",
                "keywords": [f"{ln['adj']} insurance", "insurance complaints", st["name"], st["regulator"]],
                "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv",
                                  "contentUrl": f"{SITE_URL}/{cur}insurers.csv"}]}

    # ---------- pages ----------
    def company_page(self, st, ln, co, rank):
        cur = self.p_company(st, ln, co)
        a_, A = co["all"], ln["all"]
        prim = st["primary"]
        p, P = a_.rate(prim), A.rate(prim)
        state, adj = st["name"], ln["adj"]
        avg_label = f"{state} average"
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {esc(ln["name"])} · {window(st)}</p>'
            f'<h1>{esc(co["name"])}</h1>'
            f'<p class="lead">{num(a_.n)} {esc(state)} {adj} insurance complaints named this company. <b>{pc(p)}</b> '
            f'{st["primary_phrase"]}. That is {compare(p, P)} the {pc(P)} for all {adj} insurers in the state.</p>'
            f'<p class="lead">{esc(extra_facts(st, a_, A))}</p></section>',
            f'<section class="sec"><h2>How the complaints ended</h2><div class="card">{metric_list(st, a_, A, avg_label)}'
            f'{tick_note(f"Dashed tick: all {adj} insurers in {state}.")}</div></section>',
        ]
        if ln.get("rates"):
            body.append(self.rate_block(cur, st, ln, co))
        rows = self.topic_rows(cur, st, ln, co["topics"], ln["topics"], avg_label)
        if rows:
            body.append(
                '<section class="sec"><h2>By problem and type of claim</h2>'
                f'<p class="sub">Only groups with at least {CELL_MIN} complaints are shown. A complaint can fall in more than one group.</p>'
                + table(f"{co['name']} · {state} · {ln['name']}", tally_heads(st, "Problem or claim type"), rows)
                + tick_note(f"Dashed tick: the same kind of complaint across all {adj} insurers in {state}.") + "</section>")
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
                f'<li>{self.a(cur, self.p_company(st, ln, c), esc(c["name"]))} <span class="n">{pc(c["all"].rate(prim))} of {num(c["all"].n)}</span></li>'
                for c in near)
            all_link = self.a(cur, self.p_line(st, ln), "All %d companies and every claim type" % len(ln["companies"]))
            body.append(f'<section class="sec"><h2>Other {adj} insurers in {esc(state)}</h2><ul class="links">{items}</ul>'
                        f'<p class="more">{all_link}</p></section>')
        body.append(self.source_note(cur, st, ln))
        title = f"{co['name']}: {state} {adj} insurance complaints"
        desc = (f"{num(a_.n)} {state} {adj} insurance complaints named {co['name']}. {pc(p)} {st['primary_phrase']}. "
                "See the record by problem and how to file your own.")
        self.emit(cur, title, desc, "\n".join(body),
                  [(state, self.p_state(st)), (ln["name"], self.p_line(st, ln)), (co["name"], cur)])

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
            f'{tick_note(f"Dashed tick: all {adj} insurance complaints in {state}.")}</div></section>',
        ]
        rows = []
        for co in ln["companies"]:
            t = co["topics"].get(topic)
            if t and t.n >= st["min_topic_company"]:
                name = self.a(cur, self.p_company(st, ln, co), esc(co["name"]))
                rows.append((t.n, [td(name, "name", co["name"])] + tally_cells(st, t, p, f"{state} average")))
        rows.sort(key=lambda r: -r[0])
        body.append(
            f'<section class="sec"><h2>By company</h2><p class="sub">Companies with at least {st["min_topic_company"]} complaints of this kind. '
            "Bigger companies draw more complaints, so compare the percentages. Sort by any column.</p>"
            + table(f"{label} · {state} · {ln['name']}", tally_heads(st, "Company"), [r for _, r in rows], sortable=True, tid="companies")
            + tick_note(f"Dashed tick: all complaints of this kind in {state}.") + "</section>")
        others = [t for t in ln["topic_pages"] if t != topic]
        if others:
            items = "".join(f'<li>{self.a(cur, self.p_topic(st, ln, t), esc(topic_label(ln["key"], t)))} '
                            f'<span class="n">{pc(ln["topics"][t].rate(prim))} of {num(ln["topics"][t].n)}</span></li>' for t in others)
            body.append(f'<section class="sec"><h2>Other {adj} insurance problems in {esc(state)}</h2><ul class="links">{items}</ul></section>')
        body.append(f'<section class="sec"><h2>File yours</h2>{self.file_block(cur, st, None, ln)}</section>')
        body.append(self.source_note(cur, st))
        title = f"{label}: {state} {adj} insurance complaints"
        desc = (f"{num(T.n)} {state} {adj} insurance complaints were about {about(ln['key'], topic)}. {pc(lp)} "
                f"{phrase}. See the record by company.")
        self.emit(cur, title, desc, "\n".join(body),
                  [(state, self.p_state(st)), (ln["name"], self.p_line(st, ln)), (label, cur)])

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
            + (f'<p class="sub">{esc(ln["note"])}</p>' if ln["note"] else "") + "</section>",
            f'<section class="sec"><h2>How the complaints ended</h2><div class="card">{metric_list(st, A)}</div></section>',
        ]
        rows = self.topic_rows(cur, st, ln, ln["topics"])
        if rows:
            body.append('<section class="sec"><h2>By problem and type of claim</h2>'
                        '<p class="sub">A complaint can fall in more than one group, so the rows overlap.</p>'
                        + table(f"{state} · {ln['name']} · all insurers", tally_heads(st, "Problem or claim type"), rows) + "</section>")
        rows = self.segment_rows(st, ln["segments"])
        if rows:
            body.append(f'<section class="sec"><h2>{esc(st["segment_title"])}</h2>'
                        + table(f"{state} · {ln['name']} · all insurers", tally_heads(st, st["segment_title"]), rows) + "</section>")
        rows = self.year_rows(st, ln["years"])
        if len(rows) > 1:
            body.append('<section class="sec"><h2>Year by year</h2>'
                        + table(f"{state} · {ln['name']} · by the year the complaint was closed", tally_heads(st, "Year closed"), rows) + "</section>")
        rows = [[td(self.a(cur, self.p_company(st, ln, co), esc(co["name"])), "name", co["name"])]
                + tally_cells(st, co["all"], P, f"{state} average") for co in ln["companies"]]
        heads, rates = tally_heads(st, "Company"), ln.get("rates")
        per_policy = ""
        if rates:       # the state also publishes policy counts for this line
            heads = heads + [(f"Confirmed per 100,000 policies, {rates['year']}", "num", "num")]
            for row, co in zip(rows, ln["companies"]):
                row.append(self.rate_td(rates, co))
            per_policy = (f" The last column is the number of complaints the state confirmed in {rates['year']} for every 100,000 policies "
                          f"the company had in force. A dash means the state lists no policy count for the company, or fewer than "
                          f"{num(rates['floor'])} policies.")
        body.append(
            f'<section class="sec"><h2>Every insurer with enough complaints to count</h2>'
            f'<p class="sub">{len(ln["companies"])} companies drew at least {st["min_company"]} complaints. Bigger companies draw more complaints, '
            f"so compare the percentages, not the counts. Sort by any column.{per_policy}</p>"
            + table(f"{state} · {ln['name']} · {window(st)}", heads, rows, sortable=True, tid="companies")
            + tick_note(f"Dashed tick: all {adj} insurers in {state}.")
            + ('<p class="more">' + self.a(cur, self.p_rank(st, ln), "See the highest and lowest shares side by side") + "</p>"
               if self.rank_group(st, ln) else "")
            + ('<p class="more">' + self.rates_link(cur, st, ln, "Compare insurers by complaints per policy") + "</p>" if rates else "")
            + self.download(cur, st, ln) + "</section>")
        body.append(f'<section class="sec"><h2>File yours</h2>{self.file_block(cur, st, None, ln)}</section>')
        body.append(self.source_note(cur, st, ln))
        title = f"{state} {adj} insurance complaints: how they ended"
        desc = (f"{num(A.n)} {state} {adj} insurance complaints, {month_year(st['from'])} to {month_year(st['to'])}. {pc(P)} "
                f"{st['primary_phrase']}. Every insurer and claim type.")
        if not self.preview:
            self.pages[cur + "insurers.csv"] = self.companies_csv(st, ln)
        self.emit(cur, title, desc, "\n".join(body), [(state, self.p_state(st)), (ln["name"], cur)], ld=[self.dataset_ld(st, ln, desc)])

    def rank_page(self, st, ln):
        group = self.rank_group(st, ln)
        if not group:
            return
        floor, cos = group
        cur = self.p_rank(st, ln)
        prim, A = st["primary"], ln["all"]
        state, adj = st["name"], ln["adj"]
        P = A.rate(prim)
        k = min(10, len(cos) // 2)
        heads = [("Rank", "num", "num")] + tally_heads(st, "Company")

        def rows(pairs):
            return [[td(str(i), "num", i, "Rank"), td(self.a(cur, self.p_company(st, ln, c), esc(c["name"])), "name", c["name"])]
                    + tally_cells(st, c["all"], P, f"{state} average") for i, c in pairs]

        first, last = cos[0], cos[-1]
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {esc(ln["name"])} · {window(st)}</p>'
            f'<h1>{esc(state)} {adj} insurers, ranked by how complaints ended</h1>'
            f'<p class="lead">{len(cos)} {adj} insurers drew at least {floor} complaints. At {esc(first["name"])}, '
            f'<b>{pc(first["all"].rate(prim))}</b> {st["primary_phrase"]}, the highest share. At {esc(last["name"])} it was '
            f'<b>{pc(last["all"].rate(prim))}</b>, the lowest. Across all {adj} insurers in the state it was {pc(P)}.</p>'
            '<p class="sub">A high share is not a grade. It can mean a company fixes claims once the state asks, or that more of the '
            "complaints against it had merit.</p></section>",
            '<section class="sec"><h2>Highest share</h2>'
            + table(f"{state} · {ln['name']} · {st['short'][prim]} · highest", heads, rows(enumerate(cos[:k], 1)))
            + tick_note(f"Dashed tick: all {adj} insurers in {state}.") + "</section>",
            '<section class="sec"><h2>Lowest share</h2>'
            + table(f"{state} · {ln['name']} · {st['short'][prim]} · lowest", heads, rows(enumerate(cos[-k:], len(cos) - k + 1)))
            + '<p class="more">' + self.a(cur, self.p_line(st, ln), "All %d companies and every claim type" % len(ln["companies"]))
            + "</p>"
            + ('<p class="more">' + self.rates_link(cur, st, ln, f"See {adj} insurers by complaints per policy") + "</p>"
               if ln.get("rates") else "")
            + self.download(cur, st, ln) + "</section>",
            f'<section class="sec"><h2>File yours</h2>{self.file_block(cur, st, None, ln)}</section>',
            self.source_note(cur, st),
        ]
        title = f"{state} {adj} insurers ranked by how complaints ended"
        desc = (f"{len(cos)} {state} {adj} insurers ranked by how complaints against them ended. Highest: {first['name']}, "
                f"{pc(first['all'].rate(prim))}. Lowest: {last['name']}, {pc(last['all'].rate(prim))}.")
        self.emit(cur, title, desc, "\n".join(body),
                  [(state, self.p_state(st)), (ln["name"], self.p_line(st, ln)), ("Rankings", cur)])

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
            name = self.a(cur, self.p_company(st, ln, co), esc(r["name"])) if co else esc(r["name"])
            index = td("&ndash;", "num", "", "State index") if r["index"] is None else td(f"{r['index']:.2f}", "num", r["index"], "State index")
            return [td(name, "name", r["name"]), td(num(r["policies"]), "num", r["policies"], "Policies"),
                    td(num(r["complaints"]), "num", r["complaints"], f"Confirmed complaints, {year}"),
                    td(f"<b>{rate_text(r['rate'])}</b>", "num", f"{r['rate']:.3f}", "Per 100,000 policies"), index,
                    bar_td(co["all"].m[prim], co["all"].n, share, P, f"{state} average") if co else td("&ndash;", "num", "", share)]

        def ranked(rows):
            return [[td(str(rank[id(r)]), "num", rank[id(r)], "Rank")] + cells(r) for r in rows]

        k = min(10, len(listed) // 2)
        tied = len({r["rate"] for r in listed[:k]}) < k
        columns = (f"Policies are those in force on December 31, {year}. State index is the {esc(st['regulator'])}'s own complaint index, "
                   f"where 1.00 is the average. {esc(share)} is the share of complaints closed {month_year(st['from'])} to "
                   f"{long_date(st['to'])} that {st['primary_phrase']}. A dash there means the company drew fewer than "
                   f"{st['min_company']} complaints in that time.")
        body = [
            f'<section class="head"><p class="kicker">{esc(state)} · {esc(ln["name"])} · confirmed complaints and policies, {year}</p>'
            f'<h1>{esc(state)} {adj} insurers by complaints per policy</h1>'
            f'<p class="lead">For {year}, the {esc(st["regulator"])} counts {num(rates["complaints"])} confirmed complaints against {adj} '
            f'insurers and {num(rates["policies"])} {adj} insurance policies in force at the end of the year. That is '
            f'<b>{rate_text(rates["rate"])}</b> confirmed complaints for every 100,000 policies.</p>'
            f'<p class="lead">{len(listed)} insurers had at least {num(floor)} policies. {self.rate_spread(rates)}</p>'
            '<p class="sub">A low rate is not a guarantee. It counts only the complaints the state confirmed, in one year, and it cannot '
            "tell you how a claim of yours will go. Confirmed complaints are rare, so a few more or fewer in a year can move an insurer "
            "a long way up or down these lists.</p></section>",
            '<section class="sec"><h2>Lowest rates</h2>'
            f'<p class="sub">The fewest confirmed complaints in {year} for every 100,000 policies, among insurers with at least {num(floor)} '
            f'policies.{" Where rates are equal, the insurer with more policies is listed first." if tied else ""}</p>'
            + table(f"{state} · {ln['name']} · {year} · lowest rates", [("Rank", "num", "num")] + heads, ranked(listed[:k]))
            + f'<p class="note">{columns}</p>' + tick_note(f"Dashed tick: all {adj} insurers in {state}.") + "</section>",
            '<section class="sec"><h2>Highest rates</h2>'
            f'<p class="sub">The most confirmed complaints in {year} for every 100,000 policies, among the same {len(listed)} insurers. '
            f"For all {adj} insurers the rate was {rate_text(rates['rate'])}.</p>"
            + table(f"{state} · {ln['name']} · {year} · highest rates", [("Rank", "num", "num")] + heads, ranked(listed[:-k - 1:-1]))
            + tick_note(f"Dashed tick: all {adj} insurers in {state}.") + "</section>",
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
                  [(state, self.p_state(st)), (ln["name"], self.p_line(st, ln)), ("Complaints per policy", cur)])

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
            rows = [[td(self.a(cur, self.p_company(st, ln, co), esc(co["name"])), "name", co["name"])]
                    + tally_cells(st, co["all"], A.rate(prim), f"{state} average") for co in ln["companies"][:8]]
            body.append(
                f'<section class="sec"><h2>{esc(ln["name"])}</h2>'
                f'<p class="lead">{num(A.n)} complaints. <b>{pc(A.rate(prim))}</b> {st["primary_phrase"]}. {esc(extra_facts(st, A))}</p>'
                f'<div class="card" style="margin:16px 0">{metric_list(st, A)}</div>'
                + table(f"{state} · {ln['name']} · the eight companies with the most complaints", tally_heads(st, "Company"), rows)
                + '<p class="more">' + self.a(cur, self.p_line(st, ln), "All %d companies and every claim type" % len(ln["companies"]))
                + (" · " + self.rates_link(cur, st, ln, "Insurers by complaints per policy") if ln.get("rates") else "") + "</p></section>")
        lines = list(st["lines"].values())
        qa = [(f"Does filing a complaint with the {st['regulator']} work?",
               f"It depends on the type of insurance and on the problem. Share of complaints that {st['primary_phrase']}, among "
               f"complaints closed {month_year(st['from'])} to {month_year(st['to'])}: "
               + "; ".join(f"{ln['adj']} {pc(ln['all'].rate(prim))} of {num(ln['all'].n)}" for ln in lines)
               + ". A complaint that ended with payment does not prove the complaint caused the payment.")]
        waits = [(ln["adj"], ln["all"].median_days()) for ln in lines]
        waits = [(adj, d) for adj, d in waits if d is not None]
        if waits:
            qa.append((f"How long does a {state} insurance complaint take?",
                       "Half of the complaints were closed within this many days of being filed: "
                       + "; ".join(f"{adj} {int(d + 0.5)} days" for adj, d in waits) + ". The other half took longer."))
        body.append('<section class="sec"><h2>Common questions</h2><div class="prose">'
                    + "".join(f'<h3 class="q">{esc(q)}</h3><p>{esc(a)}</p>' for q, a in qa) + "</div></section>")
        faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}
        body.append(f'<section class="sec"><h2>File a complaint in {esc(state)}</h2>{self.file_block(cur, st)}</section>')
        body.append(self.source_note(cur, st))
        title = f"{state} insurance complaints: how they ended"
        desc = f"What happened to {num(total)} insurance complaints closed by the {st['regulator']}, by company and type of claim."
        self.emit(cur, title, desc, "\n".join(body), [(state, cur)], ld=[faq])

    def lookup_data(self):
        out = {"preview": self.preview, "states": []}
        for st in self.states:
            s = {"name": st["name"], "slug": st["slug"], "from": month_year(st["from"]), "to": long_date(st["to"]),
                 "phrase": st["primary_phrase"], "metrics": [[k, v] for k, v in st["metrics"].items()], "lines": []}
            for ln in st["lines"].values():
                cos = []
                for co in ln["companies"]:
                    m = co["all"].money()
                    cos.append([co["name"], co["slug"], co["all"].n, {k: co["all"].m[k] for k in st["metrics"]},
                                round(m["median"]) if m and m["count"] >= 5 else None])
                s["lines"].append({"name": ln["name"], "slug": ln["slug"], "adj": ln["adj"],
                                   "avg": {k: round(ln["all"].rate(k), 2) for k in st["metrics"]}, "companies": cos})
            out["states"].append(s)
        return json.dumps(out, separators=(",", ":")).replace("</", "<\\/")

    def home_page(self):
        cur = ""
        st0 = self.states[0]
        ln0 = next(iter(st0["lines"].values()))
        A, prim = ln0["all"], st0["primary"]
        body = [
            '<section class="hero"><p class="eyebrow">State complaint records · '
            + " + ".join(esc(st["name"]) for st in self.states) + "</p>"
            "<h1>Does complaining to the state get your claim paid?</h1>"
            f'<div class="answer"><div class="fig">{int(A.rate(prim) + 0.5)}<small>%</small></div>'
            f'<div class="stamp">Settled or more money<span>{st0["code"].upper()} · {ln0["adj"]} · {num(A.n)} complaints</span></div></div>'
            f'<p class="lead">The {esc(st0["regulator"])} closed {num(A.n)} {ln0["adj"]} insurance complaints against insurers between '
            f'{month_year(st0["from"])} and {long_date(st0["to"])}. {pc(A.rate(prim))} {st0["primary_phrase"]}. That comes from the state\'s own '
            "records. See how complaints against your insurer ended, then file yours. Filing costs nothing.</p>"
            '<div class="cta"><a class="btn solid" href="#lookup">Look up your insurer</a>'
            + (f'<a class="btn" href="{self.rel(cur, "file-a-complaint/")}">File a complaint</a>' if not self.preview
               else '<a class="btn" href="#file">File a complaint</a>') + "</div></section>",
            '<section class="sec" id="lookup"><h2>Look up your insurer</h2>'
            '<p class="sub">Pick the state that regulates your claim, the type of insurance, then the company named on your policy or on the '
            "adjuster's letter. In Texas that is often a county mutual company whose name differs from the brand on your card.</p>"
            '<div class="controls"><div><label for="f-state">State</label><select id="f-state"></select></div>'
            '<div><label for="f-line">Type of insurance</label><select id="f-line"></select></div>'
            '<div><label for="f-insurer">Insurance company</label><select id="f-insurer"></select></div></div>'
            '<div class="card" id="result" aria-live="polite"><p class="kicker" id="r-kicker"></p><h3 id="r-name"></h3>'
            '<p class="lead" id="r-lead"></p><div class="meters" id="r-meters"></div><p class="note" id="r-note"></p>'
            '<p class="more" id="r-more"></p></div>'
            f'<script id="lookup-data" type="application/json">{self.lookup_data()}</script></section>',
        ]
        tiles = []
        for st in self.states:
            for ln in st["lines"].values():
                t = ln["all"]
                inner = (f'<div class="t">{esc(st["name"])} · {esc(ln["name"])}</div><div class="v">{pc(t.rate(st["primary"]))}</div>'
                         f'<div class="l">{esc(st["metrics"][st["primary"]].lower())}, out of {num(t.n)} complaints</div>')
                tiles.append(f'<a class="tile" href="{self.rel(cur, self.p_line(st, ln))}">{inner}</a>' if not self.preview
                             else f'<div class="tile">{inner}</div>')
        body.append('<section class="sec"><h2>The ledgers</h2><p class="sub">Each ledger covers every insurer with enough complaints to count, '
                    'broken out by problem and type of claim.</p><div class="tiles">' + "".join(tiles) + "</div></section>")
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
                tl.append(f'<div class="tile"><div class="t">{esc(ln["name"])} · total recovered</div><div class="v">{usd(m["total"])}</div>'
                          f'<div class="l">Largest single recovery: {usd(m["max"])}.</div></div>')
            first = next(iter(st["lines"].values()))
            fm = first["all"].money()
            body.append(f'<section class="sec"><h2>{esc(st["name"])} records the dollars</h2>'
                        f'<p class="sub">Of {num(first["all"].n)} {first["adj"]} complaints closed since {month_year(st["from"])}, {num(fm["count"])} ended with '
                        f'money recovered for the person who complained. That is {pc(first["all"].rate("money"))}.</p><div class="tiles">' + "".join(tl) + "</div></section>")
        if self.preview:
            body.append('<section class="sec" id="file"><h2>File yours</h2>' + STEPS + BUILDER + "</section>")
        else:
            body.append('<section class="sec"><h2>File yours</h2><p class="sub">Filing with your state insurance department costs nothing. '
                        "The department forwards your complaint to the company and reviews its response.</p>"
                        f'<div class="cta"><a class="btn solid" href="{self.rel(cur, "file-a-complaint/")}">Write my complaint summary</a></div></section>')
        body.append('<section class="sec"><h2>How to read these numbers</h2><div class="prose"><ul>'
                    "<li>The outcomes are each state's own labels on its own records.</li>"
                    "<li>A complaint that ended with payment does not prove the complaint caused the payment. Past outcomes do not predict yours.</li>"
                    "<li>Bigger companies draw more complaints. Compare percentages, not counts.</li></ul>"
                    f'<p>{self.a(cur, "method/", "Definitions, sources and limits")}</p></div></section>')
        title = f"{SITE_NAME}: does complaining to the state get your insurance claim paid?"
        desc = ("See how insurance complaints filed with state regulators ended, company by company: claim settled, more money, "
                "or money recovered. Built on public state records.")
        self.emit(cur, title, desc, "\n".join(body))

    def file_page(self):
        cur = "file-a-complaint/"
        where = "".join(f'<li><b>{esc(st["name"])}:</b> <a href="{st["file_url"]}">{esc(st["file_label"])}</a>.{esc(st["file_extra"])}</li>'
                        for st in self.states)
        where += ('<li><b>Any other state:</b> find your insurance department on '
                  '<a href="https://content.naic.org/consumer/how-to-file-complaint">the NAIC\'s complaint page</a>.</li>')
        body = [
            '<section class="head"><p class="kicker">Free · works for any state</p><h1>File a complaint about an insurance company</h1>'
            '<p class="lead">Every state has an insurance department that takes complaints about claims. Filing costs nothing. '
            "The department forwards your complaint to the company and reviews its response.</p></section>",
            '<section class="sec"><h2>Three steps</h2>' + STEPS + "</section>",
            '<section class="sec"><h2>Write your summary</h2><p class="sub">Answer what you can. The summary updates as you type, and you can edit it after you paste it.</p>'
            + BUILDER + "</section>",
            f'<section class="sec"><h2>Where to file</h2><div class="prose"><ul>{where}</ul></div></section>',
        ]
        self.emit(cur, "File a complaint about an insurance company",
                  "A free builder that turns your claim details into a short complaint summary for your state insurance department, plus where to file.",
                  "\n".join(body), [("File a complaint", cur)])

    def method_page(self):
        cur = "method/"
        parts = ['<section class="head"><p class="kicker">Definitions, sources and limits</p><h1>How to read these numbers</h1>'
                 '<p class="lead">Every figure on this site is counted from records that state insurance departments publish themselves. '
                 "Nothing is estimated or modeled.</p></section>",
                 '<section class="sec"><h2>What the numbers can and cannot tell you</h2><div class="prose"><ul>'
                 "<li>A complaint that ended with payment does not prove the complaint caused the payment. Some of those claims would have been paid anyway.</li>"
                 "<li>Past outcomes do not predict the outcome of your complaint.</li>"
                 "<li>Bigger companies draw more complaints. Compare percentages, not counts."
                 + "".join(f" For {esc(st['name'])} {' and '.join(ln['adj'] for ln in rated)} insurers, the pages also set confirmed "
                           "complaints against the number of policies." for st, rated in self.rated()) + "</li>"
                 "<li>A company name here is the legal company the state lists. One brand can sell policies through several companies.</li>"
                 f"<li>Percentages are shown only for groups of at least {CELL_MIN} complaints.</li></ul></div></section>"]
        for st in self.states:
            defs = "".join(f"<li><b>{esc(k)}.</b> {esc(v)}</li>" for k, v in st["definitions"])
            lines = ", ".join(ln["name"].lower() for ln in st["lines"].values())
            parts.append(
                f'<section class="sec"><h2>{esc(st["name"])}</h2><div class="prose">'
                f'<p>Source: <a href="{st["source_url"]}">{esc(st["source_title"])}</a>.</p>'
                f'<p>Covered here: {esc(lines)}. The pages count complaints against insurers that were closed between {long_date(st["from"])} and '
                f'{long_date(st["to"])}, a rolling four-year window. Companies with fewer than {st["min_company"]} complaints in a line are left out.'
                + (f' {esc(st["method_note"])}' if st.get("method_note") else "") + "</p>"
                f"<ul>{defs}</ul>{self.rates_method(cur, st)}</div></section>")
        parts.append('<section class="sec"><h2>Updates and corrections</h2><div class="prose">'
                     "<p>The pages are rebuilt from the state files every week. If a figure here ever differs from a state's own file, the state's file is right. "
                     f"To report an error, write to {MAIL}.</p>"
                     "</div></section>")
        self.emit(cur, "How to read these numbers", "Definitions, sources, time window and limits for every figure on ComplaintOdds.",
                  "\n".join(parts), [("How to read this", cur)])

    def findings_page(self):
        """The strongest plain facts in the records, written so a reporter can lift and check them."""
        cur = "findings/"
        parts = ['<section class="head"><p class="kicker">For reporters and researchers</p><h1>What the records show</h1>'
                 '<p class="lead">Every figure below is counted from a state insurance department\'s own complaint file and is recounted '
                 "every week. Use any of them, with a link to the page it comes from.</p>"
                 f'<p class="sub">Questions, corrections and interview requests: {MAIL}</p></section>']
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
                                 f"{pc(lo['all'].rate(prim))} at {esc(lo['name'])} to {pc(hi['all'].rate(prim))} at {esc(hi['name'].rstrip('.'))}. "
                                 + self.a(cur, self.p_rank(st, ln), "See the ranking") + ".")
                tops = sorted(ln["topic_pages"], key=lambda t: ln["topics"][t].rate(prim))
                if len(tops) >= 2:
                    lo_t, hi_t = tops[0], tops[-1]
                    items.append("What the complaint was about mattered: "
                                 + self.a(cur, self.p_topic(st, ln, hi_t), esc(topic_label(ln["key"], hi_t).lower()))
                                 + f" {pc(ln['topics'][hi_t].rate(prim))} of {num(ln['topics'][hi_t].n)}, "
                                 + self.a(cur, self.p_topic(st, ln, lo_t), esc(topic_label(ln["key"], lo_t).lower()))
                                 + f" {pc(ln['topics'][lo_t].rate(prim))} of {num(ln['topics'][lo_t].n)}.")
                segs = sorted(ln["segments"].items(), key=lambda kv: -kv[1].n)[:2]
                if len(segs) == 2:
                    items.append("; ".join(f"{esc(name)}: {pc(t.rate(prim))} of {num(t.n)}" for name, t in segs) + ".")
                m = A.money() if prim == "money" else None
                if m:
                    items.append(f"The {num(m['count'])} recoveries added up to {usd(m['total'])}. Half were at least {usd(m['median'])}, "
                                 f"and the largest was {usd(m['max'])}.")
                dec = A.m["decided"]
                if dec >= CELL_MIN:
                    items.append("Where the state recorded the company's position as upheld or overturned, it was overturned in "
                                 f"<b>{pc(pct(A.m['overturned'], dec))}</b> of {num(dec)} complaints.")
                rates = ln.get("rates")
                if rates:
                    items.append(f"For {rates['year']}, the state counts {num(rates['complaints'])} confirmed complaints against {adj} insurers, "
                                 f"or <b>{rate_text(rates['rate'])}</b> for every 100,000 policies in force. {len(rates['rows'])} insurers had "
                                 f"at least {num(rates['floor'])} policies. {self.rate_spread(rates)} "
                                 + self.rates_link(cur, st, ln, "See complaints per policy") + ".")
                parts.append(f'<section class="sec"><h2>{esc(st["name"])} · {esc(ln["name"])}</h2><div class="prose"><ul>'
                             + "".join(f"<li>{i}</li>" for i in items) + "</ul><p>"
                             + self.a(cur, self.p_line(st, ln), "The full ledger") + " · "
                             + self.a(cur, self.p_line(st, ln) + "insurers.csv", "Company table (CSV)") + "</p></div></section>")
        parts.append('<section class="sec"><h2>How to read and cite these</h2><div class="prose">'
                     "<p>The outcomes are each state's own labels. A complaint that ended with payment does not prove the complaint caused "
                     f'the payment. {self.a(cur, "method/", "Definitions, sources and limits")}.</p></div></section>')
        self.emit(cur, "What the records show", "The strongest plain facts in state insurance complaint records: how complaints ended, "
                  "by state, type of insurance, insurer and problem.", "\n".join(parts), [("Findings", cur)])

    def about_page(self):
        cur = "about/"
        body = ('<section class="head"><p class="kicker">About</p><h1>Why this exists</h1>'
                '<p class="lead">It is easy to find out how many complaints an insurer gets. It is hard to find out what happened next. '
                "State insurance departments publish that too, in files few people open. This site reads those files and shows the endings.</p></section>"
                '<section class="sec"><h2>What it is</h2><div class="prose">'
                f"<p>{SITE_NAME} is an independent project. It is not a law firm, an insurer or a government agency, and it takes no money from insurers.</p>"
                "<p>The pages are built by a program that counts the state records and writes the same sentences for every company, so no company gets special treatment.</p>"
                f'<p>{self.a(cur, "method/", "How to read these numbers")}</p></div></section>'
                f'<section class="sec"><h2>Contact</h2><div class="prose"><p>Corrections, questions and press: {MAIL}</p></div></section>')
        self.emit(cur, "About", "ComplaintOdds shows how insurance complaints filed with state regulators ended, using the states' own records.",
                  body, [("About", cur)])

    def privacy_page(self):
        cur = "privacy/"
        body = ('<section class="head"><p class="kicker">Privacy</p><h1>What this site does with your information</h1>'
                '<p class="lead">Nothing. The site sets no cookies and runs no tracking scripts.</p></section>'
                '<section class="sec"><h2>The summary builder</h2><div class="prose">'
                "<p>The complaint summary builder runs entirely in your browser. What you type is not sent to this site or to anyone else. "
                "It leaves your device only when you copy it and paste it somewhere yourself.</p>"
                "<p>The pages load their typefaces from Google Fonts, which means your browser requests the font files from Google.</p></div></section>")
        self.emit(cur, "Privacy", "ComplaintOdds sets no cookies and runs no tracking. The complaint summary builder runs in your browser.",
                  body, [("Privacy", cur)])

    def not_found(self):
        body = ('<section class="head"><p class="kicker">404</p><h1>That page is not here</h1>'
                f'<p class="lead">It may have moved when the records were rebuilt. {self.a("", "", "Start from the home page")}.</p></section>')
        self.emit("", "Page not found", "Page not found.", body, listed=False, file_name="404.html", base=BASE_PATH)

    # ---------- everything ----------
    def build(self):
        self.home_page()
        if self.preview:
            return self.pages
        for st in self.states:
            self.state_page(st)
            for ln in st["lines"].values():
                self.line_page(st, ln)
                self.rank_page(st, ln)
                self.rates_page(st, ln)
                for i, co in enumerate(ln["companies"]):
                    self.company_page(st, ln, co, i)
                for t in ln["topic_pages"]:
                    self.topic_page(st, ln, t)
        self.file_page()
        self.method_page()
        self.findings_page()
        self.about_page()
        self.privacy_page()
        self.not_found()
        urls = "".join(f"<url><loc>{SITE_URL}/{p}</loc><lastmod>{self.built.isoformat()}</lastmod></url>" for p in self.paths)
        self.pages["sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                     + urls + "</urlset>\n")
        self.pages["robots.txt"] = f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n"
        return self.pages
