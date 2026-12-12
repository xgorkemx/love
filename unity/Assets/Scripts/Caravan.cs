using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The caravan trade between Dunhuang and Constantinople. A caravan master
    /// in each city sells that city's goods; they are loaded on a pack camel
    /// (not in the bag) and are worth far more at the other end of the road.
    /// A loaded caravan cannot use the teleporter: it walks, and on the road
    /// between the cities raiders come for it. Whoever falls with a load loses
    /// half of it. The profit brought home raises the trader's rank, and the
    /// rank the number of crates the camel may carry.
    /// These are this client's own rules (it plays alone); a game server knows
    /// nothing of them, so the caravan masters do not trade while online.
    /// </summary>
    public static class Caravan
    {
        public class Good
        {
            public string Id, Name, Home, Desc;
            public int Buy, Sell;
            public Color Colour;
        }

        public static readonly List<Good> Goods = new List<Good>
        {
            new Good { Id = "tea", Name = "Tea Bricks", Home = "dunhuang", Buy = 150, Sell = 240, Colour = new Color(0.45f, 0.36f, 0.2f), Desc = "Pressed tea from the southern hills. Cheap, and it always sells." },
            new Good { Id = "silk", Name = "Silk Bolts", Home = "dunhuang", Buy = 400, Sell = 650, Colour = new Color(0.86f, 0.3f, 0.36f), Desc = "Dyed silk, the reason the road exists." },
            new Good { Id = "porcelain", Name = "Porcelain", Home = "dunhuang", Buy = 620, Sell = 1010, Colour = new Color(0.82f, 0.9f, 0.98f), Desc = "Blue-and-white ware packed in straw." },
            new Good { Id = "jade", Name = "Jade Carvings", Home = "dunhuang", Buy = 900, Sell = 1500, Colour = new Color(0.35f, 0.8f, 0.55f), Desc = "Small, heavy and worth a house in the west." },
            new Good { Id = "wool", Name = "Dyed Wool", Home = "constantinople", Buy = 160, Sell = 255, Colour = new Color(0.55f, 0.35f, 0.7f), Desc = "Purple wool from the city's dyers. Cheap, and it always sells." },
            new Good { Id = "glass", Name = "Glassware", Home = "constantinople", Buy = 430, Sell = 700, Colour = new Color(0.5f, 0.85f, 0.9f), Desc = "Blown glass, clear as water." },
            new Good { Id = "spice", Name = "Spices", Home = "constantinople", Buy = 640, Sell = 1040, Colour = new Color(0.9f, 0.55f, 0.2f), Desc = "Saffron, pepper and cinnamon from the harbour." },
            new Good { Id = "amber", Name = "Amber", Home = "constantinople", Buy = 880, Sell = 1470, Colour = new Color(1f, 0.72f, 0.22f), Desc = "Northern gold, prized by the jade carvers." },
        };

        public static readonly string[] RankNames = { "Porter", "Trader", "Merchant", "Caravan Master", "Lord of the Road" };
        public static readonly int[] RankProfit = { 0, 20000, 80000, 250000, 700000 };
        public static readonly int[] RankCrates = { 10, 14, 18, 24, 30 };
        public const float BackPart = 0.8f;             // what the city of origin gives back for its own goods
        public const float LostPart = 0.5f;             // the share of the load lost with a fall
        public const float AmbushMin = 170f, AmbushMax = 260f;   // metres of road between two ambushes

        public static readonly Dictionary<string, int> Cargo = new Dictionary<string, int>();
        public static long Profit;                      // all the profit ever brought home
        public static int Runs, LostCrates, Ambushes;
        public static int Version;

        static float walked, nextAmbush = 200f;
        static Vector3 lastPos;
        static bool hasLast;
        static readonly List<Monster> raiders = new List<Monster>();
        static Transform raiderRoot;
        static PackCamel camel;

        public static Good Get(string id) => Goods.Find(g => g.Id == id);
        public static int Count(string id) => Cargo.TryGetValue(id, out int n) ? n : 0;
        public static int Rank
        {
            get
            {
                int r = 0;
                for (int i = 0; i < RankProfit.Length; i++) if (Profit >= RankProfit[i]) r = i;
                return r;
            }
        }
        public static int Capacity => RankCrates[Rank];
        public static int Load
        {
            get
            {
                int n = 0;
                foreach (var kv in Cargo) n += kv.Value;
                return n;
            }
        }
        public static bool Loaded => Load > 0;
        public static int RaidersAlive => raiders.FindAll(m => m != null && m.Alive).Count;
        public static IEnumerable<Monster> Raiders => raiders;
        public static PackCamel Camel => camel;

        public static string CityName(string city) => city == "constantinople" ? "Constantinople" : "Dunhuang";
        public static string Other(string city) => city == "constantinople" ? "dunhuang" : "constantinople";

        /// <summary>The city whose walls stand round a point of the world ("" out in the country).</summary>
        public static string CityAt(Vector3 pos)
        {
            if (Mathf.Abs(pos.x) < 140f && Mathf.Abs(pos.z) < 140f) return "dunhuang";
            if (Mathf.Abs(pos.x + 1270f) < 132f && Mathf.Abs(pos.z) < 132f) return "constantinople";
            return "";
        }

        /// <summary>What one crate of a good fetches in a city: its price abroad, or most of its cost back at home.</summary>
        public static int PriceIn(Good g, string city) => city == g.Home ? Mathf.RoundToInt(g.Buy * BackPart) : g.Sell;

        /// <summary>What the whole load fetches in a city.</summary>
        public static int Worth(string city)
        {
            int n = 0;
            foreach (var kv in Cargo)
            {
                var g = Get(kv.Key);
                if (g != null) n += PriceIn(g, city) * kv.Value;
            }
            return n;
        }

        /// <summary>The city the load is bound for: the one where it is worth more.</summary>
        public static string Bound => Worth("constantinople") >= Worth("dunhuang") ? "constantinople" : "dunhuang";

        /// <summary>Load `n` crates of a good at its home city's caravan master. Returns "" or why not.</summary>
        public static string Buy(Player p, string city, string id, int n)
        {
            var g = Get(id);
            if (g == null || n <= 0) return "Nothing chosen.";
            if (g.Home != city) return g.Name + " is not sold here.";
            if (Load + n > Capacity) return "The camel carries " + Capacity + " crates at your rank (" + RankNames[Rank] + ").";
            long cost = (long)g.Buy * n;
            if (p.Gold < cost) return "Not enough gold (need " + Economy.Fmt((int)cost) + ").";
            p.Gold -= (int)cost;
            Cargo[id] = Count(id) + n;
            Version++;
            return "";
        }

        /// <summary>Sell `n` crates of a good in a city. Returns "" or why not; the gold it made in `got`.</summary>
        public static string Sell(Player p, string city, string id, int n, out int got)
        {
            got = 0;
            var g = Get(id);
            int have = Count(id);
            if (g == null || n <= 0 || have <= 0) return "Nothing to sell.";
            n = Mathf.Min(n, have);
            got = PriceIn(g, city) * n;
            p.Gold = (int)System.Math.Min((long)p.Gold + got, int.MaxValue);
            if (have - n <= 0) Cargo.Remove(id);
            else Cargo[id] = have - n;
            // profit counts towards the rank only for goods brought across the road
            if (city != g.Home) Profit += (long)(g.Sell - g.Buy) * n;
            Version++;
            return "";
        }

        /// <summary>Sell the whole load in a city; the gold it made.</summary>
        public static int SellAll(Player p, string city)
        {
            int total = 0;
            bool abroad = false;
            int before = Rank;
            foreach (string id in new List<string>(Cargo.Keys))
            {
                var g = Get(id);
                if (g != null && g.Home != city) abroad = true;
                Sell(p, city, id, Count(id), out int got);
                total += got;
            }
            if (abroad) Runs++;
            if (Rank > before) Hud.Log("Caravan rank: " + RankNames[Rank] + ". The camel now carries " + Capacity + " crates.");
            return total;
        }

        /// <summary>The trader fell: the raiders make off with half the load (rounded up).</summary>
        public static void OnDeath(Player p)
        {
            if (!Loaded) return;
            int lose = Mathf.CeilToInt(Load * LostPart), lost = 0;
            var ids = new List<string>(Cargo.Keys);
            ids.Sort((a, b) => Get(b).Sell.CompareTo(Get(a).Sell));     // the dearest crates go first
            foreach (string id in ids)
            {
                int take = Mathf.Min(lose - lost, Count(id));
                if (take <= 0) continue;
                if (Count(id) - take <= 0) Cargo.Remove(id);
                else Cargo[id] = Count(id) - take;
                lost += take;
            }
            LostCrates += lost;
            Version++;
            Hud.Log("The raiders make off with " + lost + " crate" + (lost == 1 ? "" : "s") + " of your caravan.");
            ClearRaiders();
        }

        static void ClearRaiders()
        {
            foreach (var m in raiders) if (m != null) Object.Destroy(m.gameObject);
            raiders.Clear();
        }

        /// <summary>The raiders of the stretch of road at `pos` (in the Godot world's x).</summary>
        public static string[] RaiderKinds(Vector3 pos)
        {
            float x = -pos.x;
            if (x < 500f) return new[] { "bandit", "bandit", "banditArcher" };
            if (x < 1150f) return new[] { "mineRaider", "marauder", "marauderArcher" };
            return new[] { "corsair", "corsair", "corsairGunner" };
        }

        /// <summary>Raiders fall on the caravan now, ahead of the trader. Returns how many came.</summary>
        public static int Ambush(Player p)
        {
            if (raiderRoot == null) raiderRoot = new GameObject("CaravanRaiders").transform;
            string[] kinds = RaiderKinds(p.transform.position);
            int n = 2 + (Load * 2 >= Capacity ? 1 : 0) + (Rank >= 3 ? 1 : 0);
            Vector3 fwd = p.transform.forward;
            fwd.y = 0f;
            if (fwd.sqrMagnitude < 0.01f) fwd = Vector3.forward;
            fwd.Normalize();
            int came = 0;
            for (int i = 0; i < n; i++)
            {
                float ang = (i - (n - 1) * 0.5f) * 22f;
                Vector3 at = p.transform.position + Quaternion.Euler(0f, ang, 0f) * fwd * (15f + (i % 2) * 3f);
                string key = kinds[i % kinds.Length];
                int level = Mathf.Clamp(p.Level - Random.Range(0, 3), 3, p.MaxLevel);
                var spawn = new Dictionary<string, object>
                {
                    { "k", key }, { "lv", (double)level },
                    { "p", new List<object> { (double)(-at.x), (double)at.y, (double)at.z } },
                };
                var m = Monster.Create(spawn, raiderRoot);
                if (m == null) continue;
                m.Temporary = true;
                m.Provoke();
                raiders.Add(m);
                came++;
            }
            if (came > 0)
            {
                Ambushes++;
                Hud.Log("Raiders! " + came + " of them come for the caravan.");
                Sfx.Play("ui_click", 0.9f);
            }
            return came;
        }

        /// <summary>Every frame: the road walked with a load, the ambushes on it, the camel behind the trader.</summary>
        public static void Tick(Player p, float dt)
        {
            raiders.RemoveAll(m => m == null);
            if (Online.Active)
            {
                if (camel != null) Object.Destroy(camel.gameObject);
                return;
            }
            // the camel walks behind whoever has a load
            if (Loaded && camel == null) camel = PackCamel.Create(p);
            else if (!Loaded && camel != null)
            {
                Object.Destroy(camel.gameObject);
                camel = null;
            }
            Vector3 pos = p.transform.position;
            if (!Loaded || !p.Alive || p.Travelling)
            {
                hasLast = false;
                // raiders left with nothing to rob go their way
                if (!Loaded && raiders.Count > 0 && RaidersAlive == 0) raiders.Clear();
                foreach (var m in raiders)
                    if (m != null && m.Alive && !Loaded && (m.transform.position - pos).magnitude > 60f) Object.Destroy(m.gameObject);
                return;
            }
            if (hasLast)
            {
                Vector3 d = pos - lastPos;
                d.y = 0f;
                // a jump across the map (a fall, a new start) is not road walked
                if (d.magnitude < 30f && CityAt(pos) == "") walked += d.magnitude;
            }
            lastPos = pos;
            hasLast = true;
            foreach (var m in raiders)
                if (m != null && (m.transform.position - pos).magnitude > 90f) Object.Destroy(m.gameObject);
            if (walked >= nextAmbush && CityAt(pos) == "" && RaidersAlive == 0)
            {
                walked = 0f;
                nextAmbush = Random.Range(AmbushMin, AmbushMax);
                Ambush(p);
            }
        }

        public static void Reset()
        {
            Cargo.Clear();
            Profit = 0;
            Runs = LostCrates = Ambushes = 0;
            walked = 0f;
            nextAmbush = 200f;
            hasLast = false;
            ClearRaiders();
            if (camel != null) Object.Destroy(camel.gameObject);
            camel = null;
            Version++;
        }

        public static string ToJson()
        {
            var sb = new StringBuilder("{\"profit\":").Append(Profit).Append(",\"runs\":").Append(Runs).Append(",\"lost\":").Append(LostCrates).Append(",\"cargo\":{");
            bool first = true;
            foreach (var kv in Cargo)
            {
                sb.Append(first ? "" : ",").Append('"').Append(kv.Key).Append("\":").Append(kv.Value);
                first = false;
            }
            return sb.Append("}}").ToString();
        }

        public static void FromSave(object o)
        {
            Reset();
            if (o == null) return;
            Profit = J.Get(o, "profit") is double profit && profit > 0 ? (long)System.Math.Round(profit) : 0;
            Runs = Mathf.Max(0, J.I(o, "runs"));
            LostCrates = Mathf.Max(0, J.I(o, "lost"));
            foreach (var kv in J.D(J.Get(o, "cargo")))
            {
                int n = J.I(kv.Value);
                if (Get(kv.Key) != null && n > 0) Cargo[kv.Key] = n;
            }
            // no more than the rank's camel carries
            int over = Load - Capacity;
            foreach (string id in new List<string>(Cargo.Keys))
            {
                if (over <= 0) break;
                int take = Mathf.Min(over, Cargo[id]);
                if (Cargo[id] - take <= 0) Cargo.Remove(id);
                else Cargo[id] -= take;
                over -= take;
            }
            Version++;
        }
    }

    /// <summary>The pack camel that carries the load: it follows the trader a few steps behind, crates on its back.</summary>
    public class PackCamel : MonoBehaviour
    {
        const string Model = "mounts/bactrian_camel.glb";
        Player owner;
        AnimPlayer anim;
        string gait = "";
        float speed;
        int shownLoad = -1;
        Transform crates;
        public int Crates => crates != null ? crates.childCount : 0;
        public bool HasModel { get; private set; }

        public static PackCamel Create(Player p)
        {
            var go = new GameObject("PackCamel");
            var c = go.AddComponent<PackCamel>();
            c.owner = p;
            go.transform.position = G.OnGround(p.transform.position - p.transform.forward * 3f + p.transform.right * 1.4f);
            go.transform.rotation = p.transform.rotation;
            var prefab = G.Prefab(Model);
            if (prefab != null)
            {
                var model = Instantiate(prefab, go.transform, false);
                model.transform.localScale = prefab.transform.localScale * 1.05f;
                c.anim = model.AddComponent<AnimPlayer>();
                c.anim.Setup(G.Clips(Model));
                c.anim.Play("Idle");
                c.HasModel = true;
            }
            c.crates = new GameObject("Crates").transform;
            c.crates.SetParent(go.transform, false);
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = G.ActorLayer;
            return c;
        }

        /// <summary>The load on the back: a crate for every few crates carried, in the colours of the goods.</summary>
        void Pack()
        {
            shownLoad = Caravan.Version;
            for (int i = crates.childCount - 1; i >= 0; i--) Destroy(crates.GetChild(i).gameObject);
            var colours = new List<Color>();
            foreach (var kv in Caravan.Cargo)
            {
                var g = Caravan.Get(kv.Key);
                for (int i = 0; i < Mathf.CeilToInt(kv.Value / 5f) && g != null; i++) colours.Add(g.Colour);
            }
            for (int i = 0; i < colours.Count && i < 6; i++)
            {
                var box = GameObject.CreatePrimitive(PrimitiveType.Cube);
                Destroy(box.GetComponent<Collider>());
                box.name = "Crate";
                box.transform.SetParent(crates, false);
                // three a side, hung over the back between the humps
                float side = i % 2 == 0 ? -1f : 1f;
                int row = i / 2;
                box.transform.localPosition = new Vector3(side * 0.42f, 1.42f - row * 0.02f, 0.28f - row * 0.5f);
                box.transform.localRotation = Quaternion.Euler(0f, 0f, side * -8f);
                box.transform.localScale = new Vector3(0.4f, 0.42f, 0.46f);
                var mat = new Material(G.Shader("JadeCharacter")) { name = "crate" };
                mat.SetColor("_Color", Color.Lerp(colours[i], new Color(0.45f, 0.33f, 0.2f), 0.45f));
                mat.SetFloat("_Spec", 0.05f);
                mat.SetFloat("_Rim", 0.05f);
                box.GetComponent<Renderer>().sharedMaterial = mat;
                box.layer = G.ActorLayer;
            }
        }

        void Update()
        {
            if (owner == null) { Destroy(gameObject); return; }
            if (shownLoad != Caravan.Version) Pack();
            float dt = Time.deltaTime;
            Vector3 want = owner.transform.position - owner.transform.forward * 3.2f + owner.transform.right * 1.5f;
            Vector3 d = want - transform.position;
            d.y = 0f;
            float dist = d.magnitude;
            // left far behind (a fall, a new start): it is led up again
            if (dist > 45f)
            {
                transform.position = G.OnGround(want);
                dist = 0f;
            }
            float target = dist < 0.6f ? 0f : Mathf.Clamp(dist * 1.6f, 1.2f, 12f);
            speed = Mathf.MoveTowards(speed, target, dt * 14f);
            if (speed > 0.05f && dist > 0.05f)
            {
                Vector3 step = d / dist * Mathf.Min(speed * dt, dist);
                transform.position = G.OnGround(transform.position + step);
                transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(d / dist), Mathf.Clamp01(dt * 6f));
            }
            if (anim == null) return;
            string g = speed < 0.3f ? "Idle" : speed < 4f ? "Walk" : "Run";
            if (g != gait)
            {
                gait = g;
                anim.Play(g, true, 0.25f);
            }
        }
    }
}
