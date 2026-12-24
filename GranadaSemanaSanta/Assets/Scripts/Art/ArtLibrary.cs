using System.Collections.Generic;
using UnityEngine;
using Granada.Util;

namespace Granada.Art
{
    /// <summary>
    /// Carga los modelos producidos en Blender (Resources/Art/Models) con su material.
    ///
    /// Ejes: con la exportacion FBX habitual, un punto (x, y, z) de Blender aparece en
    /// Unity como (-x, z, -y). Lo que mira a -Y en Blender mira a +Z en Unity.
    /// </summary>
    public static class ArtLibrary
    {
        const string RutaModelos = "Art/Models/";
        const string RutaTexturas = "Art/Textures/";
        const string RutaMateriales = "Art/Materials/Mat_";

        static readonly Dictionary<string, GameObject> _modelos = new Dictionary<string, GameObject>();
        static readonly Dictionary<string, Material> _materiales = new Dictionary<string, Material>();

        public static bool Disponible(string nombre) { return Modelo(nombre) != null; }

        public static GameObject Modelo(string nombre)
        {
            GameObject g;
            if (_modelos.TryGetValue(nombre, out g)) return g;
            g = Resources.Load<GameObject>(RutaModelos + nombre);
            _modelos[nombre] = g;
            if (g == null)
                Debug.LogWarning("[Granada] Falta el modelo " + nombre + ": se usa geometria de respaldo.");
            return g;
        }

        /// <summary>
        /// El material preparado por el editor (GranadaArtSetup). Hace falta que sea un
        /// asset: las variantes del shader Standard que nadie referencia se eliminan al
        /// compilar el APK. Montarlo aqui es solo el respaldo para probar en el editor.
        /// </summary>
        public static Material Material(string nombre)
        {
            Material m;
            if (_materiales.TryGetValue(nombre, out m)) return m;
            m = Resources.Load<Material>(RutaMateriales + nombre);
            if (m == null)
            {
                var shader = Shader.Find("Standard");
                if (shader != null)
                {
                    m = new Material(shader) { name = "Mat_" + nombre };
                    Configurar(m, s => Resources.Load<Texture2D>(RutaTexturas + nombre + s));
                }
            }
            _materiales[nombre] = m;
            return m;
        }

        /// <summary>Asigna los mapas horneados a un material Standard. Lo usa tambien el editor.</summary>
        public static void Configurar(Material m, System.Func<string, Texture2D> cargar)
        {
            m.SetTexture("_MainTex", cargar("_Albedo"));
            var metal = cargar("_MetallicSmoothness");
            if (metal != null)
            {
                m.SetTexture("_MetallicGlossMap", metal);
                m.SetFloat("_GlossMapScale", 1f);
                m.EnableKeyword("_METALLICGLOSSMAP");
            }
            var normal = cargar("_Normal");
            if (normal != null) { m.SetTexture("_BumpMap", normal); m.EnableKeyword("_NORMALMAP"); }
            var ao = cargar("_AO");
            if (ao != null) m.SetTexture("_OcclusionMap", ao);
            var luz = cargar("_Emission");
            if (luz != null)
            {
                m.SetTexture("_EmissionMap", luz);
                m.SetColor("_EmissionColor", Color.white * 2.2f);
                m.EnableKeyword("_EMISSION");
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            }
            m.enableInstancing = true;
        }

        /// <summary>
        /// Instancia un modelo dentro de un contenedor colocado en coordenadas LOCALES del
        /// padre. El contenedor es necesario: la raiz de un FBX trae su propia rotacion y
        /// escala de conversion de ejes, y escribir encima de ella tumba el modelo.
        /// Devuelve null si falta el recurso.
        /// </summary>
        public static GameObject Instanciar(string nombre, Transform padre, Vector3 posicionLocal,
                                            Quaternion rotacionLocal, bool sombras = true)
        {
            var prefab = Modelo(nombre);
            if (prefab == null) return null;

            var caja = new GameObject(nombre);
            caja.transform.SetParent(padre, false);
            caja.transform.localPosition = posicionLocal;
            caja.transform.localRotation = rotacionLocal;
            var go = Object.Instantiate(prefab, caja.transform, false);

            // Los FBX con piezas _LOD0 y _LOD1 llegan con su LODGroup ya montado por Unity;
            // solo se ajusta a que distancia cambia y cuando deja de dibujarse.
            var lod = go.GetComponentInChildren<LODGroup>();
            if (lod != null)
            {
                var niveles = lod.GetLODs();
                if (niveles.Length > 1)
                {
                    niveles[0].screenRelativeTransitionHeight = 0.35f;
                    niveles[1].screenRelativeTransitionHeight = 0.015f;
                    lod.SetLODs(niveles);
                }
            }

            var mat = Material(nombre);
            var rs = go.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < rs.Length; i++)
            {
                if (mat != null)
                {
                    var mats = new Material[Mathf.Max(1, rs[i].sharedMaterials.Length)];
                    for (int k = 0; k < mats.Length; k++) mats[k] = mat;
                    rs[i].sharedMaterials = mats;
                }
                rs[i].shadowCastingMode = sombras ? UnityEngine.Rendering.ShadowCastingMode.On
                                                  : UnityEngine.Rendering.ShadowCastingMode.Off;
                rs[i].receiveShadows = sombras;
            }
            return caja;
        }

        public static JsonValue Colocacion(string nombre)
        {
            var t = Resources.Load<TextAsset>(RutaModelos + nombre + ".placement");
            return t == null ? null : JsonValue.Parse(t.text);
        }
    }
}
