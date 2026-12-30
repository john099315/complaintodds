# ComplaintOdds

Live site: https://complaintodds.com


Shows how insurance complaints filed with state regulators ended, company by company, using the
states' own public records. The whole site is static HTML that a program rebuilds every week.

## How it runs

- `python build.py` downloads the Texas and Connecticut complaint files and the Texas policy counts, counts them, and writes the site to `dist/`.
- `python build.py --offline` rebuilds from the files already in `data/`.
- `python -m unittest discover -s tests` runs the tests. `python tests/check_links.py dist` checks every internal link.
- `.github/workflows/refresh.yml` does all of that every Monday and publishes `dist/` to GitHub Pages.

The build refuses to publish if a state file is too small, too old, or produces impossible counts,
so a bad download never replaces good pages.

## Where things are

- `odds/config.py` — labels, thresholds, and the mapping from each state's vocabulary to the site's. Each state also has:
  - `brands`: the name a company's policies are sold under, where it differs from the legal name the state lists, with
    the page on the insurer's own website that says so. Add one only after reading that page. Leave out county mutuals
    and other carriers that write policies for several unrelated programs.
  - `process`: what the state's insurance department says happens to a complaint, in our own words, with a link to each
    department page it was read from. Reread those pages before changing it.
- `odds/texas.py`, `odds/connecticut.py` — one parser per state. A new state is a new parser plus a config entry.
- `odds/texas_policies.py` — the Texas file of policy counts by company, matched to the complaint records to give
  confirmed complaints per 100,000 policies for auto and home insurers.
- `odds/tips.py` — for each problem page, the few general points on what to put in a complaint about it.
- `odds/es.py` — the complaint writer's words in Spanish: the form, the steps, each problem's name and the points to
  have ready. The summary's Spanish sentences are in `assets/writer.js`.
- `odds/render.py` — every page template. Besides the ledgers, each state gets three question pages:
  `does-a-complaint-work/`, `how-long-does-a-complaint-take/` and `what-happens-after-you-file/`.
- `assets/` — the stylesheet and five scripts. `app.js` is on every page: the list of a page's parts, the state
  menu, tooltips, sortable tables and the phone tables. Each of the others is loaded only by the page that needs it:
  `search.js` (the home page's insurer search), `like.js` ("complaints like yours" on an insurer's page),
  `writer.js` (the complaint writer) and `deadline.js` (the claim deadline check). Each keeps its logic in one named
  object (`InsurerSearch`, `ComplaintsLike`, `ComplaintWriter`, `ClaimDeadlines`) so the tests can run it in Node.
- `odds/config.py` also holds `WHO_RUNS`, the one sentence on the About page that names a person, and the licence
  under which the site's tables may be reused (`LICENSE_NAME`, `LICENSE_URL`). The records behind the tables belong
  to the states.

## One insurer, several companies

`/texas/state-farm/` and the pages like it add up the companies of one well-known insurer in one state: all its
complaints by type of insurance, each company with a link to its own page, the problems named most often, the years,
and for Texas auto and home insurers the confirmed complaints set against the policies of the companies the state's
policy file lists.

- `FAMILIES` in `odds/config.py` names each insurer, its member companies and the page on the insurer's own website
  where every member was read by name. Add a company only after reading its name there. A company that shares a word
  with the insurer is not a member: Utica First is not part of Utica Mutual.
- A state gets the page when at least two of the insurer's companies have a page there. The totals also take in
  members too small for a page of their own, and the page names them.
- `odds/shape.py` (`families`) adds the companies' tallies. A complaint that names two companies of one insurer is
  counted for each, as on their own pages. That is under one complaint in three hundred for the largest insurers.
- Each member's own page carries one sentence that leads to the insurer's page, and the state page, the home page,
  the method page and `/llms.txt` list them.

## A year against the year before

Each state has a page for its newest year and one for the year before it, for example `/texas/2026/` and
`/texas/2025/`. A page sets the year against the one before: how many complaints the state closed, how they
ended, how long they took, what they were about and which insurers' counts moved most.

- A complaint belongs to the year the state closed it.
- A year that is still running is counted through the month and day of the newest record, and every earlier
  year over the same days, so a part of a year is never set against a whole one. Once the records reach
  December 31, or the next year has begun, the year is counted whole.
- A year gets a page once it reaches October. Before that the newest page is the year before.
- A year is shown only when the year before it lies wholly inside the four-year window.
- The same counts feed the table of waiting times by year on each state's "how long does a complaint take"
  page, and the sentence there about the newest year.

The rules are in `reviews()` in `odds/shape.py`, and the page is `review_page()` in `odds/render.py`.
The pages state what the records show and say plainly that the records do not give reasons.

## Plain words, files to download and a guide to print

- `/words/` puts insurance and complaint-record words into everyday language. Each state's outcome labels come
  from the `plain` list in its config, the same list that feeds the "What these words mean" key under the bars
  on insurer, problem and type-of-insurance pages. The exact definitions stay on `/method/`.
- `/data/` offers every count in three files of one shape (`insurers.csv`, `problems.csv`, `years.csv`): one row
  for each group of complaints and each way they ended. The page says what each column holds and how to cite.
  A share is left empty for a group of fewer than 20 complaints, as on the pages.
- `/texas/complaint-guide/` and `/connecticut/complaint-guide/` are short guides to filing, meant to be printed
  and handed out. They print on one sheet, front and back. Any page prints without its menus and buttons
  (the `@media print` rules at the end of `assets/site.css`).
- Where a reader meets an insider term, the page says it plainly first: "the state found the company in the
  wrong" for a confirmed complaint, "active policies" for policies in force, "the first page of your policy" for
  the declarations page.

## Questions people type

Each state has pages that answer one question from its records. Besides the three every state has (does a complaint
work, how long it takes, what happens after you file) and the one about another driver's insurer:

- `/texas/most-complaints/`: which insurers draw the most complaints. An insurer that sells through several companies
  is counted once, as those companies together (`insurers_by_count()`), then each type of insurance is listed company
  by company. The page says in its opening that a count shows size as much as service.
- `/texas/most-common-complaints/`: the problems named most often in each type of insurance, and how they ended.

A state gets these two only when it has at least three insurers and three problems to list. The type-of-insurance
pages carry "by company: who gets the most" in their titles and name the three companies with the most complaints.

## Two insurers side by side

`/texas/compare/state-farm-vs-allstate/` and its like set two insurers' complaints side by side for each type of
insurance both sell, with all insurers in a third column. Pairs are made only among insurers that have a page
adding up their companies, and only from the four with the most complaints in a type of insurance (at least
100 each), so the pages stay few and every figure on them rests on a real count. The larger insurer comes first,
and a pair has one page. The pages say that they do not say which insurer is better. See `compare_pairs()`.

## The guide in Spanish

`/texas/queja-de-seguros/` and `/connecticut/queja-de-seguros/` are each state's guide to filing a complaint, in
Spanish. The words are this site's own and sit in `odds/config.py` under each state's `"es"` key, beside the
English ones. They are not a translation of the department's pages. The figures come from the same records as the
English guide, and a test checks that the two pages give the same numbers. See `guia_page()`.

- The page is marked `lang="es"`. Its menus lead to English pages and are marked `lang="en"`, and the page says
  that the rest of the site is in English.
- The English guide and the Spanish guide name each other in the head with `hreflang`, English as the default.
- What the page says about the Texas complaint system (its Spanish menu, the account it asks for, the response or
  status within 90 days) was read on the system's sign-in page in a browser on December 28, 2026. The English
  pages cite the same sign-in page for the same facts. The department's Spanish pages were read the same day.
  Connecticut's department had no Spanish page that day; its pages have a language button that lists Spanish.
- Reread those pages before changing a sentence, and change the English and the Spanish together.

## Page titles and what search engines read

- A company page's title says "complaints" straight after the name, then the key figure, the state and the line:
  `Progressive County Mutual complaints: 44% settled or more money, Texas auto`. A company whose policies are sold
  under a better-known name leads with that name: `GEICO complaints (Government Employees): ...`. These titles may run
  to `COMPANY_TITLE_MAX` characters. Every other title aims for `TITLE_MAX`.
- The typefaces are files of the site, in `assets/fonts/`, with their licences beside them. Public Sans, Newsreader
  and Barlow Condensed were cut down to Latin letters from the files in github.com/google/fonts. The IBM Plex Mono
  file is IBM's own, unchanged. No page asks another site for a font.
- The sitemap dates each page by the day its content last changed. The build reads `/page-dates.json` from the live
  site, compares a fingerprint of what sits inside `<main>` on each page, and keeps the old date where nothing
  changed. It writes `changed-urls.txt`, and the workflow tells search engines about those pages only.
- The home page carries the site's name and the project behind it in the form search engines read. Every listed page
  lets a search engine show its picture at full size.

## Every state

Every state and the District of Columbia has a page, whether or not it publishes complaint records. The facts are in
`odds/directory.py`, and the top of that file says where each one came from.

- **Texas and Connecticut** publish a record of every complaint. Their pages are counted from those records by the
  rest of the program.
- **The other 49** get a page from `directory_page` in `odds/render.py`: where to file, the department's phone lines,
  the department's own yearly numbers (`TOTALS`), and the complaint reports it publishes (`PUBLISHES`). Every figure
  there was read at its source, and the page links to that source. Where a department's site refuses automated
  readers, the entry is marked `quoted` and the page says the figure was read in search results that quote it.
- `/states/` lists all 51 in one table. Each department counts in its own way (complaints received or closed, a
  calendar or a fiscal year, money from complaints alone or from all its work), so the page says the numbers cannot
  be compared state to state, and nothing ranks one state against another.
- The state menu at the top of every page and the list in the summary builder both come from the same directory, so
  a state added or renamed there shows up everywhere.
- To update a state: reread the department's page, change its entry, and keep the words beside each number saying
  exactly what the department counted. `tests/test_build.py` (`EveryStateTests`) checks every entry and every page.
- A state that starts to publish a record of every complaint moves out of this list and gets a parser of its own,
  like `odds/texas.py`.

## The look

One set of rules in `assets/site.css`, used by every page.

- **Paper and ink.** A pale ledger-paper page, white sheets, hairline rules. No shadows, and no gradients except the
  faint ledger lines behind the figure on the home page.
- **Type.** Titles in Newsreader, in sentence case. Text, labels and figures in Public Sans, with even-width
  numerals in tables. Barlow Condensed is kept for the name and the one stamp. IBM Plex Mono only for the complaint
  summary and for field names.
- **Colour.** One accent, the blue of the stamp, for links, meters and the main button. The dark set follows the
  reader's own setting.
- **The way around.** The same top on every page: the name, four links and the state menu. Breadcrumbs under it.
  A long page gets a folded "On this page" list from the page script. The foot has every section of the site in
  three lists, then the small print.
- **On paper.** The print rules drop the menus and buttons. Each guide must still print on two pages: check with a
  browser's print preview after changing type sizes.

## Complaints against another driver's insurer

`/texas/complaint-against-other-drivers-insurance/` counts the Texas auto complaints filed by third parties: how they
ended, problem by problem beside policyholders' complaints, year by year and insurer by insurer.

- A state gets the page when its entry in `odds/config.py` has a `third_party` block and its records say who filed.
- The sentences about what the department can do, and about a claimant's other options, are summaries of the
  department pages named in that block. Reread a page before changing a sentence that cites it.
- The sentence about the gap between the two groups is printed only when the records support it: the five problems
  third parties name most often must each show a gap no more than half as wide as the overall one.

## The Texas claim deadline check

`/texas/claim-deadline-check/` counts the days Texas law gives an insurer on a claim on the reader's own policy.

- `odds/deadlines.py` holds every number, the section of the statute it was read in, and the date arithmetic.
  Reread the statute before changing a number. The page's sentences and its script both take their numbers from
  `RULES` in that file.
- `assets/deadline.js` does the same arithmetic in the reader's browser. Nothing a reader enters is sent anywhere.
- `tests/test_deadlines.py` checks worked examples counted by hand. Where Node is installed it also runs the script
  on those examples and on random claims, and the script must give what the Python rules give. Without Node those
  tests are skipped.
- The page carries a fixed notice (`DEADLINE_NOTICE` in `odds/render.py`) at the top of the tool and beside the
  result. Keep its words as they are.
- A state gets the page when its entry in `odds/config.py` has a `deadlines` block, which also lists every page
  the tool was read from. Only Texas has one.

## An insurer's page: figures, actions, complaints like yours

Under the opening sentence an insurer's page has two buttons (the complaint writer, with the company filled in, and
the claim deadline check on Texas auto and home pages only), then up to four cards: what the leading share is made
of, how long complaints took, complaints per policy or the share the state confirmed, and the rank.

- For Texas the first card gives "more money paid or due" beside "claim settled", and a line says that Claim Settled
  is the state's label and its file does not say what the label covers. That was checked against the column
  descriptions of the state's file on December 30, 2026: "How resolved" is described only as a brief description of
  how the complaint was resolved.
- "Complaints like yours" asks what happened and who filed (Texas) or which coverage (Connecticut). The page carries
  whole-number counts for the company and for the whole line, by problem, by group, and by the two together
  (`Site.like_data`). `like.js` works out the shares. Fewer than 20 matching complaints: no percentage, and the same
  problem from everyone who filed is shown instead where that has enough.
- The two-way counts come from `odds/shape.py`, which now keeps who-filed-by-problem for each company as well as
  for each line.
- The answers go on to the complaint writer after the `#` of its address (`#c=...&s=...&p=...&r=...`). A browser does
  not send that part of an address to any server, so which insurer someone is writing about is recorded nowhere.

A second outside review (December 30, 2026) asked that the picker be the first thing a reader meets. So, for an
insurer with at least 20 complaints, the card with the two questions now sits right under the name. Above the
questions it says how far the share moves with the problem (delay, denial, low offer) and with who filed, where each
has at least two groups big enough for a percentage. The buttons and the cards follow, then the sentence with the
overall share. A share that rests on fewer than `SMALL_SAMPLE` complaints (50) is marked small sample, in the picker,
in the search result and in every table, with how far one complaint moves it.

A third review (December 30, 2026) asked that the chosen result be the dominant number. So the picker now shows one
large figure: this company's share for the complaints that match the answers (`ComplaintsLike.view` in `like.js`
holds the wording, and `Site.like_block` builds the same shape for the page as it arrives). Under it, as context:
every insurer for the same kind of complaint, and, once something is chosen, the company's share of all its
complaints. When too few complaints match both answers, the large figure is the company's share for the problem
alone and a line says so. When that is too few as well, there is no large figure. The cards below the buttons are
headed "All N complaints against this company" and their numbers are set at less than half the size of the large
figure; a test keeps that ratio. On an insurer's page the table of problems lists the largest first and a phone
shows the first five, with "Show all" (`data-cap` on the table, read by `app.js`).

On a phone the words "small sample" used to run off the edge of a table row. They now sit on a line of their own
under the count. `crawl360`-style checks should look for text wider than its box, not only for a page that scrolls
sideways: that is how this one was missed.

## The insurer search

The home page has one search box in place of three menus. `search.js` matches what is typed against every insurer
with a page: its legal name, the name it is sold under, the state's other spellings, the insurers that sell through
several companies, and the states by name.

- A slip of the keyboard is forgiven (one in a word of four letters or more, two from nine letters), and so is a
  missing or extra space. Short forms people type are listed in `ALIASES` at the top of the script. Add one only
  after checking, with the real records, that it finds something.
- The result gives the insurer's figures, its share for three common problems (delay, denial, low offer) and two
  buttons. Nothing found: the reason (the complaint floor, another state, a different legal name), each state's
  figures for all insurers, the complaint writer and the state menu.
- Where two states' figures stand side by side the page says they cannot be compared (`APART` in `odds/render.py`),
  and the method page says why.

The search box is in the first screen of the home page, in place of a button that led to it, and the page gives its
headline figure once. In the list of matches an insurer with all its companies together is told apart from one
company, and a line says the exact company name is on the policy or the adjuster's letter. Each state's tiles on
the home page stand in their own group, under a heading that says what that state's figure measures.

Choosing an insurer that sells through several companies no longer leaves the page. The result names the insurer and
the state, says the state files each complaint under the company that wrote the policy, and lists that insurer's
companies in the state (`InsurerSearch.members`), each with its type of insurance, its count and its leading share.
Choosing one shows that company's figures. A button opens the page that adds them all up. When some of the companies
have too few complaints for a page of their own, a line says how many.

## The complaint writer and the deadline check

- `writer.js`: the date the claim was reported is always in the summary; dollar amounts are written one way and the
  gap between the offer and the documented amount is worked out; the summary is in a box that can be edited; it can
  be copied or printed alone; a list says what to have ready, from `odds/tips.py`.
- A draft is kept in the browser only while "Keep this draft on this device" is ticked. It is off to begin with.
- On a wide screen the summary stays beside the answers. A line names what is still blank, before and after copying.
  The two dollar boxes appear only when "The offer is too low" is ticked, and a state's deadline link shows only
  while that state is the one chosen.
- `deadline.js` now opens with one sentence saying where the reader's dates stand, worded with the same care as the
  steps ("may have been late", never "was late"), and offers a calendar file for dates still to come.
- These two pages are built with `quiet=True`: no visit counter and no advertising code. They are the pages where
  people type about their own claim. So nothing done inside them can be counted, by design.

### The complaint writer in Spanish

`presentar-una-queja/` is the same form and the same script in Spanish (`Site.queja_page`). Its words are in
`odds/es.py`: the form (`FORMULARIO`, which must keep every id of `BUILDER`; a test compares them), the three steps,
each problem's name (`TEMAS`) and the points to have ready for the four problems the form asks about (`CONSEJOS`).
The summary's own sentences are in `writer.js`, in `WORDS`, beside the English ones, and what the page says while it
works is in `SAYS`. A test checks that every message exists in both languages.

- The summary comes out in Spanish, or in English if the reader chooses "Inglés". Only the fixed sentences change.
  What the person typed is never translated, and the page says so.
- The page is built `quiet` like the English one. The two are declared as a pair (`hreflang`), and the link from one
  to the other keeps the answers the address carries after its `#`.
- The notice says, in Spanish and in English, that the summary is not legal advice and is not a substitute for the
  advice of an attorney. Keep both.
- The Spanish was written for this site and has not been read by a native-speaking editor. Have one read `odds/es.py`
  and the `es` blocks of `writer.js` before leaning on it in outreach.

## What is counted beyond page views

`window.coCount` in `app.js` sends an event name and, at most, a state and a kind of insurance: `lookup` (an insurer
chosen in the search), `lookup_none` (a search found nothing), `like_yours` (the questions were used), `open_writer`
and `open_deadline_check` (a link to a tool was followed). What was typed or answered is never sent. The tests check
the parameters of every call.

## Corrections and terms

`/corrections/` prints `CORRECTIONS` from `odds/config.py`, newest first, or says there are none. Add an entry
whenever a figure or a statement about a state's records or rules was wrong. The weekly recount is not a correction.
`/terms/` is the terms of use in plain words. It was written for this site and has not been reviewed by a lawyer.
Change `TERMS_DATE` when its meaning changes.

## Accessibility checks

`AccessibilityTests` runs on every page before anything is published: contrast of the colour tokens in light and
dark (4.5 to 1 for words, 3 to 1 for the edge of a control and a bar on its track), one main heading and no skipped
level, a name for every control, link, button and table, no id used twice, and every reference pointing at
something. On a phone a table row shows its name, count and leading share, with the other figures behind
"More figures", and a list of more than ten problems starts with eight.

## Counting visits

One setting in `odds/config.py`, `GOOGLE_TAG`. Empty means off, and then no page carries a tag.

- While it is set, every page except the complaint writer and the claim deadline check carries the Google tag of
  the Google Analytics property in its head, and the privacy page says what is counted, what is not, and how a
  visitor can stay out of the count.
- The small script comes before the file it loads, which is Google's order for a site that sets a consent default.
  The small script reads the time zone of the visitor's device. On a European time zone, or when none can be read,
  it tells the tag to set no cookies. That covers the European Economic Area, the United Kingdom and Switzerland.
  Google's own way of doing this, a default tied to a list of regions, is not used: it held back cookies from any
  visitor whose region Google could not place, wherever they were, and real visits went uncounted
  (seen December 28, 2026). One more line keeps the counts out of ad personalisation.
- Two things are set in the Analytics property, not in this code: form interactions, site search and video are
  switched off, and the `c` and `s` parts of a page address are redacted. If either is changed there, change the
  privacy page's words in `odds/render.py` to match.
- To test it, use Google's Tag Assistant on the live site and look under Hits Sent for a Page View. Do not go by
  Realtime alone: a visit that got the no-cookie default does not appear there, and a test from a data-centre
  machine gets that default because Google cannot place it. A visit from an ordinary phone or home connection
  in the United States should show in Realtime within a minute.

## Addresses that arrive damaged

The not-found page (`404.html`) mends an address before it shows anything, and sends the visitor on to the page
that was meant. The script is `RECOVER` in `odds/render.py`, and it is the first thing in that page's head.

- Why: on December 30, 2026 every "Page not found" view in the visit counts, 27 of 67 views, was one real page
  with the tail of a Google Alerts link glued on with `&` where `?` belongs
  (`/texas/auto-insurance/<company>/&ct=ga&cd=...` and `...&source=alertsmail&...`). Mail and feed programs do
  that when they unwrap such a link carelessly.
- What it mends: a tail after the first `&`; a `?` or `#` that arrived encoded; what a sentence leaves behind a
  link (a full stop, a comma, a closing bracket or quote, a space); doubled slashes; capitals.
- Where it can send someone: only to an address on this site made of lower-case letters, digits, dots, hyphens
  and single slashes. Anything else stays on the not-found page. Mending twice gives the same address, so a
  mended address that is also missing just shows the not-found page.
- A visit mended from a Google Alerts link is marked `utm_source=google_alerts`, so the counts show it under that
  name instead of "direct". No visit is counted for the damaged address itself: the rest of that page is read
  into a `<template>`, where nothing runs.
- The host answers a missing address with status 404 whatever the script does, so a program that does not run
  scripts still gets a 404. Nothing in this code can change that.
- To try it by hand, serve `dist/` with a server that answers a missing address with `404.html`, as the host
  does, and open a real page's address with `&x=1` on the end. The tests run the script itself in Node against
  a table of damaged, ordinary and hostile addresses (`MendedAddressTests`); without Node those tests are skipped.

## How the site is paid

Two settings in `odds/config.py`. An empty value means off, and a switch that is off changes no page.

- `ADSENSE_CLIENT` — the Google AdSense publisher id. While it is set, every page carries Google's AdSense script,
  the build writes `ads.txt`, and the privacy page and the About page say so.
- `QUOTE_LINKS` — a line of insurance (`"auto"`, `"home"`) and an https address. Company pages and line pages of
  that line then show one box marked "Paid link" under the main figures, and the About page says how the site is paid.

Page titles aim for 70 characters or fewer (`TITLE_MAX`). A company page's title leads with the company, the name people
know it by and the key figure. When that does not fit, closing words such as Inc., Company and Insurance are dropped from
the name, whole words only. A very long name can still run past the limit.

Needs Python 3.10 or newer and nothing else.
