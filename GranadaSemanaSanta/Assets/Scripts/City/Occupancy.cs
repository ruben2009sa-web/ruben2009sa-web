using System.Collections.Generic;
using UnityEngine;

namespace Granada.City
{
    /// <summary>
    /// Coarse 2D grid that records where the ground is already taken (roadway, plaza,
    /// monument, river). Procedural buildings consult it so that generated blocks never
    /// grow across a real street or inside the Cathedral.
    /// </summary>
    public class Occupancy
    {
        /// <summary>
        /// One metre. The paso is 2.45 m wide and some of these streets are seven metres
        /// kerb to kerb, so a coarse grid quantises the clearance away and walls the
        /// procession in where the real street is perfectly passable.
        /// </summary>
        public const float CellSize = 1f;

        readonly float _minX, _minZ;
        readonly int _width, _height;
        readonly bool[] _blocked;
        readonly bool[] _solid;     // walls the paso cannot pass through

        public Occupancy(Vector2 min, Vector2 max)
        {
            _minX = min.x - 40f;
            _minZ = min.y - 40f;
            _width = Mathf.Max(1, Mathf.CeilToInt((max.x - min.x + 80f) / CellSize));
            _height = Mathf.Max(1, Mathf.CeilToInt((max.y - min.y + 80f) / CellSize));
            _blocked = new bool[_width * _height];
            _solid = new bool[_width * _height];
        }

        bool TryIndex(Vector2 p, out int index)
        {
            int cx = Mathf.FloorToInt((p.x - _minX) / CellSize);
            int cz = Mathf.FloorToInt((p.y - _minZ) / CellSize);
            if (cx < 0 || cz < 0 || cx >= _width || cz >= _height) { index = -1; return false; }
            index = cz * _width + cx;
            return true;
        }

        public bool IsBlocked(Vector2 p)
        {
            int i;
            return !TryIndex(p, out i) || _blocked[i];
        }

        public void BlockPoint(Vector2 p)
        {
            int i;
            if (TryIndex(p, out i)) _blocked[i] = true;
        }

        /// <summary>True where a wall stands: the paso and the cortege collide with these.</summary>
        public bool IsSolid(Vector2 p)
        {
            int i;
            if (!TryIndex(p, out i)) return true;   // outside the world counts as solid
            return _solid[i];
        }

        public void SolidPoint(Vector2 p)
        {
            int i;
            if (TryIndex(p, out i)) { _solid[i] = true; _blocked[i] = true; }
        }

        public void SolidPolygon(IList<Vector2> polygon)
        {
            float minX = float.MaxValue, maxX = float.MinValue, minZ = float.MaxValue, maxZ = float.MinValue;
            for (int i = 0; i < polygon.Count; i++)
            {
                minX = Mathf.Min(minX, polygon[i].x); maxX = Mathf.Max(maxX, polygon[i].x);
                minZ = Mathf.Min(minZ, polygon[i].y); maxZ = Mathf.Max(maxZ, polygon[i].y);
            }
            for (float z = minZ; z <= maxZ; z += CellSize * 0.5f)
                for (float x = minX; x <= maxX; x += CellSize * 0.5f)
                {
                    var p = new Vector2(x, z);
                    if (Contains(polygon, p)) SolidPoint(p);
                }
        }

        /// <summary>
        /// Marks the walls of a building but leaves its inside free, with a gap at the door.
        /// This is what lets the paso stand inside the church and come out through the portal.
        /// </summary>
        public void SolidWallRing(IList<Vector2> polygon, Vector2 doorCentre, float doorWidth,
                                  float thickness = 1.3f)
        {
            int n = polygon.Count;
            float halfDoor = doorWidth * 0.5f;
            for (int i = 0; i < n; i++)
            {
                Vector2 a = polygon[i], b = polygon[(i + 1) % n];
                float len = Vector2.Distance(a, b);
                int steps = Mathf.Max(1, Mathf.CeilToInt(len / (CellSize * 0.4f)));
                for (int s = 0; s <= steps; s++)
                {
                    Vector2 p = Vector2.Lerp(a, b, s / (float)steps);
                    if ((p - doorCentre).sqrMagnitude < halfDoor * halfDoor) continue;  // the opening
                    SolidDisc(p, thickness * 0.5f);
                }
            }
        }

        public void SolidDisc(Vector2 center, float radius)
        {
            int steps = Mathf.Max(1, Mathf.CeilToInt(radius / CellSize));
            for (int dz = -steps; dz <= steps; dz++)
                for (int dx = -steps; dx <= steps; dx++)
                {
                    var p = center + new Vector2(dx * CellSize, dz * CellSize);
                    if ((p - center).sqrMagnitude <= radius * radius) SolidPoint(p);
                }
        }

        public void BlockDisc(Vector2 center, float radius)
        {
            int steps = Mathf.Max(1, Mathf.CeilToInt(radius / CellSize));
            for (int dz = -steps; dz <= steps; dz++)
                for (int dx = -steps; dx <= steps; dx++)
                {
                    var p = center + new Vector2(dx * CellSize, dz * CellSize);
                    if ((p - center).sqrMagnitude <= radius * radius) BlockPoint(p);
                }
        }

        public void BlockCorridor(IList<Vector2> path, float halfWidth)
        {
            for (int i = 0; i < path.Count - 1; i++)
            {
                Vector2 a = path[i], b = path[i + 1];
                float len = Vector2.Distance(a, b);
                int steps = Mathf.Max(1, Mathf.CeilToInt(len / (CellSize * 0.6f)));
                for (int s = 0; s <= steps; s++)
                    BlockDisc(Vector2.Lerp(a, b, s / (float)steps), halfWidth);
            }
        }

        public void BlockPolygon(IList<Vector2> polygon, float padding = 0f)
        {
            float minX = float.MaxValue, maxX = float.MinValue;
            float minZ = float.MaxValue, maxZ = float.MinValue;
            for (int i = 0; i < polygon.Count; i++)
            {
                minX = Mathf.Min(minX, polygon[i].x); maxX = Mathf.Max(maxX, polygon[i].x);
                minZ = Mathf.Min(minZ, polygon[i].y); maxZ = Mathf.Max(maxZ, polygon[i].y);
            }
            minX -= padding; maxX += padding; minZ -= padding; maxZ += padding;
            for (float z = minZ; z <= maxZ; z += CellSize * 0.5f)
                for (float x = minX; x <= maxX; x += CellSize * 0.5f)
                {
                    var p = new Vector2(x, z);
                    if (padding > 0f || Contains(polygon, p)) BlockPoint(p);
                }
        }

        /// <summary>
        /// Frees a strip along a path of anything procedural generation marked solid, so a
        /// street the real city keeps open can never be closed by a generated block. The
        /// exclusion keeps the church portal intact: that one is meant to be tight.
        /// </summary>
        public void ClearSolidCorridor(IList<Vector2> path, float radius,
                                       Vector2 keep, float keepRadius)
        {
            float keep2 = keepRadius * keepRadius;
            for (int i = 0; i < path.Count - 1; i++)
            {
                Vector2 a = path[i], b = path[i + 1];
                float len = Vector2.Distance(a, b);
                int steps = Mathf.Max(1, Mathf.CeilToInt(len / (CellSize * 0.6f)));
                for (int s = 0; s <= steps; s++)
                {
                    Vector2 c = Vector2.Lerp(a, b, s / (float)steps);
                    if ((c - keep).sqrMagnitude < keep2) continue;
                    ClearSolidDisc(c, radius);
                }
            }
        }

        void ClearSolidDisc(Vector2 center, float radius)
        {
            int steps = Mathf.Max(1, Mathf.CeilToInt(radius / CellSize));
            for (int dz = -steps; dz <= steps; dz++)
                for (int dx = -steps; dx <= steps; dx++)
                {
                    var p = center + new Vector2(dx * CellSize, dz * CellSize);
                    if ((p - center).sqrMagnitude > radius * radius) continue;
                    int i;
                    if (TryIndex(p, out i)) _solid[i] = false;
                }
        }

        public static bool Contains(IList<Vector2> polygon, Vector2 p)
        {
            bool inside = false;
            int n = polygon.Count;
            for (int i = 0, j = n - 1; i < n; j = i++)
            {
                if ((polygon[i].y > p.y) != (polygon[j].y > p.y) &&
                    p.x < (polygon[j].x - polygon[i].x) * (p.y - polygon[i].y) /
                          (polygon[j].y - polygon[i].y) + polygon[i].x)
                    inside = !inside;
            }
            return inside;
        }
    }
}
