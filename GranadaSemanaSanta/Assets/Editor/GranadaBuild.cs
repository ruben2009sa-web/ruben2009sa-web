using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Granada.EditorTools
{
    /// <summary>
    /// One-click Android builds, and the same thing again as a command line entry point so
    /// the apk can be produced without opening the editor.
    /// </summary>
    public static class GranadaBuild
    {
        const string Scene = "Assets/Scenes/Boot.unity";

        [MenuItem("Granada/Compilar APK de Android")]
        public static void BuildApk()
        {
            Build(false);
        }

        [MenuItem("Granada/Compilar AAB para Google Play")]
        public static void BuildAab()
        {
            Build(true);
        }

        /// <summary>
        /// Called from the command line:
        /// Unity -quit -batchmode -projectPath . -executeMethod Granada.EditorTools.GranadaBuild.CommandLine
        /// </summary>
        public static void CommandLine()
        {
            bool aab = Array.IndexOf(Environment.GetCommandLineArgs(), "-aab") >= 0;
            GranadaProjectSetup.Apply();
            Build(aab);
        }

        static void Build(bool appBundle)
        {
            GranadaProjectSetup.EnsureSceneInBuild();
            GranadaArtSetup.Preparar();

            string folder = Path.Combine(Directory.GetCurrentDirectory(), "Builds");
            Directory.CreateDirectory(folder);
            string file = appBundle ? "SemanaSantaGranada.aab" : "SemanaSantaGranada.apk";
            string output = Path.Combine(folder, file);

            EditorUserBuildSettings.buildAppBundle = appBundle;
            EditorUserBuildSettings.SwitchActiveBuildTarget(BuildTargetGroup.Android,
                                                            BuildTarget.Android);

            var options = new BuildPlayerOptions
            {
                scenes = new[] { Scene },
                locationPathName = output,
                target = BuildTarget.Android,
                options = BuildOptions.None
            };

            BuildReport report = BuildPipeline.BuildPlayer(options);
            if (report.summary.result == BuildResult.Succeeded)
                Debug.Log("[Granada] Compilación correcta: " + output + " (" +
                          (report.summary.totalSize / (1024 * 1024)) + " MB)");
            else
                {
                Debug.LogError("[Granada] La compilación ha fallado: " + report.summary.result);
                if (Application.isBatchMode) EditorApplication.Exit(1);
            }
        }
    }
}
