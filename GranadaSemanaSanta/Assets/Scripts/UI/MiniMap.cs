using UnityEngine;
using UnityEngine.UI;
using Granada.Data;
using Granada.Paso;

namespace Granada.UI
{
    /// <summary>
    /// The route map. The whole itinerary is drawn once into a texture — colour coded by
    /// stretch, so the Carrera Oficial stands out — and only the moving marks are redrawn,
    /// which keeps it free on a phone.
    /// </summary>
    public class MiniMap : MonoBehaviour
    {
        const int Size = 256;

        Texture2D _texture;
        Color32[] _base;
        Color32[] _work;
        RawImage _image;
        RouteTracker _route;
        PasoController _paso;
        MapData _map;

        Vector2 _min, _scale;
        float _refresh;

        public static MiniMap Build(Transform parent, MapData map, RouteTracker route,
                                    PasoController paso)
        {
            var go = new GameObject("MiniMapa");
            go.transform.SetParent(parent, false);

            var rt = go.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(1f, 1f);
            rt.anchorMax = new Vector2(1f, 1f);
            rt.pivot = new Vector2(1f, 1f);
            rt.anchoredPosition = new Vector2(-24f, -150f);
            rt.sizeDelta = new Vector2(280f, 280f);

            var img = go.AddComponent<RawImage>();
            var mm = go.AddComponent<MiniMap>();
            mm._image = img;
            mm._route = route;
            mm._paso = paso;
            mm._map = map;
            mm.Draw();
            return mm;
        }

        void Draw()
        {
            _texture = new Texture2D(Size, Size, TextureFormat.RGBA32, false);
            _texture.filterMode = FilterMode.Bilinear;
            _texture.wrapMode = TextureWrapMode.Clamp;
            _base = new Color32[Size * Size];
            _work = new Color32[Size * Size];

            // frame the whole route with a margin
            Vector2 min = new Vector2(float.MaxValue, float.MaxValue);
            Vector2 max = new Vector2(float.MinValue, float.MinValue);
            for (int i = 0; i < _map.Route.Count; i++)
            {
                min = Vector2.Min(min, _map.Route[i]);
                max = Vector2.Max(max, _map.Route[i]);
            }
            Vector2 span = max - min;
            float pad = Mathf.Max(span.x, span.y) * 0.06f + 20f;
            min -= new Vector2(pad, pad);
            max += new Vector2(pad, pad);
            span = max - min;
            float s = Size / Mathf.Max(span.x, span.y);
            _min = min;
            _scale = new Vector2(s, s);

            var background = new Color32(14, 16, 24, 215);
            for (int i = 0; i < _base.Length; i++) _base[i] = background;

            // the street network, faint
            for (int i = 0; i < _map.Streets.Count; i++)
            {
                var pts = _map.Streets[i].Points;
                for (int k = 0; k < pts.Count - 1; k++)
                    Line(_base, pts[k], pts[k + 1], new Color32(62, 66, 78, 255), 1);
            }

            // the route itself, by stretch
            for (int sIdx = 0; sIdx < _map.Segments.Count; sIdx++)
            {
                var seg = _map.Segments[sIdx];
                Color32 c = ColourFor(seg.Phase);
                for (int k = seg.Start; k < seg.End && k < _map.Route.Count - 1; k++)
                    Line(_base, _map.Route[k], _map.Route[k + 1], c, 2);
            }

            // if a stretch collapsed to a single index, make sure the line is still drawn
            for (int k = 0; k < _map.Route.Count - 1; k++)
                Line(_base, _map.Route[k], _map.Route[k + 1], ColourFor(_map.PhaseAt(k)), 1);

            _texture.SetPixels32(_base);
            _texture.Apply();
            _image.texture = _texture;
        }

        static Color32 ColourFor(ProcessionPhase phase)
        {
            switch (phase)
            {
                case ProcessionPhase.Salida: return new Color32(90, 230, 130, 255);
                case ProcessionPhase.Ida: return new Color32(235, 190, 70, 255);
                case ProcessionPhase.CarreraOficial: return new Color32(230, 70, 70, 255);
                case ProcessionPhase.Catedral: return new Color32(245, 245, 245, 255);
                case ProcessionPhase.Regreso: return new Color32(90, 160, 240, 255);
                case ProcessionPhase.Entrada: return new Color32(90, 230, 130, 255);
            }
            return new Color32(200, 200, 200, 255);
        }

        void Line(Color32[] buffer, Vector2 a, Vector2 b, Color32 color, int thickness)
        {
            Vector2 pa = ToPixel(a), pb = ToPixel(b);
            int steps = Mathf.Max(1, Mathf.CeilToInt(Vector2.Distance(pa, pb)));
            for (int i = 0; i <= steps; i++)
            {
                Vector2 p = Vector2.Lerp(pa, pb, i / (float)steps);
                Dot(buffer, (int)p.x, (int)p.y, color, thickness);
            }
        }

        void Dot(Color32[] buffer, int x, int y, Color32 color, int radius)
        {
            for (int dy = -radius; dy <= radius; dy++)
                for (int dx = -radius; dx <= radius; dx++)
                {
                    int px = x + dx, py = y + dy;
                    if (px < 0 || py < 0 || px >= Size || py >= Size) continue;
                    buffer[py * Size + px] = color;
                }
        }

        Vector2 ToPixel(Vector2 world)
        {
            return new Vector2((world.x - _min.x) * _scale.x, (world.y - _min.y) * _scale.y);
        }

        void Update()
        {
            _refresh -= Time.deltaTime;
            if (_refresh > 0f || _paso == null) return;
            _refresh = 0.25f;

            System.Array.Copy(_base, _work, _base.Length);

            Vector2 p = _paso.Position;
            Dot(_work, (int)ToPixel(p).x, (int)ToPixel(p).y, new Color32(255, 255, 255, 255), 4);
            Dot(_work, (int)ToPixel(p).x, (int)ToPixel(p).y, new Color32(255, 120, 60, 255), 2);

            _texture.SetPixels32(_work);
            _texture.Apply();
        }
    }
}
