using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;

/// <summary>
/// Builds the Windows player from the command line (GitHub Actions, see
/// .github/workflows/unity-build.yml) or from the menu. The game builds its
/// whole world in code at start-up (Jade.Boot), so the only scene is an empty
/// one with a camera and a sun, made here when it is missing.
/// </summary>
public static class JadeBuild
{
    const string ScenePath = "Assets/Scenes/Boot.unity";

    [MenuItem("Jade/Build Windows x64")]
    public static void Windows()
    {
        string outPath = Arg("-customBuildPath", "Build/Windows/JadeCaravan.exe");
        if (!outPath.EndsWith(".exe", StringComparison.OrdinalIgnoreCase))
            outPath = Path.Combine(outPath, "JadeCaravan.exe");
        EnsureScene();
        PlayerSettings.productName = "Jade Caravan Online";
        PlayerSettings.companyName = "JadeCaravan";
        PlayerSettings.colorSpace = ColorSpace.Linear;
        PlayerSettings.fullScreenMode = FullScreenMode.Windowed;
        PlayerSettings.defaultScreenWidth = 1600;
        PlayerSettings.defaultScreenHeight = 900;
        PlayerSettings.resizableWindow = true;
        PlayerSettings.runInBackground = true;
        var options = new BuildPlayerOptions
        {
            scenes = new[] { ScenePath },
            locationPathName = outPath,
            target = BuildTarget.StandaloneWindows64,
            options = BuildOptions.None,
        };
        BuildReport report = BuildPipeline.BuildPlayer(options);
        BuildSummary s = report.summary;
        if (s.result != BuildResult.Succeeded)
        {
            Debug.LogError("[JadeBuild] FAILED: " + s.totalErrors + " errors, result " + s.result);
            if (Application.isBatchMode) EditorApplication.Exit(1);
            return;
        }
        Debug.Log("[JadeBuild] OK -> " + outPath + " (" + s.totalSize + " bytes)");
        if (Application.isBatchMode) EditorApplication.Exit(0);
    }

    static void EnsureScene()
    {
        if (File.Exists(ScenePath)) return;
        Directory.CreateDirectory(Path.GetDirectoryName(ScenePath));
        var scene = EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects, NewSceneMode.Single);
        EditorSceneManager.SaveScene(scene, ScenePath);
        AssetDatabase.Refresh();
    }

    static string Arg(string key, string fallback)
    {
        string[] args = Environment.GetCommandLineArgs();
        int i = Array.FindIndex(args, a => string.Equals(a, key, StringComparison.OrdinalIgnoreCase));
        return (i >= 0 && i + 1 < args.Length) ? args[i + 1] : fallback;
    }
}
