using System;
using UnityEngine;
using UnityEngine.Rendering;

namespace UnityEditor
{
    public enum BuildTarget { Android, iOS, StandaloneWindows64, StandaloneLinux64, StandaloneOSX }
    public enum BuildTargetGroup { Unknown, Standalone, Android, iOS }
    public enum ScriptingImplementation { Mono2x, IL2CPP }
    public enum ManagedStrippingLevel { Disabled, Low, Medium, High }
    public enum UIOrientation { Portrait, PortraitUpsideDown, LandscapeRight, LandscapeLeft, AutoRotation }
    public enum AndroidSdkVersions { AndroidApiLevelAuto = 0, AndroidApiLevel24 = 24, AndroidApiLevel26 = 26, AndroidApiLevel33 = 33 }
    [Flags] public enum AndroidArchitecture { None = 0, ARMv7 = 1, ARM64 = 2, All = 3 }
    [Flags] public enum BuildOptions { None = 0, Development = 1, AutoRunPlayer = 4 }

    [AttributeUsage(AttributeTargets.Class)]
    public class InitializeOnLoadAttribute : Attribute { }
    [AttributeUsage(AttributeTargets.Method)]
    public class MenuItem : Attribute { public MenuItem(string path) { } public MenuItem(string path, bool validate) { } }

    public static class EditorApplication
    {
        public delegate void CallbackFunction();
        public static CallbackFunction delayCall;
        public static bool isPlaying { get { return false; } }
    }

    public static class SessionState
    {
        public static bool GetBool(string key, bool def) { return def; }
        public static void SetBool(string key, bool value) { }
    }

    public static class EditorPrefs
    {
        public static bool GetBool(string key, bool def) { return def; }
        public static void SetBool(string key, bool value) { }
    }

    public static class PlayerSettings
    {
        public static string companyName { get; set; }
        public static string productName { get; set; }
        public static string bundleVersion { get; set; }
        public static ColorSpace colorSpace { get; set; }
        public static UIOrientation defaultInterfaceOrientation { get; set; }
        public static bool allowedAutorotateToLandscapeLeft { get; set; }
        public static bool allowedAutorotateToLandscapeRight { get; set; }
        public static bool allowedAutorotateToPortrait { get; set; }
        public static bool allowedAutorotateToPortraitUpsideDown { get; set; }
        public static bool MTRendering { get; set; }
        public static bool gpuSkinning { get; set; }
        public static bool stripUnusedMeshComponents { get; set; }
        public static void SetApplicationIdentifier(BuildTargetGroup g, string id) { }
        public static void SetGraphicsAPIs(BuildTarget t, GraphicsDeviceType[] apis) { }
        public static void SetUseDefaultGraphicsAPIs(BuildTarget t, bool v) { }
        public static void SetScriptingBackend(BuildTargetGroup g, ScriptingImplementation i) { }
        public static void SetManagedStrippingLevel(BuildTargetGroup g, ManagedStrippingLevel l) { }

        public static class Android
        {
            public static AndroidSdkVersions minSdkVersion { get; set; }
            public static AndroidSdkVersions targetSdkVersion { get; set; }
            public static AndroidArchitecture targetArchitectures { get; set; }
            public static bool forceInternetPermission { get; set; }
            public static bool startInFullscreen { get; set; }
            public static bool renderOutsideSafeArea { get; set; }
        }
    }

    public class EditorBuildSettingsScene
    {
        public string path;
        public bool enabled;
        public EditorBuildSettingsScene(string path, bool enabled) { this.path = path; this.enabled = enabled; }
    }

    public static class EditorBuildSettings
    {
        public static EditorBuildSettingsScene[] scenes { get; set; }
    }

    public static class EditorUserBuildSettings
    {
        public static bool buildAppBundle { get; set; }
        public static bool SwitchActiveBuildTarget(BuildTargetGroup g, BuildTarget t) { return true; }
    }

    public static class AssetDatabase
    {
        public static void SaveAssets() { }
        public static void Refresh() { }
        public static UnityEngine.Object[] LoadAllAssetsAtPath(string path) { return new UnityEngine.Object[0]; }
        public static T LoadAssetAtPath<T>(string path) where T : UnityEngine.Object { return null; }
    }

    public class SerializedObject
    {
        public SerializedObject(UnityEngine.Object target) { }
        public SerializedProperty FindProperty(string path) { return null; }
        public bool ApplyModifiedProperties() { return true; }
        public void Update() { }
    }

    public class SerializedProperty
    {
        public int arraySize { get; set; }
        public UnityEngine.Object objectReferenceValue { get; set; }
        public SerializedProperty GetArrayElementAtIndex(int i) { return null; }
        public void InsertArrayElementAtIndex(int i) { }
    }

    public struct BuildPlayerOptions
    {
        public string[] scenes;
        public string locationPathName;
        public BuildTarget target;
        public BuildOptions options;
    }

    public static class BuildPipeline
    {
        public static UnityEditor.Build.Reporting.BuildReport BuildPlayer(BuildPlayerOptions o)
        { return new UnityEditor.Build.Reporting.BuildReport(); }
    }
}

namespace UnityEditor.Build
{
    public interface IPreprocessBuild { }
}

namespace UnityEditor.Build.Reporting
{
    public enum BuildResult { Unknown, Succeeded, Failed, Cancelled }
    public class BuildSummary2 { }
    public class BuildReport
    {
        public BuildSummary summary { get { return new BuildSummary(); } }
    }
    public struct BuildSummary
    {
        public BuildResult result { get { return BuildResult.Succeeded; } }
        public ulong totalSize { get { return 0; } }
    }
}

namespace UnityEngine
{
    public enum ColorSpace { Uninitialized = -1, Gamma = 0, Linear = 1 }
}

namespace UnityEngine.Rendering
{
    public enum GraphicsDeviceType { OpenGLES2 = 8, OpenGLES3 = 11, Vulkan = 21, Metal = 16 }
}
