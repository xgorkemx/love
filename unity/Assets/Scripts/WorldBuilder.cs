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
                var prefab = G.Prefab(path);
                if (prefab == null) continue;
                var go = Object.Instantiate(prefab, G.P(J.Get(d, "p")), G.Q(J.Get(d, "q")), root);
                go.transform.localScale = Vector3.Scale(prefab.transform.localScale, G.Scale(J.Get(d, "s")));
                if (path.StartsWith("architecture/")) Mats.Fix(go, J.S(d, "roof"));
                Colliders(go.transform, Path.GetFileNameWithoutExtension(path));
                if (++n % 60 == 0) yield return null;
            }
        }

        /// <summary>The box colliders the architecture manifest lists for a model.</summary>
        static void Colliders(Transform model, string name)
        {
            object entry = J.Get(G.Manifest, name);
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
            int at = 0, made = 0;
            foreach (object group in J.L(J.Get(G.World, "scatter")))
            {
                int count = J.I(group, "n");
                string path = J.S(group, "m");
                var prefab = G.Prefab(path);
                if (prefab != null)
                {
                    if (path.StartsWith("architecture/")) Mats.Fix(prefab);
                    foreach (var t in prefab.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = G.ScatterLayer;
                }
                for (int i = 0; i < count && at + 10 <= f.Length; i++, at += 10)
                {
                    if (prefab == null) continue;
                    var go = Object.Instantiate(prefab, G.P(f[at], f[at + 1], f[at + 2]), G.Q(f[at + 3], f[at + 4], f[at + 5], f[at + 6]), root);
                    go.transform.localScale = Vector3.Scale(prefab.transform.localScale, new Vector3(f[at + 7], f[at + 8], f[at + 9]));
                    if (++made % 400 == 0) yield return null;
                }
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
            foreach (object d in J.L(J.Get(G.World, "monsters"))) Monster.Create(d, root);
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

    /// <summary>Turns the pattern of a teleport circle.</summary>
    public class Spin : MonoBehaviour
    {
        public Material Mat;
        void Update()
        {
            if (Mat != null) Mat.SetFloat("_Spin", Time.time * 0.6f);
        }
    }
}
