using UnityEditor;
using UnityEditor.Build;
using UnityEngine;
using UnityEngine.Rendering;

namespace Granada.EditorTools
{
    /// <summary>
    /// Configures the project for Android the first time it is opened, so that cloning the
    /// repository and pressing Build is enough. Everything here can also be re-applied from
    /// the Granada menu.
    /// </summary>
    [InitializeOnLoad]
    public static class GranadaProjectSetup
    {
        const string ScenePath = "Assets/Scenes/Boot.unity";
        const string AppliedKey = "Granada.SetupApplied.v1";

        static GranadaProjectSetup()
        {
            // Defer: the asset database is not ready while static constructors run.
            EditorApplication.delayCall += () =>
            {
                if (SessionState.GetBool(AppliedKey, false)) return;
                SessionState.SetBool(AppliedKey, true);
                if (!EditorPrefs.GetBool(AppliedKey, false))
                {
                    Apply();
                    EditorPrefs.SetBool(AppliedKey, true);
                }
                else
                {
                    EnsureSceneInBuild();
                }
            };
        }

        [MenuItem("Granada/Configurar proyecto para Android")]
        public static void Apply()
        {
            PlayerSettings.companyName = "Hermandad Digital";
            PlayerSettings.productName = "Semana Santa Granada";
            PlayerSettings.bundleVersion = "0.1.0";

            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android,
                                                    "com.granadadigital.semanasanta");

            // Landscape: a procession is wider than it is tall.
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.LandscapeLeft;
            PlayerSettings.allowedAutorotateToLandscapeLeft = true;
            PlayerSettings.allowedAutorotateToLandscapeRight = true;
            PlayerSettings.allowedAutorotateToPortrait = false;
            PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;

            // Linear colour with ES3/Vulkan: needed for the night lighting to read properly.
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[]
            {
                GraphicsDeviceType.Vulkan,
                GraphicsDeviceType.OpenGLES3
            });
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);

            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel24;
            PlayerSettings.Android.targetSdkVersion = AndroidSdkVersions.AndroidApiLevelAuto;
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARMv7 |
                                                         AndroidArchitecture.ARM64;
            PlayerSettings.Android.forceInternetPermission = false;
            PlayerSettings.Android.startInFullscreen = true;
            PlayerSettings.Android.renderOutsideSafeArea = true;

            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android,
                                               ScriptingImplementation.IL2CPP);
            PlayerSettings.SetManagedStrippingLevel(NamedBuildTarget.Android,
                                                    ManagedStrippingLevel.Low);
            PlayerSettings.MTRendering = true;
            PlayerSettings.gpuSkinning = false;    // nothing in the game is skinned
            PlayerSettings.stripUnusedMeshComponents = true;

            EnsureSceneInBuild();

            // The custom shaders are found by name at runtime, so they must be kept in the
            // build even though no asset references them.
            IncludeShaders();

            AssetDatabase.SaveAssets();
            Debug.Log("[Granada] Proyecto configurado para Android (IL2CPP, ARMv7+ARM64, " +
                      "API 24+, horizontal, color lineal).");
        }

        [MenuItem("Granada/Añadir escena Boot a la compilación")]
        public static void EnsureSceneInBuild()
        {
            var existing = EditorBuildSettings.scenes;
            for (int i = 0; i < existing.Length; i++)
                if (existing[i].path == ScenePath && existing[i].enabled) return;

            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            Debug.Log("[Granada] Escena de arranque añadida a Build Settings: " + ScenePath);
        }

        /// <summary>
        /// Shader.Find only sees shaders that survived the build, and nothing references
        /// these from an asset, so they are registered in Always Included Shaders.
        /// </summary>
        static void IncludeShaders()
        {
            string[] names =
            {
                "Granada/CityVertexColor",
                "Granada/CityVertexColorMobile",
                "Granada/EmissiveVertexColor",
                "Granada/ClothVertexColor",
                "Granada/Incienso"
            };

            var graphics = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset");
            if (graphics == null || graphics.Length == 0) return;

            var so = new SerializedObject(graphics[0]);
            var array = so.FindProperty("m_AlwaysIncludedShaders");
            if (array == null) return;

            for (int n = 0; n < names.Length; n++)
            {
                var shader = Shader.Find(names[n]);
                if (shader == null) continue;

                bool present = false;
                for (int i = 0; i < array.arraySize; i++)
                {
                    var element = array.GetArrayElementAtIndex(i);
                    if (element.objectReferenceValue == shader) { present = true; break; }
                }
                if (present) continue;

                array.InsertArrayElementAtIndex(array.arraySize);
                array.GetArrayElementAtIndex(array.arraySize - 1).objectReferenceValue = shader;
            }
            so.ApplyModifiedProperties();
        }
    }
}
