using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Buying and selling (pc/scripts/logic/economy.gd and shops.gd). Prices come
    /// from the baked shop catalogues, never from the window. This client plays
    /// alone, so its wallet is the real one: every purchase is paid.
    /// </summary>
    public static class Economy
    {
        public class Sold
        {
            public string Key;
            public int N, Price, Plus;
            public Dictionary<string, int> Opts;
        }

        public class Tab
        {
            public string Label = "";
            public readonly List<KeyValuePair<string, int>> Items = new List<KeyValuePair<string, int>>();
        }

        public const int BuybackSize = 5;
        public static readonly List<Sold> Buyback = new List<Sold>();
        static readonly Dictionary<string, List<Tab>> shops = new Dictionary<string, List<Tab>>();
        static readonly Dictionary<string, string> titles = new Dictionary<string, string>();

        public static void Load()
        {
            shops.Clear();
            titles.Clear();
            Buyback.Clear();
            foreach (var kv in J.D(J.Get(Items.Data, "shops")))
            {
                var tabs = new List<Tab>();
                foreach (var t in J.L(J.Get(kv.Value, "tabs")))
                {
                    var tab = new Tab { Label = J.S(t, "label") };
                    foreach (var e in J.L(J.Get(t, "items")))
                    {
                        var l = J.L(e);
                        if (l.Count >= 2 && Items.Has(J.S(l[0]))) tab.Items.Add(new KeyValuePair<string, int>(J.S(l[0]), J.I(l[1])));
                    }
                    if (tab.Items.Count > 0) tabs.Add(tab);
                }
                shops[kv.Key] = tabs;
                titles[kv.Key] = J.S(kv.Value, "title", kv.Key);
            }
        }

        public static List<Tab> Tabs(string shop) => shops.TryGetValue(shop, out var t) ? t : new List<Tab>();
        public static string Title(string shop) => titles.TryGetValue(shop, out var t) ? t : shop;

        /// <summary>Whether a merchant has anything to sell.</summary>
        public static bool Open(string shop) => Tabs(shop).Count > 0;

        /// <summary>Whether a merchant sells the alchemy's materials (the alchemy window opens with the stall).</summary>
        public static bool IsAlchemist(string shop)
        {
            foreach (var tab in Tabs(shop))
                foreach (var it in tab.Items)
                    if (Items.Kind(it.Key) == "alchemy") return true;
            return false;
        }

        public static int Price(string shop, string item)
        {
            foreach (var t in Tabs(shop))
                foreach (var e in t.Items)
                    if (e.Key == item) return e.Value;
            return -1;
        }

        public static string Fmt(int n) => n.ToString("N0", CultureInfo.InvariantCulture);

        /// <summary>Buy `n` of an item from a shop; returns "" and the message, or the reason it failed.</summary>
        public static bool Buy(Player p, string shop, string item, int n, out string msg)
        {
            int each = Price(shop, item);
            if (each < 0)
            {
                msg = "This merchant does not sell that.";
                return false;
            }
            n = Mathf.Clamp(n, 1, Items.MaxStack(item));
            int room = Items.RoomFor(item);
            if (room <= 0)
            {
                msg = "Your bag is full.";
                return false;
            }
            if (n > room)
            {
                msg = "Only " + room + " fit in your bag.";
                return false;
            }
            int price = each * n;
            if (p.Gold < price)
            {
                msg = "Not enough gold (need " + Fmt(price) + ", have " + Fmt(p.Gold) + ").";
                return false;
            }
            p.Gold -= price;
            Items.Add(item, n);
            msg = "Purchased " + Items.Name(item) + (n > 1 ? " ×" + n : "") + " for " + Fmt(price) + " gold.";
            return true;
        }

        /// <summary>Gold a merchant pays for one item (its "value").</summary>
        public static int SellPrice(string k) => Mathf.Max(1, J.I(Items.Item(k), "value", 1));

        /// <summary>Sell the whole stack in a bag slot; it is kept in the buy-back list (the last five).</summary>
        public static bool Sell(Player p, int idx, out string msg)
        {
            if (idx < 0 || idx >= Items.Bag.Length || Items.Bag[idx] == null)
            {
                msg = "Nothing to sell.";
                return false;
            }
            var e = Items.Bag[idx];
            object it = Items.Item(e.Key);
            if (it == null || J.B(it, "nosell"))
            {
                msg = Items.Name(e.Key) + " cannot be sold.";
                return false;
            }
            int total = SellPrice(e.Key) * e.N;
            Items.Bag[idx] = null;
            Items.Version++;
            p.Gold += total;
            Buyback.Insert(0, new Sold { Key = e.Key, N = e.N, Price = total, Plus = e.Plus, Opts = e.Opts });
            while (Buyback.Count > BuybackSize) Buyback.RemoveAt(Buyback.Count - 1);
            msg = "Sold " + Items.Title(e.Key, e.Plus) + (e.N > 1 ? " ×" + e.N : "") + " for " + Fmt(total) + " gold.";
            return true;
        }

        /// <summary>Buy back an entry of the buy-back list for the price it was sold at.</summary>
        public static bool BuyBack(Player p, int i, out string msg)
        {
            if (i < 0 || i >= Buyback.Count)
            {
                msg = "Nothing to buy back.";
                return false;
            }
            var e = Buyback[i];
            if (Items.RoomFor(e.Key) < e.N)
            {
                msg = "Your bag is full.";
                return false;
            }
            if (p.Gold < e.Price)
            {
                msg = "Not enough gold (need " + Fmt(e.Price) + ", have " + Fmt(p.Gold) + ").";
                return false;
            }
            p.Gold -= e.Price;
            if (e.Plus > 0 || e.Opts != null)
            {
                // an enhanced piece comes back as it was
                Items.Bag[System.Array.IndexOf(Items.Bag, null)] = new Stack(e.Key, 1, e.Plus, e.Opts);
                Items.Version++;
            }
            else Items.Add(e.Key, e.N);
            Buyback.RemoveAt(i);
            msg = "Bought back " + Items.Title(e.Key, e.Plus) + " for " + Fmt(e.Price) + " gold.";
            return true;
        }
    }
}
