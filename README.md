# Hospital Signals

An app that shows a hospital the health trends near it and forecasts its patient load, by illness, from public data: Google searches, wastewater, air quality, weather and public hospital reports. Built for the Daentra hackathon.

- **Utah** (Salt Lake City): Luke. Data collected, modeling in progress.
- **San Francisco**: Aaron. Start with the handoff doc: https://claude.ai/artifact/UdSc3N48cBN2Kjus132fWV

## Repo layout

| Folder | What's in it |
|---|---|
| `design/` | App design (Claude Design export). Sections 1 (sample-data mockups) and 2–5 (real Utah data: live forecast, Info screen, load bars, forecast drivers, accuracy vs. last year). `design/build/` has the scripts that generate sections 2–5. |
| `model/` | The forecasting model (`model_hospital.py`), live forecast export (`app_export.py` → `app_view.py`), baseline comparison (`baselines.py`), search-term test. |
| `app_data/` | JSON the app reads: forecasts, signal cards, drivers, replay, accuracy. Data through 2026-11-28. |
| `data/utah/` | Cleaned Utah data, ready to model. `MANIFEST.md` documents every file: source, dataset ID, date range, caveats. Files over 10 MB are gzipped. |
| `pipeline/utah/` | Scripts that downloaded and cleaned `data/utah/`. |
| `results/utah/` | Utah model results so far. |
| `analyses/` | Earlier exploratory analyses (NYC, all 50 states). Read `analyses/README.md` for what each found. |

## What we predict (Utah)

| Target | Grain | Source | Years |
|---|---|---|---|
| Total inpatient and ICU beds occupied; flu, COVID, RSV admissions | Weekly, statewide | CDC NHSN (`ua7e-t2fy`) | 2020-08 to now |
| Same, per hospital (52 hospitals, incl. ED visits) | Weekly, hospital | HHS (`anag-cw7u`) | 2020-03 to 2024-04 |
| % of ED visits for flu, COVID, RSV | Daily, 13 health districts | Utah DHHS dashboard | 2019 to now |
| % of ED visits for flu, COVID, RSV | Weekly, county / health service area | CDC NSSP (`rdmq-nq56`) | 2022-10 to now |

Features: Google Trends (Utah + Salt Lake City metro, 25 terms, 2016 to now), wastewater (state + sewershed), ILINet, weather (5 cities, observed and as forecast 1/3/7 days ahead), PM2.5 and ozone by county, and Salt Lake inversion flags.

## First Utah result: which searches help

`results/utah/search_test.csv`. A walk-forward ridge model on past load + season, adding one search term at a time. Test period Oct 2023 to Nov 2026. Shown: % change in forecast error, 1 week ahead (negative = better).

| Target | Best search term | Error change |
|---|---|---|
| Flu admissions | "tamiflu" | −7% |
| COVID admissions | "covid test" | −13% |
| Total beds occupied | "instacare" (Utah's urgent-care chain) | −13% |
| % ED visits, flu | "tamiflu" | −12% |
| % ED visits, RSV | "rsv" | −4% |

Caveat: 25 terms × 2 geos were tested against each target, so some winners will be chance (e.g., "air quality" → RSV). Keep only terms that also make sense and hold in other periods or states. "Tamiflu" for flu also held across all 51 states in the earlier analysis.

## Model and accuracy

Ridge regression per measure, retrained weekly, predicting next week's change from the latest reported week. Inputs: last 3 weeks, same weeks in past years, holidays, and the signal groups that helped each measure on an earlier test period (searches for flu; searches + ER-visit/wastewater surveillance for COVID). Ranges = 10th–90th percentile of past errors. Hospital forecasts today = Utah forecast × hospital's historical share (public per-hospital data ended April 2024).

Held-out accuracy (`results/utah/baseline_comparison.csv`), % smaller typical miss than each planning rule:

| Measure | Our typical miss | vs. same week last year | vs. same as last week |
|---|---|---|---|
| Utah flu admissions | ±18/wk | 66% | 18% |
| Utah COVID admissions | ±7/wk | 79% | 8% |
| Utah beds in use | ±131 beds | 44% | 7% |
| Intermountain ER visits | ±51/wk (3%) | 26% | 6% |
| Primary Children's ER visits | ±57/wk (7%) | 57% | 1% |

Live forecast (made Dec 4, 2026, data through Nov 28): Utah flu admissions ~216 for Dec 6–12 (likely 71–424), 3.6× typical, driven by the seasonal pattern and rising "tamiflu"/"urgent care" searches.

## Earlier findings that shaped this (details in `analyses/`)

- Weather forecast + calendar cut daily NYC 911 ambulance-volume error by ~16% 1–3 days ahead. Weather didn't predict weekly Utah bed occupancy.
- "Tamiflu" searches cut flu-admission forecast error ~7% across 51 states; symptom searches didn't help.
- PM2.5: +3.8% asthma 911 calls per +10 µg/m³; the June 2023 wildfire smoke day more than doubled asthma calls.
- Wikipedia, school absences and taxi drop-offs didn't help.

## Notes

- Data is public; no keys needed. Google Trends must be downloaded through the browser (the API gets rate-limited).
- NHSN reporting was voluntary May–Oct 2024: Utah hospitals reporting dropped from ~55 to as few as 2. Mask or normalize those weeks.
- Scripts were written in a working folder where outputs lived at `data/proc/utah/` and raw downloads at `data/raw/` (raw data is not in this repo). Adjust paths if you rerun them.

## Live demo

`docs/index.html` is a standalone version of the current design (9b), served by GitHub Pages: no build step, no Claude Design needed. It reuses the design's markup and logic with a small runtime (`web/runtime.js`). Rebuild after updating the design or data: `python3 web/build_web.py`, then push. On a phone, open the link and "Add to Home Screen" for a full-screen app.
