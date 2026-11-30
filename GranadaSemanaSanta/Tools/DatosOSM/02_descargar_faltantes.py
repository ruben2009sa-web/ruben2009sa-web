import json, time, urllib.parse, urllib.request
VB = "-3.6120,37.1880,-3.5830,37.1620"
Q = [("reyes_catolicos","Calle Reyes Catolicos, Granada"),
     ("plaza_isabel","Plaza Isabel la Catolica, Granada"),
     ("rio_darro","Rio Darro, Granada"),
     ("romanilla","Plaza de la Romanilla, Granada"),
     ("zacatin","Calle Zacatin, Granada"),
     ("angustias","Carrera de la Virgen Basilica Angustias, Granada"),
     ("gomerez","Cuesta de Gomerez, Granada"),
     ("plaza_trinidad","Plaza de la Trinidad, Granada")]
out = json.load(open("osm/nominatim_centre.json"))
for key, q in Q:
    for attempt in range(4):
        url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
            {"q":q,"format":"jsonv2","limit":8,"polygon_geojson":1,"viewbox":VB,"bounded":1})
        try:
            req = urllib.request.Request(url, headers={"User-Agent":"GranadaSemanaSantaSceneBuilder/1.0"})
            with urllib.request.urlopen(req, timeout=40) as r: data = json.load(r)
            out[key] = data
            print(f"OK   {key:16s} n={len(data)} {[(d.get('geojson',{}).get('type'), d.get('name')) for d in data[:3]]}")
            break
        except Exception as e:
            print(f"retry{attempt} {key}: {e}")
            time.sleep(8)
    time.sleep(4)
json.dump(out, open("osm/nominatim_centre.json","w"))
print("saved", len(out), "keys")
