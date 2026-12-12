using System.Collections.Generic;
using System.Reflection;
using System.Text;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// What the player chose in the Options window (Esc, Options): the picture,
    /// the sound, the keys and what the screen shows. One set of values is in
    /// force (Now); the window works on a copy and hands it over with Use().
    /// The values are kept on this machine between runs.
    /// </summary>
    public static class Options
    {
        /// <summary>One whole set of choices. Every number, switch and slider is a field here.</summary>
        public class Set
        {
            // ---- picture
            public int Width, Height;                // 0: leave the screen as it is
            public bool FullScreen = true;
            public int Brightness = 1;               // 0 dark, 1 normal, 2 bright, 3 very bright
            public int Quality = 3;                  // 0 low, 1 medium, 2 high, 3 ultra, 4 own choice
            public int Shadows = 3;                  // 0 off, 1 low, 2 medium, 3 high
            public int ViewRange = 4;                // 0 (near) to 4 (far): land, buildings, plants
            public int ActorRange = 4;               // 0 to 4: people and monsters
            public int Grass = 3;                    // 0 none, 1 to 3: how thick and how far the grass stands
            public int Reflections = 2;              // 0 the sky only, 1 the city in shiny surfaces, 2 and still water a true mirror
            public int Textures = 2;                 // 0 low, 1 medium, 2 high
            public bool Filtering = true;            // sharp textures at a slant
            public bool Bloom = true;                // glow round what is brighter than white
            public bool SoftShade = true;            // contact shadows in corners
            public bool Smooth = true;               // edge smoothing over the finished picture
            public int Msaa = 1;                     // 0 off, 1 two samples, 2 four samples
            public bool VSync = true;
            public int FrameLimit = 2;               // 0: 30, 1: 60, 2: 120, 3: none

            // ---- sound (sliders 0 to 1)
            public float Music = 1f, Effects = 1f, Ambience = 1f;
            public bool MusicOn = true, EffectsOn = true, AmbienceOn = true;

            // ---- what the screen shows
            public bool MyName, PlayerNames = true, MonsterNames = true, NpcNames = true, PetNames = true, DropNames = true;
            public bool Damage = true, MiniMap = true, Tracker = true, Hints = true, Fps;
            public bool LowHealth = true;            // the rim of the screen pulses red under a quarter of health
            public bool Shake = true;                // heavy blows tremble the view
            public bool InvertY;                     // the camera's up and down the other way round
            public float TurnSpeed = 0.5f;           // slider: 0 slow, 0.5 as it was, 1 fast

            // ---- keys (not a field the copier sees: copied by hand)
            public Dictionary<string, KeyCode[]> Keys = KeyboardInputManager.Defaults();

            public Set Copy()
            {
                var c = new Set();
                foreach (FieldInfo f in Fields) f.SetValue(c, f.GetValue(this));
                c.Keys = new Dictionary<string, KeyCode[]>();
                foreach (var kv in Keys) c.Keys[kv.Key] = (KeyCode[])kv.Value.Clone();
                return c;
            }

            public bool Same(Set o)
            {
                foreach (FieldInfo f in Fields)
                    if (!Equals(f.GetValue(this), f.GetValue(o))) return false;
                return KeyText() == o.KeyText();
            }

            /// <summary>The keys in one line: "bag=I,B;map=M".</summary>
            public string KeyText()
            {
                var sb = new StringBuilder();
                foreach (var a in KeyboardInputManager.Actions)
                {
                    if (sb.Length > 0) sb.Append(';');
                    sb.Append(a[0]).Append('=');
                    if (!Keys.TryGetValue(a[0], out var ks)) continue;
                    for (int i = 0; i < ks.Length; i++) sb.Append(i > 0 ? "," : "").Append((int)ks[i]);
                }
                return sb.ToString();
            }

            public void ReadKeys(string text)
            {
                foreach (string part in text.Split(';'))
                {
                    int eq = part.IndexOf('=');
                    if (eq <= 0) continue;
                    string id = part.Substring(0, eq);
                    if (!Keys.ContainsKey(id) || id == "menu") continue;
                    var l = new List<KeyCode>();
                    foreach (string n in part.Substring(eq + 1).Split(','))
                        if (int.TryParse(n, out int code) && System.Array.IndexOf(KeyboardInputManager.Free, (KeyCode)code) >= 0 && !l.Contains((KeyCode)code)) l.Add((KeyCode)code);
                    Keys[id] = l.ToArray();
                }
            }
        }

        static FieldInfo[] fields;
        /// <summary>The fields of a set that are a number, a switch or a slider.</summary>
        public static FieldInfo[] Fields
        {
            get
            {
                if (fields != null) return fields;
                var l = new List<FieldInfo>();
                foreach (FieldInfo f in typeof(Set).GetFields(BindingFlags.Public | BindingFlags.Instance))
                    if (f.FieldType == typeof(int) || f.FieldType == typeof(bool) || f.FieldType == typeof(float)) l.Add(f);
                return fields = l.ToArray();
            }
        }

        /// <summary>The choices in force.</summary>
        public static Set Now = new Set();

        /// <summary>A test run keeps its choices apart from the player's.</summary>
        static string Prefix => SelfTest.Asked ? "jade.test.opt." : "jade.opt.";

        public static readonly string[] QualityNames = { "Low", "Medium", "High", "Ultra", "Custom" };
        public static readonly string[] ShadowNames = { "Off", "Low", "Medium", "High" };
        public static readonly string[] RangeNames = { "1", "2", "3", "4", "5" };
        public static readonly string[] TextureNames = { "Low", "Medium", "High" };
        public static readonly string[] GrassNames = { "Off", "Low", "Medium", "High" };
        public static readonly string[] ReflectionNames = { "Sky only", "City", "City + water" };
        public static readonly string[] BrightNames = { "Dark", "Normal", "Bright", "Very bright" };
        public static readonly string[] MsaaNames = { "Off", "2x", "4x" };
        public static readonly string[] LimitNames = { "30", "60", "120", "No limit" };
        public static readonly string[] OnOff = { "Off", "On" };

        /// <summary>Set the rows of the picture to one of the four ready-made qualities.</summary>
        public static void Preset(Set s, int quality)
        {
            s.Quality = quality;
            switch (quality)
            {
                case 0: s.Reflections = 0; s.Grass = 1; s.Shadows = 0; s.ViewRange = 1; s.ActorRange = 1; s.Textures = 0; s.Filtering = false; s.Bloom = false; s.SoftShade = false; s.Smooth = false; s.Msaa = 0; break;
                case 1: s.Reflections = 1; s.Grass = 2; s.Shadows = 1; s.ViewRange = 2; s.ActorRange = 2; s.Textures = 1; s.Filtering = true; s.Bloom = true; s.SoftShade = false; s.Smooth = true; s.Msaa = 0; break;
                case 2: s.Reflections = 2; s.Grass = 3; s.Shadows = 2; s.ViewRange = 3; s.ActorRange = 3; s.Textures = 2; s.Filtering = true; s.Bloom = true; s.SoftShade = true; s.Smooth = true; s.Msaa = 0; break;
                case 3: s.Reflections = 2; s.Grass = 3; s.Shadows = 3; s.ViewRange = 4; s.ActorRange = 4; s.Textures = 2; s.Filtering = true; s.Bloom = true; s.SoftShade = true; s.Smooth = true; s.Msaa = 1; break;
            }
        }

        /// <summary>Which ready-made quality the rows of the picture add up to (4: none of them).</summary>
        public static int QualityOf(Set s)
        {
            for (int q = 0; q < 4; q++)
            {
                var t = s.Copy();
                Preset(t, q);
                if (t.Shadows == s.Shadows && t.Reflections == s.Reflections && t.ViewRange == s.ViewRange && t.ActorRange == s.ActorRange && t.Textures == s.Textures && t.Filtering == s.Filtering && t.Grass == s.Grass
                    && t.Bloom == s.Bloom && t.SoftShade == s.SoftShade && t.Smooth == s.Smooth && t.Msaa == s.Msaa) return q;
            }
            return 4;
        }

        /// <summary>Read what was kept on this machine and put it in force (once, when the game starts).</summary>
        public static void Load()
        {
            var s = new Set();
            foreach (FieldInfo f in Fields)
            {
                string key = Prefix + f.Name;
                if (!PlayerPrefs.HasKey(key)) continue;
                if (f.FieldType == typeof(int)) f.SetValue(s, PlayerPrefs.GetInt(key));
                else if (f.FieldType == typeof(bool)) f.SetValue(s, PlayerPrefs.GetInt(key) != 0);
                else f.SetValue(s, PlayerPrefs.GetFloat(key));
            }
            if (PlayerPrefs.HasKey(Prefix + "keys")) s.ReadKeys(PlayerPrefs.GetString(Prefix + "keys"));
            Tidy(s);
            Now = s;
            Apply(false);
        }

        public static void Save()
        {
            foreach (FieldInfo f in Fields)
            {
                string key = Prefix + f.Name;
                object v = f.GetValue(Now);
                if (f.FieldType == typeof(int)) PlayerPrefs.SetInt(key, (int)v);
                else if (f.FieldType == typeof(bool)) PlayerPrefs.SetInt(key, (bool)v ? 1 : 0);
                else PlayerPrefs.SetFloat(key, (float)v);
            }
            PlayerPrefs.SetString(Prefix + "keys", Now.KeyText());
            PlayerPrefs.Save();
        }

        /// <summary>Forget what was kept (a test run clears up after itself).</summary>
        public static void Forget()
        {
            foreach (FieldInfo f in Fields) PlayerPrefs.DeleteKey(Prefix + f.Name);
            PlayerPrefs.DeleteKey(Prefix + "keys");
            PlayerPrefs.Save();
        }

        /// <summary>Keep every value inside what its row offers (a kept file from an older build, or one edited by hand).</summary>
        static void Tidy(Set s)
        {
            s.Brightness = Mathf.Clamp(s.Brightness, 0, 3);
            s.Shadows = Mathf.Clamp(s.Shadows, 0, 3);
            s.ViewRange = Mathf.Clamp(s.ViewRange, 0, 4);
            s.ActorRange = Mathf.Clamp(s.ActorRange, 0, 4);
            s.Grass = Mathf.Clamp(s.Grass, 0, 3);
            s.Reflections = Mathf.Clamp(s.Reflections, 0, 2);
            s.Textures = Mathf.Clamp(s.Textures, 0, 2);
            s.Msaa = Mathf.Clamp(s.Msaa, 0, 2);
            s.FrameLimit = Mathf.Clamp(s.FrameLimit, 0, 3);
            s.Music = Mathf.Clamp01(s.Music);
            s.Effects = Mathf.Clamp01(s.Effects);
            s.Ambience = Mathf.Clamp01(s.Ambience);
            s.TurnSpeed = Mathf.Clamp01(s.TurnSpeed);
            s.Quality = QualityOf(s);
        }

        /// <summary>Put a set of choices in force, and keep it for the next run.</summary>
        public static void Use(Set s)
        {
            Tidy(s);
            Now = s.Copy();
            Apply(true);
            Save();
        }

        static readonly float[] RangeScale = { 0.35f, 0.5f, 0.7f, 0.85f, 1f };
        static readonly float[] ActorScale = { 0.4f, 0.55f, 0.7f, 0.85f, 1f };
        static readonly float[] Exposure = { 0.82f, 1f, 1.16f, 1.34f };

        /// <summary>How far the land is drawn now, as a part of the farthest (the test reads it).</summary>
        public static float RangeNow => RangeScale[Now.ViewRange];
        /// <summary>How fast the right button turns the camera: 0.5 to 1.5 times what it was.</summary>
        public static float Turn => 0.5f + Now.TurnSpeed;
        /// <summary>A slider's place as loudness: the square, so that the whole travel is heard.</summary>
        public static float Gain(float slider, bool on) => on ? slider * slider : 0f;

        /// <summary>Make the game follow Now. `screen` also sets the size and mode of the window (not while starting up).</summary>
        public static void Apply(bool screen)
        {
            Set s = Now;
            KeyboardInputManager.Keys = new Dictionary<string, KeyCode[]>();
            foreach (var kv in s.Keys) KeyboardInputManager.Keys[kv.Key] = (KeyCode[])kv.Value.Clone();
            KeyboardInputManager.Keys["menu"] = new[] { KeyCode.Escape };

            // the window (a test run keeps its own size: its pictures are compared from run to run)
            if (screen && !SelfTest.Asked)
            {
                int w = s.Width > 0 ? s.Width : Screen.width, h = s.Height > 0 ? s.Height : Screen.height;
                var mode = s.FullScreen ? FullScreenMode.FullScreenWindow : FullScreenMode.Windowed;
                if (w != Screen.width || h != Screen.height || mode != Screen.fullScreenMode) Screen.SetResolution(w, h, mode);
            }

            // shadows
            QualitySettings.shadows = s.Shadows == 0 ? ShadowQuality.Disable : ShadowQuality.All;
            QualitySettings.shadowResolution = s.Shadows == 1 ? ShadowResolution.Medium : s.Shadows == 2 ? ShadowResolution.High : ShadowResolution.VeryHigh;
            QualitySettings.shadowDistance = s.Shadows == 1 ? 60f : s.Shadows == 2 ? 100f : 150f;
            QualitySettings.shadowCascades = s.Shadows == 1 ? 2 : 4;

            // how far things are drawn: the far plane, the fog that hides it, plants and people
            float far = RangeScale[s.ViewRange];
            RenderSettings.fogStartDistance = Mathf.Max(60f, 200f * far);
            RenderSettings.fogEndDistance = 900f * far;
            QualitySettings.lodBias = Mathf.Lerp(1.2f, 2f, far);
            var cam = Camera.main;
            if (cam != null)
            {
                cam.farClipPlane = 1100f * far;
                var cull = cam.layerCullDistances;
                cull[G.ScatterLayer] = 320f * far;
                cull[G.ActorLayer] = 170f * ActorScale[s.ActorRange];
                cam.layerCullDistances = cull;
                cam.allowMSAA = s.Msaa > 0;
            }

            // the ground and what grows on it: plain colour maps with Low textures, else the full surface
            TerrainBuilder.Detail(s.Textures > 0);
            GrassField.Level = s.Grass;
            Reflections.Apply(s.Reflections);
            // Low textures: trees and plants never in their heaviest form
            QualitySettings.maximumLODLevel = s.Textures > 0 ? 0 : 1;

            // textures
            QualitySettings.globalTextureMipmapLimit = 2 - s.Textures;
            QualitySettings.anisotropicFiltering = s.Filtering ? AnisotropicFiltering.Enable : AnisotropicFiltering.Disable;
            QualitySettings.antiAliasing = s.Msaa == 0 ? 0 : s.Msaa == 1 ? 2 : 4;

            // the finishing passes
            JadePost.Bloom = s.Bloom;
            JadePost.SoftShade = s.SoftShade;
            JadePost.Smooth = s.Smooth;
            JadePost.Brightness = Exposure[s.Brightness];

            // pace
            QualitySettings.vSyncCount = s.VSync ? 1 : 0;
            Application.targetFrameRate = s.FrameLimit == 0 ? 30 : s.FrameLimit == 1 ? 60 : s.FrameLimit == 2 ? 120 : -1;

            // sound
            Sfx.MusicGain = Gain(s.Music, s.MusicOn);
            Sfx.EffectGain = Gain(s.Effects, s.EffectsOn);
            Sfx.AmbienceGain = Gain(s.Ambience, s.AmbienceOn);
            if (Sfx.I != null) Sfx.I.Levels();
        }

        /// <summary>The sizes this screen offers, largest first, each once.</summary>
        public static List<Vector2Int> Sizes()
        {
            var l = new List<Vector2Int>();
            foreach (var r in Screen.resolutions)
            {
                var v = new Vector2Int(r.width, r.height);
                if (r.width >= 1024 && r.height >= 600 && !l.Contains(v)) l.Add(v);
            }
            var here = new Vector2Int(Screen.width, Screen.height);
            if (!l.Contains(here)) l.Add(here);
            l.Sort((a, b) => b.x != a.x ? b.x.CompareTo(a.x) : b.y.CompareTo(a.y));
            return l;
        }
    }
}
