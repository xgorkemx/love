using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using Jade.Net;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The test character of a game without a server
    /// (pc/scripts/logic/test_hero.gd is the same idea on the server's side).
    /// When no game server answers at Connect, the ID and the password open a
    /// profile kept on this computer, and its one character is this one: the
    /// highest level, every mastery and every skill at its top, the best
    /// piece of every slot and one weapon of each of the five kinds at +10
    /// with every stone at its cap, and gold, skill points, potions and
    /// alchemy materials that are filled up again as they are used.
    ///
    /// The profile keeps a salt and a verifier made from the password (the
    /// way the server keeps them), never the password. The character has its
    /// own file beside it; the character of character.json is not touched.
    /// </summary>
    public static class TestHero
    {
        public const string Name = "Tester";
        public const int MaxGold = 999999999, MaxSp = 999999999, PotionStacks = 2;
        /// <summary>The weapon it holds first (a dao, with the shield), then the other four kinds in the bag.</summary>
        public static readonly string[] Kinds = { "sword", "jian", "spear", "bow", "long" };

        /// <summary>The test character is the one of this game (not while a server's character stands in for it).</summary>
        public static bool Active { get; private set; }
        public static string User { get; private set; } = "";
        /// <summary>Whether the last Begin made the character (false: it was read from its file).</summary>
        public static bool Made { get; private set; }

        static float toppedAt;
        static string before, beforeTitle = "", beforeArch = "eastern";      // who the player was (End puts it back)

        public static string Dir => Path.Combine(Application.persistentDataPath, "local");

        /// <summary>A file name for an account ID: the ID itself when it is plain, its bytes in hex otherwise.</summary>
        public static string FileOf(string user)
        {
            string id = (user ?? "").Trim().ToLowerInvariant();
            bool plain = id.Length > 0;
            foreach (char c in id)
                if (!((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_' || c == '-')) plain = false;
            return plain ? id : "x" + NetAuth.Hex(Encoding.UTF8.GetBytes(id));
        }

        static string AccountPath(string user) => Path.Combine(Dir, FileOf(user) + ".account.json");
        public static string CharacterPath(string user) => Path.Combine(Dir, FileOf(user) + ".character.json");
        public static bool Known(string user) => File.Exists(AccountPath(user));

        // ------------------------------------------------------------ the profile on this computer

        /// <summary>
        /// Open the profile of an ID, or make it with this password the first
        /// time. "" or why not. Nothing of the password is kept or written
        /// but the verifier.
        /// </summary>
        public static string Login(string user, string password)
        {
            string id = (user ?? "").Trim().ToLowerInvariant();
            if (id.Length < 3 || id.Length > 16) return "Account IDs are 3 to 16 characters long.";
            if (string.IsNullOrEmpty(password) || password.Length < 4) return "The password is too short (4 characters at least).";
            try
            {
                Directory.CreateDirectory(Dir);
                string path = AccountPath(id);
                if (File.Exists(path))
                {
                    object d = MiniJson.Parse(File.ReadAllText(path));
                    string salt = J.S(d, "salt"), kept = J.S(d, "verifier");
                    if (salt == "" || kept == "" || !Same(NetAuth.Verifier(id, password, salt), kept))
                        return "Invalid account ID or password (the profile of " + id + " on this computer).";
                }
                else
                {
                    var raw = new byte[16];
                    using (var rng = RandomNumberGenerator.Create()) rng.GetBytes(raw);
                    string salt = NetAuth.Hex(raw);
                    File.WriteAllText(path, "{\"salt\":\"" + salt + "\",\"verifier\":\"" + NetAuth.Verifier(id, password, salt) + "\"}");
                }
            }
            catch (Exception e)
            {
                return "The profile on this computer could not be opened: " + e.Message;
            }
            User = id;
            return "";
        }

        static bool Same(string a, string b)
        {
            if (a.Length != b.Length) return false;
            int diff = 0;
            for (int i = 0; i < a.Length; i++) diff |= a[i] ^ b[i];
            return diff == 0;
        }

        // ------------------------------------------------------------ in and out

        /// <summary>
        /// After Login: the test character takes the place of the one in
        /// play (which is saved to its own file first) and is described the
        /// way a server describes a character, for the select screen.
        /// </summary>
        public static Dictionary<string, object> Begin(Player p)
        {
            if (p == null || User == "") return null;
            if (!Active)
            {
                Save.Write(p, true);
                before = Save.ToJson(p);
                beforeTitle = p.Title;
                beforeArch = Items.Arch;
            }
            Save.Use(CharacterPath(User));
            Made = true;
            if (File.Exists(Save.FilePath))
            {
                try
                {
                    Save.Apply(p, File.ReadAllText(Save.FilePath));
                    Made = false;
                }
                catch (Exception e)
                {
                    Debug.LogWarning("[Jade] the test character could not be read and is made again: " + e.Message);
                    try { File.Copy(Save.FilePath, Save.FilePath + ".broken", true); } catch (Exception) { }
                }
            }
            if (Made) Make(p);
            Active = true;
            p.Title = Name;
            Items.Arch = "eastern";
            toppedAt = -10f;
            TopUp(p);
            p.Hp = p.Stat("maxHP");
            p.Mp = p.Stat("maxMP");
            Items.Version++;
            Looks.Touch();
            p.EquipmentChanged();
            Save.Write(p, true);
            return Line(p);
        }

        /// <summary>Back to the character of character.json (the tests; the game has no way out of the profile but closing).</summary>
        public static void End(Player p)
        {
            if (!Active) return;
            if (p != null) Save.Write(p, true);
            Active = false;
            User = "";
            Save.Use(null);
            if (p == null || before == null) return;
            Save.Apply(p, before);
            before = null;
            p.Title = beforeTitle;
            Items.Arch = beforeArch;
            Items.Version++;
            Looks.Touch();
            p.EquipmentChanged();
        }

        /// <summary>Remove a profile and its character from this computer (the tests clean up after themselves).</summary>
        public static void Forget(string user)
        {
            foreach (string path in new[] { AccountPath(user), CharacterPath(user), CharacterPath(user) + ".tmp" })
                try { if (File.Exists(path)) File.Delete(path); } catch (Exception) { }
        }

        /// <summary>The character as a line of a server's roster.</summary>
        public static Dictionary<string, object> Line(Player p)
        {
            var equip = new Dictionary<string, object>();
            var plus = new Dictionary<string, object>();
            foreach (var kv in Items.Worn)
            {
                equip[kv.Key] = kv.Value;
                if (Items.PlusOf(kv.Key) > 0) plus[kv.Key] = (double)Items.PlusOf(kv.Key);
            }
            return new Dictionary<string, object>
            {
                { "id", "local" }, { "name", Name }, { "level", (double)p.Level }, { "exp", (double)p.Exp }, { "gold", (double)p.Gold },
                { "archetype", Items.Arch }, { "gender", Looks.Gender == 1 ? "female" : "male" }, { "hair", (double)Looks.Hair },
                { "hairColor", (double)Looks.HairColour }, { "skin", (double)Looks.Skin }, { "outfit", (double)Looks.Outfit0 },
                { "height", (double)Looks.Height }, { "weight", (double)Looks.Weight }, { "location", "" },
                { "equip", equip }, { "equip_plus", plus },
            };
        }

        // ------------------------------------------------------------ making it

        /// <summary>Every option a piece of a category can carry at its cap, with one element (the pieces hold one).</summary>
        public static Dictionary<string, int> MaxOpts(string cat, string element)
        {
            var o = new Dictionary<string, int>();
            foreach (var kv in J.D(J.Get(Alchemy.Cfg, "magic_stones")))
            {
                bool fits = false;
                foreach (object f in J.L(J.Get(kv.Value, "fits"))) fits |= J.S(f) == cat;
                if (fits && J.S(kv.Value, "opt") != "") o[J.S(kv.Value, "opt")] = Alchemy.OptCap(J.S(kv.Value, "opt"));
            }
            foreach (var kv in J.D(J.Get(Alchemy.Cfg, "attribute_stones")))
            {
                if (J.S(kv.Value, "element") != element) continue;
                object side = J.Get(kv.Value, cat == "weapon" ? "weapon" : "armor");
                if (J.S(side, "opt") != "") o[J.S(side, "opt")] = Alchemy.OptCap(J.S(side, "opt"));
            }
            var gone = new List<string>();
            foreach (var kv in o) if (kv.Value <= 0) gone.Add(kv.Key);
            foreach (string k in gone) o.Remove(k);
            return o;
        }

        static List<string> Elements()
        {
            var l = new List<string>();
            foreach (var kv in J.D(J.Get(Alchemy.Cfg, "attribute_stones")))
                if (J.S(kv.Value, "element") != "" && !l.Contains(J.S(kv.Value, "element"))) l.Add(J.S(kv.Value, "element"));
            l.Sort(StringComparer.Ordinal);
            return l;
        }

        /// <summary>
        /// The strongest piece a slot takes at a level: the newest by its
        /// level, the heavy armour line before the others, then the sum of
        /// what it gives. A weapon is asked for by its kind.
        /// </summary>
        public static string Best(string slot, int level, string kind = "")
        {
            string accepts = Items.SlotAccepts(slot), best = "";
            float top = -1f;
            foreach (string k in Items.Keys)
            {
                object it = Items.Item(k);
                if (J.S(it, "kind") != "equip" || J.S(it, "slot") != accepts || J.I(it, "level", 1) > level) continue;
                if (kind != "" && Arms.TypeId(k) != kind) continue;
                if (kind == "" && !Items.CanUseClass(it)) continue;
                float v = J.I(it, "level", 1) * 100000f + (k.Contains("_armor_") ? 50000f : 0f);
                foreach (var st in J.D(J.Get(it, "stats"))) v += Mathf.Abs(J.F(st.Value));
                if (v > top || (v == top && string.CompareOrdinal(k, best) < 0))
                {
                    top = v;
                    best = k;
                }
            }
            return best;
        }

        static Stack Piece(string key, string element)
        {
            string cat = Alchemy.Category(key);
            return cat == "" ? new Stack(key, 1) : new Stack(key, 1, Alchemy.MaxPlus, MaxOpts(cat, element));
        }

        /// <summary>The alchemy materials and the potions the character never runs out of.</summary>
        public static List<string> Stock()
        {
            var l = new List<string>();
            foreach (string k in Items.Keys)
                if (Items.Kind(k) == "alchemy" || Items.Kind(k) == "consumable") l.Add(k);
            l.Sort(StringComparer.Ordinal);
            return l;
        }

        /// <summary>A new test character in the place of whoever the player was.</summary>
        public static void Make(Player p)
        {
            // an empty character of the highest level: the bag, the gear, the skills, the quests and the pets of before go
            Save.Apply(p, "{\"v\":6,\"level\":" + p.MaxLevel + "}");
            Items.Arch = "eastern";
            int lv = p.Level;

            // the gear: a dao first (a shield goes beside a dao only), then the best piece of every other slot
            var elements = Elements();
            int el = 0;
            var slots = new List<string>(Items.Slots);
            if (Items.SlotAccepts("earring2") != "" && !slots.Contains("earring2")) slots.Add("earring2");
            foreach (string slot in slots)
            {
                string k = Best(slot, lv, slot == "weapon" ? Kinds[0] : "");
                if (k == "") continue;
                string element = slot == "weapon" || elements.Count == 0 ? "fire" : elements[el++ % elements.Count];
                Items.SetWorn(slot, Piece(k, element));
                Items.Version++;
            }

            // one weapon of every other kind, each at the top as well
            int at = 0;
            for (int i = 1; i < Kinds.Length; i++)
            {
                string k = Best("weapon", lv, Kinds[i]);
                if (k != "") Items.Bag[at++] = Piece(k, "fire");
            }
            // a plain copy of the weapon and of the chest piece, to try alchemy on
            foreach (string slot in new[] { "weapon", "chest" })
                if (Items.Worn.TryGetValue(slot, out string worn)) Items.Bag[at++] = new Stack(worn, 1);
            Items.Version++;

            // every mastery and every skill at its top; the bar takes the arts of the weapon in the hand first
            Skills.Fresh(lv);
            foreach (var m in Skills.Masteries) Skills.Mastery[m.Id] = Skills.MasteryCap;
            foreach (var d in Skills.All) Skills.Rank[d.Id] = Skills.TopRank(d);
            int b = 0;
            for (int pass = 0; pass < 2; pass++)
                foreach (var d in Skills.All)
                {
                    if (b >= Skills.BarSize) break;
                    if (d.Kind == "passive" || Array.IndexOf(Skills.Bar, d.Id) >= 0) continue;
                    if (pass == 0 ? d.Arm == Kinds[0] : d.Arm == "") Skills.Bar[b++] = d.Id;
                }
            // the stat points go where the dao takes its strength from
            CharStats.Str = CharStats.Earned(lv);
            CharStats.Int = 0;
            CharStats.Clamp(lv);
            CharStats.Version++;
            TopUp(p);
        }

        // ------------------------------------------------------------ never running out

        /// <summary>Gold, skill points, potions and alchemy materials back to full.</summary>
        public static void TopUp(Player p)
        {
            if (p.Gold != MaxGold) p.Gold = MaxGold;
            if (Skills.Sp != MaxSp) Skills.Sp = MaxSp;
            foreach (string k in Stock())
            {
                int want = Items.MaxStack(k) * (Items.Kind(k) == "consumable" ? PotionStacks : 1), have = Items.Count(k);
                if (have < want) Items.Add(k, want - have);
            }
        }

        /// <summary>Once a second while the test character plays its own game.</summary>
        public static void Tick(Player p)
        {
            if (!Active || Online.Active || p == null) return;
            if (Time.unscaledTime - toppedAt < 1f) return;
            toppedAt = Time.unscaledTime;
            TopUp(p);
        }

        /// <summary>What the character has, in a line (the tests and the log).</summary>
        public static string Describe(Player p)
        {
            int weapons = 0, tops = 0;
            foreach (string slot in new[] { "weapon" })
                if (Items.Worn.ContainsKey(slot)) { weapons++; if (Items.PlusOf(slot) >= Alchemy.MaxPlus) tops++; }
            foreach (var e in Items.Bag)
                if (e != null && Arms.TypeId(e.Key) != "" && !e.Plain) { weapons++; if (e.Plus >= Alchemy.MaxPlus) tops++; }
            int skills = 0, full = 0;
            foreach (var d in Skills.All) { skills++; if (Skills.RankOf(d.Id) >= Skills.TopRank(d)) full++; }
            return "level " + p.Level + ", gold " + p.Gold + ", weapons at +" + Alchemy.MaxPlus + " " + tops + "/" + weapons + ", worn " + Items.Worn.Count
                + ", masteries " + Skills.MasteryTotal + ", skills at the top " + full + "/" + skills + ", sp " + Skills.Sp;
        }
    }
}
