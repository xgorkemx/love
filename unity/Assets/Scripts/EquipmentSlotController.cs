using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The thirteen equipment slots of the Character window, either side of
    /// the figure. They show and change Items.Worn itself, the same equipment
    /// the bag's own panel shows: a piece is dragged here from the bag, taken
    /// off with a right-click or a double click, or dragged back to the bag.
    /// </summary>
    public static class EquipmentSlotController
    {
        /// <summary>Slot, the name it is shown under, and the side of the figure it stands on.</summary>
        public static readonly string[][] Slots =
        {
            new[] { "head", "Head", "L" }, new[] { "shoulders", "Shoulder", "L" }, new[] { "chest", "Chest", "L" },
            new[] { "legs", "Legs", "L" }, new[] { "hands", "Hands", "L" }, new[] { "feet", "Foot", "L" },
            new[] { "weapon", "Weapon", "R" }, new[] { "shield", "Shield", "R" }, new[] { "earring", "Accessory 1", "R" },
            new[] { "earring2", "Accessory 2", "R" }, new[] { "necklace", "Necklace", "R" }, new[] { "ring", "Ring 1", "R" }, new[] { "ring2", "Ring 2", "R" },
        };
        public const float Cell = 50f;

        public static string Label(string slot)
        {
            foreach (var s in Slots) if (s[0] == slot) return s[1];
            return slot;
        }

        public static Rect SlotRect(Rect panel, int i)
        {
            bool left = Slots[i][2] == "L";
            int row = 0, rows = 0;
            for (int k = 0; k < Slots.Length; k++)
            {
                if ((Slots[k][2] == "L") != left) continue;
                if (k < i) row++;
                rows++;
            }
            float step = Mathf.Min(66f, (panel.height - 8f) / rows);
            float top = panel.y + (left ? (panel.height - rows * step) * 0.5f : 4f);
            return new Rect(left ? panel.x + 4f : panel.xMax - Cell - 4f, top + row * step, Cell, Cell);
        }

        /// <summary>Put on the piece in a bag slot; "" or why it cannot be.</summary>
        public static string Wear(Player p, int bagIndex, string slot = "")
        {
            if (bagIndex < 0 || bagIndex >= Items.Bag.Length || Items.Bag[bagIndex] == null) return "Nothing there.";
            return BagUi.WearFromBag(p, bagIndex, slot);
        }

        /// <summary>Take off what is worn in a slot; "" or why it cannot be.</summary>
        public static string TakeOff(Player p, string slot) => BagUi.TakeOffSlot(p, slot, -1);

        public static void Draw(Hud h, Player p, Rect panel)
        {
            for (int i = 0; i < Slots.Length; i++)
                One(p, Slots[i][0], Slots[i][1], SlotRect(panel, i), true);
        }

        /// <summary>
        /// One equipment slot in a rectangle: its picture, the tooltip, and
        /// what the mouse does there (the Character window's slots and the
        /// bag's own, round its figure, are the same slots).
        /// </summary>
        public static void One(Player p, string slot, string label, Rect r, bool caption)
        {
            var e = Event.current;
            Items.Worn.TryGetValue(slot, out string key);
            string accepts = Items.SlotAccepts(slot);
            bool over = UiKit.Over(r);
            float hov = UIAnimationController.Hover("eq." + slot, over);
            bool carried = BagUi.DragWorn == slot;
            // would the piece being carried go here?
            bool fits = BagUi.DragBag >= 0 && Items.Bag[BagUi.DragBag] != null && Items.CanEquip(Items.Bag[BagUi.DragBag].Key, slot, p.Level) == "";
            if (e.type == EventType.Repaint)
            {
                UiKit.Box(r, UiKit.Ink, 6f);
                if (key != null && !carried)
                {
                    Color rc = Items.RarityColour(key);
                    UiKit.Frame(r, new Color(rc.r, rc.g, rc.b, 0.75f + 0.25f * hov), 1.6f, 6f);
                    UiKit.Pic(new Rect(r.x + 4f, r.y + 4f, r.width - 8f, r.height - 8f), Icons.For(key), Icons.TintFor(key));
                    int plus = Items.PlusOf(slot);
                    if (plus > 0) UiKit.Text(new Rect(r.x + 4f, r.y + 1f, r.width, 18f), "+" + plus, UiKit.Small, BagUi.PlusColour(plus));
                }
                else
                {
                    UiKit.Frame(r, fits ? new Color(UiKit.Good.r, UiKit.Good.g, UiKit.Good.b, UIAnimationController.Pulse(6f)) : new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.25f + 0.35f * hov), fits ? 2f : 1f, 6f);
                    UiKit.Pic(new Rect(r.x + 9f, r.y + 9f, r.width - 18f, r.height - 18f), Icons.Shape(accepts == "weapon" ? "sword" : accepts), new Color(1f, 1f, 1f, 0.14f));
                }
                if (caption) UiKit.Text(new Rect(r.x - 20f, r.yMax, r.width + 40f, 14f), label, UiKit.CentreSmall, new Color(UiKit.Dim.r, UiKit.Dim.g, UiKit.Dim.b, 0.85f));
            }
            if (!over) return;
            if (key != null) BagUi.Tip(key, 1, -1, "Right-click: take off", Items.PlusOf(slot), Items.OptsOf(slot));
            else SkillTooltipController.AskText(label + ": empty.\nDrag a piece here from the bag" + (BagUi.BagOpen ? "." : " (" + KeyboardInputManager.Hint("bag") + ")."));
            if (e.type == EventType.MouseDown && key != null)
            {
                if (e.button == 1 || e.clickCount >= 2) TakeOff(p, slot);
                else BagUi.BeginWornDrag(slot);
                e.Use();
            }
            else if (e.type == EventType.MouseUp && e.button == 0 && BagUi.DragBag >= 0)
            {
                Wear(p, BagUi.DragBag, slot);
                e.Use();
            }
        }
    }
}
