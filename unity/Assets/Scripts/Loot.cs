using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>What a kill leaves (pc/scripts/logic/rules.gd roll_loot and drop_gear.gd roll).</summary>
    public static class Loot
    {
        public static List<string> Roll(object def)
        {
            var o = new List<string>();
            foreach (var d in J.L(J.Get(def, "drops")))
            {
                var l = J.L(d);
                if (l.Count >= 2 && Random.value < J.F(l[1]) && Items.Has(J.S(l[0]))) o.Add(J.S(l[0]));
            }
            // wearable field gear of the monster's own level range
            object drop = J.Get(Items.Data, "drop");
            var groups = J.D(J.Get(drop, "groups"));
            var levels = J.L(J.Get(def, "levels"));
            if (groups.Count == 0 || levels.Count < 2) return o;
            string kind = J.B(def, "boss") ? "boss" : (J.B(def, "elite") ? "elite" : "normal");
            int rolls = kind == "boss" ? J.I(drop, "boss_rolls", 2) : 1;
            int lv0 = J.I(levels[0]), lv1 = J.I(levels[1]);
            for (int i = 0; i < rolls; i++)
            {
                if (Random.value >= J.F(J.Get(drop, "chance"), kind)) continue;
                int lv = Mathf.Clamp(lv0 + (int)(Random.value * (lv1 - lv0 + 1)), lv0, lv1);
                var lines = J.L(PickGroup(groups, J.Get(drop, "weights")));
                if (lines.Count == 0) continue;
                var line = J.L(lines[Mathf.Min((int)(Random.value * lines.Count), lines.Count - 1)]);
                if (lv < 1 || lv > line.Count) continue;
                string k = J.S(line[lv - 1]);
                if (k != "" && Items.Has(k)) o.Add(k);
            }
            return o;
        }

        static object PickGroup(Dictionary<string, object> groups, object weights)
        {
            float total = 0f;
            foreach (var g in groups) total += J.F(weights, g.Key);
            float x = Random.value * total, acc = 0f;
            object last = null;
            foreach (var g in groups)
            {
                last = g.Value;
                acc += J.F(weights, g.Key);
                if (x < acc) return g.Value;
            }
            return last;
        }
    }

    /// <summary>
    /// An item lying on the ground after a kill (pc/scripts/world/drop.gd):
    /// taken by walking over it or clicking it, gone after a minute.
    /// </summary>
    public class Drop : MonoBehaviour
    {
        public static readonly List<Drop> All = new List<Drop>();
        const float Life = 60f, Reach = 1.1f;
        public string Key = "";
        public int N = 1;
        public string Title = "";
        public Color Colour = Color.white;
        public bool Claimed;                // a pet is on its way to it
        float age, fullNoteAt = -99f;
        Transform sack;
        Material glow;
        static Mesh sackMesh, ringMesh;
        static Material sackMat;

        public static Drop Spawn(string key, int n, Vector3 at)
        {
            if (sackMesh == null)
            {
                sackMesh = Shapes.Lathe(new[]
                {
                    new Vector2(0f, 0f), new Vector2(0.17f, 0.01f), new Vector2(0.25f, 0.1f), new Vector2(0.23f, 0.22f),
                    new Vector2(0.11f, 0.31f), new Vector2(0.08f, 0.35f), new Vector2(0.14f, 0.42f), new Vector2(0f, 0.4f),
                });
                ringMesh = Shapes.Quad(1.5f);
                sackMat = new Material(G.Shader("JadeTriplanar")) { name = "sack" };
                sackMat.mainTexture = Texture2D.whiteTexture;
                sackMat.SetColor("_Color", new Color(0.62f, 0.45f, 0.26f));
                sackMat.SetFloat("_Cull", 0f);
            }
            var go = new GameObject("Drop_" + key);
            go.layer = G.ActorLayer;
            go.transform.position = G.OnGround(at);
            var d = go.AddComponent<Drop>();
            d.Key = key;
            d.N = n;
            d.Title = Items.Name(key) + (n > 1 ? " ×" + n : "");
            d.Colour = Items.RarityColour(key);
            var s = Shapes.Object("Sack", sackMesh, sackMat, go.transform, go.transform.position);
            s.layer = G.ActorLayer;
            s.GetComponent<MeshRenderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
            d.sack = s.transform;
            d.glow = Shapes.Glow(d.Colour, true, true);
            Shapes.Object("Ring", ringMesh, d.glow, go.transform, go.transform.position + Vector3.up * 0.07f);
            var col = go.AddComponent<SphereCollider>();
            col.isTrigger = true;           // a click finds it, feet do not stumble on it
            col.center = new Vector3(0f, 0.3f, 0f);
            col.radius = 0.6f;
            All.Add(d);
            return d;
        }

        void Update()
        {
            age += Time.deltaTime;
            if (age > Life && !Online.Active)
            {
                Destroy(gameObject);
                return;
            }
            glow.SetFloat("_Spin", age * 1.5f);
            glow.SetFloat("_Power", (age > Life - 6f ? 0.5f + 0.5f * Mathf.Sin(age * 10f) : 1f) * (0.8f + 0.2f * Mathf.Sin(age * 3f)));
            float pop = Mathf.Clamp01(age * 4f);
            sack.localScale = Vector3.one * (0.4f + 0.6f * pop);
            var p = Player.Me;
            if (p == null || !p.Alive || p.Travelling || Online.Active) return;      // online, the server hands it over
            Vector3 d = p.transform.position - transform.position;
            d.y = 0f;
            if (d.magnitude <= Reach) Take(p);
        }

        void Take(Player p)
        {
            int left = Items.Add(Key, N);
            if (left >= N)
            {
                if (Time.time - fullNoteAt > 3f)
                {
                    fullNoteAt = Time.time;
                    Hud.Log("Your bag is full.");
                }
                return;
            }
            Hud.Log("Picked up " + Items.Name(Key) + (N - left > 1 ? " ×" + (N - left) : "") + ".");
            Sfx.Play("coin", 0.45f);
            N = left;
            if (N <= 0) Destroy(gameObject);
            else Title = Items.Name(Key) + (N > 1 ? " ×" + N : "");
        }

        /// <summary>A pet brings it to its owner's bag. True when something was taken.</summary>
        public bool Collect(string by)
        {
            int left = Items.Add(Key, N);
            if (left >= N) return false;
            Hud.Log(by + " picked up " + Items.Name(Key) + (N - left > 1 ? " ×" + (N - left) : "") + ".");
            Sfx.Play("coin", 0.35f);
            N = left;
            if (N <= 0)
            {
                All.Remove(this);
                Destroy(gameObject);
            }
            else Title = Items.Name(Key) + (N > 1 ? " ×" + N : "");
            return true;
        }

        void OnDestroy()
        {
            All.Remove(this);
            if (glow != null) Destroy(glow);
        }
    }
}
