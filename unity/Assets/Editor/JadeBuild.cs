using System.Text;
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
    public static void Windows() => Build(BuildTarget.StandaloneWindows64, "Build/Windows/JadeCaravan.exe", ".exe");

    [MenuItem("Jade/Build Linux x64")]
    public static void Linux() => Build(BuildTarget.StandaloneLinux64, "Build/Linux/JadeCaravan.x86_64", ".x86_64");

    static void Build(BuildTarget target, string fallback, string ext)
    {
        // GameCI passes -customBuildPath, the Unity CLI -buildOutput
        string outPath = Arg("-buildOutput", Arg("-customBuildPath", fallback));
        if (!outPath.EndsWith(ext, StringComparison.OrdinalIgnoreCase))
            outPath = Path.Combine(outPath, "JadeCaravan" + ext);
        CheckImports();
        AnimReport();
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
            target = target,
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

    /// <summary>
    /// Models that failed to import are imported again (a .gltf that reads its
    /// textures and buffers from files beside it can be reached before them on
    /// the first import), and what still fails is listed in the log.
    /// </summary>
    [MenuItem("Jade/Check model imports")]
    public static void CheckImports()
    {
        int bad = 0, fixedNow = 0;
        foreach (string guid in AssetDatabase.FindAssets("", new[] { "Assets/Resources/G" }))
        {
            string path = AssetDatabase.GUIDToAssetPath(guid);
            if (!path.EndsWith(".gltf") && !path.EndsWith(".glb")) continue;
            if (Problems(path) == null) continue;
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
            string still = Problems(path);
            if (still == null)
            {
                fixedNow++;
                continue;
            }
            bad++;
            Debug.LogWarning("[JadeBuild] import problem in " + path + ": " + still);
        }
        Debug.Log("[JadeBuild] model imports: " + fixedNow + " fixed by importing again, " + bad + " still failing");
    }

    /// <summary>The errors the glTF importer recorded for a model, or null when it is fine.</summary>
    static string Problems(string path)
    {
        var importer = AssetImporter.GetAtPath(path);
        if (importer == null) return "no importer";
        string found = null;
        var items = new SerializedObject(importer).FindProperty("reportItems");
        if (items != null && items.isArray)
        {
            for (int i = 0; i < items.arraySize; i++)
            {
                var item = items.GetArrayElementAtIndex(i);
                var type = item.FindPropertyRelative("type");
                if (type == null || (type.intValue != (int)LogType.Error && type.intValue != (int)LogType.Exception)) continue;
                var code = item.FindPropertyRelative("code");
                var messages = item.FindPropertyRelative("messages");
                string text = code != null ? code.enumNames[code.enumValueIndex] : "error";
                if (messages != null && messages.isArray)
                    for (int k = 0; k < messages.arraySize; k++) text += " " + messages.GetArrayElementAtIndex(k).stringValue;
                found = (found == null ? "" : found + "; ") + text;
            }
        }
        if (found == null && AssetDatabase.LoadAssetAtPath<GameObject>(path) == null) found = "no model in the file";
        return found;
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


    /// Logs how the animation clips and the bodies they drive were imported.
    [MenuItem("Jade/Animation report")]
    public static void AnimReport()
    {
        foreach (var path in new[] { "Assets/Resources/G/animations/UAL1.glb", "Assets/Resources/G/creatures/wolf.glb", "Assets/Resources/G/npcs/weaponsmith.glb" })
        {
            int n = 0;
            foreach (var o in AssetDatabase.LoadAllAssetsAtPath(path))
            {
                var c = o as AnimationClip;
                if (c == null) continue;
                if (n++ > 0) continue;
                var b = AnimationUtility.GetCurveBindings(c);
                Debug.Log("[JadeBuild] anim " + path + " clip " + c.name + " legacy=" + c.legacy + " len=" + c.length + " curves=" + b.Length
                    + (b.Length > 0 ? " first=" + b[0].path + "|" + b[0].propertyName + " mid=" + b[b.Length / 2].path : ""));
            }
            Debug.Log("[JadeBuild] anim " + path + " clips=" + n);
        }
        foreach (var path in new[] { "Assets/Resources/G/characters/body_male.gltf", "Assets/Resources/G/animations/UAL1.glb", "Assets/Resources/G/creatures/wolf.glb" })
        {
            var go = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (go == null) { Debug.Log("[JadeBuild] no prefab " + path); continue; }
            var sb = new StringBuilder();
            Walk(go.transform, "", 0, sb);
            Debug.Log("[JadeBuild] tree " + path + " animator=" + (go.GetComponentInChildren<Animator>() != null) + " animation=" + (go.GetComponentInChildren<Animation>() != null) + " :" + sb);
        }
    }

    static void Walk(Transform t, string path, int depth, StringBuilder sb)
    {
        if (depth > 4 || sb.Length > 900) return;
        string p = path == "" ? t.name : path + "/" + t.name;
        if (t.childCount > 0 || depth < 2) sb.Append(" [" + p + "]");
        for (int i = 0; i < t.childCount && i < 4; i++) Walk(t.GetChild(i), p, depth + 1, sb);
    }
}
