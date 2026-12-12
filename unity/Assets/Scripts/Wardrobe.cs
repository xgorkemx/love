using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The player's body, dressed. The whole body model is kept (skin, every
    /// garment, every armour set, every costume) and its parts are shown and
    /// coloured by the Unity client's own design (Looks): the chosen body,
    /// skin, hair and eyes; the chosen outfit unless armour is worn over it;
    /// the armour sets in their materials; a costume over everything; the
    /// jewellery (Jewels); and the weapon and shield of the worn items with
    /// the glow of their enhancement (+1 .. +10).
    /// </summary>
    public class Wardrobe : MonoBehaviour
    {
        public const int Layer = 10;             // the player's body: what the look window's camera draws
        public static Wardrobe Me;
        static readonly Dictionary<int, Material> glows = new Dictionary<int, Material>();

        readonly Dictionary<string, List<KeyValuePair<Renderer, int>>> parts = new Dictionary<string, List<KeyValuePair<Renderer, int>>>();
        readonly Dictionary<Renderer, Material[]> plain = new Dictionary<Renderer, Material[]>();
        readonly HashSet<string> shown = new HashSet<string>();
        readonly Dictionary<string, Transform> bones = new Dictionary<string, Transform>();
        readonly Dictionary<string, Matrix4x4> rest = new Dictionary<string, Matrix4x4>();
        readonly Dictionary<string, string> kinds = new Dictionary<string, string>();     // part -> the kinds of its surfaces (for the test)
        readonly Jewels jewels = new Jewels();
        Transform handR, handL;
        GameObject main, off;
        string mainSig = "", offSig = "";
        int version = -1, lookVersion = -1;

        public static object Data => J.Get(G.World, "wardrobe");
        public GameObject Main => main;
        public GameObject Off => off;
        public string MainModel { get; private set; } = "";
        public string OffModel { get; private set; } = "";
        public int BuiltGender { get; private set; }
        public bool Stale => BuiltGender != Looks.Gender;
        public Jewels Jewels => jewels;
        /// <summary>The arms' own layer: a spear and a longsword in both hands, a bow drawn.</summary>
        public ArmPose Pose { get; private set; }
        public int PartCount => parts.Count;

        /// <summary>The player's body under `parent`, or null when the world file has no wardrobe.</summary>
        public static GameObject Build(Transform parent, out AnimPlayer anim)
        {
            anim = null;
            if (Data == null) return null;
            var prefab = G.Prefab("characters/body_" + Looks.GenderName + ".gltf");
            if (prefab == null) return null;
            var body = new GameObject("Body");
            body.transform.SetParent(parent, false);
            var armature = Instantiate(prefab, body.transform, false);
            armature.name = "Armature";          // the clips address bones as "Armature/root/..."
            armature.transform.localPosition = Vector3.zero;
            armature.transform.localRotation = Quaternion.identity;
            var w = body.AddComponent<Wardrobe>();
            w.BuiltGender = Looks.Gender;
            foreach (var r in body.GetComponentsInChildren<Renderer>(true))
            {
                // a mesh with several surfaces may be split over the part's object and children of it
                Transform t = r.transform;
                string part = t.parent != null && t.parent.GetComponent<Renderer>() != null ? t.parent.name : t.name;
                // one body: its bounds follow the pose, so a close camera does not lose the hands
                // (the bounds at rest are those of the arms held out)
                if (r is SkinnedMeshRenderer smr) smr.updateWhenOffscreen = true;
                r.gameObject.layer = Layer;
                if (!w.parts.TryGetValue(part, out var list)) w.parts[part] = list = new List<KeyValuePair<Renderer, int>>();
                w.plain[r] = r.sharedMaterials;
                for (int i = 0; i < r.sharedMaterials.Length; i++) list.Add(new KeyValuePair<Renderer, int>(r, i));
            }
            // the bones things hang on, and the body's space seen from each while it stands at rest
            foreach (string name in new[] { "hand_r", "hand_l", "Head", "spine_03", "ring_01_l", "ring_01_r" })
            {
                Transform b = AvatarView.Find(body.transform, name);
                if (b == null) continue;
                w.bones[name] = b;
                w.rest[name] = b.worldToLocalMatrix * body.transform.localToWorldMatrix;
            }
            // every bone, for what is skinned to the body after it is made (the necklace)
            foreach (var t in armature.GetComponentsInChildren<Transform>(true))
            {
                if (w.bones.ContainsKey(t.name) || t.GetComponent<Renderer>() != null) continue;
                w.bones[t.name] = t;
                w.rest[t.name] = t.worldToLocalMatrix * body.transform.localToWorldMatrix;
            }
            if (Looks.Male) w.Fit("Hair_Long", new Vector3(0f, 0.043f, 0.004f));
            w.bones.TryGetValue("hand_r", out w.handR);
            w.bones.TryGetValue("hand_l", out w.handL);
            anim = body.AddComponent<AnimPlayer>();
            anim.Setup(AvatarView.HumanClips());
            Me = w;
            w.Pose = ArmPose.Attach(w);
            w.Dress();
            return body;
        }

        /// <summary>
        /// Move a part that hangs on the head by `by` (body space, metres). The long
        /// hair is one mesh for both bodies, made for the woman's head; the man's
        /// skull stands higher. The part's bones are replaced by shifted stand-ins.
        /// </summary>
        void Fit(string part, Vector3 by)
        {
            if (!parts.TryGetValue(part, out var list) || !bones.TryGetValue("Head", out Transform head)) return;
            Transform stand = null;
            foreach (var kv in list)
            {
                if (!(kv.Key is SkinnedMeshRenderer r)) continue;
                var bs = r.bones;
                bool changed = false;
                for (int i = 0; i < bs.Length; i++)
                {
                    if (bs[i] != head) continue;
                    if (stand == null)
                    {
                        stand = new GameObject("Head " + part).transform;
                        stand.SetParent(head, false);
                        stand.localPosition = Rest("Head").MultiplyVector(by);
                    }
                    bs[i] = stand;
                    changed = true;
                }
                if (changed) r.bones = bs;
                if (r.rootBone == head && stand != null) r.rootBone = stand;
            }
            Fitted = stand != null;
        }

        public bool Fitted { get; private set; }
        public Transform Bone(string name) => bones.TryGetValue(name, out var b) ? b : null;
        public Matrix4x4 Rest(string name) => rest.TryGetValue(name, out var m) ? m : Matrix4x4.identity;

        void LateUpdate()
        {
            if (!Stale && (version != Items.Version || lookVersion != Looks.Version)) Dress();
        }

        /// <summary>The armour set a worn piece shows: "armor/1", or "" for a piece with no model of its own.</summary>
        public static string SetOf(string key)
        {
            object it = Items.Item(key);
            string cat = J.S(it, "category");
            int band = J.I(it, "band", 0);
            if (cat == "" && !Plain(key, J.I(it, "level", 1), out cat, out band)) return "";
            string set = cat + "/" + Mathf.Clamp(band, 0, 5);
            return Looks.Armours.ContainsKey(set) && J.Has(J.Get(Data, "armour"), set) ? set : "";
        }

        /// <summary>
        /// How the body parts of a set are named: "A_armor_" for the first three
        /// sets of a kind (one mesh, three colourings), "A_armor4_" and on for the
        /// Constantinople sets, each a mesh of its own.
        /// </summary>
        public static string Prefix(string set)
        {
            string[] p = set.Split('/');
            int band = p.Length > 1 && int.TryParse(p[1], out int b) ? b : 0;
            return "A_" + p[0] + (band >= 3 ? (band + 1).ToString() : "") + "_";
        }

        /// <summary>
        /// The kind and band the first gear of the three classes is drawn as:
        /// it was made before armor, protector and garment were told apart,
        /// and a character who still wears it must be seen in it.
        /// </summary>
        static bool Plain(string key, int level, out string cat, out int band)
        {
            band = level <= 8 ? 0 : level <= 16 ? 1 : 2;
            bool first = level < 8;                  // the first tier of each is quilted cloth
            if (key.StartsWith("eastern_chest_")) cat = first ? "garment" : "protector";
            else if (key.StartsWith("western_chest_")) cat = first ? "garment" : "armor";
            else if (key.StartsWith("archer_chest_")) cat = level >= 8 && level < 20 ? "protector" : "garment";
            else if (key.StartsWith("boots_")) cat = first ? "garment" : level < 35 ? "protector" : "armor";
            else cat = "";
            return cat != "";
        }

        /// <summary>
        /// The pieces of an outfit that read as gear (a shoulder guard, a
        /// weapon strap, bound wrists and shins): the people of the cities
        /// wear them, a player's character does not, so that what is seen on
        /// it is what it has put on.
        /// </summary>
        public static bool GearLike(string part) => part == "L_Pauldron_L" || part == "L_Strap" || part == "L_ArmWraps" || part == "L_ShinWraps";

        /// <summary>Show the parts for the look and for what is worn now, in their colours, and hold the worn weapon and shield.</summary>
        public void Dress()
        {
            version = Items.Version;
            lookVersion = Looks.Version;
            transform.localScale = Looks.BodyScale(Looks.Height, Looks.Weight);
            Physique.Apply(gameObject, Looks.Gender, Looks.Preset);
            object data = Data;
            var worn = new Dictionary<string, string>();        // slot -> "armor/1"
            foreach (var kv in Items.Worn)
            {
                string set = SetOf(kv.Value);
                if (set != "") worn[kv.Key] = set;
            }
            bool gloves = worn.ContainsKey("hands");
            // a costume: the outfit piece goes over the armour, the headpiece over the helmet
            string dress = Looks.Part(Looks.ShownIn(0), "dress"), hat = Looks.Part(Looks.ShownIn(1), "hat"), extra = Looks.Part(Looks.ShownIn(2), "att");
            if (!parts.ContainsKey(dress)) dress = "";
            if (!parts.ContainsKey(hat)) hat = "";
            if (!parts.ContainsKey(extra)) extra = "";
            if (dress != "") worn.Clear();
            if (hat != "") worn.Remove("head");
            bool helmet = worn.ContainsKey("head") || hat != "";
            bool hideHair = worn.ContainsKey("head") || (hat != "" && !Looks.CostumeFlag(hat, 'h'));
            bool hideBeard = hat != "" && Looks.CostumeFlag(hat, 'f');

            var covered = new HashSet<string>();
            var cloth = new Dictionary<string, string[]>();     // garment part -> its surfaces' colours
            if (dress == "")
                foreach (var kv in Looks.Worn.Parts)
                {
                    if (GearLike(kv.Key)) continue;
                    if (Looks.Zone.TryGetValue(kv.Key, out string zone) && worn.ContainsKey(zone)) continue;
                    cloth[kv.Key] = kv.Value;
                    if (Looks.Covers.TryGetValue(kv.Key, out string cv)) foreach (string r in cv.Split(',')) covered.Add(r);
                }
            bool strawHat = false;
            var head = Looks.Headwears[Mathf.Clamp(Looks.Headwear, 0, Looks.Headwears.Length - 1)];
            if (!helmet && head[1] != "")
                foreach (string p in head[1].Split('|'))
                {
                    cloth[p] = head[2].Split(',');
                    strawHat |= p == "East_StrawHat";
                }
            foreach (string r in Looks.CostumeCovers(dress)) covered.Add(r);
            foreach (var kv in worn)
                foreach (object r in J.L(J.Get(J.Get(J.Get(data, "covers"), kv.Key), kv.Value.Split('/')[0])))
                    covered.Add(J.S(r));
            if (Looks.Tattoo && Looks.Male && dress == "" && !worn.ContainsKey("chest") && !covered.Contains("Torso")) cloth["L_Tattoo"] = new[] { "ffffff" };
            string hair = Looks.Hairs[Mathf.Clamp(Looks.Hair, 0, Looks.Hairs.Length - 1)].Hex;
            // the preset's face: its facial hair, and its face and eye textures
            string facial = Looks.Male ? Physique.FacialHair(Looks.Gender, Looks.Preset) : "";
            Texture faceTex = Physique.FaceTexture(Looks.Gender, Looks.Preset), eyeTex = Physique.EyeTexture(Looks.Gender, Looks.Preset);

            Color skin = Looks.SkinTint;
            Color hairCol = Looks.HairTint;
            skin.a = hairCol.a = 1f;
            var eye = Looks.EyeColours[Mathf.Clamp(Looks.Eyes, 0, Looks.EyeColours.Length - 1)];

            shown.Clear();
            kinds.Clear();
            foreach (var kv in parts)
            {
                string n = kv.Key;
                bool show;
                string[] specs = null;
                Looks.Armour armour = null;
                Dictionary<string, Color> costume = null;
                if (n == "Eyes" || n == "Brows") show = true;
                else if (n.StartsWith("Body_")) show = !covered.Contains(n.Substring(5));
                else if (Looks.FacialHair(n)) show = Looks.Male && !hideBeard && ((n == "Hair_Beard" && Looks.Beard) || n == facial || n == hair);
                else if (n.StartsWith("Hair_")) show = n == hair && !hideHair && !(strawHat && Looks.HatHides.Contains(n));
                else if (n == "L_Topknot" || n == "L_Ornament") show = !Looks.OwnKnot.Contains(hair) && cloth.TryGetValue(n, out specs);
                else if (n.StartsWith("L_") || n == "East_StrawHat") show = cloth.TryGetValue(n, out specs);
                else if (n.StartsWith("A_"))
                {
                    foreach (var s in worn)
                        if (n.StartsWith(Prefix(s.Value) + s.Key)) armour = Looks.Armours[s.Value];
                    show = armour != null;
                }
                else if (n.StartsWith("X_"))
                {
                    show = n == dress || n == hat || n == extra;
                    if (show) costume = Looks.CostumeColours(n);
                }
                else show = false;
                if (show) shown.Add(n);
                var mats = new Dictionary<Renderer, Material[]>();
                var used = new List<string>();
                for (int i = 0; i < kv.Value.Count; i++)
                {
                    Renderer r = kv.Value[i].Key;
                    r.enabled = show;
                    if (!show) continue;
                    if (!mats.TryGetValue(r, out var m)) mats[r] = m = (Material[])plain[r].Clone();
                    int slot = kv.Value[i].Value;
                    Material src = plain[r][slot];
                    if (src == null) continue;
                    string name = CharMat.Clean(src.name), kind = CharMat.KindOf(name), over;
                    Texture tex = CharMat.SourceTexture(src);
                    Material made;
                    if (n == "Eyes") made = CharMat.Make("eyes", Color.white, eyeTex != null ? eyeTex : tex, Looks.Eyes > 0, eye.Colour);
                    else if (n.StartsWith("Body_")) made = CharMat.Make(kind = "skin", skin, n == "Body_Head" && faceTex != null ? faceTex : tex);
                    else if (Looks.Ornament(name)) made = CharMat.Make(kind, CharMat.SourceColour(src));
                    else if (n == "Brows" || n.StartsWith("Hair_")) made = CharMat.Make(kind = "hair", hairCol, tex);
                    else if (specs != null)
                    {
                        Color c = Looks.Design(specs[Mathf.Min(i, specs.Length - 1)], out over);
                        if (over != "") { kind = over; tex = null; }
                        made = CharMat.Make(kind, c, tex);
                    }
                    else if (armour != null)
                    {
                        Color c = Looks.Design(name == "AM_trim" ? armour.Trim : name == "AM_accent" ? armour.Accent : armour.Main, out over);
                        made = CharMat.Make(kind = over != "" ? over : kind, c);
                    }
                    else if (costume != null) made = Looks.CostumeMaterial(n, name, costume.TryGetValue(name, out Color cc) ? cc : Color.white, tex, r, slot, ref kind);
                    else made = null;
                    if (made != null) m[slot] = made;
                    used.Add(kind);
                }
                foreach (var pr in mats) pr.Key.sharedMaterials = pr.Value;
                if (show) kinds[n] = string.Join(",", used.ToArray());
            }

            // the jewellery: rings stay under gloves, earrings under a helmet or a hood
            bool gloved = (gloves && dress == "") || covered.Contains("Hands");
            jewels.Apply(this, shown, gloved, hideHair);

            // the weapon and the shield: the worn item's own model, or the plain one of the class
            string wm = "", sm = "";
            if (Items.Worn.TryGetValue("weapon", out string wk)) wm = Folk.ArmOf(wk, Items.Arch, false);
            if (Items.Worn.TryGetValue("shield", out string sk)) sm = Folk.ArmOf(sk, Items.Arch, true);
            bool bow = J.S(J.Get(J.Get(data, "models"), wm), "kind") == "bow";
            if (bow) sm = "";                    // a bow is held in the left hand and needs both
            var arm = Arms.Free ? Arms.Held : null;
            if (arm != null && !arm.Shield) sm = "";   // only a dao leaves the other arm for a shield
            Hold(ref main, ref mainSig, wm, Items.PlusOf("weapon"), bow ? handL : handR);
            Hold(ref off, ref offSig, sm, Items.PlusOf("shield"), handL);
            MainModel = wm;
            OffModel = sm;
        }

        /// <summary>The material now on surface `i` of a part, or null.</summary>
        public Material MaterialOf(string part, int i)
        {
            if (!parts.TryGetValue(part, out var list) || i < 0 || i >= list.Count) return null;
            var m = list[i].Key.sharedMaterials;
            return list[i].Value < m.Length ? m[list[i].Value] : null;
        }

        /// <summary>How many shown surfaces use each shader: "Jade/Character 14".</summary>
        public string Shaders()
        {
            var count = new SortedDictionary<string, int>(System.StringComparer.Ordinal);
            foreach (var kv in parts)
            {
                if (!shown.Contains(kv.Key)) continue;
                for (int i = 0; i < kv.Value.Count; i++)
                {
                    var m = MaterialOf(kv.Key, i);
                    string n = m != null && m.shader != null ? m.shader.name : "none";
                    count[n] = (count.TryGetValue(n, out int c) ? c : 0) + 1;
                }
            }
            var a = new List<string>();
            foreach (var kv in count) a.Add(kv.Key + " " + kv.Value);
            return string.Join(", ", a.ToArray());
        }

        /// <summary>The kinds of material on a shown part's surfaces: "silk,trim".</summary>
        public string Kinds(string part) => kinds.TryGetValue(part, out string k) ? k : "";

        void Hold(ref GameObject held, ref string sig, string model, int plus, Transform hand)
        {
            string now = model == "" ? "" : model + "+" + plus + "@" + (hand != null ? hand.name : "");
            if (now == sig) return;
            sig = now;
            if (held != null) Destroy(held);
            held = null;
            if (model == "" || hand == null) return;
            held = Piece(model, plus, hand, true);
            if (held != null) foreach (var t in held.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = Layer;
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

        public static Material GlowMaterialOf(int plus) => Level(plus) != null ? GlowMaterial(plus) : null;

        /// <summary>The light a glowing piece carries (from +5) and how many sparks rise from it a second (from +7): the Godot client's own numbers.</summary>
        public static float GlowLight(int plus) => plus < 5 ? 0f : plus < 7 ? 0.45f : plus < 9 ? 0.75f : plus < 10 ? 0.95f : 1.7f;
        public static int GlowSparks(int plus) => plus < 7 ? 0 : plus < 9 ? 12 : plus < 10 ? 20 : 64;

        /// <summary>The light (+5 and up) and the rising sparks (+7 and up) of a glowing piece, about `box` in `holder`'s space.</summary>
        public static void GlowExtras(GameObject holder, int plus, Bounds box)
        {
            if (plus < 5 || Level(plus) == null) return;
            Color col = G.Col(J.Get(Level(plus), "c"));
            var lightGo = new GameObject("GlowLight");
            lightGo.transform.SetParent(holder.transform, false);
            lightGo.transform.localPosition = box.center;
            var light = lightGo.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = col;
            light.intensity = GlowLight(plus);
            light.range = plus >= 10 ? 2.2f : 1.4f;
            light.shadows = LightShadows.None;
            if (plus >= 7) Fx.Sparkles(holder.transform, box.center, box.size, new Color(col.r, col.g, col.b, 0.9f), GlowSparks(plus) * 0.9f, plus >= 10 ? 1.25f : 0.8f);
        }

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
            if (n > 0) GlowExtras(piece, plus, box);
            return n;
        }

        public bool Shown(string part) => shown.Contains(part);
        public IEnumerable<string> ShownParts => shown;

        /// <summary>The shown gear and clothing and what is held, in the words of Stage.WornBy.</summary>
        public string WornNow
        {
            get
            {
                var seen = new SortedSet<string>(System.StringComparer.Ordinal);
                foreach (string n in shown) if (n.StartsWith("A_") || n.StartsWith("L_")) seen.Add(n);
                if (main != null) seen.Add(main.name);
                if (off != null) seen.Add(off.name);
                return string.Join(" ", new List<string>(seen).ToArray());
            }
        }

        /// <summary>What shows now, in a line (for the test walk).</summary>
        public string Describe()
        {
            var a = new List<string>(shown);
            a.Sort(System.StringComparer.Ordinal);
            return Looks.GenderName + ": " + string.Join(" ", a.ToArray()) + " | weapon " + (MainModel == "" ? "none" : MainModel + " +" + Items.PlusOf("weapon")) + " | shield " + (OffModel == "" ? "none" : OffModel + " +" + Items.PlusOf("shield"));
        }
    }
}
