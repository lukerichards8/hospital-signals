# Past analyses

Exploration done before we settled on the app. These scripts ran in a working folder with raw data under `data/raw/` (not included). Read them for method and results; don't expect them to run as-is. "Error change" means the % change in average forecast error when the signal was added to a model using only past values. Negative is better.

| Folder | Question | Key scripts | Result | Verdict |
|---|---|---|---|---|
| `state_respiratory/` | Do wastewater, Wikipedia and Google searches improve next-week flu/COVID/RSV admission forecasts (51 states)? | `build_state_panel.py`, `forecast_state.py`, `trends_resp_pooled.py` | Tamiflu searches −6.9% for flu (39/51 states better); urgent-care searches −4.5% RSV, −2.4% COVID; wastewater −1 to −3% (model-dependent); Wikipedia +11% (worse); symptom searches no gain | Use searches |
| `nyc_ems/` | Can daily NYC 911 ambulance volume be forecast? | `total_volume.py`, `total_volume_fcst.py` | Calendar −15%; + real weather forecasts −28% at 1 day, −17% at 7 days vs. history alone (~2.8% daily error). Searches add ~1–2% | Use weather + calendar |
| `nyc_ems/` | Air quality effect | `smoke_replay.py`, `pm_doseresponse.py` | Jun 7 2023 smoke: asthma calls +121%; +3.8% asthma calls per +10 µg/m³ PM2.5 | Use as alert |
| `nyc_ems/` | Ambulance handover time as a crowding gauge | `ems_handover.py`, `handover_index.py` | Tracks occupancy (r = 0.74), no early warning | Display only |
| `nyc_ems/` | Congestion pricing (Jan 2025) and traffic injuries | `congestion.py` | −5.4% extra in zone (borderline) | Story only |
| `nyc_ems/` | Patients refusing care as unmet need | `care_avoidance.py` | Higher in wealthy ZIPs (bystander calls) | Drop |
| `nyc_ems/` | Taxi drop-offs at hospitals | `tlc_pull.py`, `taxi_hospital.py` | r = 0.26 but placebo 0.23 | Drop |
| `nyc_school_wikipedia/` | School absences and Wikipedia vs. NYC flu activity | `nyc_school_ili.py`, `nyc_combo.py` | ~0% in a fair test | Drop |
| `births/` | Do pregnancy searches predict births? | `trends_births.py` | Small but real at 5–7 months (r ≈ 0.13) | Weak |
| `unmet_need/` | What explains preventable hospital stays (3,061 counties)? | `unmet_need.py` | Social measures lift R² 0.21 → 0.29; doctor supply adds ~0 | Context |
| `utah/` | Does weather predict weekly Utah bed occupancy? | `utah_weather.py` | +1 to +4% (worse) | Drop |
| `common/` | Socrata download helper | `socrata_pull.py` | — | — |
