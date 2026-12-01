using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using Granada.Util;

namespace Granada.EditorTools
{
    /// <summary>
    /// Configura los recursos producidos en Blender.
    ///
    /// Unity no sabe por si solo que un PNG llamado *_Normal es un mapa de
    /// normales, ni que un FBX de personaje trae varios ciclos concatenados en
    /// una sola accion. Esto lo resuelve: marca las texturas, pone los
    /// personajes como Humanoid, recorta los clips segun el .clips.json que
    /// acompanya a cada FBX y crea un Animator Controller por personaje.
    ///
    /// Se ejecuta desde el menu Granada, y tambien solo la primera vez que se
    /// abre el proyecto.
    /// </summary>
    public static class GranadaArtSetup
    {
        const string Modelos = "Assets/Resources/Art/Models";
        const string Texturas = "Assets/Resources/Art/Textures";
        const string Controladores = "Assets/Resources/Art/Animators";

        static readonly string[] Personajes = { "Nazareno", "Costalero", "Musico", "Publico" };

        [MenuItem("Granada/Preparar modelos y texturas de Blender")]
        public static void Preparar()
        {
            int texturas = PrepararTexturas();
            int modelos = PrepararModelos();
            int animadores = CrearAnimadores();
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log($"[Granada] Recursos preparados: {texturas} texturas, " +
                      $"{modelos} modelos, {animadores} controladores de animacion.");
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
                imp.importMaterials = false;      // los materiales los monta ArtLibrary
                imp.importCameras = false;
                imp.importLights = false;
                imp.isReadable = false;
                imp.meshCompression = ModelImporterMeshCompression.Medium;

                if (esPersonaje)
                {
                    imp.animationType = ModelImporterAnimationType.Human;
                    imp.importAnimation = true;
                    var clips = LeerClips(Path.Combine(Modelos, nombre + ".clips.json"));
                    if (clips.Count > 0) imp.clipAnimations = clips.ToArray();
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
        /// Lee el .clips.json que escribe el exportador de Blender: cada ciclo
        /// con su rango de fotogramas.
        /// </summary>
        static List<ModelImporterClipAnimation> LeerClips(string ruta)
        {
            var lista = new List<ModelImporterClipAnimation>();
            if (!File.Exists(ruta)) return lista;

            var raiz = JsonValue.Parse(File.ReadAllText(ruta));
            var arr = raiz["clips"];
            if (arr == null) return lista;

            for (int i = 0; i < arr.Count; i++)
            {
                var c = arr[i];
                lista.Add(new ModelImporterClipAnimation
                {
                    name = c["nombre"].AsString("Clip" + i),
                    firstFrame = c["inicio"].AsInt(),
                    lastFrame = c["fin"].AsInt(1),
                    loopTime = c["bucle"] != null && c["bucle"].Bool,
                    loopPose = c["bucle"] != null && c["bucle"].Bool,
                });
            }
            return lista;
        }

        // ------------------------------------------------------------------ animadores

        static int CrearAnimadores()
        {
            if (!Directory.Exists(Modelos)) return 0;
            Directory.CreateDirectory(Controladores);
            int n = 0;

            foreach (string personaje in Personajes)
            {
                string fbx = Modelos + "/" + personaje + ".fbx";
                if (!File.Exists(fbx)) continue;

                string destino = Controladores + "/" + personaje + ".controller";
                var ctrl = AssetDatabase.LoadAssetAtPath<AnimatorController>(destino);
                if (ctrl == null) ctrl = AnimatorController.CreateAnimatorControllerAtPath(destino);

                var maquina = ctrl.layers[0].stateMachine;
                var existentes = new HashSet<string>();
                foreach (var st in maquina.states) existentes.Add(st.state.name);

                // Un parametro por estado: el juego los activa segun lo que hace
                // la cuadrilla (andar, racheo, iguala...).
                bool tieneVel = false;
                foreach (var p in ctrl.parameters) if (p.name == "Velocidad") tieneVel = true;
                if (!tieneVel) ctrl.AddParameter("Velocidad", AnimatorControllerParameterType.Float);

                foreach (Object sub in AssetDatabase.LoadAllAssetsAtPath(fbx))
                {
                    var clip = sub as AnimationClip;
                    if (clip == null || clip.name.StartsWith("__preview")) continue;
                    if (existentes.Contains(clip.name)) continue;

                    var estado = maquina.AddState(clip.name);
                    estado.motion = clip;
                    if (maquina.defaultState == null) maquina.defaultState = estado;
                    existentes.Add(clip.name);
                }
                EditorUtility.SetDirty(ctrl);
                n++;
            }
            return n;
        }
    }
}
