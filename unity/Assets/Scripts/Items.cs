using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Jade
{
    /// <summary>One bag slot's content.</summary>
    public class Stack
    {
        public string Key;
        public int N;
        public int Plus;                            // enhancement, +0 .. +10 (equipment only)
        public Dictionary<string, int> Opts;        // what alchemy stones have added, or null
        public Stack(string key, int n, int plus = 0, Dictionary<string, int> opts = null)
        {
            Key = key;
            N = n;
            Plus = plus;
            Opts = opts != null && opts.Count > 0 ? new Dictionary<string, int>(opts) : null;
        }

        public bool Plain => Plus == 0 && (Opts == null || Opts.Count == 0);
    }

    /// <summary>
    /// The item table, the bag and what the character wears
    /// (pc/scripts/logic/items.gd). The table is baked by the world exporter
    /// into StreamingAssets/world/items.json, with the shop and field gear the
    /// Godot client makes at start-up already in it.
    /// </summary>
    public static class Items
    {
        public static object Data;
        public static int Cols = 4, Rows = 8, Pages = 3;
        public static int PageSize => Cols * Rows;
        public static Stack[] Bag = new Stack[96];
        public static readonly Dictionary<string, string> Worn = new Dictionary<string, string>();
        /// <summary>The enhancement and the stones of what is worn, by slot (as the bag's Stack carries them).</summary>
        public static readonly Dictionary<string, int> WornPlus = new Dictionary<string, int>();
        public static readonly Dictionary<string, Dictionary<string, int>> WornOpts = new Dictionary<string, Dictionary<string, int>>();
        public static readonly List<string> Slots = new List<string>();
        public static string Arch = "eastern";
        /// <summary>Raised on every change to the bag or the equipment.</summary>
        public static int Version;

        static Dictionary<string, object> all = new Dictionary<string, object>();
        static readonly Dictionary<string, string> slotLabel = new Dictionary<string, string>();
        static readonly Dictionary<string, string> slotAccepts = new Dictionary<string, string>();
        static readonly Dictionary<string, float> bonus = new Dictionary<string, float>();
        static readonly Dictionary<string, Color> rarity = new Dictionary<string, Color>();
        static int bonusVersion = -1;
        static int stackMax = 50;

        static readonly string[] SlotOrder = { "weapon", "shield", "head", "shoulders", "chest", "hands", "legs", "feet", "earring", "necklace", "ring" };
        static readonly string[] RarityOrder = { "legendary", "epic", "rare", "fine", "common" };
        static readonly string[][] CmpStats =
        {
            new[] { "atk", "Attack", "1" }, new[] { "def", "Defence", "1" }, new[] { "pdef", "Physical Def", "1" },
            new[] { "mdef", "Magical Def", "1" }, new[] { "hp", "Max HP", "1" }, new[] { "mp", "Max MP", "1" },
            new[] { "crit", "Critical", "100" }, new[] { "speed", "Move speed", "100" },
        };

        public static void Load()
        {
            string path = Path.Combine(Application.streamingAssetsPath, "world", "items.json");
            Data = MiniJson.Parse(File.ReadAllText(path));
            all = J.D(J.Get(Data, "items"));
            stackMax = J.I(Data, "stack", 50);
            object bag = J.Get(Data, "bag");
            int size = J.I(bag, "cols", 4) * J.I(bag, "rows", 8) * J.I(bag, "pages", 3);
            Pages = Mathf.Max(1, J.I(bag, "pages", 3));
            // a page is as the data lays it out: four across, eight down (the bag stands beside the figure)
            Cols = Mathf.Max(1, J.I(bag, "cols", 4));
            Rows = Mathf.Max(1, size / Pages / Cols);
            Bag = new Stack[Cols * Rows * Pages];
            Slots.Clear();
            foreach (var s in J.L(J.Get(Data, "equip_slots")))
            {
                var l = J.L(s);
                if (l.Count < 3) continue;
                Slots.Add(J.S(l[0]));
                slotLabel[J.S(l[0])] = J.S(l[1]);
                slotAccepts[J.S(l[0])] = J.S(l[2]);
            }
            // the Character window's second accessory: a second earring (this client only; the bag's own panel keeps its twelve)
            slotLabel["earring2"] = "Earring";
            slotAccepts["earring2"] = "earring";
            foreach (var kv in J.D(J.Get(Data, "rarity")))
                if (ColorUtility.TryParseHtmlString(J.S(kv.Value), out Color c)) rarity[kv.Key] = c;
            Arch = J.S(J.Get(G.World, "player"), "archetype", "eastern");
            Arms.Register();
            Pets.RegisterItems();
            Worn.Clear();
            WornPlus.Clear();
            WornOpts.Clear();
            foreach (var kv in J.D(J.Get(Data, "default_equip")))
                if (Has(J.S(kv.Value))) Worn[kv.Key] = J.S(kv.Value);
            Version++;
        }

        /// <summary>Add an item the baked file does not have (Arms: the dao and the spear).</summary>
        public static void Register(string k, Dictionary<string, object> item) => all[k] = item;

        public static IEnumerable<string> Keys => all.Keys;
        public static object Item(string k) => k != null && all.TryGetValue(k, out var v) ? v : null;
        public static bool Has(string k) => k != null && all.ContainsKey(k);
        public static string Name(string k) => J.S(Item(k), "name", k);
        /// <summary>The name with its enhancement: "Recruit Jian +3".</summary>
        public static string Title(string k, int plus) => Name(k) + (plus > 0 ? " +" + plus : "");
        public static int PlusOf(string slot) => WornPlus.TryGetValue(slot, out int v) ? v : 0;
        public static Dictionary<string, int> OptsOf(string slot) => WornOpts.TryGetValue(slot, out var v) ? v : null;

        /// <summary>What is worn in a slot as one piece (null when the slot is empty).</summary>
        public static Stack WornPiece(string slot) => Worn.TryGetValue(slot, out string k) ? new Stack(k, 1, PlusOf(slot), OptsOf(slot)) : null;

        /// <summary>Put a piece into a slot (or empty it with null), with its enhancement and stones.</summary>
        public static void SetWorn(string slot, Stack e)
        {
            Worn.Remove(slot);
            WornPlus.Remove(slot);
            WornOpts.Remove(slot);
            if (e == null) return;
            Worn[slot] = e.Key;
            if (e.Plus > 0) WornPlus[slot] = e.Plus;
            if (e.Opts != null && e.Opts.Count > 0) WornOpts[slot] = new Dictionary<string, int>(e.Opts);
        }
        public static string Kind(string k) => J.S(Item(k), "kind");
        public static string SlotLabel(string slot) => slotLabel.TryGetValue(slot, out var s) ? s : slot;
        public static string SlotAccepts(string slot) => slotAccepts.TryGetValue(slot, out var s) ? s : "";

        public static Color RarityColour(string k) =>
            rarity.TryGetValue(J.S(Item(k), "rarity", "common"), out var c) ? c : new Color(0.85f, 0.81f, 0.75f);

        /// <summary>Whether the class may use a piece. In a game of one's own every weapon and shield is open: the weapon is the build.</summary>
        public static bool CanUseClass(object it) => !J.Has(it, "cls") || J.L(J.Get(it, "cls")).Contains(Arch) ||
            (Arms.Free && (J.S(it, "slot") == "weapon" || J.S(it, "slot") == "shield"));

        public static int MaxStack(string k)
        {
            object it = Item(k);
            string kind = J.S(it, "kind");
            if (kind == "equip" || kind == "avatar" || kind == "pet") return 1;
            return J.I(it, "stack", stackMax);
        }

        public static int Count(string k)
        {
            int n = 0;
            foreach (var e in Bag)
                if (e != null && e.Key == k) n += e.N;
            return n;
        }

        public static int FirstOf(string k)
        {
            for (int i = 0; i < Bag.Length; i++)
                if (Bag[i] != null && Bag[i].Key == k) return i;
            return -1;
        }

        public static int FreeSlots()
        {
            int n = 0;
            foreach (var e in Bag)
                if (e == null) n++;
            return n;
        }

        /// <summary>Adds items; returns how many did not fit.</summary>
        public static int Add(string k, int n = 1)
        {
            if (!Has(k)) return n;
            int mx = MaxStack(k);
            foreach (var e in Bag)
            {
                if (n <= 0 || e == null || e.Key != k || e.N >= mx) continue;
                int a = Mathf.Min(n, mx - e.N);
                e.N += a;
                n -= a;
            }
            for (int i = 0; i < Bag.Length && n > 0; i++)
            {
                if (Bag[i] != null) continue;
                int a = Mathf.Min(n, mx);
                Bag[i] = new Stack(k, a);
                n -= a;
            }
            Version++;
            return n;
        }

        public static void RemoveOne(int idx)
        {
            var e = Bag[idx];
            if (e == null) return;
            e.N--;
            if (e.N <= 0) Bag[idx] = null;
            Version++;
        }

        /// <summary>How many of item `k` still fit in the bag (open stacks and empty slots).</summary>
        public static int RoomFor(string k)
        {
            if (!Has(k)) return 0;
            int mx = MaxStack(k), n = 0;
            foreach (var e in Bag)
            {
                if (e == null) n += mx;
                else if (e.Key == k) n += Mathf.Max(0, mx - e.N);
            }
            return n;
        }

        /// <summary>Which equipment slot an item would go to (fills the empty ring slot first).</summary>
        public static string TargetSlot(string k)
        {
            string s = J.S(Item(k), "slot");
            if (s == "ring" && Worn.ContainsKey("ring") && !Worn.ContainsKey("ring2")) return "ring2";
            if (s == "earring" && Worn.ContainsKey("earring") && !Worn.ContainsKey("earring2")) return "earring2";
            return s;
        }

        public static string CanEquip(string k, string slot, int level)
        {
            object it = Item(k);
            if (J.S(it, "kind") != "equip") return "That cannot be equipped.";
            if (!slotAccepts.ContainsKey(slot) || slotAccepts[slot] != J.S(it, "slot")) return "That does not go there.";
            if (!CanUseClass(it)) return "Your class cannot use this.";
            if (level < J.I(it, "level", 1)) return "Requires level " + J.I(it, "level", 1) + ".";
            return Arms.CanWear(k, slot);
        }

        /// <summary>Equip from a bag slot; the replaced piece goes back into that bag slot.</summary>
        public static string EquipFrom(int idx, int level, string slot = "")
        {
            var e = Bag[idx];
            if (e == null) return "";
            if (slot == "") slot = TargetSlot(e.Key);
            string why = CanEquip(e.Key, slot, level);
            if (why != "") return why;
            Stack prev = WornPiece(slot);
            SetWorn(slot, e);
            Bag[idx] = prev;
            Version++;
            if (slot == "weapon") Arms.Enforce();
            return "";
        }

        /// <summary>Unequip into a given bag slot (or the first free one).</summary>
        public static string Unequip(string slot, int level, int idx = -1)
        {
            if (!Worn.TryGetValue(slot, out string k)) return "";
            if (idx >= 0 && Bag[idx] != null)
            {
                string other = Bag[idx].Key;
                if (CanEquip(other, slot, level) == "")
                {
                    Stack mine = WornPiece(slot);
                    SetWorn(slot, Bag[idx]);
                    Bag[idx] = mine;
                    Version++;
                    if (slot == "weapon") Arms.Enforce();
                    return "";
                }
                idx = -1;
            }
            if (idx < 0) idx = Array.IndexOf(Bag, null);
            if (idx < 0) return "Your bag is full.";
            Bag[idx] = WornPiece(slot);
            SetWorn(slot, null);
            Version++;
            return "";
        }

        /// <summary>Move / merge / swap two bag slots.</summary>
        public static void Move(int from, int to)
        {
            if (from == to) return;
            var a = Bag[from];
            var b = Bag[to];
            if (a != null && b != null && a.Key == b.Key && b.N < MaxStack(b.Key))
            {
                int n = Mathf.Min(a.N, MaxStack(b.Key) - b.N);
                b.N += n;
                a.N -= n;
                if (a.N <= 0) Bag[from] = null;
            }
            else
            {
                Bag[from] = b;
                Bag[to] = a;
            }
            Version++;
        }

        /// <summary>Sort the whole bag: merge partial stacks, then equipment (by slot, level, rarity), consumables, the rest.</summary>
        public static void Sort()
        {
            var items = new List<Stack>();
            foreach (var src in Bag)
            {
                if (src == null) continue;
                int mx = MaxStack(src.Key);
                // a piece of equipment stays the very object it was (the alchemy window may hold it)
                var e = mx > 1 ? new Stack(src.Key, src.N) : src;
                if (mx > 1)
                {
                    foreach (var o in items)
                    {
                        if (o.Key != e.Key || o.N >= mx) continue;
                        int a = Mathf.Min(e.N, mx - o.N);
                        o.N += a;
                        e.N -= a;
                        if (e.N <= 0) break;
                    }
                }
                if (e.N > 0) items.Add(e);
            }
            // a stable order: List.Sort is not, so the place in the list breaks ties
            var order = new List<int>();
            for (int i = 0; i < items.Count; i++) order.Add(i);
            order.Sort((x, y) =>
            {
                int c = Compare(items[x], items[y]);
                return c != 0 ? c : x.CompareTo(y);
            });
            for (int i = 0; i < Bag.Length; i++) Bag[i] = i < order.Count ? items[order[i]] : null;
            Version++;
        }

        static int Compare(Stack a, Stack b)
        {
            object ia = Item(a.Key), ib = Item(b.Key);
            int c = Group(ia).CompareTo(Group(ib));
            if (c != 0) return c;
            c = Index(SlotOrder, J.S(ia, "slot"), 99).CompareTo(Index(SlotOrder, J.S(ib, "slot"), 99));
            if (c != 0) return c;
            c = J.I(ib, "level").CompareTo(J.I(ia, "level"));
            if (c != 0) return c;
            c = Index(RarityOrder, J.S(ia, "rarity", "common"), 9).CompareTo(Index(RarityOrder, J.S(ib, "rarity", "common"), 9));
            if (c != 0) return c;
            return string.CompareOrdinal(J.S(ia, "name", a.Key), J.S(ib, "name", b.Key));
        }

        static int Group(object it)
        {
            string kind = J.S(it, "kind");
            if (kind == "equip") return 0;
            if (kind == "avatar") return 1;
            if (kind == "potion" || kind == "consumable" || kind == "scroll" || J.Has(it, "use") || J.Has(it, "heal")) return 2;
            return 3;
        }

        static int Index(string[] list, string v, int missing)
        {
            int i = Array.IndexOf(list, v);
            return i >= 0 ? i : missing;
        }

        // ------------------------------------------------------------ what the equipment gives

        /// <summary>The sum of one stat over everything worn (physical defence counts as defence).</summary>
        public static float Bonus(string stat)
        {
            if (bonusVersion != Version)
            {
                bonusVersion = Version;
                bonus.Clear();
                foreach (var kv in Worn)
                {
                    var stats = J.D(J.Get(Item(kv.Value), "stats"));
                    foreach (var st in stats)
                        bonus[st.Key] = (bonus.TryGetValue(st.Key, out float v) ? v : 0f) + J.F(st.Value);
                    Alchemy.PieceBonus(bonus, stats, PlusOf(kv.Key), OptsOf(kv.Key));
                }
                bonus["def"] = (bonus.TryGetValue("def", out float d) ? d : 0f) + (bonus.TryGetValue("pdef", out float p) ? p : 0f);
            }
            return bonus.TryGetValue(stat, out float r) ? r : 0f;
        }

        // ------------------------------------------------------------ set bonuses

        /// <summary>The six armour pieces a set is made of.</summary>
        public static readonly string[] SetSlots = { "head", "shoulders", "chest", "hands", "legs", "feet" };
        public const int SetFromLevel = 32;

        public class SetStep
        {
            public int Pieces;
            public string[] Stats;
            public float[] Amounts;
            public string Text;
        }

        // the three kinds of Constantinople's sets (Lv 32, 42, 52): what two, four and six pieces give.
        // The amounts are for the Lv 32 sets; the Lv 42 sets give 1.3 times, the Lv 52 sets 1.6 times as much.
        static readonly Dictionary<string, object[][]> SetRules = new Dictionary<string, object[][]>
        {
            { "armor", new[] { new object[] { 2, "def", 5f }, new object[] { 4, "hp", 6f }, new object[] { 6, "atk", 5f, "matk", 5f } } },
            { "protector", new[] { new object[] { 2, "crit", 2f }, new object[] { 4, "aspd", 5f }, new object[] { 6, "atk", 4f, "evade", 4f } } },
            { "garment", new[] { new object[] { 2, "mdef", 6f }, new object[] { 4, "mp", 8f }, new object[] { 6, "matk", 8f, "cspd", 6f } } },
        };
        static readonly Dictionary<string, string> SetLabel = new Dictionary<string, string>
        {
            { "def", "Physical Defence" }, { "mdef", "Magical Defence" }, { "hp", "Max HP" }, { "mp", "Max MP" }, { "atk", "Physical Attack" },
            { "matk", "Magical Attack" }, { "crit", "Critical Rate" }, { "aspd", "Attack Speed" }, { "cspd", "Cast Speed" }, { "evade", "Evasion" },
        };

        /// <summary>The set a piece belongs to, if its set gives bonuses ("" otherwise).</summary>
        public static string SetOf(object it)
        {
            string set = J.S(it, "set");
            if (set == "" || J.I(it, "level", 1) < SetFromLevel || !SetRules.ContainsKey(J.S(it, "category"))) return "";
            return System.Array.IndexOf(SetSlots, J.S(it, "slot")) < 0 ? "" : set;
        }

        /// <summary>How many pieces of `set` are worn.</summary>
        public static int SetCount(string set)
        {
            int n = 0;
            if (set == "") return 0;
            foreach (string slot in SetSlots)
                if (Worn.TryGetValue(slot, out string k) && SetOf(Item(k)) == set) n++;
            return n;
        }

        /// <summary>The steps of the set piece `it` belongs to (empty if it has none).</summary>
        public static List<SetStep> SetSteps(object it)
        {
            var o = new List<SetStep>();
            if (SetOf(it) == "") return o;
            int level = J.I(it, "level", 1);
            float scale = level >= 52 ? 1.6f : level >= 42 ? 1.3f : 1f;
            foreach (var rule in SetRules[J.S(it, "category")])
            {
                var st = new SetStep { Pieces = (int)rule[0], Stats = new string[(rule.Length - 1) / 2], Amounts = new float[(rule.Length - 1) / 2] };
                var words = new List<string>();
                for (int i = 0; i < st.Stats.Length; i++)
                {
                    st.Stats[i] = (string)rule[1 + i * 2];
                    st.Amounts[i] = Mathf.Round((float)rule[2 + i * 2] * scale * 10f) / 10f;
                    words.Add(SetLabel[st.Stats[i]] + " +" + st.Amounts[i].ToString("0.#") + "%");
                }
                st.Text = string.Join(", ", words.ToArray());
                o.Add(st);
            }
            return o;
        }

        /// <summary>The sets worn now with two pieces or more: name and the piece that stands for it.</summary>
        public static List<KeyValuePair<string, object>> SetsWorn()
        {
            var o = new List<KeyValuePair<string, object>>();
            foreach (string slot in SetSlots)
            {
                if (!Worn.TryGetValue(slot, out string k)) continue;
                object it = Item(k);
                string set = SetOf(it);
                if (set == "" || o.Exists(e => e.Key == set) || SetCount(set) < 2) continue;
                o.Add(new KeyValuePair<string, object>(set, it));
            }
            return o;
        }

        /// <summary>Add what the worn sets give to the character's percent modifiers (CharStats reads them).</summary>
        public static void SetMods(Dictionary<string, float> mods)
        {
            foreach (var set in SetsWorn())
            {
                int n = SetCount(set.Key);
                foreach (var st in SetSteps(set.Value))
                    if (n >= st.Pieces)
                        for (int i = 0; i < st.Stats.Length; i++)
                            mods[st.Stats[i]] = (mods.TryGetValue(st.Stats[i], out float v) ? v : 0f) + st.Amounts[i];
            }
        }

        /// <summary>The set lines of a tooltip: the name with the count, then each step (true = it is working now).</summary>
        public static List<KeyValuePair<string, bool>> SetLines(object it)
        {
            var o = new List<KeyValuePair<string, bool>>();
            string set = SetOf(it);
            if (set == "") return o;
            int n = SetCount(set);
            o.Add(new KeyValuePair<string, bool>(set + " set  (" + n + "/" + SetSlots.Length + ")", n >= 2));
            foreach (var st in SetSteps(it)) o.Add(new KeyValuePair<string, bool>("(" + st.Pieces + ") " + st.Text, n >= st.Pieces));
            return o;
        }

        // ------------------------------------------------------------ texts

        public static List<string> StatLines(object it)
        {
            var o = new List<string>();
            object s = J.Get(it, "stats");
            if (J.F(s, "atk") != 0f) o.Add("Attack +" + J.I(s, "atk"));
            if (J.F(s, "def") != 0f) o.Add("Defence +" + J.I(s, "def"));
            if (J.F(s, "pdef") != 0f) o.Add("Physical Def +" + J.I(s, "pdef"));
            if (J.F(s, "mdef") != 0f) o.Add("Magical Def +" + J.I(s, "mdef"));
            if (J.F(s, "hp") != 0f) o.Add("Max HP +" + J.I(s, "hp"));
            if (J.F(s, "mp") != 0f) o.Add("Max MP +" + J.I(s, "mp"));
            if (J.F(s, "crit") != 0f) o.Add("Critical +" + Mathf.RoundToInt(J.F(s, "crit") * 100f) + "%");
            if (J.F(s, "speed") != 0f) o.Add("Move speed +" + Mathf.RoundToInt(J.F(s, "speed") * 100f) + "%");
            return o;
        }

        static string Capital(string s) => s.Length > 0 ? char.ToUpperInvariant(s[0]) + s.Substring(1) : s;

        /// <summary>The lines of an item's tooltip; each is (text, colour).</summary>
        public static List<KeyValuePair<string, Color>> Tooltip(string k, int n, int level, int price = -1, int plus = 0, Dictionary<string, int> opts = null)
        {
            var o = new List<KeyValuePair<string, Color>>();
            object it = Item(k);
            if (it == null) return o;
            Color white = new Color(0.93f, 0.91f, 0.85f), grey = new Color(0.68f, 0.68f, 0.66f), red = new Color(1f, 0.45f, 0.4f), green = new Color(0.5f, 0.9f, 0.55f);
            o.Add(new KeyValuePair<string, Color>("<b>" + Title(k, plus) + "</b>" + (n > 1 ? "  ×" + n : ""), RarityColour(k)));
            if (J.S(it, "kind") == "equip")
            {
                o.Add(new KeyValuePair<string, Color>(Capital(J.S(it, "rarity", "common")) + " · " + Capital(J.S(it, "slot")) + " · Lv " + J.I(it, "level", 1), grey));
                foreach (string s in StatLines(it)) o.Add(new KeyValuePair<string, Color>(s, white));
                foreach (string s in Alchemy.TooltipLines(plus, opts)) o.Add(new KeyValuePair<string, Color>(s, new Color(0.45f, 0.9f, 0.87f)));
                var setLines = SetLines(it);
                for (int i = 0; i < setLines.Count; i++)
                    o.Add(new KeyValuePair<string, Color>(setLines[i].Key, i == 0 ? new Color(1f, 0.82f, 0.36f) : setLines[i].Value ? green : new Color(0.5f, 0.5f, 0.5f)));
                if (!CanUseClass(it)) o.Add(new KeyValuePair<string, Color>("Your class cannot use this.", red));
                else if (level < J.I(it, "level", 1)) o.Add(new KeyValuePair<string, Color>("Requires level " + J.I(it, "level", 1) + ".", red));
                foreach (var c in CompareWorn(k))
                    o.Add(new KeyValuePair<string, Color>(c.Key, c.Value > 0f ? green : red));
            }
            foreach (string line in J.S(it, "desc").Split('\n'))
                if (line != "") o.Add(new KeyValuePair<string, Color>(line, grey));
            if (price >= 0) o.Add(new KeyValuePair<string, Color>("Price: " + Economy.Fmt(price) + " gold", new Color(1f, 0.85f, 0.35f)));
            o.Add(new KeyValuePair<string, Color>("Sell value: " + Economy.Fmt(Economy.SellPrice(k)) + " gold", grey));
            return o;
        }

        static float Power(object it)
        {
            object s = J.Get(it, "stats");
            float p = 0f;
            foreach (var st in CmpStats) p += J.F(s, st[0]) * float.Parse(st[2]);
            return p;
        }

        /// <summary>The worn piece item `k` would be compared with ("" if it is not equipment).</summary>
        public static string CompareSlot(string k)
        {
            object it = Item(k);
            if (J.S(it, "kind") != "equip") return "";
            string s = J.S(it, "slot");
            if (s != "ring") return s;
            bool a = Worn.ContainsKey("ring"), b = Worn.ContainsKey("ring2");
            if (a && b) return Power(Item(Worn["ring"])) <= Power(Item(Worn["ring2"])) ? "ring" : "ring2";
            return a ? "ring" : (b ? "ring2" : "ring");
        }

        /// <summary>Stat changes if `k` replaced what is worn: (text, change), a change above 0 is better.</summary>
        public static List<KeyValuePair<string, float>> CompareWorn(string k)
        {
            var o = new List<KeyValuePair<string, float>>();
            string slot = CompareSlot(k);
            if (slot == "" || !Worn.ContainsKey(slot) || Worn[slot] == k) return o;
            object a = J.Get(Item(k), "stats"), b = J.Get(Item(Worn[slot]), "stats");
            foreach (var st in CmpStats)
            {
                float mul = float.Parse(st[2]);
                float d = (J.F(a, st[0]) - J.F(b, st[0])) * mul;
                if (Mathf.Abs(d) < 0.001f) continue;
                o.Add(new KeyValuePair<string, float>(st[1] + (d > 0f ? " +" : " −") + Mathf.RoundToInt(Mathf.Abs(d)) + (mul > 1f ? "%" : ""), d));
            }
            return o;
        }
    }
}
