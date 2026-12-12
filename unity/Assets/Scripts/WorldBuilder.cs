using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Places what the Godot client's world holds (world.json, scatter.bin):
    /// buildings and props with their colliders, the scattered trees and
    /// rocks, tree trunks to walk round, the people, the monsters and the
    /// two teleport platforms.
    /// </summary>
    public static class WorldBuilder
    {
        public static IEnumerator Models(Transform parent)
        {
            var root = new GameObject("Models").transform;
            root.SetParent(parent, false);
            int n = 0;
            foreach (object d in J.L(J.Get(G.World, "models")))
            {
                string path = J.S(d, "m");
                var at = J.L(J.Get(d, "p"));
                if (at.Count > 2 && Cities.Replaces(path, J.F(at[0]), J.F(at[2]))) continue;      // rebuilt below
                var prefab = G.Prefab(path);
                if (prefab == null) continue;
                var go = Object.Instantiate(prefab, G.P(J.Get(d, "p")), G.Q(J.Get(d, "q")), root);
                go.transform.localScale = Vector3.Scale(prefab.transform.localScale, G.Scale(J.Get(d, "s")));
                if (path.StartsWith("architecture/")) Mats.Fix(go, J.S(d, "roof"));
                Colliders(go.transform, J.Get(G.Manifest, Path.GetFileNameWithoutExtension(path)));
                if (path.EndsWith("canal_bridge.glb"))
                {
                    // the deck is walked on by height (G.DeckAt); its box would only catch the feet
                    foreach (var box in go.GetComponentsInChildren<BoxCollider>())
                        if (box.transform.localPosition.y < 0f) Object.Destroy(box.gameObject);
                }
                if (++n % 60 == 0) yield return null;
            }
            // the two cities, rebuilt from the Blender kits (tools/unity/dunhuang, tools/unity/city)
            foreach (var kit in Cities.All)
            {
                foreach (object d in kit.Models)
                {
                    string path = J.S(d, "m");
                    var prefab = G.Prefab(path);
                    if (prefab == null) continue;
                    string name = Path.GetFileNameWithoutExtension(path);
                    var go = Object.Instantiate(prefab, G.P(J.Get(d, "p")), G.Q(J.Get(d, "q")), root);
                    go.transform.localScale = Vector3.Scale(prefab.transform.localScale, G.Scale(J.Get(d, "s")));
                    kit.Fix(go, name);
                    Colliders(go.transform, kit.Entry(name));
                    if (++n % 30 == 0) yield return null;
                }
                foreach (object w in kit.Water) Reflections.Pool(w, root);
            }
            Reflections.CityProbes();
            // the rock towers and cliffs round the region (world.json "peaks")
            try { Peaks.Build(parent); } catch (System.Exception e) { Debug.LogException(e); }
        }

        /// <summary>The box colliders a manifest lists for a model.</summary>
        static void Colliders(Transform model, object entry)
        {
            if (entry == null) return;
            foreach (object c in J.L(J.Get(entry, "colliders")))
            {
                var go = new GameObject("col");
                go.transform.SetParent(model, false);
                go.transform.localPosition = G.P(J.Get(c, "pos"));
                go.transform.localRotation = G.Yaw(J.F(c, "yaw"));
                var size = J.L(J.Get(c, "size"));
                if (size.Count < 3) continue;
                go.AddComponent<BoxCollider>().size = new Vector3(J.F(size[0]), J.F(size[1]), J.F(size[2]));
            }
        }

        public static IEnumerator Scatter(Transform parent)
        {
            var root = new GameObject("Scatter").transform;
            root.SetParent(parent, false);
            string file = Path.Combine(Application.streamingAssetsPath, "world", "scatter.bin");
            byte[] raw = File.ReadAllBytes(file);
            var f = new float[raw.Length / 4];
            System.Buffer.BlockCopy(raw, 0, f, 0, f.Length * 4);
            int at = 0, made = 0, groupNo = 0;
            var blades = G.Shader("JadeGrass");
            bool grassField = blades != null && blades.isSupported;
            foreach (object group in J.L(J.Get(G.World, "scatter")))
            {
                int count = J.I(group, "n");
                string path = J.S(group, "m");
                // the old grass clumps give way to the field of blades (GrassField) where the card can draw it
                var prefab = grassField && path.StartsWith("nature/Grass_") ? null : G.Prefab(path);
                if (prefab != null)
                {
                    if (path.StartsWith("architecture/")) Mats.Fix(prefab);
                    // the cliff pines clothe the slopes seen from the plain, so they keep the far
                    // distance of the land; the rest of the scatter is cut off sooner
                    int layer = path.Contains("mountain_pine") ? 0 : G.ScatterLayer;
                    foreach (var t in prefab.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = layer;
                }
                // trees, bushes, rocks and plants: the scans from nature where this build has them (Nature)
                var swap = prefab != null && Nature.Ready ? Nature.For(path) : null;
                for (int i = 0; i < count && at + 10 <= f.Length; i++, at += 10)
                {
                    if (prefab == null) continue;
                    Vector3 pos = G.P(f[at], f[at + 1], f[at + 2]);
                    Quaternion rot = G.Q(f[at + 3], f[at + 4], f[at + 5], f[at + 6]);
                    var size = new Vector3(f[at + 7], f[at + 8], f[at + 9]);
                    if (swap == null || !Nature.Place(swap, prefab, pos, rot, size, groupNo * 100003 + i, root))
                    {
                        var go = Object.Instantiate(prefab, pos, rot, root);
                        go.transform.localScale = Vector3.Scale(prefab.transform.localScale, size);
                    }
                    if (++made % 300 == 0) yield return null;
                }
                groupNo++;
            }
            // the valley mist of the mountains (decoration, after the plants)
            try { Mist.Create(parent); } catch (System.Exception e) { Debug.LogException(e); }
        }

        /// <summary>
        /// What the Godot client makes in code (tents, footbridges, stalls): one
        /// mesh per material, already in world space (built.bin).
        /// </summary>
        public static void Built(Transform parent)
        {
            string file = Path.Combine(Application.streamingAssetsPath, "world", "built.bin");
            var list = J.L(J.Get(G.World, "built"));
            if (list.Count == 0 || !File.Exists(file)) return;
            var root = new GameObject("Built").transform;
            root.SetParent(parent, false);
            byte[] raw = File.ReadAllBytes(file);
            int at = 0;
            foreach (object b in list)
            {
                int vc = J.I(b, "v"), ic = J.I(b, "i");
                if (at + vc * 24 + ic * 4 > raw.Length) break;
                var f = new float[vc * 6];
                System.Buffer.BlockCopy(raw, at, f, 0, vc * 24);
                at += vc * 24;
                var idx = new int[ic];
                System.Buffer.BlockCopy(raw, at, idx, 0, ic * 4);
                at += ic * 4;
                var v = new Vector3[vc];
                var n = new Vector3[vc];
                for (int k = 0; k < vc; k++)
                {
                    v[k] = G.P(f[k * 3], f[k * 3 + 1], f[k * 3 + 2]);
                    n[k] = new Vector3(-f[vc * 3 + k * 3], f[vc * 3 + k * 3 + 1], f[vc * 3 + k * 3 + 2]);
                }
                // both engines wind front faces clockwise, and mirroring x turns each
                // triangle over, so their order is kept and the material shows both sides
                var mesh = new Mesh { name = "built" };
                if (vc > 65000) mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
                mesh.vertices = v;
                mesh.normals = n;
                mesh.triangles = idx;
                mesh.RecalculateBounds();
                var m = new Material(G.Shader("JadeTriplanar"));
                string tex = J.S(b, "t");
                var t = tex != "" ? G.Tex(tex) : null;
                m.mainTexture = t != null ? t : Texture2D.whiteTexture;
                Color c = G.Col(J.Get(b, "c"));
                var e = J.L(J.Get(b, "e"));
                if (e.Count == 3) c += new Color(J.F(e[0]), J.F(e[1]), J.F(e[2])) * 0.5f;
                m.SetColor("_Color", c);
                float tile = J.F(b, "tile");
                m.SetFloat("_Tile", tile > 0f ? tile : 0.5f);
                m.SetFloat("_Cull", 0f);
                var go = Shapes.Object("built", mesh, m, root, Vector3.zero);
                go.GetComponent<MeshRenderer>().receiveShadows = true;
            }
        }

        public static void Trunks(Transform parent)
        {
            var root = new GameObject("Trunks").transform;
            root.SetParent(parent, false);
            foreach (object t in J.L(J.Get(G.World, "trunks")))
            {
                var l = J.L(t);
                if (l.Count < 5) continue;
                var go = new GameObject("trunk");
                go.transform.SetParent(root, false);
                go.transform.position = G.P(J.F(l[0]), J.F(l[1]), J.F(l[2]));
                var c = go.AddComponent<CapsuleCollider>();
                c.radius = J.F(l[3]);
                c.height = Mathf.Max(J.F(l[4]), c.radius * 2f);
                c.center = new Vector3(0f, c.height * 0.5f, 0f);
            }
        }

        public static void People(Transform parent)
        {
            var root = new GameObject("People").transform;
            root.SetParent(parent, false);
            foreach (object d in J.L(J.Get(G.World, "people"))) Person.Create(d, root);
        }

        public static void Monsters(Transform parent)
        {
            var root = new GameObject("Monsters").transform;
            root.SetParent(parent, false);
            int i = 0;
            foreach (object d in J.L(J.Get(G.World, "monsters")))
            {
                // the place in this list is the monster's name on a game server
                var m = Monster.Create(d, root);
                if (m != null)
                {
                    m.NetId = i;
                    Monster.ByNet[i] = m;
                }
                i++;
            }
        }

        /// <summary>A stone platform with a turning circle of light at each city's gate point.</summary>
        public static void Gates(Transform parent)
        {
            object tp = J.Get(G.World, "teleport");
            float radius = J.F(tp, "gate_radius", 2.6f);
            var stone = Mats.Named("granite");
            foreach (var kv in J.D(J.Get(tp, "cities")))
            {
                var gate = J.L(J.Get(kv.Value, "gate"));
                if (gate.Count < 2) continue;
                Vector3 at = G.OnGround(G.P(J.F(gate[0]), 0f, J.F(gate[1])));
                var go = new GameObject("Gate_" + kv.Key);
                go.transform.SetParent(parent, false);
                go.transform.position = at;
                if (stone != null)
                {
                    var disc = Shapes.Object("Platform", Shapes.Disc(radius + 0.5f, 0.5f), stone, go.transform, at + Vector3.up * 0.06f);
                    disc.GetComponent<MeshRenderer>().receiveShadows = true;
                }
                var mat = Shapes.Glow(new Color(0.35f, 0.75f, 1f), true, true);
                mat.SetFloat("_Power", 1.3f);
                var ring = Shapes.Object("Circle", Shapes.Quad(radius * 2f), mat, go.transform, at + Vector3.up * 0.1f);
                ring.AddComponent<Spin>().Mat = mat;
                var light = new GameObject("Light").AddComponent<Light>();
                light.transform.SetParent(go.transform, false);
                light.transform.position = at + Vector3.up * 1.6f;
                light.type = LightType.Point;
                light.color = new Color(0.45f, 0.75f, 1f);
                light.range = 9f;
                light.intensity = 1.6f;
                light.shadows = LightShadows.None;
            }
        }
    }
}
