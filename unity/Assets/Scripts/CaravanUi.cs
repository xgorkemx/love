using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The caravan master's window: the city's goods on the left (load them on
    /// the camel), the load on the right (sell it), the rank and the camel's
    /// room below. While a load is on the road a line at the top of the screen
    /// says what is carried and where it is bound.
    /// </summary>
    public static class CaravanUi
    {
        public static Person Master;              // the caravan master spoken with, or null
        public static string Note = "";
        public static bool Open => Master != null;
        public static string City => Master != null ? Master.Caravan : "";

        public static Rect WinRect(float w) => new Rect(w * 0.5f - 400f, 130f, 800f, 560f);
        public static bool Contains(Vector2 m, float w) => Open && WinRect(w).Contains(m);
        /// <summary>The row of the `i`th good for sale and of the `i`th kind of crate in the load (the test walk reads them).</summary>
        public static Rect GoodRow(float w, int i) => new Rect(WinRect(w).x + 22f, WinRect(w).y + 88f + i * 62f, 400f, 56f);
        public static Rect LoadRow(float w, int i) => new Rect(WinRect(w).x + 444f, WinRect(w).y + 88f + i * 40f, 334f, 36f);

        public static void Show(Person master, Player p)
        {
            MMORPGWindowManager.Opening("caravan");
            Master = master;
            Note = "";
            Sfx.Play("ui_click", 0.5f);
        }

        public static void Close()
        {
            Master = null;
            Note = "";
        }

        public static void Tick(Player p)
        {
            if (Open && (!p.Alive || p.Travelling || (Master.transform.position - p.transform.position).magnitude > 9f)) Close();
        }

        /// <summary>The line at the top of the screen while a load is on the road.</summary>
        public static string RoadLine()
        {
            if (!Caravan.Loaded) return "";
            string to = Caravan.Bound;
            return "Caravan: " + Caravan.Load + " crate" + (Caravan.Load == 1 ? "" : "s") + " for " + Caravan.CityName(to) + "  ·  worth " + Economy.Fmt(Caravan.Worth(to)) + " gold there";
        }

        public static void Draw(Hud h, Player p)
        {
            UiKit.Ready(h);
            if (!Open)
            {
                string line = RoadLine();
                if (line != "" && !MMORPGWindowManager.Blocking)
                {
                    var r = new Rect(h.W * 0.5f - 250f, 102f, 500f, 26f);
                    UiKit.Box(r, new Color(0.05f, 0.06f, 0.08f, 0.72f), 8f);
                    UiKit.Text(r, line, UiKit.CentreSmall, Caravan.RaidersAlive > 0 ? UiKit.Bad : UiKit.GoldHi);
                }
                return;
            }
            Rect win = WinRect(h.W);
            string city = City, other = Caravan.Other(city);
            UiKit.Window(win, "Caravan  ·  " + Caravan.CityName(city));
            if (UiKit.CloseButton(win, "caravan")) { Close(); return; }

            // ---- the city's goods
            UiKit.Section(new Rect(win.x + 22f, win.y + 54f, 400f, 26f), "GOODS OF " + Caravan.CityName(city).ToUpperInvariant(), UiKit.Orange);
            int row = 0;
            int room = Caravan.Capacity - Caravan.Load;
            foreach (var g in Caravan.Goods)
            {
                if (g.Home != city) continue;
                Rect r = GoodRow(h.W, row);
                UiKit.Inset(r);
                UiKit.Box(new Rect(r.x + 8f, r.y + 8f, 40f, 40f), g.Colour, 6f);
                UiKit.Box(new Rect(r.x + 8f, r.y + 26f, 40f, 4f), new Color(0f, 0f, 0f, 0.35f));
                UiKit.Box(new Rect(r.x + 26f, r.y + 8f, 4f, 40f), new Color(0f, 0f, 0f, 0.35f));
                UiKit.Text(new Rect(r.x + 58f, r.y + 4f, 200f, 22f), g.Name, UiKit.Label, Color.white);
                UiKit.Text(new Rect(r.x + 58f, r.y + 26f, 230f, 20f), Economy.Fmt(g.Buy) + " gold  →  " + Economy.Fmt(g.Sell) + " in " + Caravan.CityName(other), UiKit.Small, UiKit.Dim);
                UiKit.Text(new Rect(r.x + 58f, r.y + 4f, 216f, 22f), "+" + Economy.Fmt(g.Sell - g.Buy), UiKit.RightSmall, UiKit.Good);
                if (UiKit.Over(new Rect(r.x, r.y, 280f, r.height))) SkillTooltipController.AskText(g.Name + "\n" + g.Desc + "\nA crate costs " + Economy.Fmt(g.Buy) + " gold here and sells for " + Economy.Fmt(g.Sell) + " in " + Caravan.CityName(other) + ".");
                int afford = g.Buy > 0 ? p.Gold / g.Buy : 0;
                int most = Mathf.Min(room, afford);
                if (UiKit.Button(new Rect(r.x + 286f, r.y + 11f, 32f, 34f), "+1", "cv.b1." + g.Id, most >= 1, null, UiKit.CentreSmall)) Buy(p, g.Id, 1);
                if (UiKit.Button(new Rect(r.x + 322f, r.y + 11f, 32f, 34f), "+5", "cv.b5." + g.Id, most >= 5, null, UiKit.CentreSmall)) Buy(p, g.Id, 5);
                if (UiKit.Button(new Rect(r.x + 358f, r.y + 11f, 36f, 34f), "Fill", "cv.bf." + g.Id, most >= 1, UiKit.Blue, UiKit.CentreSmall)) Buy(p, g.Id, most);
                row++;
            }

            // ---- the load
            UiKit.Section(new Rect(win.x + 444f, win.y + 54f, 334f, 26f), "ON THE CAMEL  " + Caravan.Load + " / " + Caravan.Capacity, UiKit.Blue);
            row = 0;
            foreach (string id in new List<string>(Caravan.Cargo.Keys))
            {
                var g = Caravan.Get(id);
                if (g == null) continue;
                Rect r = LoadRow(h.W, row);
                UiKit.Inset(r);
                UiKit.Box(new Rect(r.x + 6f, r.y + 6f, 24f, 24f), g.Colour, 4f);
                int price = Caravan.PriceIn(g, city);
                bool home = g.Home == city;
                UiKit.Text(new Rect(r.x + 38f, r.y, 150f, r.height), g.Name + "  ×" + Caravan.Count(id), UiKit.Small, Color.white);
                UiKit.Text(new Rect(r.x + 150f, r.y, 110f, r.height), Economy.Fmt(price) + " each", UiKit.RightSmall, home ? UiKit.Bad : UiKit.Good);
                if (UiKit.Button(new Rect(r.xMax - 68f, r.y + 4f, 62f, 28f), "Sell", "cv.s." + id, true, home ? UiKit.Orange : (Color?)null, UiKit.CentreSmall)) Sell(p, id);
                if (UiKit.Over(new Rect(r.x, r.y, r.width - 72f, r.height)))
                    SkillTooltipController.AskText(home ? g.Name + ": bought here. " + Caravan.CityName(city) + " gives back only " + Economy.Fmt(price) + " a crate; carry it to " + Caravan.CityName(other) + " for " + Economy.Fmt(g.Sell) + "."
                        : g.Name + ": from " + Caravan.CityName(g.Home) + ". Sells here for " + Economy.Fmt(price) + " a crate.");
                row++;
            }
            if (row == 0) UiKit.Text(new Rect(win.x + 444f, win.y + 96f, 334f, 60f), "Nothing is loaded. Buy this city's goods and\nwalk them to " + Caravan.CityName(other) + ".", UiKit.CentreSmall, UiKit.Dim);
            else
            {
                int worth = Caravan.Worth(city);
                if (UiKit.Button(new Rect(win.x + 444f, win.y + 96f + row * 40f, 334f, 36f), "Sell the whole load  (" + Economy.Fmt(worth) + " gold)", "cv.sellall", true, UiKit.Blue, UiKit.CentreSmall)) SellAll(p);
            }

            // ---- rank and rules
            float by = win.yMax - 198f;
            UiKit.Inset(new Rect(win.x + 22f, by, win.width - 44f, 126f));
            int rank = Caravan.Rank;
            bool top = rank >= Caravan.RankNames.Length - 1;
            UiKit.Text(new Rect(win.x + 36f, by + 6f, 360f, 24f), "Rank: " + Caravan.RankNames[rank], UiKit.Head, UiKit.GoldHi);
            UiKit.Text(new Rect(win.x + 36f, by + 6f, win.width - 72f, 24f), "Profit brought home: " + Caravan.Profit.ToString("N0") + " gold   ·   runs: " + Caravan.Runs, UiKit.RightSmall, UiKit.Dim);
            float part = top ? 1f : (Caravan.Profit - Caravan.RankProfit[rank]) / (float)(Caravan.RankProfit[rank + 1] - Caravan.RankProfit[rank]);
            UiKit.Meter(new Rect(win.x + 36f, by + 36f, win.width - 72f, 12f), part, new Color(0.8f, 0.62f, 0.16f));
            UiKit.Text(new Rect(win.x + 36f, by + 52f, win.width - 72f, 20f), top ? "The highest rank: the camel carries " + Caravan.Capacity + " crates."
                : "Next: " + Caravan.RankNames[rank + 1] + " at " + Caravan.RankProfit[rank + 1].ToString("N0") + " gold of profit (the camel then carries " + Caravan.RankCrates[rank + 1] + " crates).", UiKit.Small, UiKit.Dim);
            UiKit.Text(new Rect(win.x + 36f, by + 74f, win.width - 72f, 20f), "A loaded caravan cannot use the teleporter. Raiders wait on the road between the cities.", UiKit.Small, UiKit.Paper);
            UiKit.Text(new Rect(win.x + 36f, by + 96f, win.width - 72f, 20f), "If you fall, half the load is lost. Goods sold back where they were bought return only four fifths of their price.", UiKit.Small, UiKit.Paper);

            UiKit.Text(new Rect(win.x + 22f, win.yMax - 62f, 300f, 24f), "Your gold: " + p.Gold.ToString("N0"), UiKit.Label, new Color(1f, 0.85f, 0.35f));
            if (Note != "") UiKit.Text(new Rect(win.x + 22f, win.yMax - 38f, win.width - 220f, 24f), Note, UiKit.Small, UiKit.Bad);
            if (UiKit.Button(new Rect(win.xMax - 192f, win.yMax - 58f, 170f, 38f), "Close", "cv.close")) Close();
        }

        /// <summary>Load crates of a good at the master spoken with. Returns "" or why not.</summary>
        public static string Buy(Player p, string id, int n)
        {
            Note = Caravan.Buy(p, City, id, n);
            if (Note == "") Hud.Log("Loaded " + n + " × " + Caravan.Get(id).Name + ".");
            return Note;
        }

        public static string Sell(Player p, string id)
        {
            int n = Caravan.Count(id);
            int before = Caravan.Rank;
            var g = Caravan.Get(id);
            Note = Caravan.Sell(p, City, id, n, out int got);
            if (Note != "") return Note;
            if (g != null && g.Home != City && !Caravan.Loaded) Caravan.Runs++;
            Hud.Log("Sold " + n + " × " + g.Name + " for " + Economy.Fmt(got) + " gold.");
            if (Caravan.Rank > before) Hud.Log("Caravan rank: " + Caravan.RankNames[Caravan.Rank] + ". The camel now carries " + Caravan.Capacity + " crates.");
            return "";
        }

        public static int SellAll(Player p)
        {
            int got = Caravan.SellAll(p, City);
            Note = "";
            Hud.Log("The load is sold for " + Economy.Fmt(got) + " gold.");
            return got;
        }
    }
}
