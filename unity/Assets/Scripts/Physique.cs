using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The preset characters: eight men and eight women, each a face of its own
    /// (a blend shape "Face1".."Face8" on the head pieces of the body model) and a
    /// fit build of its own (uniform bone scales). The data is made with the bodies
    /// in Blender (tools/pc/presets_*.json, tools/pc/body_presets.py) and copied to
    /// Resources/G/characters/presets.json. Preset -1 is the plain body, as
    /// characters made before the presets keep it.
    /// </summary>
    public static class Physique
    {
        public class Preset
        {
            public string Name = "", Face = "", Note = "";
            public string HairName = "", FacialHair = "";     // the hairstyle's part ("Hair_Topknot"), a beard worn with it ("" none)
            public string FaceTex = "", EyeTex = "";          // the head's texture with the face painted, the eyes' texture (characters/textures/)
            public int Hair, HairColour = 1, Skin = 1;        // Hair: the index of HairName in Looks.HairsOf (0 when this client lacks it)
            public bool Beard;
            public readonly Dictionary<string, float> Build = new Dictionary<string, float>();
        }

        // parameter -> the bones it scales: the same table as tools/pc/body_presets.py
        static readonly Dictionary<string, string[]> Params = new Dictionary<string, string[]>
        {
            { "head", new[] { "Head" } }, { "neck", new[] { "neck_01" } }, { "chest", new[] { "spine_03" } },
            { "waist", new[] { "spine_01" } }, { "belly", new[] { "spine_02" } }, { "hips", new[] { "pelvis" } },
            { "shoulders", new[] { "clavicle_l", "clavicle_r" } }, { "upperarm", new[] { "upperarm_l", "upperarm_r" } },
            { "forearm", new[] { "lowerarm_l", "lowerarm_r" } }, { "hand", new[] { "hand_l", "hand_r" } },
            { "thigh", new[] { "thigh_l", "thigh_r" } }, { "calf", new[] { "calf_l", "calf_r" } }, { "foot", new[] { "foot_l", "foot_r" } },
        };

        static Preset[][] all;

        static Preset[][] All
        {
            get
            {
                if (all != null) return all;
                all = new[] { new Preset[0], new Preset[0] };
                var t = Resources.Load<TextAsset>("G/characters/presets");
                if (t == null) return all;
                object root = MiniJson.Parse(t.text);
                for (int g = 0; g < 2; g++)
                {
                    var list = new List<Preset>();
                    foreach (object o in J.L(J.Get(root, g == 0 ? "male" : "female")))
                    {
                        var p = new Preset
                        {
                            Name = J.S(o, "name"), Face = J.S(o, "face"), Note = J.S(o, "note"),
                            FaceTex = J.S(o, "faceTex"), EyeTex = J.S(o, "eyeTex"), FacialHair = J.S(o, "facialHair"),
                            HairColour = J.I(o, "hairColour", 1), Skin = J.I(o, "skin", 1), Beard = J.B(o, "beard"),
                        };
                        // the hairstyle is named by its part ("Hair_Topknot"); an older file gave an index
                        object hair = J.Get(o, "hair");
                        if (hair is string hs)
                        {
                            p.HairName = hs;
                            var styles = Looks.HairsOf(g);
                            for (int i = 0; i < styles.Length; i++) if (styles[i].Hex == hs) p.Hair = i;
                        }
                        else p.Hair = J.I(o, "hair", 0);
                        foreach (var kv in J.D(J.Get(o, "build")))
                            if (Params.ContainsKey(kv.Key)) p.Build[kv.Key] = Mathf.Clamp(J.F(kv.Value), 0.85f, 1.15f);
                        list.Add(p);
                    }
                    all[g] = list.ToArray();
                }
                return all;
            }
        }

        public static int Count(int gender) => All[Mathf.Clamp(gender, 0, 1)].Length;

        /// <summary>The preset, or null for -1 (the plain body) and for one this client does not have.</summary>
        public static Preset Get(int gender, int index)
        {
            var list = All[Mathf.Clamp(gender, 0, 1)];
            return index >= 0 && index < list.Length ? list[index] : null;
        }

        public static string NameOf(int gender, int index) => Get(gender, index)?.Name ?? "Plain";

        /// <summary>The facial hair a preset wears with its hair ("Hair_MoustacheGoatee"), or "".</summary>
        public static string FacialHair(int gender, int index) => Get(gender, index)?.FacialHair ?? "";

        /// <summary>The head's texture with the preset's face painted (on Body_Head), or null for the plain one.</summary>
        public static Texture FaceTexture(int gender, int index)
        {
            var p = Get(gender, index);
            return p != null && p.FaceTex != "" ? G.Tex("characters/textures/" + p.FaceTex) : null;
        }

        /// <summary>The preset's eye texture (its iris colour), or null for the plain one.</summary>
        public static Texture EyeTexture(int gender, int index)
        {
            var p = Get(gender, index);
            return p != null && p.EyeTex != "" ? G.Tex("characters/textures/" + p.EyeTex) : null;
        }

        /// <summary>Give a built body the face and the build of a preset (-1: the plain body).</summary>
        public static void Apply(GameObject body, int gender, int index)
        {
            if (body == null) return;
            var p = Get(gender, index);
            foreach (var r in body.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                var mesh = r.sharedMesh;
                if (mesh == null || mesh.blendShapeCount == 0) continue;
                for (int i = 0; i < mesh.blendShapeCount; i++)
                {
                    string n = mesh.GetBlendShapeName(i);
                    if (!IsFace(n)) continue;
                    r.SetBlendShapeWeight(i, p != null && FaceOf(n) == p.Face ? 100f : 0f);
                }
            }
            var keep = body.GetComponent<PhysiqueBones>();
            if (p == null || p.Build.Count == 0)
            {
                if (keep != null) keep.Clear();
                return;
            }
            if (keep == null) keep = body.AddComponent<PhysiqueBones>();
            var own = new Dictionary<string, float>();
            foreach (var kv in p.Build)
                foreach (string b in Params[kv.Key]) own[b] = kv.Value;
            keep.Set(body.transform, own);
        }

        /// <summary>Blend shape names as glTF importers give them ("Face3", or with a prefix such as "Body_Head.Face3").</summary>
        static bool IsFace(string n) => FaceOf(n) != "";

        static string FaceOf(string n)
        {
            int i = n.LastIndexOf("Face", System.StringComparison.Ordinal);
            if (i < 0 || i + 4 >= n.Length) return "";
            for (int j = i + 4; j < n.Length; j++) if (!char.IsDigit(n[j])) return "";
            return n.Substring(i);
        }

        /// <summary>The faces a built body can show (the names of its Face blend shapes), for the test.</summary>
        public static int FacesOn(GameObject body)
        {
            var names = new HashSet<string>();
            if (body == null) return 0;
            foreach (var r in body.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                var mesh = r.sharedMesh;
                if (mesh == null) continue;
                for (int i = 0; i < mesh.blendShapeCount; i++) if (IsFace(mesh.GetBlendShapeName(i))) names.Add(FaceOf(mesh.GetBlendShapeName(i)));
            }
            return names.Count;
        }
    }

    /// <summary>
    /// Holds the bone scales of a preset build. Each bone's local scale is its
    /// own factor over its parent's, so every part has exactly its own size; they
    /// are set again after the animation each frame, in case a clip touches scale.
    /// </summary>
    public class PhysiqueBones : MonoBehaviour
    {
        readonly List<KeyValuePair<Transform, float>> set = new List<KeyValuePair<Transform, float>>();

        public int Count => set.Count;

        public void Set(Transform root, Dictionary<string, float> own)
        {
            Clear();
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
            {
                float mine = own.TryGetValue(t.name, out float f) ? f : 1f;
                float par = t.parent != null && own.TryGetValue(t.parent.name, out float pf) ? pf : 1f;
                float local = mine / par;
                if (Mathf.Abs(local - 1f) < 1e-4f) continue;
                set.Add(new KeyValuePair<Transform, float>(t, local));
            }
            LateUpdate();
        }

        public void Clear()
        {
            foreach (var kv in set) if (kv.Key != null) kv.Key.localScale = Vector3.one;
            set.Clear();
        }

        void LateUpdate()
        {
            foreach (var kv in set) if (kv.Key != null) kv.Key.localScale = new Vector3(kv.Value, kv.Value, kv.Value);
        }
    }
}
