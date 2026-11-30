import json, time, urllib.parse, urllib.request
VB = "-3.6200,37.1920,-3.5800,37.1600"
Q = [("gran_via","Gran Via de Colon, Granada, Granada"),
     ("gran_via2","Calle Gran Via de Colon, Granada"),
     ("marques_gerona","Calle Marques de Gerona, Granada, Granada"),
     ("angel_ganivet","Calle Angel Ganivet, Granada, Granada"),
     ("carrera_virgen","Carrera de la Virgen, Granada, Granada"),
     ("mesones","Calle Mesones, Granada, Granada"),
     ("reyes_catolicos","Calle Reyes Catolicos, Granada, Granada"),
     ("carcel_baja","Calle Carcel Baja, Granada, Granada"),
     ("carrera_darro","Carrera del Darro, Granada, Granada")]
out = json.load(open("osm/nominatim_centre.json"))
for key,q in Q:
    for a in range(5):
        url="https://nominatim.openstreetmap.org/search?"+urllib.parse.urlencode(
            {"q":q,"format":"jsonv2","limit":30,"polygon_geojson":1,"viewbox":VB,"bounded":1})
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"GranadaSemanaSantaSceneBuilder/1.0"})
            with urllib.request.urlopen(req,timeout=45) as r: data=json.load(r)
            prev=out.get(key,[]); seen={d.get("osm_id") for d in prev}
            out[key]=prev+[d for d in data if d.get("osm_id") not in seen]
            print(f"OK {key:16s} new={len(data)} total={len(out[key])}")
            break
        except Exception as e:
            print("retry",key,e); time.sleep(10)
    time.sleep(5)
json.dump(out,open("osm/nominatim_centre.json","w")); print("saved")
