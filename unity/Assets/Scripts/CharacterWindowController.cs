using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The Character window (key C): the figure turning under the mouse with
    /// its thirteen equipment slots on the left; on the right who the
    /// character is, every number of the sheet in four groups, and the STR
    /// and INT points to place. It holds no numbers of its own.
    /// </summary>
    public static class CharacterWindowController
    {
        public static bool Open;

        public static Rect WinRect(float w)
        {
            float wide = Mathf.Min(960f, w - 20f);
            // beside the bag when the screen is wide enough for both
            float x = Mathf.Clamp(w * 0.5f - 640f, 10f, Mathf.Max(10f, w - 300f - wide));
            return new Rect(x, 74f, wide, 712f);
        }

        public static bool Contains(Vector2 m, float w) => (Open || UIAnimationController.Shown("character") > 0.01f) && WinRect(w).Contains(m);

        public static void Show(bool open)
        {
            if (open == Open) return;
            if (open) MMORPGWindowManager.Opening("character");
            else StatAllocationController.Clear();
            Open = open;
            StatAllocationController.Note = "";
            Sfx.Play("ui_click", 0.5f);
        }

        public static void Tick(Player p)
        {
            if (Open && (!p.Alive || p.Travelling)) Show(false);
            CharacterModelPreview.Tick(p, Open || UIAnimationController.Shown("character") > 0.01f || MallUi.ShowsFigure || BagUi.ShowsFigure);
        }

        /// <summary>The rectangles of the window's parts (the test walk reads them too).</summary>
        public static Rect ModelRect(Rect win) => new Rect(win.x + 84f, win.y + 54f, 252f, 500f);
        public static Rect SlotsRect(Rect win) => new Rect(win.x + 16f, win.y + 54f, 388f, 500f);

        public static void Draw(Hud h, Player p)
        {
            Rect win = WinRect(h.W);
            if (!UIAnimationController.Begin("character", Open, win)) return;
            UiKit.Ready(h);
            // where the bag lies over this window (a narrow screen), the bag answers the mouse
            UiKit.Mask = !Open ? new Rect(0f, 0f, h.W, Hud.RefH) : (BagUi.BagOpen && BagUi.BagRect(h.W).Overlaps(win) ? BagUi.BagRect(h.W) : (Rect?)null);
            UiKit.Window(win, "Character");
            UiKit.Text(new Rect(win.xMax - 330f, win.y + 8f, 280f, 28f), "key " + KeyboardInputManager.Hint("character"), UiKit.RightSmall, UiKit.Dim);
            if (UiKit.CloseButton(win, "character")) Show(false);

            // ---- the figure and what it wears
            CharacterModelPreview.Draw(ModelRect(win));
            EquipmentSlotController.Draw(h, p, SlotsRect(win));
            float by = win.y + 562f;
            var model = ModelRect(win);
            if (UiKit.Button(new Rect(model.x, by, 40f, 30f), "◄", "char.l")) CharacterModelPreview.Rotate(-30f);
            if (UiKit.Button(new Rect(model.x + 46f, by, model.width - 92f, 30f), CharacterModelPreview.Zoom > 0.5f ? "Whole figure" : "Closer", "char.zoom", true, UiKit.Blue, UiKit.CentreSmall))
                CharacterModelPreview.Zoom = CharacterModelPreview.Zoom > 0.5f ? 0f : 1f;
            if (UiKit.Button(new Rect(model.xMax - 40f, by, 40f, 30f), "►", "char.r")) CharacterModelPreview.Rotate(30f);
            var sets = Items.SetsWorn();
            var hintLine = new Rect(win.x + 16f, by + 34f, 388f, 18f);
            if (sets.Count == 0) UiKit.Text(hintLine, "Drag on the figure to turn it; the wheel looks closer.", UiKit.CentreSmall, UiKit.Dim);
            else
            {
                // the sets at work: their names with the count; the bonuses on hover
                var names = new List<string>();
                var about = new List<string>();
                foreach (var set in sets)
                {
                    names.Add(set.Key + " " + Items.SetCount(set.Key) + "/" + Items.SetSlots.Length);
                    foreach (var line in Items.SetLines(set.Value)) about.Add((line.Value ? "" : "(not yet) ") + line.Key);
                }
                UiKit.Text(hintLine, "Set bonus: " + string.Join("  ·  ", names.ToArray()), UiKit.CentreSmall, UiKit.GoldHi);
                if (UiKit.Over(hintLine)) SkillTooltipController.AskText(string.Join("\n", about.ToArray()));
            }
            float half = (388f - 8f) * 0.5f;
            if (UiKit.Button(new Rect(win.x + 16f, win.yMax - 52f, half, 34f), "Bag  (" + KeyboardInputManager.Hint("bag") + ")", "char.bag", true, null, UiKit.CentreSmall)) MMORPGWindowManager.Toggle("bag");
            if (UiKit.Button(new Rect(win.x + 24f + half, win.yMax - 52f, half, 34f), "Look & costumes  (" + KeyboardInputManager.Hint("look") + ")", "char.look", true, null, UiKit.CentreSmall)) MMORPGWindowManager.Set("look", true);
            if (!BagUi.BagOpen) UiKit.Text(new Rect(win.x + 16f, win.yMax - 78f, 388f, 18f), "Open the bag to drag equipment onto the slots.", UiKit.CentreSmall, UiKit.Dim);

            // ---- the sheet
            float sx = win.x + 420f, sw = win.xMax - 16f - sx;
            CharacterStatUI.Header(p, new Rect(sx, win.y + 54f, sw, 104f));
            float colW = (sw - 10f) * 0.5f, top = win.y + 166f;
            var left = new Rect(sx, top, colW, 0f);
            var right = new Rect(sx + colW + 10f, top, colW, 0f);
            float bottom = win.yMax - 16f;
            float ly = top, ry = top;
            UiKit.Inset(new Rect(left.x, ly, colW, 174f + 88f));
            ly += 4f + CharacterStatUI.Group(new Rect(left.x + 6f, ly + 4f, colW - 12f, 0f), "ATTACK", UiKit.Orange, CharacterStatUI.Attack(p));
            ly += 4f + CharacterStatUI.Group(new Rect(left.x + 6f, ly + 4f, colW - 12f, 0f), "MOVEMENT", UiKit.Blue, CharacterStatUI.Movement(p));
            UiKit.Inset(new Rect(right.x, ry, colW, 214f + 150f));
            ry += 4f + CharacterStatUI.Group(new Rect(right.x + 6f, ry + 4f, colW - 12f, 0f), "DEFENSE", UiKit.Blue, CharacterStatUI.Defense(p));
            ry += 4f + CharacterStatUI.Group(new Rect(right.x + 6f, ry + 4f, colW - 12f, 0f), "VITALITY", UiKit.Orange, CharacterStatUI.Vitality(p));
            ly = top + 262f + 8f;
            ry = top + 364f + 8f;
            StatAllocationController.Draw(p, new Rect(left.x, ly, colW, bottom - ly));
            StatAllocationController.DrawPreview(p, new Rect(right.x, ry, colW, bottom - ry));
            UiKit.Mask = null;
            UIAnimationController.End();
        }
    }
}
