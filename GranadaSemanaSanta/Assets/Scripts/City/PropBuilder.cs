using System.Collections.Generic;
using UnityEngine;
using Granada.Core;
using Granada.Data;
using Granada.Util;

namespace Granada.City
{
    /// <summary>
    /// Street furniture: the lamps that light a Holy Week night, the plane trees of the
    /// boulevards, and the chairs, barriers and grandstand that turn the Carrera Oficial
    /// into the formal stretch of the route.
    /// </summary>
    public static class PropBuilder
    {
        public static void BuildAll(MapData map, Transform parent, MaterialLibrary mats,
                                    Occupancy occ, List<Vector2> routeSamples, GameConfig cfg,
                                    CityResult result, RouteTracker route)
        {
            var rnd = new Rnd(0x5A17A);
            BuildLamps(map, parent, mats, cfg, result, route, rnd);
            BuildTrees(map, parent, mats, occ, routeSamples, cfg, rnd);
            BuildCarreraOficial(map, parent, mats, cfg, route, rnd);
        }

        // ------------------------------------------------------------------- lamps

        static void BuildLamps(MapData map, Transform parent, MaterialLibrary mats, GameConfig cfg,
                               CityResult result, RouteTracker route, Rnd rnd)
        {
            var posts = new MeshChunker("Farolas", parent, mats.City, 30000, false, false);
            var glass = new MeshChunker("Farolas_Luz", parent, mats.Emissive, 20000, false, false);

            int side = 1;
            for (float d = 6f; d < route.TotalLength; d += 21f)
            {
                Vector2 p = route.PositionAt(d);
                Vector2 dir = route.DirectionAt(d);
                Vector2 nrm = new Vector2(-dir.y, dir.x) * side;
                side = -side;

                Vector2 at = p + nrm * 4.6f;
                Vector3 b = new Vector3(at.x, 0f, at.y);

                posts.Builder.AddCylinder(b, 0.09f, 4.1f, 6, Palette.LampPost);
                posts.Builder.AddBox(b + Vector3.up * 4.35f, new Vector3(0.42f, 0.5f, 0.42f),
                                     Palette.LampPost);
                glass.Builder.AddBox(b + Vector3.up * 4.12f, new Vector3(0.3f, 0.34f, 0.3f),
                                     Palette.LampGlass);

                result.LampPositions.Add(b + Vector3.up * 4.1f);
                posts.MaybeFlush();
                glass.MaybeFlush();
            }
            posts.Flush();
            glass.Flush();
        }

        // ------------------------------------------------------------------- trees

        static void BuildTrees(MapData map, Transform parent, MaterialLibrary mats, Occupancy occ,
                               List<Vector2> routeSamples, GameConfig cfg, Rnd rnd)
        {
            var chunker = new MeshChunker("Arbolado", parent, mats.City, 36000, false, cfg.Shadows);

            // The boulevards: Carrera de la Virgen and Gran Vía are lined with trees.
            for (int i = 0; i < map.Streets.Count; i++)
            {
                var street = map.Streets[i];
                bool boulevard = street.Name.Contains("Carrera de la Virgen") ||
                                 street.Name.Contains("Gran V") ||
                                 street.Name.Contains("Ganivet");
                if (!boulevard) continue;
                if (!CityBuilder.NearRoute(street.Points[0], routeSamples, cfg.BuildRadius)) continue;

                for (int side = -1; side <= 1; side += 2)
                {
                    var path = CityBuilder.OffsetPolyline(street.Points, (street.Width * 0.5f + 2.4f) * side);
                    float len = BuildingBuilder.Length(path);
                    for (float d = 4f; d < len - 2f; d += rnd.Range(8f, 11f))
                        EmitTree(chunker.Builder, BuildingBuilder.PointAt(path, d), rnd);
                }
                chunker.MaybeFlush();
            }

            // A few in the squares, kept clear of the processional corridor.
            for (int i = 0; i < map.Plazas.Count; i++)
            {
                var plaza = map.Plazas[i];
                if (!CityBuilder.NearRoute(plaza.Points[0], routeSamples, cfg.BuildRadius)) continue;
                var inner = MeshBuilder.OffsetPolygon(plaza.Points, -4f);
                for (int k = 0; k < inner.Count; k += 2)
                {
                    if (occ.IsBlocked(inner[k])) continue;
                    EmitTree(chunker.Builder, inner[k], rnd);
                }
                chunker.MaybeFlush();
            }
            chunker.Flush();
        }

        static void EmitTree(MeshBuilder mb, Vector2 at, Rnd rnd)
        {
            float h = rnd.Range(4.5f, 7.5f);
            Vector3 b = new Vector3(at.x, 0f, at.y);
            mb.AddCylinder(b, rnd.Range(0.16f, 0.26f), h * 0.55f, 5, Palette.Trunk);
            Color leaf = Palette.Foliage * rnd.Range(0.85f, 1.2f);
            mb.AddCone(b + Vector3.up * (h * 0.45f), rnd.Range(1.5f, 2.4f), h * 0.4f, 6, leaf);
            mb.AddCone(b + Vector3.up * (h * 0.68f), rnd.Range(1.1f, 1.8f), h * 0.36f, 6, leaf * 0.9f);
        }

        // ------------------------------------------------------------------- carrera oficial

        static void BuildCarreraOficial(MapData map, Transform parent, MaterialLibrary mats,
                                        GameConfig cfg, RouteTracker route, Rnd rnd)
        {
            var chunker = new MeshChunker("CarreraOficial", parent, mats.City, 40000, false, false);

            for (int s = 0; s < map.Segments.Count; s++)
            {
                var seg = map.Segments[s];
                if (seg.Phase != ProcessionPhase.CarreraOficial) continue;

                float from = route.DistanceAtIndex(seg.Start);
                float to = route.DistanceAtIndex(seg.End);
                if (to - from < 6f) continue;

                bool tribuna = seg.Name.Contains("Ganivet");

                // Seating is emitted as continuous banks with a chair back every 60 cm:
                // from the street it reads as the packed rows of rented sillas it is, at a
                // small fraction of what modelling each chair separately would cost.
                for (float d = from; d < to; d += 0.6f)
                {
                    Vector2 p = route.PositionAt(d);
                    Vector2 dir = route.DirectionAt(d);
                    Vector2 n = new Vector2(-dir.y, dir.x);
                    Vector3 d3 = new Vector3(dir.x, 0f, dir.y);
                    Quaternion rot = Quaternion.LookRotation(d3, Vector3.up);
                    bool bench = Mathf.Repeat(d - from, 4f) < 0.6f;
                    bool post = Mathf.Repeat(d - from, 2.5f) < 0.6f;

                    for (int side = -1; side <= 1; side += 2)
                    {
                        Vector3 n3 = new Vector3(n.x, 0f, n.y) * side;

                        for (int row = 0; row < 2; row++)
                        {
                            Vector2 at = p + n * (side * (4.3f + row * 0.95f));
                            Vector3 seat = new Vector3(at.x, 0.44f, at.y);

                            // the seat itself, one box every four metres
                            if (bench)
                                chunker.Builder.AddBox(seat + d3 * 2f,
                                                       new Vector3(0.46f, 0.06f, 4f), rot,
                                                       Palette.ChairWood);
                            // a chair back, flat, every 60 cm
                            chunker.Builder.AddPanel(seat + Vector3.up * 0.26f + n3 * 0.19f,
                                                     d3, Vector3.up, 0.44f, 0.46f,
                                                     Palette.ChairWood * 0.88f);
                            // the legs, as one slim box per chair
                            if (bench)
                                chunker.Builder.AddBox(seat + d3 * 2f + Vector3.down * 0.22f,
                                                       new Vector3(0.40f, 0.44f, 4f) * 0.98f, rot,
                                                       Palette.ChairWood * 0.55f);
                        }

                        // the barrier that keeps the street clear
                        if (post)
                        {
                            Vector2 bar = p + n * (side * 3.6f);
                            chunker.Builder.AddBox(new Vector3(bar.x, 0.55f, bar.y),
                                                   new Vector3(0.07f, 1.1f, 2.4f), rot,
                                                   Palette.Barrier);
                        }
                    }
                    chunker.MaybeFlush();
                }

                if (tribuna) EmitTribuna(chunker.Builder, route, from, to);
            }
            chunker.Flush();
        }

        /// <summary>The Tribuna Oficial, the covered grandstand on Calle Ángel Ganivet.</summary>
        static void EmitTribuna(MeshBuilder mb, RouteTracker route, float from, float to)
        {
            float mid = (from + to) * 0.5f;
            float length = Mathf.Min(34f, (to - from) * 0.6f);
            Vector2 c = route.PositionAt(mid);
            Vector2 dir = route.DirectionAt(mid);
            Vector2 n = new Vector2(-dir.y, dir.x);
            Quaternion rot = Quaternion.LookRotation(new Vector3(dir.x, 0f, dir.y), Vector3.up);

            Vector2 basePos = c + n * 8.5f;
            Vector3 b = new Vector3(basePos.x, 0f, basePos.y);

            // stepped seating
            for (int row = 0; row < 6; row++)
            {
                float y = 0.45f + row * 0.45f;
                float off = -3.2f + row * 0.85f;
                mb.AddBox(b + Vector3.up * (y * 0.5f) + rot * new Vector3(0f, 0f, off),
                          new Vector3(length, y, 0.85f), rot, Palette.PlazaStone * 0.9f);
                mb.AddBox(b + Vector3.up * (y + 0.22f) + rot * new Vector3(0f, 0f, off),
                          new Vector3(length, 0.06f, 0.8f), rot, Palette.ChairWood);
            }
            // canopy on posts
            for (int i = -1; i <= 1; i += 2)
            {
                mb.AddBox(b + Vector3.up * 2.6f + rot * new Vector3(i * length * 0.47f, 0f, -3.4f),
                          new Vector3(0.18f, 5.2f, 0.18f), rot, Palette.Metal);
                mb.AddBox(b + Vector3.up * 2.6f + rot * new Vector3(i * length * 0.47f, 0f, 2.2f),
                          new Vector3(0.18f, 5.2f, 0.18f), rot, Palette.Metal);
            }
            mb.AddBox(b + Vector3.up * 5.3f + rot * new Vector3(0f, 0f, -0.6f),
                      new Vector3(length + 1.2f, 0.22f, 6.6f), rot, Palette.PalioVelvet * 0.8f);
        }
    }
}
