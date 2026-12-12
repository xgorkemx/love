using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The low valley mist of the eastern mountains: the cards the Godot client
    /// lays in the deep hollows (wilds.gd, exported as world.json "mist":
    /// [x, y, z, width, height, alpha]), all in one mesh drawn by Jade/Mist,
    /// which turns each card to the camera, drifts it and fades it softly into
    /// the ground. The Unity sun stands still, so the mist keeps its daytime
    /// veil (the Godot client thickens it at dawn). Pure decoration.
    /// </summary>
    public static class Mist
    {
        public static int Cards;

        public static void Create(Transform parent)
        {
            var list = J.L(J.Get(G.World, "mist"));
            var shader = G.Shader("JadeMist");
            if (list.Count == 0 || shader == null || !shader.isSupported) return;
            var v = new List<Vector3>();
            var uv = new List<Vector2>();
            var size = new List<Vector2>();
            var col = new List<Color>();
            var idx = new List<int>();
            Vector3 lo = Vector3.one * float.MaxValue, hi = Vector3.one * float.MinValue;
            int k = 0;
            foreach (object o in list)
            {
                var l = J.L(o);
                if (l.Count < 6) continue;
                Vector3 c = G.P(J.F(l[0]), J.F(l[1]), J.F(l[2]));
                var s = new Vector2(J.F(l[3]), J.F(l[4]));
                // the daytime veil of the Godot client (wilds.mist_alpha by day), every other card thinner
                float a = J.F(l[5]) * (k % 2 == 0 ? 0.34f : 0.27f);
                float phase = Mathf.Repeat(k * 0.618034f, 1f);
                int b = v.Count;
                foreach (var corner in new[] { new Vector2(0, 0), new Vector2(1, 0), new Vector2(1, 1), new Vector2(0, 1) })
                {
                    v.Add(c);
                    uv.Add(corner);
                    size.Add(s);
                    col.Add(new Color(phase, 0f, 0f, a));
                }
                idx.AddRange(new[] { b, b + 1, b + 2, b, b + 2, b + 3 });
                lo = Vector3.Min(lo, c - new Vector3(s.x, s.y, s.x));
                hi = Vector3.Max(hi, c + new Vector3(s.x, s.y, s.x));
                k++;
            }
            if (k == 0) return;
            var mesh = new Mesh { name = "mist" };
            mesh.SetVertices(v);
            mesh.SetUVs(0, uv);
            mesh.SetUVs(1, size);
            mesh.SetColors(col);
            mesh.SetTriangles(idx, 0);
            mesh.bounds = new Bounds((lo + hi) * 0.5f, hi - lo + Vector3.one * 20f);
            var m = new Material(shader) { name = "mist" };
            m.SetColor("_Color", new Color(0.84f, 0.87f, 0.91f, 1f));
            var go = Shapes.Object("Mist", mesh, m, parent, Vector3.zero);
            go.GetComponent<MeshRenderer>().receiveShadows = false;
            Cards = k;
            Debug.Log("[Jade] mist cards " + k);
        }
    }
}
