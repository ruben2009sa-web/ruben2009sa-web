import json, time, urllib.parse, urllib.request

VIEWBOX = "-3.6120,37.1870,37.1620"  # placeholder replaced below
VB = "-3.6120,37.1880,-3.5830,37.1620"   # left,top,right,bottom

Q = [
 ("plaza_nueva","Plaza Nueva, Granada"),("plaza_santa_ana","Plaza de Santa Ana, Granada"),
 ("carrera_darro","Carrera del Darro, Granada"),("paseo_tristes","Paseo del Padre Manjon, Granada"),
 ("gran_via","Gran Via de Colon, Granada"),("reyes_catolicos","Calle Reyes Catolicos, Granada"),
 ("plaza_isabel","Plaza Isabel la Catolica, Granada"),("pasiegas","Plaza de las Pasiegas, Granada"),
 ("catedral","Catedral de Granada"),("carrera_virgen","Carrera de la Virgen, Granada"),
 ("angel_ganivet","Calle Angel Ganivet, Granada"),("puerta_real","Puerta Real, Granada"),
 ("mesones","Calle Mesones, Granada"),("marques_gerona","Calle Marques de Gerona, Granada"),
 ("carcel_baja","Calle Carcel Baja, Granada"),("mariana_pineda","Plaza Mariana Pineda, Granada"),
 ("campillo","Plaza del Campillo, Granada"),("bibataubin","Plaza de Bibataubin, Granada"),
 ("san_pedro","Iglesia de San Pedro y San Pablo, Granada"),
 ("angustias","Basilica de las Angustias, Granada"),
 ("rio_darro","Rio Darro, Granada"),("calle_elvira","Calle Elvira, Granada"),
 ("plaza_carmen","Plaza del Carmen, Granada"),("calle_navas","Calle Navas, Granada"),
 ("acera_darro","Acera del Darro, Granada"),("pavaneras","Calle Pavaneras, Granada"),
 ("oficios","Calle Oficios, Granada"),("romanilla","Plaza de la Romanilla, Granada"),
 ("san_jeronimo","Calle San Jeronimo, Granada"),("carcel_alta","Calle Carcel Alta, Granada"),
 ("fuente_batallas","Fuente de las Batallas, Granada"),("alhondiga","Calle Alhondiga, Granada"),
 ("capilla_real","Capilla Real de Granada"),("sagrario","Iglesia del Sagrario, Granada"),
 ("madraza","Palacio de la Madraza, Granada"),("ayuntamiento","Ayuntamiento de Granada"),
 ("tendillas","Calle Tendillas de Santa Paula, Granada"),("zacatin","Calle Zacatin, Granada"),
 ("alcaiceria","Calle Alcaiceria, Granada"),("colcha","Calle Colcha, Granada"),
]
BASE = "https://nominatim.openstreetmap.org/search?"
out = {}
for key, q in Q:
    url = BASE + urllib.parse.urlencode({"q": q, "format":"jsonv2", "limit":8,
        "polygon_geojson":1, "viewbox":VB, "bounded":1})
    req = urllib.request.Request(url, headers={"User-Agent":"GranadaSemanaSantaSceneBuilder/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r: data = json.load(r)
        out[key] = data
        print(f"OK   {key:18s} n={len(data)} {[ (d.get('geojson',{}).get('type'), d.get('name')) for d in data[:3] ]}")
    except Exception as e:
        print(f"FAIL {key:18s} {e}")
    time.sleep(1.2)
json.dump(out, open("osm/nominatim_centre.json","w"))
print("saved")
