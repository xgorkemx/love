using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace Jade
{
    /// <summary>One thing the Item Mall sells: a costume piece for one body, or an animal.</summary>
    public class MallItem
    {
        public string Id = "", Cat = "", Sub = "", Name = "", Desc = "";
        public int Price;                 // in Silk
        public char Tag = ' ';            // 'N' new, 'H' hot
        public int Gender = -1;           // a costume piece: the body it is cut for
        public string Theme = "";
        public int Slot;                  // 0 the outfit, 1 the headpiece, 2 the companion piece
        public PetDef Pet;
    }

    /// <summary>
    /// The Item Mall (F10; the Godot client's pc/scripts/logic/item_mall.gd):
    /// what it sells, what it costs in Silk, and buying. The catalogue is made
    /// of what this client already has (the ten costume themes for each body,
    /// the animals of the companions window); a bought piece is owned exactly
    /// as one bought with gold is, so the look window and the companions
    /// window show it too. Silk follows the Godot client's rule: one switch
    /// (TestMode) shows a full purse and makes every purchase free; with it
    /// off Silk is paid from the saved balance, and there is no way to buy
    /// Silk in this build.
    /// </summary>
    public static class Mall
    {
        public class Entry
        {
            public string Name = "", When = "";
            public int Price;
        }

        public static bool TestMode = true;
        public const int TestSilk = 999999, LogMax = 30;
        public static int Wallet;                               // the Silk really owned (saved)
        public static readonly List<MallItem> Items = new List<MallItem>();
        public static readonly List<Entry> Log = new List<Entry>();     // what was bought, newest first
        public static int Version;                              // rises when something is bought or put on
        static readonly Dictionary<string, MallItem> byId = new Dictionary<string, MallItem>();

        public static readonly string[] Cats = { "avatar", "pet" };
        public static readonly string[][] Subs = { new[] { "hat", "dress", "att" }, new[] { "growth", "ability", "vehicle" } };
        public static readonly string[] CatNames = { "Avatar", "Pet" };
        public static readonly string[][] SubNames = { new[] { "Hat", "Dress", "Attachment" }, new[] { "Growth Pet", "Ability Pet", "Vehicle" } };

        // the Silk price and the tag of every costume piece (the Godot client's table)
        static readonly Dictionary<string, string> prices = new Dictionary<string, string>
        {
            {"m_hat_ninja", "300N"}, {"m_hat_wedding", "350N"}, {"m_hat_desert", "300H"}, {"m_hat_carnival", "280N"}, {"m_hat_vampire", "400N"},
            {"m_hat_wizard", "350H"}, {"m_hat_pirate", "300H"}, {"m_hat_royal", "450N"}, {"m_hat_winter", "200H"}, {"m_hat_pharaoh", "400H"},
            {"f_hat_ninja", "280N"}, {"f_hat_wedding", "400N"}, {"f_hat_desert", "300H"}, {"f_hat_carnival", "350N"}, {"f_hat_vampire", "300N"},
            {"f_hat_wizard", "350H"}, {"f_hat_pirate", "220H"}, {"f_hat_royal", "450N"}, {"f_hat_winter", "380H"}, {"f_hat_pharaoh", "420H"},
            {"m_dress_ninja", "600N"}, {"m_dress_wedding", "800N"}, {"m_dress_desert", "700H"}, {"m_dress_carnival", "650N"}, {"m_dress_vampire", "750N"},
            {"m_dress_wizard", "700H"}, {"m_dress_pirate", "650H"}, {"m_dress_royal", "900N"}, {"m_dress_winter", "500H"}, {"m_dress_pharaoh", "600H"},
            {"f_dress_ninja", "600N"}, {"f_dress_wedding", "900N"}, {"f_dress_desert", "650H"}, {"f_dress_carnival", "650N"}, {"f_dress_vampire", "800N"},
            {"f_dress_wizard", "700H"}, {"f_dress_pirate", "600H"}, {"f_dress_royal", "950N"}, {"f_dress_winter", "550H"}, {"f_dress_pharaoh", "750H"},
            {"m_att_ninja", "450N"}, {"m_att_wedding", "300N"}, {"m_att_desert", "450H"}, {"m_att_carnival", "350N"}, {"m_att_vampire", "550N"},
            {"m_att_wizard", "500H"}, {"m_att_pirate", "400H"}, {"m_att_royal", "650N"}, {"m_att_winter", "300H"}, {"m_att_pharaoh", "500H"},
            {"f_att_ninja", "300N"}, {"f_att_wedding", "450N"}, {"f_att_desert", "350H"}, {"f_att_carnival", "600N"}, {"f_att_vampire", "600N"},
            {"f_att_wizard", "550H"}, {"f_att_pirate", "300H"}, {"f_att_royal", "550N"}, {"f_att_winter", "650H"}, {"f_att_pharaoh", "650H"},
        };
        static readonly HashSet<string> hotPets = new HashSet<string> { "pet_penguin", "mount_black_stallion", "mount_bactrian", "mount_reindeer", "mount_war_tiger" };

        /// <summary>Make the catalogue (after the animals are read).</summary>
        public static void Load()
        {
            Items.Clear();
            byId.Clear();
            // the costume pieces: tab by tab, the men's ten and then the women's ten
            for (int s = 0; s < 3; s++)
            {
                int slot = s == 0 ? 1 : s == 1 ? 0 : 2;         // the tabs run hat, dress, attachment
                for (int g = 0; g < 2; g++)
                    foreach (var t in Looks.Themes)
                    {
                        string id = (g == 0 ? "m_" : "f_") + Looks.Slots[slot] + "_" + t.Key;
                        if (!Looks.CostumeExists("X_" + id) || !prices.TryGetValue(id, out string pt)) continue;
                        Add(new MallItem
                        {
                            Id = id, Cat = "avatar", Sub = Looks.Slots[slot], Name = t.Pieces[g * 3 + slot], Desc = t.Name + ": " + t.Blurb,
                            Price = int.Parse(pt.Substring(0, pt.Length - 1)), Tag = pt[pt.Length - 1], Gender = g, Theme = t.Key, Slot = slot,
                        });
                    }
            }
            foreach (string kind in new[] { "attack", "pickup", "mount" })
                foreach (var d in Pets.Of(kind))
                    Add(new MallItem
                    {
                        Id = d.Id, Cat = "pet", Sub = kind == "attack" ? "growth" : kind == "pickup" ? "ability" : "vehicle", Name = d.Name, Desc = d.Desc,
                        Price = d.Price, Tag = hotPets.Contains(d.Id) ? 'H' : 'N', Pet = d,
                    });
        }

        static void Add(MallItem it)
        {
            Items.Add(it);
            byId[it.Id] = it;
        }

        public static MallItem Get(string id) => id != null && byId.TryGetValue(id, out var it) ? it : null;
        public static List<MallItem> Of(string cat, string sub) => Items.FindAll(i => i.Cat == cat && (sub == "" || i.Sub == sub));

        /// <summary>Everything whose name holds the words typed (any case).</summary>
        public static List<MallItem> Search(string text)
        {
            string q = (text ?? "").Trim().ToLowerInvariant();
            return q == "" ? new List<MallItem>() : Items.FindAll(i => i.Name.ToLowerInvariant().Contains(q));
        }

        public static void Reset()
        {
            Wallet = 0;
            Log.Clear();
            Version++;
        }

        // ------------------------------------------------------------ Silk

        /// <summary>The Silk shown and spent: the full purse of the test build, or the saved balance.</summary>
        public static int Silk => TestMode ? TestSilk : Wallet;
        public static bool CanPay(int price) => TestMode || Wallet >= price;

        // ------------------------------------------------------------ what is owned and worn

        public static bool Fits(MallItem it) => it != null && (it.Cat != "avatar" || it.Gender == Looks.Gender);
        public static bool Owned(MallItem it) => it != null && (it.Cat == "avatar" ? Looks.Has(it.Theme, Looks.Slots[it.Slot]) : Pets.Owned.Contains(it.Id));
        public static bool Active(MallItem it) => it != null && (it.Cat == "avatar" ? Fits(it) && Looks.WornIn(it.Slot) == it.Theme : Pets.IsOut(it.Id));

        /// <summary>The word under a card: "1 Unit", "Owned", "Worn", "Out", or whose body it is cut for.</summary>
        public static string State(MallItem it)
        {
            if (it == null) return "";
            if (!Fits(it)) return (it.Gender == 0 ? "Male" : "Female") + " only";
            if (Active(it)) return it.Cat == "avatar" ? "Worn" : "Out";
            return Owned(it) ? "Owned" : "1 Unit";
        }

        /// <summary>What the button does to the chosen thing, in a word or two.</summary>
        public static string ButtonText(MallItem it)
        {
            if (it == null) return "Buy";
            if (!Fits(it)) return (it.Gender == 0 ? "Male" : "Female") + " only";
            if (!Owned(it)) return "Buy";
            if (it.Cat == "avatar") return Active(it) ? "Take off" : "Wear";
            if (it.Sub == "vehicle") return Active(it) ? "Dismount" : "Ride";
            return Active(it) ? "Send back" : "Call pet";
        }

        /// <summary>Buy one thing with Silk. Returns "" or why not.</summary>
        public static string Buy(Player p, MallItem it)
        {
            if (it == null) return "There is no such item.";
            if (!Fits(it)) return it.Name + " is cut for the " + (it.Gender == 0 ? "male" : "female") + " body.";
            if (Owned(it)) return it.Name + " is already yours.";
            if (!CanPay(it.Price)) return "Not enough Silk (need " + Economy.Fmt(it.Price) + ", have " + Economy.Fmt(Wallet) + ").";
            if (it.Cat != "avatar" && Jade.Items.FreeSlots() == 0) return Pets.BagFull;
            if (!TestMode) Wallet -= it.Price;
            if (it.Cat == "avatar")
            {
                Looks.Owned.Add(it.Theme + "/" + Looks.Slots[it.Slot]);
                Looks.Touch();
            }
            else
            {
                Pets.Take(it.Id);        // and its summon item into the bag
            }
            Log.Insert(0, new Entry { Name = it.Name, Price = it.Price, When = System.DateTime.Now.ToString("yyyy-MM-dd HH:mm") });
            while (Log.Count > LogMax) Log.RemoveAt(Log.Count - 1);
            Version++;
            return "";
        }

        /// <summary>Put an owned piece on or take it off; call an owned animal or send it back. Returns "" or why not.</summary>
        public static string Use(Player p, MallItem it)
        {
            if (it == null || !Owned(it)) return "That is not yours yet.";
            if (!Fits(it)) return it.Name + " is cut for the " + (it.Gender == 0 ? "male" : "female") + " body.";
            if (it.Cat == "avatar")
            {
                Looks.Wear(it.Slot, Active(it) ? "" : it.Theme);
                Version++;
                return "";
            }
            string why = Pets.Toggle(p, it.Id);
            if (why != "") return why;
            Pets.Tick(p);
            Version++;
            return "";
        }

        /// <summary>
        /// The button: buy what is not owned (a bought costume piece is put on,
        /// as in the look window), else wear it, take it off, call it or send it
        /// back. `ok` tells whether it was done; the words are for the window.
        /// </summary>
        public static string Press(Player p, MallItem it, out bool ok)
        {
            ok = false;
            if (it == null) return "Choose an item first.";
            if (Owned(it))
            {
                bool was = Active(it);
                string why = Use(p, it);
                if (why != "") return why;
                ok = true;
                if (it.Cat == "avatar") return was ? "You take off " + it.Name + "." : "You put on " + it.Name + ".";
                if (it.Sub == "vehicle") return was ? "You dismount." : "You mount " + it.Name + ".";
                return was ? it.Name + " goes to rest." : it.Name + " comes to your side.";
            }
            string no = Buy(p, it);
            if (no != "") return no;
            ok = true;
            if (it.Cat == "avatar") Looks.Wear(it.Slot, it.Theme);
            string paid = "Bought " + it.Name + " for " + Economy.Fmt(it.Price) + " Silk" + (TestMode ? " (test mode: free)." : ".") + (it.Cat == "avatar" ? "" : " It is in your bag.");
            Hud.Log(paid);
            return paid;
        }

        /// <summary>Every costume piece off (the window's "take off all").</summary>
        public static int TakeOffAll()
        {
            int n = 0;
            for (int s = 0; s < 3; s++)
                if (Looks.WornIn(s) != "")
                {
                    Looks.Wear(s, "");
                    n++;
                }
            if (n > 0) Version++;
            return n;
        }

        /// <summary>What is owned of the mall's things (of the costume pieces, those cut for this body).</summary>
        public static List<MallItem> Obtained()
        {
            return Items.FindAll(i => Owned(i) && Fits(i));
        }

        // ------------------------------------------------------------ the saved file

        static string Esc(string s) => s.Replace("\\", "\\\\").Replace("\"", "\\\"");

        public static string ToJson()
        {
            var sb = new StringBuilder("{\"silk\":").Append(Wallet).Append(",\"log\":[");
            for (int i = 0; i < Log.Count; i++)
                sb.Append(i > 0 ? "," : "").Append("{\"n\":\"").Append(Esc(Log[i].Name)).Append("\",\"p\":").Append(Log[i].Price).Append(",\"t\":\"").Append(Esc(Log[i].When)).Append("\"}");
            return sb.Append("]}").ToString();
        }

        public static void FromSave(object o)
        {
            Reset();
            if (o == null) return;
            Wallet = Mathf.Max(0, J.I(o, "silk", 0));
            foreach (object e in J.L(J.Get(o, "log")))
            {
                if (Log.Count >= LogMax) break;
                Log.Add(new Entry { Name = J.S(e, "n"), Price = J.I(e, "p", 0), When = J.S(e, "t") });
            }
        }
    }
}
