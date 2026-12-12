using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Everything drawn over the world: life and mana, the target, names over
    /// heads, damage numbers, the message log, the teleport window and the
    /// fade. Drawn with Unity's immediate GUI on a 900-pixel-high canvas that
    /// scales with the window.
    /// </summary>
    public class Hud : MonoBehaviour
    {
        public static Hud I;
        public const float RefH = 900f;

        class Floating
        {
            public Vector3 At;
            public string Text;
            public Color Colour;
            public float Age;
            public bool Big;
        }

        readonly List<Floating> floats = new List<Floating>();
        readonly List<string> log = new List<string>();
        readonly List<float> logAge = new List<float>();
        readonly List<string> errors = new List<string>();
        public float Fade;
        public float Charge = -1f;          // 0..1 while the teleport charges
        public string Loading = "";         // shown full-screen while the world is built
        public bool MouseOverUi { get; private set; }
        public bool Hidden;                 // nothing is drawn (for pictures of the world)
        public bool MapOpen;
        public bool TeleportOpen => teleportFrom != "";
        string teleportFrom = "", teleportTo = "", teleportNote = "";
        Texture2D white;
        GUIStyle label, centre, title, small, button, left, right, head;
        float k = 1f, w = 1600f;
        public float W => w;
        public Texture2D White => white;
        public GUIStyle Label => label;
        public GUIStyle Button => button;
        public GUIStyle Small2 => left;
        public GUIStyle Right => right;
        public GUIStyle Head => head;
        bool showDebug;
        float fps;

        public static Hud Create(Transform parent)
        {
            var go = new GameObject("Hud");
            go.transform.SetParent(parent, false);
            I = go.AddComponent<Hud>();
            I.white = new Texture2D(1, 1);
            I.white.SetPixel(0, 0, Color.white);
            I.white.Apply();
            Application.logMessageReceived += I.OnLog;
            return I;
        }

        void OnDestroy() => Application.logMessageReceived -= OnLog;

        void OnLog(string message, string stack, LogType type)
        {
            if (type != LogType.Error && type != LogType.Exception && type != LogType.Assert) return;
            string first = stack != null && stack.Length > 0 ? stack.Split('\n')[0] : "";
            errors.Add(message + (first != "" ? "   [" + first.Trim() + "]" : ""));
            if (errors.Count > 6) errors.RemoveAt(0);
        }

        public static void Log(string text)
        {
            if (I == null) return;
            I.log.Add(text);
            I.logAge.Add(0f);
            if (I.log.Count > 8)
            {
                I.log.RemoveAt(0);
                I.logAge.RemoveAt(0);
            }
        }

        /// <summary>How many floating numbers have been shown so far (for the test walk).</summary>
        public int FloatCount { get; private set; }

        public static void Float(Vector3 at, string text, Color colour, bool big = false)
        {
            if (I != null) I.FloatCount++;
            if (I == null) return;
            I.floats.Add(new Floating { At = at, Text = text, Colour = colour, Big = big });
        }

        public void OpenTeleport(string city)
        {
            object cities = J.Get(J.Get(G.World, "teleport"), "cities");
            var to = J.L(J.Get(J.Get(cities, city), "to"));
            if (to.Count == 0) return;
            teleportFrom = city;
            teleportTo = J.S(to[0]);
            teleportNote = "";
        }

        public void CloseTeleport() => teleportFrom = "";

        void Update()
        {
            float dt = Time.unscaledDeltaTime;
            fps = Mathf.Lerp(fps, 1f / Mathf.Max(dt, 0.0001f), 0.05f);
            for (int i = floats.Count - 1; i >= 0; i--)
            {
                floats[i].Age += dt;
                if (floats[i].Age > 1.3f) floats.RemoveAt(i);
            }
            for (int i = 0; i < logAge.Count; i++) logAge[i] += dt;
            LoginUi.Tick();
            if (Input.GetKeyDown(KeyCode.F3)) showDebug = !showDebug;
            OptionsUi.Tick();
            if (Input.GetKeyDown(KeyCode.F4)) errors.Clear();
            MMORPGWindowManager.Tick(Player.Me);
            if (Input.GetKeyDown(KeyCode.F9) && Loading == "" && !SelfTest.Asked)
            {
                // the way in and out of a game server
                if (Online.Active) Online.LeaveWorld();
                else
                {
                    MallUi.Show(false);
                    LoginUi.Open = !LoginUi.Open;
                }
            }
            if (KeyboardInputManager.Action("mall") && Loading == "" && !LoginUi.Open && !Typing && Player.Me != null && !OptionsUi.Open && !OptionsUi.HelpOpen)
            {
                // the Item Mall (it asks before it opens)
                if (Online.Active) Log("The Item Mall is not open on a server in this build. Leave the server (F9) to use it.");
                else if (!MMORPGWindowManager.MenuOpen && !MapOpen) MallUi.Ask();
            }
            // close the window when the player walks away from the teleporter
            if (TeleportOpen && Player.Me != null && Player.Me.NearTeleporter() == null) CloseTeleport();
            if (Player.Me != null && Loading == "" && !LoginUi.Open) StatusUi.Tick(Player.Me);
            if (Loading == "") ItemPics.Tick();
            Rect win = TeleportRect();
            Vector2 m = new Vector2(Input.mousePosition.x / k, (Screen.height - Input.mousePosition.y) / k);
            MouseOverUi = (TeleportOpen && win.Contains(m)) || MapOpen || MapRect().Contains(m) || BagUi.Contains(m, w) || SkillUi.Contains(m, w) || CharacterWindowController.Contains(m, w) || MMORPGWindowManager.MenuOpen || LookUi.Contains(m, w) || QuestUi.Contains(m, w) || PetUi.Contains(m, w) || PetUi.BarContains(m, w) || MallUi.Contains(m, w) || CaravanUi.Contains(m, w) || LoginUi.Open || Typing;
            if (Player.Me != null && Loading == "" && !Online.Active && !LoginUi.Open)
            {
                BagUi.Tick(Player.Me);
                SkillUi.Tick(Player.Me);
                AlchemyUi.Tick(Player.Me);
                CharacterWindowController.Tick(Player.Me);
                LookUi.Tick(Player.Me);
                QuestUi.Tick(Player.Me);
                PetUi.Tick(Player.Me);
                MallUi.Tick(Player.Me);
                CaravanUi.Tick(Player.Me);
                Caravan.Tick(Player.Me, Time.deltaTime);
            }
        }

        /// <summary>True while a chat line is being typed (keys then belong to it).</summary>
        public bool Typing { get; private set; }
        string chatText = "";
        bool chatFocus;
        GUIStyle field;

        /// <summary>Every window shut (on the way into a server's world).</summary>
        public void CloseWindows()
        {
            MMORPGWindowManager.CloseAll();
            for (int i = 0; i < 6 && QuestUi.CloseOne(); i++) { }
            for (int i = 0; i < 6 && BagUi.CloseOne(); i++) { }
            CharacterModelPreview.Tick(Player.Me, false);
        }

        /// <summary>The chat line of a server's world: Enter opens it, Enter sends it.</summary>
        void ChatLine()
        {
            var e = Event.current;
            if (e.type == EventType.KeyDown && (e.keyCode == KeyCode.Return || e.keyCode == KeyCode.KeypadEnter))
            {
                if (Typing)
                {
                    Online.Chat(chatText);
                    chatText = "";
                    Typing = false;
                    GUI.FocusControl(null);
                }
                else
                {
                    Typing = true;
                    chatFocus = true;
                }
                e.Use();
            }
            else if (Typing && e.type == EventType.KeyDown && e.keyCode == KeyCode.Escape)
            {
                Typing = false;
                chatText = "";
                GUI.FocusControl(null);
                e.Use();
            }
            if (!Typing) return;
            if (field == null) field = new GUIStyle(GUI.skin.textField) { fontSize = 15, alignment = TextAnchor.MiddleLeft };
            Box(new Rect(14f, RefH - 62f, 520f, 30f), new Color(0.05f, 0.06f, 0.08f, 0.85f), 5f);
            GUI.SetNextControlName("chat");
            chatText = GUI.TextField(new Rect(18f, RefH - 60f, 512f, 26f), chatText, 200, field);
            if (chatFocus)
            {
                GUI.FocusControl("chat");
                chatFocus = false;
            }
        }

        Rect MapRect() => new Rect(w - 204f, 14f, 190f, 190f);

        Rect TeleportRect() => new Rect(w * 0.5f - 230f, 170f, 460f, 470f);

        void Styles()
        {
            if (label != null) return;
            label = new GUIStyle(GUI.skin.label) { fontSize = 15, richText = true, wordWrap = false };
            label.normal.textColor = Color.white;
            centre = new GUIStyle(label) { alignment = TextAnchor.MiddleCenter };
            small = new GUIStyle(centre) { fontSize = 13 };
            title = new GUIStyle(centre) { fontSize = 24, fontStyle = FontStyle.Bold };
            button = new GUIStyle(GUI.skin.button) { fontSize = 16 };
            left = new GUIStyle(label) { fontSize = 14 };
            right = new GUIStyle(left) { alignment = TextAnchor.MiddleRight };
            head = new GUIStyle(centre) { fontSize = 20, fontStyle = FontStyle.Bold };
        }

        public void Box(Rect r, Color c, float radius = 0f) => GUI.DrawTexture(r, white, ScaleMode.StretchToFill, true, 0f, c, 0f, radius);

        public void Text(Rect r, string s, GUIStyle st, Color c)
        {
            var old = GUI.color;
            GUI.color = new Color(0f, 0f, 0f, c.a * 0.85f);
            GUI.Label(new Rect(r.x + 1f, r.y + 1f, r.width, r.height), s, st);
            GUI.color = c;
            GUI.Label(r, s, st);
            GUI.color = old;
        }

        void Bar(Rect r, float part, Color fill, string text)
        {
            Box(r, new Color(0f, 0f, 0f, 0.6f), 4f);
            var inner = new Rect(r.x + 2f, r.y + 2f, (r.width - 4f) * Mathf.Clamp01(part), r.height - 4f);
            if (inner.width > 1f) Box(inner, fill, 3f);
            Text(r, text, small, Color.white);
        }

        void OnGUI()
        {
            k = Screen.height / RefH;
            w = Screen.width / k;
            GUI.matrix = Matrix4x4.Scale(new Vector3(k, k, 1f));
            Styles();
            if (Hidden) return;

            if (Loading != "")
            {
                Box(new Rect(0f, 0f, w, RefH), new Color(0.05f, 0.06f, 0.08f, 1f));
                Text(new Rect(0f, RefH * 0.5f - 60f, w, 40f), "Jade Caravan Online", title, new Color(1f, 0.86f, 0.5f));
                Text(new Rect(0f, RefH * 0.5f - 10f, w, 30f), Loading, centre, Color.white);
                Errors();
                return;
            }
            var p = Player.Me;
            var cam = Camera.main;
            if (p == null || cam == null)
            {
                Errors();
                return;
            }
            if (LoginUi.Open)
            {
                // the start screens stand alone: nothing of the game's own windows shows under them
                LoginUi.Draw(this);
                if (Fade > 0f) Box(new Rect(0f, 0f, w, RefH), new Color(0f, 0f, 0f, Mathf.Clamp01(Fade)));
                Errors();
                return;
            }

            if (Event.current.type == EventType.Repaint) Labels(p, cam);

            // player
            StatusUi.Draw(this, p);
            Text(new Rect(StatusUi.X0 + 62f, StatusUi.Y0 + StatusUi.High + 2f, 280f, 22f), "Gold: " + p.Gold.ToString("N0"), label, new Color(1f, 0.85f, 0.35f));

            // target
            if (p.Target != null && p.Target.Alive)
            {
                var t = p.Target;
                float x = w * 0.5f - 170f;
                Box(new Rect(x, 14f, 340f, 62f), new Color(0.06f, 0.07f, 0.09f, 0.72f), 8f);
                Text(new Rect(x, 16f, 340f, 24f), t.Title + "   Lv " + t.Level, centre, LevelColour(t.Level - p.Level));
                StatusUi.FoeBar(this, new Rect(x + 12f, 44f, 316f, 22f), t);
                string ails = t.StatusText;
                if (ails != "") Text(new Rect(x, 78f, 340f, 20f), ails, small, new Color(1f, 0.8f, 0.5f));
            }

            // experience
            float need = Mathf.Max(1, p.Stat("expNext"));
            Bar(new Rect(w * 0.5f - 300f, RefH - 30f, 600f, 16f), p.Level >= p.MaxLevel ? 1f : p.Exp / need,
                new Color(0.75f, 0.6f, 0.15f), p.Level >= p.MaxLevel ? "MAX" : "EXP " + (100f * p.Exp / need).ToString("0.0") + "%");

            // log
            for (int i = 0; i < log.Count; i++)
            {
                float a = Mathf.Clamp01(12f - logAge[i]);
                if (a <= 0f) continue;
                Text(new Rect(18f, RefH - 60f - (log.Count - 1 - i) * 22f, 700f, 22f), log[i], label, new Color(0.95f, 0.93f, 0.85f, a));
            }

            // prompt
            if (!TeleportOpen && !p.Travelling && p.Alive)
            {
                var near = p.NearTeleporter();
                if (near != null)
                {
                    object cities = J.Get(J.Get(G.World, "teleport"), "cities");
                    var to = J.L(J.Get(J.Get(cities, near.TeleportCity), "to"));
                    string dest = to.Count > 0 ? J.S(J.Get(cities, J.S(to[0])), "name") : "";
                    var r = new Rect(w * 0.5f - 190f, RefH - 150f, 380f, 36f);
                    Box(r, new Color(0.05f, 0.06f, 0.08f, 0.75f), 8f);
                    Text(r, "[" + KeyboardInputManager.Hint("talk") + "] Teleport — " + dest, centre, new Color(0.7f, 0.9f, 1f));
                }
            }
            if (!p.Alive) Text(new Rect(0f, RefH * 0.4f, w, 40f), "You have fallen", title, new Color(1f, 0.4f, 0.35f));
            if (Charge >= 0f)
            {
                Bar(new Rect(w * 0.5f - 160f, RefH - 200f, 320f, 22f), Charge, new Color(0.3f, 0.7f, 1f), "Opening the gate...");
            }

            // map
            Rect mr = MapRect();
            if (Options.Now.MiniMap)
            {
                MapView.Small(mr, p, white, k);
                if (Options.Now.Hints) Text(new Rect(mr.x, mr.yMax + 4f, mr.width, 18f), KeyboardInputManager.Hint("map") + ": map", small, new Color(1f, 1f, 1f, 0.55f));
            }
            if (!MapOpen) PetUi.Portraits(this, p);
            LowHealth(p);
            if (MapOpen)
            {
                Box(new Rect(0f, 0f, w, RefH), new Color(0f, 0f, 0f, 0.45f));
                MapView.Whole(new Rect(60f, 70f, w - 120f, RefH - 150f), p, white, k, centre);
                Text(new Rect(0f, RefH - 70f, w, 24f), KeyboardInputManager.Hint("map") + " or Esc: close", centre, new Color(1f, 1f, 1f, 0.8f));
            }

            BagUi.NewFrame();
            SkillTooltipController.NewFrame();
            if (!MapOpen)
            {
                SkillUi.Draw(this, p);
                SkillWindowController.Draw(this, p);
                CharacterWindowController.Draw(this, p);
                LookUi.Draw(this, p);
                QuestUi.Draw(this, p);
                PetUi.Draw(this, p);
                if (!Online.Active) CaravanUi.Draw(this, p);
                BagUi.Draw(this, p);
                SkillUi.Last(this, p);
            }
            if (TeleportOpen) TeleportWindow(p);
            if (p != null && !Online.Active) MallUi.Draw(this, p);
            MMORPGWindowManager.DrawMenu(this, p);
            OptionsUi.Draw(this, p);

            if (showDebug || Options.Now.Fps)
            {
                Vector3 at = p.transform.position;
                Text(new Rect(w - 330f, 232f, 316f, 22f), fps.ToString("0") + " fps   x " + (-at.x).ToString("0") + "  z " + at.z.ToString("0") + "  y " + at.y.ToString("0.0"),
                    label, Color.white);
            }
            if (Online.Active)
            {
                if (Options.Now.Hints) Text(new Rect(w - 730f, RefH - 26f, 720f, 20f), "Enter: chat    " + Hint("map", "map") + Hint("target", "target") + "Esc: menu    F9: leave the server    " + Hint("sound", "sound"), right, new Color(1f, 1f, 1f, 0.55f));
                Text(new Rect(14f, 132f, 420f, 20f), "  Online: " + Online.Host + "   players near: " + RemotePlayer.All.Count + "   " + Online.RoundTripMs + " ms", left, new Color(0.6f, 0.85f, 1f));
                ChatLine();
            }
            else
            {
                // two short lines in the corner: one long one would run under the experience bar
                if (Options.Now.Hints)
                {
                    Text(new Rect(w - 590f, RefH - 44f, 580f, 20f), (Hint("skills", "skills") + Hint("character", "character") + Hint("bag", "bag") + Hint("quests", "quests") + Hint("map", "map") + Hint("pets", "pets")).TrimEnd(), right, new Color(1f, 1f, 1f, 0.55f));
                    Text(new Rect(w - 690f, RefH - 26f, 680f, 20f), (Hint("alchemy", "alchemy") + Hint("look", "look") + Hint("mall", "mall") + "Esc: menu    F9: online    " + Hint("target", "target") + Hint("sound", "sound")).TrimEnd(), right, new Color(1f, 1f, 1f, 0.55f));
                }
            }
            if (Fade > 0f) Box(new Rect(0f, 0f, w, RefH), new Color(0f, 0f, 0f, Mathf.Clamp01(Fade)));
            Errors();
        }

        /// <summary>A small box of coloured lines beside the pointer (what an item or a skill is).</summary>
        public void TipBox(List<KeyValuePair<string, Color>> lines, Color border)
        {
            float wide = 150f;
            foreach (var l in lines) wide = Mathf.Max(wide, left.CalcSize(new GUIContent(l.Key)).x);
            wide = Mathf.Min(wide, 460f) + 20f;
            float tall = lines.Count * 20f + 14f;
            Vector2 m = Event.current.mousePosition;
            float x = m.x + 18f, y = m.y + 18f;
            if (x + wide > w - 6f) x = m.x - wide - 10f;
            if (y + tall > RefH - 6f) y = RefH - 6f - tall;
            var r = new Rect(Mathf.Max(6f, x), Mathf.Max(6f, y), wide, tall);
            Box(r, new Color(0.03f, 0.035f, 0.05f, 0.97f), 7f);
            GUI.DrawTexture(r, white, ScaleMode.StretchToFill, true, 0f, new Color(border.r, border.g, border.b, 0.6f), 1.2f, 7f);
            for (int i = 0; i < lines.Count; i++)
                Text(new Rect(r.x + 10f, r.y + 7f + i * 20f, wide - 20f, 20f), lines[i].Key, left, lines[i].Value);
        }

        static Color LevelColour(int diff)
        {
            if (diff >= 5) return new Color(1f, 0.35f, 0.3f);
            if (diff >= 2) return new Color(1f, 0.7f, 0.3f);
            if (diff <= -5) return new Color(0.7f, 0.7f, 0.7f);
            return Color.white;
        }

        void Labels(Player p, Camera cam)
        {
            Vector3 eye = cam.transform.position;
            foreach (var n in Person.All)
            {
                float d = (n.transform.position - eye).magnitude;
                if (d > 45f) continue;
                if (Options.Now.NpcNames) Over(cam, n.transform.position + Vector3.up * (n.Height + 0.25f), n.Title, n.Interactive ? new Color(1f, 0.86f, 0.45f) : new Color(0.85f, 0.95f, 0.85f), d, 45f);
                // someone with a quest to give (!) or to take back (?)
                string mark = d < 70f && !Online.Active ? Quests.Marker(n.NpcId, p.Level) : "";
                if (mark != "")
                {
                    Vector3 s = cam.WorldToScreenPoint(n.transform.position + Vector3.up * (n.Height + 0.25f));
                    int rows = Options.Now.NpcNames ? 1 : 0;
                    if (Options.Now.NpcNames) foreach (char ch in n.Title) if (ch == '\n') rows++;
                    if (s.z > 0f) Text(new Rect(s.x / k - 30f, (Screen.height - s.y) / k - 18f * rows - 34f, 60f, 34f), mark, title, mark == "?" ? new Color(0.55f, 1f, 0.5f) : new Color(1f, 0.82f, 0.2f));
                }
            }
            foreach (var m in Monster.All)
            {
                if (!m.Alive) continue;
                float d = (m.transform.position - eye).magnitude;
                if ((d > 40f || !Options.Now.MonsterNames) && m != p.Target) continue;
                Over(cam, m.transform.position + Vector3.up * (m.Height + 0.35f), m.Title + "  Lv " + m.Level,
                    m == p.Target ? new Color(1f, 0.55f, 0.45f) : LevelColour(m.Level - p.Level), d, 40f);
            }
            foreach (var r in RemotePlayer.All.Values)
            {
                float d = (r.transform.position - eye).magnitude;
                if (d < 70f && Options.Now.PlayerNames) Over(cam, r.transform.position + Vector3.up * 2.05f, r.Title + "  Lv " + r.Level, new Color(0.6f, 0.85f, 1f), d, 70f);
            }
            foreach (var a in PetActor.All)
            {
                float d = (a.transform.position - eye).magnitude;
                if (d < 30f && Options.Now.PetNames) Over(cam, a.transform.position + Vector3.up * (a.Height + 0.25f), a.Title, Pets.Green, d, 30f);
            }
            foreach (var d in Drop.All)
            {
                float dist = (d.transform.position - eye).magnitude;
                if (dist < 34f && Options.Now.DropNames) Over(cam, d.transform.position + Vector3.up * 0.75f, d.Title, d.Colour, dist, 34f);
            }
            if (Options.Now.MyName)
            {
                float d = (p.transform.position - eye).magnitude;
                Over(cam, p.transform.position + Vector3.up * 2.05f, p.Title + "  Lv " + p.Level, new Color(0.75f, 1f, 0.8f), Mathf.Min(d, 30f), 60f);
            }
            foreach (var f in floats)
            {
                if (!Options.Now.Damage) break;
                Vector3 s = cam.WorldToScreenPoint(f.At + Vector3.up * f.Age * 1.4f);
                if (s.z <= 0f) continue;
                var c = f.Colour;
                c.a = Mathf.Clamp01(1.6f - f.Age * 1.4f);
                var st = f.Big ? title : centre;
                Text(new Rect(s.x / k - 150f, (Screen.height - s.y) / k - 16f, 300f, 32f), f.Text, st, c);
            }
        }

        /// <summary>A key and what it does, as the hint lines write it ("S: skills    "); nothing when the action has no key.</summary>
        static string Hint(string action, string words)
        {
            string key = KeyboardInputManager.Hint(action);
            return key == "" ? "" : key + ": " + words + "    ";
        }

        /// <summary>Under a quarter of health the rim of the screen pulses red (Options, Game, Display).</summary>
        void LowHealth(Player p)
        {
            if (!Options.Now.LowHealth || !p.Alive || Event.current.type != EventType.Repaint) return;
            float part = p.Hp / (float)Mathf.Max(1, p.Stat("maxHP"));
            if (part >= 0.25f) return;
            float a = (0.16f + 0.14f * Mathf.Sin(Time.unscaledTime * 5f)) * Mathf.Clamp01((0.25f - part) * 8f + 0.5f);
            for (int i = 0; i < 4; i++)
                GUI.DrawTexture(new Rect(0f, 0f, w, RefH), white, ScaleMode.StretchToFill, true, 0f, new Color(0.9f, 0.08f, 0.05f, a * (1f - i * 0.22f)), 18f + i * 22f, 0f);
        }

        void Over(Camera cam, Vector3 world, string text, Color c, float dist, float max)
        {
            Vector3 s = cam.WorldToScreenPoint(world);
            if (s.z <= 0f) return;
            c.a = Mathf.Clamp01((max - dist) / 8f);
            int lines = 1;
            foreach (char ch in text) if (ch == '\n') lines++;
            Text(new Rect(s.x / k - 160f, (Screen.height - s.y) / k - 18f * lines, 320f, 18f * lines + 4f), text, small, c);
        }

        void TeleportWindow(Player p)
        {
            object tp = J.Get(G.World, "teleport");
            object city = J.Get(J.Get(tp, "cities"), teleportTo);
            int fee = J.I(tp, "fee", 2500);
            Rect r = TeleportRect();
            Box(r, new Color(0.07f, 0.08f, 0.1f, 0.95f), 10f);
            Box(new Rect(r.x, r.y, r.width, 40f), new Color(0.16f, 0.13f, 0.08f, 0.95f), 10f);
            Text(new Rect(r.x, r.y + 4f, r.width, 32f), "Teleport", title, new Color(1f, 0.86f, 0.5f));
            var art = new Rect(r.x + 20f, r.y + 54f, r.width - 40f, 200f);
            var tex = G.Tex(J.S(city, "art"));
            if (tex != null) GUI.DrawTexture(art, tex, ScaleMode.ScaleAndCrop);
            else Box(art, new Color(0.16f, 0.2f, 0.26f, 1f), 6f);
            Text(new Rect(r.x, r.y + 262f, r.width, 32f), J.S(city, "name"), title, Color.white);
            Text(new Rect(r.x, r.y + 294f, r.width, 22f), J.S(city, "subtitle"), centre, new Color(0.75f, 0.85f, 0.95f));
            bool enough = p.Gold >= fee;
            Text(new Rect(r.x, r.y + 326f, r.width, 22f), "Fee: " + fee.ToString("N0") + " gold", centre, new Color(1f, 0.85f, 0.35f));
            Text(new Rect(r.x, r.y + 348f, r.width, 22f), "Your gold: " + p.Gold.ToString("N0"), centre, enough ? Color.white : new Color(1f, 0.4f, 0.35f));
            if (teleportNote != "") Text(new Rect(r.x, r.y + 372f, r.width, 22f), teleportNote, centre, new Color(1f, 0.45f, 0.4f));
            GUI.enabled = !p.Travelling;
            if (GUI.Button(new Rect(r.x + 40f, r.y + 408f, 180f, 40f), "Teleport", button))
            {
                Sfx.Play("ui_click", 0.7f);
                teleportNote = p.TravelProblem(teleportFrom, teleportTo);
                if (teleportNote == "") p.Travel(teleportFrom, teleportTo);
            }
            if (GUI.Button(new Rect(r.x + r.width - 220f, r.y + 408f, 180f, 40f), "Cancel", button))
            {
                Sfx.Play("ui_click", 0.7f);
                CloseTeleport();
            }
            GUI.enabled = true;
        }

        /// <summary>Script errors are shown on screen, so that they can be reported from a played build.</summary>
        void Errors()
        {
            if (errors.Count == 0) return;
            float h = 24f + errors.Count * 20f;
            Box(new Rect(10f, 150f, w - 20f, h), new Color(0.3f, 0.02f, 0.02f, 0.85f), 6f);
            Text(new Rect(18f, 152f, w - 36f, 20f), "Errors (F4 hides them; please report these lines):", label, new Color(1f, 0.8f, 0.6f));
            for (int i = 0; i < errors.Count; i++)
                Text(new Rect(18f, 172f + i * 20f, w - 36f, 20f), errors[i], label, Color.white);
        }
    }
}
