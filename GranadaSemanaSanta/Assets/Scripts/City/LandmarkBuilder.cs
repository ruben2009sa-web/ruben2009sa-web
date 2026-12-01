using System.Collections.Generic;
using UnityEngine;
using Granada.Core;
using Granada.Data;
using Granada.Util;
using Granada.Art;

namespace Granada.City
{
    /// <summary>Everything the salida sequence needs to know about the home church.</summary>
    public class ChurchBuild
    {
        public GameObject Root;
        public Vector3 DoorPosition;    // centre of the threshold, at ground level
        public Vector3 DoorForward;     // horizontal, pointing out into the street
        public Vector3 DoorRight;
        public float DoorWidth = 3.6f;
        public float DoorHeight = 4.35f;
        public Vector3 InteriorAnchor;  // where the paso stands before it comes out
    }

    /// <summary>
    /// Places Granada's monuments on their real OpenStreetMap footprints. They are massed
    /// blockouts rather than surveyed models, but their position, footprint and bulk are
    /// the real ones, so the skyline you see from the route is the right one.
    /// </summary>
    public static class LandmarkBuilder
    {
        public static ChurchBuild BuildAll(MapData map, Transform parent, MaterialLibrary mats,
                                           Occupancy occ, out GameObject cathedral,
                                           bool cfg_sombras = true)
        {
            cathedral = null;
            ChurchBuild church = null;

            for (int i = 0; i < map.Landmarks.Count; i++)
            {
                var land = map.Landmarks[i];
                occ.BlockPolygon(land.Points);

                switch (land.Id)
                {
                    case "catedral":
                        cathedral = BuildCathedral(land, map, parent, mats);
                        occ.SolidPolygon(land.Points);
                        break;
                    case "san_pedro":
                        church = BuildChurchFromModel(land, map, parent, cfg_sombras);
                        if (church == null) church = BuildChurch(land, map, parent, mats);
                        // Only the walls are solid: the nave has to stay enterable, and the
                        // portal has to stay open, or the paso could never come out of it.
                        // The opening left in the grid is wider than the carved doorway:
                        // the difficulty of the salida is the height of the lintel, which is
                        // checked exactly, not scraping the jambs on a one metre grid.
                        occ.SolidWallRing(land.Points,
                                          new Vector2(church.DoorPosition.x, church.DoorPosition.z),
                                          church.DoorWidth + 1.8f);
                        break;
                    default:
                        BuildMassing(land, parent, mats);
                        occ.SolidPolygon(land.Points);
                        break;
                }
            }
            return church;
        }

        /// <summary>
        /// Coloca la iglesia modelada en Blender. El modelo se construyo sobre la
        /// huella real y trae un .placement.json con su centroide en coordenadas
        /// del mapa y con donde cae su puerta, asi que la salida sigue cuadrando
        /// con el dintel que mide el juego.
        /// </summary>
        static ChurchBuild BuildChurchFromModel(AreaData land, MapData map, Transform parent,
                                                bool sombras)
        {
            var datos = ArtLibrary.Colocacion("IglesiaSanPedro");
            if (datos == null) return null;

            var centro = datos["centro_mapa_xz"];
            var puertaLocal = datos["puerta_local_xz"];
            var normal = datos["puerta_normal_xz"];
            if (centro == null || puertaLocal == null || normal == null) return null;

            Vector3 origen = new Vector3(centro[0].AsFloat(), 0f, centro[1].AsFloat());
            var go = ArtLibrary.Instanciar("IglesiaSanPedro", parent, origen,
                                           Quaternion.identity, sombras);
            if (go == null) return null;

            var result = new ChurchBuild();
            result.Root = go;
            result.DoorWidth = datos["puerta_ancho"] != null ? datos["puerta_ancho"].AsFloat(3.6f) : 3.6f;
            result.DoorHeight = datos["puerta_alto"] != null ? datos["puerta_alto"].AsFloat(4.35f) : 4.35f;
            result.DoorPosition = origen + new Vector3(puertaLocal[0].AsFloat(), 0f,
                                                       puertaLocal[1].AsFloat());
            result.DoorForward = new Vector3(normal[0].AsFloat(), 0f, normal[1].AsFloat()).normalized;
            result.DoorRight = Vector3.Cross(Vector3.up, result.DoorForward).normalized;
            result.InteriorAnchor = result.DoorPosition - result.DoorForward * 9f;

            var mc = go.AddComponent<BoxCollider>();
            mc.size = new Vector3(1f, 1f, 1f);
            Debug.Log("[Granada] Iglesia modelada colocada en " + origen +
                      ", puerta en " + result.DoorPosition);
            return result;
        }

        // ------------------------------------------------------------------ generic massing

        static GameObject BuildMassing(AreaData land, Transform parent, MaterialLibrary mats)
        {
            var mb = new MeshBuilder();
            float h = land.Height > 1f ? land.Height : 18f;
            Color stone = land.Kind == "church" ? Palette.ChurchStone : Palette.CathedralStone * 0.92f;
            mb.AddPrism(land.Points, 0f, h, stone, stone * 0.8f);
            var inner = MeshBuilder.OffsetPolygon(land.Points, -1.6f);
            if (inner.Count >= 3) mb.AddPrism(inner, h, h + 3.5f, stone * 0.95f, Palette.RoofTileDark);
            return mb.ToGameObject(land.Name, parent, mats.City, true);
        }

        // ------------------------------------------------------------------ cathedral

        static GameObject BuildCathedral(AreaData land, MapData map, Transform parent,
                                         MaterialLibrary mats)
        {
            var mb = new MeshBuilder();
            Color stone = Palette.CathedralStone;
            var poly = land.Points;

            // Main body, then a raised clerestory over the centre of the plan.
            mb.AddPrism(poly, 0f, 30f, stone, stone * 0.85f);
            var clerestory = MeshBuilder.OffsetPolygon(poly, -7f);
            if (clerestory.Count >= 3)
                mb.AddPrism(clerestory, 30f, 38f, stone * 0.96f, stone * 0.8f);

            // Buttresses around the perimeter give the mass its vertical rhythm.
            for (int i = 0; i < poly.Count; i++)
            {
                Vector2 a = poly[i], b = poly[(i + 1) % poly.Count];
                float len = Vector2.Distance(a, b);
                if (len < 6f) continue;
                int count = Mathf.Max(1, Mathf.FloorToInt(len / 7f));
                Vector2 dir = (b - a) / Mathf.Max(0.001f, len);
                Vector2 outward = new Vector2(dir.y, -dir.x);
                if (MeshBuilder.SignedArea(poly) > 0f) outward = -outward;
                for (int k = 0; k < count; k++)
                {
                    Vector2 p = a + dir * ((k + 0.5f) * len / count) + outward * 0.6f;
                    mb.AddBox(new Vector3(p.x, 14f, p.y), new Vector3(1.6f, 28f, 1.6f),
                              Quaternion.LookRotation(new Vector3(outward.x, 0f, outward.y), Vector3.up),
                              stone * 0.9f);
                }
            }

            // The tower of the Puerta del Perdón side, and the dome over the Capilla Mayor.
            Vector2 pasiegas = map.Poi("PASIEGAS", Centroid(poly));
            Vector2 center = Centroid(poly);
            Vector2 toFacade = (pasiegas - center).normalized;
            Vector2 side = new Vector2(-toFacade.y, toFacade.x);

            Vector2 towerPos = center + toFacade * 26f + side * 16f;
            mb.AddBox(new Vector3(towerPos.x, 28f, towerPos.y), new Vector3(13f, 56f, 13f), stone);
            mb.AddBox(new Vector3(towerPos.x, 57.5f, towerPos.y), new Vector3(10.5f, 4f, 10.5f), stone * 0.9f);
            mb.AddCone(new Vector3(towerPos.x, 59.5f, towerPos.y), 7.2f, 7f, 10, Palette.RoofTileDark);

            Vector2 domePos = center - toFacade * 6f;
            mb.AddCylinder(new Vector3(domePos.x, 36f, domePos.y), 11f, 7f, 16, stone * 0.95f);
            mb.AddCone(new Vector3(domePos.x, 43f, domePos.y), 11.5f, 9f, 16, Palette.RoofTile * 0.8f);

            // The great west front onto Plaza de las Pasiegas, where the Carrera Oficial ends.
            Vector2 doorPoint = map.Poi("CAT_DOOR", center + toFacade * 25f);
            Vector3 d3 = new Vector3(toFacade.x, 0f, toFacade.y);
            Quaternion facing = Quaternion.LookRotation(d3, Vector3.up);
            Vector3 doorBase = new Vector3(doorPoint.x, 0f, doorPoint.y) + d3 * 0.4f;

            for (int k = -1; k <= 1; k++)
            {
                Vector3 p = doorBase + new Vector3(side.x, 0f, side.y) * (k * 7f);
                mb.AddBox(p + Vector3.up * 5.5f, new Vector3(5.2f, 11f, 0.9f), facing, Palette.DoorWood);
                mb.AddBox(p + Vector3.up * 11.4f, new Vector3(6.2f, 1.2f, 1.3f), facing, stone * 1.05f);
            }

            return mb.ToGameObject("Catedral_de_Granada", parent, mats.City, true);
        }

        // ------------------------------------------------------------------ home church

        static ChurchBuild BuildChurch(AreaData land, MapData map, Transform parent,
                                       MaterialLibrary mats)
        {
            var result = new ChurchBuild();
            var mb = new MeshBuilder();
            Color stone = Palette.ChurchStone;
            var poly = new List<Vector2>(land.Points);

            Vector2 center = Centroid(poly);
            Vector2 doorPoint = map.Poi("SP_DOOR", poly[0]);

            // The door sits on the footprint edge closest to the street; find that edge so
            // the opening is cut in the right wall and faces the Carrera del Darro.
            int edge = 0;
            float bestDist = float.MaxValue;
            for (int i = 0; i < poly.Count; i++)
            {
                Vector2 a = poly[i], b = poly[(i + 1) % poly.Count];
                float d = DistancePointSegment(doorPoint, a, b);
                if (d < bestDist) { bestDist = d; edge = i; }
            }

            Vector2 ea = poly[edge], eb = poly[(edge + 1) % poly.Count];
            Vector2 edgeDir = (eb - ea).normalized;
            Vector2 outward = new Vector2(edgeDir.y, -edgeDir.x);
            if (Vector2.Dot(outward, doorPoint - center) < 0f) outward = -outward;

            Vector2 doorCentre = ClosestOnSegment(doorPoint, ea, eb);
            // keep the opening away from the corners of that wall
            float along = Vector2.Dot(doorCentre - ea, edgeDir);
            float edgeLen = Vector2.Distance(ea, eb);
            along = Mathf.Clamp(along, result.DoorWidth * 0.75f + 0.4f,
                                Mathf.Max(result.DoorWidth * 0.75f + 0.4f, edgeLen - result.DoorWidth * 0.75f - 0.4f));
            doorCentre = ea + edgeDir * along;

            float wallHeight = 15f;
            float doorHalf = result.DoorWidth * 0.5f;

            // Walls: every footprint edge is extruded, except the door edge which is split
            // into two jambs with a lintel across the opening.
            for (int i = 0; i < poly.Count; i++)
            {
                Vector2 a = poly[i], b = poly[(i + 1) % poly.Count];
                if (i == edge)
                {
                    float len = Vector2.Distance(a, b);
                    Vector2 dir = (b - a) / Mathf.Max(0.001f, len);
                    float doorAt = Vector2.Dot(doorCentre - a, dir);

                    EmitWall(mb, a, a + dir * Mathf.Max(0f, doorAt - doorHalf), 0f, wallHeight, stone);
                    EmitWall(mb, a + dir * Mathf.Min(len, doorAt + doorHalf), b, 0f, wallHeight, stone);
                    EmitWall(mb, a + dir * Mathf.Max(0f, doorAt - doorHalf),
                             a + dir * Mathf.Min(len, doorAt + doorHalf),
                             result.DoorHeight, wallHeight, stone);
                }
                else
                {
                    EmitWall(mb, a, b, 0f, wallHeight, stone);
                }
            }

            // Roof and a modest bell tower.
            mb.AddPolygon(poly, wallHeight, Palette.RoofTileDark);
            var ridge = MeshBuilder.OffsetPolygon(poly, -2.5f);
            if (ridge.Count >= 3) mb.AddPrism(ridge, wallHeight, wallHeight + 4.5f, Palette.RoofTile, Palette.RoofTileDark);

            Vector2 towerDir = new Vector2(-outward.y, outward.x);
            Vector2 tower = center + towerDir * 7f - outward * 2f;
            mb.AddBox(new Vector3(tower.x, 13f, tower.y), new Vector3(7f, 26f, 7f), stone * 0.97f);
            mb.AddBox(new Vector3(tower.x, 26.8f, tower.y), new Vector3(6f, 2.4f, 6f), Palette.ChurchTrim);
            mb.AddCone(new Vector3(tower.x, 28f, tower.y), 4.6f, 5.5f, 8, Palette.RoofTileDark);

            // Interior floor, so the inside of the nave reads as a room rather than a hole.
            var innerFloor = MeshBuilder.OffsetPolygon(poly, -0.5f);
            if (innerFloor.Count >= 3) mb.AddPolygon(innerFloor, 0.05f, Palette.PlazaStone * 0.75f);

            // Doorway surround and steps down to the street.
            Vector3 d3 = new Vector3(outward.x, 0f, outward.y);
            Quaternion facing = Quaternion.LookRotation(d3, Vector3.up);
            Vector3 doorWorld = new Vector3(doorCentre.x, 0f, doorCentre.y);
            mb.AddBox(doorWorld + Vector3.up * (result.DoorHeight + 0.5f) + d3 * 0.1f,
                      new Vector3(result.DoorWidth + 1.8f, 1.0f, 1.0f), facing, Palette.ChurchTrim);
            for (int s = 0; s < 3; s++)
            {
                mb.AddBox(doorWorld + d3 * (0.6f + s * 0.45f) + Vector3.up * (0.22f - s * 0.07f),
                          new Vector3(result.DoorWidth + 2.6f, 0.44f - s * 0.14f, 0.5f), facing,
                          Palette.PlazaStone);
            }

            result.Root = mb.ToGameObject("Iglesia_San_Pedro_y_San_Pablo", parent, mats.City, true);
            result.DoorPosition = doorWorld;
            result.DoorForward = d3.normalized;
            result.DoorRight = Vector3.Cross(Vector3.up, result.DoorForward).normalized;
            result.InteriorAnchor = doorWorld - result.DoorForward * 9f;
            return result;
        }

        static void EmitWall(MeshBuilder mb, Vector2 a, Vector2 b, float y0, float y1, Color color)
        {
            float len = Vector2.Distance(a, b);
            if (len < 0.05f || y1 - y0 < 0.05f) return;
            Vector2 mid = (a + b) * 0.5f;
            Vector2 dir = (b - a) / len;
            Quaternion rot = Quaternion.LookRotation(new Vector3(dir.x, 0f, dir.y), Vector3.up);
            // the box is built along its local Z, so length goes in the z component
            mb.AddBox(new Vector3(mid.x, (y0 + y1) * 0.5f, mid.y),
                      new Vector3(1.1f, y1 - y0, len), rot, color);
        }

        // ------------------------------------------------------------------ helpers

        public static Vector2 Centroid(IList<Vector2> poly)
        {
            Vector2 sum = Vector2.zero;
            for (int i = 0; i < poly.Count; i++) sum += poly[i];
            return sum / Mathf.Max(1, poly.Count);
        }

        public static Vector2 ClosestOnSegment(Vector2 p, Vector2 a, Vector2 b)
        {
            Vector2 ab = b - a;
            float len2 = ab.sqrMagnitude;
            if (len2 < 1e-6f) return a;
            float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / len2);
            return a + ab * t;
        }

        public static float DistancePointSegment(Vector2 p, Vector2 a, Vector2 b)
        {
            return Vector2.Distance(p, ClosestOnSegment(p, a, b));
        }
    }
}
