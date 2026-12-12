using System;
using System.Collections;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Starts the game: the build's only scene is empty, and this builds the
    /// world into it step by step behind a loading screen.
    /// </summary>
    public class Boot : MonoBehaviour
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Start0()
        {
            var go = new GameObject("Jade");
            DontDestroyOnLoad(go);
            go.AddComponent<Boot>();
        }

        IEnumerator Start()
        {
            Application.targetFrameRate = 120;
            QualitySettings.vSyncCount = 1;
            var hud = Hud.Create(transform);
            hud.Loading = "Reading the world...";
            yield return null;
            if (!Try(G.Load)) yield break;
            Try(Light);

            hud.Loading = "Raising the land...";
            yield return null;
            if (!Try(() => TerrainBuilder.Build(transform))) yield break;

            hud.Loading = "Building the cities...";
            yield return null;
            yield return Guard(WorldBuilder.Models(transform));

            hud.Loading = "Planting the forests...";
            yield return null;
            yield return Guard(WorldBuilder.Scatter(transform));

            hud.Loading = "Waking the people...";
            yield return null;
            Try(() => WorldBuilder.Built(transform));
            Try(() => WorldBuilder.Trunks(transform));
            Try(() => WorldBuilder.Gates(transform));
            Try(() => WorldBuilder.People(transform));
            Try(() => WorldBuilder.Monsters(transform));
            if (!Try(() => { Items.Load(); Economy.Load(); Quests.Load(); Pets.Load(); Mall.Load(); })) yield break;
            if (!Try(() => Player.Create(transform))) yield break;
            Try(() => CameraRig.Create().Snap());
            Try(() => GrassField.Create(transform));
            Try(SkyReflection);
            Try(() => Sfx.Create(transform));
            Try(Options.Load);          // the player's own picture, sound and keys, kept from the last run
            yield return null;
            hud.Loading = "";
            Hud.Log("Welcome to Dunhuang. Left click to move; click a monster to fight it.");
            Save.Enabled = !SelfTest.Asked && !Film.Asked;
            if (!Film.Asked) Try(() => Save.Load(Player.Me));
            gameObject.AddComponent<OnlineDriver>();
            Try(() => Stage.Create(transform));
            LoginUi.Open = !SelfTest.Asked && !Film.Asked;
            SelfTest.StartIfAsked(gameObject);
            Film.StartIfAsked(gameObject);
        }

        static bool Try(Action step)
        {
            try
            {
                step();
                return true;
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                return false;
            }
        }

        /// <summary>Run a building coroutine; an error in it is shown and the start goes on.</summary>
        static IEnumerator Guard(IEnumerator steps)
        {
            while (true)
            {
                try
                {
                    if (!steps.MoveNext()) yield break;
                }
                catch (Exception e)
                {
                    Debug.LogException(e);
                    yield break;
                }
                yield return steps.Current;
            }
        }

        static void Light()
        {
            Light sun = null;
            foreach (var l in FindObjectsByType<Light>(FindObjectsSortMode.None))
                if (l.type == LightType.Directional) sun = l;
            if (sun == null)
            {
                sun = new GameObject("Sun").AddComponent<Light>();
                sun.type = LightType.Directional;
            }
            sun.transform.rotation = Quaternion.Euler(46f, -38f, 0f);
            sun.color = new Color(1f, 0.94f, 0.83f);
            sun.intensity = 1.35f;
            sun.shadows = LightShadows.Soft;
            sun.shadowStrength = 0.75f;
            sun.shadowBias = 0.03f;
            sun.shadowNormalBias = 0.25f;
            QualitySettings.shadowDistance = 150f;
            QualitySettings.shadowCascades = 4;
            QualitySettings.shadowCascade4Split = new Vector3(0.055f, 0.16f, 0.42f);     // sharp near the player
            QualitySettings.shadowResolution = ShadowResolution.VeryHigh;
            QualitySettings.shadows = ShadowQuality.All;
            QualitySettings.anisotropicFiltering = AnisotropicFiltering.Enable;
            QualitySettings.lodBias = 2f;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogColor = new Color(0.70f, 0.79f, 0.88f);
            RenderSettings.fogStartDistance = 200f;
            RenderSettings.fogEndDistance = 900f;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.62f, 0.70f, 0.82f);
            RenderSettings.ambientEquatorColor = new Color(0.55f, 0.55f, 0.54f);
            RenderSettings.ambientGroundColor = new Color(0.36f, 0.32f, 0.27f);
            RenderSettings.sun = sun;
        }

        /// <summary>
        /// What glossy surfaces mirror (window glass, lead roofs, gilding, wet
        /// marble): the sky itself, drawn once into a small cube map.
        /// </summary>
        static void SkyReflection()
        {
            var go = new GameObject("SkyProbe");
            var c = go.AddComponent<Camera>();
            c.enabled = false;
            c.cullingMask = 0;
            c.clearFlags = CameraClearFlags.Skybox;
            c.allowHDR = true;
            c.nearClipPlane = 0.1f;
            c.farClipPlane = 10f;
            var rt = new RenderTexture(128, 128, 16, RenderTextureFormat.ARGBHalf)
            {
                name = "SkyReflection", dimension = UnityEngine.Rendering.TextureDimension.Cube,
                useMipMap = true, autoGenerateMips = true,
            };
            if (c.RenderToCubemap(rt))
            {
                RenderSettings.defaultReflectionMode = UnityEngine.Rendering.DefaultReflectionMode.Custom;
                RenderSettings.customReflectionTexture = rt;
                RenderSettings.reflectionIntensity = 0.85f;
            }
            Destroy(go);
        }
    }
}
