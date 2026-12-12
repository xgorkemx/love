using System;
using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// What the start screens show of the world, between their two bands: the
    /// view over the city behind the login (when the film cannot play), the
    /// account's characters standing in a row before the governor's hall, and
    /// the one being designed before the jade temple. While a screen is up the
    /// camera is the stage's, not the player's.
    /// </summary>
    public class Stage : MonoBehaviour
    {
        public static Stage I;
        /// <summary>Townspeople who stand where the figures do are put on this layer, which the stage's camera leaves out.</summary>
        public const int AsideLayer = 12;
        public enum View { None, City, Select, Design }
        public View Showing { get; private set; }
        public int Selected;
        public float Turn;                 // the designed figure, turned by the player (degrees)
        public bool Near;                  // the design view at the face
        public int Count => figures.Count;

        class Figure
        {
            public GameObject Root, Body;
            public AnimPlayer Anim;
            public string Sig = "";
            public float Step, Tall = 1.8f;
            public Vector3 Home;
        }

        readonly List<Figure> figures = new List<Figure>();
        Figure design;
        Camera cam;
        float fov0 = 55f, near = 4.6f, started;
        int mask0 = -1;
        bool held;
        // where the figures stand, in the game's own coordinates (x, z, the way they face in degrees)
        Vector3 selectAt = new Vector3(0f, 52f, 0f), designAt = new Vector3(-72f, 88f, 180f);
        readonly HashSet<Person> aside = new HashSet<Person>();
        float asideAt;

        public static Stage Create(Transform parent)
        {
            var go = new GameObject("Stage");
            go.transform.SetParent(parent, false);
            I = go.AddComponent<Stage>();
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-jadeplace");             // "sx,sz,syaw,dx,dz,dyaw": try other places without a build
            if (at >= 0 && at + 1 < args.Length)
            {
                string[] v = args[at + 1].Split(',');
                if (v.Length >= 6 && float.TryParse(v[0], out float a) && float.TryParse(v[1], out float b) && float.TryParse(v[2], out float c)
                    && float.TryParse(v[3], out float d) && float.TryParse(v[4], out float e) && float.TryParse(v[5], out float f))
                {
                    I.selectAt = new Vector3(a, b, c);
                    I.designAt = new Vector3(d, e, f);
                }
            }
            return I;
        }

        static Vector3 Ground(Vector3 place) => G.OnGround(G.P(place.x, 0f, place.y));
        static Quaternion Facing(Vector3 place) => Quaternion.Euler(0f, place.z, 0f);

        public void Show(View v)
        {
            if (v == Showing) return;
            if (cam == null) cam = Camera.main;
            if (cam == null) return;
            if (!held && v != View.None)
            {
                held = true;
                fov0 = cam.fieldOfView;
                mask0 = cam.cullingMask;
            }
            Showing = v;
            started = Time.unscaledTime;
            CameraRig.Free = v != View.None;
            if (v == View.None || v == View.City) Restore();
            asideAt = 0f;
            if (v == View.None)
            {
                Clear();
                ClearDesign();
                if (held)
                {
                    cam.rect = new Rect(0f, 0f, 1f, 1f);
                    cam.fieldOfView = fov0;
                    cam.cullingMask = mask0;
                    held = false;
                }
                if (CameraRig.I != null) CameraRig.I.Snap();
                return;
            }
            float band = Deco.BandH / Hud.RefH;
            cam.rect = new Rect(0f, band, 1f, 1f - band * 2f);
            cam.cullingMask = Mask();
            cam.fieldOfView = v == View.City ? 50f : 28f;
            if (v != View.Select) Clear();
            if (v != View.Design) ClearDesign();
            Near = false;
            Place();
        }

        /// <summary>Nothing of the world is drawn (the film covers the view).</summary>
        public void Blind(bool on)
        {
            if (cam != null && held) cam.cullingMask = on ? 0 : Mask();
        }

        /// <summary>What the stage's camera draws: not the player's own body, nor the people put aside.</summary>
        int Mask() => Showing == View.Select || Showing == View.Design ? mask0 & ~(1 << Wardrobe.Layer) & ~(1 << AsideLayer) : mask0;

        static void SetLayer(Person p, int layer)
        {
            if (p == null) return;
            foreach (var t in p.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = layer;
        }

        void Restore()
        {
            foreach (var p in aside) SetLayer(p, G.ActorLayer);
            aside.Clear();
        }

        /// <summary>The townspeople within a few steps of the figures are not drawn while the stage is up.</summary>
        void Aside()
        {
            if (Time.unscaledTime < asideAt) return;
            asideAt = Time.unscaledTime + 0.3f;
            Vector3 centre = Ground(Showing == View.Select ? selectAt : designAt);
            foreach (var p in Person.All)
            {
                if (p == null) continue;
                Vector3 d = p.transform.position - centre;
                d.y = 0f;
                bool near = d.sqrMagnitude < 13f * 13f;
                if (near)
                {
                    aside.Add(p);
                    SetLayer(p, AsideLayer);            // again each time: a person is built when first seen
                }
                else if (aside.Remove(p)) SetLayer(p, G.ActorLayer);
            }
        }

        void Clear()
        {
            foreach (var f in figures) if (f.Root != null) Destroy(f.Root);
            figures.Clear();
        }

        void ClearDesign()
        {
            if (design != null && design.Root != null) Destroy(design.Root);
            design = null;
        }

        static string SigOf(object look)
        {
            var sb = new System.Text.StringBuilder();
            foreach (string k in new[] { "gender", "archetype" }) sb.Append(J.S(look, k)).Append('.');
            foreach (string k in new[] { "hair", "hairColor", "skin", "outfit", "height", "weight" }) sb.Append(J.I(look, k, k == "height" || k == "weight" ? 2 : 0)).Append('.');
            sb.Append(J.I(look, "preset", -1)).Append('.');
            foreach (var kv in J.D(J.Get(look, "equip"))) sb.Append(kv.Key).Append('=').Append(J.S(kv.Value)).Append(',');
            return sb.ToString();
        }

        Figure Make(object look, Vector3 pos, Quaternion rot)
        {
            var f = new Figure { Sig = SigOf(look), Home = pos };
            f.Root = new GameObject("Figure");
            f.Root.transform.SetParent(transform, false);
            f.Root.transform.SetPositionAndRotation(pos, rot);
            if (G.Prefab("characters/body_" + (J.S(look, "gender") == "female" ? "female" : "male") + ".gltf") == null || Wardrobe.Data == null) return f;
            f.Body = Folk.Build(Folk.FromLook(look), null, f.Root.transform, out f.Anim, out _);
            if (f.Body == null) return f;
            Vector3 size = Looks.BodyScale(J.I(look, "height", 2), J.I(look, "weight", 2));
            f.Body.transform.localScale = size;
            f.Tall = 1.8f * size.y;
            Folk.Arm(f.Body, look);
            foreach (var t in f.Root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = G.ActorLayer;
            foreach (var r in f.Root.GetComponentsInChildren<SkinnedMeshRenderer>(true)) r.updateWhenOffscreen = true;
            if (f.Anim != null) f.Anim.Play(AvatarView.Clip(f.Anim, "Idle"));
            return f;
        }

        /// <summary>The account's characters in a row, the chosen one a step forward.</summary>
        public void Roster(List<object> list)
        {
            if (Showing != View.Select) return;
            int n = Mathf.Min(list.Count, 6);
            bool same = n == figures.Count;
            for (int i = 0; same && i < n; i++) same = figures[i].Sig == SigOf(list[i]);
            if (same) return;
            Clear();
            Vector3 centre = Ground(selectAt);
            Quaternion rot = Facing(selectAt);
            float gap = n > 4 ? 1.45f : 1.7f;
            for (int i = 0; i < n; i++)
            {
                Vector3 p = G.OnGround(centre + rot * new Vector3((i - (n - 1) * 0.5f) * -gap, 0f, 0f));
                // the ends of a long row turn a little to the middle
                figures.Add(Make(list[i], p, rot * Quaternion.Euler(0f, (i - (n - 1) * 0.5f) * 5f, 0f)));
            }
            Selected = Mathf.Clamp(Selected, 0, Mathf.Max(0, n - 1));
            Place();
        }

        /// <summary>The figure being designed, built again when the design changes.</summary>
        public void Design(object look)
        {
            if (Showing != View.Design) return;
            string sig = SigOf(look);
            if (design != null && design.Sig == sig) return;
            ClearDesign();
            design = Make(look, Ground(designAt), Facing(designAt));
        }

        /// <summary>The chosen figure greets.</summary>
        public void Greet()
        {
            if (Selected < 0 || Selected >= figures.Count) return;
            var a = figures[Selected].Anim;
            if (a != null && a.Has("Yes")) a.Play("Yes", false, 0.2f, 1f, true);
        }

        void Update()
        {
            if (Showing == View.Select || Showing == View.Design) Aside();
            if (Showing == View.Select)
                for (int i = 0; i < figures.Count; i++)
                {
                    var f = figures[i];
                    if (f.Root == null) continue;
                    f.Step = Mathf.MoveTowards(f.Step, i == Selected ? 1f : 0f, Time.unscaledDeltaTime * 3f);
                    float ease = f.Step * f.Step * (3f - 2f * f.Step);
                    f.Root.transform.position = f.Home + Facing(selectAt) * Vector3.forward * (0.85f * ease);
                    if (f.Anim != null && f.Anim.Finished) f.Anim.Play(AvatarView.Clip(f.Anim, "Idle"));
                }
            if (Showing == View.Design && design != null && design.Root != null)
                design.Root.transform.rotation = Facing(designAt) * Quaternion.Euler(0f, Turn, 0f);
        }

        void LateUpdate()
        {
            if (Showing != View.None) Place();
        }

        void Place()
        {
            if (cam == null) return;
            float aspect = Mathf.Max(1f, cam.aspect);
            if (Showing == View.City)
            {
                // a slow turn high over the eastern city
                float a = (Time.unscaledTime - started) * 0.035f + 0.6f;
                Vector3 mid = G.OnGround(G.P(0f, 0f, 0f));
                cam.transform.position = mid + new Vector3(Mathf.Sin(a) * 150f, 62f, Mathf.Cos(a) * 150f);
                cam.transform.LookAt(mid + Vector3.up * 6f);
            }
            else if (Showing == View.Select)
            {
                Vector3 centre = Ground(selectAt), fwd = Facing(selectAt) * Vector3.forward;
                int n = Mathf.Max(1, figures.Count);
                float half = (n > 4 ? 1.45f : 1.7f) * (n - 1) * 0.5f + 1.5f;
                float d = Mathf.Max(6.4f, half / (Mathf.Tan(cam.fieldOfView * 0.5f * Mathf.Deg2Rad) * aspect));
                cam.transform.position = centre + fwd * (d + 0.6f) + Vector3.up * 1.25f;
                cam.transform.LookAt(centre + Vector3.up * 1.02f);
            }
            else if (Showing == View.Design)
            {
                Vector3 centre = Ground(designAt), fwd = Facing(designAt) * Vector3.forward;
                float tall = design != null ? design.Tall : 1.8f;
                near = Mathf.Lerp(near, Near ? 1.7f : 4.7f, Mathf.Clamp01(Time.unscaledDeltaTime * 6f));
                float t = Mathf.InverseLerp(4.7f, 1.7f, near);
                float look = Mathf.Lerp(0.9f, tall * 0.87f, t);
                cam.transform.position = centre + fwd * near + Vector3.up * Mathf.Lerp(1.15f, tall * 0.9f, t);
                cam.transform.LookAt(centre + Vector3.up * look);
            }
        }

        /// <summary>Where a point of the world is on the screens' 900-high canvas.</summary>
        Vector2 OnCanvas(Vector3 world)
        {
            Vector3 s = cam.WorldToScreenPoint(world);
            float k = Screen.height / Hud.RefH;
            return new Vector2(s.x / k, (Screen.height - s.y) / k);
        }

        /// <summary>The rectangle figure `i` fills on the canvas (feet to head).</summary>
        public Rect RectOf(int i)
        {
            if (cam == null || i < 0 || i >= figures.Count || figures[i].Root == null) return new Rect();
            Vector3 feet = figures[i].Root.transform.position;
            Vector2 a = OnCanvas(feet), b = OnCanvas(feet + Vector3.up * figures[i].Tall);
            float hgt = Mathf.Abs(a.y - b.y), wid = hgt * 0.42f;
            return new Rect((a.x + b.x) * 0.5f - wid * 0.5f, Mathf.Min(a.y, b.y), wid, hgt);
        }

        public int FigureAt(Vector2 canvas)
        {
            for (int i = 0; i < figures.Count; i++) if (RectOf(i).Contains(canvas)) return i;
            return -1;
        }

        /// <summary>For the test walk: what figure `i` is ("female, 18 surfaces, 1.91 m, holds 2").</summary>
        public string Describe(int i)
        {
            Figure f = i < 0 ? design : i < figures.Count ? figures[i] : null;
            if (f == null || f.Body == null) return "none";
            int surfaces = 0, held = 0;
            foreach (var r in f.Body.GetComponentsInChildren<Renderer>(true)) if (r.enabled) surfaces += r.sharedMaterials.Length;
            foreach (var t in f.Body.GetComponentsInChildren<Transform>(true)) if (t.name.StartsWith("Held ")) held++;
            Vector3 s = f.Body.transform.localScale;
            return surfaces + " surfaces, scale " + s.x.ToString("0.00") + " x " + s.y.ToString("0.00") + ", holds " + held;
        }

        /// <summary>
        /// What figure `i` (-1: the design) is seen in: the shown pieces of
        /// gear ("A_") and clothing ("L_") and what it holds, in order, so
        /// that it can be laid beside what the same character wears in the world.
        /// </summary>
        public string WornBy(int i)
        {
            Figure f = i < 0 ? design : i < figures.Count ? figures[i] : null;
            if (f == null || f.Body == null) return "";
            var seen = new SortedSet<string>(System.StringComparer.Ordinal);
            foreach (var r in f.Body.GetComponentsInChildren<Renderer>(true))
            {
                if (!r.enabled) continue;
                Transform t = r.transform;
                string n = t.parent != null && t.parent.GetComponent<Renderer>() != null ? t.parent.name : t.name;
                if (n.StartsWith("A_") || n.StartsWith("L_")) seen.Add(n);
            }
            foreach (var t in f.Body.GetComponentsInChildren<Transform>(true)) if (t.name.StartsWith("Held ")) seen.Add(t.name);
            return string.Join(" ", new List<string>(seen).ToArray());
        }

        /// <summary>
        /// For the test walk: the head of figure `i` (-1: the design): the hair parts
        /// shown, the face blend shapes at full, and the head's texture
        /// ("Hair_Topknot | Face1 | T_Face_M1").
        /// </summary>
        public string HeadOf(int i)
        {
            Figure f = i < 0 ? design : i < figures.Count ? figures[i] : null;
            if (f == null || f.Body == null) return "";
            var hair = new SortedSet<string>(System.StringComparer.Ordinal);
            string faces = "", tex = "";
            foreach (var r in f.Body.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                if (!r.enabled) continue;
                Transform t = r.transform;
                string n = t.parent != null && t.parent.GetComponent<Renderer>() != null ? t.parent.name : t.name;
                if (n.StartsWith("Hair_")) hair.Add(n);
                if (n != "Body_Head" || r.sharedMesh == null) continue;
                for (int k = 0; k < r.sharedMesh.blendShapeCount; k++)
                    if (r.GetBlendShapeWeight(k) > 50f) faces += (faces != "" ? "," : "") + r.sharedMesh.GetBlendShapeName(k);
                var m = r.sharedMaterial;
                if (m != null && m.HasProperty("_MainTex") && m.GetTexture("_MainTex") != null) tex = m.GetTexture("_MainTex").name;
            }
            return string.Join(" ", new List<string>(hair).ToArray()) + " | " + faces + " | " + tex;
        }

        public Vector3 SizeOf(int i)
        {
            Figure f = i < 0 ? design : i < figures.Count ? figures[i] : null;
            return f != null && f.Body != null ? f.Body.transform.localScale : Vector3.zero;
        }

        public int HeldBy(int i)
        {
            Figure f = i < 0 ? design : i < figures.Count ? figures[i] : null;
            int held = 0;
            if (f != null && f.Body != null) foreach (var t in f.Body.GetComponentsInChildren<Transform>(true)) if (t.name.StartsWith("Held ")) held++;
            return held;
        }
    }
}
