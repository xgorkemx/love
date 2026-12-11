using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Shoots the story film that loops behind the connect screen, in the
    /// game's own world: started with "-jadefilm &lt;folder&gt;", it flies the
    /// camera through five shots (the city, its market street, the caravan
    /// leaving by the eastern gate, the steppe, Constantinople) and writes
    /// every frame as a picture; tools/unity/make_film.sh joins them into
    /// StreamingAssets/video/story.webm. "-jadefilmstills" writes three
    /// pictures of each shot instead, to set the shots up.
    /// A file "shots.txt" in the folder replaces the shots written here.
    /// </summary>
    public class Film : MonoBehaviour
    {
        public const int Fps = 24;
        public static bool Asked => Array.IndexOf(Environment.GetCommandLineArgs(), "-jadefilm") >= 0;

        // seconds | what | field of view | camera from | camera to | looks at, from | to | the hero stands at | and goes to
        // places are x, height above the ground, z in the game's own coordinates; "hero" looks at the rider
        static readonly string[] Script =
        {
            "8 |         | 42 | 0,46,176    | 0,26,96     | 0,10,-20    | 0,12,-78    | 0,150   |",
            "8 |         | 40 | 0,2.2,64    | 0,2.8,37    | 0,3,0       | 0,5,-40     | 0,90    |",
            "8 | caravan | 32 | 158,1.7,7   | 161,2.1,9.5 | hero        | hero        | 134,0   | 240,0",
            "8 |         | 36 | 205,6,-20   | 222,4,-34   | 228,1.5,-60 | 232,1.5,-66 | 190,-10 |",
            "8 |         | 44 | 1178,14,44  | 1206,34,24  | 1280,22,-64 | 1280,30,-64 | 1170,70 |",
        };

        class Shot
        {
            public float Seconds = 8f, Fov = 40f;
            public string What = "";
            public Vector3 From, To, LookFrom, LookTo;
            public bool Hero;
            public Vector2 Stand, Goal;
        }

        class Beast
        {
            public Transform T;
            public AnimPlayer Anim;
            public float Back, Side, WalkV = 1.6f, RunV = 5f;
            public bool Man;
        }

        const float Pace = 1.7f;            // the caravan walks, metres a second
        string dir = "";
        bool stills;
        float fade;
        Texture2D black;
        readonly List<Beast> train = new List<Beast>();
        readonly List<Renderer> hidden = new List<Renderer>();

        public static void StartIfAsked(GameObject host)
        {
            string[] args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, "-jadefilm");
            if (i < 0 || i + 1 >= args.Length) return;
            var f = host.AddComponent<Film>();
            f.dir = args[i + 1];
            f.stills = Array.IndexOf(args, "-jadefilmstills") >= 0;
            f.StartCoroutine(f.Run());
        }

        static Vector3 V(string s)
        {
            string[] v = s.Split(',');
            float a = 0f, b = 0f, c = 0f;
            if (v.Length > 0) float.TryParse(v[0].Trim(), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out a);
            if (v.Length > 1) float.TryParse(v[1].Trim(), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out b);
            if (v.Length > 2) float.TryParse(v[2].Trim(), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out c);
            return new Vector3(a, b, c);
        }

        List<Shot> Read()
        {
            string[] lines = Script;
            string own = Path.Combine(dir, "shots.txt");
            if (File.Exists(own)) lines = File.ReadAllLines(own);
            var shots = new List<Shot>();
            foreach (string line in lines)
            {
                string[] c = line.Split('|');
                if (c.Length < 8 || line.TrimStart().StartsWith("#")) continue;
                var s = new Shot { What = c[1].Trim() };
                Vector3 n = V(c[0] + "," + c[2]);
                s.Seconds = Mathf.Max(1f, n.x);
                s.Fov = Mathf.Clamp(n.y, 10f, 90f);
                s.From = V(c[3]);
                s.To = V(c[4]);
                s.Hero = c[5].Trim() == "hero";
                s.LookFrom = V(c[5]);
                s.LookTo = V(c[6]);
                Vector3 st = V(c[7]), go = c.Length > 8 ? V(c[8]) : Vector3.zero;
                s.Stand = new Vector2(st.x, st.y);
                s.Goal = new Vector2(go.x, go.y);
                shots.Add(s);
            }
            return shots;
        }

        /// <summary>A point given as x, height above the ground, z of the game's own coordinates.</summary>
        static Vector3 At(Vector3 p)
        {
            Vector3 u = G.P(p.x, 0f, p.z);
            return new Vector3(u.x, G.HeightAt(u.x, u.z) + p.y, u.z);
        }

        /// <summary>The film's hero: the caravan master, in travelling clothes and armour, a blade at hand.</summary>
        static void Dress(Player p)
        {
            Looks.Reset();
            Looks.Hair = 1;
            Looks.Outfit0 = Mathf.Min(1, Looks.Outfits.Length - 1);
            Looks.Headwear = Mathf.Min(1, Looks.Headwears.Length - 1);
            Items.Worn.Clear();
            Items.WornPlus.Clear();
            Items.WornOpts.Clear();
            var want = new Dictionary<string, string>();
            foreach (var kv in J.D(J.Get(Items.Data, "items")))
            {
                string slot = J.S(kv.Value, "slot");
                if (J.S(kv.Value, "kind") != "equip" || want.ContainsKey(slot)) continue;
                int lv = J.I(kv.Value, "level", 1);
                var cls = J.L(J.Get(kv.Value, "cls"));
                bool mine = cls.Count == 0;
                foreach (object c in cls) mine |= J.S(c) == "eastern";
                if (!mine || lv < 8 || lv > 20) continue;
                if (slot == "weapon" || slot == "shield" || Wardrobe.SetOf(kv.Key) != "") want[slot] = kv.Key;
            }
            foreach (var kv in want)
                if (Items.Slots.Contains(kv.Key) && kv.Key != "head") Items.SetWorn(kv.Key, new Stack(kv.Value, 1, kv.Key == "weapon" ? 5 : 0));
            Items.Version++;
            Looks.Touch();
            p.EquipmentChanged();
        }

        void Show(Player p, bool on)
        {
            if (on)
            {
                foreach (var r in hidden) if (r != null) r.enabled = true;
                hidden.Clear();
                return;
            }
            if (hidden.Count > 0) return;
            foreach (var r in p.GetComponentsInChildren<Renderer>(true))
                if (r.enabled)
                {
                    r.enabled = false;
                    hidden.Add(r);
                }
        }

        void ClearTrain()
        {
            foreach (var b in train) if (b.T != null) Destroy(b.T.gameObject);
            train.Clear();
        }

        /// <summary>The pack camels behind the rider, and the drivers who walk beside them.</summary>
        void MakeTrain()
        {
            ClearTrain();
            string[] ids = { "mount_dromedary", "mount_bactrian", "mount_dromedary" };
            for (int i = 0; i < ids.Length; i++)
            {
                PetDef d = Pets.Get(ids[i]);
                var prefab = d != null ? G.Prefab(d.Model) : null;
                if (prefab == null) continue;
                var go = Instantiate(prefab, transform, false);
                go.name = "Pack camel " + i;
                go.transform.localScale = prefab.transform.localScale * d.Scale;
                var b = new Beast { T = go.transform, Back = 4.6f * (i + 1), Side = i % 2 == 0 ? 0.25f : -0.2f, WalkV = d.WalkV, RunV = d.RunV };
                b.Anim = go.AddComponent<AnimPlayer>();
                b.Anim.Setup(G.Clips(d.Model));
                foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = G.ActorLayer;
                train.Add(b);
            }
            for (int i = 0; i < 2; i++)
            {
                var look = new Dictionary<string, object>
                {
                    { "gender", i == 0 ? "male" : "female" }, { "hair", (double)(i == 0 ? 2 : 1) }, { "hairColor", (double)(i == 0 ? 1 : 0) },
                    { "skin", (double)(i == 0 ? 3 : 2) }, { "outfit", (double)(i == 0 ? 3 : 0) },
                };
                var root = new GameObject("Driver " + i);
                root.transform.SetParent(transform, false);
                var body = Folk.Build(Folk.FromLook(look), null, root.transform, out AnimPlayer anim, out _);
                if (body == null)
                {
                    Destroy(root);
                    continue;
                }
                foreach (var t in root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = G.ActorLayer;
                foreach (var r in root.GetComponentsInChildren<SkinnedMeshRenderer>(true)) r.updateWhenOffscreen = true;
                train.Add(new Beast { T = root.transform, Anim = anim, Man = true, Back = 6.4f + i * 4.8f, Side = i == 0 ? 1.5f : -1.45f });
            }
        }

        /// <summary>The train keeps its places behind the rider, at the rider's pace.</summary>
        void LeadTrain(Player p, Vector3 dir)
        {
            float v = MountActor.Me != null ? MountActor.Me.GroundSpeed : 0f;
            Vector3 side = Vector3.Cross(Vector3.up, dir);
            foreach (var b in train)
            {
                if (b.T == null) continue;
                b.T.SetPositionAndRotation(G.OnGround(p.transform.position - dir * b.Back + side * b.Side), Quaternion.LookRotation(dir));
                if (b.Anim == null) continue;
                if (b.Man)
                {
                    string clip = AvatarView.Clip(b.Anim, v < 0.35f ? "Idle" : v < 3.2f ? "Walk" : "Run");
                    b.Anim.Play(clip, true, 0.25f, 1f);
                }
                else
                {
                    string clip = v < 0.35f ? "Idle" : v < 4f ? "Walk" : "Run";
                    float speed = clip == "Walk" ? Mathf.Clamp(v / b.WalkV, 0.6f, 2.2f) : clip == "Run" ? Mathf.Clamp(v / b.RunV, 0.6f, 1.6f) : 1f;
                    if (!b.Anim.Has(clip)) continue;
                    b.Anim.Play(clip, true, 0.25f, speed);
                    b.Anim.Speed(speed);
                }
            }
        }

        void PlaceCamera(Camera cam, Shot s, float t, Player p)
        {
            float e = t * t * (3f - 2f * t) * 0.5f + t * 0.5f;       // eased a little at both ends
            cam.fieldOfView = s.Fov;
            cam.transform.position = Vector3.Lerp(At(s.From), At(s.To), e);
            Vector3 look = s.Hero ? p.transform.position + Vector3.up * 2.1f : Vector3.Lerp(At(s.LookFrom), At(s.LookTo), e);
            cam.transform.LookAt(look);
        }

        IEnumerator Run()
        {
            yield return null;
            yield return null;
            var p = Player.Me;
            var cam = Camera.main;
            if (p == null || cam == null)
            {
                Debug.LogError("[Film] no player or camera");
                Application.Quit(1);
                yield break;
            }
            Directory.CreateDirectory(dir);
            Hud.I.Hidden = true;
            LoginUi.Open = false;
            CameraRig.Free = true;
            cam.rect = new Rect(0f, 0f, 1f, 1f);
            Dress(p);
            Pets.Owned.Add("mount_bactrian");
            var shots = Read();
            Time.captureFramerate = Fps;
            int frame = 0, shotNo = 0;
            foreach (var s in shots)
            {
                shotNo++;
                bool caravan = s.What == "caravan";
                Vector3 stand = G.OnGroundMin(G.P(s.Stand.x, 0f, s.Stand.y));
                Vector3 goal = caravan ? G.OnGroundMin(G.P(s.Goal.x, 0f, s.Goal.y)) : stand + Vector3.forward;
                Vector3 way = goal - stand;
                way.y = 0f;
                way = way.sqrMagnitude > 0.01f ? way.normalized : Vector3.forward;
                if (p.Mounted) Pets.Dismount();
                p.Place(stand, Quaternion.LookRotation(way));
                ClearTrain();
                Show(p, caravan);
                if (caravan)
                {
                    string why = Pets.Toggle(p, "mount_bactrian");
                    if (why != "") Debug.LogWarning("[Film] the hero does not ride: " + why);
                    MakeTrain();
                }
                // the place wakes: its people are built near the player, the clips settle
                fade = 1f;
                float walked = 0f;
                for (int i = 0; i < Fps * 2; i++)
                {
                    if (caravan)
                    {
                        // led at a walk (the rider's own pace is a gallop)
                        walked += Pace / Fps;
                        p.PullBack(G.OnGroundMin(stand + way * walked));
                        LeadTrain(p, way);
                    }
                    PlaceCamera(cam, s, 0f, p);
                    yield return null;
                }
                int n = Mathf.RoundToInt(s.Seconds * Fps);
                for (int i = 0; i < n; i++)
                {
                    float t = i / (float)(n - 1), sec = i / (float)Fps;
                    if (caravan)
                    {
                        walked += Pace / Fps;
                        p.PullBack(G.OnGroundMin(stand + way * walked));
                        LeadTrain(p, way);
                    }
                    PlaceCamera(cam, s, t, p);
                    fade = Mathf.Clamp01(1f - Mathf.Min(sec, s.Seconds - sec) / 0.7f);
                    bool take = !stills || i == 0 || i == n / 2 || i == n - 1;
                    if (stills) fade = 0f;
                    yield return new WaitForEndOfFrame();
                    if (!take) continue;
                    var tex = ScreenCapture.CaptureScreenshotAsTexture();
                    string name = stills ? "still_" + shotNo + "_" + (i == 0 ? "a" : i == n - 1 ? "c" : "b") + ".jpg" : "f_" + frame.ToString("00000") + ".jpg";
                    File.WriteAllBytes(Path.Combine(dir, name), tex.EncodeToJPG(stills ? 88 : 96));
                    Destroy(tex);
                    frame++;
                }
                Debug.Log("[Film] shot " + shotNo + " done, " + frame + " pictures so far");
            }
            File.WriteAllText(Path.Combine(dir, "done.txt"), frame + " pictures at " + Fps + " a second\n");
            Debug.Log("[Film] done: " + frame + " pictures");
            Application.Quit(0);
        }

        void OnGUI()
        {
            if (fade <= 0.001f) return;
            if (black == null)
            {
                black = new Texture2D(1, 1);
                black.SetPixel(0, 0, Color.black);
                black.Apply();
            }
            GUI.depth = -1000;
            GUI.color = new Color(1f, 1f, 1f, fade);
            GUI.DrawTexture(new Rect(0f, 0f, Screen.width, Screen.height), black);
            GUI.color = Color.white;
        }
    }
}
