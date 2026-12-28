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

- `odds/config.py` — labels, thresholds, and the mapping from each state's vocabulary to the site's.
- `odds/texas.py`, `odds/connecticut.py` — one parser per state. A new state is a new parser plus a config entry.
- `odds/texas_policies.py` — the Texas file of policy counts by company, matched to the complaint records to give
  confirmed complaints per 100,000 policies for auto and home insurers.
- `odds/render.py` — every page template.
- `assets/` — the stylesheet and the page script.

Needs Python 3.10 or newer and nothing else.
