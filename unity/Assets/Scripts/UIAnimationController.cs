using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The small movements of the windows: opening and closing (a quick fade
    /// and a slight growth), the glow under the pointer, the slow pulse of
    /// what can be bought. Time is the unscaled clock, so they run the same
    /// whatever the game's speed.
    /// </summary>
    public static class UIAnimationController
    {
        const float OpenSeconds = 0.16f, HoverSeconds = 0.1f;
        static readonly Dictionary<string, float> open = new Dictionary<string, float>();
        static readonly Dictionary<string, float> hover = new Dictionary<string, float>();
        static readonly Dictionary<string, int> stepped = new Dictionary<string, int>();
        static Matrix4x4 saved;
        static Color savedColour;

        /// <summary>The alpha everything inside the window being drawn is multiplied by.</summary>
        public static float Alpha = 1f;

        static float Step(Dictionary<string, float> map, string id, bool on, float seconds)
        {
            map.TryGetValue(id, out float v);
            // OnGUI runs several times a frame: move once
            if (!stepped.TryGetValue(id, out int f) || f != Time.frameCount)
            {
                stepped[id] = Time.frameCount;
                v = Mathf.MoveTowards(v, on ? 1f : 0f, Time.unscaledDeltaTime / seconds);
                map[id] = v;
            }
            return v;
        }

        public static float Ease(float x) => 1f - (1f - x) * (1f - x) * (1f - x);

        /// <summary>How far open a window is, 0 to 1 (without moving it on).</summary>
        public static float Shown(string id) => open.TryGetValue(id, out float v) ? v : 0f;

        /// <summary>Open or closed at once, with no movement (for pictures and tests).</summary>
        public static void Snap(string id, bool on) => open[id] = open["w:" + id] = on ? 1f : 0f;

        /// <summary>
        /// Begin drawing a window that opens and closes with a movement. False
        /// when it is fully closed (draw nothing). Call End() after drawing.
        /// </summary>
        public static bool Begin(string id, bool isOpen, Rect win)
        {
            float t = Ease(Step(open, "w:" + id, isOpen, OpenSeconds));
            open[id] = t;
            if (t <= 0.001f) return false;
            saved = GUI.matrix;
            savedColour = GUI.color;
            float s = 0.94f + 0.06f * t;
            Vector3 c = new Vector3(win.center.x, win.center.y, 0f);
            GUI.matrix = saved * Matrix4x4.Translate(c) * Matrix4x4.Scale(new Vector3(s, s, 1f)) * Matrix4x4.Translate(-c);
            Alpha = t;
            GUI.color = new Color(1f, 1f, 1f, t);
            return true;
        }

        public static void End()
        {
            GUI.matrix = saved;
            GUI.color = savedColour;
            Alpha = 1f;
        }

        /// <summary>The glow of something under the pointer, 0 to 1, rising and falling smoothly.</summary>
        public static float Hover(string id, bool over) => Step(hover, "h:" + id, over, HoverSeconds);

        /// <summary>A slow pulse between `low` and 1.</summary>
        public static float Pulse(float speed = 4f, float low = 0.55f) => low + (1f - low) * (0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * speed));
    }
}
