using UnityEngine;
using Granada.Data;

namespace Granada.Core
{
    /// <summary>
    /// Runtime materials. Everything is vertex coloured, so the whole city needs only a
    /// handful of materials and batches aggressively on mobile GPUs.
    /// </summary>
    public class MaterialLibrary
    {
        public Material City;        // lit, shadow receiving
        public Material Cloth;       // double sided, wrapped lighting (robes, canopy, banners)
        public Material Emissive;    // candles, lamps, lit windows
        public Material Skin;        // same as City but tuned
        public Material Metal;       // gold / silver with some smoothness
        public Material Crowd;       // cheapest tier for distant spectators

        public static MaterialLibrary Build(bool highQuality)
        {
            var lib = new MaterialLibrary();

            Shader city = Shader.Find(highQuality ? "Granada/CityVertexColor"
                                                  : "Granada/CityVertexColorMobile");
            if (city == null) city = Shader.Find("Granada/CityVertexColorMobile");
            if (city == null) city = Shader.Find("Diffuse");

            // Note: UnityEngine.Object overrides ==, so never use ?? on a Shader handle.
            Shader cloth = Shader.Find("Granada/ClothVertexColor");
            if (cloth == null) cloth = city;
            Shader emissive = Shader.Find("Granada/EmissiveVertexColor");
            if (emissive == null) emissive = city;

            lib.City = new Material(city) { name = "GranadaCity" };
            SetIfHas(lib.City, "_Glossiness", 0.10f);
            SetIfHas(lib.City, "_Metallic", 0f);

            lib.Skin = new Material(city) { name = "GranadaSkin" };
            SetIfHas(lib.Skin, "_Glossiness", 0.22f);

            lib.Metal = new Material(city) { name = "GranadaMetal" };
            SetIfHas(lib.Metal, "_Glossiness", 0.74f);
            SetIfHas(lib.Metal, "_Metallic", 0.85f);

            lib.Cloth = new Material(cloth) { name = "GranadaCloth" };
            lib.Emissive = new Material(emissive) { name = "GranadaEmissive" };
            SetIfHas(lib.Emissive, "_Boost", 1.5f);

            lib.Crowd = new Material(city) { name = "GranadaCrowd" };
            SetIfHas(lib.Crowd, "_Glossiness", 0.05f);

            // Materials created at runtime are not referenced by any asset, so keep them
            // alive explicitly for the lifetime of the session.
            Object.DontDestroyOnLoad(lib.City);
            Object.DontDestroyOnLoad(lib.Cloth);
            Object.DontDestroyOnLoad(lib.Emissive);
            Object.DontDestroyOnLoad(lib.Skin);
            Object.DontDestroyOnLoad(lib.Metal);
            Object.DontDestroyOnLoad(lib.Crowd);
            return lib;
        }

        static void SetIfHas(Material m, string property, float value)
        {
            if (m != null && m.HasProperty(property)) m.SetFloat(property, value);
        }
    }
}
