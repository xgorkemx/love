using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The character between two sittings: level, gold, bag and equipment in
    /// one file on this computer. (This client plays alone; there is no server
    /// behind it, so the file is all there is.)
    /// </summary>
    public static class Save
    {
        public static bool Enabled = true;
        static string last = "";
        static float checkedAt;

        static string other;        // another file in use: the local test character's (TestHero)
        public static string FilePath => other ?? Path.Combine(Application.persistentDataPath, "character.json");

        /// <summary>Keep the character in another file from now on (null: the game's own character.json again).</summary>
        public static void Use(string path)
        {
            other = path;
            last = "";
            checkedAt = 0f;
        }

        /// <summary>The enhancement and the stones of a piece: ",3,{"patk_pct":4}" (nothing for a plain one).</summary>
        static void Extras(StringBuilder sb, int plus, Dictionary<string, int> opts, bool always = false)
        {
            if (!always && plus <= 0 && (opts == null || opts.Count == 0)) return;
            sb.Append(',').Append(plus).Append(",{");
            bool first = true;
            if (opts != null)
                foreach (var kv in opts)
                {
                    sb.Append(first ? "" : ",").Append('"').Append(kv.Key).Append("\":").Append(kv.Value);
                    first = false;
                }
            sb.Append('}');
        }

        /// <summary>Read them back from a saved entry, keeping only what alchemy could have made.</summary>
        static Stack Piece(string key, int n, List<object> e, int at)
        {
            var st = new Stack(key, n);
            if (e.Count <= at || Alchemy.Category(key) == "") return st;
            st.Plus = Mathf.Clamp(J.I(e[at]), 0, Alchemy.MaxPlus);
            if (e.Count > at + 1)
                foreach (var kv in J.D(e[at + 1]))
                {
                    int cap = Alchemy.OptCap(kv.Key), v = J.I(kv.Value);
                    if (cap <= 0 || v <= 0) continue;
                    if (st.Opts == null) st.Opts = new Dictionary<string, int>();
                    st.Opts[kv.Key] = Mathf.Min(v, cap);
                }
            return st;
        }

        public static string ToJson(Player p)
        {
            var sb = new StringBuilder();
            sb.Append("{\"v\":6,\"level\":").Append(p.Level).Append(",\"exp\":").Append(p.Exp).Append(",\"gold\":").Append(p.Gold);
            sb.Append(",\"worn\":{");
            bool first = true;
            foreach (var kv in Items.Worn)
            {
                sb.Append(first ? "" : ",").Append('"').Append(kv.Key).Append("\":\"").Append(kv.Value).Append('"');
                first = false;
            }
            sb.Append("},\"wornx\":{");
            first = true;
            foreach (var kv in Items.Worn)
            {
                int plus = Items.PlusOf(kv.Key);
                var opts = Items.OptsOf(kv.Key);
                if (plus <= 0 && (opts == null || opts.Count == 0)) continue;
                sb.Append(first ? "" : ",").Append('"').Append(kv.Key).Append("\":[0");
                Extras(sb, plus, opts, true);
                sb.Append(']');
                first = false;
            }
            sb.Append("},\"bag\":[");
            int end = Items.Bag.Length;
            while (end > 0 && Items.Bag[end - 1] == null) end--;
            for (int i = 0; i < end; i++)
            {
                var e = Items.Bag[i];
                sb.Append(i > 0 ? "," : "");
                if (e == null) sb.Append("null");
                else
                {
                    sb.Append("[\"").Append(e.Key).Append("\",").Append(e.N);
                    Extras(sb, e.Plus, e.Opts);
                    sb.Append(']');
                }
            }
            sb.Append("],\"buyback\":[");
            for (int i = 0; i < Economy.Buyback.Count; i++)
            {
                var e = Economy.Buyback[i];
                sb.Append(i > 0 ? "," : "").Append("[\"").Append(e.Key).Append("\",").Append(e.N).Append(',').Append(e.Price);
                Extras(sb, e.Plus, e.Opts);
                sb.Append(']');
            }
            sb.Append("],\"skills\":{");
            first = true;
            foreach (var d in Skills.All)
            {
                int r = Skills.RankOf(d.Id);
                if (r <= 0) continue;
                sb.Append(first ? "" : ",").Append('"').Append(d.Id).Append("\":").Append(r);
                first = false;
            }
            // the mastery levels, the points in hand, the build, and the STR and INT points placed
            sb.Append("},\"mastery\":{");
            first = true;
            foreach (var m in Skills.Masteries)
            {
                int ml = Skills.MasteryLevel(m.Id);
                if (ml <= 0) continue;
                sb.Append(first ? "" : ",").Append('"').Append(m.Id).Append("\":").Append(ml);
                first = false;
            }
            sb.Append("},\"sp\":").Append(Skills.Sp).Append(",\"build\":\"").Append(Skills.Build).Append("\",\"str\":").Append(CharStats.Str).Append(",\"int\":").Append(CharStats.Int);
            sb.Append(",\"bar\":[");
            for (int i = 0; i < Skills.BarSize; i++)
                sb.Append(i > 0 ? "," : "").Append(Skills.Bar[i] == null ? "null" : "\"" + Skills.Bar[i] + "\"");
            sb.Append("],\"look\":").Append(Looks.ToJson()).Append(",\"quests\":").Append(Quests.ToJson()).Append(",\"pets\":").Append(Pets.ToJson()).Append(",\"mall\":").Append(Mall.ToJson()).Append(",\"caravan\":").Append(Caravan.ToJson()).Append('}');
            return sb.ToString();
        }

        /// <summary>Put a saved character back; entries naming items the game no longer has are left out.</summary>
        public static void Apply(Player p, string json)
        {
            object d = MiniJson.Parse(json);
            p.Level = Mathf.Clamp(J.I(d, "level", 1), 1, p.MaxLevel);
            p.Exp = Mathf.Max(0, J.I(d, "exp"));
            p.Gold = Mathf.Max(0, J.I(d, "gold"));
            Items.Worn.Clear();
            Items.WornPlus.Clear();
            Items.WornOpts.Clear();
            object wornx = J.Get(d, "wornx");
            foreach (var kv in J.D(J.Get(d, "worn")))
            {
                string k = J.S(kv.Value);
                if (Items.Kind(k) != "equip" || Items.SlotAccepts(kv.Key) != J.S(Items.Item(k), "slot")) continue;
                // the enhancement and the stones are kept beside the key ([0, plus, {opts}]); older files have none
                Items.SetWorn(kv.Key, Piece(k, 1, J.L(J.Get(wornx, kv.Key)), 1));
            }
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = null;
            var bag = J.L(J.Get(d, "bag"));
            for (int i = 0; i < bag.Count && i < Items.Bag.Length; i++)
            {
                var e = J.L(bag[i]);
                if (e.Count >= 2 && Items.Has(J.S(e[0])) && J.I(e[1]) > 0) Items.Bag[i] = Piece(J.S(e[0]), Mathf.Min(J.I(e[1]), Items.MaxStack(J.S(e[0]))), e, 2);
            }
            Economy.Buyback.Clear();
            foreach (var b in J.L(J.Get(d, "buyback")))
            {
                var e = J.L(b);
                if (e.Count >= 3 && Items.Has(J.S(e[0])) && Economy.Buyback.Count < Economy.BuybackSize)
                {
                    var st = Piece(J.S(e[0]), Mathf.Max(1, J.I(e[1])), e, 3);
                    Economy.Buyback.Add(new Economy.Sold { Key = st.Key, N = st.N, Price = Mathf.Max(0, J.I(e[2])), Plus = st.Plus, Opts = st.Opts });
                }
            }
            // skills. A file from before the masteries (v4 and older) has only ranks: they are kept at the same
            // strength and their masteries raised to carry them; the rest of the level's points are free.
            for (int i = 0; i < Skills.BarSize; i++) Skills.Bar[i] = null;
            var ranks = new Dictionary<string, int>();
            foreach (var kv in J.D(J.Get(d, "skills")))
                if (Skills.Get(kv.Key) != null && J.I(kv.Value) > 0) ranks[kv.Key] = Mathf.Clamp(J.I(kv.Value), 1, Skills.MaxRank);
            if (J.I(d, "v", 1) < 5)
            {
                Skills.FromOldSave(ranks, p.Level);
                CharStats.Str = CharStats.Int = 0;
            }
            else
            {
                Skills.Fresh(p.Level);
                foreach (var kv in J.D(J.Get(d, "mastery")))
                    if (Skills.MasteryOf(kv.Key) != null && J.I(kv.Value) > 0) Skills.Mastery[kv.Key] = J.I(kv.Value);
                foreach (var kv in ranks) Skills.Rank[kv.Key] = kv.Value;
                Skills.Sp = Mathf.Max(0, J.I(d, "sp"));
                CharStats.Str = J.I(d, "str");
                CharStats.Int = J.I(d, "int");
                Skills.Clamp(p.Level);
            }
            CharStats.Clamp(p.Level);
            // v6: the weapon in the hand is the build. A file from before gets one weapon of each kind to try them,
            // and a shield worn with anything but a dao goes into the bag.
            if (J.I(d, "v", 1) < 6) Arms.StarterKit();
            if (Arms.Free) Arms.Enforce();
            var bar = J.L(J.Get(d, "bar"));
            for (int i = 0; i < bar.Count && i < Skills.BarSize; i++)
            {
                string id = bar[i] == null ? null : J.S(bar[i]);
                if (id != null && Skills.RankOf(id) > 0 && System.Array.IndexOf(Skills.Bar, id) < 0) Skills.Bar[i] = id;
            }
            // the look (a file from before there was a choice keeps the first one)
            Looks.FromSave(J.Get(d, "look"));
            Quests.FromSave(J.Get(d, "quests"));
            Pets.FromSave(J.Get(d, "pets"), p.Level, p.MaxLevel);
            Mall.FromSave(J.Get(d, "mall"));
            Caravan.FromSave(J.Get(d, "caravan"));
            Pets.Tick(p);
            p.ClearBuffs();
            Skills.ClearWaits();
            Items.Version++;
            p.Hp = p.Stat("maxHP");
            p.Mp = p.Stat("maxMP");
        }

        public static void Load(Player p)
        {
            if (!Enabled) return;
            try
            {
                if (!File.Exists(FilePath))
                {
                    Arms.StarterKit();      // a new character starts with one weapon of each kind
                    return;
                }
                string json = File.ReadAllText(FilePath);
                Apply(p, json);
                last = ToJson(p);
                Hud.Log("Welcome back. Level " + p.Level + ", " + Economy.Fmt(p.Gold) + " gold.");
            }
            catch (Exception e)
            {
                // a broken file must not stop the game: keep it aside and start anew
                Debug.LogWarning("[Jade] the saved character could not be read: " + e.Message);
                try { File.Copy(FilePath, FilePath + ".broken", true); } catch (Exception) { }
            }
        }

        /// <summary>Write the file when something has changed (asked every few seconds and on leaving).</summary>
        public static void Write(Player p, bool now = false)
        {
            if (!Enabled || p == null) return;
            if (!now && Time.unscaledTime - checkedAt < 5f) return;
            checkedAt = Time.unscaledTime;
            string json = ToJson(p);
            if (json == last) return;
            try
            {
                string tmp = FilePath + ".tmp";
                File.WriteAllText(tmp, json);
                if (File.Exists(FilePath)) File.Delete(FilePath);
                File.Move(tmp, FilePath);
                last = json;
            }
            catch (Exception e)
            {
                Debug.LogWarning("[Jade] the character could not be saved: " + e.Message);
            }
        }
    }
}
