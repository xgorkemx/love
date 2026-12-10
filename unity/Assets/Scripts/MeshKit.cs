using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Builds a small mesh from simple solids (rings, beads, drops, cut gems,
    /// leaves, tubes along a line). The jewellery is made with it.
    /// </summary>
    public class MeshKit
    {
        readonly List<Vector3> v = new List<Vector3>();
        readonly List<Vector3> n = new List<Vector3>();
        readonly List<int> t = new List<int>();

        public int Vertices => v.Count;
        public bool Empty => t.Count == 0;

        public Mesh Build(string name)
        {
            var m = new Mesh { name = name };
            m.SetVertices(v);
            m.SetNormals(n);
            m.SetTriangles(t, 0);
            m.RecalculateBounds();
            return m;
        }

        static void Frame(Vector3 axis, out Vector3 a, out Vector3 b)
        {
            axis = axis.normalized;
            a = Vector3.Cross(axis, Mathf.Abs(axis.y) < 0.9f ? Vector3.up : Vector3.right).normalized;
            b = Vector3.Cross(axis, a);
        }

        void Quad(int a, int b, int c, int d)
        {
            t.Add(a); t.Add(b); t.Add(c);
            t.Add(a); t.Add(c); t.Add(d);
        }

        /// <summary>A ring of radius `R` about `axis`, its wire `r` thick.</summary>
        public void Torus(Vector3 centre, Vector3 axis, float R, float r, int seg = 22, int sides = 8)
        {
            Frame(axis, out var a, out var b);
            axis = axis.normalized;
            int o = v.Count;
            for (int i = 0; i <= seg; i++)
            {
                float u = i * Mathf.PI * 2f / seg;
                Vector3 dir = a * Mathf.Cos(u) + b * Mathf.Sin(u);
                for (int j = 0; j <= sides; j++)
                {
                    float w = j * Mathf.PI * 2f / sides;
                    Vector3 nn = dir * Mathf.Cos(w) + axis * Mathf.Sin(w);
                    v.Add(centre + dir * R + nn * r);
                    n.Add(nn);
                }
            }
            for (int i = 0; i < seg; i++)
                for (int j = 0; j < sides; j++)
                {
                    int p = o + i * (sides + 1) + j;
                    Quad(p, p + sides + 1, p + sides + 2, p + 1);
                }
        }

        public void Sphere(Vector3 centre, float r, int seg = 10, int rings = 7) => Ellipsoid(centre, Vector3.up, r, r, seg, rings);

        /// <summary>A bead: `r` wide, `h` high along `axis`.</summary>
        public void Ellipsoid(Vector3 centre, Vector3 axis, float r, float h, int seg = 10, int rings = 7)
        {
            Frame(axis, out var a, out var b);
            axis = axis.normalized;
            int o = v.Count;
            for (int i = 0; i <= rings; i++)
            {
                float lat = -Mathf.PI * 0.5f + i * Mathf.PI / rings;
                float cr = Mathf.Cos(lat), sr = Mathf.Sin(lat);
                for (int j = 0; j <= seg; j++)
                {
                    float u = j * Mathf.PI * 2f / seg;
                    Vector3 d = (a * Mathf.Cos(u) + b * Mathf.Sin(u)) * cr;
                    v.Add(centre + d * r + axis * (sr * h));
                    n.Add((d / Mathf.Max(r, 1e-5f) + axis * (sr / Mathf.Max(h, 1e-5f))).normalized);
                }
            }
            for (int i = 0; i < rings; i++)
                for (int j = 0; j < seg; j++)
                {
                    int p = o + i * (seg + 1) + j;
                    Quad(p, p + 1, p + seg + 2, p + seg + 1);
                }
        }

        /// <summary>A teardrop hanging from `top` along `dir`: a point above, round below.</summary>
        public void Drop(Vector3 top, Vector3 dir, float length, float r, int seg = 10)
        {
            Frame(dir, out var a, out var b);
            dir = dir.normalized;
            const int steps = 9;
            int o = v.Count;
            for (int i = 0; i <= steps; i++)
            {
                float k = i / (float)steps;                           // 0 at the point, 1 at the round end
                float rad = r * Mathf.Sin(k * Mathf.PI) * Mathf.Pow(k, 0.7f) * 1.32f;
                float along = length * k;
                float slope = r * 1.32f * (Mathf.PI * Mathf.Cos(k * Mathf.PI) * Mathf.Pow(k, 0.7f) + 0.7f * Mathf.Sin(k * Mathf.PI) * Mathf.Pow(Mathf.Max(k, 0.02f), -0.3f)) / length;
                for (int j = 0; j <= seg; j++)
                {
                    float u = j * Mathf.PI * 2f / seg;
                    Vector3 d = a * Mathf.Cos(u) + b * Mathf.Sin(u);
                    v.Add(top + dir * along + d * rad);
                    n.Add((d - dir * slope).normalized);
                }
            }
            for (int i = 0; i < steps; i++)
                for (int j = 0; j < seg; j++)
                {
                    int p = o + i * (seg + 1) + j;
                    Quad(p, p + 1, p + seg + 2, p + seg + 1);
                }
        }

        /// <summary>A cut stone: a girdle of `sides` corners, a table above and a point below along `up`.</summary>
        public void Gem(Vector3 centre, Vector3 up, float r, float height, int sides = 6)
        {
            Frame(up, out var a, out var b);
            up = up.normalized;
            var girdle = new Vector3[sides];
            var table = new Vector3[sides];
            for (int i = 0; i < sides; i++)
            {
                float u = i * Mathf.PI * 2f / sides;
                Vector3 d = a * Mathf.Cos(u) + b * Mathf.Sin(u);
                girdle[i] = centre + d * r;
                table[i] = centre + d * (r * 0.55f) + up * (height * 0.38f);
            }
            Vector3 tip = centre - up * (height * 0.62f);
            for (int i = 0; i < sides; i++)
            {
                int j = (i + 1) % sides;
                Flat(girdle[i], girdle[j], table[j], table[i]);                 // the crown
                Flat(girdle[j], girdle[i], tip);                                // the pavilion
                Flat(table[i], table[j], centre + up * (height * 0.38f));       // the table
            }
        }

        void Flat(params Vector3[] p)
        {
            Vector3 nn = Vector3.Cross(p[1] - p[0], p[2] - p[0]).normalized;
            int o = v.Count;
            foreach (var q in p)
            {
                v.Add(q);
                n.Add(nn);
            }
            t.Add(o); t.Add(o + 1); t.Add(o + 2);
            if (p.Length == 4) { t.Add(o); t.Add(o + 2); t.Add(o + 3); }
        }

        /// <summary>A leaf or feather: from `root` along `dir`, `width` at its widest, facing `face`, slightly domed.</summary>
        public void Leaf(Vector3 root, Vector3 dir, Vector3 face, float length, float width, float dome = 0.25f)
        {
            dir = dir.normalized;
            Vector3 side = Vector3.Cross(face, dir).normalized;
            face = Vector3.Cross(dir, side).normalized;
            const int steps = 6;
            int o = v.Count;
            for (int i = 0; i <= steps; i++)
            {
                float k = i / (float)steps;
                float w = width * 0.5f * Mathf.Sin(Mathf.Pow(k, 0.75f) * Mathf.PI);
                Vector3 mid = root + dir * (length * k) + face * (dome * width * Mathf.Sin(k * Mathf.PI));
                v.Add(mid - side * w); n.Add((face - side * 0.5f).normalized);
                v.Add(mid + face * (w * 0.35f)); n.Add(face);
                v.Add(mid + side * w); n.Add((face + side * 0.5f).normalized);
            }
            for (int i = 0; i < steps; i++)
            {
                int p = o + i * 3;
                Quad(p, p + 1, p + 4, p + 3);
                Quad(p + 1, p + 2, p + 5, p + 4);
            }
        }

        /// <summary>A coin: radius `r`, `thick` through, facing `face`.</summary>
        public void Disc(Vector3 centre, Vector3 face, float r, float thick, int seg = 18)
        {
            Frame(face, out var a, out var b);
            face = face.normalized;
            for (int s = -1; s <= 1; s += 2)
            {
                int o = v.Count;
                v.Add(centre + face * (thick * 0.5f * s));
                n.Add(face * s);
                for (int i = 0; i <= seg; i++)
                {
                    float u = i * Mathf.PI * 2f / seg;
                    v.Add(centre + (a * Mathf.Cos(u) + b * Mathf.Sin(u)) * r + face * (thick * 0.5f * s));
                    n.Add(face * s);
                }
                for (int i = 0; i < seg; i++)
                {
                    t.Add(o); t.Add(o + 1 + i); t.Add(o + 2 + i);
                }
            }
            int e = v.Count;
            for (int i = 0; i <= seg; i++)
            {
                float u = i * Mathf.PI * 2f / seg;
                Vector3 d = a * Mathf.Cos(u) + b * Mathf.Sin(u);
                v.Add(centre + d * r - face * (thick * 0.5f)); n.Add(d);
                v.Add(centre + d * r + face * (thick * 0.5f)); n.Add(d);
            }
            for (int i = 0; i < seg; i++)
            {
                int p = e + i * 2;
                Quad(p, p + 1, p + 3, p + 2);
            }
        }

        /// <summary>A round wire along `points`; `closed` joins the end to the start.</summary>
        public void Tube(IList<Vector3> points, float r, bool closed, int sides = 6)
        {
            int count = points.Count;
            if (count < 2) return;
            int o = v.Count;
            Vector3 a = Vector3.zero, b = Vector3.zero;
            int rings = closed ? count + 1 : count;
            for (int i = 0; i < rings; i++)
            {
                int k = i % count;
                Vector3 prev = points[closed ? (k - 1 + count) % count : Mathf.Max(k - 1, 0)];
                Vector3 next = points[closed ? (k + 1) % count : Mathf.Min(k + 1, count - 1)];
                Vector3 tangent = (next - prev).normalized;
                if (i == 0) Frame(tangent, out a, out b);
                else
                {
                    // carry the frame along, so the wire does not twist
                    a = (a - tangent * Vector3.Dot(a, tangent)).normalized;
                    b = Vector3.Cross(tangent, a);
                }
                for (int j = 0; j <= sides; j++)
                {
                    float w = j * Mathf.PI * 2f / sides;
                    Vector3 nn = a * Mathf.Cos(w) + b * Mathf.Sin(w);
                    v.Add(points[k] + nn * r);
                    n.Add(nn);
                }
            }
            for (int i = 0; i < rings - 1; i++)
                for (int j = 0; j < sides; j++)
                {
                    int p = o + i * (sides + 1) + j;
                    Quad(p, p + sides + 1, p + sides + 2, p + 1);
                }
        }
    }
}
