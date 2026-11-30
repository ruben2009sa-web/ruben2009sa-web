using System.Collections.Generic;
using UnityEngine;

namespace Granada.Util
{
    /// <summary>
    /// Accumulates geometry with vertex colours so that large parts of the city collapse
    /// into very few draw calls. All world geometry in the game is produced through this.
    /// </summary>
    public class MeshBuilder
    {
        readonly List<Vector3> _verts = new List<Vector3>();
        readonly List<Vector3> _normals = new List<Vector3>();
        readonly List<Vector2> _uvs = new List<Vector2>();
        readonly List<Color32> _colors = new List<Color32>();
        readonly List<int> _tris = new List<int>();

        public int VertexCount { get { return _verts.Count; } }
        public int TriangleCount { get { return _tris.Count / 3; } }
        public bool IsEmpty { get { return _tris.Count == 0; } }

        public void Clear()
        {
            _verts.Clear(); _normals.Clear(); _uvs.Clear(); _colors.Clear(); _tris.Clear();
        }

        // ----------------------------------------------------------------- primitives

        public void AddTriangle(Vector3 a, Vector3 b, Vector3 c, Color color)
        {
            Vector3 n = Vector3.Cross(b - a, c - a).normalized;
            int i0 = _verts.Count;
            Push(a, n, new Vector2(0f, 0f), color);
            Push(b, n, new Vector2(1f, 0f), color);
            Push(c, n, new Vector2(0f, 1f), color);
            _tris.Add(i0); _tris.Add(i0 + 1); _tris.Add(i0 + 2);
        }

        /// <summary>Quad wound a-b-c-d (counter-clockwise when seen from the front).</summary>
        public void AddQuad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Color color, float uvScale = 1f)
        {
            Vector3 n = Vector3.Cross(b - a, d - a).normalized;
            int i0 = _verts.Count;
            float w = (b - a).magnitude * uvScale;
            float h = (d - a).magnitude * uvScale;
            Push(a, n, new Vector2(0f, 0f), color);
            Push(b, n, new Vector2(w, 0f), color);
            Push(c, n, new Vector2(w, h), color);
            Push(d, n, new Vector2(0f, h), color);
            _tris.Add(i0); _tris.Add(i0 + 1); _tris.Add(i0 + 2);
            _tris.Add(i0); _tris.Add(i0 + 2); _tris.Add(i0 + 3);
        }

        /// <summary>
        /// A single flat panel on an arbitrary plane. Windows, balcony railings and signs
        /// are flat against a facade, so they cost four vertices instead of the twenty-four
        /// a box would spend — which is most of the city's vertex budget.
        /// </summary>
        public void AddPanel(Vector3 center, Vector3 right, Vector3 up, float width, float height,
                             Color color)
        {
            Vector3 r = right * (width * 0.5f);
            Vector3 u = up * (height * 0.5f);
            AddQuad(center - r - u, center + r - u, center + r + u, center - r + u, color);
        }

        /// <summary>Axis-aligned box given its centre and full size.</summary>
        public void AddBox(Vector3 center, Vector3 size, Color color)
        {
            AddBox(center, size, Quaternion.identity, color);
        }

        public void AddBox(Vector3 center, Vector3 size, Quaternion rotation, Color color)
        {
            Vector3 h = size * 0.5f;
            Vector3 rx = rotation * new Vector3(h.x, 0f, 0f);
            Vector3 ry = rotation * new Vector3(0f, h.y, 0f);
            Vector3 rz = rotation * new Vector3(0f, 0f, h.z);

            Vector3 p000 = center - rx - ry - rz;
            Vector3 p100 = center + rx - ry - rz;
            Vector3 p110 = center + rx + ry - rz;
            Vector3 p010 = center - rx + ry - rz;
            Vector3 p001 = center - rx - ry + rz;
            Vector3 p101 = center + rx - ry + rz;
            Vector3 p111 = center + rx + ry + rz;
            Vector3 p011 = center - rx + ry + rz;

            AddQuad(p001, p101, p111, p011, color); // +z
            AddQuad(p100, p000, p010, p110, color); // -z
            AddQuad(p101, p100, p110, p111, color); // +x
            AddQuad(p000, p001, p011, p010, color); // -x
            AddQuad(p010, p011, p111, p110, color); // +y
            AddQuad(p000, p100, p101, p001, color); // -y
        }

        /// <summary>Extrudes a closed polygon (given on the XZ plane) between two heights.</summary>
        public void AddPrism(IList<Vector2> polygon, float yBottom, float yTop, Color sideColor,
                             Color topColor, bool capTop = true, bool capBottom = false)
        {
            int n = polygon.Count;
            if (n < 3) return;

            bool ccw = SignedArea(polygon) > 0f;

            for (int i = 0; i < n; i++)
            {
                Vector2 p0 = polygon[i];
                Vector2 p1 = polygon[(i + 1) % n];
                Vector3 a = new Vector3(p0.x, yBottom, p0.y);
                Vector3 b = new Vector3(p1.x, yBottom, p1.y);
                Vector3 c = new Vector3(p1.x, yTop, p1.y);
                Vector3 d = new Vector3(p0.x, yTop, p0.y);
                if (ccw) AddQuad(b, a, d, c, sideColor);
                else AddQuad(a, b, c, d, sideColor);
            }

            if (capTop) AddPolygon(polygon, yTop, topColor, !ccw);
            if (capBottom) AddPolygon(polygon, yBottom, topColor, ccw);
        }

        /// <summary>Fills a simple polygon by ear clipping.</summary>
        public void AddPolygon(IList<Vector2> polygon, float y, Color color, bool flip = false)
        {
            List<int> indices = Triangulate(polygon);
            if (indices == null || indices.Count < 3) return;

            Vector3 n = flip ? Vector3.down : Vector3.up;
            int baseIndex = _verts.Count;
            for (int i = 0; i < polygon.Count; i++)
            {
                Vector2 p = polygon[i];
                Push(new Vector3(p.x, y, p.y), n, new Vector2(p.x * 0.25f, p.y * 0.25f), color);
            }
            for (int i = 0; i < indices.Count; i += 3)
            {
                if (flip)
                {
                    _tris.Add(baseIndex + indices[i]);
                    _tris.Add(baseIndex + indices[i + 1]);
                    _tris.Add(baseIndex + indices[i + 2]);
                }
                else
                {
                    _tris.Add(baseIndex + indices[i]);
                    _tris.Add(baseIndex + indices[i + 2]);
                    _tris.Add(baseIndex + indices[i + 1]);
                }
            }
        }

        public void AddCylinder(Vector3 bottomCenter, float radius, float height, int sides,
                                Color color, bool capTop = true)
        {
            if (sides < 3) sides = 3;
            Vector3 top = bottomCenter + Vector3.up * height;
            for (int i = 0; i < sides; i++)
            {
                float a0 = (i / (float)sides) * Mathf.PI * 2f;
                float a1 = ((i + 1) / (float)sides) * Mathf.PI * 2f;
                Vector3 o0 = new Vector3(Mathf.Cos(a0) * radius, 0f, Mathf.Sin(a0) * radius);
                Vector3 o1 = new Vector3(Mathf.Cos(a1) * radius, 0f, Mathf.Sin(a1) * radius);
                AddQuad(bottomCenter + o0, bottomCenter + o1, top + o1, top + o0, color);
                if (capTop) AddTriangle(top, top + o0, top + o1, color);
            }
        }

        public void AddCone(Vector3 bottomCenter, float radius, float height, int sides, Color color)
        {
            if (sides < 3) sides = 3;
            Vector3 apex = bottomCenter + Vector3.up * height;
            for (int i = 0; i < sides; i++)
            {
                float a0 = (i / (float)sides) * Mathf.PI * 2f;
                float a1 = ((i + 1) / (float)sides) * Mathf.PI * 2f;
                Vector3 o0 = new Vector3(Mathf.Cos(a0) * radius, 0f, Mathf.Sin(a0) * radius);
                Vector3 o1 = new Vector3(Mathf.Cos(a1) * radius, 0f, Mathf.Sin(a1) * radius);
                AddTriangle(bottomCenter + o0, bottomCenter + o1, apex, color);
            }
        }

        /// <summary>A flat ribbon along a polyline — used for roadways, pavements and awnings.</summary>
        public void AddRibbon(IList<Vector2> path, float halfWidth, float y, Color color)
        {
            if (path.Count < 2) return;
            for (int i = 0; i < path.Count - 1; i++)
            {
                Vector2 a = path[i];
                Vector2 b = path[i + 1];
                Vector2 dir = (b - a);
                if (dir.sqrMagnitude < 1e-6f) continue;
                dir.Normalize();
                Vector2 nrm = new Vector2(-dir.y, dir.x) * halfWidth;
                AddQuad(new Vector3(a.x - nrm.x, y, a.y - nrm.y),
                        new Vector3(b.x - nrm.x, y, b.y - nrm.y),
                        new Vector3(b.x + nrm.x, y, b.y + nrm.y),
                        new Vector3(a.x + nrm.x, y, a.y + nrm.y),
                        color, 0.2f);
            }
        }

        // ----------------------------------------------------------------- output

        /// <summary>
        /// Running totals for the whole session. The world is generated rather than
        /// authored, so this is the only way to see what the budget is actually being
        /// spent on; GameBootstrap logs it once the city is up.
        /// </summary>
        public static int TotalVerticesBuilt;
        public static int TotalMeshesBuilt;

        public Mesh ToMesh(string name, bool recalculateNormals = false)
        {
            TotalVerticesBuilt += _verts.Count;
            TotalMeshesBuilt++;
            var mesh = new Mesh();
            mesh.name = name;
            if (_verts.Count > 65000) mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
            mesh.SetVertices(_verts);
            mesh.SetNormals(_normals);
            mesh.SetUVs(0, _uvs);
            mesh.SetColors(_colors);
            mesh.SetTriangles(_tris, 0);
            if (recalculateNormals) mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            mesh.UploadMeshData(false);
            return mesh;
        }

        /// <summary>Creates a child renderer object holding the accumulated geometry.</summary>
        public GameObject ToGameObject(string name, Transform parent, Material material,
                                       bool addCollider = false, bool castShadows = true)
        {
            var go = new GameObject(name);
            if (parent != null) go.transform.SetParent(parent, false);
            var mf = go.AddComponent<MeshFilter>();
            var mr = go.AddComponent<MeshRenderer>();
            Mesh mesh = ToMesh(name);
            mf.sharedMesh = mesh;
            mr.sharedMaterial = material;
            mr.shadowCastingMode = castShadows
                ? UnityEngine.Rendering.ShadowCastingMode.On
                : UnityEngine.Rendering.ShadowCastingMode.Off;
            if (addCollider)
            {
                var mc = go.AddComponent<MeshCollider>();
                mc.sharedMesh = mesh;
            }
            return go;
        }

        void Push(Vector3 v, Vector3 n, Vector2 uv, Color c)
        {
            _verts.Add(v); _normals.Add(n); _uvs.Add(uv); _colors.Add(c);
        }

        // ----------------------------------------------------------------- geometry helpers

        public static float SignedArea(IList<Vector2> polygon)
        {
            float a = 0f;
            int n = polygon.Count;
            for (int i = 0; i < n; i++)
            {
                Vector2 p = polygon[i];
                Vector2 q = polygon[(i + 1) % n];
                a += p.x * q.y - q.x * p.y;
            }
            return a * 0.5f;
        }

        /// <summary>Ear-clipping triangulation for simple polygons.</summary>
        public static List<int> Triangulate(IList<Vector2> polygon)
        {
            int n = polygon.Count;
            if (n < 3) return null;

            var result = new List<int>((n - 2) * 3);
            var remaining = new List<int>(n);
            bool ccw = SignedArea(polygon) > 0f;
            for (int i = 0; i < n; i++) remaining.Add(ccw ? i : n - 1 - i);

            int guard = 0;
            while (remaining.Count > 3 && guard++ < n * n + 64)
            {
                bool clipped = false;
                for (int i = 0; i < remaining.Count; i++)
                {
                    int i0 = remaining[(i + remaining.Count - 1) % remaining.Count];
                    int i1 = remaining[i];
                    int i2 = remaining[(i + 1) % remaining.Count];
                    Vector2 a = polygon[i0], b = polygon[i1], c = polygon[i2];

                    if (Cross(b - a, c - b) <= 0f) continue; // reflex

                    bool contains = false;
                    for (int k = 0; k < remaining.Count; k++)
                    {
                        int idx = remaining[k];
                        if (idx == i0 || idx == i1 || idx == i2) continue;
                        if (PointInTriangle(polygon[idx], a, b, c)) { contains = true; break; }
                    }
                    if (contains) continue;

                    result.Add(i0); result.Add(i1); result.Add(i2);
                    remaining.RemoveAt(i);
                    clipped = true;
                    break;
                }
                if (!clipped) break; // degenerate polygon: bail out with what we have
            }

            if (remaining.Count == 3)
            {
                result.Add(remaining[0]); result.Add(remaining[1]); result.Add(remaining[2]);
            }
            return result;
        }

        static float Cross(Vector2 a, Vector2 b) { return a.x * b.y - a.y * b.x; }

        static bool PointInTriangle(Vector2 p, Vector2 a, Vector2 b, Vector2 c)
        {
            float d1 = Cross(b - a, p - a);
            float d2 = Cross(c - b, p - b);
            float d3 = Cross(a - c, p - c);
            bool hasNeg = (d1 < 0f) || (d2 < 0f) || (d3 < 0f);
            bool hasPos = (d1 > 0f) || (d2 > 0f) || (d3 > 0f);
            return !(hasNeg && hasPos);
        }

        /// <summary>Offsets a closed polygon inwards/outwards by a fixed distance.</summary>
        public static List<Vector2> OffsetPolygon(IList<Vector2> polygon, float distance)
        {
            int n = polygon.Count;
            var result = new List<Vector2>(n);
            if (n < 3) return result;
            bool ccw = SignedArea(polygon) > 0f;
            float sign = ccw ? 1f : -1f;

            for (int i = 0; i < n; i++)
            {
                Vector2 prev = polygon[(i + n - 1) % n];
                Vector2 cur = polygon[i];
                Vector2 next = polygon[(i + 1) % n];

                Vector2 d0 = (cur - prev).normalized;
                Vector2 d1 = (next - cur).normalized;
                Vector2 n0 = new Vector2(d0.y, -d0.x) * sign;
                Vector2 n1 = new Vector2(d1.y, -d1.x) * sign;
                Vector2 bisector = (n0 + n1);
                if (bisector.sqrMagnitude < 1e-6f) bisector = n1;
                else bisector.Normalize();

                float cosHalf = Mathf.Max(0.25f, Vector2.Dot(bisector, n1));
                result.Add(cur + bisector * (distance / cosHalf));
            }
            return result;
        }
    }
}
