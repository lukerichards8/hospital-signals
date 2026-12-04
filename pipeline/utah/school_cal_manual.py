"""Calendar rows transcribed from official PDFs / web pages (each row carries its source URL).
Row: (district, school_year, event, start_date, end_date, source_url, note)
University semester spans run from first day of classes to the last day of final exams (or last day of classes where noted).
"""
UU = "https://registrar.utah.edu/academic-calendars/archive/"
UUa = lambda f: UU + f

def _uu(sy, url, fall, fb, tg, wb, spring, sb, note=""):
    d = "University of Utah"; r = [(d, sy, "semester_fall", fall[0], fall[1], url, note)]
    if fb: r.append((d, sy, "fall_break", fb[0], fb[1], url, "Sun-Sun break"))
    r.append((d, sy, "thanksgiving_break", tg[0], tg[1], url, ""))
    r.append((d, sy, "winter_break", wb[0], wb[1], url, "holiday recess"))
    r.append((d, sy, "semester_spring", spring[0], spring[1], url, note))
    if sb: r.append((d, sy, "spring_break", sb[0], sb[1], url, "Sun-Sun break"))
    return r

UNIV_MANUAL = []
UNIV_MANUAL += _uu("2016-17", UUa("academic-calendar-2016-17.pdf"), ("2016-08-22", "2016-12-16"), ("2016-10-09", "2016-10-16"), ("2016-11-24", "2016-11-27"), ("2016-12-17", "2017-01-08"), ("2017-01-09", "2017-05-03"), ("2017-03-12", "2017-03-19"))
UNIV_MANUAL += _uu("2017-18", UUa("academic-calendar-2017-18.pdf"), ("2017-08-21", "2017-12-15"), ("2017-10-08", "2017-10-15"), ("2017-11-23", "2017-11-26"), ("2017-12-16", "2018-01-07"), ("2018-01-08", "2018-05-02"), ("2018-03-18", "2018-03-25"))
UNIV_MANUAL += _uu("2018-19", UUa("academic-calendar-2018-19.pdf"), ("2018-08-20", "2018-12-14"), ("2018-10-07", "2018-10-14"), ("2018-11-22", "2018-11-25"), ("2018-12-15", "2019-01-06"), ("2019-01-07", "2019-05-01"), ("2019-03-10", "2019-03-17"))
UNIV_MANUAL += _uu("2019-20", UUa("academic-calendar-2019-20.pdf"), ("2019-08-19", "2019-12-13"), ("2019-10-06", "2019-10-13"), ("2019-11-28", "2019-12-01"), ("2019-12-14", "2020-01-05"), ("2020-01-06", "2020-04-29"), ("2020-03-08", "2020-03-15"),
                   "spring 2020 moved online in March 2020 (COVID-19); calendar dates as published")
UNIV_MANUAL += _uu("2020-21", UUa("academic-calendar-2020-21.pdf"), ("2020-08-24", "2020-12-11"), None, ("2020-11-26", "2020-11-29"), ("2020-12-12", "2021-01-18"), ("2021-01-19", "2021-05-05"), None,
                   "COVID-19: fall & spring breaks cancelled; spring start moved Jan 11->Jan 19; remote period for all classes Mar 1-14 2021")
UNIV_MANUAL += _uu("2021-22", UUa("academic-calendar-2021-2022.pdf"), ("2021-08-23", "2021-12-17"), ("2021-10-10", "2021-10-17"), ("2021-11-25", "2021-11-28"), ("2021-12-18", "2022-01-09"), ("2022-01-10", "2022-04-26"), ("2022-03-06", "2022-03-13"),
                   "spring end = last day of classes (spring final-exam dates not legible in PDF text)")
UNIV_MANUAL += _uu("2022-23", UUa("2022-2023-main-and-online-academic-calendar.pdf"), ("2022-08-22", "2022-12-16"), ("2022-10-09", "2022-10-16"), ("2022-11-24", "2022-11-27"), ("2022-12-17", "2023-01-08"), ("2023-01-09", "2023-05-03"), ("2023-03-05", "2023-03-12"))
UNIV_MANUAL += _uu("2023-24", UUa("2023-2024-main-and-online-academic-calendar.pdf"), ("2023-08-21", "2023-12-15"), ("2023-10-08", "2023-10-15"), ("2023-11-23", "2023-11-26"), ("2023-12-16", "2024-01-07"), ("2024-01-08", "2024-05-01"), ("2024-03-03", "2024-03-10"),
                   "PDF prints holiday recess end as 'Jan. 3'; recorded as Jan 7 (day before spring classes begin Jan 8)")
UNIV_MANUAL += _uu("2024-25", UUa("2024-2025-main-and-online-academic-calendar.pdf"), ("2024-08-19", "2024-12-13"), ("2024-10-06", "2024-10-13"), ("2024-11-28", "2024-11-30"), ("2024-12-14", "2025-01-05"), ("2025-01-06", "2025-04-30"), ("2025-03-09", "2025-03-16"))
UNIV_MANUAL += _uu("2025-26", "https://registrar.utah.edu/academic-calendars/fall2025.php ; https://registrar.utah.edu/academic-calendars/spring2026.php", ("2025-08-18", "2025-12-12"), ("2025-10-04", "2025-10-12"), ("2025-11-27", "2025-11-30"), ("2025-12-13", "2026-01-04"), ("2026-01-05", "2026-04-29"), ("2026-03-07", "2026-03-15"))
UNIV_MANUAL += _uu("2026-27", "https://registrar.utah.edu/academic-calendars/pdf-academic-calendars/mainandonline2026_2027.pdf", ("2026-08-24", "2026-12-18"), ("2026-10-10", "2026-10-18"), ("2026-11-26", "2026-11-29"), ("2026-12-19", "2027-01-10"), ("2027-01-11", "2027-05-05"), ("2027-03-06", "2027-03-14"))

BYU = "https://academiccalendar.byu.edu/academicCalendar/export?start={y}-01-01&end={y}-12-31"
def _byu(sy, fall, tg, winter, note_w=""):
    d = "BYU"; y0, y1 = int(sy[:4]), int(sy[:4]) + 1; r = []
    if fall:
        r.append((d, sy, "semester_fall", fall[0], fall[1], BYU.format(y=y0), "first day of classes to last final exam day"))
        r.append((d, sy, "thanksgiving_break", tg[0], tg[1], BYU.format(y=y0), "No Classes Wed + Thanksgiving holiday"))
        r.append((d, sy, "winter_break", _next(fall[1]), _prev(winter[0]), BYU.format(y=y0) + " ; " + BYU.format(y=y1), "derived: gap between fall finals and winter semester"))
    r.append((d, sy, "semester_spring", winter[0], winter[1], BYU.format(y=y1), "Winter semester; BYU has no spring break (single 'No Classes' Friday in March)" + note_w))
    return r

import datetime as _dt
_next = lambda s: str(_dt.date.fromisoformat(s) + _dt.timedelta(days=1))
_prev = lambda s: str(_dt.date.fromisoformat(s) - _dt.timedelta(days=1))
UNIV_MANUAL += _byu("2021-22", None, None, ("2022-01-03", "2022-04-20"))
UNIV_MANUAL += _byu("2022-23", ("2022-08-29", "2022-12-16"), ("2022-11-23", "2022-11-25"), ("2023-01-09", "2023-04-26"))
UNIV_MANUAL += _byu("2023-24", ("2023-09-05", "2023-12-21"), ("2023-11-22", "2023-11-24"), ("2024-01-08", "2024-04-24"))
UNIV_MANUAL += _byu("2024-25", ("2024-09-04", "2024-12-18"), ("2024-11-27", "2024-11-29"), ("2025-01-08", "2025-04-23"))
UNIV_MANUAL += _byu("2025-26", ("2025-09-03", "2025-12-17"), ("2025-11-26", "2025-11-28"), ("2026-01-07", "2026-04-22"))
UNIV_MANUAL += _byu("2026-27", ("2026-09-02", "2026-12-17"), ("2026-11-25", "2026-11-27"), ("2027-01-06", "2027-04-21"))

# K-12 rows transcribed from district PDFs / pages (filled per district below)
MANUAL = []

# K-12 calendars transcribed from district documents as (first_day, last_day, [(start, end, label), ...] no-school days).
# These are run through school_cal_lib.key_events so breaks are classified the same way as feed-derived calendars.
GR = "https://www.graniteschools.org/wp-content/uploads/"
MANUAL_DAYS = [
    ("Granite", "2019-20", GR + "2019/06/2019-2020-Calendar.pdf", "2019-08-19", "2020-05-22", [
        ("2019-09-02", None, "Labor Day"), ("2019-09-27", None, "SEP comp day"), ("2019-10-17", "2019-10-18", "Fall Recess"),
        ("2019-10-25", None, "End of Term"), ("2019-11-27", None, "Legislative exemption"), ("2019-11-28", "2019-11-29", "Thanksgiving Recess"),
        ("2019-12-23", "2020-01-01", "Winter Recess"), ("2020-01-10", None, "End of Term"), ("2020-01-20", None, "MLK Day"),
        ("2020-02-14", None, "SEP comp day"), ("2020-02-17", None, "Washington & Lincoln Day"), ("2020-03-19", None, "End of Term"),
        ("2020-03-20", None, "Spring Recess"), ("2020-03-23", None, "Emergency closure make-up day (recess unless needed)")]),
    ("Granite", "2020-21", GR + "2020/12/2020-2021-Calendar-v12-01-20.pdf", "2020-08-24", "2021-06-03", [
        ("2020-09-07", None, "Labor Day"), ("2020-09-25", None, "SEP comp day"), ("2020-10-21", "2020-10-22", "Teacher Contract Days"),
        ("2020-10-23", None, "End of Term"), ("2020-11-25", None, "Legislative exemption"), ("2020-11-26", "2020-11-27", "Thanksgiving Recess"),
        ("2020-12-21", "2021-01-01", "Winter Recess"), ("2021-01-18", None, "MLK Day"), ("2021-02-12", None, "SEP comp day"),
        ("2021-02-15", None, "Washington & Lincoln Day"), ("2021-03-26", None, "End of Term"), ("2021-03-29", "2021-04-02", "Spring Recess"),
        ("2021-05-31", None, "Memorial Day")]),
    ("Granite", "2021-22", GR + "2022/02/2021-2022-Calendar-v021622.pdf", "2021-08-16", "2022-06-02", [
        ("2021-09-06", None, "Labor Day"), ("2021-09-17", None, "Teacher Contract Day"), ("2021-10-01", None, "SEP comp day"),
        ("2021-10-21", "2021-10-22", "Fall Recess"), ("2021-10-25", None, "End of Term"), ("2021-11-25", "2021-11-26", "Thanksgiving Recess"),
        ("2021-11-29", None, "Teacher Contract Day"), ("2021-12-20", "2021-12-31", "Winter Recess"), ("2022-01-14", None, "End of Term"),
        ("2022-01-17", None, "MLK Day"), ("2022-01-28", None, "Teacher Contract Day"), ("2022-02-11", None, "SEP comp day"),
        ("2022-02-21", None, "Washington & Lincoln Day"), ("2022-02-22", None, "Teacher Contract Day"), ("2022-03-11", None, "Teacher Contract Day"),
        ("2022-03-25", None, "End of Term"), ("2022-04-04", "2022-04-08", "Spring Recess"), ("2022-05-06", None, "Teacher Contract Day"),
        ("2022-05-30", None, "Memorial Day")]),
    ("Granite", "2022-23", GR + "2022/06/2022-2023-Calendar-June-9.pdf", "2022-08-18", "2023-06-02", [
        ("2022-09-05", None, "Labor Day"), ("2022-09-23", None, "SEP comp day"), ("2022-09-26", None, "Teacher Contract Day"),
        ("2022-10-13", "2022-10-14", "Fall Recess"), ("2022-10-17", None, "Teacher Contract Day"), ("2022-10-28", None, "End of Term"),
        ("2022-11-23", "2022-11-25", "Thanksgiving Recess"), ("2022-12-22", "2023-01-02", "Winter Recess"), ("2023-01-03", None, "Teacher Contract Day"),
        ("2023-01-12", None, "Teacher Contract Day"), ("2023-01-13", None, "End of Term"), ("2023-01-16", None, "MLK Day"),
        ("2023-02-10", None, "SEP comp day"), ("2023-02-17", None, "Teacher Contract Day"), ("2023-02-20", None, "Washington & Lincoln Day"),
        ("2023-03-17", None, "Teacher Contract Day"), ("2023-03-24", None, "End of Term"), ("2023-03-27", "2023-03-30", "Spring Recess"),
        ("2023-03-31", None, "Emergency closure make-up day (recess unless needed)"), ("2023-05-29", None, "Memorial Day")]),
    ("Granite", "2023-24", "https://web.archive.org/web/20240410154624/https://www.graniteschools.org/2023-2024-calendar/", "2023-08-16", "2024-05-24", [
        ("2023-09-01", None, "Teacher Contract Day"), ("2023-09-04", None, "Labor Day"), ("2023-09-22", None, "SEP comp day"),
        ("2023-10-12", "2023-10-13", "Fall Break"), ("2023-10-16", None, "End of Term"), ("2023-11-22", "2023-11-24", "Thanksgiving Break"),
        ("2023-12-22", None, "End of Term"), ("2023-12-25", "2024-01-02", "Winter Recess"), ("2024-01-15", None, "MLK Day"),
        ("2024-02-09", None, "SEP comp day"), ("2024-02-16", None, "Teacher Contract Day"), ("2024-02-19", None, "Washington & Lincoln Day"),
        ("2024-03-15", None, "End of Term"), ("2024-04-01", "2024-04-05", "Spring Break"), ("2024-04-29", None, "Compensatory Day")]),
]
# Only first/last day known (breaks are colour-coded in the PDF grid, not machine-readable)
MANUAL += [
    ("Salt Lake City", "2026-27", "first_day", "2026-08-18", "2026-08-18", "https://files.smartsites.parentsquare.com/9075/2026-27_calendars-3_1.pdf", ""),
    ("Salt Lake City", "2026-27", "last_day", "2027-05-27", "2027-05-27", "https://files.smartsites.parentsquare.com/9075/2026-27_calendars-3_1.pdf", "last day middle/high; elementary ends 2027-05-26; breaks not machine-readable (colour grid)"),
]

WB = "https://web.archive.org/web/"
JD = {
    "2017-18": WB + "20171116073211/http://planning.jordandistrict.org/files/053_2017-2018_Web_TradHS_Calendar_Packet.pdf",
    "2018-19": WB + "20180827215931/http://planning.jordandistrict.org/files/053_1819_TRAD_Calendar.pdf",
    "2019-20": WB + "20191012072319/http://planning.jordandistrict.org/files/2019-20-TradCombined_Option1_Combined-Final-06212019.pdf",
    "2020-21": WB + "20200927043507/https://planning.jordandistrict.org/wp-content/uploads/sites/22/2020-21_Trad_Combined_07272020.pdf",
    "2021-22": WB + "20211202125324/https://planning.jordandistrict.org/wp-content/uploads/sites/22/2021-22_Calendar_AllLevels.pdf",
    "2022-23": WB + "20211202135139/https://planning.jordandistrict.org/wp-content/uploads/sites/22/2022-23_Calendar_AllLevels.pdf",
    "2023-24": WB + "20240319105210/https://planning.jordandistrict.org/wp-content/uploads/sites/22/2023-24-Approved-Calendar.pdf",
    "2024-25": WB + "20250520173522/https://planning.jordandistrict.org/wp-content/uploads/sites/22/2024-25-Calendar.pdf",
}
MANUAL_DAYS += [
    ("Jordan", "2017-18", JD["2017-18"], "2017-08-22", "2018-06-01", [
        ("2017-09-04", None, "Labor Day"), ("2017-10-19", "2017-10-20", "Fall Recess"), ("2017-11-22", "2017-11-24", "Thanksgiving Recess"),
        ("2017-12-22", "2018-01-01", "Winter Recess"), ("2018-01-15", None, "MLK Day"), ("2018-01-16", None, "All-grade transmittal day"),
        ("2018-02-19", None, "Washington/Lincoln Day"), ("2018-04-02", "2018-04-06", "Spring Recess"), ("2018-05-28", None, "Memorial Day")]),
    ("Jordan", "2018-19", JD["2018-19"], "2018-08-22", "2019-05-31", [
        ("2018-09-03", None, "Labor Day"), ("2018-10-18", "2018-10-19", "Fall Recess"), ("2018-10-26", None, "All-grade transmittal day"),
        ("2018-11-21", "2018-11-23", "Thanksgiving Recess"), ("2018-12-24", "2019-01-01", "Winter Recess"), ("2019-01-14", None, "All-grade transmittal day"),
        ("2019-01-21", None, "MLK Day"), ("2019-02-18", None, "Washington/Lincoln Day"), ("2019-04-15", "2019-04-19", "Spring Recess")]),
    ("Jordan", "2019-20", JD["2019-20"], "2019-08-20", "2020-06-05", [
        ("2019-09-02", None, "Labor Day"), ("2019-10-21", "2019-10-25", "Fall Recess"), ("2019-10-28", None, "All-grade transmittal day"),
        ("2019-11-27", "2019-11-29", "Thanksgiving Recess"), ("2019-12-23", "2020-01-03", "Winter Recess"), ("2020-01-20", None, "MLK Day"),
        ("2020-01-21", None, "All-grade transmittal day"), ("2020-02-17", None, "Washington & Lincoln Day"), ("2020-04-06", "2020-04-10", "Spring Recess"),
        ("2020-05-25", None, "Memorial Day")]),
    ("Jordan", "2020-21", JD["2020-21"], "2020-08-25", "2021-06-04", [
        ("2020-09-07", None, "Labor Day"), ("2020-10-19", "2020-10-23", "Fall Recess"), ("2020-10-26", None, "Grade transmittal day (all levels)"),
        ("2020-11-25", "2020-11-27", "Thanksgiving Recess"), ("2020-12-21", "2021-01-01", "Winter Recess"), ("2021-01-18", None, "MLK Day"),
        ("2021-03-29", "2021-04-02", "Spring Recess"), ("2021-05-31", None, "Memorial Day")]),
    ("Jordan", "2021-22", JD["2021-22"], "2021-08-17", "2022-06-03", [
        ("2021-09-06", None, "Labor Day"), ("2021-10-18", None, "Grade transmittal day (all levels)"), ("2021-10-19", "2021-10-22", "Fall Recess"),
        ("2021-11-24", "2021-11-26", "Thanksgiving Recess"), ("2021-12-20", "2021-12-31", "Winter Recess"), ("2022-01-17", None, "MLK Day"),
        ("2022-01-18", None, "Grade transmittal day (all levels)"), ("2022-04-15", "2022-04-22", "Spring Recess"), ("2022-05-30", None, "Memorial Day")]),
    ("Jordan", "2022-23", JD["2022-23"], "2022-08-18", "2023-06-02", [
        ("2022-09-05", None, "Labor Day"), ("2022-10-21", None, "Grade transmittal day (all levels)"), ("2022-10-24", "2022-10-28", "Fall Recess"),
        ("2022-11-23", "2022-11-25", "Thanksgiving Recess"), ("2022-12-22", "2023-01-02", "Winter Recess"), ("2023-01-16", None, "MLK Day"),
        ("2023-01-17", None, "Grade transmittal day (all levels)"), ("2023-03-27", None, "Grade transmittal day (all levels)"),
        ("2023-03-28", "2023-03-31", "Spring Recess"), ("2023-04-24", None, "Mid-Spring Recess"), ("2023-05-29", None, "Memorial Day")]),
    ("Jordan", "2023-24", JD["2023-24"], "2023-08-22", "2024-05-31", [
        ("2023-09-04", None, "Labor Day"), ("2023-09-22", None, "PD day"), ("2023-10-23", None, "Grade transmittal day"),
        ("2023-10-24", "2023-10-27", "Fall Recess"), ("2023-11-22", "2023-11-24", "Thanksgiving Recess"), ("2023-12-22", "2024-01-01", "Winter Recess"),
        ("2024-01-02", None, "PD day"), ("2024-01-15", None, "MLK Day"), ("2024-01-16", None, "Grade transmittal day"),
        ("2024-02-19", None, "Washington & Lincoln Day"), ("2024-03-25", None, "Grade transmittal day"), ("2024-03-26", "2024-03-29", "Spring Recess"),
        ("2024-04-12", None, "PD day"), ("2024-05-27", None, "Memorial Day")]),
    ("Jordan", "2024-25", JD["2024-25"], "2024-08-21", "2025-06-06", [
        ("2024-09-02", None, "Labor Day"), ("2024-10-21", "2024-10-25", "Fall Recess"), ("2024-10-28", None, "Grade transmittal day"),
        ("2024-11-08", None, "PD day"), ("2024-11-27", "2024-11-29", "Thanksgiving Recess"), ("2024-12-23", "2025-01-03", "Winter Recess"),
        ("2025-01-20", None, "MLK Day"), ("2025-01-21", None, "Grade transmittal day"), ("2025-02-17", None, "Washington & Lincoln Day"),
        ("2025-03-14", None, "PD day"), ("2025-04-01", "2025-04-04", "Spring Recess"), ("2025-05-26", None, "Memorial Day")]),
]

# Utah State University: only the current academic year is published on the live registrar pages (archive not located)
USU_F = "https://www.usu.edu/registrar/calendars/fall.php"; USU_S = "https://www.usu.edu/registrar/calendars/spring.php"
UNIV_MANUAL += [
    ("Utah State University", "2026-27", "semester_fall", "2026-08-31", "2026-12-18", USU_F, "term starts to term ends"),
    ("Utah State University", "2026-27", "fall_break", "2026-10-09", "2026-10-09", USU_F, ""),
    ("Utah State University", "2026-27", "thanksgiving_break", "2026-11-25", "2026-11-27", USU_F, ""),
    ("Utah State University", "2026-27", "winter_break", "2026-12-19", "2027-01-10", USU_F + " ; " + USU_S, "derived: gap between terms"),
    ("Utah State University", "2026-27", "semester_spring", "2027-01-11", "2027-05-04", USU_S, "term starts to end of term"),
    ("Utah State University", "2026-27", "spring_break", "2027-03-08", "2027-03-12", USU_S, ""),
]
