using System.Collections.Generic;
using UnityEngine;
using Granada.Core;
using Granada.Data;
using Granada.Util;
using Granada.Art;

namespace Granada.Paso
{
    public class PasoVisual
    {
        public GameObject Root;          // positioned by the controller; y = ground
        public Transform CarryRoot;      // raised/lowered by levantar / arriar
        public Transform SwayRoot;       // the living movement on top of the carry height
        public Transform PalioRoot;      // canopy, so it can wobble a little behind the body
        public List<Light> CandleLights = new List<Light>();
        public float Height;             // from the ground to the top, as currently built
    }

    /// <summary>
    /// Builds the paso itself: parihuela and canastilla, respiraderos, faldones that hide
    /// the costaleros, the candelería, the varales and the palio with its bambalinas.
    /// </summary>
    public static class PasoBuilder
    {
        public static PasoVisual Build(PasoSpec spec, MaterialLibrary mats, GameConfig cfg,
                                       Transform parent)
        {
            var visual = new PasoVisual();
            visual.Root = new GameObject(spec.Kind == PasoKind.Palio ? "Paso_de_Palio" : "Paso_de_Misterio");
            if (parent != null) visual.Root.transform.SetParent(parent, false);

            var carry = new GameObject("Carga");
            carry.transform.SetParent(visual.Root.transform, false);
            visual.CarryRoot = carry.transform;

            var sway = new GameObject("Balanceo");
            sway.transform.SetParent(carry.transform, false);
            visual.SwayRoot = sway.transform;

            // Si estan los modelos de Blender, el paso es el modelo real. La
            // construccion por codigo que sigue queda como respaldo para que el
            // juego arranque aunque falten los recursos.
            string nombreModelo = spec.Kind == PasoKind.Palio ? "PasoPalio" : "PasoMisterio";
            var modelo = ArtLibrary.Instanciar(nombreModelo, sway.transform,
                                               Vector3.zero, Quaternion.identity,
                                               cfg.Shadows);
            if (modelo != null)
            {
                float topCanastilla = 0.12f + spec.CanastillaHeight + 0.11f;
                visual.CandleLights.Add(MakeCandleLight(sway.transform,
                    new Vector3(0f, topCanastilla + 0.5f, spec.Length * 0.25f), cfg));
                if (cfg.Tier != QualityTier.Low)
                    visual.CandleLights.Add(MakeCandleLight(sway.transform,
                        new Vector3(0f, topCanastilla + 0.4f, -spec.Length * 0.25f), cfg));
                visual.Height = spec.TotalHeightCarried;
                return visual;
            }

            float hl = spec.Length * 0.5f;
            float hw = spec.Width * 0.5f;

            var wood = new MeshBuilder();     // parihuela + structure
            var gold = new MeshBuilder();     // canastilla, respiraderos, candelabra
            var cloth = new MeshBuilder();    // faldones, bambalinas, the Virgin's mantle
            var light = new MeshBuilder();    // candle flames and glass

            // --- parihuela: the frame the costaleros actually carry ---
            wood.AddBox(new Vector3(0f, 0.06f, 0f), new Vector3(spec.Width, 0.12f, spec.Length),
                        Palette.DoorWood * 1.2f);
            for (int t = 0; t < spec.Trabajaderas; t++)
            {
                float z = Mathf.Lerp(-hl + 0.3f, hl - 0.3f, t / (float)(spec.Trabajaderas - 1));
                wood.AddBox(new Vector3(0f, 0.00f, z), new Vector3(spec.Width + 0.06f, 0.1f, 0.09f),
                            Palette.DoorWood);
            }

            // --- canastilla / parihuela sides: carved and gilded ---
            float cb = 0.12f;
            float ch = spec.CanastillaHeight;
            gold.AddBox(new Vector3(0f, cb + ch * 0.5f, 0f),
                        new Vector3(spec.Width * 0.94f, ch, spec.Length * 0.94f), Palette.GoldDark);

            // respiraderos: the pierced band around the base, through which the costaleros breathe
            for (int side = 0; side < 4; side++)
            {
                bool lengthwise = side < 2;
                float sign = (side % 2 == 0) ? 1f : -1f;
                float span = lengthwise ? spec.Length : spec.Width;
                int panels = Mathf.Max(3, Mathf.RoundToInt(span / 0.42f));
                for (int p = 0; p < panels; p++)
                {
                    float u = Mathf.Lerp(-span * 0.46f, span * 0.46f, p / (float)(panels - 1));
                    Vector3 pos = lengthwise
                        ? new Vector3(sign * hw * 0.96f, cb + ch * 0.32f, u)
                        : new Vector3(u, cb + ch * 0.32f, sign * hl * 0.96f);
                    Vector3 size = lengthwise
                        ? new Vector3(0.07f, ch * 0.5f, 0.22f)
                        : new Vector3(0.22f, ch * 0.5f, 0.07f);
                    gold.AddBox(pos, size, Palette.Gold);
                }
            }

            // the moulded top rim of the canastilla
            gold.AddBox(new Vector3(0f, cb + ch + 0.05f, 0f),
                        new Vector3(spec.Width * 1.02f, 0.12f, spec.Length * 1.02f), Palette.Gold);

            // --- faldones: the skirts that hide the costaleros from the street ---
            float faldonTop = cb + 0.02f;
            float faldonBottom = -(spec.CarryHeight - 0.26f);
            Color velvet = spec.Kind == PasoKind.Palio ? Palette.Faldon : Palette.PalioBlue;
            AddSkirt(cloth, spec.Width * 0.99f, spec.Length * 0.99f, faldonTop, faldonBottom, velvet);

            // --- candelería: banks of candles rising towards the front ---
            int rows = spec.Kind == PasoKind.Palio ? 5 : 3;
            for (int r = 0; r < rows; r++)
            {
                float z = hl - 0.30f - r * 0.26f;
                float candleH = 0.62f - r * 0.07f;
                int count = 7 - r;
                for (int i = 0; i < count; i++)
                {
                    float x = Mathf.Lerp(-hw * 0.76f, hw * 0.76f, count == 1 ? 0.5f : i / (float)(count - 1));
                    Vector3 b = new Vector3(x, cb + ch + 0.11f, z);
                    gold.AddCylinder(b, 0.035f, 0.1f, 6, Palette.Gold);
                    gold.AddCylinder(b + Vector3.up * 0.1f, 0.022f, candleH, 6, Palette.Wax);
                    light.AddCone(b + Vector3.up * (0.1f + candleH), 0.022f, 0.08f, 5, Palette.Flame);
                }
            }

            float topOfCanastilla = cb + ch + 0.11f;

            if (spec.Kind == PasoKind.Palio)
            {
                BuildPalio(spec, visual, sway.transform, mats, gold, cloth, light, topOfCanastilla, hw, hl);
                BuildVirgen(cloth, gold, topOfCanastilla, spec);
            }
            else
            {
                BuildMisterio(cloth, gold, topOfCanastilla, spec);
            }

            // --- llamador: the knocker the capataz uses to call the levantá ---
            gold.AddBox(new Vector3(0f, cb + ch * 0.62f, hl * 0.99f), new Vector3(0.17f, 0.17f, 0.06f),
                        Palette.Gold);

            wood.ToGameObject("Parihuela", sway.transform, mats.City, false, cfg.Shadows);
            gold.ToGameObject("Canastilla", sway.transform, mats.Metal, false, cfg.Shadows);
            cloth.ToGameObject("Faldones", sway.transform, mats.Cloth, false, false);
            light.ToGameObject("Cera", sway.transform, mats.Emissive, false, false);

            // Two warm lights carry the candlelight onto the facades either side.
            visual.CandleLights.Add(MakeCandleLight(sway.transform,
                new Vector3(0f, topOfCanastilla + 0.5f, hl * 0.5f), cfg));
            if (cfg.Tier != QualityTier.Low)
                visual.CandleLights.Add(MakeCandleLight(sway.transform,
                    new Vector3(0f, topOfCanastilla + 0.4f, -hl * 0.5f), cfg));

            visual.Height = spec.TotalHeightCarried;
            return visual;
        }

        static Light MakeCandleLight(Transform parent, Vector3 local, GameConfig cfg)
        {
            var go = new GameObject("LuzCera");
            go.transform.SetParent(parent, false);
            go.transform.localPosition = local;
            var l = go.AddComponent<Light>();
            l.type = LightType.Point;
            l.color = Palette.CandleLight;
            l.intensity = 2.1f;
            l.range = 13f;
            l.shadows = cfg.Shadows && cfg.Tier == QualityTier.High ? LightShadows.Soft : LightShadows.None;
            return l;
        }

        static void AddSkirt(MeshBuilder mb, float width, float length, float top, float bottom,
                             Color color)
        {
            float hw = width * 0.5f, hl = length * 0.5f;
            // gentle folds, so the cloth does not read as a flat box
            int segs = 14;
            for (int side = 0; side < 4; side++)
            {
                bool lengthwise = side < 2;
                float sign = (side % 2 == 0) ? 1f : -1f;
                float span = lengthwise ? length : width;
                for (int s = 0; s < segs; s++)
                {
                    float u0 = Mathf.Lerp(-span * 0.5f, span * 0.5f, s / (float)segs);
                    float u1 = Mathf.Lerp(-span * 0.5f, span * 0.5f, (s + 1) / (float)segs);
                    float f0 = Mathf.Sin(s * 1.7f) * 0.018f;
                    float f1 = Mathf.Sin((s + 1) * 1.7f) * 0.018f;
                    Vector3 a, b, c, d;
                    if (lengthwise)
                    {
                        float x = sign * hw;
                        a = new Vector3(x + f0 * sign, top, u0);
                        b = new Vector3(x + f1 * sign, top, u1);
                        c = new Vector3(x + f1 * sign * 2.2f, bottom, u1);
                        d = new Vector3(x + f0 * sign * 2.2f, bottom, u0);
                    }
                    else
                    {
                        float z = sign * hl;
                        a = new Vector3(u0, top, z + f0 * sign);
                        b = new Vector3(u1, top, z + f1 * sign);
                        c = new Vector3(u1, bottom, z + f1 * sign * 2.2f);
                        d = new Vector3(u0, bottom, z + f0 * sign * 2.2f);
                    }
                    mb.AddQuad(a, b, c, d, color * (0.86f + 0.14f * Mathf.Abs(Mathf.Sin(s * 1.7f))));
                }
            }
        }

        static void BuildPalio(PasoSpec spec, PasoVisual visual, Transform parent,
                               MaterialLibrary mats, MeshBuilder gold, MeshBuilder cloth,
                               MeshBuilder light, float baseY, float hw, float hl)
        {
            var palio = new GameObject("Palio");
            palio.transform.SetParent(parent, false);
            visual.PalioRoot = palio.transform;

            float roofY = baseY + spec.VaralHeight;

            // --- varales: six silver poles a side ---
            int perSide = 6;
            for (int side = -1; side <= 1; side += 2)
            {
                for (int i = 0; i < perSide; i++)
                {
                    float z = Mathf.Lerp(-hl * 0.88f, hl * 0.88f, i / (float)(perSide - 1));
                    Vector3 b = new Vector3(side * hw * 0.88f, baseY, z);
                    gold.AddCylinder(b, 0.035f, spec.VaralHeight, 6, Palette.Silver);
                    // the knops that break the shaft of a varal
                    for (int k = 1; k <= 3; k++)
                        gold.AddCylinder(b + Vector3.up * (spec.VaralHeight * k / 4f), 0.055f, 0.09f, 6,
                                         Palette.Silver * 0.92f);
                }
            }

            // --- techo de palio ---
            var roof = new MeshBuilder();
            roof.AddBox(new Vector3(0f, roofY + 0.05f, 0f),
                        new Vector3(spec.Width * 0.95f, 0.09f, spec.Length * 0.92f), Palette.PalioVelvet);
            // the embroidered underside, seen from the street as it passes
            roof.AddBox(new Vector3(0f, roofY - 0.02f, 0f),
                        new Vector3(spec.Width * 0.90f, 0.03f, spec.Length * 0.88f), Palette.Gold * 0.7f);

            // --- bambalinas: the valances hanging from the roof, fringed and swinging ---
            float bamboTop = roofY;
            float bamboBottom = roofY - 0.46f;
            for (int side = 0; side < 4; side++)
            {
                bool lengthwise = side < 2;
                float sign = (side % 2 == 0) ? 1f : -1f;
                float span = lengthwise ? spec.Length * 0.92f : spec.Width * 0.95f;
                int segs = 16;
                for (int s = 0; s < segs; s++)
                {
                    float u0 = Mathf.Lerp(-span * 0.5f, span * 0.5f, s / (float)segs);
                    float u1 = Mathf.Lerp(-span * 0.5f, span * 0.5f, (s + 1) / (float)segs);
                    // scalloped lower edge
                    float d0 = bamboBottom - Mathf.Abs(Mathf.Sin(s * 0.9f)) * 0.07f;
                    float d1 = bamboBottom - Mathf.Abs(Mathf.Sin((s + 1) * 0.9f)) * 0.07f;
                    Vector3 a, b, c, d;
                    if (lengthwise)
                    {
                        float x = sign * spec.Width * 0.475f;
                        a = new Vector3(x, bamboTop, u0); b = new Vector3(x, bamboTop, u1);
                        c = new Vector3(x, d1, u1); d = new Vector3(x, d0, u0);
                    }
                    else
                    {
                        float z = sign * spec.Length * 0.46f;
                        a = new Vector3(u0, bamboTop, z); b = new Vector3(u1, bamboTop, z);
                        c = new Vector3(u1, d1, z); d = new Vector3(u0, d0, z);
                    }
                    roof.AddQuad(a, b, c, d, Palette.PalioVelvet * 1.15f);
                }
            }
            roof.ToGameObject("TechoPalio", palio.transform, mats.Cloth, false, false);
        }

        static void BuildVirgen(MeshBuilder cloth, MeshBuilder gold, float baseY, PasoSpec spec)
        {
            // A simple robed figure: the silhouette under the canopy is what reads at night.
            float y = baseY + 0.05f;
            float z = -spec.Length * 0.12f;

            // peana
            gold.AddCylinder(new Vector3(0f, y, z), 0.42f, 0.18f, 10, Palette.Gold);
            y += 0.18f;
            // manto: a wide cone sweeping back off the shoulders
            cloth.AddCone(new Vector3(0f, y, z - 0.1f), 0.78f, 1.34f, 12, Palette.PalioVelvet * 1.1f);
            cloth.AddCone(new Vector3(0f, y, z), 0.46f, 1.26f, 10, Palette.Flowers * 0.92f);
            // head and halo
            cloth.AddCylinder(new Vector3(0f, y + 1.14f, z), 0.10f, 0.2f, 8, Palette.Skin[0]);
            gold.AddCylinder(new Vector3(0f, y + 1.33f, z), 0.26f, 0.025f, 12, Palette.Gold);
            for (int i = 0; i < 12; i++)
            {
                float a = i / 12f * Mathf.PI * 2f;
                gold.AddBox(new Vector3(Mathf.Cos(a) * 0.3f, y + 1.40f, z + Mathf.Sin(a) * 0.3f),
                            new Vector3(0.02f, 0.16f, 0.02f), Palette.Gold);
            }

            // monte de flores at the front
            for (int i = 0; i < 26; i++)
            {
                float a = i * 2.39996f;
                float r = 0.1f + 0.52f * Mathf.Sqrt(i / 26f);
                var p = new Vector3(Mathf.Cos(a) * r, baseY + 0.1f, spec.Length * 0.30f + Mathf.Sin(a) * r * 0.5f);
                cloth.AddCone(p, 0.07f, 0.16f, 5, Palette.Flowers);
                cloth.AddCylinder(p + Vector3.down * 0.06f, 0.015f, 0.07f, 4, Palette.FlowerStem);
            }
        }

        static void BuildMisterio(MeshBuilder cloth, MeshBuilder gold, float baseY, PasoSpec spec)
        {
            // Cross and figures: again, massing for the silhouette rather than a carved image.
            float y = baseY + 0.05f;
            gold.AddBox(new Vector3(0f, y + 1.55f, -0.2f), new Vector3(0.14f, 3.1f, 0.14f), Palette.DoorWood);
            gold.AddBox(new Vector3(0f, y + 2.35f, -0.2f), new Vector3(1.7f, 0.14f, 0.14f), Palette.DoorWood);
            cloth.AddCone(new Vector3(0f, y + 1.55f, -0.2f), 0.26f, 0.95f, 8, Palette.Skin[1]);

            for (int i = 0; i < 4; i++)
            {
                float a = i / 4f * Mathf.PI * 2f + 0.6f;
                var p = new Vector3(Mathf.Cos(a) * 0.85f, y, spec.Length * 0.08f + Mathf.Sin(a) * 0.75f);
                cloth.AddCone(p, 0.3f, 1.42f, 8, Palette.CrowdClothes[i % Palette.CrowdClothes.Length]);
                cloth.AddCylinder(p + Vector3.up * 1.42f, 0.11f, 0.2f, 6, Palette.Skin[i % Palette.Skin.Length]);
            }
        }
    }
}
