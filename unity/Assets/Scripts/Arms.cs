using System;
using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>One of the five ways to be armed: what is held, which stat it grows with and how it strikes.</summary>
    public class ArmType
    {
        public string Id = "", Name = "", Weapon = "", Mastery = "", Stat = "STR", Text = "", Shape = "jian";
        public bool TwoHanded, Magic, Shield;
        public float Every = 1f, Dmg = 1f, Range = CharStats.BaseRange, Cast;
        public Color Colour = Color.white;
        public string Hands => Shield ? "one hand, a shield in the other" : TwoHanded ? "both hands" : "one hand, the other empty";
        public string StatName => Magic ? "magical attack" : "physical attack";
    }

    /// <summary>
    /// The five weapon builds, and the only five: a dao with a shield, a
    /// single jian, a spear, a bow and a longsword held in both hands. The
    /// weapon in the hand IS the build: it decides which mastery's skills can
    /// be used, whether blows are counted from physical attack (STR) or from
    /// magical attack (INT), how often and how far the character strikes, and
    /// how the weapon is held.
    ///
    ///   Sword and Shield  dao + shield   STR   steady blows, blocks
    ///   Single Sword      jian           INT   the quickest blade, faster casting
    ///   Spear             spear, 2 hands INT   long reach, heavier blows
    ///   Bow               bow, 2 hands   STR   strikes from sixteen metres
    ///   Longsword         2 hands        STR   the slowest and the heaviest
    ///
    /// This file also adds what the baked world does not have yet: the dao
    /// and spear lines of the weaponsmith (levels 1, 8, 20), their models,
    /// and field drops of both.
    /// </summary>
    public static class Arms
    {
        public static readonly List<ArmType> Types = new List<ArmType>
        {
            new ArmType
            {
                Id = "sword", Name = "Sword and Shield", Weapon = "dao", Mastery = "special", Stat = "STR", Shield = true, Shape = "dao",
                Every = 1f, Dmg = 1f, Range = 2.4f, Colour = new Color(1f, 0.86f, 0.45f),
                Text = "A dao in one hand and a shield on the other arm. The shield blocks blows, the stance holds the line. STR makes every cut stronger and the body tougher.",
            },
            new ArmType
            {
                Id = "jian", Name = "Single Sword", Weapon = "jian", Mastery = "weapon", Stat = "INT", Magic = true, Shape = "jian",
                Every = 0.85f, Dmg = 0.95f, Range = 2.4f, Cast = 10f, Colour = new Color(0.62f, 0.85f, 1f),
                Text = "A straight jian and an empty hand. The quickest blade, guided by inner force: its cuts are counted from magical attack, and spells are readied faster. INT makes it stronger.",
            },
            new ArmType
            {
                Id = "spear", Name = "Spear", Weapon = "spear", Mastery = "spear", Stat = "INT", Magic = true, TwoHanded = true, Shape = "spear",
                Every = 1.1f, Dmg = 1.15f, Range = 3.4f, Colour = new Color(0.55f, 1f, 0.8f),
                Text = "A spear in both hands. It reaches a pace further than any sword and pierces what stands in a line. Its thrusts are counted from magical attack: INT makes it stronger.",
            },
            new ArmType
            {
                Id = "bow", Name = "Bow", Weapon = "bow", Mastery = "bow", Stat = "STR", TwoHanded = true, Shape = "bow",
                Every = 1f, Dmg = 0.9f, Range = 16f, Colour = new Color(0.7f, 1f, 0.45f),
                Text = "A bow drawn with both hands. Arrows strike from sixteen metres before the enemy arrives. The draw is the arm's strength: STR makes it stronger.",
            },
            new ArmType
            {
                Id = "long", Name = "Longsword", Weapon = "longsword", Mastery = "long", Stat = "STR", TwoHanded = true, Shape = "sword",
                Every = 1.3f, Dmg = 1.5f, Range = 2.8f, Colour = new Color(1f, 0.55f, 0.42f),
                Text = "A longsword in both hands and no shield. The slowest swing and by far the heaviest. STR makes it stronger.",
            },
        };

        static readonly Dictionary<string, string> typeOf = new Dictionary<string, string>();
        static ArmType held;
        static int heldVersion = -1;

        public static ArmType Get(string id) => Types.Find(t => t.Id == id);
        public static ArmType OfMastery(string mastery) => Types.Find(t => t.Mastery == mastery);

        /// <summary>
        /// The rules of the five builds hold in a game of one's own. On a
        /// server the server decides what may be worn, as before.
        /// </summary>
        public static bool Free => !Online.Active;

        /// <summary>The kind of weapon an item is ("" for what is not a weapon).</summary>
        public static string TypeId(string key)
        {
            if (string.IsNullOrEmpty(key)) return "";
            if (typeOf.TryGetValue(key, out string t)) return t;
            object it = Items.Item(key);
            t = "";
            if (J.S(it, "slot") == "weapon")
            {
                string model = J.S(it, "model");
                var cls = J.L(J.Get(it, "cls"));
                string c = cls.Count == 1 ? J.S(cls[0]) : "";
                t = J.S(it, "arm");
                if (t == "")
                    t = model.Contains("saber") ? "sword" : model.Contains("spear") ? "spear" : model.Contains("bow") ? "bow"
                        : model.Contains("/sword") ? "long" : model.Contains("blade") ? "jian"
                        : c == "western" ? "long" : c == "archer" ? "bow" : "jian";
            }
            typeOf[key] = t;
            return t;
        }

        public static ArmType Of(string key) => Get(TypeId(key));

        /// <summary>What is in the hand now (null: nothing).</summary>
        public static ArmType Held
        {
            get
            {
                if (heldVersion == Items.Version) return held;
                heldVersion = Items.Version;
                held = Items.Worn.TryGetValue("weapon", out string k) ? Of(k) : null;
                return held;
            }
        }

        public static string HeldId => Held != null ? Held.Id : "";
        /// <summary>Whether blows are counted from magical attack now (a jian or a spear in the hand).</summary>
        public static bool Magical => Held != null && Held.Magic;
        public static bool TwoHands => Held != null && Held.TwoHanded;

        /// <summary>The attack a blow of the weapon in the hand is counted from, with its damage %.</summary>
        public static float BlowAttack(StatSheet s) => Magical ? s.MAtk * (1f + s.MagDmg / 100f) : s.Atk * (1f + s.PhysDmg / 100f);
        /// <summary>The same without the damage %, for what is added to a blow (an edge, a stone).</summary>
        public static float BaseAttack(StatSheet s) => Magical ? s.MAtk : s.Atk;

        /// <summary>Why a skill cannot be used with what is in the hand, or "".</summary>
        public static string Needs(SkillDef d)
        {
            if (d == null || d.Arm == "" || HeldId == d.Arm) return "";
            var t = Get(d.Arm);
            if (t == null) return "";
            return d.Name + " needs a " + t.Weapon + (t.Shield ? " and a shield" : "") + " in hand.";
        }

        /// <summary>Whether a skill's weapon is the one in the hand (skills of the elements go with every weapon).</summary>
        public static bool Fits(SkillDef d) => d != null && (d.Arm == "" || d.Arm == HeldId);

        // ------------------------------------------------------------ what may be worn

        /// <summary>Why a piece cannot go into a slot by the rules of the builds, or "".</summary>
        public static string CanWear(string key, string slot)
        {
            if (!Free) return "";
            if (slot == "shield" && Held != null && !Held.Shield)
                return "A shield goes with a dao only (" + Held.Name + " leaves no hand for it).";
            if (slot == "weapon" && Items.Worn.ContainsKey("shield"))
            {
                var t = Of(key);
                if (t != null && !t.Shield && Items.FreeSlots() <= 0) return "Your bag is full: the shield has to come off first.";
            }
            return "";
        }

        /// <summary>After the weapon changes: a shield stays on the arm beside a dao only.</summary>
        public static void Enforce()
        {
            if (!Free || !Items.Worn.ContainsKey("shield")) return;
            var t = Items.Worn.TryGetValue("weapon", out string k) ? Of(k) : null;
            if (t == null || t.Shield) return;
            int free = Array.IndexOf(Items.Bag, null);
            if (free < 0) return;               // nowhere to put it: it stays, and blocks nothing
            Items.Bag[free] = Items.WornPiece("shield");
            Items.SetWorn("shield", null);
            Items.Version++;
        }

        /// <summary>The best weapon of a kind in the bag that the level allows (-1: none).</summary>
        public static int BestInBag(string type, int level, string slot = "weapon")
        {
            int best = -1;
            float top = -1f;
            for (int i = 0; i < Items.Bag.Length; i++)
            {
                var e = Items.Bag[i];
                if (e == null) continue;
                object it = Items.Item(e.Key);
                if (J.S(it, "slot") != slot || J.I(it, "level", 1) > level) continue;
                if (slot == "weapon" && TypeId(e.Key) != type) continue;
                float v = J.F(J.Get(it, "stats"), slot == "weapon" ? "atk" : "def") + e.Plus * 3f;
                if (v > top)
                {
                    top = v;
                    best = i;
                }
            }
            return best;
        }

        /// <summary>Take up a build: the best weapon of its kind from the bag into the hand (and a shield beside a dao). "" or why not.</summary>
        public static string TakeUp(Player p, string type)
        {
            var t = Get(type);
            if (t == null) return "No such build.";
            if (!Free) return "Not on a server yet.";
            if (p.Busy) return "Not now.";
            if (HeldId == type) return "That is already your build.";
            int i = BestInBag(type, p.Level);
            if (i < 0) return "No " + t.Weapon + " in your bag (the weaponsmith sells them).";
            string why = Items.EquipFrom(i, p.Level);
            if (why != "") return why;
            if (t.Shield && !Items.Worn.ContainsKey("shield"))
            {
                int s = BestInBag(type, p.Level, "shield");
                if (s >= 0) Items.EquipFrom(s, p.Level);
            }
            p.EquipmentChanged();
            return "";
        }

        /// <summary>When the weapon changes, what was cast with the old one's arts ends.</summary>
        public static void Changed(Player p)
        {
            for (int i = p.Buffs.Count - 1; i >= 0; i--)
            {
                var d = Skills.Get(p.Buffs[i].Id);
                if (d != null && d.Arm != "" && d.Arm != HeldId) p.RemoveBuff(p.Buffs[i]);
            }
        }

        /// <summary>One of each first weapon for a character that has none of them: every build can be tried from the first step.</summary>
        public static void StarterKit()
        {
            foreach (string k in new[] { "recruit_dao", "eastern_weapon_1", "recruit_spear", "archer_weapon_1", "western_weapon_1" })
            {
                if (!Items.Has(k) || Items.Count(k) > 0) continue;
                if (Items.Worn.TryGetValue("weapon", out string w) && TypeId(w) == TypeId(k)) continue;
                Items.Add(k);
            }
        }

        // ------------------------------------------------------------ the new lines

        static Dictionary<string, object> Item(string name, string desc, string arm, string model, int level, int atk, int price, string rarity) =>
            new Dictionary<string, object>
            {
                { "kind", "equip" }, { "slot", "weapon" }, { "name", name }, { "desc", desc }, { "arm", arm }, { "model", model },
                { "level", (double)level }, { "price", (double)price }, { "value", (double)Mathf.RoundToInt(price * 0.3f) }, { "rarity", rarity },
                { "cls", new List<object> { "eastern" } }, { "stats", new Dictionary<string, object> { { "atk", (double)atk } } },
            };

        // the first three are Dunhuang's weaponsmith's, the last three Constantinople's (as pc/scripts/logic/weapon_shop.gd)
        static readonly int[] Levels = { 1, 8, 20, 32, 42, 52 }, Atk = { 10, 25, 52, 80, 112, 150 }, Price = { 75, 430, 1880, 5200, 9800, 17500 };
        static readonly string[] Rarity = { "common", "fine", "rare", "epic", "epic", "legendary" };
        static readonly Dictionary<string, int[]> smiths = new Dictionary<string, int[]> { { "weaponsmith", new[] { 0, 1, 2 } }, { "c_weaponsmith", new[] { 3, 4, 5 } } };

        const string DAO4 = "A broad sea-steel cutlass with three breaking waves cut in its back and a wave hook at the point, a shell guard, a rope grip and a great ring with teal streamers.",
            DAO5 = "A heavy blade flaring to a swept point, its gold spine set with amethysts, coming out of the open jaws of a gold lion's head.",
            DAO6 = "A blade made as a wing: one long pale feather with a glowing amber quill and four more splayed off its back, over a sun-disc guard.",
            SPEAR4 = "A broad sea-steel leaf blade between two wave-curled tines, a silver socket with a shell and loose rings, a teal tassel and a roped shaft.",
            SPEAR5 = "A great single-edged blade with a hooked spur and a gold spine set with amethysts, a purple banner hanging from it, over a socket of lion masks.",
            SPEAR6 = "A long pale spike with an amber heart over a sun disc in a halo, a horned crescent axe on one side and a wing of blade feathers on the other.";

        /// <summary>Add the dao and the spear to the items, the models, the weaponsmith and the field drops (once, after the items are read).</summary>
        public static void Register()
        {
            typeOf.Clear();
            heldVersion = -1;
            string[][] dao =
            {
                new[] { "Garrison Dao", "A soldier's willow-leaf sabre: an iron disc guard, a corded grip and a red cloth on the ring." },
                new[] { "Tiger-Fang Dao", "Dark steel with a bright edge, a fanged bronze guard and a grip striped like a tiger." },
                new[] { "Nine-Ring Stormbreaker", "A broad blade with nine rings along its gilded back, a jade guard and storm gems." },
                new[] { "Galley Cutter Dao", DAO4 },
                new[] { "Purple Lion Dao", DAO5 },
                new[] { "Sunfire Wing Dao", DAO6 },
            };
            string[][] spear =
            {
                new[] { "Ash Spear", "An ash shaft, a leaf of iron and a red horsehair tassel." },
                new[] { "Serpent Spear", "A winding blued blade with a forked tip, a brass serpent and a black lacquer shaft." },
                new[] { "Skyward Dragon Spear", "A gold dragon holds the white blade; a crescent rides beside it on a red shaft wound with gold." },
                new[] { "Harbour Trident Spear", SPEAR4 },
                new[] { "Imperial Lion Glaive", SPEAR5 },
                new[] { "Seraph Sun Halberd", SPEAR6 },
            };
            var models = J.D(J.Get(Wardrobe.Data, "models"));
            for (int i = 0; i < Levels.Length; i++)
            {
                models["shop/saber_" + (i + 1)] = new Dictionary<string, object> { { "kind", "blade" }, { "m", "weapons/shop/saber_" + (i + 1) + ".glb" } };
                models["shop/spear_" + (i + 1)] = new Dictionary<string, object> { { "kind", "blade" }, { "m", "weapons/shop/spear_" + (i + 1) + ".glb" } };
                Items.Register("smith_saber_" + (i + 1), Item(dao[i][0], dao[i][1], "sword", "shop/saber_" + (i + 1), Levels[i], Atk[i], Price[i], Rarity[i]));
                Items.Register("smith_spear_" + (i + 1), Item(spear[i][0], spear[i][1], "spear", "shop/spear_" + (i + 1), Levels[i], Atk[i], Price[i], Rarity[i]));
            }
            // what a new character carries: as strong as the other classes' first weapons
            Items.Register("recruit_dao", Item("Recruit Dao", "A plain sabre from the garrison's racks.", "sword", "shop/saber_1", 1, 9, 60, "common"));
            Items.Register("recruit_spear", Item("Recruit Spear", "An ash spear from the garrison's racks.", "spear", "shop/spear_1", 1, 9, 60, "common"));

            // the weaponsmiths: a tab for each of the five weapons, and the shields
            foreach (var smith in smiths)
            {
                object shop = J.Get(J.Get(Items.Data, "shops"), smith.Key);
                var tabs = J.L(J.Get(shop, "tabs"));
                if (tabs.Count == 0) continue;
                var named = new Dictionary<string, object>();
                foreach (var t in tabs) named[J.S(t, "label")] = t;
                List<object> Line(string line)
                {
                    var l = new List<object>();
                    foreach (int i in smith.Value) l.Add(new List<object> { "smith_" + line + "_" + (i + 1), (double)Price[i] });
                    return l;
                }
                object Tab(string label, string old, string line)
                {
                    if (old != "" && named.TryGetValue(old, out object t) && t is Dictionary<string, object> d)
                    {
                        d["label"] = label;
                        return d;
                    }
                    return new Dictionary<string, object> { { "label", label }, { "items", Line(line) } };
                }
                var now = new List<object> { Tab("DAO", "", "saber"), Tab("JIAN", "BLADE", "blade"), Tab("SPEAR", "", "spear"), Tab("BOW", "BOW", "bow"), Tab("LONG", "SWORD", "sword") };
                if (named.TryGetValue("SHIELD", out object sh)) now.Add(sh);
                tabs.Clear();
                tabs.AddRange(now);
            }

            // field drops: every jian the monsters leave has a dao and a spear of the same worth beside it
            var groups = J.D(J.Get(J.Get(Items.Data, "drop"), "groups"));
            var lines = J.L(J.Get(groups, "weapon"));
            List<object> eastern = null;
            foreach (var l in lines)
            {
                var line = J.L(l);
                if (line.Count > 0 && J.S(line[0]).Contains("eastern")) eastern = line;
            }
            if (eastern != null && lines.Count < 5)
            {
                foreach (string kind in new[] { "saber", "spear" })
                {
                    var made = new List<object>();
                    for (int i = 0; i < eastern.Count; i++)
                    {
                        string src = J.S(eastern[i]);
                        if (!Items.Has(src))
                        {
                            made.Add("");
                            continue;
                        }
                        string key = "drop_" + kind + "_" + (i + 1);
                        var it = new Dictionary<string, object>(J.D(Items.Item(src)));
                        int lv = J.I(it, "level", 1), tier = lv >= 52 ? 6 : lv >= 42 ? 5 : lv >= 32 ? 4 : lv >= 20 ? 3 : lv >= 8 ? 2 : 1;
                        string word = kind == "saber" ? "Dao" : "Spear", name = J.S(it, "name");
                        it["name"] = name.Contains("Jian") ? name.Replace("Jian", word) : name + " " + word;
                        it["arm"] = kind == "saber" ? "sword" : "spear";
                        it["model"] = "shop/" + kind + "_" + tier;
                        it["desc"] = kind == "saber" ? "A sabre taken in the field." : "A spear taken in the field.";
                        it.Remove("look");
                        Items.Register(key, it);
                        made.Add(key);
                    }
                    lines.Add(made);
                }
            }

            // a new character starts as Sword and Shield: a dao beside the wicker shield
            var start = J.D(J.Get(Items.Data, "default_equip"));
            if (start.ContainsKey("shield")) start["weapon"] = "recruit_dao";
        }

        // ------------------------------------------------------------ how each weapon moves

        static bool flip;

        /// <summary>
        /// Swing the weapon in the hand in one of the ways a skill may ask
        /// for: "cut", "alt" (the other side), "sweep", "over" (from above),
        /// "thrust", "spin", "draw" (a bow) and "guard". One-handed weapons
        /// play the body's own clips; a spear, a longsword and a bow are moved
        /// by the arms' own layer (ArmPose) over a clip for the body.
        /// </summary>
        public static void Swing(Player p, string style, float speed = 1f)
        {
            var t = Held;
            string id = t != null ? t.Id : "";
            var pose = Wardrobe.Me != null ? Wardrobe.Me.Pose : null;
            if (style == "basic")
            {
                flip = !flip;
                style = id == "spear" ? (flip ? "thrust" : "alt") : flip ? "cut" : "alt";
            }
            if (id == "bow")
            {
                p.Act("Idle_Loop", 1f);
                pose?.Play(style == "over" ? "draw_high" : "draw", 0.62f / speed);
                return;
            }
            if (id == "spear" || id == "long")
            {
                string move = id + "_" + style;
                float secs = (id == "long" ? 0.8f : 0.62f) / speed;
                p.Act(style == "thrust" ? "Punch_Cross" : style == "sweep" || style == "spin" ? "Sword_Regular_C" : style == "over" ? "Sword_Attack" : "Sword_Regular_A", speed * (id == "long" ? 0.9f : 1.1f));
                pose?.Play(move, secs);
                return;
            }
            switch (style)
            {
                case "alt": p.Act("Sword_Regular_B", 1.25f * speed); break;
                case "sweep": p.Act("Sword_Regular_C", 1.2f * speed); break;
                case "over": p.Act("Sword_Attack", 0.9f * speed); break;
                case "thrust": p.Act("Sword_Dash", 1.3f * speed); break;
                case "spin": p.Act("Sword_Heavy_Combo", 1.5f * speed); break;
                case "guard": p.Act(t != null && t.Shield ? "Shield_OneShot" : "Sword_Block", 1.1f * speed); break;
                default: p.Act(id == "jian" ? "Sword_Regular_A" : "Sword_Attack", (id == "jian" ? 1.35f : 1.15f) * speed); break;
            }
        }

        /// <summary>The colour of a weapon's plain blows (for trails and arrows).</summary>
        public static Color Tint => Held != null ? Color.Lerp(Held.Colour, Color.white, 0.45f) : Skills.Steel;

        /// <summary>
        /// Loose an arrow at a monster: it flies, and what it does happens
        /// when it arrives.
        /// </summary>
        public static void Loose(Player p, Monster m, Color c, Action land, float size = 1f)
        {
            if (m == null || !m.Alive)
            {
                return;
            }
            Vector3 from = Wardrobe.Me != null && Wardrobe.Me.Pose != null ? Wardrobe.Me.Pose.ArrowPoint : p.Hand;
            Sfx.At("swing", from, 0.8f);
            Arrow.Fly(from, m, null, 46f, c, size, land);
        }

        /// <summary>An arrow to a point on the ground (a rain, a volley's far end).</summary>
        public static void LooseAt(Player p, Vector3 at, Color c, Action land, float size = 1f)
        {
            Vector3 from = Wardrobe.Me != null && Wardrobe.Me.Pose != null ? Wardrobe.Me.Pose.ArrowPoint : p.Hand;
            Arrow.Fly(from, null, at, 46f, c, size, land);
        }
    }

    /// <summary>An arrow in the air: a shaft with a head and feathers, a streak of its colour behind it.</summary>
    public class Arrow : MonoBehaviour
    {
        static Mesh mesh;
        static Material wood;
        Monster target;
        Vector3 goal, last;
        float speed, age;
        Color colour;
        Action land;

        /// <summary>The arrow's mesh: along +Z, the head at the front (also what lies on the string while the bow is drawn).</summary>
        public static Mesh Mesh
        {
            get
            {
                if (mesh != null) return mesh;
                // a lathe is made round Y: shaft, head and nock in one profile
                var m = Shapes.Lathe(new[]
                {
                    new Vector2(0f, 0f), new Vector2(0.012f, 0.005f), new Vector2(0.006f, 0.03f), new Vector2(0.006f, 0.66f),
                    new Vector2(0.02f, 0.665f), new Vector2(0.012f, 0.72f), new Vector2(0f, 0.78f),
                }, 6);
                // turned to lie along Z
                var v = m.vertices;
                var n = m.normals;
                for (int i = 0; i < v.Length; i++)
                {
                    v[i] = new Vector3(v[i].x, -v[i].z, v[i].y);
                    n[i] = new Vector3(n[i].x, -n[i].z, n[i].y);
                }
                m.vertices = v;
                m.normals = n;
                m.RecalculateBounds();
                mesh = m;
                return mesh;
            }
        }

        public static Material Wood
        {
            get
            {
                if (wood == null) wood = CharMat.Make("leather", new Color(0.86f, 0.78f, 0.6f)) ?? Shapes.Glow(new Color(0.86f, 0.78f, 0.6f), false);
                return wood;
            }
        }

        public static void Fly(Vector3 from, Monster target, Vector3? at, float speed, Color c, float size, Action land)
        {
            var go = new GameObject("Arrow");
            go.transform.position = from;
            go.transform.localScale = Vector3.one * (1.15f * size);
            go.AddComponent<MeshFilter>().sharedMesh = Mesh;
            go.AddComponent<MeshRenderer>().sharedMaterial = Wood;
            var a = go.AddComponent<Arrow>();
            a.target = target;
            a.goal = at ?? (target != null ? target.transform.position + Vector3.up * target.Height * 0.6f : from);
            a.speed = speed;
            a.colour = c;
            a.land = land;
            a.last = from;
            go.transform.rotation = Quaternion.LookRotation((a.goal - from).sqrMagnitude > 0.0001f ? a.goal - from : Vector3.forward);
        }

        void Update()
        {
            age += Time.deltaTime;
            if (target != null && target.Alive) goal = target.transform.position + Vector3.up * target.Height * 0.6f;
            Vector3 to = goal - transform.position;
            float step = speed * Time.deltaTime;
            if (to.magnitude <= step || age > 3f)
            {
                transform.position = goal;
                Fx.Streak(last, goal, colour, 0.12f, 0.18f);
                Fx.Burst(goal, colour, 8, 3.5f, 0.14f, 0.3f, 1f);
                var l = land;
                land = null;
                Destroy(gameObject);
                l?.Invoke();
                return;
            }
            transform.rotation = Quaternion.LookRotation(to);
            transform.position += to.normalized * step;
            if ((transform.position - last).sqrMagnitude > 1.2f * 1.2f)
            {
                Fx.Streak(last, transform.position, colour, 0.12f, 0.16f);
                last = transform.position;
            }
        }
    }
}
