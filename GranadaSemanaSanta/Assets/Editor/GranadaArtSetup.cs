using System.IO;
using UnityEditor;
using UnityEngine;
using Granada.Art;

namespace Granada.EditorTools
{
    /// <summary>
    /// Configura los recursos producidos en Blender.
    ///
    /// Marca los mapas de normales y de datos, ajusta los importadores y crea un material
    /// por modelo. Se ejecuta desde el menu Granada y antes de cada compilacion.
    /// </summary>
    public static class GranadaArtSetup
    {
        const string Modelos = "Assets/Resources/Art/Models";
        const string Texturas = "Assets/Resources/Art/Textures";
        const string Materiales = "Assets/Resources/Art/Materials";

        static readonly string[] Personajes =
        {
            "Nazareno", "Costalero", "MusicoCorneta", "MusicoTambor",
            "CruzDeGuia", "Estandarte", "Acolito", "Monaguillo", "Presidencia", "Capataz",
            "Publico1", "Publico2", "Publico3", "Publico4"
        };

        [MenuItem("Granada/Preparar modelos y texturas de Blender")]
        public static void Preparar()
        {
            int texturas = PrepararTexturas();
            int modelos = PrepararModelos();
            int materiales = CrearMateriales();
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log($"[Granada] Recursos preparados: {texturas} texturas, " +
                      $"{modelos} modelos, {materiales} materiales.");
        }

        // ------------------------------------------------------------------ texturas

        static int PrepararTexturas()
        {
            if (!Directory.Exists(Texturas)) return 0;
            int n = 0;
            foreach (string ruta in Directory.GetFiles(Texturas, "*.png"))
            {
                var imp = AssetImporter.GetAtPath(ruta.Replace('\\', '/')) as TextureImporter;
                if (imp == null) continue;

                string nombre = Path.GetFileNameWithoutExtension(ruta);
                bool normal = nombre.EndsWith("_Normal");
                bool datos = nombre.EndsWith("_MetallicSmoothness") ||
                             nombre.EndsWith("_AO") ||
                             nombre.EndsWith("_Roughness") ||
                             nombre.EndsWith("_Metallic");

                var tipo = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
                bool lineal = normal || datos;    // solo el color base es sRGB

                if (imp.textureType == tipo && imp.sRGBTexture == !lineal &&
                    imp.mipmapEnabled) continue;

                imp.textureType = tipo;
                imp.sRGBTexture = !lineal;
                imp.mipmapEnabled = true;
                imp.streamingMipmaps = true;
                imp.maxTextureSize = 2048;
                imp.textureCompression = TextureImporterCompression.Compressed;
                imp.SaveAndReimport();
                n++;
            }
            return n;
        }

        // ------------------------------------------------------------------ modelos

        static int PrepararModelos()
        {
            if (!Directory.Exists(Modelos)) return 0;
            int n = 0;
            foreach (string ruta in Directory.GetFiles(Modelos, "*.fbx"))
            {
                string path = ruta.Replace('\\', '/');
                var imp = AssetImporter.GetAtPath(path) as ModelImporter;
                if (imp == null) continue;

                string nombre = Path.GetFileNameWithoutExtension(path);
                bool esPersonaje = System.Array.IndexOf(Personajes, nombre) >= 0;

                imp.globalScale = 1f;
                imp.importNormals = ModelImporterNormals.Import;
                imp.importTangents = ModelImporterTangents.CalculateMikk;
                imp.materialImportMode = ModelImporterMaterialImportMode.None;
                imp.importCameras = false;
                imp.importLights = false;
                imp.isReadable = false;
                imp.meshCompression = ModelImporterMeshCompression.Medium;

                if (esPersonaje)
                {
                    // Generic y sin optimizar la jerarquia: FiguraAnimada mueve los huesos.
                    imp.animationType = ModelImporterAnimationType.Generic;
                    imp.optimizeGameObjects = false;
                    imp.importAnimation = false;
                }
                else
                {
                    imp.animationType = ModelImporterAnimationType.None;
                    imp.importAnimation = false;
                }

                imp.SaveAndReimport();
                n++;
            }
            return n;
        }

        /// <summary>
        /// Un material Standard por modelo, guardado como asset: asi el APK conserva las
        /// variantes del shader que usan (normales, metalicidad, emision).
        /// </summary>
        static int CrearMateriales()
        {
            Directory.CreateDirectory(Materiales);
            AssetDatabase.Refresh();
            int n = 0;
            foreach (string ruta in Directory.GetFiles(Modelos, "*.fbx"))
            {
                string nombre = Path.GetFileNameWithoutExtension(ruta);
                string destino = Materiales + "/Mat_" + nombre + ".mat";
                var mat = AssetDatabase.LoadAssetAtPath<Material>(destino);
                if (mat == null)
                {
                    mat = new Material(Shader.Find("Standard"));
                    AssetDatabase.CreateAsset(mat, destino);
                }
                ArtLibrary.Configurar(mat, s => AssetDatabase.LoadAssetAtPath<Texture2D>(
                    Texturas + "/" + nombre + s + ".png"));
                EditorUtility.SetDirty(mat);
                n++;
            }
            return n;
        }
    }
}
