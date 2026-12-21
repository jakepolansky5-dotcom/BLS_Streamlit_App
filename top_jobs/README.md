# LA Top Jobs (demo)

A simple static site that shows K-12 students the top projected jobs in Louisiana, in kid-friendly language.

Open `index.html` in a browser. No server or build step is needed to view it.

## Putting it on a website

`dist/la-top-jobs.html` is the whole site in one file (data and logo built in). Rebuild it with
`python top_jobs/make_single_file.py` after `build_data.py` or any edit.

- **Its own page:** upload `la-top-jobs.html` to your web server (e.g. as `/top-jobs/index.html`) and link to it.
- **Inside an existing page:** upload it, then embed it where it should appear:
  `<iframe src="/top-jobs/index.html" title="LA Top Jobs" style="display:block;width:100%;height:85vh;border:0"></iframe>`
  The page scrolls inside the frame; category buttons and links work there.
- **CMS (WordPress, Drupal, etc.):** most strip `<script>` from pasted HTML, so upload the file (or ask whoever runs
  the site to) and use the iframe, rather than pasting the code into a page body.

Everything is in the file: data, logo and the web fonts (trimmed to Latin and compressed; needs `pip install fonttools brotli` to build, or pass `--no-fonts` to load fonts from Google instead). It works offline. Only the outside links (videos, schools, sources) need the internet.

## Publishing on Streamlit Community Cloud

`top_jobs_app.py` (repo root) serves this page full-screen as its own Streamlit app, separate from the
BLS explorer (`app.py`). In share.streamlit.io: **Create app → Deploy a public app from GitHub**, pick this repo
and branch, set **Main file path** to `top_jobs_app.py`, and choose a URL. No secrets are needed: the app reads the
committed `data.js` and makes no API calls. To update numbers, run `build_data.py`, commit `data.js`, and the app
picks it up on the next push. Test locally with `streamlit run top_jobs_app.py`.

## Branding

Styled to the Louisiana Works Style Guide (rev. 9/15/26). Type roles: Nexa Heavy for headlines and H1 (web: Montserrat),
DIN Next for subheads and body (web: Roboto, Microsoft: Bahnschrift), Noto Serif for accents (Microsoft: Georgia Pro).
Green text uses Accessible Green `#005e3d`; Accent Green fills. Agency name: "Louisiana Works", or "LA Works" when
shortened (never LW, LWC or LAW). Tagline "Your future works here." and mission "Your success is our mission."
are from the guide.

Earlier brand notes: navy `#04345c` (text, buttons), green `#0c9162` (accents, demand bars),
gold `#ffc107` (play buttons, number rings), coral `#ff6f61` ("Growing fast"), gray `#d3d3d3` (lines). Fonts: Noto Serif
for headings (alt Georgia Pro), Nexa for body text (alt Arial), DIN Next for labels and numbers (alt Bahnschrift).
Noto Serif loads from Google Fonts; Nexa and DIN Next are licensed fonts, so visitors see Arial / Bahnschrift unless
they have them installed or a web license is added (`@font-face` in `index.html`).

**Logo:** `top_jobs/logo.svg` is the horizontal Louisiana Works logo, exported unaltered (vector) from the
Louisiana Works Style Guide (rev. 9/15/26), page 11, full color on white. The page, the one-file build and the Streamlit
app all use it. Per the guide, don't recolor, distort, add effects, or crowd it.

## Files

| File | What it is |
|---|---|
| `index.html` | The page: layout, styles and rendering. |
| `occupations.csv` | The 88 careers in "Browse all in-demand careers": group, sub-group, SOC code(s), education to start. Exported from the planning sheet. **Edit this** to add or move careers. |
| `content.json` | The words: focus areas, jobs, descriptions, "how to get there", video and training links. **Edit this.** |
| `build_data.py` | Pulls the latest numbers and merges them with `content.json` into `data.js`. |
| `data.js` | Generated. Don't edit by hand. |

## Updating the numbers

```bash
python top_jobs/build_data.py
```

- **Demand** comes from LA Works' statewide long-term occupational projections (2024–2034), downloaded from
  `laworks.net/Downloads/LMI/20242034Occupations_AllProjStatewide.xlsx`. The page shows a plain label instead of percentages:
  - Very high demand: 1,000+ openings a year statewide
  - High demand: 400+ openings a year
  - Growing fast: 10%+ growth by 2034
- **Pay** comes from the BLS OEWS Louisiana estimates (latest May release) through the BLS API: starting pay = 25th percentile, typical = median.

**Browse all careers:** each group shows its top 5 by annual openings; "See all N careers" opens the full list with
sorts (most jobs, highest pay, fastest training) and "How much school?" filters. Healthcare and Skilled Trades are listed
by sub-group when opened. Combined rows add up openings across their codes and use an openings-weighted average of the
median wage (BLS May release, falling back to the LA Works median where BLS has no published figure).

When LA Works publishes a new projection cycle, change `PROJ_YEARS` in `build_data.py`. Regional files (RLMA 1–8) use the same layout if you want regional versions later.

## Focus areas

Six focus areas, in this order: Skilled Trades, Healthcare, Science, Tech, and Engineering, Business, Transportation,
Teaching & Public Service. Each is a `sector` in `content.json` with a `group` that names its group in
`occupations.csv` (this also sets the order of "Browse all in-demand careers"). Spotlight jobs are listed by SOC
code; a job can list several codes (`"25-2012, 25-2021"`), which are combined: openings add up and pay is an
openings-weighted average. To add a focus area, add a sector with `"status": "live"` and rerun the build.

## Training near me

In each focus area, a student clicks a job in the summary table to open its details: "What is a…", "What's it
like?", "Get ready in middle & high school" and "Training near you". The training section has a dropdown to pick one
of the 8 Louisiana Works Regional Labor Market Areas (or their parish), then lists matching programs in that region. The region list, parishes (from the LA Works projections page) and public community/technical colleges
and universities are in `content.json` under `regions`. Each job's `train_at` says what kind of training fits
(`college`, `university`, `apprenticeship`, `onjob`, `academy`) and `look_for` says which program to ask about.
The choice is remembered in the browser. Schools are listed by type, not by verified program, so check each one.

## Regional demand (map, filtering, "Jobs by region")

- **Map:** under the sector buttons, a clickable map of the 8 LA Works regions (also keyboard accessible), with a
  "Region or parish" dropdown whose first, default option is "Statewide (all of Louisiana)". On desktop the map
  sits beside the sector buttons. The choice is shared with the
  "Training near you" dropdowns and remembered in the browser.
- **Statewide top jobs:** the sector view always shows each sector's statewide list (`jobs` in `content.json`):
  10 for Skilled Trades, Healthcare, and Science, Tech, and Engineering, 5 for Business and Transportation, 4 for
  Teaching & Public Service. In the first three, the original five were kept and five more added: the sector's other
  careers that pass the statewide Top Jobs test, ranked by openings rank + typical-pay rank (percentiles), best five.
- **Regional top jobs:** shown in the region view. Each region's list per sector has `REGION_LIST_N` = 5 careers
  (4 for Teaching & Public Service), however long the statewide list is.
- **Rounding:** every openings count on the page is rounded (`roughly()` in `index.html`): nearest 100 from 1,000,
  nearest 10 from 25, nearest 5 below that, "Under 5" below 4.5. Downloads keep the exact forecast numbers.
- Videos: each job's `videos` list in `content.json`; the first is the main one. Most jobs lead with student-friendly videos from PBS (mostly WVIA's Careers That Work series) and the Michigan Learning Channel; where none was found (accountants and most business jobs, IT support, forklift operators, cargo loaders, special education teachers) the CareerOneStop video is the only one, found by web search but not watched from the build environment. Preview each before showing students. CareerOneStop links (by O*NET code) are kept as backups and are also unchecked.
- Training near me lists each region's public colleges and universities by type. Link to specific programs (and add private schools, apprenticeship sponsors, academies) as you confirm them.
