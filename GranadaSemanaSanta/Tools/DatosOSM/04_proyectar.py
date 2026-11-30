import json, math, unicodedata

RAW = json.load(open("osm/nominatim_centre.json"))
LAT0, LON0 = 37.1768217, -3.5960053
MLAT = 111132.92 - 559.82*math.cos(2*math.radians(LAT0)) + 1.175*math.cos(4*math.radians(LAT0))
MLON = 111412.84*math.cos(math.radians(LAT0)) - 93.5*math.cos(3*math.radians(LAT0))
def proj(lon, lat): return ((lon-LON0)*MLON, (lat-LAT0)*MLAT)
def nrm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))

def geoms(key, want, types):
    res = []
    for e in RAW.get(key, []):
        if nrm(want) not in nrm(e.get("name","")): continue
        g = e.get("geojson") or {}
        t = g.get("type")
        if t not in types: continue
        if t == "LineString": res.append([proj(*c) for c in g["coordinates"]])
        elif t == "MultiLineString": res += [[proj(*c) for c in l] for l in g["coordinates"]]
        elif t == "Polygon": res.append([proj(*c) for c in g["coordinates"][0]])
        elif t == "MultiPolygon": res += [[proj(*c) for c in p[0]] for p in g["coordinates"]]
    return [r for r in res if len(r) >= 2 and max(abs(p[0]) for p in r) < 2500 and max(abs(p[1]) for p in r) < 2500]

LINES = ("LineString","MultiLineString")
POLYS = ("Polygon","MultiPolygon")

def cen(ring): return (sum(p[0] for p in ring)/len(ring), sum(p[1] for p in ring)/len(ring))
def biggest(rings):
    def area(r):
        a = 0.0
        for i in range(len(r)): a += r[i][0]*r[(i+1)%len(r)][1] - r[(i+1)%len(r)][0]*r[i][1]
        return abs(a)/2
    return max(rings, key=area) if rings else None

# ---------- streets ----------
STREETS = {
 "carrera_darro":("Carrera del Darro",7.5),"paseo_tristes":("Padre Manj",10.0),
 "reyes_catolicos":("Reyes Cat",17.0),"gran_via":("Gran V",23.0),
 "carrera_virgen":("Carrera de la Virgen",27.0),"angel_ganivet":("Ganivet",15.0),
 "mesones":("Mesones",8.5),"marques_gerona":("Gerona",10.0),"carcel_baja":("Baja",9.0),
 "carcel_alta":("Alta",7.0),"bibataubin":("Bibataub",20.0),"plaza_isabel":("Isabel",24.0),
 "plaza_santa_ana":("Santa Ana",14.0),"campillo":("Campillo",18.0),"mariana_pineda":("Mariana Pineda",20.0),
 "calle_elvira":("Elvira",7.0),"calle_navas":("Navas",6.5),"pavaneras":("Pavaneras",11.0),
 "oficios":("Oficios",7.0),"san_jeronimo":("San Jer",9.0),"alhondiga":("Alh",7.0),
 "tendillas":("Tendillas",7.0),"zacatin":("Zacat",6.0),"alcaiceria":("Alcaicer",4.5),
 "colcha":("Colcha",6.0),"gomerez":("Gom",8.0),"romanilla":("Romanilla",16.0),
 "plaza_trinidad":("Trinidad",18.0),"plaza_nueva":("Plaza Nueva",20.0),
}
streets, chains_by_key = [], {}
for k,(want,w) in STREETS.items():
    ch = geoms(k, want, LINES)
    chains_by_key[k] = ch
    for i,c in enumerate(ch):
        streets.append({"id":f"{k}_{i}","name":want,"width":w,
                        "points":[[round(p[0],2),round(p[1],2)] for p in c]})

# ---------- plazas / landmarks ----------
PLAZAS = {"plaza_nueva":"Plaza Nueva","plaza_santa_ana":"Santa Ana","pasiegas":"Pasiegas",
          "puerta_real":"Puerta Real","mariana_pineda":"Mariana Pineda","campillo":"Campillo",
          "plaza_isabel":"Isabel","romanilla":"Romanilla","plaza_carmen":"Carmen",
          "fuente_batallas":"Batallas","plaza_trinidad":"Trinidad","paseo_tristes":"Tristes",
          "carrera_virgen":"Carrera de la Virgen"}
plazas, pcent = [], {}
for k,want in PLAZAS.items():
    rings = geoms(k, want, POLYS)
    b = biggest(rings)
    if b:
        pcent[k] = cen(b)
        plazas.append({"id":k,"name":want,"points":[[round(p[0],2),round(p[1],2)] for p in b]})

LAND = {"catedral":("Catedral","cathedral",42.0),"san_pedro":("San Pedro","church",24.0),
        "capilla_real":("Capilla Real","church",26.0),"sagrario":("Sagrario","church",22.0),
        "madraza":("Madraza","civic",16.0)}
landmarks, lcent = [], {}
for k,(want,kind,h) in LAND.items():
    b = biggest(geoms(k, want, POLYS))
    if b:
        lcent[k] = cen(b)
        landmarks.append({"id":k,"name":want,"kind":kind,"height":h,
                          "points":[[round(p[0],2),round(p[1],2)] for p in b]})

river = geoms("rio_darro","Darro",LINES)

print("--- anchors (x east, z north, metres from Plaza Nueva) ---")
for k,v in sorted(pcent.items()): print(f"  plaza  {k:18s} {v[0]:8.1f} {v[1]:8.1f}")
for k,v in sorted(lcent.items()): print(f"  land   {k:18s} {v[0]:8.1f} {v[1]:8.1f}")
json.dump({"MLAT":MLAT,"MLON":MLON,"LAT0":LAT0,"LON0":LON0,"streets":streets,
           "plazas":plazas,"landmarks":landmarks,
           "river":[[[round(p[0],2),round(p[1],2)] for p in c] for c in river],
           "pcent":{k:list(v) for k,v in pcent.items()},
           "lcent":{k:list(v) for k,v in lcent.items()}},
          open("osm/stage1.json","w"))
print("\nstreets:",len(streets)," plazas:",len(plazas)," landmarks:",len(landmarks)," river chains:",len(river))
