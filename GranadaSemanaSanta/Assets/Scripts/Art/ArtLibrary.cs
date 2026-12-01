using System.Collections.Generic;
using UnityEngine;
using Granada.Core;
using Granada.Util;

namespace Granada.Art
{
    /// <summary>
    /// Carga los modelos y las texturas producidos en Blender.
    ///
    /// Los FBX viven en Resources/Art/Models y sus mapas en Resources/Art/Textures.
    /// Unity no los liga solo — el horneado produce PNG sueltos, no texturas
    /// embebidas — asi que aqui se construye el material y se asigna a todos los
    /// renderers del modelo.
    ///
    /// Todo se cachea: un paso, una iglesia o un nazareno se cargan una vez y se
    /// instancian tantas veces como haga falta.
    /// </summary>
    public static class ArtLibrary
    {
        const string RutaModelos = "Art/Models/";
        const string RutaTexturas = "Art/Textures/";

        static readonly Dictionary<string, GameObject> _modelos = new Dictionary<string, GameObject>();
        static readonly Dictionary<string, Material> _materiales = new Dictionary<string, Material>();
        static bool _avisado;

        /// <summary>True si los recursos de Blender estan presentes en el proyecto.</summary>
        public static bool Disponible(string nombre)
        {
            return Modelo(nombre) != null;
        }

        public static GameObject Modelo(string nombre)
        {
            GameObject cacheado;
            if (_modelos.TryGetValue(nombre, out cacheado)) return cacheado;

            var prefab = Resources.Load<GameObject>(RutaModelos + nombre);
            _modelos[nombre] = prefab;
            if (prefab == null && !_avisado)
            {
                _avisado = true;
                Debug.LogWarning("[Granada] No se encuentran los modelos en Resources/" +
                                 RutaModelos + ". El juego seguira con la geometria " +
                                 "generada por codigo, que es la version de respaldo.");
            }
            return prefab;
        }

        /// <summary>
        /// Material PBR del modelo: color base, metalicidad+suavizado empaquetados,
        /// normales y oclusion. Si falta el shader Standard se cae a uno movil.
        /// </summary>
        public static Material Material(string nombre)
        {
            Material cacheado;
            if (_materiales.TryGetValue(nombre, out cacheado)) return cacheado;

            var albedo = Resources.Load<Texture2D>(RutaTexturas + nombre + "_Albedo");
            if (albedo == null)
            {
                _materiales[nombre] = null;
                return null;
            }

            Shader shader = Shader.Find("Standard");
            if (shader == null) shader = Shader.Find("Mobile/Diffuse");
            var mat = new Material(shader) { name = "Mat_" + nombre };
            mat.SetTexture("_MainTex", albedo);

            var metal = Resources.Load<Texture2D>(RutaTexturas + nombre + "_MetallicSmoothness");
            if (metal != null && mat.HasProperty("_MetallicGlossMap"))
            {
                mat.SetTexture("_MetallicGlossMap", metal);
                mat.EnableKeyword("_METALLICGLOSSMAP");
                if (mat.HasProperty("_GlossMapScale")) mat.SetFloat("_GlossMapScale", 1f);
            }

            var normal = Resources.Load<Texture2D>(RutaTexturas + nombre + "_Normal");
            if (normal != null && mat.HasProperty("_BumpMap"))
            {
                mat.SetTexture("_BumpMap", normal);
                mat.EnableKeyword("_NORMALMAP");
            }

            var ao = Resources.Load<Texture2D>(RutaTexturas + nombre + "_AO");
            if (ao != null && mat.HasProperty("_OcclusionMap"))
            {
                mat.SetTexture("_OcclusionMap", ao);
                mat.EnableKeyword("_OCCLUSIONMAP");
            }

            Object.DontDestroyOnLoad(mat);
            _materiales[nombre] = mat;
            return mat;
        }

        /// <summary>
        /// Instancia un modelo con su material ya puesto. Devuelve null si el
        /// recurso no esta, para que quien llame use su respaldo procedural.
        /// </summary>
        public static GameObject Instanciar(string nombre, Transform padre,
                                            Vector3 posicion, Quaternion rotacion,
                                            bool sombras = true)
        {
            var prefab = Modelo(nombre);
            if (prefab == null) return null;

            var go = Object.Instantiate(prefab, posicion, rotacion, padre);
            go.name = nombre;
            AplicarMaterial(go, nombre, sombras);
            return go;
        }

        public static void AplicarMaterial(GameObject go, string nombre, bool sombras = true)
        {
            var mat = Material(nombre);
            var renderers = go.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                if (mat != null) renderers[i].sharedMaterial = mat;
                renderers[i].shadowCastingMode = sombras
                    ? UnityEngine.Rendering.ShadowCastingMode.On
                    : UnityEngine.Rendering.ShadowCastingMode.Off;
                renderers[i].receiveShadows = sombras;
            }
        }

        /// <summary>
        /// Datos de colocacion que acompanyan a la iglesia: donde esta su
        /// centroide en el mapa y donde cae la puerta dentro del modelo.
        /// </summary>
        public static JsonValue Colocacion(string nombre)
        {
            var texto = Resources.Load<TextAsset>(RutaModelos + nombre + ".placement");
            if (texto == null) return null;
            return JsonValue.Parse(texto.text);
        }

        public static void Limpiar()
        {
            _modelos.Clear();
            _materiales.Clear();
            _avisado = false;
        }
    }
}
