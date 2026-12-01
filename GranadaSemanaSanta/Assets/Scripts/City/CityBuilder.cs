using System.Collections.Generic;
using UnityEngine;
using Granada.Core;
using Granada.Data;
using Granada.Util;

namespace Granada.City
{
    public class CityResult
    {
        public GameObject Root;
        public Occupancy Occupancy;
        public List<Vector3> LampPositions = new List<Vector3>();
        public ChurchBuild Church;
        public GameObject Cathedral;
    }

    /// <summary>
    /// Builds the 3D city from the real Granada street data. Roadways, pavements, plazas
    /// and the Darro follow the OpenStreetMap geometry exactly; the blocks of housing
    /// between them are generated to fit the gaps those real streets leave.
    /// </summary>
    public static class CityBuilder
    {
        public static CityResult Build(MapData map, MaterialLibrary mats, GameConfig cfg,
                                       RouteTracker route)
        {
            var result = new CityResult();
            var root = new GameObject("Granada");
            result.Root = root;

            Vector2 min, max;
            ComputeBounds(map, out min, out max);
            var occ = new Occupancy(min, max);
            result.Occupancy = occ;

            // Route samples used for the "is this near the procession?" test.
            var routeSamples = new List<Vector2>();
            for (float d = 0f; d <= route.TotalLength; d += 12f) routeSamples.Add(route.PositionAt(d));

            BuildGround(root.transform, mats, min, max);
            BuildRiver(map, root.transform, mats, occ);
            BuildPlazas(map, root.transform, mats, occ, routeSamples, cfg);
            BuildStreets(map, root.transform, mats, occ, routeSamples, cfg, result);

            // Monuments are placed on their real footprints and must claim their ground
            // before any procedural block is allowed to grow.
            result.Church = LandmarkBuilder.BuildAll(map, root.transform, mats, occ,
                                                     out result.Cathedral, cfg.Shadows);

            if (cfg.GenerateBuildings)
                BuildingBuilder.BuildBlocks(map, root.transform, mats, occ, routeSamples, cfg);

            // Nothing generated may close a street the real city keeps open — except the
            // church portal, which the paso has to negotiate properly.
            Vector2 doorXZ = result.Church != null
                ? new Vector2(result.Church.DoorPosition.x, result.Church.DoorPosition.z)
                : new Vector2(float.MaxValue, float.MaxValue);
            occ.ClearSolidCorridor(map.Route, 2.1f, doorXZ, 7f);

            if (cfg.GenerateProps)
                PropBuilder.BuildAll(map, root.transform, mats, occ, routeSamples, cfg, result, route);

            return result;
        }

        static void ComputeBounds(MapData map, out Vector2 min, out Vector2 max)
        {
            min = new Vector2(float.MaxValue, float.MaxValue);
            max = new Vector2(float.MinValue, float.MinValue);
            for (int i = 0; i < map.Streets.Count; i++) Expand(map.Streets[i].Points, ref min, ref max);
            for (int i = 0; i < map.Plazas.Count; i++) Expand(map.Plazas[i].Points, ref min, ref max);
            Expand(map.Route, ref min, ref max);
            if (min.x > max.x) { min = new Vector2(-500f, -900f); max = new Vector2(600f, 400f); }
        }

        static void Expand(List<Vector2> pts, ref Vector2 min, ref Vector2 max)
        {
            for (int i = 0; i < pts.Count; i++)
            {
                min.x = Mathf.Min(min.x, pts[i].x); min.y = Mathf.Min(min.y, pts[i].y);
                max.x = Mathf.Max(max.x, pts[i].x); max.y = Mathf.Max(max.y, pts[i].y);
            }
        }

        public static bool NearRoute(Vector2 p, List<Vector2> samples, float radius)
        {
            float r2 = radius * radius;
            for (int i = 0; i < samples.Count; i++)
                if ((samples[i] - p).sqrMagnitude < r2) return true;
            return false;
        }

        // ------------------------------------------------------------------- ground

        static void BuildGround(Transform parent, MaterialLibrary mats, Vector2 min, Vector2 max)
        {
            var mb = new MeshBuilder();
            Vector2 c = (min + max) * 0.5f;
            Vector2 s = (max - min) + new Vector2(600f, 600f);
            mb.AddQuad(new Vector3(c.x - s.x * 0.5f, -0.25f, c.y - s.y * 0.5f),
                       new Vector3(c.x + s.x * 0.5f, -0.25f, c.y - s.y * 0.5f),
                       new Vector3(c.x + s.x * 0.5f, -0.25f, c.y + s.y * 0.5f),
                       new Vector3(c.x - s.x * 0.5f, -0.25f, c.y + s.y * 0.5f),
                       Palette.CobbleDark * 0.7f);
            mb.ToGameObject("Suelo", parent, mats.City, false, false);
        }

        // ------------------------------------------------------------------- water

        static void BuildRiver(MapData map, Transform parent, MaterialLibrary mats, Occupancy occ)
        {
            if (map.River.Count == 0) return;
            var mb = new MeshBuilder();
            for (int i = 0; i < map.River.Count; i++)
            {
                var chain = map.River[i];
                mb.AddRibbon(chain, 4.5f, -2.2f, Palette.Water);
                // stone parapets either side, the ones the Carrera del Darro runs along
                for (int s = 0; s < chain.Count - 1; s++)
                {
                    Vector2 a = chain[s], b = chain[s + 1];
                    Vector2 dir = b - a;
                    if (dir.sqrMagnitude < 0.01f) continue;
                    dir.Normalize();
                    Vector2 n = new Vector2(-dir.y, dir.x);
                    for (int side = -1; side <= 1; side += 2)
                    {
                        Vector2 o = n * (5.0f * side);
                        var p0 = new Vector3(a.x + o.x, -2.2f, a.y + o.y);
                        var p1 = new Vector3(b.x + o.x, -2.2f, b.y + o.y);
                        mb.AddQuad(p0, p1, p1 + Vector3.up * 2.6f, p0 + Vector3.up * 2.6f,
                                   Palette.PlazaStone * 0.8f);
                    }
                }
                occ.BlockCorridor(chain, 6.5f);
            }
            mb.ToGameObject("Rio_Darro", parent, mats.City, false, false);
        }

        // ------------------------------------------------------------------- plazas

        static void BuildPlazas(MapData map, Transform parent, MaterialLibrary mats, Occupancy occ,
                                List<Vector2> routeSamples, GameConfig cfg)
        {
            var chunker = new MeshChunker("Plaza", parent, mats.City, 40000, false, false);
            for (int i = 0; i < map.Plazas.Count; i++)
            {
                var plaza = map.Plazas[i];
                if (!NearRoute(plaza.Points[0], routeSamples, cfg.BuildRadius + 120f)) continue;

                chunker.Builder.AddPolygon(plaza.Points, 0.06f, Palette.PlazaStone);
                // a slightly darker inset band, the way Granada's squares are paved
                var inner = MeshBuilder.OffsetPolygon(plaza.Points, -2.2f);
                if (inner.Count >= 3) chunker.Builder.AddPolygon(inner, 0.07f, Palette.PlazaStone * 0.88f);

                occ.BlockPolygon(plaza.Points);
                chunker.MaybeFlush();
            }
            chunker.Flush();
        }

        // ------------------------------------------------------------------- streets

        static void BuildStreets(MapData map, Transform parent, MaterialLibrary mats, Occupancy occ,
                                 List<Vector2> routeSamples, GameConfig cfg, CityResult result)
        {
            var chunker = new MeshChunker("Calle", parent, mats.City, 40000, false, false);

            for (int i = 0; i < map.Streets.Count; i++)
            {
                var street = map.Streets[i];
                if (!NearRoute(street.Points[0], routeSamples, cfg.BuildRadius + 140f) &&
                    !NearRoute(street.Points[street.Points.Count - 1], routeSamples, cfg.BuildRadius + 140f))
                    continue;

                float half = street.Width * 0.5f;
                bool narrow = street.Width <= 9f;   // the old town lanes are cobbled kerb to kerb
                Color road = narrow ? Palette.Cobble : Palette.Asphalt;

                chunker.Builder.AddRibbon(street.Points, half, 0.03f, road);

                if (!narrow)
                {
                    // pavements and kerbs on both sides
                    for (int side = -1; side <= 1; side += 2)
                    {
                        var offsetPath = OffsetPolyline(street.Points, (half + 1.5f) * side);
                        chunker.Builder.AddRibbon(offsetPath, 1.5f, 0.15f, Palette.Pavement);
                        var kerbPath = OffsetPolyline(street.Points, half * side);
                        chunker.Builder.AddRibbon(kerbPath, 0.22f, 0.16f, Palette.Kerb);
                    }
                }

                occ.BlockCorridor(street.Points, half + (narrow ? 1.0f : 3.2f));
                chunker.MaybeFlush();
            }

            // The processional route itself is always cleared, even where no OSM centreline
            // existed and the path was interpolated across a square.
            occ.BlockCorridor(map.Route, 4.0f);

            chunker.Flush();
        }

        /// <summary>Shifts a polyline sideways by a signed distance.</summary>
        public static List<Vector2> OffsetPolyline(List<Vector2> path, float distance)
        {
            var result = new List<Vector2>(path.Count);
            for (int i = 0; i < path.Count; i++)
            {
                Vector2 dir;
                if (i == 0) dir = path[1] - path[0];
                else if (i == path.Count - 1) dir = path[i] - path[i - 1];
                else dir = path[i + 1] - path[i - 1];

                if (dir.sqrMagnitude < 1e-6f) dir = Vector2.up;
                dir.Normalize();
                result.Add(path[i] + new Vector2(-dir.y, dir.x) * distance);
            }
            return result;
        }
    }
}
