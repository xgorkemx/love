using System.Collections.Generic;
using System.Reflection;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The Options window (Esc, Options) and the Help window beside it.
    /// Four tabs: Video, Sound, Keys and Game. The window works on a copy of
    /// the choices: Apply puts the copy in force and keeps it, Confirm does
    /// the same and closes, Cancel throws the copy away, Default sets the
    /// open tab back to what the game started with. The sound sliders are
    /// heard while they are moved; the rest waits for Apply.
    /// </summary>
    public static class OptionsUi
    {
        public static bool Open, HelpOpen;
        /// <summary>The copy being worked on (a test sets its fields, as the mouse would).</summary>
        public static Options.Set Edit = new Options.Set();
        public static int Tab, GameTab;
        public static readonly string[] Tabs = { "Video", "Sound", "Keys", "Game" };
        public static readonly string[] GameTabs = { "Display", "Names", "Other" };

        static string listenAction = "";
        static int listenSlot;
        static string note = "", tip = "", slider = "";
        static List<Vector2Int> sizes;

        /// <summary>True while a key box waits for its new key.</summary>
        public static bool Listening => listenAction != "";

        public static void Show(bool open)
        {
            if (open == Open) return;
            Open = open;
            listenAction = "";
            slider = "";
            note = "";
            if (open)
            {
                Edit = Options.Now.Copy();
                sizes = Options.Sizes();
                HelpOpen = false;
            }
            else Options.Apply(false);          // the sound goes back to what is in force
            Sfx.Play("ui_click", 0.5f);
        }

        public static void ShowHelp(bool open)
        {
            if (open == HelpOpen) return;
            HelpOpen = open;
            if (open && Open) Show(false);
            Sfx.Play("ui_click", 0.5f);
        }

        /// <summary>Put the copy in force and keep it.</summary>
        public static void Apply()
        {
            listenAction = "";
            Options.Use(Edit);
            Edit = Options.Now.Copy();
            note = "Saved.";
        }

        public static void Confirm()
        {
            Apply();
            Show(false);
            MMORPGWindowManager.Set("menu", true);
        }

        public static void Cancel()
        {
            Show(false);
            MMORPGWindowManager.Set("menu", true);
        }

        static readonly string[][] TabFields =
        {
            new[] { "Width", "Height", "FullScreen", "Brightness", "Quality", "Shadows", "ViewRange", "ActorRange", "Grass", "Reflections", "Textures", "Filtering", "Bloom", "SoftShade", "Smooth", "Msaa", "VSync", "FrameLimit" },
            new[] { "Music", "Effects", "Ambience", "MusicOn", "EffectsOn", "AmbienceOn" },
            new string[0],
            new[] { "MyName", "PlayerNames", "MonsterNames", "NpcNames", "PetNames", "DropNames", "Damage", "MiniMap", "Tracker", "Hints", "Fps", "LowHealth", "Shake", "InvertY", "TurnSpeed" },
        };

        /// <summary>The open tab back to what the game started with (still to be applied).</summary>
        public static void Default()
        {
            listenAction = "";
            var d = new Options.Set();
            foreach (FieldInfo f in Options.Fields)
                if (System.Array.IndexOf(TabFields[Tab], f.Name) >= 0) f.SetValue(Edit, f.GetValue(d));
            if (Tab == 2) Edit.Keys = KeyboardInputManager.Defaults();
            note = "The " + Tabs[Tab] + " tab is back to its defaults. Apply to keep them.";
        }

        /// <summary>A key box starts to wait for its new key.</summary>
        public static void Listen(string action, int slot)
        {
            listenAction = action;
            listenSlot = slot;
            note = "";
        }

        public static void StopListening() => listenAction = "";

        static KeyCode KeyOf(string action, int slot) => Edit.Keys.TryGetValue(action, out var ks) && slot < ks.Length ? ks[slot] : KeyCode.None;

        static string ActionName(string id)
        {
            foreach (var a in KeyboardInputManager.Actions) if (a[0] == id) return a[1];
            return id;
        }

        /// <summary>Give an action's box a key; whichever action had the key loses it. KeyCode.None empties the box.</summary>
        public static void Bind(string action, int slot, KeyCode key)
        {
            var mine = new List<KeyCode>(Edit.Keys.TryGetValue(action, out var ks) ? ks : new KeyCode[0]);
            if (key == KeyCode.None)
            {
                if (slot < mine.Count) mine.RemoveAt(slot);
                Edit.Keys[action] = mine.ToArray();
                note = ActionName(action) + ": key cleared.";
                return;
            }
            string from = "";
            if (slot < mine.Count && mine[slot] == key) return;                 // the key it had
            foreach (var a in KeyboardInputManager.Actions)
            {
                if (a[0] == action || !Edit.Keys.TryGetValue(a[0], out var theirs) || System.Array.IndexOf(theirs, key) < 0) continue;
                var kept = new List<KeyCode>(theirs);
                kept.Remove(key);
                Edit.Keys[a[0]] = kept.ToArray();
                from = a[1];
            }
            int other = mine.IndexOf(key);                                      // the same key in this row's other box
            if (slot < mine.Count) mine[slot] = key;
            else mine.Add(key);
            if (other >= 0 && other != slot) mine.RemoveAt(other);
            Edit.Keys[action] = mine.ToArray();
            note = ActionName(action) + ": " + KeyboardInputManager.Name(key) + (from != "" ? "  (taken from " + from + ")" : "");
        }

        /// <summary>Once a frame while the window is open: the key a box waits for, and the sound as the sliders stand.</summary>
        public static void Tick()
        {
            if (!Open) return;
            Sfx.MusicGain = Options.Gain(Edit.Music, Edit.MusicOn);
            Sfx.EffectGain = Options.Gain(Edit.Effects, Edit.EffectsOn);
            Sfx.AmbienceGain = Options.Gain(Edit.Ambience, Edit.AmbienceOn);
            if (Sfx.I != null) Sfx.I.Levels();
            if (!Listening) return;
            if (KeyboardInputManager.Down(KeyCode.Delete) || KeyboardInputManager.Down(KeyCode.Backspace))
            {
                Bind(listenAction, listenSlot, KeyCode.None);
                listenAction = "";
            }
            else if (KeyboardInputManager.AnyFree(out KeyCode k))
            {
                Bind(listenAction, listenSlot, k);
                listenAction = "";
            }
        }

        public static Rect WinRect(float w) => new Rect(w * 0.5f - 410f, 110f, 820f, 650f);
        public static Rect HelpRect(float w) => new Rect(w * 0.5f - 330f, 150f, 660f, 560f);

        // ------------------------------------------------------------ the parts of a row

        static void RowBack(Rect r, string hint)
        {
            bool over = UiKit.Over(r);
            UiKit.Box(r, new Color(0.05f, 0.055f, 0.07f, over ? 0.95f : 0.7f), 5f);
            UiKit.Frame(r, new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, over ? 0.5f : 0.16f), 1f, 5f);
            if (over && hint != "") tip = hint;
        }

        /// <summary>A row with one of a few named values and an arrow either side.</summary>
        static int Choice(Rect r, string id, string label, string hint, string[] names, int value)
        {
            RowBack(r, hint);
            UiKit.Text(new Rect(r.x + 12f, r.y, r.width * 0.5f, r.height), label, UiKit.Label, UiKit.Paper);
            float bw = 26f, vw = Mathf.Min(170f, r.width * 0.5f - 4f);
            var box = new Rect(r.xMax - vw - 6f, r.y + 4f, vw, r.height - 8f);
            UiKit.Box(box, new Color(0f, 0f, 0f, 0.55f), 4f);
            value = Mathf.Clamp(value, 0, names.Length - 1);
            UiKit.Text(new Rect(box.x + bw, box.y, box.width - bw * 2f, box.height), names[value], UiKit.CentreSmall, UiKit.GoldHi);
            var left = new Rect(box.x, box.y, bw, box.height);
            var right = new Rect(box.xMax - bw, box.y, bw, box.height);
            bool canLeft = value > 0, canRight = value < names.Length - 1;
            float hl = UIAnimationController.Hover(id + ".l", canLeft && UiKit.Over(left)), hr = UIAnimationController.Hover(id + ".r", canRight && UiKit.Over(right));
            UiKit.Text(left, "<", UiKit.Caps, canLeft ? Color.Lerp(UiKit.Gold, Color.white, hl) : new Color(1f, 1f, 1f, 0.18f));
            UiKit.Text(right, ">", UiKit.Caps, canRight ? Color.Lerp(UiKit.Gold, Color.white, hr) : new Color(1f, 1f, 1f, 0.18f));
            int was = value;
            if (canLeft && UiKit.Click(left)) value--;
            else if (canRight && UiKit.Click(right)) value++;
            if (value != was) Sfx.Play("ui_click", 0.5f);
            return value;
        }

        /// <summary>A row with a box that is ticked or empty; a click anywhere on the row turns it.</summary>
        static bool Check(Rect r, string label, string hint, bool value, bool round = false)
        {
            RowBack(r, hint);
            UiKit.Text(new Rect(r.x + 12f, r.y, r.width - 50f, r.height), label, UiKit.Label, UiKit.Paper);
            var box = new Rect(r.xMax - 32f, r.y + (r.height - 20f) * 0.5f, 20f, 20f);
            float rad = round ? 10f : 4f;
            UiKit.Box(box, new Color(0f, 0f, 0f, 0.6f), rad);
            UiKit.Frame(box, value ? UiKit.GoldHi : new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.5f), 1.4f, rad);
            if (value) UiKit.Box(new Rect(box.x + 5f, box.y + 5f, 10f, 10f), UiKit.Orange, round ? 5f : 2f);
            if (!UiKit.Click(r)) return value;
            Sfx.Play("ui_click", 0.5f);
            return !value;
        }

        /// <summary>A slider from 0 to 1 with ten marks along it.</summary>
        static float Slider(Rect r, string id, float value, bool live = true)
        {
            var e = Event.current;
            var track = new Rect(r.x + 8f, r.y + r.height * 0.5f - 3f, r.width - 16f, 6f);
            if (e.type == EventType.MouseDown && e.button == 0 && UiKit.Over(r))
            {
                slider = id;
                e.Use();
            }
            if (slider == id)
            {
                if (!Input.GetMouseButton(0) || e.type == EventType.MouseUp) slider = "";
                else value = Mathf.Clamp01((e.mousePosition.x - track.x) / track.width);
            }
            UiKit.Box(track, new Color(0f, 0f, 0f, 0.65f), 3f);
            UiKit.Box(new Rect(track.x, track.y, track.width * value, track.height), live ? UiKit.Gold : new Color(0.4f, 0.4f, 0.4f), 3f);
            for (int i = 0; i <= 10; i++)
                UiKit.Box(new Rect(track.x + track.width * i / 10f - 0.5f, track.y - 5f, 1f, 4f), new Color(1f, 1f, 1f, 0.3f));
            var knob = new Rect(track.x + track.width * value - 7f, r.y + r.height * 0.5f - 10f, 14f, 20f);
            UiKit.Box(knob, live ? UiKit.GoldHi : new Color(0.6f, 0.6f, 0.6f), 4f);
            UiKit.Frame(knob, UiKit.GoldLo, 1.2f, 4f);
            return value;
        }

        static void KeyBox(Rect r, string action, int slot)
        {
            bool on = listenAction == action && listenSlot == slot;
            bool over = UiKit.Over(r);
            float hov = UIAnimationController.Hover("key." + action + slot, over);
            UiKit.Box(r, on ? new Color(0.3f, 0.16f, 0.04f, 0.95f) : new Color(0f, 0f, 0f, 0.6f), 4f);
            UiKit.Frame(r, on ? UiKit.Orange : new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.3f + 0.5f * hov), on ? 1.6f : 1f, 4f);
            KeyCode k = KeyOf(action, slot);
            UiKit.Text(r, on ? "press a key" : KeyboardInputManager.Name(k), UiKit.CentreSmall, on ? UiKit.Orange : k == KeyCode.None ? UiKit.Dim : Color.white);
            if (!UiKit.Click(r)) return;
            if (on) listenAction = "";
            else Listen(action, slot);
            Sfx.Play("ui_click", 0.5f);
        }

        // ------------------------------------------------------------ the tabs

        const float RowH = 34f, RowGap = 6f;

        static void Video(Rect a)
        {
            float half = (a.width - 12f) * 0.5f, x2 = a.x + half + 12f, y = a.y;
            // the size of the picture
            int at = 0;
            int w = Edit.Width > 0 ? Edit.Width : Screen.width, h = Edit.Height > 0 ? Edit.Height : Screen.height;
            var names = new string[sizes.Count];
            for (int i = 0; i < sizes.Count; i++)
            {
                names[i] = sizes[i].x + " x " + sizes[i].y;
                if (sizes[i].x == w && sizes[i].y == h) at = i;
            }
            int pick = Choice(new Rect(a.x, y, half, RowH), "o.res", "Resolution", "The size of the picture. A smaller one runs faster.", names, at);
            if (pick != at)
            {
                Edit.Width = sizes[pick].x;
                Edit.Height = sizes[pick].y;
            }
            Edit.Brightness = Choice(new Rect(x2, y, half, RowH), "o.bright", "Brightness", "How bright the finished picture is.", Options.BrightNames, Edit.Brightness);
            y += RowH + RowGap;
            if (Check(new Rect(a.x, y, half, RowH), "Full screen", "The game fills the whole screen.", Edit.FullScreen, true) != Edit.FullScreen) Edit.FullScreen = true;
            if (Check(new Rect(x2, y, half, RowH), "Window", "The game runs in a window on the desktop.", !Edit.FullScreen, true) == Edit.FullScreen) Edit.FullScreen = false;
            y += RowH + RowGap + 4f;
            UiKit.Section(new Rect(a.x, y, a.width, 26f), "Graphics", UiKit.Blue);
            y += 34f;

            int q = Choice(new Rect(a.x, y, half, RowH), "o.q", "Graphic quality", "Sets every row below at once. Change a row by hand and this reads Custom.", Options.QualityNames, Edit.Quality);
            if (q != Edit.Quality && q < 4) Options.Preset(Edit, q);
            Edit.Shadows = Choice(new Rect(x2, y, half, RowH), "o.sh", "Shadows", "How sharp the sun's shadows are and how far from you they reach. Off is fastest.", Options.ShadowNames, Edit.Shadows);
            y += RowH + RowGap;
            Edit.ViewRange = Choice(new Rect(a.x, y, half, RowH), "o.view", "View distance", "How far the land, the buildings and the plants are drawn before the haze hides them.", Options.RangeNames, Edit.ViewRange);
            Edit.ActorRange = Choice(new Rect(x2, y, half, RowH), "o.actor", "Character distance", "How far away people and monsters are still drawn.", Options.RangeNames, Edit.ActorRange);
            y += RowH + RowGap;
            Edit.Textures = Choice(new Rect(a.x, y, half, RowH), "o.tex", "Texture detail", "The size of the textures. Low needs the least graphics memory.", Options.TextureNames, Edit.Textures);
            Edit.Filtering = Choice(new Rect(x2, y, half, RowH), "o.filter", "Texture filtering", "Keeps the ground and the walls sharp where they are seen at a slant.", Options.OnOff, Edit.Filtering ? 1 : 0) == 1;
            y += RowH + RowGap;
            Edit.Bloom = Choice(new Rect(a.x, y, half, RowH), "o.bloom", "Glow", "A soft glow round lamps, lit windows and gilding in the sun.", Options.OnOff, Edit.Bloom ? 1 : 0) == 1;
            Edit.SoftShade = Choice(new Rect(x2, y, half, RowH), "o.ao", "Soft shading", "Faint shadows under eaves, in doorways and where walls meet the street.", Options.OnOff, Edit.SoftShade ? 1 : 0) == 1;
            y += RowH + RowGap;
            Edit.Smooth = Choice(new Rect(a.x, y, half, RowH), "o.smooth", "Edge smoothing", "Takes the stair-steps off slanted edges in the finished picture.", Options.OnOff, Edit.Smooth ? 1 : 0) == 1;
            Edit.Msaa = Choice(new Rect(x2, y, half, RowH), "o.msaa", "Anti-aliasing", "Smooths the outlines of models while they are drawn. 4x is the cleanest and the slowest.", Options.MsaaNames, Edit.Msaa);
            y += RowH + RowGap;
            Edit.Grass = Choice(new Rect(a.x, y, half, RowH), "o.grass", "Grass", "How thick the grass stands and how far from you it grows. Off draws none.", Options.GrassNames, Edit.Grass);
            Edit.Reflections = Choice(new Rect(x2, y, half, RowH), "o.refl", "Reflections", "What shiny surfaces mirror: the sky only; the city's walls and roofs too; and still water as a true mirror (the slowest).", Options.ReflectionNames, Edit.Reflections);
            y += RowH + RowGap;
            Edit.VSync = Choice(new Rect(a.x, y, half, RowH), "o.vsync", "Vertical sync", "Draws in step with the screen: no tearing. Off lets the frame limit decide.", Options.OnOff, Edit.VSync ? 1 : 0) == 1;
            Edit.FrameLimit = Choice(new Rect(x2, y, half, RowH), "o.limit", "Frame limit", "The most frames drawn in a second while vertical sync is off.", Options.LimitNames, Edit.FrameLimit);
            Edit.Quality = Options.QualityOf(Edit);
        }

        static void Volume(Rect r, string id, string title, string hint, ref float value, ref bool on)
        {
            UiKit.Section(new Rect(r.x, r.y, r.width, 26f), title, UiKit.Blue);
            var row = new Rect(r.x, r.y + 34f, r.width, 46f);
            RowBack(row, hint);
            value = Slider(new Rect(row.x + 10f, row.y, row.width - 190f, row.height), id, value, on);
            UiKit.Text(new Rect(row.xMax - 176f, row.y, 60f, row.height), Mathf.RoundToInt(value * 100f) + "%", UiKit.Centre, on ? UiKit.GoldHi : UiKit.Dim);
            var chk = new Rect(row.xMax - 108f, row.y + 6f, 100f, row.height - 12f);
            on = Check(chk, "On", "", on);
        }

        static void Sound(Rect a)
        {
            Volume(new Rect(a.x, a.y, a.width, 86f), "o.music", "Music", "How loud the music is.", ref Edit.Music, ref Edit.MusicOn);
            Volume(new Rect(a.x, a.y + 104f, a.width, 86f), "o.fx", "Effects", "Blows, spells, coins and the clicks of the windows.", ref Edit.Effects, ref Edit.EffectsOn);
            Volume(new Rect(a.x, a.y + 208f, a.width, 86f), "o.amb", "Surroundings", "Wind, river, meadow and forest around you.", ref Edit.Ambience, ref Edit.AmbienceOn);
            UiKit.Text(new Rect(a.x, a.y + 312f, a.width, 22f), "The sliders are heard as you move them. " + KeyboardInputManager.Hint("sound") + " turns all sound off and on.", UiKit.CentreSmall, UiKit.Dim);
        }

        static void Keys(Rect a)
        {
            UiKit.Text(new Rect(a.x, a.y, a.width, 22f), "Click a key box, then press the new key. Delete empties the box; Esc leaves it as it was.", UiKit.CentreSmall, UiKit.Dim);
            float half = (a.width - 12f) * 0.5f, y0 = a.y + 30f;
            var acts = KeyboardInputManager.Actions;
            int rows = (acts.Length + 1) / 2;
            for (int i = 0; i < acts.Length; i++)
            {
                int col = i / rows, row = i % rows;
                var r = new Rect(a.x + col * (half + 12f), y0 + row * (RowH + RowGap), half, RowH);
                RowBack(r, "The keys for: " + acts[i][1] + ". Two keys can do the same thing.");
                UiKit.Text(new Rect(r.x + 12f, r.y, r.width - 200f, r.height), acts[i][1], UiKit.Label, UiKit.Paper);
                KeyBox(new Rect(r.xMax - 188f, r.y + 4f, 88f, r.height - 8f), acts[i][0], 0);
                KeyBox(new Rect(r.xMax - 94f, r.y + 4f, 88f, r.height - 8f), acts[i][0], 1);
            }
            float y = y0 + rows * (RowH + RowGap) + 8f;
            UiKit.Text(new Rect(a.x, y, a.width, 22f), "Always the same:  1 to 0 the skill bar   ·   Enter chat   ·   Esc menu   ·   F9 online   ·   F3 position and frame rate", UiKit.CentreSmall, UiKit.Dim);
        }

        static void Game(Rect a)
        {
            for (int i = 0; i < GameTabs.Length; i++)
                if (UiKit.Tab(new Rect(a.x + i * 148f, a.y, 140f, 28f), GameTabs[i], GameTab == i, "o.game." + i, UiKit.Orange)) GameTab = i;
            float half = (a.width - 12f) * 0.5f, x2 = a.x + half + 12f, y = a.y + 42f, step = RowH + RowGap;
            if (GameTab == 0)
            {
                Edit.Damage = Check(new Rect(a.x, y, half, RowH), "Damage numbers", "The numbers that rise from a blow, a heal or a gain.", Edit.Damage);
                Edit.MiniMap = Check(new Rect(x2, y, half, RowH), "Small map", "The round map in the corner of the screen.", Edit.MiniMap);
                Edit.Tracker = Check(new Rect(a.x, y + step, half, RowH), "Quest tracker", "The list of the quests in hand under the small map.", Edit.Tracker);
                Edit.Hints = Check(new Rect(x2, y + step, half, RowH), "Key hints", "The two lines of keys at the foot of the screen.", Edit.Hints);
                Edit.Fps = Check(new Rect(a.x, y + step * 2f, half, RowH), "Frame rate", "Frames a second and where you stand, under the small map.", Edit.Fps);
                Edit.LowHealth = Check(new Rect(x2, y + step * 2f, half, RowH), "Low health warning", "The rim of the screen pulses red when less than a quarter of your health is left.", Edit.LowHealth);
            }
            else if (GameTab == 1)
            {
                Edit.MyName = Check(new Rect(a.x, y, half, RowH), "Your name", "Your own name over your head.", Edit.MyName);
                Edit.PlayerNames = Check(new Rect(x2, y, half, RowH), "Other players", "The names of the other players on a server.", Edit.PlayerNames);
                Edit.MonsterNames = Check(new Rect(a.x, y + step, half, RowH), "Monsters", "Names and levels over monsters. Your target always keeps its name.", Edit.MonsterNames);
                Edit.NpcNames = Check(new Rect(x2, y + step, half, RowH), "Townsfolk", "Names over traders, guards and the people of the towns. Quest marks stay.", Edit.NpcNames);
                Edit.PetNames = Check(new Rect(a.x, y + step * 2f, half, RowH), "Pets", "Names over pets and mounts.", Edit.PetNames);
                Edit.DropNames = Check(new Rect(x2, y + step * 2f, half, RowH), "Dropped items", "Names over what lies on the ground.", Edit.DropNames);
            }
            else
            {
                var row = new Rect(a.x, y, a.width, 46f);
                RowBack(row, "How fast the camera turns while the right mouse button is held.");
                UiKit.Text(new Rect(row.x + 12f, row.y, 200f, row.height), "Camera turn speed", UiKit.Label, UiKit.Paper);
                Edit.TurnSpeed = Slider(new Rect(row.x + 220f, row.y, row.width - 310f, row.height), "o.turn", Edit.TurnSpeed);
                UiKit.Text(new Rect(row.xMax - 84f, row.y, 76f, row.height), (0.5f + Edit.TurnSpeed).ToString("0.0") + "x", UiKit.Centre, UiKit.GoldHi);
                Edit.InvertY = Check(new Rect(a.x, y + 58f, half, RowH), "Invert camera up / down", "Moving the mouse up tilts the camera down, and the other way round.", Edit.InvertY);
                Edit.Shake = Check(new Rect(x2, y + 58f, half, RowH), "Camera shake", "Heavy blows and thunder tremble the view.", Edit.Shake);
            }
        }

        public static void Draw(Hud h, Player p)
        {
            DrawHelp(h);
            Rect win = WinRect(h.W);
            if (!UIAnimationController.Begin("options", Open, win)) return;
            UiKit.Ready(h);
            UiKit.Box(new Rect(0f, 0f, h.W, Hud.RefH), new Color(0f, 0f, 0f, 0.45f));
            UiKit.Window(win, "Options");
            if (UiKit.CloseButton(win, "options")) Cancel();
            tip = "";
            for (int i = 0; i < Tabs.Length; i++)
                if (UiKit.Tab(new Rect(win.x + 24f + i * 158f, win.y + 52f, 150f, 32f), Tabs[i], Tab == i, "o.tab." + i, UiKit.Blue))
                {
                    Tab = i;
                    listenAction = "";
                    note = "";
                }
            var area = new Rect(win.x + 18f, win.y + 94f, win.width - 36f, win.height - 206f);
            UiKit.Inset(area);
            var inner = new Rect(area.x + 14f, area.y + 14f, area.width - 28f, area.height - 28f);
            if (Open)
            {
                if (Tab == 0) Video(inner);
                else if (Tab == 1) Sound(inner);
                else if (Tab == 2) Keys(inner);
                else Game(inner);
            }
            // what the row under the pointer does, or what just happened
            bool changed = !Edit.Same(Options.Now);
            string line = tip != "" ? tip : note != "" ? note : changed ? "Not applied yet." : "";
            UiKit.Text(new Rect(win.x + 20f, win.yMax - 104f, win.width - 40f, 26f), line, UiKit.CentreSmall, tip != "" ? UiKit.Paper : note != "" ? UiKit.Good : UiKit.Orange);
            float bw = 160f, gap = 18f, x = win.x + (win.width - bw * 4f - gap * 3f) * 0.5f, y = win.yMax - 66f;
            if (UiKit.Button(new Rect(x, y, bw, 38f), "Default", "o.default")) Default();
            if (UiKit.Button(new Rect(x + (bw + gap), y, bw, 38f), "Confirm", "o.confirm", true, UiKit.Blue)) Confirm();
            if (UiKit.Button(new Rect(x + (bw + gap) * 2f, y, bw, 38f), "Cancel", "o.cancel", true, UiKit.Orange)) Cancel();
            if (UiKit.Button(new Rect(x + (bw + gap) * 3f, y, bw, 38f), "Apply", "o.apply", changed)) Apply();
            UIAnimationController.End();
        }

        static readonly string[] HelpLines =
        {
            "Left click the ground to walk there. Click a monster to fight it; click again for a blow at once.",
            "Hold the right mouse button and move the mouse to turn the camera. The wheel brings it nearer or farther.",
            "The keys 1 to 0 use the skills on the bar. Skills are learned in the Skills window.",
            "Click a trader or a villager to talk. A golden ! is a quest to take, a green ? one to hand in.",
            "Pets and mounts bought in the Item Mall or from a trader lie in the bag: a double click calls them.",
            "The game saves by itself; Esc, Save now does it at once.",
        };

        static void DrawHelp(Hud h)
        {
            Rect win = HelpRect(h.W);
            if (!UIAnimationController.Begin("help", HelpOpen, win)) return;
            UiKit.Ready(h);
            UiKit.Box(new Rect(0f, 0f, h.W, Hud.RefH), new Color(0f, 0f, 0f, 0.45f));
            UiKit.Window(win, "Help");
            if (UiKit.CloseButton(win, "help"))
            {
                ShowHelp(false);
                MMORPGWindowManager.Set("menu", true);
            }
            float x = win.x + 28f, y = win.y + 56f, wide = win.width - 56f;
            UiKit.Section(new Rect(x, y, wide, 26f), "Playing", UiKit.Blue);
            y += 32f;
            foreach (string s in HelpLines)
            {
                float tall = UiKit.WrapSmall.CalcHeight(new GUIContent(s), wide - 20f);
                UiKit.Box(new Rect(x + 2f, y + 7f, 5f, 5f), UiKit.Gold, 2.5f);
                UiKit.Text(new Rect(x + 18f, y, wide - 20f, tall + 2f), s, UiKit.WrapSmall, UiKit.Paper);
                y += tall + 6f;
            }
            y += 6f;
            UiKit.Section(new Rect(x, y, wide, 26f), "Keys", UiKit.Blue);
            y += 32f;
            var acts = KeyboardInputManager.Actions;
            int rows = (acts.Length + 1) / 2;
            for (int i = 0; i < acts.Length; i++)
            {
                int col = i / rows, row = i % rows;
                float cx = x + col * (wide * 0.5f), cy = y + row * 22f;
                string keys = "";
                if (KeyboardInputManager.Keys.TryGetValue(acts[i][0], out var ks))
                    foreach (KeyCode k in ks) keys += (keys != "" ? " / " : "") + KeyboardInputManager.Name(k);
                UiKit.Text(new Rect(cx, cy, 110f, 22f), keys == "" ? "—" : keys, UiKit.Small, UiKit.GoldHi);
                UiKit.Text(new Rect(cx + 112f, cy, wide * 0.5f - 116f, 22f), acts[i][1], UiKit.Small, UiKit.Paper);
            }
            y += rows * 22f + 4f;
            UiKit.Text(new Rect(x, y, wide, 22f), "The keys can be changed in Options, Keys.", UiKit.Small, UiKit.Dim);
            if (UiKit.Button(new Rect(win.x + win.width * 0.5f - 90f, win.yMax - 58f, 180f, 38f), "Close", "help.close"))
            {
                ShowHelp(false);
                MMORPGWindowManager.Set("menu", true);
            }
            UIAnimationController.End();
        }
    }
}
