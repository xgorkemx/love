using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The player's body, dressed in what is worn. The whole body model is kept
    /// (skin, the cloth outfit, every armour set) and the parts are shown by the
    /// Godot client's rules, baked as world.json "wardrobe": a garment shows
    /// unless armour is worn over its zone, skin shows where nothing covers it,
    /// hair hides under a helmet, and the weapon and shield are the models of
    /// the worn items, with the glow of their enhancement (+1 .. +10).
    /// </summary>
    public class Wardrobe : MonoBehaviour
    {
        public static Wardrobe Me;
        static readonly Dictionary<int, Material> glows = new Dictionary<int, Material>();

        readonly Dictionary<string, List<KeyValuePair<Renderer, int>>> parts = new Dictionary<string, List<KeyValuePair<Renderer, int>>>();
        readonly Dictionary<Renderer, Material[]> plain = new Dictionary<Renderer, Material[]>();
        readonly HashSet<string> shown = new HashSet<string>();
        Transform handR, handL;
        GameObject main, off;
        string mainSig = "", offSig = "";
        int version = -1;

        public static object Data => J.Get(G.World, "wardrobe");
        public GameObject Main => main;
        public GameObject Off => off;
        public string MainModel { get; private set; } = "";
        public string OffModel { get; private set; } = "";

        /// <summary>The player's body under `parent`, or null when the world file has no wardrobe.</summary>
        public static GameObject Build(Transform parent, out AnimPlayer anim)
        {
            anim = null;
            if (Data == null) return null;
            var prefab = G.Prefab("characters/body_" + J.S(Data, "gender", "male") + ".gltf");
            if (prefab == null) return null;
            var body = new GameObject("Body");
            body.transform.SetParent(parent, false);
            var armature = Instantiate(prefab, body.transform, false);
            armature.name = "Armature";          // the clips address bones as "Armature/root/..."
            armature.transform.localPosition = Vector3.zero;
            armature.transform.localRotation = Quaternion.identity;
            var w = body.AddComponent<Wardrobe>();
            foreach (var r in body.GetComponentsInChildren<Renderer>(true))
            {
                // a mesh with several surfaces may be split over the part's object and children of it
                Transform t = r.transform;
                string part = t.parent != null && t.parent.GetComponent<Renderer>() != null ? t.parent.name : t.name;
                if (r is SkinnedMeshRenderer smr) smr.updateWhenOffscreen = false;
                if (!w.parts.TryGetValue(part, out var list)) w.parts[part] = list = new List<KeyValuePair<Renderer, int>>();
                w.plain[r] = r.sharedMaterials;
                for (int i = 0; i < r.sharedMaterials.Length; i++) list.Add(new KeyValuePair<Renderer, int>(r, i));
            }
            w.handR = AvatarView.Find(body.transform, "hand_r");
            w.handL = AvatarView.Find(body.transform, "hand_l");
            anim = body.AddComponent<AnimPlayer>();
            anim.Setup(AvatarView.HumanClips());
            Me = w;
            w.Dress();
            return body;
        }

        void LateUpdate()
        {
            if (version != Items.Version) Dress();
        }

        /// <summary>The armour set a worn piece shows: "armor/1", or "" for a piece with no model of its own.</summary>
        public static string SetOf(string key)
        {
            object it = Items.Item(key);
            string cat = J.S(it, "category");
            if (cat == "") return "";
            string set = cat + "/" + Mathf.Clamp(J.I(it, "band", 0), 0, 2);
            return J.Has(J.Get(Data, "armour"), set) ? set : "";
        }

        /// <summary>Show the parts for what is worn now, and hold the worn weapon and shield.</summary>
        public void Dress()
        {
            version = Items.Version;
            object data = Data;
            var naked = J.D(J.Get(data, "naked"));
            var garments = J.D(J.Get(data, "garments"));
            var worn = new Dictionary<string, string>();        // slot -> "armor/1"
            foreach (var kv in Items.Worn)
            {
                string set = SetOf(kv.Value);
                if (set != "") worn[kv.Key] = set;
            }
            var covered = new HashSet<string>();
            var cloth = new HashSet<string>();
            foreach (var kv in garments)
            {
                if (worn.ContainsKey(J.S(kv.Value, "zone"))) continue;
                cloth.Add(kv.Key);
                foreach (object r in J.L(J.Get(kv.Value, "covers"))) covered.Add(J.S(r));
            }
            foreach (var kv in worn)
                foreach (object r in J.L(J.Get(J.Get(J.Get(data, "covers"), kv.Key), kv.Value.Split('/')[0])))
                    covered.Add(J.S(r));
            bool helmet = worn.ContainsKey("head");

            shown.Clear();
            foreach (var kv in parts)
            {
                string n = kv.Key;
                object surfaces = null;
                if (n == "Eyes" || n == "Brows") surfaces = J.Get(naked, n);
                else if (n.StartsWith("Body_")) surfaces = covered.Contains(n.Substring(5)) ? null : J.Get(naked, n);
                else if (n.StartsWith("Hair_")) surfaces = helmet && n != "Hair_Beard" ? null : J.Get(naked, n);
                else if (n.StartsWith("L_")) surfaces = cloth.Contains(n) ? J.Get(garments[n], "surfaces") : null;
                else if (n.StartsWith("A_"))
                    foreach (var s in worn)
                        if (n.StartsWith("A_" + s.Value.Split('/')[0] + "_" + s.Key))
                            surfaces = J.Get(J.Get(J.Get(J.Get(data, "armour"), s.Value), "parts"), n);
                bool show = surfaces != null;
                if (show) shown.Add(n);
                var list = J.L(surfaces);
                var mats = new Dictionary<Renderer, Material[]>();
                for (int i = 0; i < kv.Value.Count; i++)
                {
                    Renderer r = kv.Value[i].Key;
                    r.enabled = show;
                    if (!show || i >= list.Count) continue;
                    if (!mats.TryGetValue(r, out var m)) mats[r] = m = (Material[])plain[r].Clone();
                    int slot = kv.Value[i].Value;
                    if (m[slot] != null) m[slot] = AvatarView.Tinted(m[slot], G.Col(J.Get(list[i], "c")), J.S(list[i], "t"));
                }
                foreach (var pr in mats) pr.Key.sharedMaterials = pr.Value;
            }

            // the weapon and the shield: the worn item's own model, or the plain one of the class
            string wm = "", sm = "";
            if (Items.Worn.TryGetValue("weapon", out string wk)) wm = J.S(Items.Item(wk), "model", J.S(data, "default_weapon", "jian"));
            if (Items.Worn.TryGetValue("shield", out string sk)) sm = J.S(Items.Item(sk), "model", J.S(data, "default_shield", "shield_round"));
            bool bow = J.S(J.Get(J.Get(data, "models"), wm), "kind") == "bow";
            if (bow) sm = "";                    // a bow is held in the left hand and needs both
            Hold(ref main, ref mainSig, wm, Items.PlusOf("weapon"), bow ? handL : handR);
            Hold(ref off, ref offSig, sm, Items.PlusOf("shield"), handL);
            MainModel = wm;
            OffModel = sm;
        }

        void Hold(ref GameObject held, ref string sig, string model, int plus, Transform hand)
        {
            string now = model == "" ? "" : model + "+" + plus + "@" + (hand != null ? hand.name : "");
            if (now == sig) return;
            sig = now;
            if (held != null) Destroy(held);
            held = null;
            if (model == "" || hand == null) return;
            held = Piece(model, plus, hand, true);
        }

        /// <summary>
        /// One weapon or shield model under `parent`, with the glow of its
        /// enhancement; `mounted` seats it in a fist the way the hands hold it.
        /// </summary>
        public static GameObject Piece(string model, int plus, Transform parent, bool mounted)
        {
            object def = J.Get(J.Get(Data, "models"), model);
            var prefab = def != null ? G.Prefab(J.S(def, "m")) : null;
            if (prefab == null) return null;
            var go = Instantiate(prefab, parent, false);
            go.name = "Held " + model + (plus > 0 ? " +" + plus : "");
            if (mounted)
            {
                object mount = J.Get(J.Get(Data, "mounts"), J.S(def, "kind", "blade"));
                go.transform.localPosition = G.P(J.Get(mount, "p"));
                go.transform.localRotation = G.Q(J.Get(mount, "q"));
                go.transform.localScale = G.Scale(J.Get(mount, "s"));
            }
            Glow(go, plus);
            return go;
        }

        /// <summary>The settings of a glow level: colour, energy, rim, sweep, flow, pulse, rainbow, grow, speed, name.</summary>
        public static object Level(int plus) => J.Get(J.Get(Data, "glow"), Mathf.Clamp(plus, 1, 10).ToString());
        public static string GlowName(int plus) => plus > 0 ? J.S(Level(plus), "name") : "";

        static Material GlowMaterial(int plus)
        {
            plus = Mathf.Clamp(plus, 1, 10);
            if (glows.TryGetValue(plus, out var m) && m != null) return m;
            object d = Level(plus);
            m = new Material(G.Shader("JadeEnhance")) { name = "glow +" + plus };
            m.SetColor("_Color", G.Col(J.Get(d, "c")));
            m.SetFloat("_Energy", J.F(d, "energy", 1f));
            m.SetFloat("_Rim", J.F(d, "rim"));
            m.SetFloat("_Sweep", J.F(d, "sweep"));
            m.SetFloat("_Flow", J.F(d, "flow"));
            m.SetFloat("_Pulse", J.F(d, "pulse"));
            m.SetFloat("_Rainbow", J.F(d, "rainbow"));
            m.SetFloat("_Grow", J.F(d, "grow", 0.003f));
            m.SetFloat("_Speed", J.F(d, "speed", 1f));
            glows[plus] = m;
            return m;
        }

        /// <summary>
        /// Give a held piece the glow of +`plus`: a glowing shell over every mesh,
        /// a light from +9 and rising sparks at +10. Returns the number of shells.
        /// </summary>
        public static int Glow(GameObject piece, int plus)
        {
            if (piece == null || plus <= 0 || Level(plus) == null) return 0;
            var mat = GlowMaterial(plus);
            int n = 0;
            bool any = false;
            var box = new Bounds();
            foreach (var mf in piece.GetComponentsInChildren<MeshFilter>(true))
            {
                Mesh mesh = mf.sharedMesh;
                if (mesh == null || mf.GetComponent<MeshRenderer>() == null) continue;
                var shell = new GameObject("Glow");
                shell.transform.SetParent(mf.transform, false);
                shell.AddComponent<MeshFilter>().sharedMesh = mesh;
                var r = shell.AddComponent<MeshRenderer>();
                var mats = new Material[Mathf.Max(1, mesh.subMeshCount)];
                for (int i = 0; i < mats.Length; i++) mats[i] = mat;
                r.sharedMaterials = mats;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.receiveShadows = false;
                n++;
                // the piece's box, in its own space (for the light and the sparks)
                Bounds b = mesh.bounds;
                for (int c = 0; c < 8; c++)
                {
                    var corner = b.center + Vector3.Scale(b.extents, new Vector3((c & 1) == 0 ? -1f : 1f, (c & 2) == 0 ? -1f : 1f, (c & 4) == 0 ? -1f : 1f));
                    Vector3 p = piece.transform.InverseTransformPoint(mf.transform.TransformPoint(corner));
                    if (!any) box = new Bounds(p, Vector3.zero);
                    else box.Encapsulate(p);
                    any = true;
                }
            }
            if (n == 0 || plus < 9) return n;
            Color col = G.Col(J.Get(Level(plus), "c"));
            var lightGo = new GameObject("GlowLight");
            lightGo.transform.SetParent(piece.transform, false);
            lightGo.transform.localPosition = box.center;
            var light = lightGo.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = col;
            light.intensity = plus == 9 ? 0.8f : 1.2f;
            light.range = 1.4f;
            light.shadows = LightShadows.None;
            if (plus >= 10) Fx.Sparkles(piece.transform, box.center, box.size, new Color(col.r, col.g, col.b, 0.9f));
            return n;
        }

        public bool Shown(string part) => shown.Contains(part);

        /// <summary>What shows now, in a line (for the test walk).</summary>
        public string Describe()
        {
            var a = new List<string>(shown);
            a.Sort(System.StringComparer.Ordinal);
            return string.Join(" ", a.ToArray()) + " | weapon " + (MainModel == "" ? "none" : MainModel + " +" + Items.PlusOf("weapon")) + " | shield " + (OffModel == "" ? "none" : OffModel + " +" + Items.PlusOf("shield"));
        }
    }
}
