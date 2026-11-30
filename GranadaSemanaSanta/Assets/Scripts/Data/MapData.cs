using System.Collections.Generic;
using UnityEngine;
using Granada.Util;

namespace Granada.Data
{
    public class StreetData
    {
        public string Id;
        public string Name;
        public float Width;
        public List<Vector2> Points = new List<Vector2>();
    }

    public class AreaData
    {
        public string Id;
        public string Name;
        public string Kind;
        public float Height;
        public List<Vector2> Points = new List<Vector2>();
    }

    public class RouteSegment
    {
        public string Name;
        public ProcessionPhase Phase;
        public int Start;
        public int End;
    }

    public enum ProcessionPhase
    {
        Salida,
        Ida,
        CarreraOficial,
        Catedral,
        Regreso,
        Entrada
    }

    /// <summary>
    /// The Granada street data, derived from OpenStreetMap (ODbL) and projected to local
    /// metres with Plaza Nueva at the origin. X points east, Z points north — Unity world
    /// units are metres, so one unit on the map is one metre on the ground.
    /// </summary>
    public class MapData
    {
        public double Lat0, Lon0, MetresPerDegLat, MetresPerDegLon;
        public float RouteLength;
        public string Source = "OpenStreetMap";

        public readonly List<StreetData> Streets = new List<StreetData>();
        public readonly List<AreaData> Plazas = new List<AreaData>();
        public readonly List<AreaData> Landmarks = new List<AreaData>();
        public readonly List<List<Vector2>> River = new List<List<Vector2>>();
        public readonly List<Vector2> Route = new List<Vector2>();
        public readonly List<RouteSegment> Segments = new List<RouteSegment>();
        public readonly Dictionary<string, Vector2> Pois = new Dictionary<string, Vector2>();

        public const string ResourceName = "granada_map";

        public static MapData Load()
        {
            var asset = Resources.Load<TextAsset>(ResourceName);
            if (asset == null)
            {
                Debug.LogError("[Granada] No se encuentra Resources/" + ResourceName +
                               ".json — el mapa de Granada no se puede construir.");
                return null;
            }
            return Parse(asset.text);
        }

        public static MapData Parse(string json)
        {
            var root = JsonValue.Parse(json);
            var map = new MapData();

            var meta = root["meta"];
            if (meta != null)
            {
                map.Lat0 = meta["lat0"] != null ? meta["lat0"].Number : 37.1768217;
                map.Lon0 = meta["lon0"] != null ? meta["lon0"].Number : -3.5960053;
                map.MetresPerDegLat = meta["m_per_deg_lat"] != null ? meta["m_per_deg_lat"].Number : 110900.0;
                map.MetresPerDegLon = meta["m_per_deg_lon"] != null ? meta["m_per_deg_lon"].Number : 88800.0;
                map.RouteLength = meta["route_length_m"] != null ? meta["route_length_m"].AsFloat() : 0f;
                if (meta["source"] != null) map.Source = meta["source"].AsString(map.Source);
            }

            var streets = root["streets"];
            if (streets != null)
            {
                for (int i = 0; i < streets.Count; i++)
                {
                    var s = streets[i];
                    var street = new StreetData
                    {
                        Id = s["id"].AsString(),
                        Name = s["name"].AsString(),
                        Width = s["width"].AsFloat(8f)
                    };
                    ReadPoints(s["points"], street.Points);
                    if (street.Points.Count >= 2) map.Streets.Add(street);
                }
            }

            ReadAreas(root["plazas"], map.Plazas, "plaza");
            ReadAreas(root["landmarks"], map.Landmarks, "landmark");

            var river = root["river"];
            if (river != null)
            {
                for (int i = 0; i < river.Count; i++)
                {
                    var chain = new List<Vector2>();
                    ReadPoints(river[i], chain);
                    if (chain.Count >= 2) map.River.Add(chain);
                }
            }

            var route = root["route"];
            if (route != null)
            {
                ReadPoints(route["points"], map.Route);
                var segs = route["segments"];
                if (segs != null)
                {
                    for (int i = 0; i < segs.Count; i++)
                    {
                        var s = segs[i];
                        map.Segments.Add(new RouteSegment
                        {
                            Name = s["name"].AsString(),
                            Phase = ParsePhase(s["phase"].AsString()),
                            Start = s["start"].AsInt(),
                            End = s["end"].AsInt()
                        });
                    }
                }
            }

            var pois = root["pois"];
            if (pois != null && pois.Object != null)
            {
                foreach (var kv in pois.Object)
                {
                    if (kv.Value.Count >= 2)
                        map.Pois[kv.Key] = new Vector2(kv.Value[0].AsFloat(), kv.Value[1].AsFloat());
                }
            }

            return map;
        }

        static void ReadAreas(JsonValue arr, List<AreaData> into, string defaultKind)
        {
            if (arr == null) return;
            for (int i = 0; i < arr.Count; i++)
            {
                var a = arr[i];
                var area = new AreaData
                {
                    Id = a["id"].AsString(),
                    Name = a["name"].AsString(),
                    Kind = a["kind"] != null ? a["kind"].AsString(defaultKind) : defaultKind,
                    Height = a["height"] != null ? a["height"].AsFloat(0f) : 0f
                };
                ReadPoints(a["points"], area.Points);
                if (area.Points.Count >= 3) into.Add(area);
            }
        }

        static void ReadPoints(JsonValue arr, List<Vector2> into)
        {
            if (arr == null) return;
            for (int i = 0; i < arr.Count; i++)
            {
                var p = arr[i];
                if (p.Count >= 2) into.Add(new Vector2(p[0].AsFloat(), p[1].AsFloat()));
            }
        }

        static ProcessionPhase ParsePhase(string s)
        {
            switch (s)
            {
                case "salida": return ProcessionPhase.Salida;
                case "ida": return ProcessionPhase.Ida;
                case "carrera_oficial": return ProcessionPhase.CarreraOficial;
                case "catedral": return ProcessionPhase.Catedral;
                case "regreso": return ProcessionPhase.Regreso;
                case "entrada": return ProcessionPhase.Entrada;
            }
            return ProcessionPhase.Ida;
        }

        // ------------------------------------------------------------------ queries

        public Vector2 Poi(string key, Vector2 fallback = default(Vector2))
        {
            Vector2 v;
            return Pois.TryGetValue(key, out v) ? v : fallback;
        }

        public AreaData Landmark(string id)
        {
            for (int i = 0; i < Landmarks.Count; i++)
                if (Landmarks[i].Id == id) return Landmarks[i];
            return null;
        }

        public AreaData Plaza(string id)
        {
            for (int i = 0; i < Plazas.Count; i++)
                if (Plazas[i].Id == id) return Plazas[i];
            return null;
        }

        /// <summary>Name of the street the procession is on at a given route index.</summary>
        public string SegmentNameAt(int routeIndex)
        {
            for (int i = 0; i < Segments.Count; i++)
                if (routeIndex >= Segments[i].Start && routeIndex <= Segments[i].End)
                    return Segments[i].Name;
            // fall back to the last segment that started before this point
            string last = "Granada";
            for (int i = 0; i < Segments.Count; i++)
                if (Segments[i].Start <= routeIndex) last = Segments[i].Name;
            return last;
        }

        public ProcessionPhase PhaseAt(int routeIndex)
        {
            ProcessionPhase phase = ProcessionPhase.Salida;
            for (int i = 0; i < Segments.Count; i++)
                if (Segments[i].Start <= routeIndex) phase = Segments[i].Phase;
            return phase;
        }

        /// <summary>Total length of the route in metres.</summary>
        public float ComputeRouteLength()
        {
            float total = 0f;
            for (int i = 0; i < Route.Count - 1; i++) total += Vector2.Distance(Route[i], Route[i + 1]);
            return total;
        }
    }
}
