using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Builds a person from a baked look (world.json "looks"): the body model
    /// with only the listed parts shown, every surface in its colour, and the
    /// weapons in the hands. The looks come from the Godot client's Avatar, so
    /// people wear here what they wear there.
    /// </summary>
    public static class AvatarView
    {
        static AnimationClip[] humanClips;

        public static AnimationClip[] HumanClips()
        {
            if (humanClips == null)
            {
                var all = new List<AnimationClip>();
                all.AddRange(G.Clips("animations/UAL1.glb"));
                all.AddRange(G.Clips("animations/UAL2.glb"));
                humanClips = all.ToArray();
            }
            return humanClips;
        }

        /// <summary>The body of look `id` under `parent`, with its animation player.</summary>
        public static GameObject Build(int id, Transform parent, out AnimPlayer anim)
        {
            anim = null;
            var looks = J.L(J.Get(G.World, "looks"));
            if (id < 0 || id >= looks.Count) return null;
            object look = looks[id];
            var prefab = G.Prefab("characters/body_" + J.S(look, "gender", "male") + ".gltf");
            if (prefab == null) return null;
            // The body file has one root node, its armature, which Unity makes the
            // prefab's root. The clips address bones as "Armature/root/...", so the
            // armature needs that name and a parent that plays the clips.
            var body = new GameObject("Body");
            body.transform.SetParent(parent, false);
            var armature = Object.Instantiate(prefab, body.transform, false);
            armature.name = "Armature";
            armature.transform.localPosition = Vector3.zero;
            armature.transform.localRotation = Quaternion.identity;

            var parts = J.D(J.Get(look, "parts"));
            var slots = new Dictionary<string, List<KeyValuePair<Renderer, int>>>();
            foreach (var r in body.GetComponentsInChildren<Renderer>(true))
            {
                // a mesh with several surfaces may be split over the part's object and children of it
                Transform t = r.transform;
                string part = t.parent != null && t.parent.GetComponent<Renderer>() != null ? t.parent.name : t.name;
                if (!parts.ContainsKey(part))
                {
                    r.enabled = false;
                    continue;
                }
                if (r is SkinnedMeshRenderer smr) smr.updateWhenOffscreen = false;
                if (!slots.TryGetValue(part, out var list)) slots[part] = list = new List<KeyValuePair<Renderer, int>>();
                for (int i = 0; i < r.sharedMaterials.Length; i++) list.Add(new KeyValuePair<Renderer, int>(r, i));
            }
            foreach (var kv in slots)
            {
                var surfaces = J.L(parts[kv.Key]);
                var perRenderer = new Dictionary<Renderer, Material[]>();
                for (int i = 0; i < kv.Value.Count && i < surfaces.Count; i++)
                {
                    Renderer r = kv.Value[i].Key;
                    if (!perRenderer.TryGetValue(r, out var mats)) perRenderer[r] = mats = r.sharedMaterials;
                    int slot = kv.Value[i].Value;
                    if (mats[slot] != null) mats[slot] = Tinted(mats[slot], G.Col(J.Get(surfaces[i], "c")), J.S(surfaces[i], "t"));
                }
                // a surface the look does not colour keeps its own colour, in the same shader
                for (int i = surfaces.Count; i < kv.Value.Count; i++)
                {
                    Renderer r = kv.Value[i].Key;
                    if (!perRenderer.TryGetValue(r, out var mats)) perRenderer[r] = mats = r.sharedMaterials;
                    int slot = kv.Value[i].Value;
                    if (mats[slot] != null) mats[slot] = Tinted(mats[slot], CharMat.SourceColour(mats[slot]), "");
                }
                foreach (var pr in perRenderer) pr.Key.sharedMaterials = pr.Value;
            }

            foreach (object h in J.L(J.Get(look, "held")))
            {
                Transform bone = Find(body.transform, J.S(h, "bone"));
                var item = G.Prefab(J.S(h, "m"));
                if (bone == null || item == null) continue;
                var go = Object.Instantiate(item, bone, false);
                go.transform.localPosition = G.P(J.Get(h, "p"));
                go.transform.localRotation = G.Q(J.Get(h, "q"));
                go.transform.localScale = G.Scale(J.Get(h, "s"));
            }

            anim = body.AddComponent<AnimPlayer>();
            anim.Setup(HumanClips());
            return body;
        }

        /// <summary>
        /// The Jade/Character material for a surface of a body model: its kind
        /// from the model's own material ("M_Silk" is silk; armour by its
        /// grain), in colour `c`, with `texture` or the model's own.
        /// </summary>
        public static Material Tinted(Material source, Color c, string texture)
        {
            string kind = CharMat.KindOf(source.name, texture);
            Texture tex = texture != "" ? G.Tex(texture) : CharMat.SourceTexture(source);
            if (tex == null) tex = CharMat.SourceTexture(source);
            c.a = 1f;
            return CharMat.Make(kind, c, tex) ?? source;
        }

        public static Transform Find(Transform root, string name)
        {
            if (root.name == name) return root;
            for (int i = 0; i < root.childCount; i++)
            {
                var f = Find(root.GetChild(i), name);
                if (f != null) return f;
            }
            return null;
        }

        /// <summary>The clip a humanoid plays for a game animation name ("Idle", "Walk", "Run", ...).</summary>
        public static string Clip(AnimPlayer a, string n)
        {
            switch (n)
            {
                case "Run": return a.Pick("Jog_Fwd_Loop", "Jog_Fwd", "Run", "Walk_Loop");
                case "Attack": return a.Pick("Sword_Attack", "Sword_Regular_A", "Punch_Cross", "Attack");
                case "Hit": return a.Pick("Hit_Chest", "RecieveHit", "Hit");
                case "Death": return a.Pick("Death01", "Death");
                default: return a.Pick(n + "_Loop", n, "Idle_Loop", "Idle");
            }
        }
    }
}
