using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The inventory window, a merchant's window, the two potion keys and the
    /// item tooltip. Drawn by the Hud on its 900-pixel-high canvas.
    ///
    /// The inventory is laid out as the first client's was: the three pages
    /// of the bag down the left, and beside them the character's own living
    /// figure with what it wears round it (weapon and shield above; head,
    /// chest, legs, earring and ring on the left; shoulders, hands, feet,
    /// the second earring and ring facing the first, and the necklace on
    /// the right) and the three Avatar slots
    /// (headpiece, outfit, companion) under its feet. Where another window
    /// needs the room the figure's side folds away and the pages stay.
    /// </summary>
    public static class BagUi
    {
        public static bool BagOpen;
        public static string Shop = "";         // the open merchant's catalogue, or ""
        public static Person Keeper;
        public static string Note = "";
        public static bool NoteGood;
        static int page, tab;
        static int pick = -1;                   // the Avatar slot (of Looks) whose wardrobe is open, or -1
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
        /// <summary>The page of the bag that is shown.</summary>
        public static int Page { get => page; set => page = Mathf.Clamp(value, 0, Items.Pages - 1); }
        /// <summary>The Avatar slot whose wardrobe is open, or -1.</summary>
        public static int Picking => pick;

        /// <summary>Lift what is worn in a slot with the pointer (the Character window's slots do this too).</summary>
        public static void BeginWornDrag(string slot) => dragWorn = slot;

        /// <summary>Before the windows of a frame are drawn: no tooltip is asked for yet.</summary>
        public static void NewFrame() => tipKey = "";

        public const float Cell = 50f, Gap = 4f, Step = Cell + Gap;      // a slot of the bag
        public const float Eq = 56f;                                      // a slot of what is worn
        const float ShopCell = 50f, ShopStep = 54f;
        const float Pad = 14f, Top = 50f, Bottom = 12f, High = 586f, Figure = 228f;      // the window ends above the skill bar
        static readonly Color Teal = new Color(0.45f, 0.95f, 0.85f);

        public static bool ShopOpen => Shop != "";

        // ------------------------------------------------------------ where everything stands

        /// <summary>Slot, the side of the figure it stands on (T above, L, R) and its place there.</summary>
        public static readonly string[][] Doll =
        {
            new[] { "weapon", "T", "0" }, new[] { "shield", "T", "1" },
            new[] { "head", "L", "0" }, new[] { "chest", "L", "1" }, new[] { "legs", "L", "2" }, new[] { "earring", "L", "3" }, new[] { "ring", "L", "4" },
            new[] { "shoulders", "R", "0" }, new[] { "hands", "R", "1" }, new[] { "feet", "R", "2" }, new[] { "earring2", "R", "3" }, new[] { "ring2", "R", "4" },
            new[] { "necklace", "R", "5" },
        };
        /// <summary>The Avatar slots from left to right, as slots of Looks: headpiece, outfit, companion.</summary>
        public static readonly int[] AvatarOrder = { 1, 0, 2 };
        static readonly string[] avatarGhost = { "chest", "head", "necklace" };      // by Looks slot

        static float BagWide => Items.Cols * Step - Gap + 16f;
        static float DollWide => 2f * Eq + Figure + 32f;

        /// <summary>
        /// The figure's side is put away while a window that has a figure of
        /// its own, or needs the middle of the screen, is open.
        /// </summary>
        public static bool Folded => CharacterWindowController.Open || LookUi.Open || PetUi.Open || QuestUi.DialogOpen || (AlchemyUi.Open && ShopOpen);
        /// <summary>Whether the window shows the character's living picture now.</summary>
        public static bool ShowsFigure => (BagOpen || UIAnimationController.Shown("bag") > 0.01f) && !Folded;

        public static Rect BagRect(float w)
        {
            float wide = Pad + BagWide + Pad + (Folded ? 0f : 12f + DollWide);
            return new Rect(w - 14f - wide, 212f, wide, High);
        }
        public static Rect ColumnRect(Rect win) => new Rect(win.x + Pad, win.y + Top, BagWide, win.height - Top - Bottom);
        public static Rect TabRect(Rect win, int i)
        {
            Rect c = ColumnRect(win);
            float tw = (c.width - (Items.Pages - 1) * 4f) / Items.Pages;
            return new Rect(c.x + i * (tw + 4f), c.y, tw, 30f);
        }
        public static Rect WellRect(Rect win)
        {
            Rect c = ColumnRect(win);
            return new Rect(c.x, c.y + 36f, c.width, Items.Rows * Step - Gap + 16f);
        }
        /// <summary>The i-th slot of the page shown.</summary>
        public static Rect CellRect(Rect win, int i)
        {
            Rect g = WellRect(win);
            return new Rect(g.x + 8f + (i % Items.Cols) * Step, g.y + 8f + (i / Items.Cols) * Step, Cell, Cell);
        }
        public static Rect FootRect(Rect win)
        {
            Rect g = WellRect(win);
            return new Rect(g.x, g.yMax + 8f, g.width, 36f);
        }
        public static Rect DollRect(Rect win) => new Rect(win.x + Pad + BagWide + 12f, win.y + Top, DollWide, win.height - Top - Bottom);
        public static Rect DollSlot(Rect win, string slot)
        {
            Rect d = DollRect(win);
            foreach (var l in Doll)
            {
                if (l[0] != slot) continue;
                int at = l[2][0] - '0';
                if (l[1] == "T") return new Rect(at == 0 ? d.x + 8f : d.xMax - Eq - 8f, d.y + 8f, Eq, Eq);
                return new Rect(l[1] == "L" ? d.x + 8f : d.xMax - Eq - 8f, d.y + Eq + 22f + at * (Eq + 8f), Eq, Eq);
            }
            return new Rect(0f, 0f, 0f, 0f);
        }
        /// <summary>The n-th Avatar slot from the left.</summary>
        public static Rect AvatarRect(Rect win, int n)
        {
            Rect d = DollRect(win);
            return new Rect(d.center.x - 1.5f * Eq - 10f + n * (Eq + 10f), d.yMax - Eq - 10f, Eq, Eq);
        }
        public static Rect TurnRect(Rect win)
        {
            Rect d = DollRect(win);
            return new Rect(d.center.x - 92f, d.yMax - Eq - 10f - 36f, 184f, 28f);
        }
        public static Rect FigureRect(Rect win)
        {
            Rect d = DollRect(win);
            float top = d.y + Eq + 16f;
            return new Rect(d.x + Eq + 16f, top, Figure, TurnRect(win).y - 6f - top);
        }
        public static Rect ShopRect() => new Rect(20f, 150f, 520f, 600f);
        static Rect QuickRect(float w, int i) => new Rect(w * 0.5f - 340f + i * 50f, Hud.RefH - 88f, 46f, 46f);

        /// <summary>Whether a point of the canvas is over one of these windows.</summary>
        public static bool Contains(Vector2 m, float w)
        {
            if ((BagOpen || UIAnimationController.Shown("bag") > 0.01f) && BagRect(w).Contains(m)) return true;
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
            ShopWindow(h, p);                   // also while it closes
            BagWindow(h, p);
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

        public static void Tip(string key, int n, int price, string hint, int plus = 0, Dictionary<string, int> opts = null)
        {
            tipPlus = plus;
            tipOpts = opts;
            tipKey = key;
            tipN = n;
            tipPrice = price;
            tipHint = hint;
        }

        // ------------------------------------------------------------ the inventory window

        static void BagWindow(Hud h, Player p)
        {
            Rect win = BagRect(h.W);
            if (!BagOpen) pick = -1;
            if (!UIAnimationController.Begin("bag", BagOpen, win)) return;
            UiKit.Ready(h);
            bool folded = Folded;
            if (folded) pick = -1;
            // the wardrobe of an Avatar slot lies over the figure: it answers the mouse first
            Rect? fly = pick >= 0 ? FlyRect(win, pick) : (Rect?)null;
            Rect whole = new Rect(0f, 0f, h.W, Hud.RefH);
            if (fly.HasValue && BagOpen) FlyInput(p, win, fly.Value);
            if (pick < 0) fly = null;
            UiKit.Mask = !BagOpen ? whole : fly;

            UiKit.Window(win, "Inventory");
            if (!folded) UiKit.Text(new Rect(win.xMax - 330f, win.y + 8f, 280f, 28f), "key " + KeyboardInputManager.Hint("bag"), UiKit.RightSmall, UiKit.Dim);
            if (UiKit.CloseButton(win, "bag")) BagOpen = false;

            Pages(p, win);
            if (!folded) Paperdoll(h, p, win);

            UiKit.Mask = !BagOpen ? whole : (Rect?)null;
            if (fly.HasValue) FlyDraw(win, fly.Value);
            UiKit.Mask = null;
            UIAnimationController.End();
        }

        /// <summary>One slot of the bag: the frame in the colour of the piece's rarity, its picture, how many, its enhancement.</summary>
        static void Cellule(Rect r, Stack st, bool carried, float hov, bool drop)
        {
            if (Event.current.type != EventType.Repaint) return;
            UiKit.Box(r, UiKit.Ink, 6f);
            if (st != null && !carried)
            {
                Color rc = Items.RarityColour(st.Key);
                UiKit.Box(new Rect(r.x + 2f, r.y + r.height * 0.5f, r.width - 4f, r.height * 0.5f - 2f), new Color(rc.r, rc.g, rc.b, 0.07f + 0.06f * hov), 5f);
                UiKit.Frame(r, new Color(rc.r, rc.g, rc.b, 0.62f + 0.38f * hov), 1.5f, 6f);
                UiKit.Box(new Rect(r.x + 2f, r.y + 2f, r.width - 4f, r.height - 4f), new Color(1f, 1f, 1f, 0.04f), 5f);
                UiKit.Pic(new Rect(r.x + 4f, r.y + 4f, r.width - 8f, r.height - 8f), Icons.For(st.Key), Icons.TintFor(st.Key));
                if (st.N > 1) UiKit.Text(new Rect(r.x, r.yMax - 19f, r.width - 4f, 18f), st.N.ToString(), UiKit.RightSmall, Color.white);
                if (st.Plus > 0) UiKit.Text(new Rect(r.x + 4f, r.y + 1f, r.width, 18f), "+" + st.Plus, UiKit.Small, PlusColour(st.Plus));
            }
            else UiKit.Frame(r, new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.16f + 0.3f * hov), 1f, 6f);
            if (drop) UiKit.Frame(r, new Color(UiKit.GoldHi.r, UiKit.GoldHi.g, UiKit.GoldHi.b, UIAnimationController.Pulse(7f)), 2f, 6f);
        }

        /// <summary>The left of the window: the page tabs, the page's slots, and sorting, alchemy and the gold under them.</summary>
        static void Pages(Player p, Rect win)
        {
            var e = Event.current;
            for (int i = 0; i < Items.Pages; i++)
                if (UiKit.Tab(TabRect(win, i), "Page " + (i + 1), i == page, "bag.page" + i, UiKit.Gold)) page = i;

            UiKit.Inset(WellRect(win));
            int first = page * Items.PageSize;
            bool carrying = dragBag >= 0 || dragWorn != "";
            for (int i = 0; i < Items.PageSize; i++)
            {
                int idx = first + i;
                if (idx >= Items.Bag.Length) break;
                Rect r = CellRect(win, i);
                var st = Items.Bag[idx];
                bool over = UiKit.Over(r);
                Cellule(r, st, dragBag == idx, UIAnimationController.Hover("bag.cell" + i, over), over && carrying && dragBag != idx);
                if (AlchemyUi.Open && st != null && st == AlchemyUi.Piece && e.type == EventType.Repaint)
                    UiKit.Frame(r, new Color(Teal.r, Teal.g, Teal.b, 0.9f), 2f, 6f);
                if (!over) continue;
                bool forAlchemy = AlchemyUi.Open && st != null && (Alchemy.Category(st.Key) != "" || Alchemy.Material(st.Key, out string _) != null);
                if (st != null)
                {
                    string kind = Items.Kind(st.Key);
                    Tip(st.Key, st.N, -1, forAlchemy ? "Right-click: place in the alchemy window" : ShopOpen ? "Right-click: sell" : (kind == "equip" ? "Right-click: wear" : (kind == "consumable" ? "Right-click: use" : (kind == "pet" ? (Pets.IsOut(Pets.OfItem(st.Key)) ? "Double-click: send back" : "Double-click: call") : ""))), st.Plus, st.Opts);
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

            Rect foot = FootRect(win);
            UiKit.Inset(foot);
            Rect sort = new Rect(foot.x + 4f, foot.y + 4f, 44f, 28f), alch = new Rect(foot.x + 51f, foot.y + 4f, 64f, 28f);
            if (UiKit.Button(sort, "Sort", "bag.sort", true, null, UiKit.CentreSmall)) Items.Sort();
            if (UiKit.Over(sort)) SkillTooltipController.AskText("Sort every page: equipment by slot and level, then\npotions and the rest; part stacks are joined.");
            if (UiKit.Button(alch, "Alchemy", "bag.alchemy", true, AlchemyUi.Open ? Teal : (Color?)null, UiKit.CentreSmall)) AlchemyUi.Show(!AlchemyUi.Open);
            if (UiKit.Over(alch)) SkillTooltipController.AskText("The alchemy window (" + KeyboardInputManager.Hint("alchemy") + "): enhance equipment with\nelixirs and add magic or attribute stones.");
            // the gold, with a coin after it
            UiKit.Text(new Rect(alch.xMax + 2f, foot.y + 7f, foot.xMax - 26f - alch.xMax - 2f, 22f), Economy.Fmt(p.Gold), UiKit.Right, UiKit.Paper);
            if (e.type == EventType.Repaint)
            {
                Rect coin = new Rect(foot.xMax - 21f, foot.y + 11f, 14f, 14f);
                UiKit.Box(coin, UiKit.Gold, 7f);
                UiKit.Frame(coin, UiKit.GoldLo, 1.2f, 7f);
                UiKit.Box(new Rect(coin.x + 4f, coin.y + 4f, 6f, 6f), UiKit.GoldHi, 3f);
            }
            if (UiKit.Over(new Rect(alch.xMax + 2f, foot.y, foot.xMax - alch.xMax - 2f, foot.height))) SkillTooltipController.AskText("Gold");
        }

        /// <summary>The right of the window: the figure, what it wears round it, and the Avatar slots.</summary>
        static void Paperdoll(Hud h, Player p, Rect win)
        {
            Rect d = DollRect(win);
            UiKit.Inset(d);

            // who this is, between the weapon and the shield
            var b = Skills.BuildOf(Skills.Build);
            float tx = d.x + Eq + 16f, tw = Figure;
            UiKit.Text(new Rect(tx, d.y + 5f, tw, 20f), "Lv " + p.Level + "   " + (b != null ? b.Name : "Unarmed"), UiKit.CentreSmall, UiKit.GoldHi);
            UiKit.Text(new Rect(tx - 8f, d.y + 24f, tw + 16f, 20f), "ATK " + p.Stat("atk") + "   P.DEF " + p.Stat("def") + "   M.DEF " + p.Stat("mdef"), UiKit.CentreSmall, UiKit.Paper);
            UiKit.Text(new Rect(tx, d.y + 43f, tw, 20f), "HP " + p.Stat("maxHP") + "   MP " + p.Stat("maxMP"), UiKit.CentreSmall, UiKit.Dim);

            // the living picture, turned by dragging on it or with the buttons under it
            Rect fig = FigureRect(win);
            CharacterModelPreview.Draw(fig);
            var e = Event.current;
            bool wearable = dragBag >= 0 && Items.Bag[dragBag] != null && Items.Kind(Items.Bag[dragBag].Key) == "equip";
            if (wearable && UiKit.Over(fig))
            {
                // a piece let go on the figure is put on where it belongs
                if (e.type == EventType.Repaint) UiKit.Frame(fig, new Color(UiKit.Good.r, UiKit.Good.g, UiKit.Good.b, UIAnimationController.Pulse(6f)), 2f, 8f);
                if (e.type == EventType.MouseUp && e.button == 0)
                {
                    Wear(p, dragBag, "");
                    dragBag = -1;
                    e.Use();
                }
            }
            Rect t = TurnRect(win);
            if (UiKit.Button(new Rect(t.x, t.y, 44f, t.height), "◄", "bag.l")) CharacterModelPreview.Rotate(-30f);
            if (UiKit.Button(new Rect(t.x + 50f, t.y, t.width - 100f, t.height), "Front", "bag.front", true, UiKit.Blue, UiKit.CentreSmall))
            {
                CharacterModelPreview.Turn = 200f;
                CharacterModelPreview.Zoom = 0f;
            }
            if (UiKit.Button(new Rect(t.xMax - 44f, t.y, 44f, t.height), "►", "bag.r")) CharacterModelPreview.Rotate(30f);

            // what is worn, round the figure
            foreach (var l in Doll)
                EquipmentSlotController.One(p, l[0], Items.SlotLabel(l[0]), DollSlot(win, l[0]), false);

            // the Avatar slots under its feet
            Rect a0 = AvatarRect(win, 0);
            UiKit.Text(new Rect(d.x + 10f, a0.y + Eq * 0.5f - 11f, a0.x - d.x - 14f, 22f), "Avatar", UiKit.Small, UiKit.Gold);
            for (int n = 0; n < AvatarOrder.Length; n++) AvatarSlot(p, AvatarRect(win, n), AvatarOrder[n]);
        }

        // ------------------------------------------------------------ the Avatar slots

        /// <summary>The colour a costume piece is shown in: its main cloth's.</summary>
        public static Color PieceColour(string theme, int slot)
        {
            foreach (var kv in Looks.CostumeColours(Looks.Part(theme, Looks.Slots[slot]))) return Color.Lerp(kv.Value, Color.white, 0.3f);
            return UiKit.Gold;
        }

        public static string PieceName(string theme, int slot)
        {
            var t = Looks.ThemeOf(theme);
            return t != null ? Looks.PieceName(t, slot) : theme;
        }

        /// <summary>The pieces owned for an Avatar slot that the body now can wear (theme keys).</summary>
        public static List<string> OwnedPieces(int slot)
        {
            var list = new List<string>();
            foreach (var t in Looks.Themes)
                if (Looks.Has(t.Key, Looks.Slots[slot]) && Looks.CostumeExists(Looks.Part(t.Key, Looks.Slots[slot]))) list.Add(t.Key);
            return list;
        }

        /// <summary>Put an owned piece on in an Avatar slot, or take off what is there (theme ""); "" or why not.</summary>
        public static string WearPiece(int slot, string theme)
        {
            string had = Looks.WornIn(slot);
            if (theme == had) return "";
            if (theme != "" && !OwnedPieces(slot).Contains(theme))
            {
                Say("That piece is not yours to wear.", false);
                return Note;
            }
            if (Looks.Trying != "") Looks.Trying = "";
            Looks.Wear(slot, theme);
            Note = theme != "" ? "Wearing " + PieceName(theme, slot) + "." : "Took off " + PieceName(had, slot) + ".";
            NoteGood = true;
            Hud.Log(Note);
            Sfx.Play("ui_click", 0.6f);
            return "";
        }

        /// <summary>Open or shut the wardrobe of an Avatar slot (the list of owned pieces over the figure).</summary>
        public static void Pick(int slot) => pick = slot == pick ? -1 : Mathf.Clamp(slot, -1, 2);

        static void AvatarSlot(Player p, Rect r, int slot)
        {
            var e = Event.current;
            string worn = Looks.WornIn(slot);
            bool over = UiKit.Over(r);
            float hov = UIAnimationController.Hover("bag.av" + slot, over);
            if (e.type == EventType.Repaint)
            {
                UiKit.Box(r, UiKit.Ink, 6f);
                if (worn != "")
                {
                    Color c = PieceColour(worn, slot);
                    UiKit.Box(new Rect(r.x + 2f, r.y + r.height * 0.5f, r.width - 4f, r.height * 0.5f - 2f), new Color(c.r, c.g, c.b, 0.1f + 0.08f * hov), 5f);
                    UiKit.Frame(r, new Color(Teal.r, Teal.g, Teal.b, 0.7f + 0.3f * hov), 1.6f, 6f);
                    UiKit.Pic(new Rect(r.x + 5f, r.y + 5f, r.width - 10f, r.height - 10f), Icons.Shape(avatarGhost[slot]), c);
                }
                else
                {
                    UiKit.Frame(r, new Color(Teal.r, Teal.g, Teal.b, 0.22f + 0.4f * hov), 1f, 6f);
                    UiKit.Pic(new Rect(r.x + 10f, r.y + 10f, r.width - 20f, r.height - 20f), Icons.Shape(avatarGhost[slot]), new Color(1f, 1f, 1f, 0.14f));
                }
                if (pick == slot) UiKit.Frame(r, UiKit.GoldHi, 2f, 6f);
            }
            if (!over) return;
            if (pick != slot)
                SkillTooltipController.AskText(Looks.SlotNames[slot] + ": " + (worn != "" ? PieceName(worn, slot) + "\nClick: choose another    Right-click: take off" : "nothing worn.\nClick: choose from your costume pieces"));
            if (e.type != EventType.MouseDown) return;
            if (worn != "" && (e.button == 1 || e.clickCount >= 2))
            {
                WearPiece(slot, "");
                pick = -1;
            }
            else if (e.button == 0)
            {
                Pick(slot);
                Sfx.Play("ui_click", 0.5f);
            }
            e.Use();
        }

        const float FlyRow = 26f, FlyWide = 232f;

        /// <summary>The rows of a slot's wardrobe: "" (take off, when something is worn) and the owned pieces.</summary>
        static List<string> FlyRows(int slot)
        {
            var rows = OwnedPieces(slot);
            if (Looks.WornIn(slot) != "") rows.Insert(0, "");
            return rows;
        }

        public static Rect FlyRect(Rect win, int slot)
        {
            Rect d = DollRect(win);
            int n = System.Array.IndexOf(AvatarOrder, slot);
            Rect a = AvatarRect(win, Mathf.Max(0, n));
            float tall = 30f + Mathf.Max(1, FlyRows(slot).Count) * FlyRow + (OwnedPieces(slot).Count == 0 ? 22f : 0f) + 8f;
            return new Rect(Mathf.Clamp(a.center.x - FlyWide * 0.5f, d.x + 6f, d.xMax - FlyWide - 6f), a.y - 8f - tall, FlyWide, tall);
        }
        static Rect FlyRowRect(Rect fly, int i) => new Rect(fly.x + 6f, fly.y + 30f + i * FlyRow, fly.width - 12f, FlyRow - 2f);

        static void FlyInput(Player p, Rect win, Rect fly)
        {
            var e = Event.current;
            if (e.type != EventType.MouseDown) return;
            if (!fly.Contains(e.mousePosition))
            {
                // a press anywhere else puts the wardrobe away (the slot itself does that on its own)
                int n = System.Array.IndexOf(AvatarOrder, pick);
                if (!AvatarRect(win, Mathf.Max(0, n)).Contains(e.mousePosition)) pick = -1;
                return;
            }
            var rows = FlyRows(pick);
            for (int i = 0; i < rows.Count; i++)
            {
                if (!FlyRowRect(fly, i).Contains(e.mousePosition)) continue;
                WearPiece(pick, rows[i]);
                pick = -1;
                break;
            }
            e.Use();
        }

        static void FlyDraw(Rect win, Rect fly)
        {
            if (Event.current.type != EventType.Repaint || pick < 0) return;
            int slot = pick;
            for (int i = 2; i >= 1; i--)
                UiKit.Box(new Rect(fly.x - i * 2f, fly.y - i + 4f, fly.width + i * 4f, fly.height + i * 3f), new Color(0f, 0f, 0f, 0.2f), 10f);
            UiKit.Box(fly, new Color(0.045f, 0.05f, 0.065f, 0.98f), 8f);
            UiKit.Frame(fly, new Color(Teal.r, Teal.g, Teal.b, 0.75f), 1.4f, 8f);
            UiKit.Text(new Rect(fly.x + 12f, fly.y + 5f, fly.width - 24f, 22f), Looks.SlotNames[slot] + " — yours", UiKit.Small, UiKit.GoldHi);
            UiKit.Box(new Rect(fly.x + 8f, fly.y + 27f, fly.width - 16f, 1f), new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.35f));
            var rows = FlyRows(slot);
            string worn = Looks.WornIn(slot);
            Vector2 m = Event.current.mousePosition;
            for (int i = 0; i < rows.Count; i++)
            {
                Rect r = FlyRowRect(fly, i);
                bool over = !UiKit.Blind && r.Contains(m);
                if (over) UiKit.Box(r, new Color(1f, 1f, 1f, 0.09f), 5f);
                if (rows[i] == "")
                {
                    UiKit.Text(new Rect(r.x + 26f, r.y + 2f, r.width - 30f, 20f), "Take off", UiKit.Small, over ? Color.white : UiKit.Dim);
                    UiKit.Text(new Rect(r.x + 4f, r.y + 1f, 20f, 20f), "×", UiKit.Centre, UiKit.Bad);
                    continue;
                }
                Color c = PieceColour(rows[i], slot);
                UiKit.Box(new Rect(r.x + 7f, r.y + 6f, 12f, 12f), c, 6f);
                bool on = rows[i] == worn;
                UiKit.Text(new Rect(r.x + 26f, r.y + 2f, r.width - 76f, 20f), PieceName(rows[i], slot), UiKit.Small, on ? UiKit.GoldHi : (over ? Color.white : UiKit.Paper));
                if (on) UiKit.Text(new Rect(r.xMax - 52f, r.y + 2f, 48f, 20f), "worn", UiKit.RightSmall, UiKit.Good);
            }
            if (OwnedPieces(slot).Count == 0)
                UiKit.Text(new Rect(fly.x + 12f, fly.y + 30f, fly.width - 24f, 44f), "No pieces yet. The Item Mall (F10)\nand the look window (" + KeyboardInputManager.Hint("look") + ") sell them.", UiKit.Small, UiKit.Dim);
        }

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

        /// <summary>A ware in a row or a buy-back slot: the bag's own slot, without a place in the bag.</summary>
        static void Ware(Rect r, string key, int n, int plus, float hov)
        {
            if (Event.current.type != EventType.Repaint) return;
            UiKit.Box(r, UiKit.Ink, 6f);
            if (key == "")
            {
                UiKit.Frame(r, new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.16f), 1f, 6f);
                return;
            }
            Color rc = Items.RarityColour(key);
            UiKit.Box(new Rect(r.x + 2f, r.y + r.height * 0.5f, r.width - 4f, r.height * 0.5f - 2f), new Color(rc.r, rc.g, rc.b, 0.07f + 0.06f * hov), 5f);
            UiKit.Frame(r, new Color(rc.r, rc.g, rc.b, 0.62f + 0.38f * hov), 1.5f, 6f);
            UiKit.Box(new Rect(r.x + 2f, r.y + 2f, r.width - 4f, r.height - 4f), new Color(1f, 1f, 1f, 0.04f), 5f);
            UiKit.Pic(new Rect(r.x + 4f, r.y + 4f, r.width - 8f, r.height - 8f), Icons.For(key), Icons.TintFor(key));
            if (n > 1) UiKit.Text(new Rect(r.x, r.yMax - 19f, r.width - 4f, 18f), n.ToString(), UiKit.RightSmall, Color.white);
            if (plus > 0) UiKit.Text(new Rect(r.x + 4f, r.y + 1f, r.width, 18f), "+" + plus, UiKit.Small, PlusColour(plus));
        }

        /// <summary>An amount of gold ending at `right`, with a coin after it.</summary>
        static void Coins(float right, float y, int amount, Color c, GUIStyle style)
        {
            if (Event.current.type != EventType.Repaint) return;
            Rect coin = new Rect(right - 14f, y + 4f, 14f, 14f);
            UiKit.Box(coin, UiKit.Gold, 7f);
            UiKit.Frame(coin, UiKit.GoldLo, 1.2f, 7f);
            UiKit.Box(new Rect(coin.x + 4f, coin.y + 4f, 6f, 6f), UiKit.GoldHi, 3f);
            UiKit.Text(new Rect(right - 180f, y, 160f, 22f), Economy.Fmt(amount), style, c);
        }

        public const float ShopRow = 58f;
        public static Rect ShopTabRect(Rect win, int i, int of)
        {
            float tw = (win.width - 2f * Pad - (of - 1) * 4f) / Mathf.Max(1, of);
            return new Rect(win.x + Pad + i * (tw + 4f), win.y + Top, tw, 30f);
        }
        /// <summary>Where the wares of the open tab are listed.</summary>
        public static Rect ShopListRect(Rect win) => new Rect(win.x + Pad, win.y + Top + 38f, win.width - 2f * Pad, 6f * ShopRow + 18f);
        public static Rect ShopBackRect(Rect win, int i) => new Rect(win.x + Pad + 98f + i * ShopStep, ShopListRect(win).yMax + 14f, ShopCell, ShopCell);
        /// <summary>How far the list of wares is scrolled (the test walk reads it).</summary>
        public static float ShopScroll { get => scroll.y; set => scroll.y = value; }
        /// <summary>The tab of the catalogue that is shown.</summary>
        public static int ShopTab { get => tab; set { tab = Mathf.Max(0, value); scroll = Vector2.zero; } }

        static string shownShop = "";

        /// <summary>
        /// A merchant's window, in the look of the inventory beside it: the
        /// tabs of the catalogue, the wares in rows (picture, name in the
        /// colour of its rarity, what it gives, the price, Buy), and under
        /// them what was just sold, to buy back.
        /// </summary>
        static void ShopWindow(Hud h, Player p)
        {
            var e = Event.current;
            Rect win = ShopRect();
            if (ShopOpen) shownShop = Shop;
            if (!UIAnimationController.Begin("shop", ShopOpen, win)) return;
            UiKit.Ready(h);
            bool live = ShopOpen, blind = UiKit.Blind;
            if (!live) UiKit.Blind = true;                  // closing: it no longer answers
            string shop = shownShop;
            var tabs = Economy.Tabs(shop);

            UiKit.Window(win, Economy.Title(shop));
            bool shut = UiKit.CloseButton(win, "shop");
            for (int i = 0; i < tabs.Count; i++)
                if (UiKit.Tab(ShopTabRect(win, i, tabs.Count), tabs[i].Label, i == tab, "shop.tab" + i, UiKit.Gold))
                {
                    tab = i;
                    scroll = Vector2.zero;
                }
            if (tab >= tabs.Count) tab = 0;
            var list = tabs.Count > 0 ? tabs[tab].Items : new List<KeyValuePair<string, int>>();

            Rect well = ShopListRect(win);
            UiKit.Inset(well);
            Rect view = new Rect(well.x + 6f, well.y + 6f, well.width - 12f, well.height - 12f);
            float total = list.Count * ShopRow - 4f, most = Mathf.Max(0f, total - view.height);
            if (e.type == EventType.ScrollWheel && UiKit.Over(view))
            {
                scroll.y += e.delta.y * 36f;
                e.Use();
            }
            scroll.y = Mathf.Clamp(scroll.y, 0f, most);
            if (most > 0f)
            {
                float bar = Mathf.Max(30f, view.height * view.height / total);
                UiKit.Box(new Rect(view.xMax - 5f, view.y, 5f, view.height), new Color(0f, 0f, 0f, 0.4f), 2f);
                UiKit.Box(new Rect(view.xMax - 5f, view.y + (view.height - bar) * (scroll.y / most), 5f, bar), new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.7f), 2f);
            }
            bool inside = UiKit.Over(view);
            float wide = view.width - (most > 0f ? 11f : 0f);
            GUI.BeginClip(view);
            if (!inside) UiKit.Blind = true;                // a row cut off by the edge answers nothing outside it
            for (int i = 0; i < list.Count; i++)
            {
                string key = list[i].Key;
                int price = list[i].Value;
                var row = new Rect(0f, i * ShopRow - scroll.y, wide, ShopRow - 4f);
                if (row.yMax < 0f || row.y > view.height) continue;
                object it = Items.Item(key);
                bool equip = Items.Kind(key) == "equip", mine = Items.CanUseClass(it);
                bool usable = !equip || (mine && p.Level >= J.I(it, "level", 1));
                bool many = Items.MaxStack(key) > 1, rich = p.Gold >= price;
                bool over = UiKit.Over(row);
                float hov = UIAnimationController.Hover("shop.row" + i, over);
                UiKit.Box(row, new Color(0.085f + 0.04f * hov, 0.09f + 0.04f * hov, 0.11f + 0.04f * hov, 0.96f), 7f);
                UiKit.Frame(row, new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.14f + 0.4f * hov), 1f, 7f);
                Ware(new Rect(row.x + 4f, row.y + 4f, 46f, 46f), key, 1, 0, hov);
                Color nc = Items.RarityColour(key);
                if (!usable) nc = new Color(nc.r * 0.72f, nc.g * 0.72f, nc.b * 0.72f);
                UiKit.Text(new Rect(row.x + 60f, row.y + 5f, wide - 250f, 22f), Items.Name(key), UiKit.Label, nc);
                string sub = equip ? "Lv " + J.I(it, "level", 1) + "  " + string.Join(", ", Items.StatLines(it).ToArray()).Replace("Physical Def", "PDef").Replace("Magical Def", "MDef").Replace("Max ", "") : J.S(it, "desc");
                if (equip && !mine) sub = "Not for your class";
                UiKit.Text(new Rect(row.x + 60f, row.y + 28f, wide - 168f, 20f), sub, UiKit.Small, usable ? UiKit.Dim : UiKit.Bad);
                Coins(row.x + wide - 6f, row.y + 2f, price, rich ? UiKit.GoldHi : UiKit.Bad, UiKit.Right);
                Rect buy = new Rect(row.x + wide - 96f, row.y + 23f, many ? 43f : 90f, 27f);
                if (UiKit.Button(buy, many ? "×1" : "Buy", "shop.buy" + i, true, rich ? (Color?)null : UiKit.Bad, UiKit.CentreSmall)) BuyItem(p, key, 1);
                if (many && UiKit.Button(new Rect(buy.xMax + 4f, buy.y, 43f, 27f), "×10", "shop.ten" + i, true, p.Gold >= price * 10 ? (Color?)null : UiKit.Bad, UiKit.CentreSmall)) BuyItem(p, key, 10);
                if (over && !UiKit.Over(new Rect(buy.x - 4f, buy.y - 2f, 100f, 31f))) Tip(key, 1, price, "");
            }
            UiKit.Blind = blind || !live;
            GUI.EndClip();

            // buy back what was just sold
            Rect first = ShopBackRect(win, 0);
            UiKit.Text(new Rect(win.x + Pad + 2f, first.y + 14f, 94f, 22f), "Buy back", UiKit.Head, UiKit.Gold);
            for (int i = 0; i < Economy.BuybackSize; i++)
            {
                Rect r = ShopBackRect(win, i);
                var sold = i < Economy.Buyback.Count ? Economy.Buyback[i] : null;
                bool over = sold != null && UiKit.Over(r);
                Ware(r, sold != null ? sold.Key : "", sold != null ? sold.N : 0, sold != null ? sold.Plus : 0, UIAnimationController.Hover("shop.back" + i, over));
                if (!over) continue;
                Tip(sold.Key, sold.N, sold.Price, "Click: buy back", sold.Plus, sold.Opts);
                if (UiKit.Click(r))
                {
                    bool ok = Economy.BuyBack(p, i, out string msg);
                    Say(msg, ok);
                }
            }
            Coins(win.xMax - Pad - 4f, first.y + 14f, p.Gold, UiKit.GoldHi, UiKit.Right);
            UiKit.Box(new Rect(win.x + Pad, first.yMax + 10f, win.width - 2f * Pad, 1f), new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.25f));
            if (Note != "") UiKit.Text(new Rect(win.x + Pad + 2f, first.yMax + 15f, win.width - 2f * Pad, 22f), Note, UiKit.Small, NoteGood ? UiKit.Good : UiKit.Bad);
            UiKit.Text(new Rect(win.x + Pad + 2f, win.yMax - 30f, win.width - 2f * Pad, 20f), "Right-click an item in your bag to sell it.", UiKit.Small, new Color(UiKit.Dim.r, UiKit.Dim.g, UiKit.Dim.b, 0.8f));

            UiKit.Blind = blind;
            UIAnimationController.End();
            if (shut && live) CloseShop();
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
                    h.Text(new Rect(r.x + 4f, r.y + 1f, 20f, 18f), KeyboardInputManager.Hint(i == 0 ? "hp" : "mp"), h.Small2, new Color(1f, 1f, 1f, 0.8f));
                    h.Text(new Rect(r.x, r.yMax - 19f, r.width - 4f, 18f), n.ToString(), h.Right, n > 0 ? Color.white : new Color(1f, 0.5f, 0.45f));
                }
                if (!r.Contains(e.mousePosition)) continue;
                Tip(keys[i], n, -1, "Key " + KeyboardInputManager.Hint(i == 0 ? "hp" : "mp") + ": use");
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
