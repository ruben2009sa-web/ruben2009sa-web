using System.Collections.Generic;
using UnityEngine;
using Granada.Core;
using Granada.Data;
using Granada.Util;
using Granada.Art;

namespace Granada.City
{
    /// <summary>
    /// Generates the blocks of housing that line Granada's real streets: four to six storeys,
    /// render and whitewash, shallow balconies with iron railings and a tiled roof. The
    /// footprints are fitted to the OpenStreetMap street network, so the alignment of every
    /// facade follows the real line of the street.
    /// </summary>
    public static class BuildingBuilder
    {
        /// <summary>Un tipo de fachada modelada en Blender, con sus medidas reales.</summary>
        struct Fachada
        {
            public string Nombre;
            public float Ancho;
            public float Fondo;
            public Fachada(string n, float a, float f) { Nombre = n; Ancho = a; Fondo = f; }
        }

        // Las medidas son las del modelo; cambiarlas aqui sin tocar el .blend
        // descuadraria las manzanas.
        static readonly Fachada[] Estrechas =
        {
            new Fachada("FachadaDarro", 9.0f, 11.0f),
            new Fachada("FachadaMirador", 10.0f, 12.0f),
        };
        static readonly Fachada[] Medias =
        {
            new Fachada("FachadaReyesCatolicos", 11.5f, 14.0f),
            new Fachada("FachadaMirador", 10.0f, 12.0f),
            new Fachada("FachadaDarro", 9.0f, 11.0f),
        };
        static readonly Fachada[] Anchas =
        {
            new Fachada("FachadaGranVia", 13.0f, 15.0f),
            new Fachada("FachadaReyesCatolicos", 11.5f, 14.0f),
        };

        static Fachada[] Repertorio(float anchoCalle)
        {
            if (anchoCalle >= 19f) return Anchas;
            if (anchoCalle >= 10f) return Medias;
            return Estrechas;
        }

        public static void BuildBlocks(MapData map, Transform parent, MaterialLibrary mats,
                                       Occupancy occ, List<Vector2> routeSamples, GameConfig cfg)
        {
            var rnd = new Rnd(0x5EDACA);   // fixed seed: the city must be identical on every device
            var chunker = new MeshChunker("Manzana", parent, mats.City, 14000, false, cfg.Shadows);

            // Longest streets first: they define the main facades, the lanes fill in after.
            var order = new List<StreetData>(map.Streets);
            order.Sort((a, b) => Length(b.Points).CompareTo(Length(a.Points)));

            for (int s = 0; s < order.Count; s++)
            {
                var street = order[s];
                if (!CityBuilder.NearRoute(street.Points[0], routeSamples, cfg.BuildRadius) &&
                    !CityBuilder.NearRoute(street.Points[street.Points.Count - 1], routeSamples, cfg.BuildRadius))
                    continue;

                bool narrow = street.Width <= 9f;
                float setback = street.Width * 0.5f + (narrow ? 0.6f : 3.4f);

                for (int side = -1; side <= 1; side += 2)
                    LineStreetSide(street, side, setback, chunker, occ, rnd, routeSamples,
                                   cfg, parent);
            }

            chunker.Flush();
        }

        static void LineStreetSide(StreetData street, int side, float setback, MeshChunker chunker,
                                   Occupancy occ, Rnd rnd, List<Vector2> routeSamples,
                                   GameConfig cfg, Transform parent)
        {
            var path = CityBuilder.OffsetPolyline(street.Points, setback * side);
            float travelled = 0f;
            float total = Length(path);
            var repertorio = Repertorio(street.Width);
            bool conModelos = ArtLibrary.Disponible(repertorio[0].Nombre);

            while (travelled < total - 4f)
            {
                Fachada fachada = repertorio[rnd.RangeInt(0, repertorio.Length)];
                float width = conModelos ? fachada.Ancho : rnd.Range(6.5f, 13.5f);
                if (travelled + width > total) width = total - travelled;
                if (width < 4f) break;

                Vector2 a = PointAt(path, travelled);
                Vector2 b = PointAt(path, travelled + width);
                Vector2 dir = b - a;
                if (dir.sqrMagnitude < 0.01f) { travelled += width; continue; }
                dir.Normalize();
                Vector2 nrm = new Vector2(-dir.y, dir.x) * side;   // points away from the street

                float depth = conModelos ? fachada.Fondo : rnd.Range(10f, 17f);
                Vector2 center = (a + b) * 0.5f + nrm * (depth * 0.5f);

                if (!Fits(occ, center, dir, nrm, width, depth))
                {
                    travelled += width * 0.5f;
                    continue;
                }

                if (conModelos)
                {
                    // La fachada del modelo mira a su -Y en Blender, que al
                    // exportar se convierte en el +Z de Unity: por eso el
                    // frente del edificio se orienta hacia -nrm, la calle.
                    Vector3 haciaLaCalle = new Vector3(-nrm.x, 0f, -nrm.y);
                    ArtLibrary.Instanciar(fachada.Nombre, parent,
                                          new Vector3(center.x, 0f, center.y),
                                          Quaternion.LookRotation(haciaLaCalle, Vector3.up),
                                          cfg.Shadows);
                    BlockFootprint(occ, center, dir, nrm, width, depth);
                    travelled += width + rnd.Range(0.1f, 0.8f);
                    continue;
                }

                int floors = ChooseFloors(street, rnd);
                float floorHeight = rnd.Range(3.0f, 3.5f);
                float height = floors * floorHeight;
                // How much facade detail this block gets: none on the low tier, windows
                // nearby on the middle one, windows and balconies on the high one.
                int detailWindows = 0;
                if (cfg.Tier == QualityTier.Medium && CityBuilder.NearRoute(center, routeSamples, 55f))
                    detailWindows = 1;
                else if (cfg.Tier == QualityTier.High && CityBuilder.NearRoute(center, routeSamples, 90f))
                    detailWindows = 2;

                EmitBuilding(chunker.Builder, center, dir, nrm, width, depth, height, floors,
                             floorHeight, detailWindows, rnd);

                BlockFootprint(occ, center, dir, nrm, width, depth);
                travelled += width + rnd.Range(0.0f, 0.6f);
                chunker.MaybeFlush();
            }
        }

        static int ChooseFloors(StreetData street, Rnd rnd)
        {
            // Gran Vía and Reyes Católicos carry the tall 19th century blocks; the lanes of
            // the Albaicín side and the old town are lower.
            if (street.Width >= 20f) return rnd.RangeInt(5, 8);
            if (street.Width >= 14f) return rnd.RangeInt(4, 7);
            if (street.Width >= 9f) return rnd.RangeInt(3, 6);
            return rnd.RangeInt(2, 5);
        }

        static bool Fits(Occupancy occ, Vector2 center, Vector2 dir, Vector2 nrm,
                         float width, float depth)
        {
            float hw = width * 0.5f, hd = depth * 0.5f;
            // sample the footprint corners, edges and middle
            for (float u = -1f; u <= 1f; u += 0.5f)
                for (float v = -1f; v <= 1f; v += 0.5f)
                {
                    Vector2 p = center + dir * (u * hw * 0.92f) + nrm * (v * hd * 0.92f);
                    if (occ.IsBlocked(p)) return false;
                }
            return true;
        }

        static void BlockFootprint(Occupancy occ, Vector2 center, Vector2 dir, Vector2 nrm,
                                   float width, float depth)
        {
            // Marked a little inside the footprint: a solid cell covers a whole metre, and
            // that metre must come out of the building, never out of the roadway.
            float hw = Mathf.Max(0.5f, width * 0.5f - 0.6f);
            float hd = Mathf.Max(0.5f, depth * 0.5f - 0.6f);
            for (float u = -1f; u <= 1f; u += 0.12f)
                for (float v = -1f; v <= 1f; v += 0.12f)
                    occ.SolidPoint(center + dir * (u * hw) + nrm * (v * hd));
        }

        // --------------------------------------------------------------------- geometry

        static void EmitBuilding(MeshBuilder mb, Vector2 center, Vector2 dir, Vector2 nrm,
                                 float width, float depth, float height, int floors,
                                 float floorHeight, int detailWindows, Rnd rnd)
        {
            Color facade = Palette.Facades[rnd.RangeInt(0, Palette.Facades.Length)];
            facade *= rnd.Range(0.92f, 1.06f);

            Vector3 d3 = new Vector3(dir.x, 0f, dir.y);
            Vector3 n3 = new Vector3(nrm.x, 0f, nrm.y);
            Vector3 c3 = new Vector3(center.x, height * 0.5f, center.y);
            Quaternion rot = Quaternion.LookRotation(n3, Vector3.up);

            mb.AddBox(c3, new Vector3(width, height, depth), rot, facade);

            // cornice
            mb.AddBox(new Vector3(center.x, height + 0.22f, center.y),
                      new Vector3(width + 0.55f, 0.45f, depth + 0.55f), rot, facade * 0.86f);

            // roof: a low tiled hip, warm terracotta from above
            float roofH = rnd.Range(1.1f, 2.0f);
            EmitRoof(mb, center, d3, n3, width, depth, height + 0.45f, roofH, rnd);

            if (detailWindows == 0) return;

            // The street-facing facade: windows and balconies are flat panels sitting just
            // proud of the render, which is how they look at night anyway and costs a
            // fraction of what modelled openings would.
            Vector3 face = -n3 * (depth * 0.5f + 0.015f);
            int bays = Mathf.Max(1, Mathf.RoundToInt(width / 2.6f));
            float bayWidth = width / bays;
            Vector3 up = Vector3.up;

            for (int f = 0; f < floors; f++)
            {
                float y = (f + 0.5f) * floorHeight + 0.6f;
                if (y > height - 0.6f) continue;

                for (int b = 0; b < bays; b++)
                {
                    float u = (b + 0.5f) * bayWidth - width * 0.5f;
                    Vector3 p = new Vector3(center.x, y, center.y) + d3 * u + face;

                    if (f == 0 && b == bays / 2)
                    {
                        mb.AddPanel(p + Vector3.down * 0.35f, d3, up, 1.5f, 2.6f, Palette.DoorWood);
                        continue;
                    }

                    bool lit = rnd.Chance(0.22f);
                    Color glass = lit ? Palette.WindowLit * rnd.Range(0.6f, 1f) : Palette.WindowDark;

                    mb.AddPanel(p - n3 * 0.015f, d3, up, 1.30f, 1.92f, facade * 1.08f);  // reveal
                    mb.AddPanel(p, d3, up, 1.05f, 1.65f, glass);                          // glass

                    // Granada's streets are lined with shallow iron balconies.
                    if (detailWindows > 1 && f >= 1 && rnd.Chance(0.62f))
                    {
                        Vector3 bal = p - n3 * 0.40f + Vector3.down * 0.86f;
                        mb.AddPanel(bal, d3, n3, 1.55f, 0.82f, facade * 0.9f);            // slab
                        mb.AddPanel(bal + Vector3.up * 0.42f - n3 * 0.38f, d3, up,
                                    1.55f, 0.84f, Palette.Balcony);                        // front rail
                        mb.AddPanel(bal + Vector3.up * 0.42f + d3 * 0.76f, n3, up,
                                    0.80f, 0.84f, Palette.Balcony);
                        mb.AddPanel(bal + Vector3.up * 0.42f - d3 * 0.76f, n3, up,
                                    0.80f, 0.84f, Palette.Balcony);
                    }
                }
            }
        }

        static void EmitRoof(MeshBuilder mb, Vector2 center, Vector3 d3, Vector3 n3,
                             float width, float depth, float baseY, float roofH, Rnd rnd)
        {
            Color tile = rnd.Chance(0.5f) ? Palette.RoofTile : Palette.RoofTileDark;
            float hw = width * 0.5f + 0.3f;
            float hd = depth * 0.5f + 0.3f;
            Vector3 c = new Vector3(center.x, baseY, center.y);

            Vector3 a = c - d3 * hw - n3 * hd;
            Vector3 b = c + d3 * hw - n3 * hd;
            Vector3 e = c + d3 * hw + n3 * hd;
            Vector3 f = c - d3 * hw + n3 * hd;

            // ridge runs along the long axis
            Vector3 r0, r1;
            if (width >= depth)
            {
                r0 = c - d3 * (hw - 0.4f) + Vector3.up * roofH;
                r1 = c + d3 * (hw - 0.4f) + Vector3.up * roofH;
                mb.AddQuad(a, b, r1, r0, tile);
                mb.AddQuad(e, f, r0, r1, tile * 0.88f);
                mb.AddTriangle(b, e, r1, tile * 0.94f);
                mb.AddTriangle(f, a, r0, tile * 0.94f);
            }
            else
            {
                r0 = c - n3 * (hd - 0.4f) + Vector3.up * roofH;
                r1 = c + n3 * (hd - 0.4f) + Vector3.up * roofH;
                mb.AddQuad(b, e, r1, r0, tile);
                mb.AddQuad(f, a, r0, r1, tile * 0.88f);
                mb.AddTriangle(a, b, r0, tile * 0.94f);
                mb.AddTriangle(e, f, r1, tile * 0.94f);
            }
        }

        // --------------------------------------------------------------------- polyline maths

        public static float Length(List<Vector2> path)
        {
            float total = 0f;
            for (int i = 0; i < path.Count - 1; i++) total += Vector2.Distance(path[i], path[i + 1]);
            return total;
        }

        public static Vector2 PointAt(List<Vector2> path, float distance)
        {
            if (path.Count == 0) return Vector2.zero;
            float acc = 0f;
            for (int i = 0; i < path.Count - 1; i++)
            {
                float seg = Vector2.Distance(path[i], path[i + 1]);
                if (acc + seg >= distance)
                    return Vector2.Lerp(path[i], path[i + 1], seg > 1e-5f ? (distance - acc) / seg : 0f);
                acc += seg;
            }
            return path[path.Count - 1];
        }
    }
}
