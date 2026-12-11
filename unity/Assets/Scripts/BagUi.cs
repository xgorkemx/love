using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The bag, the equipment, a merchant's window, the two potion keys and
    /// the item tooltip. Drawn by the Hud on its 900-pixel-high canvas.
    /// </summary>
    public static class BagUi
    {
        public static bool BagOpen;
        public static string Shop = "";         // the open merchant's catalogue, or ""
        public static Person Keeper;
        public static string Note = "";
        public static bool NoteGood;
        static int page, tab;
        static Vector2 scroll;
        static int dragBag = -1;                // bag slot being dragged
        static string dragWorn = "";            // or the equipment slot
        static string tipKey = "";
        static int tipN, tipPrice, tipPlus;
        static Dictionary<string, int> tipOpts;
        static string tipHint = "";

        /// <summary>The bag slot being dragged, or -1.</summary>
        public static int DragBag => dragBag;
        /// <summary>The equipment slot whose piece is being dragged, or "".</summary>
        public static string DragWorn => dragWorn;

        /// <summary>Lift what is worn in a slot with the pointer (the Character window's slots do this too).</summary>
        public static void BeginWornDrag(string slot) => dragWorn = slot;

        /// <summary>Before the windows of a frame are drawn: no tooltip is asked for yet.</summary>
        public static void NewFrame() => tipKey = "";

        const float Cell = 50f, Gap = 4f, Step = Cell + Gap;
        static readonly Color Panel = new Color(0.07f, 0.08f, 0.1f, 0.94f);
        static readonly Color Bar = new Color(0.16f, 0.13f, 0.08f, 0.96f);
        static readonly Color SlotBg = new Color(0.02f, 0.02f, 0.03f, 0.75f);
        static readonly Color Gold = new Color(1f, 0.85f, 0.35f);

        public static bool ShopOpen => Shop != "";

        public static Rect BagRect(float w) => new Rect(w - 458f, 232f, 444f, 446f);
        public static Rect ShopRect() => new Rect(20f, 150f, 520f, 600f);
        static Rect QuickRect(float w, int i) => new Rect(w * 0.5f - 340f + i * 50f, Hud.RefH - 88f, 46f, 46f);

        /// <summary>Whether a point of the canvas is over one of these windows.</summary>
        public static bool Contains(Vector2 m, float w)
        {
            if (BagOpen && BagRect(w).Contains(m)) return true;
            if (ShopOpen && ShopRect().Contains(m)) return true;
            if (AlchemyUi.Contains(m, w)) return true;
            return QuickRect(w, 0).Contains(m) || QuickRect(w, 1).Contains(m) || dragBag >= 0 || dragWorn != "";
        }

        public static void OpenShop(Person keeper)
        {
            MMORPGWindowManager.Opening("shop");
            Keeper = keeper;
            Shop = keeper.Shop;
            tab = 0;
            scroll = Vector2.zero;
            Note = "";
            BagOpen = true;
            Sfx.Play("ui_click", 0.6f);
        }

        public static void CloseShop()
        {
            Shop = "";
            Keeper = null;
        }

        /// <summary>Closes the topmost of these windows; false when none was open.</summary>
        public static bool CloseOne()
        {
            if (ShopOpen)
            {
                CloseShop();
                return true;
            }
            if (BagOpen)
            {
                BagOpen = false;
                return true;
            }
            return false;
        }

        public static void Tick(Player p)
        {
            if (ShopOpen && (Keeper == null || !p.Alive || p.Travelling || (Keeper.transform.position - p.transform.position).magnitude > 7f)) CloseShop();
        }

        static void Say(string msg, bool good)
        {
            Note = msg;
            NoteGood = good;
            Hud.Log(msg);
            Sfx.Play(good ? "coin" : "ui_click", good ? 0.5f : 0.6f);
        }

        // ------------------------------------------------------------ drawing

        public static void Draw(Hud h, Player p)
        {
            var e = Event.current;
            Quick(h, p);
            AlchemyUi.Draw(h, p);               // first, so that what is let go over its slots lands there
            if (ShopOpen) ShopWindow(h, p);
            if (BagOpen) BagWindow(h, p);
            // what is being carried follows the pointer
            string held = dragBag >= 0 && Items.Bag[dragBag] != null ? Items.Bag[dragBag].Key : (dragWorn != "" && Items.Worn.ContainsKey(dragWorn) ? Items.Worn[dragWorn] : "");
            if (held != "" && e.type == EventType.Repaint)
                GUI.DrawTexture(new Rect(e.mousePosition.x - 22f, e.mousePosition.y - 22f, 44f, 44f), Icons.For(held), ScaleMode.ScaleToFit, true, 0f, Icons.TintFor(held), 0f, 0f);
            if (e.rawType == EventType.MouseUp && e.button == 0)
            {
                dragBag = -1;
                dragWorn = "";
            }
            if (tipKey != "" && held == "" && e.type == EventType.Repaint) Tooltip(h, p);
        }

        /// <summary>The colour of an enhancement level: its glow's, kept bright enough to read.</summary>
        public static Color PlusColour(int plus)
        {
            Color c = G.Col(J.Get(Wardrobe.Level(plus), "c"));
            return Color.Lerp(c, Color.white, 0.35f);
        }

        static void Slot(Hud h, Rect r, string key, int n, string ghost, int plus = 0)
        {
            if (Event.current.type != EventType.Repaint) return;
            h.Box(r, SlotBg, 5f);
            if (key != "")
            {
                Color rc = Items.RarityColour(key);
                GUI.DrawTexture(r, h.White, ScaleMode.StretchToFill, true, 0f, new Color(rc.r, rc.g, rc.b, 0.7f), 1.5f, 5f);
                GUI.DrawTexture(new Rect(r.x + 4f, r.y + 4f, r.width - 8f, r.height - 8f), Icons.For(key), ScaleMode.ScaleToFit, true, 0f, Icons.TintFor(key), 0f, 0f);
                if (n > 1) h.Text(new Rect(r.x, r.yMax - 19f, r.width - 4f, 18f), n.ToString(), h.Right, Color.white);
                if (plus > 0) h.Text(new Rect(r.x + 4f, r.y + 1f, r.width, 18f), "+" + plus, h.Small2, PlusColour(plus));
            }
            else
            {
                GUI.DrawTexture(r, h.White, ScaleMode.StretchToFill, true, 0f, new Color(1f, 1f, 1f, 0.12f), 1f, 5f);
                if (ghost != "")
                    GUI.DrawTexture(new Rect(r.x + 8f, r.y + 8f, r.width - 16f, r.height - 16f), Icons.Shape(ghost), ScaleMode.ScaleToFit, true, 0f, new Color(1f, 1f, 1f, 0.13f), 0f, 0f);
            }
        }

        public static void Tip(string key, int n, int price, string hint, int plus = 0, Dictionary<string, int> opts = null)
        {
            tipPlus = plus;
            tipOpts = opts;
            tipKey = key;
            tipN = n;
            tipPrice = price;
            tipHint = hint;
        }

        static bool Close(Hud h, Rect win)
        {
            if (!GUI.Button(new Rect(win.xMax - 34f, win.y + 5f, 28f, 26f), "×", h.Button)) return false;
            Sfx.Play("ui_click", 0.6f);
            return true;
        }

        static void BagWindow(Hud h, Player p)
        {
            var e = Event.current;
            Rect win = BagRect(h.W);
            h.Box(win, Panel, 10f);
            h.Box(new Rect(win.x, win.y, win.width, 36f), Bar, 10f);
            h.Text(new Rect(win.x, win.y + 4f, win.width, 28f), "Bag", h.Head, new Color(1f, 0.86f, 0.5f));
            if (Close(h, win))
            {
                BagOpen = false;
                return;
            }

            // what is worn: two rows of six
            float x0 = win.x + 10f, y0 = win.y + 44f;
            for (int i = 0; i < Items.Slots.Count; i++)
            {
                string slot = Items.Slots[i];
                var r = new Rect(x0 + (i % 6) * Step, y0 + (i / 6) * Step, Cell, Cell);
                Items.Worn.TryGetValue(slot, out string key);
                string accepts = Items.SlotAccepts(slot);
                Slot(h, r, dragWorn == slot ? "" : (key ?? ""), 1, accepts == "weapon" ? "sword" : accepts, Items.PlusOf(slot));
                if (!r.Contains(e.mousePosition)) continue;
                if (key != null) Tip(key, 1, -1, "Right-click: take off", Items.PlusOf(slot), Items.OptsOf(slot));
                if (e.type == EventType.MouseDown && key != null)
                {
                    if (e.button == 1 || e.clickCount >= 2) TakeOff(p, slot, -1);
                    else dragWorn = slot;
                    e.Use();
                }
                else if (e.type == EventType.MouseUp && e.button == 0 && dragBag >= 0)
                {
                    Wear(p, dragBag, slot);
                    dragBag = -1;
                    e.Use();
                }
            }
            // the character's numbers, beside the equipment
            float sx = x0 + 6f * Step + 6f;
            string[] rows =
            {
                "Attack   " + p.Stat("atk"), "Defence  " + p.Stat("def"), "Life   " + p.Stat("maxHP"),
                "Mana   " + p.Stat("maxMP"),
            };
            for (int i = 0; i < rows.Length; i++)
                h.Text(new Rect(sx, y0 + i * 20f, 104f, 20f), rows[i], h.Small2, new Color(0.9f, 0.9f, 0.85f));
            // the whole sheet is in the Character window
            if (GUI.Button(new Rect(sx, y0 + 82f, 100f, 22f), "Character  " + KeyboardInputManager.Hint("character"), smallButton ?? (smallButton = new GUIStyle(h.Button) { fontSize = 12 })))
                MMORPGWindowManager.Toggle("character");

            // pages and sorting
            float ty = y0 + 2f * Step + 4f;
            for (int i = 0; i < Items.Pages; i++)
            {
                GUI.color = i == page ? new Color(1f, 0.9f, 0.6f) : Color.white;
                if (GUI.Button(new Rect(x0 + i * 44f, ty, 40f, 26f), (i + 1).ToString(), h.Button))
                {
                    page = i;
                    Sfx.Play("ui_click", 0.5f);
                }
            }
            GUI.color = Color.white;
            if (GUI.Button(new Rect(win.xMax - 70f, ty, 60f, 26f), "Sort", h.Button))
            {
                Items.Sort();
                Sfx.Play("ui_click", 0.5f);
            }
            GUI.color = AlchemyUi.Open ? new Color(0.65f, 1f, 0.92f) : Color.white;
            if (GUI.Button(new Rect(win.xMax - 164f, ty, 90f, 26f), "Alchemy", h.Button)) AlchemyUi.Show(!AlchemyUi.Open);
            GUI.color = Color.white;
            h.Text(new Rect(x0 + 134f, ty + 2f, 150f, 22f), "Gold  " + Economy.Fmt(p.Gold), h.Label, Gold);

            // the bag itself
            float gy = ty + 34f;
            int first = page * Items.PageSize;
            for (int i = 0; i < Items.PageSize; i++)
            {
                int idx = first + i;
                if (idx >= Items.Bag.Length) break;
                var r = new Rect(x0 + (i % Items.Cols) * Step, gy + (i / Items.Cols) * Step, Cell, Cell);
                var st = Items.Bag[idx];
                Slot(h, r, st != null && dragBag != idx ? st.Key : "", st != null ? st.N : 0, "", st != null ? st.Plus : 0);
                if (AlchemyUi.Open && st != null && st == AlchemyUi.Piece && e.type == EventType.Repaint)
                    GUI.DrawTexture(r, h.White, ScaleMode.StretchToFill, true, 0f, new Color(0.45f, 0.95f, 0.85f, 0.9f), 2f, 5f);
                if (!r.Contains(e.mousePosition)) continue;
                bool forAlchemy = AlchemyUi.Open && st != null && (Alchemy.Category(st.Key) != "" || Alchemy.Material(st.Key, out string _) != null);
                if (st != null)
                {
                    string kind = Items.Kind(st.Key);
                    Tip(st.Key, st.N, -1, forAlchemy ? "Right-click: place in the alchemy window" : ShopOpen ? "Right-click: sell" : (kind == "equip" ? "Right-click: wear" : (kind == "consumable" ? "Right-click: use" : "")), st.Plus, st.Opts);
                }
                if (e.type == EventType.MouseDown && st != null)
                {
                    if (e.button == 1) { if (forAlchemy) AlchemyUi.Offer(idx); else if (ShopOpen) SellSlot(p, idx); else p.UseBagSlot(idx); }
                    else if (e.clickCount >= 2) p.UseBagSlot(idx);
                    else dragBag = idx;
                    e.Use();
                }
                else if (e.type == EventType.MouseUp && e.button == 0)
                {
                    if (dragBag >= 0) Items.Move(dragBag, idx);
                    else if (dragWorn != "") TakeOff(p, dragWorn, idx);
                    dragBag = -1;
                    dragWorn = "";
                    e.Use();
                }
            }
        }

        static GUIStyle smallButton;

        static void Wear(Player p, int idx, string slot) => WearFromBag(p, idx, slot);
        static void TakeOff(Player p, string slot, int idx) => TakeOffSlot(p, slot, idx);

        /// <summary>Put on the piece in a bag slot (into `slot`, or where it belongs); "" or why it cannot be.</summary>
        public static string WearFromBag(Player p, int idx, string slot)
        {
            var st = Items.Bag[idx];
            if (st == null) return "Nothing there.";
            string name = Items.Title(st.Key, st.Plus);
            string why = Items.EquipFrom(idx, p.Level, slot);
            Say(why != "" ? why : "Equipped " + name + ".", why == "");
            p.EquipmentChanged();
            return why;
        }

        /// <summary>Take off what is worn in a slot, into a bag slot (or the first free one); "" or why it cannot be.</summary>
        public static string TakeOffSlot(Player p, string slot, int idx)
        {
            string why = Items.Unequip(slot, p.Level, idx);
            if (why != "") Say(why, false);
            else Sfx.Play("ui_click", 0.5f);
            p.EquipmentChanged();
            return why;
        }

        static void SellSlot(Player p, int idx)
        {
            bool ok = Economy.Sell(p, idx, out string msg);
            Say(msg, ok);
        }

        static void ShopWindow(Hud h, Player p)
        {
            var e = Event.current;
            Rect win = ShopRect();
            var tabs = Economy.Tabs(Shop);
            h.Box(win, Panel, 10f);
            h.Box(new Rect(win.x, win.y, win.width, 36f), Bar, 10f);
            h.Text(new Rect(win.x, win.y + 4f, win.width, 28f), Economy.Title(Shop), h.Head, new Color(1f, 0.86f, 0.5f));
            if (Close(h, win))
            {
                CloseShop();
                return;
            }
            float x0 = win.x + 10f;
            float tw = (win.width - 20f) / Mathf.Max(1, tabs.Count);
            for (int i = 0; i < tabs.Count; i++)
            {
                GUI.color = i == tab ? new Color(1f, 0.9f, 0.6f) : Color.white;
                if (GUI.Button(new Rect(x0 + i * tw, win.y + 42f, tw - 4f, 28f), tabs[i].Label, h.Button))
                {
                    tab = i;
                    scroll = Vector2.zero;
                    Sfx.Play("ui_click", 0.5f);
                }
            }
            GUI.color = Color.white;
            if (tab >= tabs.Count) tab = 0;
            var list = tabs.Count > 0 ? tabs[tab].Items : new List<KeyValuePair<string, int>>();

            const float RowH = 56f;
            var view = new Rect(x0, win.y + 78f, win.width - 20f, 392f);
            var inner = new Rect(0f, 0f, view.width - 18f, list.Count * RowH);
            bool overView = view.Contains(e.mousePosition);
            scroll = GUI.BeginScrollView(view, scroll, inner);
            for (int i = 0; i < list.Count; i++)
            {
                string key = list[i].Key;
                int price = list[i].Value;
                object it = Items.Item(key);
                var row = new Rect(0f, i * RowH, inner.width, RowH - 4f);
                if (row.yMax < scroll.y || row.y > scroll.y + view.height) continue;
                bool usable = Items.Kind(key) != "equip" || (Items.CanUseClass(it) && p.Level >= J.I(it, "level", 1));
                h.Box(row, new Color(1f, 1f, 1f, 0.05f), 6f);
                Slot(h, new Rect(row.x + 3f, row.y + 3f, 46f, 46f), key, 1, "");
                Color nc = Items.RarityColour(key);
                if (!usable) nc = new Color(nc.r * 0.8f, nc.g * 0.8f, nc.b * 0.8f);
                h.Text(new Rect(row.x + 58f, row.y + 4f, 260f, 22f), Items.Name(key), h.Label, nc);
                string sub = Items.Kind(key) == "equip" ? "Lv " + J.I(it, "level", 1) + "  " + string.Join(", ", Items.StatLines(it).ToArray()).Replace("Physical Def", "PDef").Replace("Magical Def", "MDef").Replace("Max ", "") : J.S(it, "desc");
                if (!Items.CanUseClass(it)) sub = "Not for your class";
                h.Text(new Rect(row.x + 58f, row.y + 26f, inner.width - 160f, 20f), sub, h.Small2, usable ? new Color(0.72f, 0.72f, 0.7f) : new Color(1f, 0.5f, 0.45f));
                h.Text(new Rect(row.x + inner.width - 200f, row.y + 4f, 100f, 22f), Economy.Fmt(price), h.Right, p.Gold >= price ? Gold : new Color(1f, 0.45f, 0.4f));
                bool many = Items.MaxStack(key) > 1;
                if (GUI.Button(new Rect(row.x + inner.width - 94f, row.y + 9f, many ? 42f : 88f, 34f), many ? "×1" : "Buy", h.Button)) BuyItem(p, key, 1);
                if (many && GUI.Button(new Rect(row.x + inner.width - 48f, row.y + 9f, 42f, 34f), "×10", h.Button)) BuyItem(p, key, 10);
                if (overView && row.Contains(e.mousePosition) && e.mousePosition.x < row.x + inner.width - 98f) Tip(key, 1, price, "");
            }
            GUI.EndScrollView();

            // buy back what was just sold
            float by = view.yMax + 8f;
            h.Text(new Rect(x0, by + 14f, 90f, 22f), "Buy back", h.Label, new Color(0.8f, 0.8f, 0.78f));
            for (int i = 0; i < Economy.BuybackSize; i++)
            {
                var r = new Rect(x0 + 94f + i * Step, by, Cell, Cell);
                var sold = i < Economy.Buyback.Count ? Economy.Buyback[i] : null;
                Slot(h, r, sold != null ? sold.Key : "", sold != null ? sold.N : 0, "", sold != null ? sold.Plus : 0);
                if (sold == null || !r.Contains(e.mousePosition)) continue;
                Tip(sold.Key, sold.N, sold.Price, "Click: buy back", sold.Plus, sold.Opts);
                if (e.type == EventType.MouseDown)
                {
                    bool ok = Economy.BuyBack(p, i, out string msg);
                    Say(msg, ok);
                    e.Use();
                }
            }
            h.Text(new Rect(win.xMax - 170f, by + 14f, 160f, 22f), "Gold  " + Economy.Fmt(p.Gold), h.Right, Gold);
            if (Note != "") h.Text(new Rect(x0, by + 58f, win.width - 20f, 22f), Note, h.Label, NoteGood ? new Color(0.55f, 0.9f, 0.6f) : new Color(1f, 0.5f, 0.45f));
            h.Text(new Rect(x0, win.yMax - 26f, win.width - 20f, 20f), "Right-click an item in your bag to sell it.", h.Small2, new Color(1f, 1f, 1f, 0.55f));
        }

        static void BuyItem(Player p, string key, int n)
        {
            bool ok = Economy.Buy(p, Shop, key, n, out string msg);
            Say(msg, ok);
        }

        /// <summary>The two potion keys, above the experience bar.</summary>
        static void Quick(Hud h, Player p)
        {
            var e = Event.current;
            string[] keys = { "hpPotion", "mpPotion" };
            for (int i = 0; i < 2; i++)
            {
                Rect r = QuickRect(h.W, i);
                int n = Items.Count(keys[i]);
                if (e.type == EventType.Repaint)
                {
                    h.Box(r, new Color(0.05f, 0.06f, 0.08f, 0.7f), 6f);
                    Color tint = Icons.TintFor(keys[i]);
                    if (n == 0) tint.a = 0.25f;
                    GUI.DrawTexture(new Rect(r.x + 5f, r.y + 5f, r.width - 10f, r.height - 10f), Icons.For(keys[i]), ScaleMode.ScaleToFit, true, 0f, tint, 0f, 0f);
                    if (p.PotionWait > 0f) h.Box(new Rect(r.x, r.y, r.width, r.height * Mathf.Clamp01(p.PotionWait / 1.5f)), new Color(0f, 0f, 0f, 0.6f), 6f);
                    h.Text(new Rect(r.x + 4f, r.y + 1f, 20f, 18f), i == 0 ? "Q" : "W", h.Small2, new Color(1f, 1f, 1f, 0.8f));
                    h.Text(new Rect(r.x, r.yMax - 19f, r.width - 4f, 18f), n.ToString(), h.Right, n > 0 ? Color.white : new Color(1f, 0.5f, 0.45f));
                }
                if (!r.Contains(e.mousePosition)) continue;
                Tip(keys[i], n, -1, "Key " + (i == 0 ? "Q" : "W") + ": use");
                if (e.type == EventType.MouseDown && e.button == 0)
                {
                    p.UsePotion(keys[i]);
                    e.Use();
                }
            }
        }

        static void Tooltip(Hud h, Player p)
        {
            var lines = Items.Tooltip(tipKey, tipN, p.Level, tipPrice, tipPlus, tipOpts);
            if (tipHint != "") lines.Add(new KeyValuePair<string, Color>(tipHint, new Color(0.65f, 0.8f, 1f)));
            h.TipBox(lines, Items.RarityColour(tipKey));
        }
    }
}
