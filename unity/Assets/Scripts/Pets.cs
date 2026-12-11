using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace Jade
{
    /// <summary>One animal of the game: a pet that collects, a pet that fights, or a mount.</summary>
    public class PetDef
    {
        public string Id = "", Name = "", Kind = "", Desc = "", Model = "";
        public int Price;
        public float Scale = 1f, H = 0.5f;
        // one that collects
        public float Range = 14f, Speed = 9f;
        public string Prefer = "";
        // one that fights
        public float Mult = 0.4f, Cd = 1.5f, Crit = 0.05f, Finisher;
        public string StatusType = "";
        public float StatusCh, StatusDur, StatusDps, StatusPct;
        public string[] Acts = new string[0];
        // a mount
        public float MountSpeed, WalkV = 1.8f, RunV = 9.5f, Girth = 0.3f, SeatUp, SeatFwd;
        public Vector3 Seat;
    }

    /// <summary>
    /// The pets and mounts (pc/scripts/logic/item_mall.gd PETS, pet_growth.gd,
    /// baked by tools/unity/bake_pets.py): which ones the character owns, which
    /// are out, and how far the fighting ones have grown. One of each kind can
    /// be out at a time. A fighting pet gains the experience its owner gains
    /// from a kill while it is out, and is never above its owner's level.
    /// </summary>
    public static class Pets
    {
        public static readonly List<PetDef> All = new List<PetDef>();
        public static readonly HashSet<string> Owned = new HashSet<string>();
        public static readonly Dictionary<string, string> Out = new Dictionary<string, string>();      // kind -> id
        public static readonly string[] Kinds = { "pickup", "attack", "mount" };
        public static int Version;
        public static float SeatUp = 0.07f, SeatBack = 0.12f;
        static readonly Dictionary<string, PetDef> byId = new Dictionary<string, PetDef>();
        static readonly Dictionary<string, int[]> grown = new Dictionary<string, int[]>();              // id -> {level, exp}
        static float sizeMin = 0.6f, sizeMax = 1.25f, powerMin = 0.55f, powerMax = 1.3f, cdMin = 1.2f, cdMax = 0.8f, critBonus = 0.06f, effectMin = 0.6f, effectMax = 1.2f;
        static int applied = -1;
        public static readonly Color Green = new Color(0.6f, 0.95f, 0.7f);

        public static void Load()
        {
            All.Clear();
            byId.Clear();
            string path = System.IO.Path.Combine(Application.streamingAssetsPath, "world", "pets.json");
            if (!System.IO.File.Exists(path)) return;
            object d = MiniJson.Parse(System.IO.File.ReadAllText(path));
            object g = J.Get(d, "growth");
            sizeMin = J.F(g, "size_min", sizeMin);
            sizeMax = J.F(g, "size_max", sizeMax);
            powerMin = J.F(g, "power_min", powerMin);
            powerMax = J.F(g, "power_max", powerMax);
            cdMin = J.F(g, "cd_min_lv", cdMin);
            cdMax = J.F(g, "cd_max_lv", cdMax);
            critBonus = J.F(g, "crit_bonus", critBonus);
            effectMin = J.F(g, "effect_min", effectMin);
            effectMax = J.F(g, "effect_max", effectMax);
            SeatUp = J.F(d, "seat_up", SeatUp);
            SeatBack = J.F(d, "seat_back", SeatBack);
            foreach (object e in J.L(J.Get(d, "pets")))
            {
                var p = new PetDef
                {
                    Id = J.S(e, "id"), Name = J.S(e, "name"), Kind = J.S(e, "kind"), Desc = J.S(e, "desc"), Model = J.S(e, "model"),
                    Price = J.I(e, "price"), Scale = J.F(e, "scale", 1f), H = J.F(e, "h", 0.5f),
                };
                if (p.Kind == "pickup")
                {
                    p.Range = J.F(e, "range", 14f);
                    p.Speed = J.F(e, "speed", 9f);
                    p.Prefer = J.S(e, "prefer");
                }
                else if (p.Kind == "attack")
                {
                    p.Mult = J.F(e, "mult", 0.4f);
                    p.Cd = J.F(e, "cd", 1.5f);
                    p.Crit = J.F(e, "crit", 0.05f);
                    p.Finisher = J.F(e, "finisher");
                    object st = J.Get(e, "status");
                    if (st != null)
                    {
                        p.StatusType = J.S(st, "type");
                        p.StatusCh = J.F(st, "ch");
                        p.StatusDur = J.F(st, "dur");
                        p.StatusDps = J.F(st, "dps_mult");
                        p.StatusPct = J.F(st, "pct");
                    }
                    var acts = new List<string>();
                    foreach (object a in J.L(J.Get(e, "acts"))) acts.Add(J.S(a));
                    p.Acts = acts.ToArray();
                }
                else
                {
                    p.MountSpeed = J.F(e, "speed");
                    p.WalkV = J.F(e, "walk_v", 1.8f);
                    p.RunV = J.F(e, "run_v", 9.5f);
                    p.Girth = J.F(e, "girth", 0.3f);
                    var s = J.L(J.Get(e, "seat"));
                    if (s.Count >= 3) p.Seat = new Vector3(J.F(s[0]), J.F(s[1]), J.F(s[2]));
                    var adj = J.L(J.Get(e, "seat_adj"));
                    if (adj.Count >= 2)
                    {
                        p.SeatUp = J.F(adj[0]);
                        p.SeatFwd = J.F(adj[1]);
                    }
                }
                All.Add(p);
                byId[p.Id] = p;
            }
            RegisterItems();
        }

        public static PetDef Get(string id) => id != null && byId.TryGetValue(id, out var p) ? p : null;

        public static List<PetDef> Of(string kind) => All.FindAll(p => p.Kind == kind);

        public static string KindLabel(string kind) => kind == "pickup" ? "Collectors" : kind == "attack" ? "Fighters" : "Mounts";

        public static void Reset()
        {
            Owned.Clear();
            Out.Clear();
            grown.Clear();
            Version++;
        }

        public static string OutOf(string kind) => Out.TryGetValue(kind, out string id) ? id : "";
        public static bool IsOut(string id) => Get(id) != null && OutOf(Get(id).Kind) == id;
        public static PetDef Mount => Get(OutOf("mount"));
        public static float MountSpeed => Mount != null ? Mount.MountSpeed : 0f;

        // ------------------------------------------------------------ buying and calling

        /// <summary>Buy an animal with gold. Returns "" or why not.</summary>
        public static string Buy(Player p, string id)
        {
            var d = Get(id);
            if (d == null) return "There is no such animal.";
            if (Owned.Contains(id)) return d.Name + " is already yours.";
            if (p.Gold < d.Price) return "Not enough gold: " + d.Name + " costs " + Economy.Fmt(d.Price) + ".";
            if (Items.FreeSlots() == 0) return BagFull;
            p.Gold -= d.Price;
            Take(id);
            return "";
        }

        // ------------------------------------------------------------ the summon item in the bag

        public const string BagFull = "Your bag is full. Free a slot first.";
        public static string ItemOf(string id) => "summon_" + id;
        /// <summary>The animal a bag item calls ("" for anything else).</summary>
        public static string OfItem(string key) => J.S(Items.Item(key), "pet");

        /// <summary>
        /// Every animal has an item of its own: bought, it lies in the bag, and
        /// a double click on it calls the animal or sends it back.  It cannot
        /// be sold, and one that goes missing is put back when the game loads.
        /// </summary>
        public static void RegisterItems()
        {
            foreach (var d in All)
                Items.Register(ItemOf(d.Id), new Dictionary<string, object>
                {
                    { "kind", "pet" }, { "name", d.Name }, { "pet", d.Id }, { "nosell", true }, { "rarity", d.Kind == "mount" ? "epic" : "rare" },
                    { "desc", d.Desc + "\n" + (d.Kind == "mount" ? "Double-click: mount or dismount." : "Double-click: call it or send it back.") },
                });
        }

        /// <summary>The animal becomes the player's, and its summon item goes into the bag.</summary>
        public static void Take(string id)
        {
            Owned.Add(id);
            Items.Add(ItemOf(id));
            Version++;
        }

        /// <summary>A summon item in the bag for every owned animal that has none (older saves). Returns how many were added.</summary>
        public static int StockBag()
        {
            int added = 0;
            foreach (string id in Owned)
                if (Items.Has(ItemOf(id)) && Items.Count(ItemOf(id)) == 0 && Items.Add(ItemOf(id)) == 0) added++;
            return added;
        }

        static readonly Dictionary<string, Texture2D> itemPics = new Dictionary<string, Texture2D>();

        /// <summary>The picture of an animal's summon item: the animal itself, photographed once.</summary>
        public static Texture2D ItemPicture(string key)
        {
            if (itemPics.TryGetValue(key, out var t)) return t;
            wanted.Add(key);         // taken in Tick: a camera is not rendered in the middle of drawing the windows
            return null;
        }

        static readonly HashSet<string> wanted = new HashSet<string>();

        static void TakePictures()
        {
            if (wanted.Count == 0) return;
            string key = null;
            foreach (string k in wanted) { key = k; break; }
            wanted.Remove(key);
            Texture2D t = null;
            var d = Get(OfItem(key));
            var rt = d != null ? PetUi.Picture(d, 128) : null;
            if (rt != null)
            {
                var old = RenderTexture.active;
                RenderTexture.active = rt;
                t = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false) { name = "PetItem_" + d.Id };
                t.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
                t.Apply();
                RenderTexture.active = old;
                rt.Release();
                Object.Destroy(rt);
            }
            itemPics[key] = t;
        }

        /// <summary>Call an animal out, or send away the one that is out. Returns "" or why not.</summary>
        public static string Toggle(Player p, string id)
        {
            var d = Get(id);
            if (d == null || !Owned.Contains(id)) return "That animal is not yours.";
            if (IsOut(id))
            {
                Out.Remove(d.Kind);
                Version++;
                return "";
            }
            if (!p.Alive) return "You cannot call it now.";
            if (p.Travelling) return "Not while the gate is opening.";
            if (d.Kind == "mount" && p.Busy) return "Not in the middle of a skill.";
            Out[d.Kind] = id;
            Version++;
            return "";
        }

        /// <summary>Off the mount (to fight, or fallen). True when the character was riding.</summary>
        public static bool Dismount()
        {
            if (!Out.Remove("mount")) return false;
            Version++;
            return true;
        }

        // ------------------------------------------------------------ growing

        public static int Level(string id) => grown.TryGetValue(id, out var r) ? Mathf.Max(1, r[0]) : 1;
        public static int ExpOf(string id) => grown.TryGetValue(id, out var r) ? Mathf.Max(0, r[1]) : 0;
        public static bool Grows(string id) => Get(id) != null && Get(id).Kind == "attack";
        public static int ExpToNext(int lv) => Mathf.RoundToInt(100f * Mathf.Pow(lv, 1.85f));
        public static int MaxLevel(int ownerLevel, int cap) => Mathf.Clamp(ownerLevel, 1, Mathf.Max(1, cap));

        /// <summary>
        /// Experience for a fighting pet; it cannot pass `limit`, where its
        /// experience stops one short of the next level (so it levels as soon
        /// as its owner does). Returns the levels gained.
        /// </summary>
        public static int Grant(string id, int amount, int limit)
        {
            if (amount <= 0 || !Grows(id)) return 0;
            int lv = Level(id), xp = ExpOf(id) + amount, ups = 0;
            while (lv < limit && xp >= ExpToNext(lv))
            {
                xp -= ExpToNext(lv);
                lv++;
                ups++;
            }
            if (lv >= limit) xp = Mathf.Min(xp, ExpToNext(lv) - 1);
            grown[id] = new[] { lv, xp };
            if (ups > 0) Version++;
            return ups;
        }

        public static void SetLevel(string id, int lv, int exp = 0)
        {
            grown[id] = new[] { Mathf.Max(1, lv), Mathf.Max(0, exp) };
            Version++;
        }

        public static float Growth(int lv, int cap) => cap <= 1 ? 1f : Mathf.Clamp01((lv - 1) / (float)(cap - 1));
        public static float Size(int lv, int cap) => Mathf.Lerp(sizeMin, sizeMax, Growth(lv, cap));
        public static float Power(int lv, int cap) => Mathf.Lerp(powerMin, powerMax, Growth(lv, cap));
        public static float Cooldown(float cd, int lv, int cap) => cd * Mathf.Lerp(cdMin, cdMax, Growth(lv, cap));
        public static float CritAt(float crit, int lv, int cap) => crit + critBonus * Growth(lv, cap);
        public static float EffectChance(float ch, int lv, int cap) => Mathf.Clamp(ch * Mathf.Lerp(effectMin, effectMax, Growth(lv, cap)), 0f, 100f);

        /// <summary>The share of its owner's attack one bite is worth, at the pet's level and the monster's health.</summary>
        public static float BiteMult(PetDef d, int lv, int cap, float healthPart) =>
            d.Mult * Power(lv, cap) * (healthPart < 0.5f ? 1f + d.Finisher : 1f);

        /// <summary>The owner gained experience from a kill: the fighting pet that is out grows with it.</summary>
        public static void OnOwnerExp(Player p, int amount)
        {
            string id = OutOf("attack");
            if (id == "") return;
            int ups = Grant(id, amount, MaxLevel(p.Level, p.MaxLevel));
            if (ups <= 0) return;
            Hud.Log(Get(id).Name + " grew to level " + Level(id) + ".");
            foreach (var a in PetActor.All)
                if (a.Def.Id == id) a.Grew();
        }

        // ------------------------------------------------------------ in the world

        /// <summary>The animals in the world are the ones that are out (called every frame; cheap when nothing changed).</summary>
        public static void Tick(Player p)
        {
            TakePictures();
            if (applied == Version && (MountActor.Me != null) == (OutOf("mount") != "")) return;
            applied = Version;
            for (int i = PetActor.All.Count - 1; i >= 0; i--)
            {
                var a = PetActor.All[i];
                if (!IsOut(a.Def.Id)) a.SendAway();
            }
            foreach (string kind in new[] { "pickup", "attack" })
            {
                var d = Get(OutOf(kind));
                if (d != null && !PetActor.All.Exists(a => a.Def == d)) PetActor.Create(p, d);
            }
            var m = Mount;
            if (MountActor.Me != null && MountActor.Me.Def != m) MountActor.Me.Release(p);
            if (m != null && MountActor.Me == null) MountActor.Create(p, m);
        }

        /// <summary>What a pet that collects thinks of a drop `dist` metres from its owner (lower is first; infinity: not for it).</summary>
        public static float PickScore(PetDef d, float dist, string key, int n)
        {
            if (dist >= d.Range) return float.PositiveInfinity;
            if (d.Prefer == "items" && Alchemy.Category(key) != "") return dist - 1000f;
            if (d.Prefer == "gold") return dist * 0.001f - Economy.SellPrice(key) * n;
            return dist;
        }

        // ------------------------------------------------------------ the saved file

        public static string ToJson()
        {
            var sb = new StringBuilder("{\"owned\":[");
            bool first = true;
            foreach (var d in All)
            {
                if (!Owned.Contains(d.Id)) continue;
                sb.Append(first ? "" : ",").Append('"').Append(d.Id).Append('"');
                first = false;
            }
            sb.Append("],\"out\":{");
            first = true;
            foreach (string kind in Kinds)
            {
                if (OutOf(kind) == "") continue;
                sb.Append(first ? "" : ",").Append('"').Append(kind).Append("\":\"").Append(OutOf(kind)).Append('"');
                first = false;
            }
            sb.Append("},\"lv\":{");
            first = true;
            foreach (var d in All)
            {
                if (!grown.TryGetValue(d.Id, out var r)) continue;
                sb.Append(first ? "" : ",").Append('"').Append(d.Id).Append("\":[").Append(r[0]).Append(',').Append(r[1]).Append(']');
                first = false;
            }
            return sb.Append("}}").ToString();
        }

        /// <summary>Read back; only animals that exist, out only when owned, levels never above the owner's.</summary>
        public static void FromSave(object o, int ownerLevel, int cap)
        {
            Reset();
            if (o == null) return;
            foreach (object e in J.L(J.Get(o, "owned")))
                if (Get(J.S(e)) != null) Owned.Add(J.S(e));
            foreach (var kv in J.D(J.Get(o, "out")))
            {
                var d = Get(J.S(kv.Value));
                if (d != null && d.Kind == kv.Key && Owned.Contains(d.Id)) Out[d.Kind] = d.Id;
            }
            foreach (var kv in J.D(J.Get(o, "lv")))
            {
                var r = J.L(kv.Value);
                if (!Grows(kv.Key) || !Owned.Contains(kv.Key) || r.Count < 2) continue;
                int lv = Mathf.Clamp(J.I(r[0]), 1, MaxLevel(ownerLevel, cap));
                grown[kv.Key] = new[] { lv, Mathf.Clamp(J.I(r[1]), 0, ExpToNext(lv) - 1) };
            }
            StockBag();          // the bag is read before the animals
            Version++;
        }
    }

    /// <summary>
    /// A pet that is out (pc/scripts/world/pet.gd). One that collects goes to
    /// the drop it likes best within its range of the owner, brings it to the
    /// bag and comes back; one that fights runs to the monster its owner is
    /// fighting and bites it (a share of the owner's attack; the monster stays
    /// on the owner).
    /// </summary>
    public class PetActor : MonoBehaviour
    {
        public static readonly List<PetActor> All = new List<PetActor>();
        const float FightRange = 22f;
        public PetDef Def;
        public int Level = 1;
        public int Bites, Collected;
        public string Title => Def.Kind == "attack" ? Def.Name + "  Lv " + Level : Def.Name;
        public float Height => Def.H * size;
        public AnimPlayer Anim => anim;
        public string AnimInfo() => anim != null ? anim.Info : "no animation";
        Player owner;
        GameObject model;
        AnimPlayer anim;
        Vector3 baseScale = Vector3.one;
        Drop drop;
        float biteCd, actLeft, still, size = 1f, pop;

        public static PetActor Create(Player p, PetDef d)
        {
            var go = new GameObject("Pet_" + d.Id);
            go.transform.SetParent(p.transform.parent, false);
            var a = go.AddComponent<PetActor>();
            a.Def = d;
            a.owner = p;
            var prefab = G.Prefab(d.Model);
            if (prefab != null)
            {
                a.model = Instantiate(prefab, go.transform, false);
                a.baseScale = prefab.transform.localScale * d.Scale;
                a.anim = a.model.AddComponent<AnimPlayer>();
                a.anim.Setup(G.Clips(d.Model));
            }
            a.Level = Pets.Grows(d.Id) ? Pets.Level(d.Id) : 1;
            a.ApplyLevel();
            go.transform.position = a.Home();
            go.transform.rotation = p.transform.rotation;
            a.Play("Idle");
            All.Add(a);
            return a;
        }

        void ApplyLevel()
        {
            size = Pets.Grows(Def.Id) ? Pets.Size(Level, owner.MaxLevel) : 1f;
            if (model != null) model.transform.localScale = baseScale * size;
        }

        /// <summary>It grew a level: a little larger, with a pop.</summary>
        public void Grew()
        {
            Level = Pets.Level(Def.Id);
            ApplyLevel();
            pop = 0.6f;
            Hud.Float(transform.position + Vector3.up * (Height + 0.6f), "Pet Lv " + Level + "!", Pets.Green);
            Sfx.At("levelup", transform.position, 0.5f);
        }

        public void SendAway()
        {
            if (drop != null) drop.Claimed = false;
            drop = null;
            All.Remove(this);
            Destroy(gameObject);
        }

        void OnDestroy()
        {
            if (drop != null) drop.Claimed = false;
            All.Remove(this);
        }

        void Play(string clip, float speed = 1f, float blend = 0.25f)
        {
            if (anim == null || !anim.Has(clip)) return;
            anim.Play(clip, true, blend, speed);
            anim.Speed(speed);
        }

        /// <summary>Where it waits: behind its owner, to the left (one that collects) or the right (one that fights).</summary>
        Vector3 Home()
        {
            float side = Def.Kind == "pickup" ? -0.9f : 0.9f;
            return G.OnGround(owner.transform.position + owner.transform.right * side - owner.transform.forward * 1f);
        }

        float Flat(Vector3 p)
        {
            Vector3 d = p - transform.position;
            d.y = 0f;
            return d.magnitude;
        }

        void Face(Vector3 p, float w)
        {
            Vector3 d = p - transform.position;
            d.y = 0f;
            if (d.sqrMagnitude > 0.0025f) transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(d), Mathf.Clamp01(w));
        }

        void Update()
        {
            if (owner == null)
            {
                Destroy(gameObject);
                return;
            }
            float dt = Time.deltaTime;
            biteCd -= dt;
            actLeft -= dt;
            if (pop > 0f && model != null)
            {
                pop -= dt;
                model.transform.localScale = baseScale * size * (1f + 0.25f * Mathf.Sin(Mathf.Clamp01(pop / 0.6f) * Mathf.PI));
            }
            Vector3 goal = Home();
            float speed = 8f;
            bool acting = false;
            if (!owner.Alive || owner.Travelling)
            {
                if (drop != null) drop.Claimed = false;
                drop = null;
            }
            else if (Def.Kind == "pickup")
            {
                PickGoal();
                if (drop != null)
                {
                    goal = G.OnGround(drop.transform.position);
                    speed = Def.Speed;
                    if (Flat(goal) < 0.5f)
                    {
                        if (drop.Collect(Def.Name)) Collected++;
                        if (drop != null) drop.Claimed = false;
                        drop = null;
                    }
                }
            }
            else
            {
                var m = FightTarget();
                if (m != null)
                {
                    Vector3 to = m.transform.position - transform.position;
                    to.y = 0f;
                    goal = G.OnGround(m.transform.position - to.normalized * (1.1f + m.Radius * 0.5f));
                    speed = 9f;
                    if (Flat(m.transform.position) < 1.8f + m.Radius)
                    {
                        goal = transform.position;
                        acting = true;
                        Face(m.transform.position, 1f);
                        if (biteCd <= 0f) Bite(m);
                    }
                }
            }
            Vector3 d = goal - transform.position;
            if (d.magnitude > 40f)
            {
                transform.position = goal;      // left far behind (the gate, a fall): catch up
                d = Vector3.zero;
            }
            d.y = 0f;
            float flat = d.magnitude;
            bool moving = flat > 0.35f;
            if (moving)
            {
                float step = Mathf.Min(flat, speed * dt * Mathf.Clamp(flat / 1.5f, 0.35f, 1f));
                Vector3 dir = d / flat;
                transform.position += dir * step;
                Face(transform.position + dir, Mathf.Min(1f, dt * 10f));
                still = 0f;
            }
            else
            {
                still += dt;
                if (!acting) transform.rotation = Quaternion.Slerp(transform.rotation, owner.transform.rotation, Mathf.Min(1f, dt * 2f));
            }
            Vector3 pos = transform.position;
            pos.y = Mathf.Lerp(pos.y, G.HeightAt(pos.x, pos.z), Mathf.Min(1f, dt * 6f));
            transform.position = pos;
            if (acting)
            {
                if (actLeft <= 0f) Play("Idle");        // between bites: on guard
            }
            else if (moving)
            {
                if (flat < 2f) Play("Walk", 1.2f);
                else Play("Run", flat < 3f ? 1f : 1.4f);
            }
            else Play("Idle");
        }

        /// <summary>Keep or choose the drop to bring: the one it likes best that still fits in the bag.</summary>
        void PickGoal()
        {
            if (drop != null) return;
            Drop best = null;
            float bd = float.PositiveInfinity;
            foreach (var dr in Drop.All)
            {
                if (dr == null || dr.Claimed) continue;
                float sc = Pets.PickScore(Def, (dr.transform.position - owner.transform.position).magnitude, dr.Key, dr.N);
                if (sc < bd && Items.RoomFor(dr.Key) > 0)
                {
                    bd = sc;
                    best = dr;
                }
            }
            if (best == null) return;
            best.Claimed = true;
            drop = best;
        }

        public Drop Carrying => drop;

        Monster FightTarget()
        {
            var m = owner.Target;
            if (m == null || !m.Alive || !owner.Fighting(m)) return null;
            return (m.transform.position - owner.transform.position).magnitude > FightRange ? null : m;
        }

        void Bite(Monster m)
        {
            int cap = owner.MaxLevel;
            biteCd = Pets.Cooldown(Def.Cd, Level, cap);
            if (anim != null && Def.Acts.Length > 0)
            {
                string clip = Def.Acts[Random.Range(0, Def.Acts.Length)];
                if (anim.Has(clip))
                {
                    anim.Play(clip, false, 0.08f, 1.2f, true);
                    actLeft = anim.Length(clip) / 1.2f;
                }
            }
            Bites++;
            float mult = Pets.BiteMult(Def, Level, cap, m.Hp / (float)Mathf.Max(1, m.MaxHp));
            int diff = Level - m.Level;
            var blow = Rules.RollDamage((int)(owner.Stat("atk") * mult) + Level * 3, owner.Stat("hit"), m.Parry, diff, 1f, Pets.CritAt(Def.Crit, Level, cap));
            if (!blow.Hit)
            {
                Hud.Float(m.transform.position + Vector3.up * (m.Height + 0.3f), "Miss", new Color(0.8f, 0.8f, 0.8f));
                return;
            }
            Sfx.At("hit", m.transform.position + Vector3.up, 0.5f);
            owner.PetHit(m, Rules.Mitigate(blow.Raw, m.Def, diff), blow.Crit);
            if (!m.Alive || Def.StatusType == "" || Random.value * 100f >= Pets.EffectChance(Def.StatusCh, Level, cap)) return;
            switch (Def.StatusType)
            {
                case "bleed":
                    m.Burn("Bleeding", Mathf.Max(1, Mathf.RoundToInt(owner.Stat("atk") * Def.StatusDps)), Mathf.Max(1, Mathf.RoundToInt(Def.StatusDur)), 1f, new Color(0.9f, 0.2f, 0.2f));
                    break;
                case "slow":
                    m.Slow(1f - Def.StatusPct / 100f, Def.StatusDur);
                    break;
                case "stun":
                    m.Stun(Def.StatusDur);
                    break;
            }
        }
    }

    /// <summary>
    /// The animal under a riding character (pc/scripts/world/mount.gd): it
    /// stands where the rider stands, its gait and tempo come from the real
    /// ground speed (so hooves do not slide), and the rider sits in the saddle
    /// measured on each animal, carried by the mount's spine bone, legs astride
    /// its barrel.
    /// </summary>
    public class MountActor : MonoBehaviour
    {
        public static MountActor Me;
        public PetDef Def;
        public string Gait { get; private set; } = "";
        public float GroundSpeed => v;
        public Transform Spine => spine;
        Player owner;
        GameObject model;
        AnimPlayer anim;
        Transform spine;
        Vector3 seatLocal, last;
        bool hasLast;
        float v, spread;
        Wardrobe posedBody;
        Vector3 bodyRest;
        class Turned
        {
            public Transform Bone;
            public Quaternion Pre, Post;
        }
        readonly Dictionary<string, Turned> turned = new Dictionary<string, Turned>();

        public static MountActor Create(Player p, PetDef d)
        {
            var go = new GameObject("Mount_" + d.Id);
            go.transform.SetParent(p.transform, false);
            var m = go.AddComponent<MountActor>();
            m.Def = d;
            m.owner = p;
            var prefab = G.Prefab(d.Model);
            // the saddle, in the animal's own units, with the rider a little behind the measured point
            Vector3 seat = d.Seat + new Vector3(0f, d.SeatUp, d.SeatFwd - Pets.SeatBack) / d.Scale;
            if (prefab != null)
            {
                m.model = Instantiate(prefab, go.transform, false);
                m.model.transform.localScale = prefab.transform.localScale * d.Scale;
                m.anim = m.model.AddComponent<AnimPlayer>();
                m.anim.Setup(G.Clips(d.Model));
                m.spine = AvatarView.Find(m.model.transform, "spine");
                Vector3 seatW = m.model.transform.TransformPoint(new Vector3(-seat.x, seat.y, seat.z));
                if (m.spine != null) m.seatLocal = m.spine.InverseTransformPoint(seatW);
                else m.seatLocal = go.transform.InverseTransformPoint(seatW);
                m.anim.Play("Idle");
            }
            else m.seatLocal = new Vector3(0f, 1.4f, 0f);
            // the thighs open round the barrel: wider animals, a wider seat
            m.spread = Mathf.Clamp(0.1f + d.Girth * d.Scale * 1.1f, 0.3f, 0.85f);
            Me = m;
            p.Pose("Driving_Loop");
            return m;
        }

        /// <summary>Off the mount: the rider stands where it was.</summary>
        public void Release(Player p)
        {
            if (Me == this) Me = null;
            if (posedBody != null) posedBody.transform.localPosition = bodyRest;
            foreach (var t in turned.Values)
                if (t.Bone != null && t.Bone.localRotation == t.Post) t.Bone.localRotation = t.Pre;
            if (p != null) p.Pose("");
            Destroy(gameObject);
        }

        void OnDestroy()
        {
            if (Me == this) Me = null;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            Vector3 p = transform.position;
            if (hasLast && dt > 0f)
            {
                Vector3 d = p - last;
                d.y = 0f;
                v = Mathf.Lerp(v, Mathf.Min(d.magnitude / dt, 30f), Mathf.Clamp01(dt * 8f));
            }
            last = p;
            hasLast = true;
            if (anim == null) return;
            if (v < 0.35f) Go("Idle", 1f, 0.3f);
            else if (v < 4f) Go("Walk", Mathf.Clamp(v / Def.WalkV, 0.6f, 2.2f), 0.25f);
            else Go("Run", Mathf.Clamp(v / Def.RunV, 0.6f, 1.6f), 0.2f);
        }

        void Go(string clip, float speed, float blend)
        {
            Gait = clip;
            if (!anim.Has(clip)) return;
            anim.Play(clip, true, blend, speed);
            anim.Speed(speed);
        }

        /// <summary>Turn a bone about an axis of the world, on top of what its clip gave it this frame.</summary>
        void Turn(Wardrobe w, string bone, Vector3 axis, float radians)
        {
            if (!turned.TryGetValue(bone, out var t) || t.Bone == null)
            {
                var b = w.Bone(bone);
                if (b == null) return;
                t = new Turned { Bone = b, Pre = b.localRotation, Post = new Quaternion(0f, 0f, 0f, 0f) };
                turned[bone] = t;
            }
            t.Bone.rotation = Quaternion.AngleAxis(radians * Mathf.Rad2Deg, axis) * t.Bone.rotation;
        }

        /// <summary>After the clips have moved both skeletons: the seat, then the rider onto the saddle.</summary>
        void LateUpdate()
        {
            var w = Wardrobe.Me;
            if (w == null || owner == null) return;
            if (w != posedBody)
            {
                // a new body (the look was changed while riding): it sits down too
                posedBody = w;
                bodyRest = w.transform.localPosition;
                turned.Clear();
                owner.Pose("Driving_Loop");
            }
            // a clip that did not write a bone this frame (the body off screen) leaves last frame's turn: start from before it
            foreach (var t in turned.Values)
            {
                if (t.Bone == null) continue;
                if (t.Bone.localRotation == t.Post) t.Bone.localRotation = t.Pre;
                t.Pre = t.Bone.localRotation;
            }
            Vector3 right = owner.transform.right, up = Vector3.up, fwd = owner.transform.forward;
            foreach (string s in new[] { "l", "r" })
            {
                float sgn = s == "l" ? -1f : 1f;                          // which way is out for this leg
                Turn(w, "thigh_" + s, right, 0.62f);                       // down from the hip
                Turn(w, "thigh_" + s, up, sgn * spread);                   // apart, round the barrel
                Turn(w, "thigh_" + s, fwd, sgn * 0.12f);                   // rolled out
                Turn(w, "calf_" + s, right, -0.3f);                        // the lower leg forward
                Turn(w, "foot_" + s, right, -0.25f);                       // heel down, toes up
                Turn(w, "upperarm_" + s, right, 0.35f);                    // the hands lower, on the reins
            }
            Turn(w, "spine_01", right, 0.1f);
            foreach (var t in turned.Values)
                if (t.Bone != null) t.Post = t.Bone.localRotation;
            Transform pelvis = w.Bone("pelvis");
            if (pelvis == null) return;
            Vector3 seatW = (spine != null ? spine.TransformPoint(seatLocal) : transform.TransformPoint(seatLocal)) + Vector3.up * Pets.SeatUp;
            w.transform.position += seatW - pelvis.position;
        }

        /// <summary>How far the rider's hip is from the saddle right now (metres; for the test walk).</summary>
        public float SeatGap()
        {
            var w = Wardrobe.Me;
            Transform pelvis = w != null ? w.Bone("pelvis") : null;
            if (pelvis == null) return -1f;
            Vector3 seatW = (spine != null ? spine.TransformPoint(seatLocal) : transform.TransformPoint(seatLocal)) + Vector3.up * Pets.SeatUp;
            return (seatW - pelvis.position).magnitude;
        }
    }
}
