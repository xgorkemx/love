using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The map: a picture of the whole land painted once from the terrain
    /// (ground kind, water, a little relief), shown as a small window round
    /// the player in the corner and whole on M. North is up as in the Godot
    /// client's map: east (Godot +x, Unity -x) is to the right.
    /// </summary>
    public static class MapView
    {
        static Texture2D land, arrow, dot;
        static float worldW, worldH;
        public const float Range = 110f;        // metres from the centre of the small map to its edge

        static readonly Color[] LayerColour =
        {
            new Color(0.38f, 0.52f, 0.26f), new Color(0.58f, 0.53f, 0.33f), new Color(0.82f, 0.72f, 0.47f), new Color(0.47f, 0.44f, 0.41f),
            new Color(0.56f, 0.53f, 0.49f), new Color(0.66f, 0.58f, 0.5f), new Color(0.62f, 0.5f, 0.36f), new Color(0.22f, 0.38f, 0.2f),
        };

        static void Make()
        {
            int nx = G.NX, nz = G.NZ;
            worldW = (nx - 1) * G.Cell;
            worldH = (nz - 1) * G.Cell;
            var px = new Color32[nx * nz];
            var water = new Color(0.24f, 0.48f, 0.68f);
            for (int j = 0; j < nz; j++)
            {
                for (int i = 0; i < nx; i++)
                {
                    float h = G.Heights[j * nx + i];
                    Color c;
                    if (h < G.WaterY - 0.05f) c = water;
                    else
                    {
                        int l = G.Layers[j * nx + i];
                        c = LayerColour[l < LayerColour.Length ? l : 0];
                        float hx = G.Heights[j * nx + Mathf.Min(i + 1, nx - 1)] - G.Heights[j * nx + Mathf.Max(i - 1, 0)];
                        float hz = G.Heights[Mathf.Min(j + 1, nz - 1) * nx + i] - G.Heights[Mathf.Max(j - 1, 0) * nx + i];
                        c *= Mathf.Clamp(1f - hx * 0.07f - hz * 0.07f, 0.55f, 1.35f);
                    }
                    c.a = 1f;
                    px[(nz - 1 - j) * nx + i] = c;      // north (small z) at the top
                }
            }
            land = new Texture2D(nx, nz, TextureFormat.RGB24, true) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            land.SetPixels32(px);
            land.Apply(true, true);

            const int s = 32;
            arrow = new Texture2D(s, s, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp };
            var ap = new Color32[s * s];
            for (int y = 0; y < s; y++)
            {
                for (int x = 0; x < s; x++)
                {
                    // a dart pointing up: narrow at the top row (y = s - 1), notched at the bottom
                    float t = (s - 1 - y) / (float)(s - 1);            // 0 at the tip
                    float half = t * 0.42f * s;
                    float dx = Mathf.Abs(x - (s - 1) * 0.5f);
                    bool inside = dx <= half && !(t > 0.72f && dx < (t - 0.72f) * 1.5f * s);
                    ap[y * s + x] = inside ? new Color32(255, 255, 255, 255) : new Color32(255, 255, 255, 0);
                }
            }
            arrow.SetPixels32(ap);
            arrow.Apply();

            dot = new Texture2D(16, 16, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp };
            var dp = new Color32[256];
            for (int y = 0; y < 16; y++)
                for (int x = 0; x < 16; x++)
                {
                    float d = Mathf.Sqrt((x - 7.5f) * (x - 7.5f) + (y - 7.5f) * (y - 7.5f));
                    dp[y * 16 + x] = new Color32(255, 255, 255, (byte)(255f * Mathf.Clamp01(7.5f - d)));
                }
            dot.SetPixels32(dp);
            dot.Apply();
        }

        static void Dot(float x, float y, float size, Color c)
        {
            var old = GUI.color;
            GUI.color = c;
            GUI.DrawTexture(new Rect(x - size * 0.5f, y - size * 0.5f, size, size), dot);
            GUI.color = old;
        }

        /// <summary>The player's dart at (x, y) of the canvas, turned the way the player faces.</summary>
        static void Dart(float x, float y, float size, Vector3 forward, float k)
        {
            float angle = Mathf.Atan2(-forward.x, forward.z) * Mathf.Rad2Deg;     // screen: east right, south down
            var keep = GUI.matrix;
            GUI.matrix = Matrix4x4.Scale(new Vector3(k, k, 1f)) * Matrix4x4.Translate(new Vector3(x, y, 0f))
                         * Matrix4x4.Rotate(Quaternion.Euler(0f, 0f, 180f - angle)) * Matrix4x4.Translate(new Vector3(-x, -y, 0f));
            var old = GUI.color;
            GUI.color = new Color(0f, 0f, 0f, 0.7f);
            GUI.DrawTexture(new Rect(x - size * 0.5f - 1f, y - size * 0.5f - 1f, size + 2f, size + 2f), arrow);
            GUI.color = new Color(1f, 0.92f, 0.5f);
            GUI.DrawTexture(new Rect(x - size * 0.5f, y - size * 0.5f, size, size), arrow);
            GUI.color = old;
            GUI.matrix = keep;
        }

        /// <summary>The small map: `r` on the canvas, centred on the player.</summary>
        public static void Small(Rect r, Player p, Texture2D white, float k)
        {
            if (land == null) Make();
            Vector3 at = p.transform.position;
            float gx = -at.x, gz = at.z;
            float u = (gx - G.XMin) / worldW, v = 1f - (gz - G.ZMin) / worldH;
            float du = 2f * Range / worldW, dv = 2f * Range / worldH;
            GUI.DrawTexture(new Rect(r.x - 3f, r.y - 3f, r.width + 6f, r.height + 6f), white, ScaleMode.StretchToFill, true, 0f, new Color(0.05f, 0.06f, 0.08f, 0.85f), 0f, 6f);
            GUI.DrawTextureWithTexCoords(r, land, new Rect(u - du * 0.5f, v - dv * 0.5f, du, dv));
            float half = r.width * 0.5f, cx = r.x + half, cy = r.y + r.height * 0.5f;
            foreach (var m in Monster.All)
            {
                if (!m.Alive) continue;
                float dx = (-m.transform.position.x - gx) / Range, dz = (m.transform.position.z - gz) / Range;
                if (Mathf.Abs(dx) > 0.97f || Mathf.Abs(dz) > 0.97f) continue;
                Dot(cx + dx * half, cy + dz * half, m == p.Target ? 9f : 6f, m == p.Target ? new Color(1f, 0.8f, 0.3f) : new Color(0.95f, 0.25f, 0.2f));
            }
            foreach (var n in Person.All)
            {
                float dx = (-n.transform.position.x - gx) / Range, dz = (n.transform.position.z - gz) / Range;
                if (Mathf.Abs(dx) > 0.97f || Mathf.Abs(dz) > 0.97f) continue;
                if (n.TeleportCity != "") Dot(cx + dx * half, cy + dz * half, 10f, new Color(0.4f, 0.8f, 1f));
                else if (n.Interactive) Dot(cx + dx * half, cy + dz * half, 7f, new Color(1f, 0.86f, 0.35f));
                else Dot(cx + dx * half, cy + dz * half, 4f, new Color(0.85f, 0.95f, 0.85f, 0.8f));
            }
            Dart(cx, cy, 16f, p.transform.forward, k);
        }

        /// <summary>The whole land in `r` (kept in the land's proportions inside it), with the cities named.</summary>
        public static void Whole(Rect area, Player p, Texture2D white, float k, GUIStyle text)
        {
            if (land == null) Make();
            float scale = Mathf.Min(area.width / worldW, area.height / worldH);
            var r = new Rect(area.x + (area.width - worldW * scale) * 0.5f, area.y + (area.height - worldH * scale) * 0.5f, worldW * scale, worldH * scale);
            GUI.DrawTexture(new Rect(r.x - 8f, r.y - 8f, r.width + 16f, r.height + 16f), white, ScaleMode.StretchToFill, true, 0f, new Color(0.05f, 0.06f, 0.08f, 0.92f), 0f, 8f);
            GUI.DrawTexture(r, land);
            foreach (var n in Person.All)
            {
                if (n.TeleportCity == "") continue;
                Dot(r.x + (-n.transform.position.x - G.XMin) * scale, r.y + (n.transform.position.z - G.ZMin) * scale, 12f, new Color(0.4f, 0.8f, 1f));
            }
            foreach (var kv in J.D(J.Get(J.Get(G.World, "teleport"), "cities")))
            {
                var gate = J.L(J.Get(kv.Value, "gate"));
                if (gate.Count < 2) continue;
                float x = r.x + (J.F(gate[0]) - G.XMin) * scale, y = r.y + (J.F(gate[1]) - G.ZMin) * scale;
                var old = GUI.color;
                GUI.color = new Color(0f, 0f, 0f, 0.85f);
                GUI.Label(new Rect(x - 149f, y - 33f, 300f, 24f), J.S(kv.Value, "name"), text);
                GUI.color = new Color(1f, 0.9f, 0.6f);
                GUI.Label(new Rect(x - 150f, y - 34f, 300f, 24f), J.S(kv.Value, "name"), text);
                GUI.color = old;
            }
            Vector3 at = p.transform.position;
            Dart(r.x + (-at.x - G.XMin) * scale, r.y + (at.z - G.ZMin) * scale, 20f, p.transform.forward, k);
        }
    }
}
