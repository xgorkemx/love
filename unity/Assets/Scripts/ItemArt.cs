using System;
using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The pictures of the things that have no model: every material, stone,
    /// elixir, potion, trophy and piece of jewellery has a drawing of its own,
    /// painted here in colour (64 x 64, drawn three times as large and
    /// brought down, lit from the upper left, with a dark line round it).
    /// Nothing here needs the engine: Paint gives the pixels, top row first.
    /// </summary>
    public static class ItemArt
    {
        public const int Size = 64;
        const int Over = 3, N = Size * Over;
        static readonly float[] pr = new float[N * N], pg = new float[N * N], pb = new float[N * N], pa = new float[N * N], solid = new float[N * N];
        static float alpha = 1f;          // how much the next shapes cover
        static bool hard = true;          // whether they take the dark line round them
        static string tintHex = "";

        static readonly Dictionary<string, Action> art = new Dictionary<string, Action>
        {
            // what the animals leave
            {"wolfPelt", () => Pelt(H("8a8f98"), H("4d525c"), 0)}, {"jackalPelt", () => Pelt(H("c9a36a"), H("7a5a34"), 1)},
            {"leopardPelt", () => Pelt(H("eceae4"), H("3a3a40"), 2)}, {"boarHide", () => Pelt(H("7a5236"), H("3e2a1c"), 3)},
            {"moonPelt", () => Pelt(H("c9d6ee"), H("7f94c8"), 4)},
            {"tusk", () => Tusk(false)}, {"oldTusk", () => Tusk(true)}, {"foxTail", FoxTail}, {"stinger", Stinger}, {"fish", Carp},
            {"crabShell", CrabShell}, {"carapace", Carapace}, {"echoScale", EchoScale}, {"spiderSilk", SpiderSilk},
            // what the ground gives
            {"ore", () => Rock(H("6f747c"), H("c9d0da"), 0)}, {"copperOre", () => Rock(H("6a5a50"), H("e0843a"), 1)},
            {"redClay", RedClay}, {"jadeShard", () => Shard(H("2fae7a"), false)}, {"sunShard", () => Shard(H("ffc83a"), true)},
            {"frostCrystal", FrostCrystal}, {"pearl", Pearl}, {"herb", Ginseng},
            {"ashDust", () => Dust(H("b4b2ae"), H("5a4a3a"), false)}, {"boneDust", () => Dust(H("ece6d6"), H("7a4a2e"), true)},
            {"emberCore", EmberCore}, {"golemCore", GolemCore}, {"mireEssence", MireEssence},
            // what people leave
            {"banditInsignia", Insignia}, {"corsairCoin", CorsairCoin}, {"kasgarHelm", KasgarHelm}, {"relic", Relic}, {"vaneCompass", Compass},
            // what is drunk
            {"hpPotion", HerbalDraught}, {"mpPotion", LotusTea},
            {"weapon_elixir", () => Elixir(0)}, {"protector_elixir", () => Elixir(1)}, {"accessory_elixir", () => Elixir(2)},
            // the stones of the alchemist
            {"stone_patk", () => MagicStone(0)}, {"stone_matk", () => MagicStone(1)}, {"stone_pdef", () => MagicStone(2)},
            {"stone_mdef", () => MagicStone(3)}, {"stone_hp", () => MagicStone(4)}, {"stone_mp", () => MagicStone(5)},
            {"stone_crit", () => MagicStone(6)}, {"stone_hit", () => MagicStone(7)}, {"stone_parry", () => MagicStone(8)},
            {"attr_fire", () => Orb(0)}, {"attr_ice", () => Orb(1)}, {"attr_light", () => Orb(2)}, {"attr_earth", () => Orb(3)}, {"attr_dark", () => Orb(4)},
            {"lucky_stone", () => Pebble(0)}, {"astral_stone", () => Pebble(1)}, {"immortal_stone", () => Pebble(2)}, {"protection_stone", () => Pebble(3)},
            {"enhancement_stabilizer", Stabilizer}, {"elemental_stone", ElementalStone}, {"advanced_alchemy_stone", AdvancedStone},
            // the jeweller's pieces
            {"jewel_earring_1", () => Earrings(0)}, {"jewel_earring_2", () => Earrings(1)}, {"jewel_earring_3", () => Earrings(2)},
            {"jewel_necklace_1", () => Necklace(0)}, {"jewel_necklace_2", () => Necklace(1)}, {"jewel_necklace_3", () => Necklace(2)},
            {"jewel_earring_4", () => Earrings(3)}, {"jewel_earring_5", () => Earrings(4)}, {"jewel_earring_6", () => Earrings(5)},
            {"jewel_necklace_4", () => Necklace(3)}, {"jewel_necklace_5", () => Necklace(4)}, {"jewel_necklace_6", () => Necklace(5)},
            {"jewel_ring_1", () => SetRing(0)}, {"jewel_ring_2", () => SetRing(1)}, {"jewel_ring_3", () => SetRing(2)},
            {"jewel_ring_4", () => CityRing(0)}, {"jewel_ring_5", () => CityRing(1)}, {"jewel_ring_6", () => CityRing(2)},
            {"ring_1", () => Seal(0)}, {"ring_2", () => Seal(1)}, {"ring_3", () => Seal(2)}, {"ring_4", () => Seal(3)}, {"ring_5", () => Seal(4)}, {"ring_6", () => Seal(5)},
        };

        public static bool Has(string key) => art.ContainsKey(key);
        public static IEnumerable<string> Keys => art.Keys;

        /// <summary>The picture of `key` (64 x 64, the top row first), or null when it has no drawing. `tint` is the item's own colour, where it has one.</summary>
        public static Color32[] Paint(string key, string tint = "")
        {
            if (!art.TryGetValue(key, out var draw)) return null;
            Array.Clear(pr, 0, pr.Length);
            Array.Clear(pg, 0, pg.Length);
            Array.Clear(pb, 0, pb.Length);
            Array.Clear(pa, 0, pa.Length);
            Array.Clear(solid, 0, solid.Length);
            alpha = 1f;
            hard = true;
            tintHex = tint ?? "";
            draw();
            return Finish();
        }

        // ------------------------------------------------------------ the paint box

        static Color H(string hex)
        {
            hex = hex.TrimStart('#');
            if (hex.Length < 6) return Color.white;
            int v = Convert.ToInt32(hex.Substring(0, 6), 16);
            return new Color(((v >> 16) & 255) / 255f, ((v >> 8) & 255) / 255f, (v & 255) / 255f, 1f);
        }

        static Color Tint(string fallback) => H(tintHex.TrimStart('#').Length >= 6 ? tintHex : fallback);
        static Color Sh(Color c, float f) => new Color(c.r * f, c.g * f, c.b * f, 1f);
        static Color Mix(Color a, Color b, float t) => new Color(a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t, 1f);
        static readonly Color White = new Color(1f, 1f, 1f, 1f), Ink = new Color(0.07f, 0.06f, 0.06f, 1f);
        static readonly Color Gold = H("f4c542"), Silver = H("e2e6ee"), Copper = H("c47a3c");

        const float Lx = -0.46f, Ly = -0.6f, Lz = 0.655f;

        static void Put(int x, int y, Color c, float a)
        {
            if (x < 0 || y < 0 || x >= N || y >= N) return;
            a *= alpha;
            if (a <= 0f) return;
            if (a > 1f) a = 1f;
            int i = y * N + x;
            float k = 1f - a;
            pr[i] = c.r * a + pr[i] * k;
            pg[i] = c.g * a + pg[i] * k;
            pb[i] = c.b * a + pb[i] * k;
            pa[i] = a + pa[i] * k;
            if (hard && a > solid[i]) solid[i] = a;
        }

        /// <summary>A surface colour under the light: `n` is the way the surface looks.</summary>
        static Color Lit(Color c, float nx, float ny, float nz, float gloss)
        {
            float d = Mathf.Max(0f, nx * Lx + ny * Ly + nz * Lz);
            float k = 0.4f + 0.74f * d;
            // the highlight: half way between the light and the eye
            float hx = Lx, hy = Ly, hz = Lz + 1f, hl = Mathf.Sqrt(hx * hx + hy * hy + hz * hz);
            float s = Mathf.Max(0f, (nx * hx + ny * hy + nz * hz) / hl);
            s = Mathf.Pow(s, 30f) * gloss;
            return new Color(c.r * k + s, c.g * k + s, c.b * k + s, 1f);
        }

        /// <summary>A ball (or an egg): lit as a round thing.</summary>
        static void Ball(float cx, float cy, float rx, float ry, Color c, float gloss = 0.5f)
        {
            int x0 = (int)((cx - rx) * Over) - 1, x1 = (int)((cx + rx) * Over) + 1, y0 = (int)((cy - ry) * Over) - 1, y1 = (int)((cy + ry) * Over) + 1;
            for (int y = y0; y <= y1; y++)
                for (int x = x0; x <= x1; x++)
                {
                    float u = ((x + 0.5f) / Over - cx) / rx, v = ((y + 0.5f) / Over - cy) / ry, d = u * u + v * v;
                    if (d > 1f) continue;
                    float nz = Mathf.Sqrt(1f - d);
                    Put(x, y, Lit(c, u, v, nz, gloss), 1f);
                }
        }

        /// <summary>A flat disc of one colour (a mark, a spot).</summary>
        static void Disc(float cx, float cy, float rx, float ry, Color c)
        {
            int x0 = (int)((cx - rx) * Over) - 1, x1 = (int)((cx + rx) * Over) + 1, y0 = (int)((cy - ry) * Over) - 1, y1 = (int)((cy + ry) * Over) + 1;
            for (int y = y0; y <= y1; y++)
                for (int x = x0; x <= x1; x++)
                {
                    float u = ((x + 0.5f) / Over - cx) / rx, v = ((y + 0.5f) / Over - cy) / ry;
                    if (u * u + v * v <= 1f) Put(x, y, c, 1f);
                }
        }

        /// <summary>A soft light round a point: it fades to nothing at `r` and takes no line.</summary>
        static void Glow(float cx, float cy, float r, Color c, float strength = 0.7f)
        {
            bool was = hard;
            hard = false;
            int x0 = (int)((cx - r) * Over) - 1, x1 = (int)((cx + r) * Over) + 1, y0 = (int)((cy - r) * Over) - 1, y1 = (int)((cy + r) * Over) + 1;
            for (int y = y0; y <= y1; y++)
                for (int x = x0; x <= x1; x++)
                {
                    float u = ((x + 0.5f) / Over - cx) / r, v = ((y + 0.5f) / Over - cy) / r, d = Mathf.Sqrt(u * u + v * v);
                    if (d >= 1f) continue;
                    float a = (1f - d) * (1f - d) * strength;
                    Put(x, y, c, a);
                }
            hard = was;
        }

        /// <summary>A ring seen at a slant: a band of metal `thick` wide round an ellipse.</summary>
        static void Ring(float cx, float cy, float rx, float ry, float thick, Color c, float gloss = 0.9f, float from = -4f, float to = 4f)
        {
            float half = thick * 0.5f;
            int x0 = (int)((cx - rx - half) * Over) - 1, x1 = (int)((cx + rx + half) * Over) + 1, y0 = (int)((cy - ry - half) * Over) - 1, y1 = (int)((cy + ry + half) * Over) + 1;
            for (int y = y0; y <= y1; y++)
                for (int x = x0; x <= x1; x++)
                {
                    float px = (x + 0.5f) / Over - cx, py = (y + 0.5f) / Over - cy;
                    float u = px / rx, v = py / ry, rr = Mathf.Sqrt(u * u + v * v);
                    if (rr < 0.0001f) continue;
                    // the nearest point of the ellipse, near enough: along the ray from the middle
                    float ex = u / rr * rx, ey = v / rr * ry;
                    float dx = px - ex, dy = py - ey, dist = Mathf.Sqrt(dx * dx + dy * dy);
                    if (dist > half) continue;
                    float ang = Mathf.Atan2(v, u);
                    if (ang < from || ang > to) continue;
                    float t = dist / half * (rr < 1f ? -1f : 1f);
                    float el = Mathf.Sqrt(ex * ex + ey * ey);
                    float nx = ex / el * t, ny = ey / el * t, nz = Mathf.Sqrt(Mathf.Max(0f, 1f - t * t));
                    Put(x, y, Lit(c, nx, ny, nz, gloss), 1f);
                }
        }

        /// <summary>A rod from one point to another, `r0` thick at the start and `r1` at the end, lit as a round stick (gloss under 0: flat).</summary>
        static void Rod(float ax, float ay, float bx, float by, float r0, float r1, Color c, float gloss = 0.3f)
        {
            Bent(new[] { ax, ay, bx, by }, r0, r1, c, gloss);
        }

        /// <summary>A bent rod through a curve from a to b, pulled toward the point m.</summary>
        static void Bow(float ax, float ay, float mx, float my, float bx, float by, float r0, float r1, Color c, float gloss = 0.3f)
        {
            const int steps = 14;
            var p = new float[(steps + 1) * 2];
            for (int i = 0; i <= steps; i++)
            {
                float t = i / (float)steps, k = 1f - t;
                p[i * 2] = k * k * ax + 2f * k * t * mx + t * t * bx;
                p[i * 2 + 1] = k * k * ay + 2f * k * t * my + t * t * by;
            }
            Bent(p, r0, r1, c, gloss);
        }

        static void Bent(float[] p, float r0, float r1, Color c, float gloss)
        {
            int n = p.Length / 2 - 1;
            float rm = Mathf.Max(r0, r1);
            float minX = 1e9f, minY = 1e9f, maxX = -1e9f, maxY = -1e9f;
            for (int i = 0; i <= n; i++)
            {
                minX = Mathf.Min(minX, p[i * 2]); maxX = Mathf.Max(maxX, p[i * 2]);
                minY = Mathf.Min(minY, p[i * 2 + 1]); maxY = Mathf.Max(maxY, p[i * 2 + 1]);
            }
            int x0 = (int)((minX - rm) * Over) - 1, x1 = (int)((maxX + rm) * Over) + 1, y0 = (int)((minY - rm) * Over) - 1, y1 = (int)((maxY + rm) * Over) + 1;
            for (int y = y0; y <= y1; y++)
                for (int x = x0; x <= x1; x++)
                {
                    float qx = (x + 0.5f) / Over, qy = (y + 0.5f) / Over;
                    float best = 2f, bnx = 0f, bny = 0f;
                    for (int i = 0; i < n; i++)
                    {
                        float ax = p[i * 2], ay = p[i * 2 + 1], dx = p[i * 2 + 2] - ax, dy = p[i * 2 + 3] - ay;
                        float len2 = dx * dx + dy * dy;
                        float t = len2 > 0f ? Mathf.Clamp01(((qx - ax) * dx + (qy - ay) * dy) / len2) : 0f;
                        float ex = qx - (ax + dx * t), ey = qy - (ay + dy * t), dist = Mathf.Sqrt(ex * ex + ey * ey);
                        float r = Mathf.Lerp(r0, r1, (i + t) / n);
                        if (r <= 0.01f) continue;
                        float k = dist / r;
                        if (k < best)
                        {
                            best = k;
                            bnx = dist > 0.0001f ? ex / dist : 0f;
                            bny = dist > 0.0001f ? ey / dist : 0f;
                        }
                    }
                    if (best > 1f) continue;
                    if (gloss < 0f) Put(x, y, c, 1f);
                    else Put(x, y, Lit(c, bnx * best, bny * best, Mathf.Sqrt(1f - best * best), gloss), 1f);
                }
        }

        static bool Inside(float[] p, float x, float y)
        {
            bool inside = false;
            int n = p.Length / 2;
            for (int i = 0, j = n - 1; i < n; j = i++)
            {
                float xi = p[i * 2], yi = p[i * 2 + 1], xj = p[j * 2], yj = p[j * 2 + 1];
                if ((yi > y) != (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
            }
            return inside;
        }

        /// <summary>A flat shape, a little lighter toward the light (`lift`).</summary>
        static void Flat(float[] p, Color c, float lift = 0.22f)
        {
            float minX = 1e9f, minY = 1e9f, maxX = -1e9f, maxY = -1e9f;
            for (int i = 0; i < p.Length; i += 2)
            {
                minX = Mathf.Min(minX, p[i]); maxX = Mathf.Max(maxX, p[i]);
                minY = Mathf.Min(minY, p[i + 1]); maxY = Mathf.Max(maxY, p[i + 1]);
            }
            float cx = (minX + maxX) * 0.5f, cy = (minY + maxY) * 0.5f, ext = Mathf.Max(1f, Mathf.Max(maxX - minX, maxY - minY) * 0.5f);
            int x0 = (int)(minX * Over) - 1, x1 = (int)(maxX * Over) + 1, y0 = (int)(minY * Over) - 1, y1 = (int)(maxY * Over) + 1;
            for (int y = y0; y <= y1; y++)
                for (int x = x0; x <= x1; x++)
                {
                    float qx = (x + 0.5f) / Over, qy = (y + 0.5f) / Over;
                    if (!Inside(p, qx, qy)) continue;
                    float g = Mathf.Clamp(((cx - qx) * 0.45f + (cy - qy) * 0.6f) / ext, -1f, 1f);
                    Put(x, y, Sh(c, 1f + lift * g), 1f);
                }
        }

        /// <summary>Round the corners of a closed shape.</summary>
        static float[] Smooth(float[] p, int times = 2)
        {
            for (int t = 0; t < times; t++)
            {
                int n = p.Length / 2;
                var q = new float[n * 4];
                for (int i = 0; i < n; i++)
                {
                    int j = (i + 1) % n;
                    q[i * 4] = p[i * 2] * 0.75f + p[j * 2] * 0.25f;
                    q[i * 4 + 1] = p[i * 2 + 1] * 0.75f + p[j * 2 + 1] * 0.25f;
                    q[i * 4 + 2] = p[i * 2] * 0.25f + p[j * 2] * 0.75f;
                    q[i * 4 + 3] = p[i * 2 + 1] * 0.25f + p[j * 2 + 1] * 0.75f;
                }
                p = q;
            }
            return p;
        }

        /// <summary>A shape drawn for the right half, with its mirror on the left (points go down the right side).</summary>
        static float[] Mirror(float cx, params float[] right)
        {
            int n = right.Length / 2;
            var p = new float[n * 4];
            for (int i = 0; i < n; i++)
            {
                p[i * 2] = cx + right[i * 2];
                p[i * 2 + 1] = right[i * 2 + 1];
                int j = n * 2 - 1 - i;
                p[j * 2] = cx - right[i * 2];
                p[j * 2 + 1] = right[i * 2 + 1];
            }
            return p;
        }

        static float[] At(float cx, float cy, float s, params float[] p)
        {
            var q = new float[p.Length];
            for (int i = 0; i < p.Length; i += 2)
            {
                q[i] = cx + p[i] * s;
                q[i + 1] = cy + p[i + 1] * s;
            }
            return q;
        }

        static float[] Round(float cx, float cy, float rx, float ry, int sides, float turn = 0f)
        {
            var p = new float[sides * 2];
            for (int i = 0; i < sides; i++)
            {
                float a = turn + i * Mathf.PI * 2f / sides;
                p[i * 2] = cx + Mathf.Sin(a) * rx;
                p[i * 2 + 1] = cy - Mathf.Cos(a) * ry;
            }
            return p;
        }

        /// <summary>A cut stone: every side face takes the light its own way, with a flat table in the middle.</summary>
        static void Gem(float[] p, Color c, float table = 0.5f, float contrast = 0.5f)
        {
            int n = p.Length / 2;
            float cx = 0f, cy = 0f;
            for (int i = 0; i < n; i++) { cx += p[i * 2]; cy += p[i * 2 + 1]; }
            cx /= n; cy /= n;
            for (int i = 0; i < n; i++)
            {
                int j = (i + 1) % n;
                float mx = (p[i * 2] + p[j * 2]) * 0.5f - cx, my = (p[i * 2 + 1] + p[j * 2 + 1]) * 0.5f - cy, ml = Mathf.Sqrt(mx * mx + my * my);
                float f = ml > 0f ? (mx * -0.6f + my * -0.8f) / ml : 0f;
                Flat(new[] { cx, cy, p[i * 2], p[i * 2 + 1], p[j * 2], p[j * 2 + 1] }, Sh(c, 0.9f + contrast * f + (i % 2 == 0 ? 0.06f : -0.04f)), 0.08f);
            }
            if (table > 0f)
            {
                var t = new float[p.Length];
                for (int i = 0; i < n; i++)
                {
                    t[i * 2] = cx + (p[i * 2] - cx) * table;
                    t[i * 2 + 1] = cy + (p[i * 2 + 1] - cy) * table;
                }
                Flat(t, Mix(Sh(c, 1.18f), White, 0.12f), 0.3f);
                // the glint on the table
                float gx = cx - (p[0] - cx) * 0f, s = 0f;
                for (int i = 0; i < n; i++) s = Mathf.Max(s, Mathf.Abs(t[i * 2] - cx));
                float keep = alpha;
                alpha *= 0.55f;
                Flat(new[] { gx - s * 0.7f, cy - s * 0.15f, gx - s * 0.2f, cy - s * 0.75f, gx + s * 0.1f, cy - s * 0.7f, gx - s * 0.5f, cy + s * 0.05f }, White, 0f);
                alpha = keep;
            }
        }

        /// <summary>A four-pointed glint.</summary>
        static void Spark(float cx, float cy, float r, Color c)
        {
            bool was = hard;
            hard = false;
            Flat(new[] { cx, cy - r, cx + r * 0.16f, cy - r * 0.16f, cx + r, cy, cx + r * 0.16f, cy + r * 0.16f, cx, cy + r, cx - r * 0.16f, cy + r * 0.16f, cx - r, cy, cx - r * 0.16f, cy - r * 0.16f }, c, 0f);
            hard = was;
        }

        static void Line(float ax, float ay, float bx, float by, float w, Color c) => Rod(ax, ay, bx, by, w * 0.5f, w * 0.5f, c, -1f);

        static float[] Star(float cx, float cy, float r, int points, float inner = 0.45f, float turn = 0f)
        {
            var p = new float[points * 4];
            for (int i = 0; i < points * 2; i++)
            {
                float a = turn + i * Mathf.PI / points, rr = i % 2 == 0 ? r : r * inner;
                p[i * 2] = cx + Mathf.Sin(a) * rr;
                p[i * 2 + 1] = cy - Mathf.Cos(a) * rr;
            }
            return p;
        }

        // ------------------------------------------------------------ small marks

        static void MarkSword(float cx, float cy, float s, Color c)
        {
            Flat(At(cx, cy, s, 0f, -7f, 1.6f, -5f, 1.6f, 2f, -1.6f, 2f, -1.6f, -5f), c, 0f);
            Flat(At(cx, cy, s, -4f, 2f, 4f, 2f, 4f, 3.6f, -4f, 3.6f), c, 0f);
            Flat(At(cx, cy, s, -1f, 3.6f, 1f, 3.6f, 1f, 7f, -1f, 7f), c, 0f);
        }

        static void MarkShield(float cx, float cy, float s, Color c)
        {
            Flat(Smooth(At(cx, cy, s, -5f, -6f, 5f, -6f, 5f, 0f, 0f, 7f, -5f, 0f), 1), c, 0f);
        }

        static void MarkHeart(float cx, float cy, float s, Color c)
        {
            Disc(cx - 2.6f * s, cy - 2f * s, 3.1f * s, 3.1f * s, c);
            Disc(cx + 2.6f * s, cy - 2f * s, 3.1f * s, 3.1f * s, c);
            Flat(At(cx, cy, s, -5.5f, -0.8f, 5.5f, -0.8f, 0f, 6.4f), c, 0f);
        }

        static void MarkDrop(float cx, float cy, float s, Color c)
        {
            Disc(cx, cy + 1.8f * s, 4f * s, 4f * s, c);
            Flat(At(cx, cy, s, -3.4f, 0f, 0f, -7f, 3.4f, 0f), c, 0f);
        }

        static void MarkFlame(float cx, float cy, float s, Color outer, Color inner)
        {
            Flat(Smooth(At(cx, cy, s, 0f, -10f, 3f, -5f, 2f, -2f, 6f, -5f, 7f, 2f, 4f, 8f, 0f, 9.5f, -4.5f, 8f, -7f, 2f, -5f, -3f, -2f, -1f, -3f, -6f), 2), outer, 0.1f);
            Flat(Smooth(At(cx, cy, s, 0f, -3f, 3f, 2f, 2.6f, 6.5f, 0f, 8f, -2.8f, 6.5f, -3f, 2.5f), 2), inner, 0.1f);
        }

        // ------------------------------------------------------------ what the animals leave

        /// <summary>A hide stretched to dry: the neck above, four legs, the tail below.</summary>
        static void Pelt(Color fur, Color dark, int kind)
        {
            float w = kind == 3 ? 1.12f : kind == 1 ? 0.92f : 1f;
            var shape = Smooth(Mirror(32f,
                4.5f * w, 6f, 8f * w, 11f, 20f * w, 8.5f, 24.5f * w, 15f, 14f * w, 20f, 11.5f * w, 30f,
                15f * w, 38f, 25f * w, 42f, 22f * w, 50.5f, 11f * w, 46f, 6f, 49f, kind == 3 ? 2f : 3.2f, kind == 3 ? 53f : 59f), 2);
            Flat(shape, fur, 0.2f);
            float keep = alpha;
            // the darker back
            alpha = 0.55f;
            Flat(Smooth(Mirror(32f, 2.6f, 8f, 5.5f, 16f, 5f, 30f, 6.5f, 42f, 3f, 50f, 1.6f, kind == 3 ? 52f : 57f), 2), dark, 0.1f);
            alpha = keep;
            if (kind == 2)
            {
                // a snow leopard's rosettes
                float[] spots = { 22f, 14f, 42f, 15f, 14f, 13f, 50f, 13f, 24f, 24f, 40f, 25f, 26f, 34f, 38f, 35f, 17f, 42f, 47f, 43f, 24f, 43f, 40f, 44f, 32f, 20f, 32f, 38f, 21f, 31f, 43f, 31f };
                for (int i = 0; i < spots.Length; i += 2)
                {
                    Disc(spots[i], spots[i + 1], 2.1f, 1.8f, dark);
                    Disc(spots[i] + 0.3f, spots[i + 1] + 0.2f, 0.9f, 0.7f, Mix(fur, H("c9b48a"), 0.6f));
                }
            }
            else if (kind == 3)
            {
                // a boar's bristles
                for (int i = 0; i < 9; i++) Line(32f + (i % 2 == 0 ? -1.5f : 1.5f), 10f + i * 4.6f, 32f + (i % 2 == 0 ? -4.5f : 4.5f), 7.5f + i * 4.6f, 1f, Sh(dark, 0.7f));
            }
            else if (kind == 4)
            {
                // the moon the wolf was named for
                Glow(32f, 28f, 13f, H("dfe9ff"), 0.6f);
                Disc(32f, 28f, 6.2f, 6.2f, H("f7fbff"));
                Disc(34.6f, 26.6f, 5.2f, 5.2f, Mix(fur, dark, 0.45f));
                Spark(21f, 15f, 3.5f, White);
                Spark(44f, 40f, 2.6f, White);
            }
            else
            {
                // tufts along the flanks
                Color tuft = Sh(fur, 1.18f);
                float[] t = { 18f, 12f, 46f, 12f, 21f, 27f, 43f, 27f, 17f, 44f, 47f, 44f, 26f, 18f, 38f, 18f };
                for (int i = 0; i < t.Length; i += 2) Line(t[i], t[i + 1], t[i] + (t[i] < 32f ? -1.6f : 1.6f), t[i + 1] + 3.2f, 1.1f, tuft);
                if (kind == 1) for (int i = 0; i < 4; i++) Line(29f, 16f + i * 8f, 35f, 16f + i * 8f, 1.2f, Sh(dark, 0.8f));
            }
        }

        static void Tusk(bool old)
        {
            Color ivory = old ? H("f3e6c4") : H("e9e2d0");
            if (old) Glow(31f, 33f, 30f, H("ffe9a0"), 0.35f);
            Bow(14f, 52f, 46f, 52f, 49f, 9f, old ? 8.5f : 7f, 0.8f, ivory, 0.45f);
            float keep = alpha;
            alpha = 0.3f;
            Bow(17f, 55f, 45f, 53f, 50f, 16f, 2.2f, 0.4f, H("8a6a40"), -1f);       // the shaded belly of the curve
            alpha = keep;
            if (old)
            {
                // an old king's tusk: banded in gold and carved
                Bow(20f, 55.5f, 23f, 50f, 22.5f, 44.5f, 2.6f, 2.6f, Gold, 0.9f);
                Bow(11.5f, 53f, 13f, 48f, 12f, 44.5f, 2.4f, 2.4f, Gold, 0.9f);
                Line(31f, 49f, 36f, 44f, 1.1f, H("a8834a"));
                Line(36f, 44f, 39f, 46f, 1.1f, H("a8834a"));
                Line(41f, 38f, 44f, 32f, 1.1f, H("a8834a"));
                Spark(47f, 13f, 5f, White);
            }
            else
            {
                Line(15f, 47.5f, 17.5f, 57f, 1.4f, H("9a8a6a"));      // where it was cut from the jaw
                Line(25f, 50f, 27f, 55f, 0.9f, H("b8aa8a"));
            }
        }

        static void FoxTail()
        {
            Color red = H("d9662a"), tip = H("f6efe2");
            // a brush: narrow where it was cut, full in the middle, a white point
            var brush = Smooth(new[] { 9f, 9f, 15f, 8f, 27f, 17f, 41f, 26f, 52f, 40f, 57f, 57f, 43f, 53f, 28f, 46f, 15f, 33f, 9f, 19f }, 3);
            Flat(brush, red, 0.5f);
            Flat(Smooth(new[] { 45f, 37f, 52f, 40f, 57f, 57f, 43f, 53f, 37f, 46f, 43f, 43f }, 2), tip, 0.3f);
            // the fur lies back along it
            Color dark = Sh(red, 0.68f), lightc = Sh(red, 1.28f);
            float[] t = { 16f, 16f, 22f, 21f, 29f, 26f, 36f, 31f, 20f, 29f, 27f, 35f, 34f, 40f, 15f, 24f };
            for (int i = 0; i < t.Length; i += 2)
            {
                Line(t[i], t[i + 1], t[i] + 4.5f, t[i + 1] + 2.2f, 1.2f, i < 8 ? lightc : dark);
                Line(t[i] + 1f, t[i + 1] + 4f, t[i] + 5f, t[i + 1] + 6.6f, 1f, dark);
            }
            Line(43f, 45f, 47f, 48f, 1f, H("cfc6b4"));
            Line(47f, 43f, 51f, 47f, 1f, H("cfc6b4"));
            Rod(8f, 8f, 14f, 12f, 3.2f, 3.6f, H("6a3a1e"), 0.2f);       // the bound end
            Line(7f, 13f, 15f, 7f, 1.5f, H("d8c8a0"));
        }

        static void Stinger()
        {
            Color shell = H("9a5a22"), dark = H("4a2410");
            // the last joints of the tail, each a bead smaller than the one before
            Ball(15f, 50f, 9f, 8f, shell, 0.6f);
            Ball(27f, 43f, 8f, 7.2f, shell, 0.6f);
            Ball(37f, 33f, 7.2f, 6.6f, Sh(shell, 1.05f), 0.6f);
            Ball(42f, 22f, 6.6f, 6.2f, Sh(shell, 1.1f), 0.6f);
            // the sting curls back over them
            Bow(42f, 17f, 40f, 4f, 24f, 12f, 4.6f, 0.5f, dark, 0.8f);
            Glow(23f, 13f, 5f, H("9aff5a"), 0.8f);
            Ball(23f, 14.5f, 1.6f, 2.2f, H("b8ff6a"), 0.8f);      // a drop of venom
            Line(21f, 47f, 23f, 44f, 1.1f, dark);
            Line(32f, 39f, 33.5f, 36f, 1.1f, dark);
            Line(40f, 28f, 41f, 25.5f, 1.1f, dark);
        }

        static void Carp()
        {
            Color scale = H("e8a23a"), belly = H("f6e3b0");
            // tail and fins behind the body
            Flat(Smooth(new[] { 47f, 32f, 59f, 21f, 56f, 32f, 60f, 44f }, 1), H("d2602a"), 0.15f);
            Flat(Smooth(new[] { 24f, 22f, 33f, 13f, 41f, 23f }, 1), H("d2602a"), 0.15f);
            Flat(Smooth(new[] { 26f, 42f, 31f, 50f, 36f, 42f }, 1), H("d2602a"), 0.15f);
            Ball(29f, 32f, 21f, 11.5f, scale, 0.5f);
            float keep = alpha;
            alpha = 0.6f;
            Disc(28f, 37f, 16f, 5f, belly);
            alpha = 0.45f;
            for (int r = 0; r < 3; r++)
                for (int i = 0; i < 5; i++) Ring(21f + i * 5.5f + (r % 2) * 2.7f, 27f + r * 4.2f, 2.6f, 2.6f, 0.8f, H("a8641e"), 0f, -0.2f, 2.9f);
            alpha = keep;
            Line(16.5f, 25f, 15f, 39f, 1f, H("a8641e"));          // the gill
            Ball(12.5f, 29.5f, 2.3f, 2.3f, White, 0.2f);
            Disc(12.2f, 29.6f, 1.2f, 1.2f, Ink);
            Bow(8.5f, 35f, 6f, 38f, 5f, 41f, 0.7f, 0.4f, H("a8641e"), -1f);      // a whisker
        }

        static void CrabShell()
        {
            Color red = H("d9542a");
            for (int s = -1; s <= 1; s += 2)
            {
                Flat(new[] { 32f + s * 21f, 26f, 32f + s * 28f, 21f, 32f + s * 22f, 34f }, Sh(red, 0.85f), 0.1f);
                Flat(new[] { 32f + s * 18f, 38f, 32f + s * 26f, 40f, 32f + s * 17f, 44f }, Sh(red, 0.8f), 0.1f);
            }
            Ball(32f, 33f, 22f, 15.5f, red, 0.75f);
            float keep = alpha;
            alpha = 0.5f;
            Disc(32f, 41f, 15f, 5.5f, H("f4d9a8"));
            alpha = 0.35f;
            Bow(18f, 30f, 32f, 24f, 46f, 30f, 0.9f, 0.9f, H("6a1e10"), -1f);
            Line(32f, 27f, 32f, 43f, 0.9f, H("6a1e10"));
            alpha = keep;
            // the spines along the front and the two eye notches
            for (int i = -3; i <= 3; i++) Flat(new[] { 32f + i * 5.2f - 1.6f, 19.5f + Mathf.Abs(i) * 1.1f, 32f + i * 5.2f, 15.5f + Mathf.Abs(i) * 1.1f, 32f + i * 5.2f + 1.6f, 19.5f + Mathf.Abs(i) * 1.1f }, Sh(red, 1.1f), 0.1f);
            Ball(26.5f, 20f, 2.1f, 2.1f, Ink, 0.9f);
            Ball(37.5f, 20f, 2.1f, 2.1f, Ink, 0.9f);
            float[] dots = { 22f, 30f, 28f, 35f, 40f, 31f, 44f, 36f, 34f, 29f };
            for (int i = 0; i < dots.Length; i += 2) Disc(dots[i], dots[i + 1], 1.1f, 1.1f, Sh(red, 1.3f));
        }

        static void Carapace()
        {
            Color chitin = H("24484a");
            // three plates of an insect's back, each over the next
            for (int i = 2; i >= 0; i--)
            {
                float y = 18f + i * 12.5f, w = 22f - i * 3.5f;
                var plate = Smooth(Mirror(32f, 0f, y - 9f, w * 0.7f, y - 7f, w, y + 1f, w * 0.8f, y + 9f, 0f, y + 11.5f), 2);
                Flat(plate, Sh(chitin, 0.75f + i * 0.14f), 0.5f);
                float keep = alpha;
                alpha = 0.5f;
                Bow(32f - w * 0.72f, y - 3.5f, 32f, y - 8.5f, 32f + w * 0.2f, y - 7f, 1.2f, 0.4f, H("9af0e0"), -1f);     // the lacquer shine
                alpha = keep;
                Line(32f, y - 7f, 32f, y + 10f, 0.8f, Sh(chitin, 0.5f));
            }
            Disc(21f, 20f, 1.4f, 1.4f, H("e0b040"));
            Disc(43f, 20f, 1.4f, 1.4f, H("e0b040"));
        }

        static void EchoScale()
        {
            Color c = H("5a6ad8");
            Glow(32f, 32f, 30f, H("9ab0ff"), 0.45f);
            var shape = Smooth(Mirror(32f, 0f, 6f, 13f, 14f, 19f, 30f, 14f, 46f, 0f, 58f), 2);
            Flat(shape, c, 0.5f);
            float keep = alpha;
            alpha = 0.55f;
            // the rings of sound it keeps
            for (int i = 0; i < 4; i++) Ring(32f, 54f, 8f + i * 7.5f, 9f + i * 8.5f, 1.3f, Mix(H("c8d6ff"), c, i * 0.2f), 0f, -2.55f, -0.6f);
            alpha = 0.8f;
            Line(32f, 9f, 32f, 55f, 1.2f, Sh(c, 0.55f));
            alpha = keep;
            Spark(24f, 17f, 4.5f, White);
        }

        static void SpiderSilk()
        {
            Color thread = H("f1f0ea"), shade = H("b4b6c4");
            // a hank of thread tied in the middle
            Ball(32f, 18f, 13f, 11f, thread, 0.25f);
            Ball(32f, 46f, 13f, 11f, thread, 0.25f);
            float keep = alpha;
            alpha = 0.6f;
            for (int i = -3; i <= 3; i++)
            {
                Bow(32f + i * 3.2f, 8.5f, 32f + i * 4.6f, 18f, 32f + i * 2f, 30f, 0.6f, 0.6f, shade, -1f);
                Bow(32f + i * 2f, 34f, 32f + i * 4.6f, 46f, 32f + i * 3.2f, 55.5f, 0.6f, 0.6f, shade, -1f);
            }
            alpha = keep;
            Rod(25.5f, 32f, 38.5f, 32f, 3.6f, 3.6f, H("8a5ad0"), 0.4f);
            Bow(39f, 32f, 47f, 36f, 50f, 45f, 0.7f, 0.5f, thread, -1f);       // a loose end
            Spark(41f, 13f, 3.5f, White);
        }

        // ------------------------------------------------------------ what the ground gives

        static void Rock(Color stone, Color vein, int kind)
        {
            float[] shape = kind == 0
                ? new[] { 12f, 40f, 16f, 22f, 28f, 11f, 44f, 14f, 54f, 28f, 51f, 46f, 36f, 54f, 19f, 52f }
                : new[] { 9f, 36f, 19f, 17f, 33f, 13f, 47f, 20f, 56f, 36f, 47f, 51f, 28f, 54f, 14f, 49f };
            Gem(shape, stone, 0f, 0.42f);
            // the lump on top of it
            Gem(kind == 0 ? new[] { 23f, 27f, 31f, 17f, 42f, 21f, 43f, 33f, 31f, 38f } : new[] { 22f, 30f, 28f, 20f, 40f, 22f, 44f, 33f, 34f, 41f }, Sh(stone, 1.12f), 0f, 0.42f);
            if (kind == 0)
            {
                // bright iron where the rock broke
                float[] f = { 20f, 40f, 27f, 46f, 44f, 42f, 47f, 27f, 33f, 26f, 37f, 31f, 17f, 30f };
                for (int i = 0; i < f.Length; i += 2) Flat(At(f[i], f[i + 1], 1f, -2f, 0f, 0f, -2.2f, 2.2f, -0.4f, 0.6f, 2f), vein, 0.3f);
                Spark(46f, 26f, 3f, White);
            }
            else
            {
                // veins of green-edged copper
                Bow(13f, 40f, 24f, 36f, 30f, 46f, 1.9f, 1.2f, vein, 0.6f);
                Bow(36f, 18f, 41f, 28f, 51f, 31f, 1.9f, 1.1f, vein, 0.6f);
                Bow(30f, 30f, 35f, 34f, 37f, 44f, 1.5f, 0.9f, vein, 0.6f);
                Disc(22f, 44f, 1.6f, 1.2f, H("4ab89a"));
                Disc(46f, 34f, 1.6f, 1.2f, H("4ab89a"));
                Spark(40f, 24f, 3f, White);
            }
        }

        static void RedClay()
        {
            Color clay = H("b4583a");
            Ball(33f, 40f, 23f, 14f, Sh(clay, 0.9f), 0.2f);
            Ball(30f, 29f, 16f, 12f, clay, 0.25f);
            Ball(43f, 34f, 9f, 8f, Sh(clay, 1.05f), 0.25f);
            float keep = alpha;
            alpha = 0.45f;
            Disc(27f, 27f, 4.2f, 3f, Sh(clay, 0.6f));      // a thumb's dent
            Disc(41f, 34f, 2.6f, 2f, Sh(clay, 0.6f));
            Bow(13f, 44f, 30f, 50f, 52f, 44f, 0.8f, 0.8f, Sh(clay, 0.55f), -1f);
            alpha = keep;
        }

        static void Shard(Color c, bool sun)
        {
            if (sun)
            {
                Glow(32f, 32f, 31f, H("fff0a0"), 0.75f);
                bool was = hard;
                hard = false;
                float keep = alpha;
                alpha = 0.55f;
                for (int i = 0; i < 8; i++)
                {
                    float a = i * Mathf.PI / 4f + 0.2f;
                    Line(32f + Mathf.Sin(a) * 17f, 32f - Mathf.Cos(a) * 17f, 32f + Mathf.Sin(a) * 29f, 32f - Mathf.Cos(a) * 29f, 1.4f, H("ffe27a"));
                }
                alpha = keep;
                hard = was;
                Gem(new[] { 36f, 7f, 45f, 24f, 40f, 47f, 27f, 57f, 20f, 38f, 25f, 18f }, c, 0.45f, 0.6f);
                Spark(27f, 20f, 6f, White);
            }
            else
            {
                // a broken piece of jade, with a splinter beside it
                Gem(new[] { 24f, 8f, 40f, 15f, 48f, 36f, 38f, 56f, 20f, 50f, 14f, 28f }, c, 0.5f, 0.55f);
                Gem(new[] { 47f, 44f, 56f, 50f, 52f, 58f, 44f, 55f }, Sh(c, 1.1f), 0f, 0.5f);
                Spark(22f, 18f, 5f, White);
            }
        }

        static void FrostCrystal()
        {
            Color ice = H("8fd4ff");
            Glow(32f, 34f, 30f, H("c8ecff"), 0.5f);
            Gem(new[] { 14f, 30f, 20f, 22f, 26f, 30f, 25f, 52f, 16f, 52f }, Sh(ice, 0.9f), 0.4f, 0.5f);
            Gem(new[] { 44f, 24f, 50f, 16f, 55f, 26f, 51f, 53f, 42f, 53f }, Sh(ice, 0.95f), 0.4f, 0.5f);
            Gem(new[] { 32f, 5f, 40f, 17f, 39f, 55f, 25f, 55f, 24f, 17f }, ice, 0.45f, 0.55f);
            Spark(27f, 15f, 6f, White);
            Spark(49f, 22f, 3.5f, White);
        }

        static void Pearl()
        {
            // a pearl in the half of its shell
            Color shell = H("b9a48e");
            var half = Smooth(new[] { 6f, 36f, 14f, 24f, 32f, 20f, 50f, 24f, 58f, 36f, 50f, 52f, 32f, 57f, 14f, 52f }, 2);
            Flat(half, shell, 0.3f);
            float keep = alpha;
            alpha = 0.9f;
            Disc(32f, 39f, 21f, 13f, H("f3e4e8"));
            alpha = 0.4f;
            for (int i = -3; i <= 3; i++) Line(32f + i * 3f, 28f, 32f + i * 7.5f, 50f, 0.8f, H("c8a8b8"));
            alpha = keep;
            Ball(32f, 34f, 10.5f, 10.5f, H("f6f1ec"), 0.9f);
            alpha = 0.35f;
            Disc(35f, 38f, 5.5f, 4.5f, H("e8b8d0"));
            alpha = keep;
            Spark(27f, 28f, 4f, White);
        }

        static void Ginseng()
        {
            Color root = H("e2c896"), leaf = H("4f9a3a");
            // the leaves and the red berries above
            Rod(32f, 26f, 32f, 13f, 1.3f, 1.1f, H("3f7a2e"), 0.1f);
            for (int s = -1; s <= 1; s += 2)
            {
                Flat(Smooth(new[] { 32f, 17f, 32f + s * 9f, 7f, 32f + s * 20f, 9f, 32f + s * 12f, 18f }, 2), leaf, 0.4f);
                Flat(Smooth(new[] { 32f, 21f, 32f + s * 11f, 19f, 32f + s * 18f, 25f, 32f + s * 9f, 26f }, 2), Sh(leaf, 0.85f), 0.4f);
            }
            Ball(30f, 9f, 2.4f, 2.4f, H("d8302a"), 0.8f);
            Ball(34.5f, 8f, 2.4f, 2.4f, H("d8302a"), 0.8f);
            Ball(32.5f, 12f, 2.4f, 2.4f, H("e84a3a"), 0.8f);
            // the root: a body with two legs and two arms, as the old books draw it
            Bow(32f, 26f, 31f, 36f, 32f, 44f, 6.5f, 5f, root, 0.15f);
            Bow(30f, 43f, 24f, 50f, 21f, 59f, 4f, 0.7f, root, 0.15f);
            Bow(34f, 43f, 40f, 49f, 41f, 59f, 4f, 0.7f, root, 0.15f);
            Bow(28f, 31f, 19f, 33f, 13f, 41f, 2.6f, 0.5f, root, 0.15f);
            Bow(36f, 31f, 45f, 32f, 51f, 39f, 2.6f, 0.5f, root, 0.15f);
            float keep = alpha;
            alpha = 0.5f;
            for (int i = 0; i < 4; i++) Line(28f, 29f + i * 4f, 36f, 29.5f + i * 4f, 0.8f, H("a8844a"));
            alpha = keep;
        }

        static void Dust(Color powder, Color bowl, bool bone)
        {
            // a bowl with the powder heaped in it
            Flat(Smooth(new[] { 9f, 34f, 55f, 34f, 49f, 51f, 40f, 56f, 24f, 56f, 15f, 51f }, 1), bowl, 0.4f);
            Ball(32f, 33f, 20f, 9f, powder, 0.05f);
            Ball(30f, 29f, 12f, 8f, Sh(powder, 1.06f), 0.05f);
            Ring(32f, 34.5f, 23f, 5.5f, 2.4f, Sh(bowl, 1.25f), 0.3f, 0f, 3.2f);
            if (bone)
            {
                // a bone lies across it
                Rod(22f, 17f, 46f, 27f, 2.3f, 2.3f, H("f4efe2"), 0.3f);
                Ball(20.5f, 15f, 3f, 3f, H("f4efe2"), 0.3f);
                Ball(19.5f, 19f, 3f, 3f, H("f4efe2"), 0.3f);
                Ball(47.5f, 25f, 3f, 3f, H("f4efe2"), 0.3f);
                Ball(46.5f, 29.5f, 3f, 3f, H("f4efe2"), 0.3f);
            }
            else
            {
                // embers still in the ash
                Glow(26f, 28f, 5f, H("ff7a2a"), 0.9f);
                Disc(26f, 28f, 1.4f, 1.1f, H("ffb04a"));
                Disc(38f, 30f, 1.1f, 0.9f, H("ff8a3a"));
                float keep = alpha;
                bool was = hard;
                hard = false;
                alpha = 0.3f;
                Bow(30f, 22f, 25f, 15f, 31f, 7f, 1.4f, 0.5f, H("d8d6d2"), -1f);      // a thread of smoke
                alpha = keep;
                hard = was;
            }
            float[] specks = { 22f, 31f, 36f, 26f, 42f, 33f, 29f, 35f, 17f, 35f };
            for (int i = 0; i < specks.Length; i += 2) Disc(specks[i], specks[i + 1], 0.8f, 0.7f, Sh(powder, 0.7f));
        }

        static void EmberCore()
        {
            Glow(32f, 32f, 31f, H("ff6a1e"), 0.85f);
            // a coal: dark crust, the fire showing through its cracks
            Ball(32f, 32f, 20f, 20f, H("3a2620"), 0.25f);
            Color fire = H("ff8a1e"), hot = H("ffe07a");
            float[] cracks = { 14f, 30f, 24f, 27f, 24f, 27f, 30f, 34f, 30f, 34f, 41f, 30f, 41f, 30f, 50f, 34f, 24f, 27f, 27f, 16f, 30f, 34f, 27f, 46f, 27f, 46f, 34f, 51f, 41f, 30f, 44f, 19f, 41f, 30f, 43f, 43f };
            for (int i = 0; i < cracks.Length; i += 4) Line(cracks[i], cracks[i + 1], cracks[i + 2], cracks[i + 3], 2.6f, fire);
            for (int i = 0; i < cracks.Length; i += 4) Line(cracks[i], cracks[i + 1], cracks[i + 2], cracks[i + 3], 1f, hot);
            Glow(31f, 33f, 9f, hot, 0.9f);
            Disc(30f, 34f, 2.2f, 2.2f, hot);
            Spark(25f, 24f, 4.5f, White);
        }

        static void GolemCore()
        {
            Color amber = H("f08a1e"), stone = H("6b6a70");
            Glow(32f, 32f, 30f, H("ffb04a"), 0.6f);
            // an eight-sided heart held in a frame of old stone
            Gem(Round(32f, 32f, 21f, 23f, 8, Mathf.PI / 8f), stone, 0f, 0.4f);
            Gem(new[] { 32f, 12f, 46f, 32f, 32f, 52f, 18f, 32f }, amber, 0.42f, 0.6f);
            // the rune cut into it
            Line(32f, 25f, 32f, 39f, 1.4f, H("fff0b0"));
            Line(28f, 29f, 32f, 25f, 1.4f, H("fff0b0"));
            Line(36f, 29f, 32f, 25f, 1.4f, H("fff0b0"));
            Line(28.5f, 35f, 35.5f, 35f, 1.4f, H("fff0b0"));
            Spark(24f, 22f, 4.5f, White);
        }

        static void MireEssence()
        {
            Glow(32f, 38f, 28f, H("6aff8a"), 0.55f);
            Flask(32f, 39f, 17f, H("3fbf5a"), H("c8ffd0"), H("7a5a3a"));
            // marsh lights in the bottle
            Disc(27f, 41f, 2.2f, 2.2f, H("d8ffb0"));
            Disc(37f, 36f, 1.5f, 1.5f, H("d8ffb0"));
            Disc(34f, 46f, 1.2f, 1.2f, H("d8ffb0"));
            Spark(27f, 41f, 5f, White);
        }

        /// <summary>A round bottle with a neck and a stopper: the liquid, the glass above it and the cork.</summary>
        static void Flask(float cx, float cy, float r, Color liquid, Color glass, Color cork)
        {
            Rod(cx, cy - r - 7f, cx, cy - r + 3f, r * 0.32f, r * 0.36f, Mix(glass, liquid, 0.25f), 0.7f);
            Ring(cx, cy - r - 6.5f, r * 0.42f, 1.6f, 2f, glass, 0.8f);
            Flat(new[] { cx - r * 0.3f, cy - r - 12f, cx + r * 0.3f, cy - r - 12f, cx + r * 0.26f, cy - r - 6.5f, cx - r * 0.26f, cy - r - 6.5f }, cork, 0.4f);
            Ball(cx, cy, r, r, liquid, 0.9f);
            float keep = alpha;
            // the empty glass above the liquid, and the light on the glass
            alpha = 0.55f;
            Flat(Smooth(new[] { cx - r * 0.72f, cy - r * 0.62f, cx + r * 0.72f, cy - r * 0.62f, cx + r * 0.3f, cy - r * 0.96f, cx - r * 0.3f, cy - r * 0.96f }, 1), glass, 0.1f);
            alpha = 0.5f;
            Bow(cx - r * 0.66f, cy + r * 0.25f, cx - r * 0.78f, cy - r * 0.3f, cx - r * 0.42f, cy - r * 0.62f, 1.3f, 0.5f, White, -1f);
            alpha = keep;
        }

        // ------------------------------------------------------------ what people leave

        static void Insignia()
        {
            // a black cloth badge cut to a point, with a red slash and crossed blades
            var cloth = new[] { 13f, 8f, 51f, 8f, 51f, 40f, 32f, 58f, 13f, 40f };
            Flat(cloth, H("24222a"), 0.5f);
            Flat(new[] { 16.5f, 11.5f, 47.5f, 11.5f, 47.5f, 38.5f, 32f, 53.5f, 16.5f, 38.5f }, H("38343e"), 0.4f);
            Flat(new[] { 16.5f, 22f, 47.5f, 13f, 47.5f, 20f, 16.5f, 29f }, H("b02a22"), 0.3f);
            Rod(22f, 44f, 42f, 20f, 1.3f, 0.6f, H("d8dde6"), 0.8f);
            Rod(42f, 44f, 22f, 20f, 1.3f, 0.6f, H("d8dde6"), 0.8f);
            Line(21f, 39f, 27f, 44f, 1.6f, H("8a6a3a"));
            Line(43f, 39f, 37f, 44f, 1.6f, H("8a6a3a"));
        }

        static void CorsairCoin()
        {
            Color metal = H("9aa6b4");
            Ring(32f, 34f, 20f, 20f, 5f, Sh(metal, 0.7f), 0.7f);        // the edge, seen a little from the side
            Ball(32f, 32f, 20.5f, 20.5f, metal, 0.35f);
            Ring(32f, 32f, 17f, 17f, 1.8f, Sh(metal, 1.2f), 0.9f);
            // an anchor, since no king's head is on it
            Color mark = H("3a4654");
            Line(32f, 21f, 32f, 43f, 2f, mark);
            Ring(32f, 20.5f, 2.6f, 2.6f, 1.5f, mark, 0f);
            Line(26.5f, 26f, 37.5f, 26f, 1.8f, mark);
            Ring(32f, 34.5f, 8.5f, 8.5f, 1.9f, mark, 0f, 0.35f, 2.8f);
            Spark(22f, 22f, 4.5f, White);
        }

        static void KasgarHelm()
        {
            Color iron = H("4a4c54"), brass = H("b8863a");
            // the horns first, then the bowl of the helm over them
            Bow(17f, 28f, 4f, 24f, 8f, 7f, 4.6f, 0.6f, H("e2d8c0"), 0.4f);
            Bow(47f, 28f, 60f, 24f, 56f, 7f, 4.6f, 0.6f, H("e2d8c0"), 0.4f);
            Ball(32f, 31f, 18f, 18f, iron, 0.8f);
            Flat(new[] { 14f, 31f, 50f, 31f, 50f, 50f, 41f, 55f, 41f, 40f, 35.5f, 40f, 32f, 50f, 28.5f, 40f, 23f, 40f, 23f, 55f, 14f, 50f }, Sh(iron, 0.9f), 0.45f);
            Rod(14f, 31f, 50f, 31f, 2.2f, 2.2f, brass, 0.8f);
            Rod(32f, 13f, 32f, 31f, 1.8f, 1.8f, brass, 0.8f);
            // the red plume of a warlord
            Bow(32f, 13f, 34f, 4f, 46f, 5f, 2.4f, 4.5f, H("c0241e"), 0.2f);
            Disc(27f, 43f, 0.9f, 0.9f, brass);
            Disc(37f, 43f, 0.9f, 0.9f, brass);
            Line(20f, 20f, 24f, 26f, 1f, H("1a1a1e"));         // the blow that ended him
        }

        static void Relic()
        {
            Color clay = H("6f9a86"), band = H("c8a24a");
            // an old jar, gone green, with a painted band
            for (int s = -1; s <= 1; s += 2) Ring(32f + s * 12f, 21f, 6f, 6.5f, 2.2f, Sh(clay, 0.85f), 0.3f);
            var jar = Smooth(Mirror(32f, 6f, 8f, 7.5f, 13f, 5.5f, 18f, 15f, 27f, 17f, 37f, 12f, 50f, 7f, 56f), 2);
            Flat(jar, clay, 0.55f);
            Flat(new[] { 15.5f, 31f, 48.5f, 31f, 49f, 37f, 15f, 37f }, band, 0.4f);
            for (int i = 0; i < 6; i++) Flat(At(18.5f + i * 5.4f, 34f, 1f, -2f, 2f, 0f, -2f, 2f, 2f), H("7a3a22"), 0f);
            Rod(25f, 8f, 39f, 8f, 1.7f, 1.7f, Sh(clay, 1.2f), 0.4f);
            float keep = alpha;
            alpha = 0.4f;
            Bow(21f, 27f, 19f, 38f, 23f, 49f, 1.4f, 0.6f, White, -1f);
            alpha = keep;
            Line(40f, 41f, 44f, 47f, 0.9f, H("2e4a40"));        // a crack
            Line(44f, 47f, 42f, 51f, 0.9f, H("2e4a40"));
        }

        static void Compass()
        {
            Color brass = H("c99a3a");
            Ring(32f, 9.5f, 3.6f, 3.6f, 1.8f, brass, 0.9f);             // the ring it hangs by
            Ball(32f, 35f, 22f, 22f, Sh(brass, 0.85f), 0.6f);
            Ball(32f, 35f, 17.5f, 17.5f, H("efe6cf"), 0.15f);
            Ring(32f, 35f, 19.5f, 19.5f, 3.4f, brass, 0.9f);
            for (int i = 0; i < 8; i++)
            {
                float a = i * Mathf.PI / 4f;
                Line(32f + Mathf.Sin(a) * 13f, 35f - Mathf.Cos(a) * 13f, 32f + Mathf.Sin(a) * 16f, 35f - Mathf.Cos(a) * 16f, i % 2 == 0 ? 1.4f : 0.8f, H("5a4630"));
            }
            // the needle points where the gold is: away from north
            Flat(new[] { 44f, 46f, 34.6f, 32.4f, 29.4f, 37.6f }, H("c0281e"), 0.2f);
            Flat(new[] { 20f, 24f, 34.6f, 32.4f, 29.4f, 37.6f }, H("2a4a8a"), 0.2f);
            Ball(32f, 35f, 2f, 2f, brass, 0.9f);
            Disc(45f, 46f, 1.6f, 1.6f, Gold);
            float keep = alpha;
            alpha = 0.35f;
            Bow(19f, 31f, 22f, 22f, 31f, 19.5f, 1.6f, 0.5f, White, -1f);
            alpha = keep;
        }

        // ------------------------------------------------------------ what is drunk

        static void HerbalDraught()
        {
            Flask(32f, 40f, 17f, H("d8342e"), H("f6d8d0"), H("8a6238"));
            // the herb it is brewed from, tied to the neck
            Flat(Smooth(new[] { 37f, 22f, 46f, 13f, 53f, 17f, 45f, 25f }, 2), H("4f9a3a"), 0.4f);
            Line(38f, 22f, 49f, 16.5f, 0.8f, H("2e6a22"));
            Line(27f, 22.5f, 37f, 22.5f, 1.4f, H("d8c8a0"));
            // a cross on the glass, as on every healer's bottle
            float keep = alpha;
            alpha = 0.85f;
            Flat(new[] { 30f, 36f, 34f, 36f, 34f, 40f, 38f, 40f, 38f, 44f, 34f, 44f, 34f, 48f, 30f, 48f, 30f, 44f, 26f, 44f, 26f, 40f, 30f, 40f }, H("fff2ea"), 0f);
            alpha = keep;
        }

        static void LotusTea()
        {
            Color cup = H("3a6ad0");
            // steam, then the bowl with the tea in it and a lotus afloat
            bool was = hard;
            hard = false;
            float keep = alpha;
            alpha = 0.32f;
            Bow(25f, 25f, 20f, 17f, 26f, 8f, 1.5f, 0.5f, H("dfeaff"), -1f);
            Bow(38f, 24f, 43f, 16f, 37f, 6f, 1.5f, 0.5f, H("dfeaff"), -1f);
            alpha = keep;
            hard = was;
            Flat(Smooth(new[] { 9f, 33f, 55f, 33f, 49f, 49f, 39f, 54f, 25f, 54f, 15f, 49f }, 1), cup, 0.5f);
            Flat(new[] { 24f, 54f, 40f, 54f, 42f, 59f, 22f, 59f }, Sh(cup, 0.75f), 0.3f);
            Ball(32f, 33f, 21f, 6.5f, H("7fc0e8"), 0.3f);
            Ring(32f, 33.5f, 22.5f, 6.5f, 2.2f, H("f0f4ff"), 0.6f);
            // the flower
            Color petal = H("f6a8c8");
            for (int i = -2; i <= 2; i++)
                Flat(Smooth(At(32f + i * 3.4f, 31f, 1f, 0f, 2.5f, -3f + i * 1.3f, -3f, i * 2.4f, -9f + Mathf.Abs(i) * 1.6f, 3f + i * 1.3f, -3f), 1), i == 0 ? H("fde0ec") : Sh(petal, 1f - Mathf.Abs(i) * 0.06f), 0.3f);
            Disc(32f, 31.5f, 1.5f, 1.1f, Gold);
            // a blue wave painted on the bowl
            alpha = 0.7f;
            Bow(16f, 43f, 24f, 38f, 32f, 43f, 0.9f, 0.9f, H("dfeaff"), -1f);
            Bow(32f, 43f, 40f, 48f, 48f, 43f, 0.9f, 0.9f, H("dfeaff"), -1f);
            alpha = keep;
        }

        static void Elixir(int kind)
        {
            Color liquid = Tint(kind == 0 ? "e8a43a" : kind == 1 ? "4a9be8" : "b06ae8");
            Glow(32f, 38f, 26f, liquid, 0.4f);
            if (kind == 0)
            {
                // a tall phial
                Rod(32f, 26f, 32f, 47f, 10f, 10f, liquid, 0.9f);
                Rod(32f, 12f, 32f, 20f, 4f, 4f, H("f0e6d0"), 0.7f);
            }
            else if (kind == 1)
            {
                // a broad jar
                Flat(Smooth(new[] { 17f, 22f, 47f, 22f, 50f, 30f, 50f, 50f, 44f, 57f, 20f, 57f, 14f, 50f, 14f, 30f }, 2), liquid, 0.55f);
                Rod(32f, 14f, 32f, 20f, 6.5f, 6.5f, H("f0e6d0"), 0.7f);
            }
            else
            {
                // a drop-shaped bottle
                Flat(Smooth(new[] { 32f, 17f, 37f, 26f, 48f, 39f, 47f, 50f, 38f, 57f, 26f, 57f, 17f, 50f, 16f, 39f, 27f, 26f }, 2), liquid, 0.55f);
                Rod(32f, 11f, 32f, 19f, 3.4f, 3.6f, H("f0e6d0"), 0.7f);
            }
            float neck = kind == 0 ? 12f : kind == 1 ? 14f : 11f, wide = kind == 1 ? 7f : 4.2f;
            Flat(new[] { 32f - wide * 0.8f, neck - 6f, 32f + wide * 0.8f, neck - 6f, 32f + wide * 0.7f, neck, 32f - wide * 0.7f, neck }, H("8a6238"), 0.4f);
            Rod(32f - wide - 0.6f, neck + 1f, 32f + wide + 0.6f, neck + 1f, 1.3f, 1.3f, Gold, 0.9f);
            // what it is for, on the glass
            float keep = alpha;
            alpha = 0.92f;
            Color mark = H("fff6e0");
            if (kind == 0) MarkSword(32f, 38f, 1.25f, mark);
            else if (kind == 1) MarkShield(32f, 39f, 1.45f, mark);
            else
            {
                Ring(32f, 43f, 6f, 6f, 2.2f, mark, 0f);
                Flat(new[] { 32f, 31f, 35.5f, 34.5f, 32f, 38f, 28.5f, 34.5f }, mark, 0f);
            }
            alpha = 0.45f;
            float lx = kind == 0 ? 25.5f : 18.5f;
            Line(lx, kind == 0 ? 28f : 32f, lx, 47f, 1.6f, White);
            alpha = keep;
        }

        // ------------------------------------------------------------ the alchemist's stones

        /// <summary>A cut stone with the mark of what it adds: the cut tells the family, the colour and the mark the stone.</summary>
        static void MagicStone(int kind)
        {
            string[] tints = { "e05a3a", "6a7aff", "b08a5a", "5ac0e0", "e04a5a", "4a7ae0", "ffd04a", "9ae05a", "c0c8d0" };
            Color c = Tint(tints[kind]);
            Glow(32f, 32f, 30f, c, 0.4f);
            float[] cut;
            if (kind <= 1) cut = new[] { 32f, 5f, 48f, 22f, 51f, 34f, 32f, 59f, 13f, 34f, 16f, 22f };                 // attack: a pointed stone
            else if (kind <= 3) cut = Round(32f, 32f, 25f, 26f, 6);                                                       // defence: six sides
            else if (kind <= 5) cut = Round(32f, 32f, 25f, 25f, 10);                                                      // life and spirit: round
            else if (kind == 6) cut = new[] { 32f, 5f, 56f, 24f, 47f, 54f, 17f, 54f, 8f, 24f };                           // critical: five sides
            else if (kind == 7) cut = new[] { 18f, 7f, 46f, 7f, 57f, 18f, 57f, 46f, 46f, 57f, 18f, 57f, 7f, 46f, 7f, 18f }; // hit: a square with its corners cut
            else cut = new[] { 14f, 9f, 50f, 9f, 55f, 30f, 32f, 59f, 9f, 30f };                                            // parry: a shield
            Gem(cut, c, 0.6f, 0.5f);
            Color mark = kind == 8 ? H("4a5668") : kind == 6 ? H("8a4a00") : Mix(White, c, 0.12f), cut2 = kind == 6 ? H("fff0a0") : Sh(c, 0.45f);
            float keep = alpha;
            alpha = 0.95f;
            switch (kind)
            {
                case 0: MarkSword(32f, 31f, 1.5f, mark); break;
                case 1: Flat(Star(32f, 31f, 11f, 4, 0.32f), mark, 0f); Disc(32f, 31f, 2f, 2f, cut2); break;
                case 2: MarkShield(32f, 32f, 1.5f, mark); break;
                case 3: MarkShield(32f, 32f, 1.5f, mark); Flat(Star(32f, 31.5f, 5f, 4, 0.35f), cut2, 0f); break;
                case 4: MarkHeart(32f, 31f, 1.35f, mark); break;
                case 5: MarkDrop(32f, 31f, 1.35f, mark); break;
                case 6: Flat(Star(32f, 33f, 12f, 8, 0.4f), mark, 0f); Disc(32f, 33f, 2.6f, 2.6f, cut2); break;
                case 7:
                    Ring(32f, 32f, 9.5f, 9.5f, 2.2f, mark, 0f);
                    Disc(32f, 32f, 2.6f, 2.6f, mark);
                    Line(32f, 17f, 32f, 24f, 1.8f, mark); Line(32f, 40f, 32f, 47f, 1.8f, mark);
                    Line(17f, 32f, 24f, 32f, 1.8f, mark); Line(40f, 32f, 47f, 32f, 1.8f, mark);
                    break;
                default:
                    Line(22f, 20f, 42f, 42f, 2.6f, mark); Line(42f, 20f, 22f, 42f, 2.6f, mark);
                    Line(20f, 24f, 26f, 18f, 2.2f, mark); Line(44f, 24f, 38f, 18f, 2.2f, mark);
                    break;
            }
            alpha = keep;
            Spark(kind <= 1 ? 22f : 19f, kind <= 1 ? 20f : 16f, 4f, White);
        }

        /// <summary>An attribute stone: a ball of the element in a gold claw.</summary>
        static void Orb(int kind)
        {
            string[] tints = { "ff5a1e", "62c8ff", "b8a8ff", "a8803a", "8a3ad0" };
            Color c = Tint(tints[kind]);
            Glow(32f, 32f, 31f, c, 0.6f);
            Ball(32f, 32f, 21f, 21f, Sh(c, kind == 4 ? 0.5f : 0.75f), 0.9f);
            switch (kind)
            {
                case 0: MarkFlame(32f, 33f, 1.5f, H("ffb020"), H("fff0a0")); break;
                case 1:
                    for (int i = 0; i < 3; i++)
                    {
                        float a = i * Mathf.PI / 3f, sx = Mathf.Sin(a), cy = Mathf.Cos(a);
                        Line(32f - sx * 14f, 32f + cy * 14f, 32f + sx * 14f, 32f - cy * 14f, 1.9f, White);
                        for (int s = -1; s <= 1; s += 2)
                        {
                            float bx = 32f + sx * 9f * s, by = 32f - cy * 9f * s;
                            Line(bx, by, bx + (sx * 0.5f + cy * 0.87f) * 4f * s, by - (cy * 0.5f - sx * 0.87f) * 4f * s, 1.4f, White);
                            Line(bx, by, bx + (sx * 0.5f - cy * 0.87f) * 4f * s, by - (cy * 0.5f + sx * 0.87f) * 4f * s, 1.4f, White);
                        }
                    }
                    break;
                case 2: Flat(new[] { 36f, 14f, 24f, 34f, 31f, 34f, 27f, 51f, 41f, 28f, 33.5f, 28f, 39f, 14f }, H("fff6b0"), 0.1f); break;
                case 3:
                    Flat(new[] { 15f, 43f, 27f, 22f, 34f, 34f, 39f, 27f, 49f, 43f }, H("5a4424"), 0.3f);
                    Flat(new[] { 27f, 22f, 30.5f, 28f, 27f, 30f, 23.5f, 28f }, H("f0ead8"), 0.1f);
                    Flat(new[] { 16f, 43f, 48f, 43f, 44f, 47.5f, 20f, 47.5f }, H("6aa03a"), 0.2f);
                    break;
                default:
                    Disc(31f, 32f, 12f, 12f, H("e8d8ff"));
                    Disc(36f, 29f, 10.5f, 10.5f, Sh(c, 0.42f));
                    Spark(41f, 40f, 3.5f, H("e8d8ff"));
                    Spark(22f, 22f, 2.5f, H("e8d8ff"));
                    break;
            }
            // the claw
            Ring(32f, 32f, 22.5f, 22.5f, 2.6f, Gold, 0.9f);
            for (int i = 0; i < 4; i++)
            {
                float a = Mathf.PI / 4f + i * Mathf.PI / 2f, sx = Mathf.Sin(a), cy = Mathf.Cos(a);
                Rod(32f + sx * 25.5f, 32f - cy * 25.5f, 32f + sx * 17f, 32f - cy * 17f, 2.8f, 1.1f, Gold, 0.9f);
            }
            float keep = alpha;
            alpha = 0.45f;
            Bow(17f, 29f, 19f, 19f, 29f, 15.5f, 1.8f, 0.6f, White, -1f);
            alpha = keep;
        }

        /// <summary>A river stone with a sign on it: luck, the stars, the phoenix that does not die, a ward.</summary>
        static void Pebble(int kind)
        {
            string[] tints = { "7fdc6a", "8fb8ff", "f2e6b8", "d8d0c0" };
            Color c = Tint(tints[kind]);
            Glow(32f, 33f, 30f, c, 0.4f);
            float[][] shapes =
            {
                new[] { 12f, 38f, 15f, 22f, 28f, 12f, 44f, 14f, 54f, 27f, 52f, 44f, 40f, 54f, 22f, 52f },
                new[] { 10f, 30f, 20f, 13f, 38f, 9f, 52f, 20f, 55f, 38f, 44f, 53f, 26f, 55f, 13f, 46f },
                new[] { 9f, 34f, 17f, 18f, 32f, 11f, 47f, 18f, 55f, 34f, 47f, 50f, 32f, 55f, 17f, 50f },
                new[] { 13f, 24f, 26f, 11f, 42f, 12f, 53f, 25f, 52f, 42f, 39f, 54f, 23f, 53f, 11f, 40f },
            };
            var shape = Smooth(shapes[kind], 3);
            Flat(shape, Sh(c, 0.82f), 0.75f);
            float keep = alpha;
            alpha = 0.5f;
            Bow(16f, 31f, 18f, 19f, 30f, 15f, 2.2f, 0.8f, White, -1f);
            alpha = keep;
            switch (kind)
            {
                case 0:
                    // a clover of four leaves
                    Color leaf = H("2e8a3a");
                    for (int i = 0; i < 4; i++)
                    {
                        float a = Mathf.PI / 4f + i * Mathf.PI / 2f;
                        MarkHeart(32f + Mathf.Sin(a) * 6.5f, 31f - Mathf.Cos(a) * 6.5f, 0.82f, i % 2 == 0 ? leaf : Sh(leaf, 1.15f));
                    }
                    Disc(32f, 31f, 2f, 2f, Sh(leaf, 0.8f));
                    Bow(32f, 33f, 34f, 41f, 39f, 46f, 1.1f, 0.7f, leaf, -1f);
                    break;
                case 1:
                    Flat(Star(32f, 32f, 12.5f, 5), H("fff6c8"), 0.2f);
                    Spark(46f, 19f, 3.5f, White);
                    Spark(19f, 43f, 2.8f, White);
                    Disc(44f, 43f, 1.1f, 1.1f, H("fff6c8"));
                    Disc(21f, 22f, 1.1f, 1.1f, H("fff6c8"));
                    break;
                case 2:
                    // the knot without end, in gold
                    Ring(25.5f, 32f, 6.5f, 5.5f, 2.6f, H("d9a02a"), 0.8f);
                    Ring(38.5f, 32f, 6.5f, 5.5f, 2.6f, H("d9a02a"), 0.8f);
                    Disc(32f, 32f, 1.6f, 1.6f, H("c0281e"));
                    break;
                default:
                    MarkShield(32f, 32f, 1.75f, H("4a6ab8"));
                    MarkShield(32f, 32f, 1.2f, H("dfe8ff"));
                    Line(32f, 25.5f, 32f, 38f, 1.6f, H("4a6ab8"));
                    Line(27f, 30f, 37f, 30f, 1.6f, H("4a6ab8"));
                    break;
            }
        }

        static void Stabilizer()
        {
            Color c = Tint("e0c060");
            Glow(32f, 32f, 29f, c, 0.4f);
            // an hourglass: what holds the work still while it sets
            Color frame = H("a8782a");
            Flat(Smooth(new[] { 19f, 13f, 45f, 13f, 34f, 32f, 45f, 51f, 19f, 51f, 30f, 32f }, 1), H("e6f0f4"), 0.4f);
            Flat(new[] { 23f, 17f, 41f, 17f, 33f, 30f, 31f, 30f }, c, 0.3f);
            Flat(Smooth(new[] { 32f, 39f, 41f, 49.5f, 23f, 49.5f }, 1), Sh(c, 0.9f), 0.3f);
            Line(32f, 30f, 32f, 40f, 1f, c);
            Rod(15f, 11f, 49f, 11f, 2.6f, 2.6f, frame, 0.8f);
            Rod(15f, 53f, 49f, 53f, 2.6f, 2.6f, frame, 0.8f);
            Rod(18f, 11f, 18f, 53f, 1.3f, 1.3f, frame, 0.8f);
            Rod(46f, 11f, 46f, 53f, 1.3f, 1.3f, frame, 0.8f);
            Spark(25f, 21f, 3.5f, White);
        }

        static void ElementalStone()
        {
            Glow(32f, 33f, 30f, Tint("ffb347"), 0.5f);
            // three elements held in one ring
            Ball(32f, 33f, 22f, 22f, H("3a2e3a"), 0.6f);
            Ball(32f, 21.5f, 8.5f, 8.5f, H("ff5a1e"), 0.9f);
            Ball(22f, 38.5f, 8.5f, 8.5f, H("62c8ff"), 0.9f);
            Ball(42f, 38.5f, 8.5f, 8.5f, H("b8a8ff"), 0.9f);
            Flat(Star(32f, 33f, 4.5f, 3, 0.4f, Mathf.PI), H("fff0c0"), 0f);
            Ring(32f, 33f, 23f, 23f, 2.6f, H("ffb347"), 0.9f);
        }

        static void AdvancedStone()
        {
            Color c = Tint("ff7ad0");
            Glow(32f, 32f, 31f, c, 0.6f);
            Gem(Round(32f, 32f, 23f, 26f, 6), c, 0.55f, 0.6f);
            // gold caps at its two points, and a star in the heart of it
            Flat(new[] { 32f, 3f, 39f, 10.5f, 32f, 14f, 25f, 10.5f }, Gold, 0.4f);
            Flat(new[] { 32f, 61f, 39f, 53.5f, 32f, 50f, 25f, 53.5f }, Sh(Gold, 0.85f), 0.4f);
            Flat(Star(32f, 32f, 9f, 4, 0.3f), White, 0f);
            Flat(Star(32f, 32f, 5.5f, 4, 0.4f, Mathf.PI / 4f), White, 0f);
            Spark(20f, 18f, 4.5f, White);
            Spark(45f, 45f, 3.2f, White);
        }

        // ------------------------------------------------------------ the jeweller's pieces

        static readonly Color[] setMetal = { H("c47a3c"), H("e2e6ee"), H("f4c542"), H("e2e6ee"), H("f4c542"), H("f6eccc") };
        static readonly Color[] setStone = { H("2fb0a8"), H("f08ab0"), H("e0243a"), H("f6f0e2"), H("8a22a2"), H("ff9a1a") };

        /// <summary>A lotus seen from above: petals round a heart.</summary>
        static void Lotus(float cx, float cy, float r, Color petal, Color heart)
        {
            for (int i = 0; i < 8; i++)
            {
                float a = i * Mathf.PI / 4f + (i % 2) * 0.0f, s = Mathf.Sin(a), c = Mathf.Cos(a), rr = i % 2 == 0 ? r : r * 0.86f;
                Flat(Smooth(new[] { cx, cy, cx + (s * 0.5f + c * 0.36f) * rr, cy - (c * 0.5f - s * 0.36f) * rr, cx + s * rr, cy - c * rr, cx + (s * 0.5f - c * 0.36f) * rr, cy - (c * 0.5f + s * 0.36f) * rr }, 1),
                    Sh(petal, i % 2 == 0 ? 1.05f : 0.86f), 0.3f);
            }
            Ball(cx, cy, r * 0.3f, r * 0.3f, heart, 0.9f);
        }

        /// <summary>A phoenix's wing-and-tail, small: three feathers fanned from a point.</summary>
        static void Feathers(float cx, float cy, float s, Color metal, float lean)
        {
            for (int i = -1; i <= 1; i++)
                Bow(cx, cy, cx + (i * 5f + lean * 2f) * s, cy + 6f * s, cx + (i * 7.5f + lean * 5f) * s, cy + (14f - Mathf.Abs(i) * 2f) * s, 1.9f * s, 0.5f * s, Sh(metal, i == 0 ? 1.05f : 0.9f), 0.9f);
        }

        static void Earrings(int tier)
        {
            Color metal = setMetal[tier], stone = setStone[tier];
            for (int s = -1; s <= 1; s += 2)
            {
                float cx = 32f + s * 13.5f;
                Bow(cx, 6f, cx + s * 3f, 9f, cx, 14f, 0.9f, 0.9f, Sh(metal, 1.1f), 0.9f);        // the hook
                if (tier == 0)
                {
                    Ring(cx, 31f, 10f, 14f, 3f, metal, 0.9f);
                    Ball(cx, 46f, 3.2f, 3.2f, stone, 1f);
                    Ring(cx, 16.5f, 2.2f, 2.2f, 1.3f, metal, 0.9f);
                }
                else if (tier == 1)
                {
                    Ball(cx, 17f, 2.6f, 2.6f, metal, 1f);
                    Lotus(cx, 29f, 9.5f, Mix(stone, White, 0.25f), metal);
                    Bow(cx, 38f, cx + s * 1.2f, 44f, cx, 49f, 0.8f, 0.8f, metal, 0.9f);
                    Gem(new[] { cx, 47.5f, cx + 3.6f, 52f, cx, 58f, cx - 3.6f, 52f }, stone, 0.4f, 0.5f);
                }
                else if (tier == 2)
                {
                    Ball(cx, 17.5f, 3.4f, 3.4f, stone, 1f);
                    Ring(cx, 17.5f, 4.4f, 4.4f, 1.5f, metal, 0.9f);
                    Feathers(cx, 22f, 1.55f, metal, s * 0.5f);
                    Gem(new[] { cx, 45f, cx + 3.4f, 50f, cx, 57f, cx - 3.4f, 50f }, stone, 0.4f, 0.5f);
                }
                else if (tier == 3)
                {
                    // the wave and its two pearls
                    Ball(cx, 16f, 2.4f, 2.4f, metal, 1f);
                    Bow(cx, 17f, cx + s * 6f, 23f, cx, 29f, 1.3f, 1.1f, metal, 0.95f);
                    Bow(cx, 29f, cx - s * 6f, 35f, cx, 41f, 1.1f, 0.9f, Sh(metal, 0.9f), 0.95f);
                    Ball(cx + s * 2.5f, 25f, 2.6f, 2.6f, stone, 1f);
                    Ring(cx, 42.5f, 3f, 1.6f, 1.2f, metal, 0.9f);
                    Ball(cx, 50f, 6.6f, 6.6f, stone, 1f);
                    Bow(cx - 6f, 44f, cx - 8.5f, 48f, cx - 6.5f, 52f, 0.9f, 0.3f, metal, 0.9f);
                    Bow(cx + 6f, 44f, cx + 8.5f, 48f, cx + 6.5f, 52f, 0.9f, 0.3f, metal, 0.9f);
                }
                else if (tier == 4)
                {
                    // the stud, the oval of porphyry in its beaded frame, the laurel
                    Ball(cx, 17f, 3f, 3f, stone, 1f);
                    Ring(cx, 17f, 3.9f, 3.9f, 1.3f, metal, 0.9f);
                    Line(cx, 21f, cx, 27f, 1.2f, metal);
                    for (int k = -1; k <= 1; k += 2)
                        for (int i = 0; i < 3; i++)
                            Bow(cx + k * 8.5f, 46f - i * 6f, cx + k * 12f, 41f - i * 6f, cx + k * 10f, 35f - i * 6f, 1.9f, 0.3f, Sh(metal, i == 1 ? 1.05f : 0.92f), 0.9f);
                    Disc(cx, 39f, 8.4f, 11.4f, Sh(metal, 0.7f));
                    Ring(cx, 39f, 7.8f, 10.8f, 2f, metal, 0.9f);
                    Ball(cx, 39f, 6f, 9f, stone, 0.9f);
                    Gem(new[] { cx, 52f, cx + 2.6f, 55.5f, cx, 60f, cx - 2.6f, 55.5f }, stone, 0.4f, 0.5f);
                }
                else
                {
                    // the citrine in its halo of rays
                    Ball(cx, 16.5f, 2.2f, 2.2f, metal, 1f);
                    Line(cx, 18f, cx, 26f, 1.1f, metal);
                    for (int i = 0; i < 12; i++)
                    {
                        float a = i * Mathf.PI / 6f, len = i % 2 == 0 ? 13.5f : 10.5f, sx = Mathf.Sin(a), cy = -Mathf.Cos(a);
                        Flat(new[] { cx + sx * 6.5f - cy * 1.5f, 40f + cy * 6.5f + sx * 1.5f, cx + sx * len, 40f + cy * len, cx + sx * 6.5f + cy * 1.5f, 40f + cy * 6.5f - sx * 1.5f }, Sh(metal, i % 2 == 0 ? 1f : 0.86f), 0.3f);
                    }
                    Ring(cx, 40f, 8.6f, 8.6f, 1.2f, metal, 0.9f);
                    Gem(Round(cx, 40f, 5.4f, 5.4f, 8), stone, 0.45f, 0.5f);
                    Ring(cx, 40f, 6f, 6f, 1.2f, Sh(metal, 0.9f), 0.9f);
                }
            }
            if (tier > 0) Spark(32f + (tier == 1 ? -9f : 18f), tier == 1 ? 24f : tier == 2 ? 14f : tier == 3 ? 46f : 34f, 4f, White);
        }

        static void Necklace(int tier)
        {
            Color metal = setMetal[tier], stone = setStone[tier];
            // the chain: the back of it small above, the front hanging to the pendant
            if (tier == 0)
            {
                Bow(12f, 8f, 14f, 30f, 32f, 38f, 1.1f, 1.1f, H("6a4a30"), 0.2f);
                Bow(52f, 8f, 50f, 30f, 32f, 38f, 1.1f, 1.1f, H("6a4a30"), 0.2f);
                Bow(12f, 8f, 32f, 14f, 52f, 8f, 0.9f, 0.9f, H("5a3e28"), 0.2f);
                // a square-holed coin, with two beads
                Ball(32f, 46f, 10.5f, 10.5f, metal, 0.8f);
                Ring(32f, 46f, 8.6f, 8.6f, 1.4f, Sh(metal, 1.25f), 0.9f);
                Flat(new[] { 29.4f, 43.4f, 34.6f, 43.4f, 34.6f, 48.6f, 29.4f, 48.6f }, H("2a1e16"), 0f);
                Ball(21.5f, 33.5f, 2.8f, 2.8f, stone, 1f);
                Ball(42.5f, 33.5f, 2.8f, 2.8f, stone, 1f);
            }
            else
            {
                for (int i = 0; i <= 12; i++)
                {
                    float t = i / 12f, k = 1f - t;
                    float lx = k * k * 11f + 2f * k * t * 13f + t * t * 32f, ly = k * k * 7f + 2f * k * t * 30f + t * t * 37f;
                    Ball(lx, ly, 1.5f, 1.5f, metal, 1f);
                    Ball(64f - lx, ly, 1.5f, 1.5f, metal, 1f);
                }
                Bow(11f, 7f, 32f, 13f, 53f, 7f, 0.9f, 0.9f, Sh(metal, 0.8f), 0.8f);
                if (tier == 3)
                {
                    // a strand of pearls, and the great pearl in its ring of waves
                    for (int i = 0; i <= 12; i += 2)
                    {
                        float t = i / 12f, k = 1f - t;
                        float lx = k * k * 11f + 2f * k * t * 13f + t * t * 32f, ly = k * k * 7f + 2f * k * t * 30f + t * t * 37f;
                        Ball(lx, ly, 2.3f, 2.3f, stone, 1f);
                        Ball(64f - lx, ly, 2.3f, 2.3f, stone, 1f);
                    }
                    for (int s = -1; s <= 1; s += 2)
                    {
                        Bow(32f + s * 8f, 49f, 32f + s * 17f, 50f, 32f + s * 17.5f, 41f, 1.6f, 0.5f, metal, 0.95f);
                        Ball(32f + s * 17f, 40f, 2.2f, 2.2f, stone, 1f);
                    }
                    Ring(32f, 46f, 9.6f, 9.6f, 2f, metal, 0.9f);
                    Ball(32f, 46f, 7.4f, 7.4f, stone, 1f);
                    Gem(new[] { 32f, 55.5f, 35f, 58.5f, 32f, 62.5f, 29f, 58.5f }, stone, 0.4f, 0.4f);
                }
                else if (tier == 4)
                {
                    // the oval medallion in its laurel wreath
                    for (int s = -1; s <= 1; s += 2)
                        for (int i = 0; i < 5; i++)
                        {
                            float a = (-70f + i * 32f) * Mathf.Deg2Rad, ox = Mathf.Cos(a), oy = -Mathf.Sin(a);
                            Bow(32f + s * ox * 13.5f, 46f + oy * 13.5f, 32f + s * (ox * 17.5f - oy * 2f), 46f + oy * 17.5f - ox * 2.5f, 32f + s * (ox * 15f - oy * 6f), 46f + oy * 15f - ox * 6.5f, 2.2f, 0.3f, Sh(metal, i % 2 == 0 ? 1f : 0.88f), 0.9f);
                        }
                    Disc(32f, 46f, 12.4f, 10.2f, Sh(metal, 0.7f));
                    Ring(32f, 46f, 11.6f, 9.4f, 2.2f, metal, 0.9f);
                    Ball(32f, 46f, 9.6f, 7.4f, stone, 0.9f);
                    for (int i = 0; i < 16; i++)
                    {
                        float a = i * Mathf.PI / 8f;
                        Ball(32f + Mathf.Sin(a) * 12.3f, 46f - Mathf.Cos(a) * 10.1f, 1.1f, 1.1f, Sh(metal, 1.1f), 0.9f);
                    }
                    Gem(Round(32f, 59.5f, 2.6f, 2.6f, 6), stone, 0.45f, 0.5f);
                }
                else if (tier == 5)
                {
                    // the citrine sun
                    for (int i = 0; i < 16; i++)
                    {
                        float a = i * Mathf.PI / 8f + Mathf.PI / 16f, len = i % 2 == 0 ? 17f : 12.5f, sx = Mathf.Sin(a), cy = -Mathf.Cos(a);
                        Flat(new[] { 32f + sx * 8f - cy * 1.9f, 45f + cy * 8f + sx * 1.9f, 32f + sx * len, 45f + cy * len, 32f + sx * 8f + cy * 1.9f, 45f + cy * 8f - sx * 1.9f }, Sh(metal, i % 2 == 0 ? 1f : 0.86f), 0.3f);
                    }
                    Ring(32f, 45f, 11.2f, 11.2f, 1.3f, metal, 0.9f);
                    Gem(Round(32f, 45f, 7.2f, 7.2f, 8), stone, 0.45f, 0.5f);
                    Ring(32f, 45f, 7.8f, 7.8f, 1.4f, Sh(metal, 0.92f), 0.9f);
                }
                else if (tier == 1)
                {
                    Lotus(32f, 45f, 12f, Mix(stone, White, 0.3f), metal);
                    Ball(32f, 45f, 3.8f, 3.8f, stone, 1f);
                }
                else
                {
                    // the phoenix: wings out, a ruby at its breast, the tail below
                    for (int s = -1; s <= 1; s += 2)
                    {
                        Bow(32f, 42f, 32f + s * 10f, 33f, 32f + s * 19f, 36f, 2.8f, 0.6f, metal, 0.9f);
                        Bow(32f, 44f, 32f + s * 9f, 39f, 32f + s * 16f, 43f, 2.2f, 0.5f, Sh(metal, 0.9f), 0.9f);
                    }
                    Feathers(32f, 46f, 1.05f, metal, 0f);
                    Ball(32f, 44f, 4.4f, 4.8f, stone, 1f);
                    Ring(32f, 44f, 5.4f, 5.8f, 1.5f, metal, 0.9f);
                    Flat(new[] { 30.6f, 38f, 33.4f, 38f, 32f, 33.5f }, metal, 0.3f);
                }
                Spark(41f, 37f, 4f, White);
            }
        }

        /// <summary>A ring seen from the front and a little above: the back of the band, what it carries, then the front.</summary>
        static void Band(Color metal, float thick)
        {
            Ring(32f, 40f, 17f, 14f, thick, Sh(metal, 0.72f), 0.6f, -3.2f, 0f);
            Ring(32f, 40f, 17f, 14f, thick, metal, 0.9f, 0f, 3.2f);
        }

        static void SetRing(int tier)
        {
            Color metal = setMetal[tier], stone = setStone[tier];
            Band(metal, tier == 0 ? 4.6f : 3.8f);
            if (tier == 0)
            {
                Ball(32f, 24f, 5.2f, 4.4f, stone, 1f);
                Ring(32f, 24f, 6.2f, 5.4f, 1.6f, Sh(metal, 1.15f), 0.9f);
                Line(22f, 31f, 25f, 28f, 1f, Sh(metal, 0.6f));
                Line(42f, 31f, 39f, 28f, 1f, Sh(metal, 0.6f));
            }
            else if (tier == 1)
            {
                Lotus(32f, 22f, 10.5f, Mix(stone, White, 0.3f), metal);
                Ball(32f, 22f, 3.6f, 3.6f, stone, 1f);
                Spark(41f, 14f, 3.6f, White);
            }
            else
            {
                for (int s = -1; s <= 1; s += 2) Bow(32f, 25f, 32f + s * 9f, 14f, 32f + s * 15f, 19f, 2.6f, 0.5f, metal, 0.9f);
                Gem(new[] { 32f, 13f, 39f, 22f, 32f, 31f, 25f, 22f }, stone, 0.45f, 0.55f);
                Spark(27f, 17f, 4f, White);
            }
        }

        /// <summary>Constantinople's three rings: the pearl in its shell, the porphyry signet, the amber sun in its halo.</summary>
        static void CityRing(int n)
        {
            Color pearl = H("f6f0e2"), aqua = H("22b8bc"), porphyry = H("8a22a2"), ruby = H("e0243a"), whiteGold = H("f6eccc"), amber = H("ff9a1a");
            if (n == 0)
            {
                // two thin bands crossing like waves
                Ring(30f, 40f, 16f, 14f, 2.4f, Sh(Silver, 0.7f), 0.6f, -3.2f, 0f);
                Ring(34f, 40f, 16f, 14f, 2.4f, Sh(Silver, 0.62f), 0.6f, -3.2f, 0f);
                Ring(34f, 40f, 16f, 14f, 2.4f, Sh(Silver, 0.92f), 0.9f, 0f, 3.2f);
                Ring(30f, 40f, 16f, 14f, 2.4f, Silver, 0.9f, 0f, 3.2f);
                // the shell: a ribbed fan behind the pearl
                Flat(Smooth(new[] { 32f, 30f, 20f, 24f, 19f, 15f, 25f, 9f, 32f, 7f, 39f, 9f, 45f, 15f, 44f, 24f }, 1), Sh(Silver, 0.95f), 0.3f);
                for (int i = -3; i <= 3; i++) Line(32f, 29f, 32f + i * 4.2f, 11f + Mathf.Abs(i) * 1.6f, 0.9f, Sh(Silver, 0.62f));
                // a rim of small pearls and aquamarines, wave crests holding the great pearl
                for (int i = -4; i <= 4; i++) Ball(32f + i * 3.4f, 29.5f - Mathf.Abs(i) * 0.9f, 1.2f, 1.2f, i % 2 == 0 ? aqua : pearl, 1f);
                Ball(32f, 18.5f, 8.8f, 8.8f, pearl, 1f);
                for (int s = -1; s <= 1; s += 2)
                {
                    Bow(32f + s * 9.5f, 27f, 32f + s * 12.5f, 17f, 32f + s * 6.5f, 10.5f, 1.5f, 0.4f, Silver, 0.95f);
                    Gem(Round(32f + s * 16f, 31.5f, 4.2f, 4.2f, 6), aqua, 0.45f, 0.5f);
                    Ring(32f + s * 16f, 31.5f, 4.6f, 4.6f, 1.1f, Silver, 0.9f);
                }
                Bow(32f, 28.5f, 32f, 20f, 32f, 12f, 1.2f, 0.4f, Sh(Silver, 0.9f), 0.9f);
                Spark(28.5f, 16.5f, 3.6f, White);
            }
            else if (n == 1)
            {
                Band(Gold, 6.4f);
                Ring(32f, 40f, 17f, 14f, 1.2f, Sh(Gold, 0.6f), 0.5f, 0f, 3.2f);
                // the oval table in its beaded bezel
                Disc(32f, 21f, 13.5f, 10.5f, Sh(Gold, 0.7f));
                Ring(32f, 21f, 12.6f, 9.6f, 2.4f, Gold, 0.9f);
                Ball(32f, 21f, 10.6f, 7.6f, porphyry, 0.9f);
                for (int i = 0; i < 16; i++)
                {
                    float a = i * Mathf.PI / 8f;
                    Ball(32f + Mathf.Sin(a) * 13.4f, 21f - Mathf.Cos(a) * 10.4f, 1.25f, 1.25f, Sh(Gold, 1.1f), 0.9f);
                }
                // the seal: a rosette of four leaves
                for (int i = 0; i < 4; i++)
                {
                    float a = i * Mathf.PI / 2f + Mathf.PI / 4f, sx = Mathf.Sin(a), cy = -Mathf.Cos(a);
                    Flat(new[] { 32f, 21f, 32f + (sx * 0.5f - cy * 0.3f) * 5.4f, 21f + (cy * 0.5f + sx * 0.3f) * 4.2f, 32f + sx * 5.6f, 21f + cy * 4.4f, 32f + (sx * 0.5f + cy * 0.3f) * 5.4f, 21f + (cy * 0.5f - sx * 0.3f) * 4.2f }, Sh(Gold, 1.08f), 0.3f);
                }
                Ball(32f, 21f, 1.5f, 1.5f, Gold, 1f);
                for (int s = -1; s <= 1; s += 2)
                {
                    // laurel leaves on the shoulder, a ruby below them, a ruby on the bezel's side
                    for (int k = 0; k < 3; k++)
                    {
                        float lx = 32f + s * (15f + k * 1.6f), ly = 31f + k * 2.6f;
                        Flat(new[] { lx, ly, lx + s * 2.2f, ly - 3.6f, lx + s * 4.6f, ly - 4.6f, lx + s * 3.2f, ly - 1.2f }, k % 2 == 0 ? Gold : Sh(Gold, 0.75f), 0.3f);
                    }
                    Ball(32f + s * 17f, 38.5f, 2.6f, 2.6f, ruby, 1f);
                    Ring(32f + s * 17f, 38.5f, 3.1f, 3.1f, 1f, Sh(Gold, 0.85f), 0.9f);
                    Ball(32f + s * 14.2f, 21f, 1.7f, 1.7f, ruby, 1f);
                }
                Ball(32f, 10f, 1.7f, 1.7f, ruby, 1f);
                Ball(32f, 32f, 1.7f, 1.7f, ruby, 1f);
                Spark(27f, 17f, 3.4f, White);
            }
            else
            {
                Band(whiteGold, 3.8f);
                Ring(32f, 40f, 18.6f, 15.6f, 1f, Gold, 0.9f, 0f, 3.2f);
                Glow(32f, 20f, 19f, amber, 0.55f);
                // a wing of feathers on each shoulder
                for (int s = -1; s <= 1; s += 2)
                    for (int k = 0; k < 3; k++)
                    {
                        float wx = 32f + s * 13f, wy = 30f + k * 1.5f;
                        Flat(new[] { wx, wy, wx + s * (9f - k * 1.5f), wy + 1.5f + k * 2.2f, wx + s * (10.5f - k * 1.5f), wy + 4.5f + k * 2.2f, wx + s * 2f, wy + 3f }, k % 2 == 0 ? Gold : whiteGold, 0.3f);
                    }
                // sixteen rays, every other one long
                for (int i = 0; i < 16; i++)
                {
                    float a = i * Mathf.PI / 8f, sx = Mathf.Sin(a), cy = -Mathf.Cos(a), r1 = i % 2 == 0 ? 19f : 14.5f;
                    Flat(new[] { 32f + sx * r1, 20f + cy * r1, 32f + sx * 9f - cy * 1.5f, 20f + cy * 9f + sx * 1.5f, 32f + sx * 9f + cy * 1.5f, 20f + cy * 9f - sx * 1.5f }, i % 2 == 0 ? Gold : whiteGold, 0.3f);
                }
                Ring(32f, 20f, 9.6f, 9.6f, 2f, Gold, 0.9f);
                Gem(Round(32f, 20f, 7.6f, 7.6f, 10), amber, 0.5f, 0.5f);
                Spark(29f, 17f, 3.6f, White);
            }
        }

        static void Seal(int n)
        {
            Color[] metals = { Copper, Silver, Gold, Gold, Silver, Gold };
            Color[] stones = { Copper, H("2fae7a"), H("e0243a"), H("f08a2a"), H("cfe0ff"), H("ffd23a") };
            Color metal = metals[n], stone = stones[n];
            Band(metal, n == 0 ? 6f : 4.4f);
            switch (n)
            {
                case 0:
                    // a plain band, hammered
                    for (int i = -2; i <= 2; i++) Line(32f + i * 6f, 50.5f - Mathf.Abs(i) * 1.4f, 32f + i * 6.4f, 55f - Mathf.Abs(i) * 1.6f, 1f, Sh(metal, 0.62f));
                    break;
                case 1:
                    // a round of jade in a silver cup
                    Ball(32f, 24f, 8.2f, 7.2f, stone, 0.9f);
                    Ring(32f, 24.5f, 9f, 8f, 1.8f, metal, 0.9f);
                    break;
                case 2:
                    // a signet: a square ruby
                    Flat(Smooth(new[] { 22f, 15f, 42f, 15f, 44f, 31f, 20f, 31f }, 1), Sh(metal, 0.95f), 0.5f);
                    Gem(new[] { 25f, 17.5f, 39f, 17.5f, 40.5f, 28.5f, 23.5f, 28.5f }, stone, 0.6f, 0.5f);
                    break;
                case 3:
                    // the phoenix seal: a flame-stone between two wings
                    for (int s = -1; s <= 1; s += 2) Bow(32f, 27f, 32f + s * 11f, 17f, 32f + s * 17f, 23f, 2.8f, 0.5f, metal, 0.9f);
                    Ball(32f, 22f, 7f, 8f, stone, 1f);
                    MarkFlame(32f, 22.5f, 0.55f, H("fff0a0"), White);
                    break;
                case 4:
                    // the moonstone: pale, with a crescent of silver over it
                    Glow(32f, 22f, 15f, stone, 0.7f);
                    Ball(32f, 22f, 8.6f, 8.6f, stone, 1f);
                    Ring(32f, 22f, 10.4f, 10.4f, 2f, metal, 0.9f, 0.5f, 2.7f);
                    Ring(32f, 22f, 10.4f, 10.4f, 2f, metal, 0.9f, -3.2f, -2.4f);
                    Spark(27f, 17f, 4f, White);
                    break;
                default:
                    // the sunfire seal: a sun with its rays
                    Glow(32f, 21f, 17f, H("ffe27a"), 0.8f);
                    Flat(Star(32f, 21f, 13.5f, 8, 0.62f), metal, 0.4f);
                    Ball(32f, 21f, 7f, 7f, stone, 1f);
                    Spark(28.5f, 17.5f, 4f, White);
                    break;
            }
        }

        // ------------------------------------------------------------ the finished picture

        /// <summary>The dark line round what was drawn, and the picture brought down to its size.</summary>
        static Color32[] Finish()
        {
            const int reach = 3;
            var line = new float[N * N];
            // the line: a pixel that is empty but has paint within `reach`
            for (int y = 0; y < N; y++)
                for (int x = 0; x < N; x++)
                {
                    int i = y * N + x;
                    if (solid[i] >= 0.99f) continue;
                    float best = 0f;
                    for (int dy = -reach; dy <= reach; dy++)
                    {
                        int yy = y + dy;
                        if (yy < 0 || yy >= N) continue;
                        for (int dx = -reach; dx <= reach; dx++)
                        {
                            int xx = x + dx;
                            if (xx < 0 || xx >= N || dx * dx + dy * dy > reach * reach + 1) continue;
                            float s = solid[yy * N + xx];
                            if (s > best) best = s;
                        }
                    }
                    line[i] = best * 0.82f;
                }
            var px = new Color32[Size * Size];
            for (int y = 0; y < Size; y++)
                for (int x = 0; x < Size; x++)
                {
                    float r = 0f, g = 0f, b = 0f, a = 0f;
                    for (int sy = 0; sy < Over; sy++)
                        for (int sx = 0; sx < Over; sx++)
                        {
                            int i = (y * Over + sy) * N + x * Over + sx;
                            // the line lies under the paint
                            float la = line[i] * (1f - pa[i]);
                            r += pr[i] + Ink.r * la;
                            g += pg[i] + Ink.g * la;
                            b += pb[i] + Ink.b * la;
                            a += pa[i] + la;
                        }
                    float n = Over * Over;
                    a /= n;
                    if (a <= 0.001f) { px[y * Size + x] = new Color32(0, 0, 0, 0); continue; }
                    r = r / n / a; g = g / n / a; b = b / n / a;
                    px[y * Size + x] = new Color32((byte)Mathf.Clamp(Mathf.RoundToInt(r * 255f), 0, 255), (byte)Mathf.Clamp(Mathf.RoundToInt(g * 255f), 0, 255),
                        (byte)Mathf.Clamp(Mathf.RoundToInt(b * 255f), 0, 255), (byte)Mathf.Clamp(Mathf.RoundToInt(a * 255f), 0, 255));
                }
            return px;
        }
    }
}
