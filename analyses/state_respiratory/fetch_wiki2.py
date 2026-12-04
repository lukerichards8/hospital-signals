import requests, json, sys, time
out = json.load(open(sys.argv[1]))
arts = ["Pregnancy","Gender_reveal_party","Morning_sickness","Ovulation","Baby_shower","Croup","Gastroenteritis","Influenza_vaccine","Oseltamivir","Respiratory_syncytial_virus","Abortion","Prenatal_care","Asthma","Heat_stroke","Anxiety","Depression_(mood)","Suicide","Opioid_overdose","Naloxone","Fentanyl","Measles","Pertussis","Lyme_disease","Allergic_rhinitis","Pollen"]
H = {"User-Agent": "DaentraHackathonResearch/0.1 (research script)"}
for a in arts:
    if a in out: continue
    for attempt in range(4):
        r = requests.get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{a}/daily/20150701/20261130", headers=H, timeout=60)
        if r.status_code == 429: time.sleep(5*(attempt+1)); continue
        break
    if r.ok:
        out[a] = {i["timestamp"][:8]: i["views"] for i in r.json()["items"]}; print(a, len(out[a]))
    else: print(a, r.status_code)
    time.sleep(1.5)
json.dump(out, open(sys.argv[1], "w"))
