using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The way the Hud and the older windows reach the skill interface: the
    /// bar (SkillBarController), the Skill window (SkillWindowController) and
    /// the small box beside the pointer (SkillTooltipController).
    /// </summary>
    public static class SkillUi
    {
        public static bool Open
        {
            get => SkillWindowController.Open;
            set => SkillWindowController.Show(value);
        }

        public static Rect BarRect(float w, int i) => SkillBarController.SlotRect(w, i);
        public static Rect WinRect(float w) => SkillWindowController.WinRect(w);

        /// <summary>Whether a point of the canvas is over the bar or the window (or a skill is being carried).</summary>
        public static bool Contains(Vector2 m, float w) => SkillBarController.Contains(m, w) || SkillWindowController.Contains(m, w);

        public static void Tick(Player p)
        {
            if (Open && (!p.Alive || p.Travelling)) Open = false;
        }

        /// <summary>The signs of what strengthens the player, and the bar.</summary>
        public static void Draw(Hud h, Player p)
        {
            UiKit.Ready(h);
            SkillBarController.Buffs(h, p);
            SkillBarController.Draw(h, p);
        }

        /// <summary>Drawn after every window: what the pointer carries, and the box beside it.</summary>
        public static void Last(Hud h, Player p)
        {
            bool carrying = SkillBarController.Dragging;
            SkillBarController.Last(h);
            if (!carrying) SkillTooltipController.Draw(h, p);
        }
    }
}
