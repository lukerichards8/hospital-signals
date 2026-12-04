import glob, os, re, shutil, sys, csv, collections
src=os.path.expanduser("~/Downloads"); dst=sys.argv[1]; seen=collections.Counter()
for f in sorted(glob.glob(os.path.join(src,"multiTimeline*.csv"))+glob.glob(os.path.join(src,"geoMap*.csv"))):
    lines=open(f, encoding="utf-8-sig").read().splitlines()
    hdr=lines[2] if len(lines)>2 else ""
    kind="geo" if os.path.basename(f).startswith("geoMap") else "ts"
    m=re.search(r": \(([^)]+)\)", hdr); place=m.group(1) if m else "?"
    first=hdr.split(",")[1].split(":")[0] if "," in hdr else "?"
    batch="preg" if first in ("pregnancy test","am i pregnant","early pregnancy symptoms","morning sickness","gender reveal") else "resp" if first in ("flu symptoms","fever","cough","urgent care","tamiflu") else "other"
    gran=hdr.split(",")[0]
    if kind=="geo": name=f"{batch}_geo_{first.replace(' ','-')}"
    else: name=f"{batch}_{place.replace(' ','-')}_{'monthly' if gran=='Month' else 'weekly'}"
    seen[name]+=1
    if seen[name]>1: name+=f"_dup{seen[name]}"
    shutil.copy(f, os.path.join(dst, name+".csv")); print(os.path.basename(f),"->",name)
