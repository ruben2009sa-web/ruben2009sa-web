import json, math
S = json.load(open("osm/stage1.json"))
streets, plazas, landmarks = S["streets"], S["plazas"], S["landmarks"]
pc, lc = S["pcent"], S["lcent"]

def chains(key):
    return [[tuple(p) for p in s["points"]] for s in streets if s["id"].startswith(key+"_")]

def ring(idlist, coll):
    for e in coll:
        if e["id"] in idlist: return [tuple(p) for p in e["points"]]
    return None

def nearest_on_ring(r, target):
    return min(r, key=lambda p: math.dist(p, target))

cat_ring = ring({"catedral"}, landmarks)
sp_ring  = ring({"san_pedro"}, landmarks)
P_PASIEGAS = tuple(pc["pasiegas"])
P_CATEDRAL_DOOR = nearest_on_ring(cat_ring, P_PASIEGAS)
# church door: the facade point of San Pedro closest to Carrera del Darro
darro_pts = [p for c in chains("carrera_darro") for p in c]
P_DARRO_NE = min(darro_pts, key=lambda p: math.dist(p, tuple(lc["san_pedro"])))
P_SP_DOOR = nearest_on_ring(sp_ring, P_DARRO_NE)

A = {
 "SP_DOOR":P_SP_DOOR, "DARRO_NE":P_DARRO_NE, "DARRO_SW":(90.0,63.9), "SANTA_ANA":tuple(pc["plaza_santa_ana"]),
 "NUEVA":tuple(pc["plaza_nueva"]), "RC_NE":(-33.7,-39.6), "ISABEL":tuple(pc["plaza_isabel"]),
 "RC_SW":(-308.0,-351.0), "PUERTA_REAL":tuple(pc["puerta_real"]), "BATALLAS":tuple(pc["fuente_batallas"]),
 "ACERA":(-217.0,-613.0), "CV_SUR":(3.1,-798.4), "CV_NORTE":(-203.0,-573.5),
 "BIBA":(-152.8,-559.6), "CAMPILLO":tuple(pc["campillo"]), "MARIANA":tuple(pc["mariana_pineda"]),
 "GANIVET_SE":(-125.3,-463.6), "GANIVET_NW":(-296.9,-374.3), "MESONES_SE":(-328.9,-345.1),
 "MESONES_NW":(-460.3,-95.4), "GERONA_W":(-399.0,-113.4), "GERONA_E":(-357.2,-94.9),
 "PASIEGAS":P_PASIEGAS, "CAT_DOOR":P_CATEDRAL_DOOR,
 "CB_W":(-357.3,-40.8), "CB_E":(-254.1,37.9), "GV_N":(-170.2,-37.4),
}

# label, phase, street key (or None), from, to
LEGS = [
 ("Salida de San Pedro y San Pablo","salida",None,"SP_DOOR","DARRO_NE"),
 ("Carrera del Darro","ida","carrera_darro","DARRO_NE","DARRO_SW"),
 ("Carrera del Darro","ida","carrera_darro","DARRO_SW","SANTA_ANA"),
 ("Plaza de Santa Ana","ida",None,"SANTA_ANA","NUEVA"),
 ("Plaza Nueva","ida",None,"NUEVA","RC_NE"),
 ("Calle Reyes Catolicos","ida","reyes_catolicos","RC_NE","ISABEL"),
 ("Calle Reyes Catolicos","ida","reyes_catolicos","ISABEL","RC_SW"),
 ("Puerta Real","ida",None,"RC_SW","PUERTA_REAL"),
 ("Fuente de las Batallas","ida",None,"PUERTA_REAL","BATALLAS"),
 ("Acera del Darro","ida",None,"BATALLAS","ACERA"),
 ("Acera del Darro","ida",None,"ACERA","CV_SUR"),
 ("Carrera de la Virgen (palco de horas)","carrera_oficial","carrera_virgen","CV_SUR","CV_NORTE"),
 ("Plaza de Bibataubin","carrera_oficial","bibataubin","CV_NORTE","BIBA"),
 ("Plaza del Campillo","carrera_oficial","campillo","BIBA","CAMPILLO"),
 ("Plaza de Mariana Pineda","carrera_oficial","mariana_pineda","CAMPILLO","MARIANA"),
 ("Plaza de Mariana Pineda","carrera_oficial",None,"MARIANA","GANIVET_SE"),
 ("Calle Angel Ganivet (Tribuna Oficial)","carrera_oficial","angel_ganivet","GANIVET_SE","GANIVET_NW"),
 ("Puerta Real","carrera_oficial",None,"GANIVET_NW","MESONES_SE"),
 ("Calle Mesones","carrera_oficial","mesones","MESONES_SE","MESONES_NW"),
 ("Calle Marques de Gerona","carrera_oficial","marques_gerona","MESONES_NW","GERONA_W"),
 ("Calle Marques de Gerona","carrera_oficial","marques_gerona","GERONA_W","GERONA_E"),
 ("Plaza de las Pasiegas","carrera_oficial",None,"GERONA_E","PASIEGAS"),
 ("Catedral de Granada","catedral",None,"PASIEGAS","CAT_DOOR"),
 ("Salida de la Catedral","regreso",None,"CAT_DOOR","CB_W"),
 ("Calle Carcel Baja","regreso","carcel_baja","CB_W","CB_E"),
 ("Gran Via de Colon","regreso",None,"CB_E","GV_N"),
 ("Gran Via de Colon","regreso","gran_via","GV_N","ISABEL"),
 ("Calle Reyes Catolicos","regreso","reyes_catolicos","ISABEL","RC_NE"),
 ("Plaza Nueva","regreso",None,"RC_NE","NUEVA"),
 ("Plaza de Santa Ana","regreso",None,"NUEVA","SANTA_ANA"),
 ("Carrera del Darro","regreso","carrera_darro","SANTA_ANA","DARRO_SW"),
 ("Carrera del Darro","regreso","carrera_darro","DARRO_SW","DARRO_NE"),
 ("Carrera del Darro","regreso",None,"DARRO_NE","SP_DOOR"),
 ("Entrada en el templo","entrada",None,"SP_DOOR","SP_DOOR"),
]

def leg_points(key, a, b):
    if key is None: return []
    pts = [p for c in chains(key) for p in c]
    ax, az = a; bx, bz = b
    dx, dz = bx-ax, bz-az
    L = math.hypot(dx, dz)
    if L < 1e-6: return []
    ux, uz = dx/L, dz/L
    sel = []
    for p in pts:
        t = (p[0]-ax)*ux + (p[1]-az)*uz
        lat = abs(-(p[0]-ax)*uz + (p[1]-az)*ux)
        if -4 <= t <= L+4 and lat < 45: sel.append((t, p))
    if not sel: return []
    sel.sort(key=lambda e: e[0])
    buckets = {}
    for t, p in sel:
        b = int(t // 6.0)
        buckets.setdefault(b, []).append(p)
    out = []
    for b in sorted(buckets):
        g = buckets[b]
        q = (sum(x for x, _ in g)/len(g), sum(z for _, z in g)/len(g))
        if not out or math.dist(q, out[-1]) > 2.0: out.append(q)
    return out

route, segs, gaps = [], [], []
for label, phase, key, an, bn in LEGS:
    a, b = A[an], A[bn]
    pts = [a] + leg_points(key, a, b) + [b]
    clean = [pts[0]]
    for p in pts[1:]:
        if math.dist(p, clean[-1]) > 1.0: clean.append(p)
    start = len(route)
    for p in clean:
        if route and math.dist(p, route[-1]) < 1.0: continue
        route.append(p)
    segs.append({"name":label,"phase":phase,"start":start,"end":max(start,len(route)-1)})
    for i in range(len(clean)-1):
        d = math.dist(clean[i], clean[i+1])
        if d > 80: gaps.append((label, round(d)))

def resample(poly, step=2.0):
    out=[poly[0]]; acc=0.0
    for i in range(len(poly)-1):
        a,b=poly[i],poly[i+1]; d=math.dist(a,b)
        if d<1e-9: continue
        n=int(d/step)
        for k in range(1,n+1):
            t=k*step/d; out.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
        acc+=d
    out.append(poly[-1]); return out, acc

def chaikin(poly, it=2):
    for _ in range(it):
        new=[poly[0]]
        for i in range(len(poly)-1):
            a,b=poly[i],poly[i+1]
            new.append((0.75*a[0]+0.25*b[0], 0.75*a[1]+0.25*b[1]))
            new.append((0.25*a[0]+0.75*b[0], 0.25*a[1]+0.75*b[1]))
        new.append(poly[-1]); poly=new
    return poly

# keep segment index mapping: compute cumulative distance of original markers
cum=[0.0]
for i in range(len(route)-1): cum.append(cum[-1]+math.dist(route[i],route[i+1]))
total=cum[-1]
smooth = chaikin(route, 2)
final, _ = resample(smooth, 2.0)
fcum=[0.0]
for i in range(len(final)-1): fcum.append(fcum[-1]+math.dist(final[i],final[i+1]))
ftotal=fcum[-1]
def remap(idx):
    target = (cum[min(idx,len(cum)-1)]/total)*ftotal if total>0 else 0
    lo,hi=0,len(fcum)-1
    while lo<hi:
        mid=(lo+hi)//2
        if fcum[mid]<target: lo=mid+1
        else: hi=mid
    return lo
for s in segs: s["start"],s["end"]=remap(s["start"]),remap(s["end"])

print(f"route: {len(final)} pts, {ftotal:.0f} m total")
for s in segs: print(f"   [{s['phase']:15s}] {s['name'][:40]:42s} idx {s['start']:5d}-{s['end']:5d}")
print("\ninterpolated gaps >80m (no OSM centreline available):")
for g in sorted(set(gaps), key=lambda x:-x[1]): print("   ",g[0],g[1],"m")

json.dump({"meta":{"lat0":S["LAT0"],"lon0":S["LON0"],"m_per_deg_lat":S["MLAT"],"m_per_deg_lon":S["MLON"],
                   "source":"OpenStreetMap via Nominatim (ODbL)","route_length_m":round(ftotal,1)},
           "streets":streets,"plazas":plazas,"landmarks":landmarks,"river":S["river"],
           "route":{"points":[[round(p[0],2),round(p[1],2)] for p in final],"segments":segs},
           "pois":{k:[round(v[0],2),round(v[1],2)] for k,v in A.items()}},
          open("osm/granada_map.json","w"), separators=(",",":"))
import os; print("\nwrote osm/granada_map.json", os.path.getsize("osm/granada_map.json"), "bytes")
