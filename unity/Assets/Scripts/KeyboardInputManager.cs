using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The keyboard in one place: which key does what, and every press read
    /// through here. A test (or another script) can press a key with Press();
    /// it is then seen on the next frame exactly as a key of the keyboard is,
    /// so the windows are tried by the same path a player's hand takes.
    /// </summary>
    public static class KeyboardInputManager
    {
        /// <summary>What each action's keys are. Change a key here and the hint lines follow.</summary>
        public static readonly Dictionary<string, KeyCode[]> Keys = new Dictionary<string, KeyCode[]>
        {
            { "skills", new[] { KeyCode.S } },
            { "character", new[] { KeyCode.C } },
            { "bag", new[] { KeyCode.I, KeyCode.B } },
            { "quests", new[] { KeyCode.K, KeyCode.L } },
            { "map", new[] { KeyCode.M } },
            { "pets", new[] { KeyCode.P } },
            { "alchemy", new[] { KeyCode.A } },
            { "look", new[] { KeyCode.O } },
            { "menu", new[] { KeyCode.Escape } },
        };

        static HashSet<KeyCode> now = new HashSet<KeyCode>(), next = new HashSet<KeyCode>();
        static int frame = -1;

        static void Roll()
        {
            if (Time.frameCount == frame) return;
            frame = Time.frameCount;
            var t = now;
            now = next;
            next = t;
            next.Clear();
        }

        /// <summary>Press a key from code: it is down on the next frame, for that frame.</summary>
        public static void Press(KeyCode k)
        {
            Roll();
            next.Add(k);
        }

        /// <summary>Whether a key went down this frame (on the keyboard or by Press).</summary>
        public static bool Down(KeyCode k)
        {
            Roll();
            return now.Contains(k) || Input.GetKeyDown(k);
        }

        /// <summary>Whether one of an action's keys went down this frame.</summary>
        public static bool Action(string name)
        {
            if (!Keys.TryGetValue(name, out var keys)) return false;
            foreach (var k in keys)
                if (Down(k)) return true;
            return false;
        }

        /// <summary>The first key of an action, as it is written in a hint ("S").</summary>
        public static string Hint(string name) => Keys.TryGetValue(name, out var keys) && keys.Length > 0 ? (keys[0] == KeyCode.Escape ? "Esc" : keys[0].ToString()) : "";

        /// <summary>The key of a slot of the skill bar: 1 to 9, then 0.</summary>
        public static KeyCode BarKey(int i) => i == 9 ? KeyCode.Alpha0 : KeyCode.Alpha1 + i;
        public static string BarLabel(int i) => i == 9 ? "0" : (i + 1).ToString();
    }
}
