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
- **Regional top jobs:** the sector buttons are the same everywhere. With Statewide chosen, each sector shows its
  hand-picked statewide list (`jobs` in `content.json`). With a region chosen, each sector shows that region's own
  top jobs, the same number as the statewide list (5; 4 for Teaching & Public Service), with openings, demand label
  and "Growing fast" for that region (demand labels use the statewide cutoffs times the region's share of all
  openings). Pay stays statewide. All careers is not filtered.
- **Jobs by region:** its own section at the bottom of the page (also opened by "See every job by region" next to
  the map); "Show every job by region" opens a grid of all careers (from `occupations.csv`) against
  the 8 regions, with a check where the career is in demand, a group filter, and a CSV download.

Rule: a job is in demand in a region if EITHER
1. it passes the Top Jobs test in that region: projected to grow there, regional median pay of at least $30K
   (skipped when the region's wage isn't published), and at least 100 openings a year scaled to the region's share
   of all openings (minimum 5); or
2. it is one of the region's biggest sources of openings: one of its 100 jobs with the most openings, or the region
   has at least 90% of its fair share of the job's statewide openings and at least 15 openings a year.
Tune `TOPJOB_MIN_WAGE`, `TOPJOB_MIN_OPENINGS`, `REGION_MIN_SCALED`, `REGION_TOP_N`, `REGION_SHARE` and
`REGION_MIN_OPENINGS` in `build_data.py`.

Each region's list for a sector (`regional_lists` in `build_data.py`): from the sector's careers in
`occupations.csv` that are in demand in the region (minus `HEADLINE_EXCLUDE`, e.g. Firefighters), take the ones with
the most openings there; the last place goes to the region's strongest specialty (passes test 1 there and has at
least `SPECIALTY_SHARE` = 1.5 times its fair share of openings; the most concentrated one wins) when it isn't already
listed. If fewer careers qualify than the list needs, the sector's next-biggest careers in the region fill it (and
then also count as in demand there in "Jobs by region"). A career with fewer than `REGION_MIN_SHOWN` (5) openings a year in a region is never
listed or checked there, so a few regional lists are shorter than 5. Copy for careers that appear only in regional lists lives
in each sector's `more_jobs` in `content.json` (same fields as `jobs`; How to get there comes from
`career_paths.json`). The build warns "No copy for …" if a list needs a career with no copy yet.

The build also writes `region_lists.csv` (every career × region: openings, passes the regional test, specialty,
in the region's top jobs, and why). `python top_jobs/make_region_list.py` turns it into
`la_top_jobs_by_region.xlsx` (a career × region grid, green = in that region's top jobs, plus the detail).

`PAY_HIDE` in `build_data.py` lists job codes whose pay is not shown (currently Industrial Engineering Technicians:
BLS publishes no Louisiana estimate and the LA Works median looks unreliable).
Data: LA Works 2024–2034 projections for each Regional Labor Market Area (`…AllProjRLMA1.xlsx` … `RLMA8.xlsx`,
cached in `.cache/rlma`); `build_data.py` adds `region_openings`, `hot_regions`, and `specialty_regions` (passes the
Top Jobs test there with at least `SPECIALTY_SHARE` times the fair share) to every job and career.

The page opens with three buttons that each show one view (the last choice is remembered per browser):
**Explore top jobs by sector** (sector buttons, then each sector's statewide top jobs with full details),
**Explore top jobs by region** (`#by-region`: the map, region buttons with Statewide, and a parish picker; each sector
card starts with that region's own top list from `lists`, then "Show all" adds every career in demand there by
regional openings, with Specialty tags from `specialty_regions`), and **Explore all top jobs** (`#all-careers`).
The region choice is shared: it also sets "Training near you" everywhere. Green bars compare jobs within one sector.
The region and all-jobs views offer **Excel (.xlsx)** and **CSV** downloads built in the browser: "All careers"
(statewide numbers, pay, and openings / in demand / top job for each region) and, in the workbook, "By region"
(one row per career and region). In the claude.ai preview the files go through the viewer's downloads capability.

Map shapes: `region_map.json`, built from U.S. Census Bureau parish boundaries (us-atlas) by
`tools/make_region_map.mjs`, which merges parishes into regions using `content.json` → `regions`. Rebuild it only
if the regions change: `npm i --no-save us-atlas@3.0.1 topojson-client@3.1.0 d3-geo@3.1.1`, then
`node top_jobs/tools/make_region_map.mjs`. `build_data.py` copies it into `data.js`.

## Training programs (data-driven)

`training_data.py` (run by `build_data.py`) lists, for each spotlight job and LA Works region, the Louisiana schools
that actually awarded a matching program, from U.S. Department of Education IPEDS Completions (latest year; downloads
cached in `.cache/`). Programs come from the federal CIP–SOC crosswalk for the job's SOC code(s), kept only at the
award levels in the job's `awards` (cert, assoc, bach, grad) in `content.json`. Each school shows its programs, award
levels, and how many students finished. If a region has none, the page shows top programs from other regions.
It also adds programs from Louisiana's Eligible Training Provider List (state-approved training: non-credit courses, private schools, workforce programs), from the U.S. DOL bulk file at trainingproviderresults.gov, matched by the occupation codes each program lists and placed in regions by city (`CITY_PARISH` in `training_data.py`; the build prints any city it can't place). Apprenticeship and pre-apprenticeship links are added per job via `train_at`.

## Plain-language descriptions

`career_descriptions.json` has a short description for each of the 88 careers (keyed by the sheet's occupation name):
what the job is, then how it helps people or Louisiana. All careers dropdowns show it, and each featured job uses the
same text. Written for K-12 readers: everyday words, short sentences, and terms like CDL or EMT spelled out.

## How to get there (sources)

Every career's "How to get there" is a plain-language summary of its official source, with a "Learn more about this
path" link: the U.S. Bureau of Labor Statistics Occupational Outlook Handbook "How to Become One" section, or O*NET
OnLine where the Handbook has no page (cargo loaders, chemical plant operators, alarm installers). Featured jobs keep
theirs in `content.json` (`path`, `path_source`); the other careers are in `career_paths.json`. Each was checked
against its source page on 12/18/2026.

## Which programs count for each career

`program_rules.json` decides which training programs appear under each career, for both sources (college programs and
state-approved programs): the program codes (CIP) that directly prepare for the job, general "fallback" codes shown
only where a region has nothing specific (e.g. business administration for supply chain planners), and title words to
include or exclude for state-approved programs, whose own job codes are often too broad (e.g. process technology belongs
to plant operators, not chemical lab technicians). Reviewed career by career on 12/18/2026; edit the file and rebuild to
adjust.

## Middle & high school prep

Each spotlight job's `prep` in `content.json` (skills, classes, talk_to, try) fills the "Get ready in middle & high
school" section of each job's dropdown.

## When BLS is unavailable

The free BLS API allows a limited number of requests per day without a key. The build tries v2, then v1, and saves
what it gets to `wages_cache.json`, so later builds only ask for codes it hasn't seen (delete the cache to refresh).
If BLS refuses, the build fills missing values from O*NET OnLine's Louisiana wage pages (the same BLS OEWS estimates; only used when the year matches). If that also fails, it keeps the pay from the previous `data.js` and prints which spotlight jobs have no
starting pay yet; the page then shows typical pay for those. Rerun when BLS is reachable.

## Still to verify

- Videos: each job's `videos` list in `content.json`; the first is the main one. Most jobs lead with student-friendly videos from PBS (mostly WVIA's Careers That Work series) and the Michigan Learning Channel; where none was found (accountants and most business jobs, IT support, forklift operators, cargo loaders, special education teachers) the CareerOneStop video is the only one, found by web search but not watched from the build environment. Preview each before showing students. CareerOneStop links (by O*NET code) are kept as backups and are also unchecked.
- Training near me lists each region's public colleges and universities by type. Link to specific programs (and add private schools, apprenticeship sponsors, academies) as you confirm them.
