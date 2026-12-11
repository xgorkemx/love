using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The alchemy window: three tabs (Magic Stone, Attribute Stone, Elixir), a
    /// slot for the piece, one for the elixir or stone and three for helper
    /// stones. It shows the chance and what a failure costs before the attempt,
    /// works for two seconds, then shows the outcome. Pieces and materials come
    /// from the bag: right-click them there, or drag them onto a slot.
    /// </summary>
    public static class AlchemyUi
    {
        public static bool Open;
        public static string Tab = "elixir";
        public static Stack Piece;                              // the very bag entry being worked on
        public static string Main = "";
        public static readonly List<string> Extra = new List<string>();
        public static Alchemy.Result Last;                      // the outcome on show, or null
        public static bool Busy => busy;

        static bool busy;
        static float t;
        static string note = "";
        static GUIStyle wrap, big, mid;

        static readonly Color Panel = new Color(0.07f, 0.08f, 0.1f, 0.94f);
        static readonly Color Bar = new Color(0.1f, 0.13f, 0.16f, 0.96f);
        static readonly Color SlotBg = new Color(0.02f, 0.02f, 0.03f, 0.75f);
        static readonly Color Good = new Color(0.55f, 0.9f, 0.6f), Bad = new Color(1f, 0.5f, 0.45f), Warn = new Color(1f, 0.78f, 0.4f), Dim = new Color(0.75f, 0.75f, 0.72f);

        public static Rect WinRect(float w)
        {
            float x = Mathf.Max(552f, w * 0.5f - 235f);
            // left of the inventory when its figure's side is out
            if (BagUi.BagOpen && !BagUi.Folded) x = Mathf.Max(10f, Mathf.Min(x, BagUi.BagRect(w).x - 478f));
            return new Rect(x, 150f, 470f, 548f);
        }
        static Rect PieceRect(Rect win) => new Rect(win.x + 34f, win.y + 92f, 64f, 64f);
        static Rect MainRect(Rect win) => new Rect(win.x + 148f, win.y + 92f, 64f, 64f);
        static Rect ExtraRect(Rect win, int i) => new Rect(win.x + 262f + i * 60f, win.y + 104f, 52f, 52f);

        public static bool Contains(Vector2 m, float w) => Open && WinRect(w).Contains(m);

        public static void Show(bool on)
        {
            if (Open == on) return;
            if (!on && busy) return;                // the work in hand is finished first
            if (on) MMORPGWindowManager.Opening("alchemy");
            Open = on;
            Sfx.Play(on ? "alch_open" : "alch_close", 0.6f);
            if (on) BagUi.BagOpen = true;
            else Clear();
        }

        static void Clear()
        {
            Piece = null;
            Main = "";
            Extra.Clear();
            Last = null;
            note = "";
        }

        public static void SetTab(string tab)
        {
            if (busy || tab == Tab) return;
            Tab = tab;
            Main = "";
            Extra.Clear();
            Last = null;
            note = "";
        }

        /// <summary>The request the slots describe now.</summary>
        public static Alchemy.Request Request()
        {
            var r = new Alchemy.Request { Tab = Tab, Idx = Piece != null ? System.Array.IndexOf(Items.Bag, Piece) : -1, Main = Main };
            r.Extra.AddRange(Extra);
            return r;
        }

        /// <summary>
        /// Put what lies in a bag slot into the window: a piece of equipment into
        /// the item slot, an elixir or stone into the material slot (turning to
        /// its tab), a helper stone into a free helper slot. False when the
        /// window has no use for it.
        /// </summary>
        public static bool Offer(int idx)
        {
            if (!Open || idx < 0 || idx >= Items.Bag.Length || Items.Bag[idx] == null) return false;
            if (busy) return true;
            var e = Items.Bag[idx];
            note = "";
            if (Alchemy.Category(e.Key) != "")
            {
                Piece = e;
                Last = null;
                Sfx.Play("alch_place", 0.7f);
                return true;
            }
            string tab = Alchemy.TabOfMain(e.Key);
            if (tab != "")
            {
                if (tab != Tab) SetTab(tab);
                Main = e.Key;
                Last = null;
                Sfx.Play("alch_place", 0.7f);
                return true;
            }
            if (Alchemy.Material(e.Key, out string group) == null || group != "boosters") return false;
            if (!Alchemy.HelpersFor(Tab).Contains(e.Key)) note = Items.Name(e.Key) + " is not used with " + Alchemy.TabName(Tab).ToLowerInvariant() + "s.";
            else if (Extra.Contains(e.Key)) note = "Each helper stone can be used once per attempt.";
            else if (Extra.Count >= Alchemy.MaxExtra) note = "All three helper slots are full.";
            else
            {
                Extra.Add(e.Key);
                Last = null;
                Sfx.Play("alch_place", 0.7f);
            }
            return true;
        }

        /// <summary>Start the attempt the slots describe; false (with a note) when it cannot be made.</summary>
        public static bool Begin()
        {
            if (busy) return false;
            string why = Alchemy.Check(Request());
            if (why != "")
            {
                note = why;
                return false;
            }
            busy = true;
            t = 0f;
            Last = null;
            note = "";
            Sfx.Play("alch_start", 0.7f);
            return true;
        }

        /// <summary>End the work with the two rolls (0..1) and show the outcome.</summary>
        public static Alchemy.Result Finish(Player p, float r0, float r1)
        {
            busy = false;
            var res = Alchemy.Resolve(Request(), r0, r1);
            Last = res;
            if (!res.Ok)
            {
                note = res.Msg;
                Last = null;
                return res;
            }
            Hud.Log(res.Msg);
            if (res.Destroyed) Piece = null;
            if (p != null)
            {
                p.EquipmentChanged();
                Color c = res.Success ? (res.Tab == "elixir" ? G.Col(J.Get(Wardrobe.Level(Mathf.Max(1, res.PlusTo)), "c")) : new Color(0.5f, 0.95f, 0.85f)) : new Color(1f, 0.35f, 0.25f);
                Fx.Ring(p.transform.position + Vector3.up * 0.06f, res.Success ? 1.6f : 1.1f, c, 0.6f);
                Fx.Burst(p.Chest, c, res.Success ? 26 : 12, res.Success ? 4f : 2.5f, 0.16f, 0.6f, res.Success ? -0.2f : 1f);
            }
            bool rare = res.Success && res.Tab == "elixir" && res.PlusTo >= Alchemy.RareFrom;
            Sfx.Play(rare ? "alch_rare" : res.Success ? "alch_success" : "alch_fail", 0.8f);
            return res;
        }

        public static void Tick(Player p)
        {
            if (!Open) return;
            if (!p.Alive || p.Travelling)
            {
                busy = false;
                Show(false);
                return;
            }
            // what was sold, worn, used up or moved away leaves its slot
            if (Piece != null && System.Array.IndexOf(Items.Bag, Piece) < 0) Piece = null;
            if (!busy)
            {
                if (Main != "" && Items.Count(Main) < 1) Main = "";
                Extra.RemoveAll(k => Items.Count(k) < 1);
            }
            if (!busy) return;
            t += Time.unscaledDeltaTime;
            if (t >= Alchemy.ProcessTime) Finish(p, Random.value, Random.value);
        }

        // ------------------------------------------------------------ drawing

        static void Styles(Hud h)
        {
            if (wrap != null) return;
            wrap = new GUIStyle(h.Small2) { wordWrap = true, alignment = TextAnchor.UpperLeft };
            big = new GUIStyle(h.Head) { alignment = TextAnchor.MiddleCenter };
            mid = new GUIStyle(h.Small2) { alignment = TextAnchor.MiddleCenter };
        }

        static void Slot(Hud h, Rect r, string key, int n, int plus, string ghost, string label)
        {
            if (Event.current.type != EventType.Repaint) return;
            h.Box(r, SlotBg, 6f);
            if (key != "")
            {
                Color rc = Items.RarityColour(key);
                GUI.DrawTexture(r, h.White, ScaleMode.StretchToFill, true, 0f, new Color(rc.r, rc.g, rc.b, 0.8f), 1.5f, 6f);
                GUI.DrawTexture(new Rect(r.x + 5f, r.y + 5f, r.width - 10f, r.height - 10f), Icons.For(key), ScaleMode.ScaleToFit, true, 0f, Icons.TintFor(key), 0f, 0f);
                if (n > 1) h.Text(new Rect(r.x, r.yMax - 19f, r.width - 4f, 18f), n.ToString(), h.Right, Color.white);
                if (plus > 0) h.Text(new Rect(r.x + 4f, r.y + 1f, r.width, 18f), "+" + plus, h.Small2, BagUi.PlusColour(plus));
            }
            else
            {
                GUI.DrawTexture(r, h.White, ScaleMode.StretchToFill, true, 0f, new Color(1f, 1f, 1f, 0.16f), 1f, 6f);
                GUI.DrawTexture(new Rect(r.x + 10f, r.y + 10f, r.width - 20f, r.height - 20f), Icons.Shape(ghost), ScaleMode.ScaleToFit, true, 0f, new Color(1f, 1f, 1f, 0.13f), 0f, 0f);
            }
            if (label != "") h.Text(new Rect(r.x - 30f, r.yMax + 1f, r.width + 60f, 24f), label, mid ?? h.Small2, Dim);
        }

        /// <summary>A click empties a slot; a bag item let go over it is offered to the window.</summary>
        static bool SlotInput(Rect r, bool filled)
        {
            var e = Event.current;
            if (!r.Contains(e.mousePosition)) return false;
            if (e.type == EventType.MouseUp && e.button == 0 && BagUi.DragBag >= 0)
            {
                Offer(BagUi.DragBag);
                e.Use();
                return false;
            }
            if (e.type == EventType.MouseDown && filled && !busy)
            {
                e.Use();
                Sfx.Play("ui_click", 0.5f);
                return true;
            }
            return false;
        }

        public static void Draw(Hud h, Player p)
        {
            if (!Open) return;
            Styles(h);
            var e = Event.current;
            Rect win = WinRect(h.W);
            h.Box(win, Panel, 10f);
            h.Box(new Rect(win.x, win.y, win.width, 36f), Bar, 10f);
            h.Text(new Rect(win.x, win.y + 4f, win.width, 28f), "Alchemy", h.Head, new Color(0.6f, 0.95f, 0.9f));
            if (GUI.Button(new Rect(win.xMax - 34f, win.y + 5f, 28f, 26f), "×", h.Button))
            {
                Show(false);
                return;
            }
            float x0 = win.x + 12f, tw = (win.width - 24f) / 3f;
            for (int i = 0; i < Alchemy.Tabs.Length; i++)
            {
                GUI.color = Alchemy.Tabs[i] == Tab ? new Color(0.65f, 1f, 0.92f) : Color.white;
                if (GUI.Button(new Rect(x0 + i * tw, win.y + 44f, tw - 4f, 30f), Alchemy.TabName(Alchemy.Tabs[i]), h.Button) && !busy)
                {
                    SetTab(Alchemy.Tabs[i]);
                    Sfx.Play("ui_click", 0.5f);
                }
            }
            GUI.color = Color.white;

            // the slots
            Rect pr = PieceRect(win), mr = MainRect(win);
            Slot(h, pr, Piece != null ? Piece.Key : "", 1, Piece != null ? Piece.Plus : 0, "sword", "Item");
            if (Piece != null && pr.Contains(e.mousePosition)) BagUi.Tip(Piece.Key, 1, -1, "Click: take out", Piece.Plus, Piece.Opts);
            if (SlotInput(pr, Piece != null))
            {
                Piece = null;
                Last = null;
            }
            h.Text(new Rect(pr.xMax, pr.y + 16f, mr.x - pr.xMax, 30f), "+", big, Dim);
            Slot(h, mr, Main, Main != "" ? Items.Count(Main) : 0, 0, "gem", Tab == "elixir" ? "Elixir" : "Stone");
            if (Main != "" && mr.Contains(e.mousePosition)) BagUi.Tip(Main, Items.Count(Main), -1, "Click: take out", 0, null);
            if (SlotInput(mr, Main != "")) Main = "";
            for (int i = 0; i < Alchemy.MaxExtra; i++)
            {
                Rect xr = ExtraRect(win, i);
                string k = i < Extra.Count ? Extra[i] : "";
                Slot(h, xr, k, k != "" ? Items.Count(k) : 0, 0, "gem", i == 1 ? "Helpers" : "");
                if (k != "" && xr.Contains(e.mousePosition)) BagUi.Tip(k, Items.Count(k), -1, "Click: take out", 0, null);
                if (SlotInput(xr, k != ""))
                {
                    Extra.RemoveAt(i);
                    break;
                }
            }

            // what the attempt would do
            float y = win.y + 190f, lw = win.width - 24f;
            var req = Request();
            var pv = Alchemy.Look(req);
            if (Piece != null)
            {
                string title = Tab == "elixir" && Piece.Plus < Alchemy.MaxPlus
                    ? Items.Title(Piece.Key, Piece.Plus) + "   →   +" + pv.Next + (Wardrobe.GlowName(pv.Next) != "" && Alchemy.Category(Piece.Key) != "accessory" ? "  (" + Wardrobe.GlowName(pv.Next) + ")" : "")
                    : Items.Title(Piece.Key, Piece.Plus);
                h.Text(new Rect(x0, y, lw, 22f), title, h.Label, Items.RarityColour(Piece.Key));
            }
            else h.Text(new Rect(x0, y, lw, 22f), "Right-click a piece of equipment in your bag, or drag it here.", h.Label, Dim);
            y += 26f;
            if (pv.Ok)
            {
                Color rc = pv.Rate >= 70f ? Good : pv.Rate >= 40f ? Warn : Bad;
                h.Text(new Rect(x0, y, lw, 26f), "Success chance  " + pv.Rate.ToString("0.#") + "%", h.Head, rc);
                y += 30f;
                if (Tab != "elixir")
                {
                    string range = pv.RollLo == pv.RollHi ? pv.RollLo.ToString() : pv.RollLo + " to " + pv.RollHi;
                    h.Text(new Rect(x0, y, lw, 20f), "Adds " + pv.OptLabel.Replace("{v}", range) + "   (now " + pv.OptNow + ", limit " + pv.Cap + ")", h.Label, new Color(0.6f, 0.95f, 0.9f));
                    y += 22f;
                }
                h.Text(new Rect(x0, y, lw, 20f), pv.Fail, h.Label, pv.FailKind == "destroy" ? Bad : pv.FailKind == "drop" ? Warn : Dim);
                y += 22f;
                foreach (string line in pv.Protect.Split('\n'))
                {
                    if (line == "") continue;
                    GUI.Label(new Rect(x0, y, lw, 38f), "<color=#8ce69a>" + line + "</color>", wrap);
                    y += wrap.CalcHeight(new GUIContent(line), lw) + 2f;
                }
            }
            else if (Piece != null)
            {
                GUI.Label(new Rect(x0, y, lw, 44f), "<color=#ffc766>" + pv.Why + "</color>", wrap);
                y += 44f;
            }

            // the work, its outcome and the button
            float by = win.yMax - 172f;
            if (busy)
            {
                var bar = new Rect(x0 + 20f, by, lw - 40f, 16f);
                h.Box(bar, new Color(0f, 0f, 0f, 0.6f), 6f);
                float f = Mathf.Clamp01(t / Alchemy.ProcessTime);
                h.Box(new Rect(bar.x + 2f, bar.y + 2f, (bar.width - 4f) * f, bar.height - 4f), new Color(0.45f, 0.95f, 0.85f), 5f);
                h.Text(new Rect(x0, by + 18f, lw, 22f), "The alchemy is at work…", h.Label, new Color(0.6f, 0.95f, 0.9f));
            }
            else if (Last != null)
            {
                Color c = Last.Success ? Good : Last.Destroyed ? Bad : Warn;
                var banner = new Rect(x0, by - 6f, lw, 46f);
                h.Box(banner, new Color(c.r * 0.25f, c.g * 0.25f, c.b * 0.25f, 0.9f), 7f);
                GUI.DrawTexture(banner, h.White, ScaleMode.StretchToFill, true, 0f, new Color(c.r, c.g, c.b, 0.7f), 1.2f, 7f);
                GUI.Label(new Rect(banner.x + 8f, banner.y + 4f, banner.width - 16f, 40f), "<color=#" + ColorUtility.ToHtmlStringRGB(c) + ">" + Last.Msg + "</color>", wrap);
            }
            else if (note != "") GUI.Label(new Rect(x0, by - 4f, lw, 44f), "<color=#ff8073>" + note + "</color>", wrap);
            GUI.enabled = !busy && pv.Ok;
            if (GUI.Button(new Rect(win.x + win.width * 0.5f - 80f, by + 46f, 160f, 36f), Tab == "elixir" ? "Enhance" : "Infuse", h.Button)) Begin();
            GUI.enabled = true;
            GUI.Label(new Rect(x0, win.yMax - 84f, lw, 80f), "<color=#9a9a96>" + Alchemy.TabInfo(Tab) + "</color>", wrap);
        }
    }
}
