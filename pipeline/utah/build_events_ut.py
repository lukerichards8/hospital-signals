"""Daily holiday/event calendar for Utah 2016-2026 -> data/proc/utah/events_ut_daily.csv (date, event).
Federal holidays: pandas USFederalHolidayCalendar (+ Juneteenth from 2021, observed rule).
Pioneer Day: July 24 (Utah state holiday; observed Mon if Sun / Fri if Sat per Utah Code 63G-1-301).
Sundance dates: Wikipedia infoboxes "{YEAR} Sundance Film Festival" (raw wikitext in data/raw/utah/calendar/events/).
LDS General Conference: Sat-Sun of the weekend whose Sunday is the first Sunday of April / October."""
import os, datetime as dt
import pandas as pd
from pandas.tseries.holiday import (AbstractHolidayCalendar, Holiday, USMartinLutherKingJr, USPresidentsDay,
    USMemorialDay, USLaborDay, USColumbusDay, USThanksgivingDay, nearest_workday)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "data/proc/utah/events_ut_daily.csv")
START, END = "2016-01-01", "2026-12-31"

class Fed(AbstractHolidayCalendar):
    rules = [Holiday("New Year's Day", month=1, day=1, observance=nearest_workday), USMartinLutherKingJr,
             USPresidentsDay, USMemorialDay,
             Holiday("Juneteenth", month=6, day=19, start_date="2021-06-18", observance=nearest_workday),
             Holiday("Independence Day", month=7, day=4, observance=nearest_workday), USLaborDay, USColumbusDay,
             Holiday("Veterans Day", month=11, day=11, observance=nearest_workday), USThanksgivingDay,
             Holiday("Christmas Day", month=12, day=25, observance=nearest_workday)]

ev = []  # (date, event)
NAMES = {"Birthday of Martin Luther King, Jr.": "Martin Luther King Jr. Day", "Washington’s Birthday": "Presidents Day",
         "Washington's Birthday": "Presidents Day"}
h = Fed().holidays(START, END, return_name=True)
for d, n in h.items():
    n = NAMES.get(n, n)
    ev.append((d, f"federal_holiday: {n}" + (" (observed)" if (d.month, d.day) not in
               {(1, 1), (6, 19), (7, 4), (11, 11), (12, 25)} and n in
               ("New Year's Day", "Juneteenth", "Independence Day", "Veterans Day", "Christmas Day") else "")))
# Fix 2021: Juneteenth (signed Jun 17 2021) observed Fri Jun 18 2021 - nearest_workday handles it.
for y in range(2016, 2027):
    d = pd.Timestamp(y, 7, 24)
    obs = d + pd.Timedelta(days=1) if d.day_of_week == 6 else d - pd.Timedelta(days=1) if d.day_of_week == 5 else d
    ev.append((d, "utah_holiday: Pioneer Day"))
    if obs != d: ev.append((obs, "utah_holiday: Pioneer Day (observed)"))
    # Thanksgiving travel window: Tue before through Sun after (peak air/road travel; TSA busiest days)
    tg = USThanksgivingDay.dates(f"{y}-11-01", f"{y}-11-30")[0]
    for k in range(-2, 4): ev.append((tg + pd.Timedelta(days=k), "travel_window: Thanksgiving"))
    # Christmas/New Year travel window: Dec 20 - Jan 2 (spans into next year)
    for d2 in pd.date_range(f"{y}-12-20", f"{y+1}-01-02"): ev.append((d2, "travel_window: Christmas/New Year"))
    if y == 2016:
        for d2 in pd.date_range("2016-01-01", "2016-01-02"): ev.append((d2, "travel_window: Christmas/New Year"))
    # LDS General Conference (Salt Lake City, Conference Center) - Sat/Sun of first-Sunday weekend
    for m in (4, 10):
        first = pd.Timestamp(y, m, 1); sun = first + pd.Timedelta(days=(6 - first.day_of_week) % 7)
        tag = " (virtual, no in-person attendance)" if (y, m) in {(2020, 4), (2020, 10), (2021, 4), (2021, 10)} else \
              " (limited in-person)" if (y, m) == (2022, 4) else ""
        for d2 in (sun - pd.Timedelta(days=1), sun): ev.append((d2, "event: LDS General Conference" + tag))
SUNDANCE = {2016: ("01-21", "01-31"), 2017: ("01-19", "01-29"), 2018: ("01-18", "01-28"), 2019: ("01-24", "02-03"),
            2020: ("01-23", "02-02"), 2021: ("01-28", "02-03"), 2022: ("01-20", "01-30"), 2023: ("01-19", "01-29"),
            2024: ("01-18", "01-28"), 2025: ("01-23", "02-02"), 2026: ("01-22", "02-01")}
for y, (a, b) in SUNDANCE.items():
    tag = " (online only)" if y in (2021, 2022) else ""
    for d2 in pd.date_range(f"{y}-{a}", f"{y}-{b}"): ev.append((d2, "event: Sundance Film Festival (Park City/SLC)" + tag))
# Other observances that move travel/gatherings
for y in range(2016, 2027):
    ev.append((pd.Timestamp(y, 12, 24), "observance: Christmas Eve")); ev.append((pd.Timestamp(y, 12, 31), "observance: New Year's Eve"))
    ev.append((pd.Timestamp(y, 10, 31), "observance: Halloween"))
df = pd.DataFrame(ev, columns=["date", "event"])
df = df[(df.date >= START) & (df.date <= END)].drop_duplicates().sort_values(["date", "event"])
df.to_csv(OUT, index=False, date_format="%Y-%m-%d")
print(df.shape); print(df.event.str.split(":").str[0].value_counts())
print(df[df.event.str.startswith("federal")].groupby(df.date.dt.year).size().to_dict())
