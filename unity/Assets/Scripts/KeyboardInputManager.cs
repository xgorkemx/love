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
        /// <summary>The actions in the order the Options window lists them, with the words it shows.</summary>
        public static readonly string[][] Actions =
        {
            new[] { "character", "Character" }, new[] { "bag", "Bag" }, new[] { "skills", "Skills" }, new[] { "quests", "Quests" },
            new[] { "map", "World map" }, new[] { "pets", "Pets" }, new[] { "alchemy", "Alchemy" }, new[] { "look", "Look" },
            new[] { "mall", "Item Mall" }, new[] { "hp", "Health potion" }, new[] { "mp", "Mana potion" }, new[] { "talk", "Talk / use" },
            new[] { "target", "Nearest target" }, new[] { "sound", "Sound on / off" },
        };

        /// <summary>The keys the game starts with.</summary>
        public static Dictionary<string, KeyCode[]> Defaults() => new Dictionary<string, KeyCode[]>
        {
            { "skills", new[] { KeyCode.S } },
            { "character", new[] { KeyCode.C } },
            { "bag", new[] { KeyCode.I, KeyCode.B } },
            { "quests", new[] { KeyCode.K, KeyCode.L } },
            { "map", new[] { KeyCode.M } },
            { "pets", new[] { KeyCode.P } },
            { "alchemy", new[] { KeyCode.A } },
            { "look", new[] { KeyCode.O } },
            { "mall", new[] { KeyCode.F10 } },
            { "hp", new[] { KeyCode.Q } },
            { "mp", new[] { KeyCode.W } },
            { "talk", new[] { KeyCode.E } },
            { "target", new[] { KeyCode.Tab } },
            { "sound", new[] { KeyCode.F6 } },
            { "menu", new[] { KeyCode.Escape } },
        };

        /// <summary>What each action's keys are now (the Options window changes them; the hint lines follow).</summary>
        public static Dictionary<string, KeyCode[]> Keys = Defaults();

        /// <summary>The keys a player may give to an action. The rest are spoken for: 1 to 0 (the skill bar), Esc, Enter, F3, F4 and F9.</summary>
        public static readonly KeyCode[] Free = FreeKeys();

        static KeyCode[] FreeKeys()
        {
            var l = new List<KeyCode>();
            for (KeyCode k = KeyCode.A; k <= KeyCode.Z; k++) l.Add(k);
            foreach (KeyCode k in new[] { KeyCode.F1, KeyCode.F2, KeyCode.F5, KeyCode.F6, KeyCode.F7, KeyCode.F8, KeyCode.F10, KeyCode.F11, KeyCode.F12 }) l.Add(k);
            foreach (KeyCode k in new[] { KeyCode.Tab, KeyCode.Space, KeyCode.BackQuote, KeyCode.Minus, KeyCode.Equals, KeyCode.LeftBracket, KeyCode.RightBracket,
                KeyCode.Semicolon, KeyCode.Quote, KeyCode.Comma, KeyCode.Period, KeyCode.Slash, KeyCode.Backslash,
                KeyCode.Insert, KeyCode.Home, KeyCode.End, KeyCode.PageUp, KeyCode.PageDown,
                KeyCode.UpArrow, KeyCode.DownArrow, KeyCode.LeftArrow, KeyCode.RightArrow }) l.Add(k);
            for (KeyCode k = KeyCode.Keypad0; k <= KeyCode.Keypad9; k++) l.Add(k);
            return l.ToArray();
        }

        /// <summary>The free key that went down this frame, if one did (the Options window listens with this).</summary>
        public static bool AnyFree(out KeyCode key)
        {
            foreach (KeyCode k in Free)
                if (Down(k)) { key = k; return true; }
            key = KeyCode.None;
            return false;
        }

        /// <summary>A key as it is written on the screen.</summary>
        public static string Name(KeyCode k)
        {
            switch (k)
            {
                case KeyCode.None: return "";
                case KeyCode.Escape: return "Esc";
                case KeyCode.PageUp: return "PgUp";
                case KeyCode.PageDown: return "PgDn";
                case KeyCode.Insert: return "Ins";
                case KeyCode.BackQuote: return "`";
                case KeyCode.Minus: return "-";
                case KeyCode.Equals: return "=";
                case KeyCode.LeftBracket: return "[";
                case KeyCode.RightBracket: return "]";
                case KeyCode.Semicolon: return ";";
                case KeyCode.Quote: return "'";
                case KeyCode.Comma: return ",";
                case KeyCode.Period: return ".";
                case KeyCode.Slash: return "/";
                case KeyCode.Backslash: return "\\";
                case KeyCode.UpArrow: return "Up";
                case KeyCode.DownArrow: return "Down";
                case KeyCode.LeftArrow: return "Left";
                case KeyCode.RightArrow: return "Right";
            }
            string s = k.ToString();
            if (s.StartsWith("Keypad")) return "Num " + s.Substring(6);
            return s;
        }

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
        public static string Hint(string name) => Keys.TryGetValue(name, out var keys) && keys.Length > 0 ? Name(keys[0]) : "";

        /// <summary>The key of a slot of the skill bar: 1 to 9, then 0.</summary>
        public static KeyCode BarKey(int i) => i == 9 ? KeyCode.Alpha0 : KeyCode.Alpha1 + i;
        public static string BarLabel(int i) => i == 9 ? "0" : (i + 1).ToString();
    }
}
