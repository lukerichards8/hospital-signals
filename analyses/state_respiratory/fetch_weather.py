import requests, json, sys, time
# largest city per state (approx coords)
C = {"AL":(33.52,-86.80),"AK":(61.22,-149.90),"AZ":(33.45,-112.07),"AR":(34.75,-92.29),"CA":(34.05,-118.24),"CO":(39.74,-104.99),"CT":(41.76,-72.67),"DE":(39.74,-75.55),"DC":(38.90,-77.04),"FL":(25.76,-80.19),"GA":(33.75,-84.39),"HI":(21.31,-157.86),"ID":(43.62,-116.20),"IL":(41.88,-87.63),"IN":(39.77,-86.16),"IA":(41.59,-93.62),"KS":(37.69,-97.34),"KY":(38.25,-85.76),"LA":(29.95,-90.07),"ME":(43.66,-70.26),"MD":(39.29,-76.61),"MA":(42.36,-71.06),"MI":(42.33,-83.05),"MN":(44.98,-93.27),"MS":(32.30,-90.18),"MO":(39.10,-94.58),"MT":(45.78,-108.50),"NE":(41.26,-95.93),"NV":(36.17,-115.14),"NH":(42.99,-71.46),"NJ":(40.74,-74.17),"NM":(35.08,-106.65),"NY":(40.71,-74.01),"NC":(35.23,-80.84),"ND":(46.88,-96.79),"OH":(39.96,-83.00),"OK":(35.47,-97.52),"OR":(45.52,-122.68),"PA":(39.95,-75.17),"RI":(41.82,-71.41),"SC":(34.00,-81.03),"SD":(43.55,-96.73),"TN":(36.16,-86.78),"TX":(29.76,-95.37),"UT":(40.76,-111.89),"VT":(44.48,-73.21),"VA":(36.85,-75.98),"WA":(47.61,-122.33),"WV":(38.35,-81.63),"WI":(43.04,-87.91),"WY":(41.14,-104.82)}
out={}
for st,(la,lo) in C.items():
    for a in range(5):
        r = requests.get("https://archive-api.open-meteo.com/v1/archive", params={"latitude":la,"longitude":lo,"start_date":"2010-01-01","end_date":"2026-11-25","daily":"temperature_2m_mean,relative_humidity_2m_mean,dew_point_2m_mean,precipitation_sum","timezone":"America/New_York"}, timeout=120)
        if r.status_code==429: time.sleep(20); continue
        break
    if r.ok: out[st]=r.json()["daily"]; print(st, len(out[st]["time"]), end="; ", flush=True)
    else: print(st, r.status_code, r.text[:100])
    time.sleep(2)
json.dump(out, open(sys.argv[1],"w"))
