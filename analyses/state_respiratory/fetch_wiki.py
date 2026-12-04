import requests, json, sys, time
arts = ["Influenza","Common_cold","Human_orthopneumovirus","COVID-19","Norovirus","Streptococcal_pharyngitis","Fever","Cough","Bronchiolitis","Pneumonia","Pregnancy_test","Pregnancy","Gender_reveal_party","Morning_sickness","Ovulation","Baby_shower","Croup","Gastroenteritis","Influenza_vaccine","Tamiflu","Oseltamivir"]
out = {}
H = {"User-Agent": "DaentraHackathonResearch/0.1"}
for a in arts:
    u = f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{a}/daily/20150701/20261130"
    r = requests.get(u, headers=H, timeout=60)
    if r.ok:
        out[a] = {i["timestamp"][:8]: i["views"] for i in r.json()["items"]}
        print(a, len(out[a]))
    else:
        print(a, r.status_code)
    time.sleep(0.3)
json.dump(out, open(sys.argv[1], "w"))
