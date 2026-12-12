using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The jewellery the player wears, shown on the body: earrings at the ear
    /// lobes, a necklace round the neck with its pendant on the chest, and a
    /// ring on each ring finger. Every piece is made here in code, in the
    /// metal and stone of its set, and the necklace is laid over whatever is
    /// worn on the chest (the bodies' shapes are baked by
    /// tools/unity/bake_body.py, since a build cannot read the models).
    /// The necklace is skinned: every point of it moves with the skin under
    /// it, so it stays on the chest when the body bends or turns.
    /// </summary>
    public class Jewels
    {
        public class Design
        {
            public string Name, Metal, Stone, Form;
            public string Stone2 = "";                       // a second kind of stone (the small ones on the shoulders)
            public Color MetalColour => CharMat.Hex(Metal);
            public Color StoneColour => CharMat.Hex(Stone);
            public Color Stone2Colour => CharMat.Hex(Stone2);
        }

        class Fit
        {
            public Vector3 Ear, Neck;
            public Vector2 Loop;
            public float Drop;
        }

        // the bodies' own measures (their space: x to the left, y up, z to the front)
        static readonly Fit[] fits =
        {
            new Fit { Ear = new Vector3(0.086f, 1.656f, -0.016f), Neck = new Vector3(0f, 1.55f, -0.04f), Loop = new Vector2(0.096f, 0.08f), Drop = 0.18f },
            new Fit { Ear = new Vector3(0.081f, 1.624f, -0.03f), Neck = new Vector3(0f, 1.494f, -0.042f), Loop = new Vector2(0.08f, 0.066f), Drop = 0.15f },
        };
        static readonly Design[] sets =
        {
            new Design { Name = "Caravan Copper", Metal = "c47a3c", Stone = "2fb0a8", Form = "hoop" },
            new Design { Name = "Silver Lotus", Metal = "e2e6ee", Stone = "f08ab0", Form = "lotus" },
            new Design { Name = "Golden Phoenix", Metal = "f4c542", Stone = "e0243a", Form = "phoenix" },
            // Constantinople's jeweller: Lv 32, 42, 52
            new Design { Name = "Tidewatch Pearl", Metal = "e2e6ee", Stone = "f6f0e2", Stone2 = "22b8bc", Form = "pearl" },
            new Design { Name = "Porphyry Signet", Metal = "f4c542", Stone = "7a1a90", Stone2 = "e0243a", Form = "porphyry" },
            new Design { Name = "Sunfire Halo", Metal = "f6eccc", Stone = "ff9a1a", Stone2 = "f4c542", Form = "halo" },
        };
        static readonly Design[] seals =
        {
            new Design { Name = "Copper band", Metal = "c47a3c", Stone = "", Form = "band" },
            new Design { Name = "Jade ring", Metal = "e2e6ee", Stone = "2fae7a", Form = "stone" },
            new Design { Name = "Ruby signet", Metal = "f4c542", Stone = "e0243a", Form = "signet" },
            new Design { Name = "Phoenix seal", Metal = "f4c542", Stone = "f08a2a", Form = "signet" },
            new Design { Name = "Moonstone seal", Metal = "e2e6ee", Stone = "cfe0ff", Form = "signet" },
            new Design { Name = "Sunfire seal", Metal = "f4c542", Stone = "ffd23a", Form = "signet" },
        };

        const float Clear = 0.003f;
        static object body;                               // body.json
        static readonly Dictionary<string, Dictionary<long, float>> maps = new Dictionary<string, Dictionary<long, float>>();

        readonly List<GameObject> made = new List<GameObject>();
        string sig = "";
        public int Pieces => made.Count;
        public string Info { get; private set; } = "none";
        public float NecklaceGap { get; private set; }       // how far the chain stands off the chest at its closest (m); under 0 it would cut in
        public Vector3 PendantAt { get; private set; }
        public float RingRadius { get; private set; }

        /// <summary>The design of a piece of jewellery: its set's for the jeweller's and found pieces, a seal's for the plain rings.</summary>
        public static Design Of(string key)
        {
            object it = Items.Item(key);
            if (it == null) return null;
            string slot = J.S(it, "slot");
            if (slot != "earring" && slot != "necklace" && slot != "ring") return null;
            string jewel = J.S(it, "jewel");
            int tier = TrailingNumber(jewel != "" ? jewel : key);
            if (jewel != "") return sets[Mathf.Clamp(tier, 1, sets.Length) - 1];
            return slot == "ring" ? seals[Mathf.Clamp(tier, 1, seals.Length) - 1] : sets[0];
        }

        static int TrailingNumber(string s)
        {
            int cut = s.LastIndexOf('_');
            return cut >= 0 && int.TryParse(s.Substring(cut + 1), out int n) ? n : 1;
        }

        // ------------------------------------------------------------ the chest's shape

        static object Body
        {
            get
            {
                if (body == null)
                {
                    string path = Path.Combine(Application.streamingAssetsPath, "world", "body.json");
                    body = File.Exists(path) ? MiniJson.Parse(File.ReadAllText(path)) : new Dictionary<string, object>();
                }
                return body;
            }
        }

        static long Cell(int cx, int cz) => ((long)(cx + 4096) << 16) | (uint)(cz + 4096);

        /// <summary>The top surface of the shown parts together: cell -> the highest point over it.</summary>
        static Dictionary<long, float> Top(string gender, HashSet<string> shown, out float cell)
        {
            object g = J.Get(Body, gender);
            cell = J.F(g, "cell", 0.015f);
            var names = new List<string>();
            foreach (var kv in J.D(J.Get(g, "parts"))) if (shown.Contains(kv.Key)) names.Add(kv.Key);
            names.Sort(System.StringComparer.Ordinal);
            string key = gender + "|" + string.Join(",", names.ToArray());
            if (maps.TryGetValue(key, out var m)) return m;
            m = new Dictionary<long, float>();
            foreach (string name in names)
            {
                var flat = J.L(J.Get(J.Get(g, "parts"), name));
                for (int i = 0; i + 2 < flat.Count; i += 3)
                {
                    long c = Cell(J.I(flat[i]), J.I(flat[i + 1]));
                    float y = J.F(flat[i + 2]);
                    if (!m.TryGetValue(c, out float old) || y > old) m[c] = y;
                }
            }
            maps[key] = m;
            return m;
        }

        static float TopAt(Dictionary<long, float> top, float cell, float x, float z)
        {
            int cx = Mathf.FloorToInt(x / cell), cz = Mathf.FloorToInt(z / cell);
            float best = float.NegativeInfinity;
            for (int dx = -1; dx <= 1; dx++)
                for (int dz = -1; dz <= 1; dz++)
                    if (top.TryGetValue(Cell(cx + dx, cz + dz), out float y) && y > best) best = y;
            return best;
        }

        /// <summary>The front surface of the shown parts together: cell (x, y) -> the furthest point forward in it.</summary>
        static Dictionary<long, float> Front(string gender, HashSet<string> shown, out float cell)
        {
            object g = J.Get(Body, gender);
            cell = J.F(g, "front_cell", 0.01f);
            var names = new List<string>();
            foreach (var kv in J.D(J.Get(g, "fronts"))) if (shown.Contains(kv.Key)) names.Add(kv.Key);
            names.Sort(System.StringComparer.Ordinal);
            string key = gender + "|front|" + string.Join(",", names.ToArray());
            if (maps.TryGetValue(key, out var m)) return m;
            m = new Dictionary<long, float>();
            foreach (string name in names)
            {
                var flat = J.L(J.Get(J.Get(g, "fronts"), name));
                for (int i = 0; i + 2 < flat.Count; i += 3)
                {
                    long c = Cell(J.I(flat[i]), J.I(flat[i + 1]));
                    float z = J.F(flat[i + 2]) * 0.001f;
                    if (!m.TryGetValue(c, out float old) || z > old) m[c] = z;
                }
            }
            maps[key] = m;
            return m;
        }

        /// <summary>The front of the body at (x, y), between the cells' middles; -infinity where nothing is in front.</summary>
        static float FrontAt(Dictionary<long, float> front, float cell, float x, float y)
        {
            float fx = x / cell - 0.5f, fy = y / cell - 0.5f;
            int cx = Mathf.FloorToInt(fx), cy = Mathf.FloorToInt(fy);
            float tx = fx - cx, ty = fy - cy, sum = 0f, weight = 0f, best = float.NegativeInfinity;
            for (int dx = 0; dx <= 1; dx++)
                for (int dy = 0; dy <= 1; dy++)
                {
                    if (!front.TryGetValue(Cell(cx + dx, cy + dy), out float z)) continue;
                    float wgt = (dx == 0 ? 1f - tx : tx) * (dy == 0 ? 1f - ty : ty);
                    sum += z * wgt;
                    weight += wgt;
                    if (z > best) best = z;
                }
            if (weight < 0.0001f) return best;
            // a step (the edge of a collar) is taken whole, a slope in between
            float mean = sum / weight;
            return best - mean > 0.012f ? best : mean;
        }

        // ------------------------------------------------------------ wearing

        /// <summary>Show what is worn. `shown` are the body's visible parts; `gloved` hides the rings, `hooded` the earrings.</summary>
        public void Apply(Wardrobe w, HashSet<string> shown, bool gloved, bool hooded)
        {
            string earA = Worn("earring"), earB = Worn("earring2"), ear = earA + "/" + earB, neck = Worn("necklace"), r1 = Worn("ring"), r2 = Worn("ring2");
            var chest = new List<string>();
            if (neck != "")
            {
                foreach (var kv in J.D(J.Get(J.Get(Body, Looks.GenderName), "parts"))) if (shown.Contains(kv.Key)) chest.Add(kv.Key);
                chest.Sort(System.StringComparer.Ordinal);
            }
            string now = Looks.Gender + "|" + (hooded ? "" : ear + "+" + Items.PlusOf("earring") + "/" + Items.PlusOf("earring2")) + "|" + neck + "+" + Items.PlusOf("necklace") + "|" + string.Join(",", chest.ToArray())
                + "|" + (gloved ? "" : r1 + "+" + Items.PlusOf("ring") + "/" + r2 + "+" + Items.PlusOf("ring2"));
            if (now == sig) return;
            sig = now;
            foreach (var go in made) if (go != null) Object.Destroy(go);
            made.Clear();
            var info = new List<string>();
            Fit fit = fits[Mathf.Clamp(Looks.Gender, 0, 1)];

            // one earring worn hangs at both ears; two, one at each (the first accessory at the right ear)
            Design d = null;
            if ((earA != "" || earB != "") && !hooded)
            {
                for (int side = -1; side <= 1; side += 2)
                {
                    string slot = side < 0 ? (earA != "" ? "earring" : "earring2") : (earB != "" ? "earring2" : "earring");
                    Design de = Of(Worn(slot));
                    if (de == null) continue;
                    int at = side;
                    var anchor = new Vector3(fit.Ear.x * side, fit.Ear.y, fit.Ear.z);
                    Add(w, "Head", "Earring " + (side < 0 ? "R" : "L"), anchor, de, Items.PlusOf(slot), (metal, stone) => Earring(metal, stone, de.Form, at));
                    if (d == null || de != d) info.Add("earrings " + de.Name);
                    d = de;
                }
            }
            d = Of(neck);
            if (d != null)
            {
                var top = Top(Looks.GenderName, shown, out float cell);
                var front = Front(Looks.GenderName, shown, out float frontCell);
                AddNecklace(w, fit.Neck, d, Items.PlusOf("necklace"), (metal, stone) => Necklace(metal, stone, d.Form, fit, top, cell, front, frontCell));
                info.Add("necklace " + d.Name);
            }
            int rings = 0;
            if (!gloved)
            {
                foreach (var hand in new[] { new KeyValuePair<string, string>("ring", "ring_01_l"), new KeyValuePair<string, string>("ring2", "ring_01_r") })
                {
                    string key = hand.Key == "ring" ? r1 : r2;
                    d = Of(key);
                    if (d == null) continue;
                    Design dd = d;
                    if (AddRing(w, hand.Value, dd, Items.PlusOf(hand.Key))) rings++;
                }
            }
            if (rings > 0) info.Add("rings " + rings);
            Info = info.Count > 0 ? string.Join(", ", info.ToArray()) : "none";
        }

        static string Worn(string slot) => Items.Worn.TryGetValue(slot, out string k) ? k : "";

        delegate void Maker(MeshKit metal, MeshKit stone);

        /// <summary>A piece built round `anchor` (body space) and hung on `bone`.</summary>
        void Add(Wardrobe w, string bone, string name, Vector3 anchor, Design d, int plus, Maker make)
        {
            Transform b = w.Bone(bone);
            if (b == null) return;
            var metal = new MeshKit();
            var stone = new MeshKit();
            make(metal, stone);
            var go = new GameObject(name);
            go.transform.SetParent(b, false);
            // the body's space at rest, seen from the bone (Unity mirrors x)
            Matrix4x4 rest = w.Rest(bone);
            go.transform.localPosition = rest.MultiplyPoint3x4(new Vector3(-anchor.x, anchor.y, anchor.z));
            go.transform.localRotation = rest.rotation;
            go.transform.localScale = rest.lossyScale;
            Part(go, "Metal", metal, CharMat.Make(d.Form == "cord" ? "cord" : "jewel", d.MetalColour));
            if (d.Stone != "") Part(go, "Stone", stone, CharMat.Make("stone", d.StoneColour));
            Finish(go, plus);
        }

        // ------------------------------------------------------------ the skin under the necklace

        class Skin
        {
            public string[] Bones;
            public Vector3[] At;             // the body's own space
            public int[] Bone;               // four per point
            public float[] Weight;
        }
        static readonly Skin[] skins = new Skin[2];

        static Skin SkinOf(int gender)
        {
            gender = Mathf.Clamp(gender, 0, 1);
            if (skins[gender] != null) return skins[gender];
            object g = J.Get(Body, Looks.Genders[gender]);
            var s = new Skin();
            var names = J.L(J.Get(g, "bones"));
            s.Bones = new string[names.Count];
            for (int i = 0; i < names.Count; i++) s.Bones[i] = J.S(names[i]);
            var flat = J.L(J.Get(g, "skin"));
            int n = flat.Count / 11;
            s.At = new Vector3[n];
            s.Bone = new int[n * 4];
            s.Weight = new float[n * 4];
            for (int i = 0; i < n; i++)
            {
                int o = i * 11;
                s.At[i] = new Vector3(J.F(flat[o]), J.F(flat[o + 1]), J.F(flat[o + 2])) * 0.001f;
                for (int k = 0; k < 4; k++)
                {
                    s.Bone[i * 4 + k] = J.I(flat[o + 3 + k * 2]);
                    s.Weight[i * 4 + k] = J.F(flat[o + 4 + k * 2]) / 255f;
                }
            }
            return skins[gender] = s;
        }

        /// <summary>The bones that move the skin nearest to `at` (the body's own space): the three nearest points of the skin, the nearer the heavier.</summary>
        static BoneWeight WeightAt(Skin s, Vector3 at, int fallback)
        {
            int a = -1, b = -1, c = -1;
            float da = float.MaxValue, db = float.MaxValue, dc = float.MaxValue;
            for (int i = 0; i < s.At.Length; i++)
            {
                float d = (s.At[i] - at).sqrMagnitude;
                if (d < da) { c = b; dc = db; b = a; db = da; a = i; da = d; }
                else if (d < db) { c = b; dc = db; b = i; db = d; }
                else if (d < dc) { c = i; dc = d; }
            }
            var sum = new Dictionary<int, float>();
            foreach (var near in new[] { new KeyValuePair<int, float>(a, da), new KeyValuePair<int, float>(b, db), new KeyValuePair<int, float>(c, dc) })
            {
                if (near.Key < 0) continue;
                float share = 1f / (near.Value + 0.00002f);
                for (int k = 0; k < 4; k++)
                {
                    float wgt = s.Weight[near.Key * 4 + k];
                    if (wgt <= 0f) continue;
                    int bone = s.Bone[near.Key * 4 + k];
                    sum[bone] = (sum.TryGetValue(bone, out float old) ? old : 0f) + wgt * share;
                }
            }
            var list = new List<KeyValuePair<int, float>>(sum);
            list.Sort((x, y) => y.Value.CompareTo(x.Value));
            var bw = new BoneWeight { boneIndex0 = fallback, weight0 = 1f };
            if (list.Count == 0) return bw;
            float total = 0f;
            for (int i = 0; i < list.Count && i < 4; i++) total += list[i].Value;
            bw.boneIndex0 = list[0].Key;
            bw.weight0 = list[0].Value / total;
            if (list.Count > 1) { bw.boneIndex1 = list[1].Key; bw.weight1 = list[1].Value / total; }
            if (list.Count > 2) { bw.boneIndex2 = list[2].Key; bw.weight2 = list[2].Value / total; }
            if (list.Count > 3) { bw.boneIndex3 = list[3].Key; bw.weight3 = list[3].Value / total; }
            return bw;
        }

        int rigidFrom;                       // the chain's vertices come before this one, the pendant's after
        int stoneRigidFrom;                  // the same for the stones (a strand of pearls lies along the chain)
        public int NecklaceBones { get; private set; }

        /// <summary>
        /// The necklace, made round `anchor` and bound to the skin under it: each
        /// point of the chain to the skin nearest to it, the pendant as one piece
        /// to the skin behind it.
        /// </summary>
        void AddNecklace(Wardrobe w, Vector3 anchor, Design d, int plus, Maker make)
        {
            Skin skin = SkinOf(Looks.Gender);
            if (skin.At.Length == 0 || w.Bone("spine_03") == null)
            {
                Add(w, "spine_03", "Necklace", anchor, d, plus, make);
                return;
            }
            var metal = new MeshKit();
            var stone = new MeshKit();
            rigidFrom = 0;
            stoneRigidFrom = 0;
            make(metal, stone);
            var bones = new Transform[skin.Bones.Length];
            var bind = new Matrix4x4[skin.Bones.Length];
            int chest = System.Array.IndexOf(skin.Bones, "spine_03");
            for (int i = 0; i < bones.Length; i++)
            {
                bones[i] = w.Bone(skin.Bones[i]) ?? w.Bone("spine_03");
                bind[i] = w.Bone(skin.Bones[i]) != null ? w.Rest(skin.Bones[i]) : w.Rest("spine_03");
            }
            var go = new GameObject("Necklace");
            go.transform.SetParent(w.transform, false);
            Vector3 centre = new Vector3(-anchor.x, anchor.y, anchor.z);       // Unity mirrors x
            BoneWeight pendant = WeightAt(skin, PendantAt, chest);
            var cache = new Dictionary<long, BoneWeight>();
            var used = new HashSet<int>();
            Material glow = plus > 0 ? Wardrobe.GlowMaterialOf(plus) : null;
            foreach (var part in new[] { new KeyValuePair<MeshKit, Material>(metal, CharMat.Make(d.Form == "cord" ? "cord" : "jewel", d.MetalColour)),
                                         new KeyValuePair<MeshKit, Material>(stone, d.Stone != "" ? CharMat.Make("stone", d.StoneColour) : null) })
            {
                if (part.Key.Empty || part.Value == null) continue;
                bool isMetal = part.Key == metal;
                Mesh mesh = part.Key.Build("Necklace " + (isMetal ? "Metal" : "Stone"));
                var v = mesh.vertices;
                var bw = new BoneWeight[v.Length];
                for (int i = 0; i < v.Length; i++)
                {
                    v[i] += centre;
                    if (i >= (isMetal ? rigidFrom : stoneRigidFrom)) bw[i] = pendant;
                    else
                    {
                        var own = new Vector3(-v[i].x, v[i].y, v[i].z);
                        long cell = ((long)(Mathf.RoundToInt(own.x * 250f) + 512) << 40) | ((long)(Mathf.RoundToInt(own.y * 250f) + 512) << 20) | (uint)(Mathf.RoundToInt(own.z * 250f) + 512);
                        if (!cache.TryGetValue(cell, out bw[i])) cache[cell] = bw[i] = WeightAt(skin, own, chest);
                    }
                    used.Add(bw[i].boneIndex0);
                    if (bw[i].weight1 > 0f) used.Add(bw[i].boneIndex1);
                    if (bw[i].weight2 > 0f) used.Add(bw[i].boneIndex2);
                    if (bw[i].weight3 > 0f) used.Add(bw[i].boneIndex3);
                }
                mesh.vertices = v;
                mesh.boneWeights = bw;
                mesh.bindposes = bind;
                mesh.RecalculateBounds();
                Skinned(go, isMetal ? "Metal" : "Stone", mesh, bones, part.Value);
                if (glow != null) Skinned(go, "Glow", mesh, bones, glow);
            }
            NecklaceBones = used.Count;
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = Wardrobe.Layer;
            if (plus >= 9)
            {
                // the light and the sparks of a high enhancement ride on the chest
                var holder = new GameObject("NecklaceLight");
                holder.transform.SetParent(w.Bone("spine_03"), false);
                Matrix4x4 rest = w.Rest("spine_03");
                holder.transform.localPosition = rest.MultiplyPoint3x4(new Vector3(-PendantAt.x, PendantAt.y, PendantAt.z));
                holder.transform.localRotation = rest.rotation;
                holder.layer = Wardrobe.Layer;
                Wardrobe.GlowExtras(holder, plus, new Bounds(Vector3.zero, new Vector3(0.05f, 0.05f, 0.02f)));
                made.Add(holder);
            }
            made.Add(go);
        }

        static void Skinned(GameObject parent, string name, Mesh mesh, Transform[] bones, Material mat)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent.transform, false);
            var r = go.AddComponent<SkinnedMeshRenderer>();
            r.sharedMesh = mesh;
            r.bones = bones;
            r.sharedMaterial = mat;
            r.updateWhenOffscreen = true;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            if (name == "Glow") r.receiveShadows = false;
        }

        void Finish(GameObject go, int plus)
        {
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = Wardrobe.Layer;
            if (plus > 0) Wardrobe.Glow(go, plus);
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = Wardrobe.Layer;
            made.Add(go);
        }

        static void Part(GameObject parent, string name, MeshKit kit, Material mat)
        {
            if (kit.Empty || mat == null) return;
            var go = new GameObject(name);
            go.transform.SetParent(parent.transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = kit.Build(parent.name + " " + name);
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        // ------------------------------------------------------------ the pieces (body space about their anchor; x mirrored at the end)

        static Vector3 M(float x, float y, float z) => new Vector3(-x, y, z);

        /// <summary>An earring hanging from the lobe; `side` is +1 on the body's left.</summary>
        static void Earring(MeshKit metal, MeshKit stone, string form, int side)
        {
            // turned a little forward, so it reads from the front and from the side
            Vector3 face = M(side * 0.82f, 0f, 0.57f).normalized;
            Vector3 down = Vector3.down;
            if (form == "hoop")
            {
                metal.Torus(down * 0.017f, face, 0.015f, 0.0019f);
                stone.Ellipsoid(down * 0.033f, down, 0.0042f, 0.0052f);
                metal.Torus(down * 0.0285f, down, 0.003f, 0.001f, 10, 5);
            }
            else if (form == "lotus")
            {
                metal.Sphere(Vector3.zero, 0.0038f);
                metal.Tube(new[] { Vector3.zero, down * 0.016f }, 0.0009f, false, 5);
                Vector3 bud = down * 0.016f;
                stone.Drop(bud, down, 0.022f, 0.0062f);
                for (int i = 0; i < 5; i++)
                {
                    float a = i * Mathf.PI * 2f / 5f;
                    Vector3 o = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
                    metal.Leaf(bud + o * 0.002f, (down + o * 0.55f).normalized, o, 0.015f, 0.008f);
                }
            }
            else if (form == "pearl")
            {
                // a wave of silver that curls down to a sea pearl, a small pearl above it
                Vector3 sideways = Vector3.Cross(face, down).normalized;
                metal.Sphere(Vector3.zero, 0.0032f);
                var wave = new List<Vector3>();
                for (int i = 0; i <= 10; i++)
                {
                    float t = i / 10f;
                    wave.Add(down * (0.003f + t * 0.021f) + sideways * (Mathf.Sin(t * Mathf.PI * 2f) * 0.0042f) + face * (Mathf.Sin(t * Mathf.PI) * 0.0015f));
                }
                metal.Tube(wave, 0.0011f, false, 6);
                stone.Sphere(down * 0.0105f + face * 0.0022f, 0.0031f);
                metal.Torus(down * 0.0255f, down, 0.0034f, 0.0011f, 12, 5);
                stone.Sphere(down * 0.0325f, 0.0068f, 14, 9);
                metal.Leaf(down * 0.026f, (down + sideways * 0.9f).normalized, face, 0.011f, 0.005f);
                metal.Leaf(down * 0.026f, (down - sideways * 0.9f).normalized, face, 0.011f, 0.005f);
            }
            else if (form == "porphyry")
            {
                // a gold stud, then an oval of porphyry in a beaded frame between two laurel leaves
                Vector3 sideways = Vector3.Cross(face, down).normalized;
                stone.Gem(Vector3.zero, face, 0.0036f, 0.0044f);
                metal.Torus(Vector3.zero, face, 0.0044f, 0.0012f, 12, 5);
                metal.Tube(new[] { down * 0.0045f, down * 0.011f }, 0.001f, false, 5);
                Vector3 c = down * 0.0215f;
                metal.Disc(c - face * 0.0012f, face, 0.0096f, 0.0018f, 20);
                stone.Ellipsoid(c + face * 0.0004f, face, 0.0072f, 0.0034f, 14, 6);
                metal.Torus(c, face, 0.0086f, 0.0013f, 20, 6);
                for (int i = 0; i < 10; i++)
                {
                    float a = i * Mathf.PI * 2f / 10f;
                    metal.Sphere(c + (sideways * Mathf.Cos(a) + down * Mathf.Sin(a)) * 0.0098f, 0.0011f, 6, 4);
                }
                for (int sd = -1; sd <= 1; sd += 2)
                    for (int i = 0; i < 3; i++)
                    {
                        float a = (200f + i * 34f) * Mathf.Deg2Rad;
                        Vector3 o = sideways * (sd * -Mathf.Cos(a)) + down * Mathf.Sin(a) * -1f;
                        metal.Leaf(c + o * 0.0105f, (o * 0.45f + Vector3.up * 0.9f + sideways * (sd * 0.35f)).normalized, face, 0.0085f, 0.0042f);
                    }
                stone.Drop(c + down * 0.011f, down, 0.009f, 0.0028f);
            }
            else if (form == "halo")
            {
                // a citrine in a standing halo, rays all round it
                Vector3 sideways = Vector3.Cross(face, down).normalized;
                metal.Sphere(Vector3.zero, 0.003f);
                metal.Tube(new[] { Vector3.zero, down * 0.009f }, 0.0009f, false, 5);
                Vector3 c = down * 0.0225f;
                stone.Gem(c, face, 0.0056f, 0.0062f, 8);
                metal.Torus(c, face, 0.0068f, 0.0012f, 16, 5);
                metal.Torus(c, face, 0.0112f, 0.001f, 22, 5);
                for (int i = 0; i < 12; i++)
                {
                    float a = i * Mathf.PI * 2f / 12f;
                    Vector3 o = sideways * Mathf.Cos(a) + down * Mathf.Sin(a);
                    metal.Leaf(c + o * 0.0072f, o, face, i % 2 == 0 ? 0.0105f : 0.0068f, i % 2 == 0 ? 0.0034f : 0.0026f);
                }
            }
            else
            {
                stone.Gem(Vector3.zero, face, 0.0048f, 0.006f);
                metal.Torus(Vector3.zero, face, 0.0055f, 0.0012f, 12, 5);
                metal.Tube(new[] { down * 0.005f, down * 0.014f }, 0.0009f, false, 5);
                Vector3 root = down * 0.014f;
                Vector3 sideways = Vector3.Cross(face, down).normalized;
                for (int i = -1; i <= 1; i++)
                    metal.Leaf(root, (down + sideways * (i * 0.42f)).normalized, face, i == 0 ? 0.034f : 0.027f, 0.0085f);
                stone.Drop(root + down * 0.03f, down, 0.014f, 0.0045f);
            }
        }

        /// <summary>The chain round the neck and the pendant on the chest, about the neck's centre.</summary>
        void Necklace(MeshKit metal, MeshKit stone, string form, Fit fit, Dictionary<long, float> top, float cell, Dictionary<long, float> chest, float chestCell)
        {
            const int N = 72;
            float wire = form == "hoop" ? 0.0024f : form == "lotus" ? 0.0015f : form == "pearl" ? 0.0011f : form == "porphyry" ? 0.0021f : 0.0016f;
            float bead = form == "phoenix" ? 0.0044f : form == "lotus" ? 0.0026f : form == "pearl" ? 0.0036f : form == "porphyry" ? 0.0032f : form == "halo" ? 0.003f : 0f;
            float off = Clear + Mathf.Max(wire, bead);
            Vector3 c = fit.Neck;
            var p = new Vector3[N];
            var push = new float[N];
            var need = new float[N];
            var lift = new float[N];
            var frontness = new float[N];
            float sz = fit.Loop.y / 0.06f;
            // the sides and the back lie on the shoulders
            for (int i = 0; i < N; i++)
            {
                float th = (i / (float)N) * Mathf.PI * 2f - Mathf.PI;      // 0 at the front, ±pi at the nape
                float f = (1f + Mathf.Cos(th)) * 0.5f;
                p[i] = new Vector3(Mathf.Sin(th) * fit.Loop.x, c.y - fit.Drop * Mathf.Pow(f, 1.6f), c.z + fit.Loop.y * Mathf.Cos(th) + 0.05f * sz * f * f);
                frontness[i] = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.3f, 0.7f, f));
                if (frontness[i] < 1f && top.Count > 0)
                {
                    float t = TopAt(top, cell, p[i].x, p[i].z);
                    // the maps are of the arms held out; with the arms down the shoulders stand a little lower
                    float sink = 0.014f * Mathf.InverseLerp(0.04f, 0.09f, Mathf.Abs(p[i].x));
                    if (!float.IsNegativeInfinity(t)) lift[i] = Mathf.Max(0f, t + off - sink - p[i].y) * (1f - frontness[i]);
                }
            }
            Smooth(lift, 3, true);
            // the front lies on the chest, at the height it has come to
            for (int i = 0; i < N; i++)
            {
                p[i].y += lift[i];
                need[i] = float.NegativeInfinity;
                if (frontness[i] <= 0f || chest.Count == 0) continue;
                float front = FrontAt(chest, chestCell, p[i].x, p[i].y);
                if (float.IsNegativeInfinity(front)) continue;
                push[i] = (front + off - p[i].z) * frontness[i];
                if (frontness[i] >= 1f) need[i] = push[i];
            }
            // smooth, but never back into the chest
            for (int pass = 0; pass < 2; pass++)
            {
                Smooth(push, 2, false);
                for (int i = 0; i < N; i++) if (push[i] < need[i]) push[i] = need[i];
            }
            float gap = float.PositiveInfinity;
            for (int i = 0; i < N; i++)
            {
                p[i].z += push[i];
                if (float.IsNegativeInfinity(need[i])) continue;
                float front = FrontAt(chest, chestCell, p[i].x, p[i].y);
                if (!float.IsNegativeInfinity(front)) gap = Mathf.Min(gap, p[i].z - Mathf.Max(wire, bead) - front);
            }
            NecklaceGap = float.IsPositiveInfinity(gap) ? 0f : gap;

            var path = new List<Vector3>(N);
            for (int i = 0; i < N; i++) path.Add(M(p[i].x - c.x, p[i].y - c.y, p[i].z - c.z));
            metal.Tube(path, wire, true, 6);
            if (bead > 0f)
            {
                int step = form == "phoenix" || form == "pearl" ? 2 : form == "porphyry" ? 4 : 3;
                for (int i = 0; i < N; i += step)
                {
                    Vector3 along = (path[(i + 1) % N] - path[(i - 1 + N) % N]).normalized;
                    // a strand of pearls: the beads are the stone's, and follow the skin like the chain
                    if (form == "pearl") stone.Sphere(path[i], bead, 8, 6);
                    else metal.Ellipsoid(path[i], along, bead, bead * 1.25f, 8, 5);
                }
            }

            // the pendant, below the chain's lowest point, flat on the chest
            rigidFrom = metal.Vertices;
            stoneRigidFrom = stone.Vertices;
            int f0 = N / 2;
            Vector3 hang = p[f0];
            float drop = form == "hoop" ? 0.02f : form == "lotus" ? 0.022f : form == "porphyry" || form == "halo" ? 0.03f : 0.026f;
            float py = hang.y - drop;
            float pz = hang.z;
            if (chest.Count > 0)
            {
                float front = Mathf.Max(FrontAt(chest, chestCell, 0f, py), FrontAt(chest, chestCell, 0f, py - 0.012f));
                if (!float.IsNegativeInfinity(front)) pz = Mathf.Max(pz, front + Clear + 0.004f);
            }
            Vector3 at = M(0f, py - c.y, pz - c.z);
            PendantAt = new Vector3(0f, py, pz);
            Vector3 fwd = Vector3.forward, down = Vector3.down;
            metal.Tube(new[] { path[f0], at + Vector3.up * (drop * 0.45f) }, 0.001f, false, 5);
            if (form == "hoop")
            {
                // a pierced coin with a bead in its eye
                metal.Disc(at, fwd, 0.015f, 0.0028f);
                metal.Torus(at, fwd, 0.0155f, 0.0016f, 20, 6);
                stone.Ellipsoid(at + fwd * 0.0015f, fwd, 0.0052f, 0.0034f);
            }
            else if (form == "lotus")
            {
                // an open flower: five petals round a cut stone
                for (int i = 0; i < 5; i++)
                {
                    float a = Mathf.PI * 0.5f + i * Mathf.PI * 2f / 5f;
                    Vector3 o = new Vector3(Mathf.Cos(a), Mathf.Sin(a), 0f);
                    metal.Leaf(at + o * 0.003f, (o + fwd * 0.25f).normalized, fwd, 0.017f, 0.011f);
                }
                stone.Gem(at + fwd * 0.003f, fwd, 0.0065f, 0.007f, 8);
            }
            else if (form == "pearl")
            {
                // a great pearl in a ring of silver, wave crests curling off to the sides, a pearl drop below
                metal.Torus(at, fwd, 0.0108f, 0.0015f, 22, 6);
                stone.Sphere(at + fwd * 0.0022f, 0.0082f, 16, 10);
                for (int side = -1; side <= 1; side += 2)
                {
                    var crest = new List<Vector3>();
                    for (int i = 0; i <= 8; i++)
                    {
                        float t = i / 8f, a = (-25f + t * 170f) * Mathf.Deg2Rad, r = 0.0125f + t * 0.0075f;
                        crest.Add(at + new Vector3(side * Mathf.Cos(a) * r, Mathf.Sin(a) * r * 0.7f - t * 0.004f, 0.0015f));
                    }
                    metal.Tube(crest, 0.0013f, false, 6);
                    stone.Sphere(crest[8] + fwd * 0.001f, 0.0026f, 8, 6);
                }
                stone.Drop(at + down * 0.0115f, down, 0.014f, 0.0044f);
            }
            else if (form == "porphyry")
            {
                // an oval medallion of porphyry in a beaded frame, a laurel wreath round it
                metal.Disc(at, fwd, 0.0165f, 0.0024f, 24);
                stone.Ellipsoid(at + fwd * 0.0016f, fwd, 0.0122f, 0.0042f, 18, 7);
                metal.Torus(at + fwd * 0.0012f, fwd, 0.0142f, 0.0017f, 24, 6);
                for (int i = 0; i < 18; i++)
                {
                    float a = i * Mathf.PI * 2f / 18f;
                    metal.Sphere(at + new Vector3(Mathf.Cos(a), Mathf.Sin(a), 0f) * 0.0166f + fwd * 0.0012f, 0.0014f, 6, 4);
                }
                for (int side = -1; side <= 1; side += 2)
                    for (int i = 0; i < 5; i++)
                    {
                        float a = (-78f + i * 34f) * Mathf.Deg2Rad;
                        Vector3 o = new Vector3(side * Mathf.Cos(a), Mathf.Sin(a), 0f);
                        Vector3 tangent = new Vector3(-side * Mathf.Sin(a), Mathf.Cos(a), 0f);
                        metal.Leaf(at + o * 0.0185f + fwd * 0.001f, (tangent + o * 0.55f).normalized, fwd, 0.0115f, 0.0056f);
                    }
                stone.Gem(at + down * 0.0235f + fwd * 0.0012f, fwd, 0.0034f, 0.004f);
                metal.Torus(at + down * 0.0235f + fwd * 0.001f, fwd, 0.0042f, 0.001f, 12, 5);
            }
            else if (form == "halo")
            {
                // a citrine sun: the cut stone, a halo standing off it, long and short rays all round
                stone.Gem(at + fwd * 0.003f, fwd, 0.0088f, 0.009f, 8);
                metal.Torus(at + fwd * 0.002f, fwd, 0.0102f, 0.0016f, 18, 6);
                metal.Torus(at + fwd * 0.001f, fwd, 0.0162f, 0.0012f, 28, 5);
                for (int i = 0; i < 16; i++)
                {
                    float a = i * Mathf.PI * 2f / 16f + Mathf.PI / 16f;
                    Vector3 o = new Vector3(Mathf.Cos(a), Mathf.Sin(a), 0f);
                    metal.Leaf(at + o * 0.0108f + fwd * 0.001f, (o + fwd * 0.12f).normalized, fwd, i % 2 == 0 ? 0.0135f : 0.0085f, i % 2 == 0 ? 0.0042f : 0.003f);
                }
                stone.Drop(at + down * 0.0235f, down, 0.011f, 0.0036f);
            }
            else
            {
                // spread wings of three feathers each, a stone between them and a drop below
                for (int side = -1; side <= 1; side += 2)
                    for (int i = 0; i < 3; i++)
                    {
                        float a = (18f + i * 26f) * Mathf.Deg2Rad;
                        Vector3 dir = new Vector3(side * Mathf.Cos(a), Mathf.Sin(a) * 0.9f - 0.15f, 0.12f).normalized;
                        metal.Leaf(at + new Vector3(side * 0.005f, 0f, 0f), dir, fwd, 0.034f - i * 0.006f, 0.011f);
                    }
                metal.Leaf(at + Vector3.up * 0.004f, Vector3.up, fwd, 0.014f, 0.008f);
                stone.Gem(at + fwd * 0.004f, fwd, 0.0085f, 0.009f, 8);
                metal.Torus(at + fwd * 0.002f, fwd, 0.0095f, 0.0015f, 16, 5);
                stone.Drop(at + down * 0.01f, down, 0.018f, 0.005f);
            }
        }

        /// <summary>Soften a ring of corrections; `keep` never lets a value fall under what it was.</summary>
        static void Smooth(float[] a, int passes, bool keep)
        {
            int n = a.Length;
            var was = (float[])a.Clone();
            for (int pass = 0; pass < passes; pass++)
            {
                var b = new float[n];
                for (int i = 0; i < n; i++) b[i] = (a[(i - 1 + n) % n] + a[i] * 2f + a[(i + 1) % n]) * 0.25f;
                for (int i = 0; i < n; i++) a[i] = keep ? Mathf.Max(b[i], was[i]) : b[i];
            }
        }

        /// <summary>A ring at the root of a ring finger: the band round the bone, its stone on the back of the hand.</summary>
        bool AddRing(Wardrobe w, string bone, Design d, int plus)
        {
            Transform b = w.Bone(bone);
            if (b == null || b.childCount == 0) return false;
            Vector3 along = b.GetChild(0).localPosition;                       // to the next joint
            float len = along.magnitude;
            if (len < 0.005f) return false;
            along /= len;
            Vector3 up = (w.Rest(bone).MultiplyVector(Vector3.up)).normalized;  // the back of the hand, with the arms held out
            up = (up - along * Vector3.Dot(up, along)).normalized;
            var metal = new MeshKit();
            var stone = new MeshKit();
            var stone2 = new MeshKit();
            // the finger's own middle and thickness where the ring sits (baked from the model)
            object finger = J.Get(J.Get(J.Get(Body, Looks.GenderName), "fingers"), bone);
            float wire = d.Form == "band" ? 0.0026f : 0.0021f;
            float R = finger != null ? J.F(finger, "r", 0.0112f) + wire * 0.35f : 0.0112f;
            Vector3 middle = Vector3.zero;
            if (finger != null)
            {
                var c = J.L(J.Get(finger, "c"));
                if (c.Count == 3) middle = w.Rest(bone).MultiplyVector(new Vector3(-J.F(c[0]), J.F(c[1]), J.F(c[2])));
                middle -= along * Vector3.Dot(middle, along);
            }
            RingRadius = R;
            Vector3 seat = up * (R + wire * 0.6f);
            Vector3 side = Vector3.Cross(up, along).normalized;
            if (d.Form == "pearl")
            {
                // two thin bands leaning apart like crossing waves, a pearl in a ribbed shell, an aquamarine each side
                foreach (int s in new[] { -1, 1 }) metal.Torus(Vector3.zero, (along + side * (0.2f * s)).normalized, R, wire * 0.6f, 22, 6);
                metal.Disc(seat, up, 0.0062f, 0.0014f, 14);
                for (int i = 0; i < 7; i++)
                {
                    float a = (i - 3) * 0.36f;
                    metal.Leaf(seat + along * 0.005f, (-along * Mathf.Cos(a) + side * Mathf.Sin(a) + up * 0.12f).normalized, up, 0.0108f, 0.0016f);
                }
                stone.Ellipsoid(seat + up * 0.0056f, up, 0.0052f, 0.0052f, 14, 9);
                // five wave crests curl up round the pearl; a rim of small pearls and aquamarines round the shell
                for (int i = 0; i < 5; i++)
                {
                    float a = i * Mathf.PI * 2f / 5f + 0.31f;
                    Vector3 o = along * Mathf.Cos(a) + side * Mathf.Sin(a), t = Vector3.Cross(up, o);
                    metal.Tube(new[] { seat + o * 0.0058f, seat + o * 0.0066f + up * 0.0036f, seat + o * 0.0052f + up * 0.0072f, seat + o * 0.0036f + t * 0.0012f + up * 0.0086f }, 0.0007f, false, 5);
                }
                for (int i = 0; i < 14; i++)
                {
                    float a = i * Mathf.PI / 7f;
                    (i % 2 == 0 ? stone2 : stone).Sphere(seat + up * 0.0004f + (along * Mathf.Cos(a) + side * Mathf.Sin(a)) * 0.0068f, 0.00085f, 6, 4);
                }
                foreach (int s in new[] { -1, 1 })
                    stone2.Gem(up * (R * 0.72f) + side * (s * (R * 0.78f)), (up * 0.7f + side * s).normalized, 0.0025f, 0.0028f, 8);
            }
            else if (d.Form == "porphyry")
            {
                // a broad signet: an oval of purple stone in a beaded bezel, a gold rosette on it, a ruby each side
                metal.Torus(Vector3.zero, along, R, wire, 22, 7);
                foreach (int s in new[] { -1, 1 }) metal.Torus(along * (0.0022f * s), along, R + 0.0003f, wire * 0.45f, 22, 5);
                metal.Disc(seat, up, 0.0077f, 0.003f, 18);
                stone.Ellipsoid(seat + up * 0.0022f, up, 0.0064f, 0.0018f, 16, 5);
                for (int i = 0; i < 22; i++)
                {
                    float a = i * Mathf.PI / 11f;
                    metal.Sphere(seat + up * 0.002f + (along * Mathf.Cos(a) + side * Mathf.Sin(a)) * 0.0074f, 0.0007f, 6, 4);
                }
                // a ruby at each quarter of the bezel, laurel leaves climbing each shoulder
                for (int i = 0; i < 4; i++)
                {
                    float a = i * Mathf.PI / 2f;
                    Vector3 o = along * Mathf.Cos(a) + side * Mathf.Sin(a);
                    stone2.Ellipsoid(seat + up * 0.0012f + o * 0.0083f, (up + o * 0.6f).normalized, 0.0013f, 0.001f, 8, 4);
                }
                foreach (int s in new[] { -1, 1 })
                    for (int k = 0; k < 4; k++)
                    {
                        Vector3 root = up * (R * (0.92f - k * 0.1f)) + side * (s * R * (0.42f + k * 0.11f)) + along * (k % 2 == 0 ? -0.0019f : 0.0019f);
                        metal.Leaf(root, (up * 0.55f - side * (s * 0.2f) + along * (k % 2 == 0 ? -0.5f : 0.5f)).normalized, (up + side * s).normalized, 0.0046f - k * 0.0005f, 0.0016f);
                    }
                // the seal: a star of eight leaves and a boss
                for (int i = 0; i < 8; i++)
                {
                    float a = i * Mathf.PI / 4f + Mathf.PI / 8f;
                    metal.Leaf(seat + up * 0.0038f, (along * Mathf.Cos(a) + side * Mathf.Sin(a)).normalized, up, i % 2 == 0 ? 0.0046f : 0.003f, 0.0016f);
                }
                metal.Sphere(seat + up * 0.0042f, 0.0011f, 8, 5);
                foreach (int s in new[] { -1, 1 })
                    stone2.Ellipsoid(up * (R * 0.66f) + side * (s * (R * 0.84f)), (up * 0.6f + side * s).normalized, 0.0019f, 0.0013f, 8, 5);
            }
            else if (d.Form == "halo")
            {
                // white gold: an amber sun in a halo of twelve rays
                metal.Torus(Vector3.zero, along, R, wire * 0.9f, 22, 7);
                stone2.Torus(Vector3.zero, along, R + wire * 0.75f, wire * 0.3f, 22, 5);
                stone.Gem(seat + up * 0.0022f, up, 0.0056f, 0.0066f, 12);
                stone2.Torus(seat + up * 0.0026f, up, 0.0074f, 0.0007f, 20, 5);
                metal.Torus(seat + up * 0.0024f, up, 0.0092f, 0.0004f, 22, 5);
                for (int i = 0; i < 16; i++)
                {
                    float a = i * Mathf.PI / 8f;
                    Vector3 o = along * Mathf.Cos(a) + side * Mathf.Sin(a);
                    (i % 2 == 0 ? stone2 : metal).Leaf(seat + up * 0.0026f + o * 0.0072f, o, up, i % 2 == 0 ? 0.0056f : 0.0032f, 0.0013f);
                }
                // a wing of four feathers on each shoulder, a small amber at its root
                foreach (int s in new[] { -1, 1 })
                {
                    for (int k = 0; k < 4; k++)
                        (k % 2 == 0 ? stone2 : metal).Leaf(up * (R * 0.95f) + side * (s * R * 0.4f) + along * ((k - 1.5f) * 0.0011f),
                            (side * s * (0.9f + k * 0.1f) - up * (0.45f + k * 0.12f)).normalized, (up + side * s).normalized, 0.0082f - k * 0.0012f, 0.0016f);
                    stone.Gem(up * (R * 0.6f) + side * (s * (R * 0.88f)), (up * 0.6f + side * s).normalized, 0.0016f, 0.002f, 8);
                }
            }
            else metal.Torus(Vector3.zero, along, R, wire, 20, 7);
            if (d.Form == "hoop") stone.Ellipsoid(seat, up, 0.0036f, 0.0026f);
            else if (d.Form == "lotus")
            {
                stone.Gem(seat + up * 0.001f, up, 0.0042f, 0.0048f, 8);
                for (int i = 0; i < 5; i++)
                {
                    float a = i * Mathf.PI * 2f / 5f;
                    Vector3 o = along * Mathf.Cos(a) + Vector3.Cross(up, along) * Mathf.Sin(a);
                    metal.Leaf(seat, (o + up * 0.35f).normalized, up, 0.0065f, 0.0045f);
                }
            }
            else if (d.Form == "phoenix")
            {
                stone.Gem(seat + up * 0.0012f, up, 0.005f, 0.006f, 6);
                metal.Torus(seat, up, 0.0056f, 0.0011f, 12, 5);
                foreach (int s in new[] { -1, 1 }) metal.Leaf(seat, (along * s + up * 0.25f).normalized, up, 0.009f, 0.005f);
            }
            else if (d.Form == "stone") stone.Ellipsoid(seat, up, 0.004f, 0.003f);
            else if (d.Form == "signet")
            {
                metal.Disc(seat, up, 0.0058f, 0.0024f, 12);
                stone.Gem(seat + up * 0.0016f, up, 0.0042f, 0.0042f, 4);
            }
            var go = new GameObject("Ring " + (bone.EndsWith("_l") ? "L" : "R"));
            go.transform.SetParent(b, false);
            go.transform.localPosition = along * (len * 0.42f) + middle;
            go.transform.localScale = w.Rest(bone).lossyScale;                 // the skeleton is not in metres
            Part(go, "Metal", metal, CharMat.Make("jewel", d.MetalColour));
            if (d.Stone != "") Part(go, "Stone", stone, CharMat.Make("stone", d.StoneColour));
            if (d.Stone2 != "") Part(go, "Stone2", stone2, CharMat.Make(d.Form == "halo" ? "jewel" : "stone", d.Stone2Colour));
            Finish(go, plus);
            return true;
        }
    }
}
