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

        public static string FilePath => Path.Combine(Application.persistentDataPath, "character.json");

        public static string ToJson(Player p)
        {
            var sb = new StringBuilder();
            sb.Append("{\"v\":2,\"level\":").Append(p.Level).Append(",\"exp\":").Append(p.Exp).Append(",\"gold\":").Append(p.Gold);
            sb.Append(",\"worn\":{");
            bool first = true;
            foreach (var kv in Items.Worn)
            {
                sb.Append(first ? "" : ",").Append('"').Append(kv.Key).Append("\":\"").Append(kv.Value).Append('"');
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
                else sb.Append("[\"").Append(e.Key).Append("\",").Append(e.N).Append(']');
            }
            sb.Append("],\"buyback\":[");
            for (int i = 0; i < Economy.Buyback.Count; i++)
            {
                var e = Economy.Buyback[i];
                sb.Append(i > 0 ? "," : "").Append("[\"").Append(e.Key).Append("\",").Append(e.N).Append(',').Append(e.Price).Append(']');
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
            sb.Append("},\"bar\":[");
            for (int i = 0; i < Skills.BarSize; i++)
                sb.Append(i > 0 ? "," : "").Append(Skills.Bar[i] == null ? "null" : "\"" + Skills.Bar[i] + "\"");
            sb.Append("]}");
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
            foreach (var kv in J.D(J.Get(d, "worn")))
            {
                string k = J.S(kv.Value);
                if (Items.Kind(k) == "equip" && Items.SlotAccepts(kv.Key) == J.S(Items.Item(k), "slot")) Items.Worn[kv.Key] = k;
            }
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = null;
            var bag = J.L(J.Get(d, "bag"));
            for (int i = 0; i < bag.Count && i < Items.Bag.Length; i++)
            {
                var e = J.L(bag[i]);
                if (e.Count >= 2 && Items.Has(J.S(e[0])) && J.I(e[1]) > 0) Items.Bag[i] = new Stack(J.S(e[0]), Mathf.Min(J.I(e[1]), Items.MaxStack(J.S(e[0]))));
            }
            Economy.Buyback.Clear();
            foreach (var b in J.L(J.Get(d, "buyback")))
            {
                var e = J.L(b);
                if (e.Count >= 3 && Items.Has(J.S(e[0])) && Economy.Buyback.Count < Economy.BuybackSize)
                    Economy.Buyback.Add(new Economy.Sold { Key = J.S(e[0]), N = Mathf.Max(1, J.I(e[1])), Price = Mathf.Max(0, J.I(e[2])) });
            }
            // skills (a file from before there were any simply has none: every point is free)
            Skills.Rank.Clear();
            for (int i = 0; i < Skills.BarSize; i++) Skills.Bar[i] = null;
            foreach (var kv in J.D(J.Get(d, "skills")))
            {
                var def = Skills.Get(kv.Key);
                int r = Mathf.Clamp(J.I(kv.Value), 0, Skills.MaxRank);
                if (def != null && r > 0 && p.Level >= def.Req + r - 1) Skills.Rank[kv.Key] = r;
            }
            if (Skills.Spent > Skills.Earned(p.Level)) Skills.Rank.Clear();
            var bar = J.L(J.Get(d, "bar"));
            for (int i = 0; i < bar.Count && i < Skills.BarSize; i++)
            {
                string id = bar[i] == null ? null : J.S(bar[i]);
                if (id != null && Skills.RankOf(id) > 0 && System.Array.IndexOf(Skills.Bar, id) < 0) Skills.Bar[i] = id;
            }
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
                if (!File.Exists(FilePath)) return;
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
