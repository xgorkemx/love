using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The start screens, each between two black bands over the world:
    /// CONNECT (account ID, password and server over the story film),
    /// CHARACTER SELECT (the account's characters, six at most, standing in
    /// the city) and CHARACTER CUSTOMIZE (name, body, face, clothes and
    /// weapon of a new one). The password is typed into a masked field, is
    /// never drawn, logged or stored, and is forgotten as soon as the login
    /// is sent.
    /// </summary>
    public static class LoginUi
    {
        public enum Page { None, Connect, Select, Design }

        public const int MaxChars = 6;
        public const string DefaultServer = "127.0.0.1:24600";
        public static bool Open;
        public static Page Showing { get; private set; }
        public static string ServerText = DefaultServer, UserText = "", NameText = "";
        public static bool Creating;                    // the design screen
        public static bool Registering;                 // the connect screen makes a new account
        public static int Arch, Gender, Hair, HairColour, Skin, Outfit, Height = 2, Weight = 2;
        public static int Preset = -1;                  // the preset face and build (Physique), -1 the plain body
        public static int Gear = 1;                     // the kind of the first gear: armor, protector or garment
        public static string LocalNote => localNote;
        /// <summary>Whether anything typed as a password is still in memory.</summary>
        public static bool HoldsPassword => passText != "" || passAgain != "";

        public static readonly string[] Archetypes = { "eastern", "western", "archer" };
        public static readonly string[] ArchNames = { "Blade Warden", "Iron Knight", "Wind Archer" };
        static readonly string[] weaponNames = { "Jian & shield", "Longsword & kite", "Bow" };
        public static readonly string[] Gears = { "armor", "protector", "garment" };
        static readonly string[] gearNames = { "Armor", "Protector", "Garment" };
        /// <summary>The pieces a new character stands in: the level 1 set of the chosen kind.</summary>
        public static readonly string[] GearSlots = { "chest", "legs", "feet" };
        static readonly string[] heightNames = { "Short", "Lower", "Middle", "Tall", "Towering" };
        static readonly string[] weightNames = { "Slight", "Lean", "Middle", "Sturdy", "Heavy" };
        static readonly string[] archHelp =
        {
            "Blade Warden. A straight jian and a round shield: quick cuts, a sure guard, the sword arts of the east.",
            "Iron Knight. A longsword and a kite shield: heavy blows and heavy armour, the knightly arts of the west.",
            "Wind Archer. A bow held in the left hand and drawn with the right: strikes from afar, and no shield.",
        };
        static readonly string[] rowHelp =
        {
            "Name. 3 to 14 letters; an apostrophe or a hyphen may stand inside. Check asks the server whether the name is free.",
            "Gender. The body of the character. Hair styles and the cut of the clothes follow it.",
            "Hair. The way the hair is worn.",
            "Colour. The colour of the hair.",
            "Skin. The tone of the skin.",
            "Height. Five heights; the middle one is the common build.",
            "Weight. From slight to heavy, on any height.",
            "Gear. What the character starts in, the level 1 set: armor (iron: defence and life), protector (leather: even), garment (linen: against magic, and spirit).",
            "",
            "Face. Eight people for each body, every one a face and a fit build of their own. Hair, colour and skin start as theirs and can still be changed.",
        };

        static string passText = "", passAgain = "", localNote = "", confirmDelete = "";
        static bool wantLogin, wantCreate, listOpen, waitCreate, wasInside, loaded, dragTurn;
        static string asked = "";
        static int nameState, answers0;                 // 0 not asked, 1 asked
        static float askedAt, shownAt;

        /// <summary>For the test walk's picture of the masked field: something typed, never shown.</summary>
        public static void TypePassword(string text) => passText = passAgain = text ?? "";

        public static string ArchName(string key)
        {
            int i = System.Array.IndexOf(Archetypes, key);
            return i >= 0 ? ArchNames[i] : key;
        }

        // ------------------------------------------------------------ the servers known to this PC

        static List<string> Servers()
        {
            var l = new List<string>();
            foreach (string s in PlayerPrefs.GetString("jade.servers", "").Split('\n'))
                if (s.Trim() != "" && !l.Contains(s.Trim()) && l.Count < 6) l.Add(s.Trim());
            if (!l.Contains(DefaultServer)) l.Add(DefaultServer);
            return l;
        }

        /// <summary>The server and the account ID of a login that worked are kept for the next start (never the password).</summary>
        static void Remember()
        {
            if (SelfTest.Asked) return;
            string now = Online.Host + ":" + Online.Port;
            var l = Servers();
            l.Remove(now);
            l.Insert(0, now);
            PlayerPrefs.SetString("jade.servers", string.Join("\n", l.ToArray()));
            PlayerPrefs.SetString("jade.user", Online.User);
            PlayerPrefs.Save();
        }

        public static bool ParseServer(string text, out string host, out int port)
        {
            host = (text ?? "").Trim();
            port = Net.NetClient.DefaultPort;
            int c = host.LastIndexOf(':');
            if (c >= 0)
            {
                if (!int.TryParse(host.Substring(c + 1), out port) || port < 1 || port > 65535) return false;
                host = host.Substring(0, c).Trim();
            }
            return host != "";
        }

        // ------------------------------------------------------------ what the buttons do

        /// <summary>Connect (or Create account): reach the server, then log in with what was typed.</summary>
        public static void PressConnect()
        {
            localNote = "";
            Online.Note = "";
            listOpen = false;
            string user = UserText.Trim();
            if (!ParseServer(ServerText, out string host, out int port)) { localNote = "Server: an address, or address:port (ports are 1 to 65535)."; return; }
            if (user.Length < 3 || user.Length > 16) { localNote = "Account IDs are 3 to 16 characters long."; return; }
            if (passText.Length < 4) { localNote = "The password is too short (4 characters at least)."; return; }
            if (Registering && passText != passAgain) { localNote = "The two passwords are not the same."; return; }
            wantCreate = Registering;
            wantLogin = true;
            // after a refused login the connection is still open
            if (Online.At == Online.Step.Login && Online.Host == host && Online.Port == port) return;
            Online.Connect(host, port);
            if (Online.At == Online.Step.Off) wantLogin = false;
        }

        public static void PressStart()
        {
            var st = Stage.I;
            var list = Online.Roster;
            if (Online.At != Online.Step.Chars || st == null || list.Count == 0) return;
            Online.Enter(J.S(list[Mathf.Clamp(st.Selected, 0, list.Count - 1)], "id"));
        }

        /// <summary>Create: to the design screen, with a fresh design.</summary>
        public static void PressCreate()
        {
            if (Online.At != Online.Step.Chars || Online.Roster.Count >= MaxChars || Online.Local) return;
            Creating = true;
            NameText = "";
            nameState = 0;
            Height = Weight = 2;
            Preset = Physique.Count(Gender) > 0 ? 0 : -1;
            TakePreset();
            Online.Note = "";
            confirmDelete = "";
            if (Stage.I != null) Stage.I.Turn = 0f;
        }

        public static void PressCheck()
        {
            asked = NameText.Trim();
            if (asked == "") return;
            nameState = 1;
            Online.Note = "";
            answers0 = Online.NameAnswers;
            askedAt = Time.unscaledTime;
            Online.CheckName(asked);
        }

        /// <summary>Confirm: the server makes the character, and the select screen comes back with it chosen.</summary>
        public static void PressConfirm()
        {
            if (Online.At != Online.Step.Chars) return;
            waitCreate = true;
            Online.Note = "";
            Online.CreateCharacter(NameText, Archetypes[Arch], Gender == 1, Hair, HairColour, Skin, Outfit, Height, Weight, Gears[Mathf.Clamp(Gear, 0, 2)], Preset);
        }

        public static void PressCancel()
        {
            Creating = false;
            waitCreate = false;
            Online.Note = "";
        }

        /// <summary>Delete the chosen character: asked once more before it is done.</summary>
        public static void PressDelete(bool sure)
        {
            var st = Stage.I;
            var list = Online.Roster;
            if (Online.At != Online.Step.Chars || st == null || list.Count == 0) return;
            string id = J.S(list[Mathf.Clamp(st.Selected, 0, list.Count - 1)], "id");
            if (!sure) confirmDelete = id;
            else
            {
                confirmDelete = "";
                Online.DeleteCharacter(id);
            }
        }

        /// <summary>The design as the server would describe the character.</summary>
        public static Dictionary<string, object> DesignLook()
        {
            // what the server will put on the new character: the weapon of the class and the first set of the chosen kind
            string arch = Archetypes[Mathf.Clamp(Arch, 0, 2)];
            var equip = new Dictionary<string, object>();
            if (Items.Has(arch + "_weapon_1")) equip["weapon"] = arch + "_weapon_1";
            if (arch != "archer" && Items.Has("shield_1")) equip["shield"] = "shield_1";
            foreach (string slot in GearSlots)
            {
                string key = "shop_" + Gears[Mathf.Clamp(Gear, 0, 2)] + "_" + slot + "_1";
                if (Items.Has(key)) equip[slot] = key;
            }
            return new Dictionary<string, object>
            {
                { "gender", Gender == 1 ? "female" : "male" }, { "archetype", arch },
                { "hair", (double)Hair }, { "hairColor", (double)HairColour }, { "skin", (double)Skin }, { "outfit", (double)Outfit },
                { "height", (double)Height }, { "weight", (double)Weight }, { "preset", (double)Preset }, { "equip", equip },
            };
        }

        // ------------------------------------------------------------ every frame

        public static void Tick()
        {
            if (!loaded)
            {
                loaded = true;
                if (!SelfTest.Asked)
                {
                    ServerText = Servers()[0];
                    UserText = PlayerPrefs.GetString("jade.user", "");
                }
            }
            if (wantLogin && Online.At == Online.Step.Login)
            {
                wantLogin = false;
                string p = passText;
                passText = passAgain = "";          // not kept a moment longer than needed
                Online.Login(UserText, p, wantCreate, true);
            }
            else if (wantLogin && Online.At == Online.Step.Off)
            {
                wantLogin = false;
                if (Online.NoServer && Player.Me != null)
                {
                    // nobody is listening there: the same ID and password open the profile on this computer
                    string p = passText;
                    passText = passAgain = "";
                    string why = Online.LocalLogin(UserText, p);
                    if (why != "") localNote = why;
                }
            }

            bool inside = Online.User != "" && (Online.At == Online.Step.Chars || Online.At == Online.Step.Working || Online.At == Online.Step.Entering);
            if (inside && !wasInside)
            {
                Remember();
                Registering = false;
                Creating = false;
                confirmDelete = "";
                if (Stage.I != null) Stage.I.Selected = 0;
            }
            if (!inside) Creating = waitCreate = false;
            wasInside = inside;
            if (waitCreate && Online.At == Online.Step.Chars)
            {
                waitCreate = false;
                if (Online.CreateResult > 0)
                {
                    // back to the characters, the new one chosen
                    Creating = false;
                    var list = Online.Roster;
                    for (int i = 0; i < list.Count && Stage.I != null; i++)
                        if (string.Equals(J.S(list[i], "name"), NameText.Trim(), System.StringComparison.OrdinalIgnoreCase)) Stage.I.Selected = i;
                }
            }

            Page page = Page.None;
            if (Open && Hud.I != null && Hud.I.Loading == "" && Player.Me != null)
                page = !inside ? Page.Connect : Creating ? Page.Design : Page.Select;
            var st = Stage.I;
            if (page != Showing)
            {
                Showing = page;
                shownAt = Time.unscaledTime;
                listOpen = false;
                dragTurn = false;
                if (page != Page.Connect) localNote = "";
            }
            if (st == null) return;
            switch (page)
            {
                case Page.None:
                    st.Show(Stage.View.None);
                    StoryFilm.Pause();
                    break;
                case Page.Connect:
                    st.Show(Stage.View.City);
                    StoryFilm.Play(st.transform);
                    st.Blind(StoryFilm.Showing);
                    break;
                case Page.Select:
                    StoryFilm.Pause();
                    st.Show(Stage.View.Select);
                    st.Blind(false);
                    st.Roster(Online.Roster);
                    break;
                case Page.Design:
                    StoryFilm.Pause();
                    st.Show(Stage.View.Design);
                    st.Blind(false);
                    Hair = Mathf.Clamp(Hair, 0, HairCount - 1);
                    Outfit = Mathf.Clamp(Outfit, 0, OutfitCount - 1);
                    st.Design(DesignLook());
                    break;
            }
        }

        // the server keeps hair 0-15, hair colour 0-15, skin 0-3, clothes 0-2: the sliders offer what both sides know
        static int HairCount => Mathf.Min(16, Looks.HairsOf(Gender).Length);
        static int HairColours => Mathf.Min(16, Looks.HairColours.Length);
        static int SkinCount => Mathf.Min(4, Looks.Skins.Length);
        static int OutfitCount => Mathf.Min(3, Looks.OutfitsOf(Gender).Length);
        static int PresetCount => Mathf.Min(8, Physique.Count(Gender));

        /// <summary>For the test walk: a body and one of its preset characters, as the rows would choose them.</summary>
        public static void ChoosePreset(int gender, int preset)
        {
            Gender = Mathf.Clamp(gender, 0, 1);
            Hair = Mathf.Clamp(Hair, 0, HairCount - 1);
            Outfit = Mathf.Clamp(Outfit, 0, OutfitCount - 1);
            Preset = PresetCount > 0 ? Mathf.Clamp(preset, 0, PresetCount - 1) : -1;
            TakePreset();
        }

        /// <summary>A preset chosen: its hair, hair colour and skin become the design's (they can be changed after).</summary>
        static void TakePreset()
        {
            var p = Physique.Get(Gender, Preset);
            if (p == null) return;
            Hair = Mathf.Clamp(p.Hair, 0, HairCount - 1);
            HairColour = Mathf.Clamp(p.HairColour, 0, HairColours - 1);
            Skin = Mathf.Clamp(p.Skin, 0, SkinCount - 1);
        }

        // ------------------------------------------------------------ drawing

        public static void Draw(Hud h)
        {
            if (!Open || Showing == Page.None) return;
            Deco.Ready();
            switch (Showing)
            {
                case Page.Connect: Connect(h); break;
                case Page.Select: Select(h); break;
                case Page.Design: DesignPage(h); break;
            }
            GUI.enabled = true;
        }

        static Rect View(Hud h) => new Rect(0f, Deco.BandH, h.W, Hud.RefH - Deco.BandH * 2f);

        static void Note(Hud h, Rect r, string text, Color c)
        {
            if (text == "") return;
            float tall = Mathf.Max(30f, Deco.Wrap.CalcHeight(new GUIContent(text), r.width - 24f) + 12f);
            var box = new Rect(r.x, r.y, r.width, tall);
            h.Box(box, new Color(0f, 0f, 0f, 0.72f), 6f);
            GUI.color = c;
            GUI.Label(new Rect(box.x + 12f, box.y + 6f, box.width - 24f, box.height - 12f), text, Deco.Wrap);
            GUI.color = Color.white;
        }

        static string Doing()
        {
            switch (Online.At)
            {
                case Online.Step.Connecting:
                case Online.Step.Hello: return "Reaching " + Online.Host + ":" + Online.Port + " ...";
                case Online.Step.Entering: return "Entering the world ...";
                case Online.Step.Working: return Online.User == "" ? "Logging in ..." : "Waiting for the server ...";
                default: return wantLogin ? "Logging in ..." : "";
            }
        }

        static void Connect(Hud h)
        {
            float w = h.W;
            Rect view = View(h);
            var e = Event.current;
            bool enter = e.type == EventType.KeyDown && (e.keyCode == KeyCode.Return || e.keyCode == KeyCode.KeypadEnter);
            double t = (Time.unscaledTime - shownAt) % 40.0;
            if (StoryFilm.Showing)
            {
                Texture pic = StoryFilm.Picture;
                float ta = (float)pic.width / pic.height, va = view.width / view.height;
                Rect uv = va > ta ? new Rect(0f, (1f - ta / va) * 0.5f, 1f, ta / va) : new Rect((1f - va / ta) * 0.5f, 0f, va / ta, 1f);
                GUI.DrawTextureWithTexCoords(view, pic, uv);
                t = StoryFilm.Time;
            }
            h.Box(view, new Color(0f, 0f, 0f, 0.16f));
            string cap = StoryFilm.CaptionAt(t, out float alpha);
            if (cap != "") Deco.Label(new Rect(0f, view.yMax - 62f, w, 36f), cap, Deco.Big, new Color(Deco.Paper.r, Deco.Paper.g, Deco.Paper.b, alpha), 1.5f);
            Deco.Bands(h, "CONNECT");
            Deco.Pic(new Rect(w * 0.5f - 290f, view.y + 20f, 580f, 182f), Deco.Logo, Color.white);

            // ID, password and server, Connect and Exit: an ID the server does not know yet is made an account by its first login
            var r = new Rect(w * 0.5f - 230f, view.y + 214f, 460f, 234f);
            Deco.PanelBox(r);
            float x = r.x + 28f, y = r.y + 24f, wd = r.width - 56f, lab = 92f;
            bool busy = Online.Busy || wantLogin;
            GUI.enabled = !busy;
            Deco.Label(new Rect(x, y, lab, 34f), "ID", Deco.CapsLeft, Deco.Gold);
            UserText = GUI.TextField(new Rect(x + lab, y, wd - lab, 34f), UserText, 16, Deco.Field);
            y += 44f;
            Deco.Label(new Rect(x, y, lab, 34f), "PW", Deco.CapsLeft, Deco.Gold);
            passText = GUI.PasswordField(new Rect(x + lab, y, wd - lab, 34f), passText, '*', 64, Deco.Field);
            y += 44f;
            Deco.Label(new Rect(x, y, lab, 34f), "Server", Deco.CapsLeft, Deco.Gold);
            ServerText = GUI.TextField(new Rect(x + lab, y, wd - lab - 50f, 34f), ServerText, 70, Deco.Field);
            if (Deco.Press(new Rect(x + wd - 44f, y, 44f, 34f), "List", true, Deco.SmallButton)) listOpen = !listOpen;
            float listY = y;
            y += 52f;
            GUI.enabled = true;

            float half = (wd - 12f) * 0.5f;
            if (busy)
            {
                Deco.Label(new Rect(x, y, wd - 150f, 44f), Doing(), Deco.Text, Deco.Paper);
                if (Deco.Press(new Rect(x + wd - 140f, y, 140f, 44f), "Cancel"))
                {
                    wantLogin = false;
                    Online.Close();
                }
            }
            else
            {
                if (Deco.Press(new Rect(x, y, half, 44f), "Connect") || enter) PressConnect();
                if (Deco.Press(new Rect(x + half + 12f, y, half, 44f), "Exit")) Application.Quit();
            }
            string note = localNote != "" ? localNote : Online.Note;
            Note(h, new Rect(r.x, r.yMax + 8f, r.width, 30f), note, Deco.Bad);

            if (listOpen && !busy)
            {
                var servers = Servers();
                var lr = new Rect(r.xMax + 8f, listY - 8f, 250f, 16f + servers.Count * 36f);
                Deco.PanelBox(lr);
                for (int i = 0; i < servers.Count; i++)
                    if (Deco.Press(new Rect(lr.x + 8f, lr.y + 8f + i * 36f, lr.width - 16f, 32f), servers[i] == DefaultServer ? servers[i] + "  (this PC)" : servers[i], true, Deco.SmallButton))
                    {
                        ServerText = servers[i];
                        listOpen = false;
                    }
            }
            float bottom = Hud.RefH - Deco.BandH;
            Deco.Label(new Rect(40f, bottom + 28f, w * 0.6f, 22f), "Jade Caravan Online  ·  Unity client", Deco.Text, Deco.Dim);
        }

        static void Select(Hud h)
        {
            float w = h.W, bottom = Hud.RefH - Deco.BandH;
            Rect view = View(h);
            var e = Event.current;
            var st = Stage.I;
            var list = Online.Roster;
            int n = Mathf.Min(list.Count, MaxChars);
            bool busy = Online.At != Online.Step.Chars;
            int sel = st != null ? Mathf.Clamp(st.Selected, 0, Mathf.Max(0, n - 1)) : 0;
            Deco.Bands(h, "CHARACTER SELECT");
            Deco.Label(new Rect(w - 640f, Deco.BandH - 56f, 600f, 28f), "Account " + Online.User + (Online.NewAccount ? " (new)" : "") + "   ·   " + (Online.Local ? "this computer (no server answered)" : Online.Host + ":" + Online.Port), Deco.TextRight, Deco.Dim);

            for (int i = 0; i < n && st != null; i++)
            {
                Rect fr = st.RectOf(i);
                if (fr.height < 20f) continue;
                object c = list[i];
                bool on = i == sel;
                float top = Mathf.Max(view.y + 6f, fr.y - (on ? 66f : 58f));
                Deco.Label(new Rect(fr.center.x - 160f, top, 320f, 30f), J.S(c, "name"), on ? Deco.Big : Deco.Caps, on ? Deco.GoldHi : Deco.Paper, 1.5f);
                Deco.Label(new Rect(fr.center.x - 160f, top + (on ? 30f : 26f), 320f, 22f), "Lv " + J.I(c, "level", 1) + "   " + ArchName(J.S(c, "archetype")), Deco.TextCentre, on ? Deco.Jade : Deco.Dim);
            }
            if (n == 0 && !busy) Deco.Label(new Rect(0f, view.center.y - 20f, w, 40f), "No characters yet. Create designs your first one.", Deco.Big, Deco.Paper, 1.5f);
            if (busy) Deco.Label(new Rect(0f, view.yMax - 70f, w, 40f), Doing(), Deco.Big, Deco.Paper, 1.5f);
            if (Online.Note != "") Note(h, new Rect(w * 0.5f - 260f, view.y + 14f, 520f, 30f), Online.Note, Deco.Bad);

            // the page of the roster, and who is chosen
            Deco.Label(new Rect(w * 0.5f - 120f, bottom + 20f, 240f, 30f), "[  " + n + "  /  " + (Online.Local ? 1 : MaxChars) + "  ]", Deco.Caps, Deco.Gold);
            if (n > 0)
            {
                object c = list[sel];
                Deco.Label(new Rect(w * 0.5f - 300f, bottom + 54f, 600f, 24f), J.S(c, "name") + "   ·   Lv " + J.I(c, "level", 1) + " " + ArchName(J.S(c, "archetype")) + "   ·   " + Place(J.S(c, "location")), Deco.TextCentre, Deco.Paper);
            }
            Deco.Label(new Rect(40f, bottom + 44f, 420f, 22f), "Click a character to choose it; twice to start.", Deco.Text, Deco.Dim);

            // the buttons, bottom right
            float bw = 138f, gap = 10f, bx = w - 34f - bw * 4f - gap * 3f, by = bottom + 34f;
            bool asking = confirmDelete != "";
            GUI.enabled = !asking;
            if (Deco.Press(new Rect(bx, by, bw, 46f), "Start", n > 0 && !busy)) PressStart();
            if (Deco.Press(new Rect(bx + (bw + gap), by, bw, 46f), "Create", n < MaxChars && !busy && !Online.Local)) PressCreate();
            if (Deco.Press(new Rect(bx + (bw + gap) * 2f, by, bw, 46f), "Delete", n > 0 && !busy && !Online.Local)) PressDelete(false);
            if (Deco.Press(new Rect(bx + (bw + gap) * 3f, by, bw, 46f), "Exit"))
            {
                Online.Close();
                Online.Note = "";
            }
            GUI.enabled = true;

            if (asking)
            {
                string who = "";
                foreach (object c in list) if (J.S(c, "id") == confirmDelete) who = J.S(c, "name");
                if (who == "") confirmDelete = "";
                var d = new Rect(w * 0.5f - 240f, view.center.y - 90f, 480f, 180f);
                Deco.PanelBox(d);
                Deco.Label(new Rect(d.x, d.y + 20f, d.width, 30f), "Delete " + who + "?", Deco.Big, Deco.GoldHi);
                GUI.color = Deco.Paper;
                GUI.Label(new Rect(d.x + 30f, d.y + 62f, d.width - 60f, 44f), "The character and all it owns are taken off the server for good.", Deco.Wrap);
                GUI.color = Color.white;
                if (Deco.Press(new Rect(d.x + 30f, d.yMax - 62f, 200f, 44f), "Delete", !busy)) PressDelete(true);
                if (Deco.Press(new Rect(d.xMax - 230f, d.yMax - 62f, 200f, 44f), "Keep")) confirmDelete = "";
            }
            else if (!busy && st != null && e.type == EventType.MouseDown && e.button == 0 && view.Contains(e.mousePosition))
            {
                int hit = st.FigureAt(e.mousePosition);
                if (hit >= 0)
                {
                    bool again = hit == st.Selected;
                    st.Selected = hit;
                    st.Greet();
                    Sfx.Play("ui_click", 0.5f);
                    if (again && e.clickCount >= 2) PressStart();
                    e.Use();
                }
            }
        }

        static string Place(string key)
        {
            if (key == "") return "Dunhuang Gate";
            string s = key.Replace('_', ' ');
            return char.ToUpperInvariant(s[0]) + s.Substring(1);
        }

        static string NameAnswer(out Color c)
        {
            c = Deco.Dim;
            if (nameState == 0 || asked != NameText.Trim()) return "";
            if (Online.NameAnswers != answers0 && Online.NameChecked == asked)
            {
                c = Online.NameOk ? Deco.Good : Deco.Bad;
                return Online.NameOk ? "This name is free." : Online.NameMsg;
            }
            if (Time.unscaledTime - askedAt > 4f) return "No answer: this server checks the name on Confirm.";
            return "Asking the server ...";
        }

        static bool sliderHover;

        static int Row(Hud h, ref float y, float x, float wd, string label, int value, int count, string shown, int index, ref int help)
        {
            var row = new Rect(x, y, wd, 30f);
            Deco.Label(new Rect(x, y, 100f, 30f), label, Deco.CapsLeft, Deco.Gold);
            value = Deco.Slider(h, new Rect(x + 100f, y, wd - 100f - 124f, 30f), Mathf.Clamp(value, 0, count - 1), count);
            Deco.Label(new Rect(x + wd - 118f, y, 118f, 30f), shown, Deco.TextRight, Deco.Paper);
            if (row.Contains(Event.current.mousePosition)) help = index;
            y += 42f;
            return value;
        }

        static void DesignPage(Hud h)
        {
            float w = h.W, bottom = Hud.RefH - Deco.BandH;
            Rect view = View(h);
            var e = Event.current;
            var st = Stage.I;
            bool busy = Online.At != Online.Step.Chars;
            int help = -1;
            Deco.Bands(h, "CHARACTER CUSTOMIZE");

            var r = new Rect(36f, view.y + 24f, 470f, PresetCount > 0 ? 548f : 506f);
            Deco.PanelBox(r);
            float x = r.x + 22f, y = r.y + 22f, wd = r.width - 44f;
            GUI.enabled = !busy;
            Deco.Label(new Rect(x, y, 100f, 34f), "Name", Deco.CapsLeft, Deco.Gold);
            string before = NameText;
            NameText = GUI.TextField(new Rect(x + 100f, y, wd - 100f - 96f, 34f), NameText, 14, Deco.Field);
            if (NameText != before)
            {
                nameState = 0;
                Online.Note = "";
            }
            if (Deco.Press(new Rect(x + wd - 88f, y, 88f, 34f), "Check", !busy && NameText.Trim() != "", Deco.SmallButton)) PressCheck();
            if (new Rect(x, y, wd, 34f).Contains(e.mousePosition)) help = 0;
            y += 36f;
            string answer = NameAnswer(out Color ac);
            GUI.color = ac;
            GUI.Label(new Rect(x + 100f, y, wd - 100f, 36f), answer, Deco.Wrap);
            GUI.color = Color.white;
            y += 40f;

            Deco.Label(new Rect(x, y, 100f, 34f), "Gender", Deco.CapsLeft, Deco.Gold);
            float gw = (wd - 100f - 10f) * 0.5f;
            for (int g = 0; g < 2; g++)
            {
                var gr = new Rect(x + 100f + g * (gw + 10f), y, gw, 34f);
                if (Deco.Press(gr, g == 0 ? "Male" : "Female", !busy, Deco.SmallButton) && Gender != g)
                {
                    Gender = g;
                    Hair = Mathf.Clamp(Hair, 0, HairCount - 1);
                    Outfit = Mathf.Clamp(Outfit, 0, OutfitCount - 1);
                    Preset = PresetCount > 0 ? Mathf.Clamp(Preset, 0, PresetCount - 1) : -1;
                    TakePreset();
                }
                if (Gender == g) h.Box(new Rect(gr.x + 10f, gr.yMax - 5f, gr.width - 20f, 2f), Deco.Jade);
            }
            if (new Rect(x, y, wd, 34f).Contains(e.mousePosition)) help = 1;
            y += 48f;

            if (PresetCount > 0)
            {
                int was = Preset;
                Preset = Row(h, ref y, x, wd, "Face", Preset, PresetCount, Physique.NameOf(Gender, Preset), 9, ref help);
                if (Preset != was) TakePreset();
            }
            Hair = Row(h, ref y, x, wd, "Hair", Hair, HairCount, Looks.HairsOf(Gender)[Mathf.Clamp(Hair, 0, HairCount - 1)].Name, 2, ref help);
            HairColour = Row(h, ref y, x, wd, "Colour", HairColour, HairColours, Looks.HairColours[Mathf.Clamp(HairColour, 0, HairColours - 1)].Name, 3, ref help);
            Skin = Row(h, ref y, x, wd, "Skin", Skin, SkinCount, Looks.Skins[Mathf.Clamp(Skin, 0, SkinCount - 1)].Name, 4, ref help);
            Height = Row(h, ref y, x, wd, "Height", Height, 5, heightNames[Mathf.Clamp(Height, 0, 4)], 5, ref help);
            Weight = Row(h, ref y, x, wd, "Weight", Weight, 5, weightNames[Mathf.Clamp(Weight, 0, 4)], 6, ref help);
            Gear = Row(h, ref y, x, wd, "Gear", Gear, 3, gearNames[Mathf.Clamp(Gear, 0, 2)], 7, ref help);
            Arch = Row(h, ref y, x, wd, "Weapon", Arch, 3, weaponNames[Mathf.Clamp(Arch, 0, 2)], 8, ref help);
            GUI.enabled = true;
            Deco.Label(new Rect(x, y - 4f, 100f, 28f), "Class", Deco.CapsLeft, Deco.Gold);
            Deco.Label(new Rect(x + 100f, y - 4f, wd - 100f, 28f), ArchNames[Mathf.Clamp(Arch, 0, 2)], Deco.CapsLeft, Deco.Jade);

            // what the pointer is on, explained
            var hb = new Rect(w - 36f - 400f, view.yMax - 24f - 132f, 400f, 132f);
            Deco.PanelBox(hb);
            string text = help >= 0 && help < rowHelp.Length && rowHelp[help] != "" ? rowHelp[help] : archHelp[Mathf.Clamp(Arch, 0, 2)];
            int dot = text.IndexOf('.');
            Deco.Label(new Rect(hb.x + 18f, hb.y + 12f, hb.width - 36f, 26f), text.Substring(0, dot), Deco.CapsLeft, Deco.GoldHi);
            GUI.color = Deco.Paper;
            GUI.Label(new Rect(hb.x + 18f, hb.y + 44f, hb.width - 36f, hb.height - 52f), text.Substring(dot + 1).Trim(), Deco.Wrap);
            GUI.color = Color.white;

            // turn and look closer
            float cx = w * 0.5f, ty = view.yMax - 64f;
            bool repaint = e.type == EventType.Repaint;
            if (GUI.RepeatButton(new Rect(cx - 124f, ty, 60f, 40f), "<", Deco.Button) && repaint && st != null) st.Turn += 110f * Time.unscaledDeltaTime;
            if (Deco.Press(new Rect(cx - 56f, ty, 112f, 40f), st != null && st.Near ? "Whole" : "Face", true, Deco.SmallButton) && st != null) st.Near = !st.Near;
            if (GUI.RepeatButton(new Rect(cx + 64f, ty, 60f, 40f), ">", Deco.Button) && repaint && st != null) st.Turn -= 110f * Time.unscaledDeltaTime;

            if (busy) Deco.Label(new Rect(0f, view.y + 20f, w, 40f), Doing(), Deco.Big, Deco.Paper, 1.5f);
            else if (Online.Note != "") Note(h, new Rect(w * 0.5f - 230f, view.y + 14f, 460f, 30f), Online.Note, Deco.Bad);

            Deco.Label(new Rect(40f, bottom + 44f, 620f, 22f), "Drag on the figure to turn it; the wheel looks closer.", Deco.Text, Deco.Dim);
            float bw = 150f, by = bottom + 34f;
            if (Deco.Press(new Rect(w - 34f - bw * 2f - 10f, by, bw, 46f), "Confirm", !busy && NameText.Trim() != "")) PressConfirm();
            if (Deco.Press(new Rect(w - 34f - bw, by, bw, 46f), "Cancel", !busy)) PressCancel();

            // the figure itself: drag turns it, the wheel goes to the face and back
            if (st == null) return;
            bool free = view.Contains(e.mousePosition) && !r.Contains(e.mousePosition) && !hb.Contains(e.mousePosition) && e.mousePosition.y < ty - 6f;
            if (e.type == EventType.MouseDown && e.button == 0) dragTurn = free && GUIUtility.hotControl == 0;
            if (e.rawType == EventType.MouseUp) dragTurn = false;
            if (dragTurn && e.type == EventType.MouseDrag)
            {
                st.Turn -= e.delta.x * 0.6f;
                e.Use();
            }
            if (free && e.type == EventType.ScrollWheel)
            {
                st.Near = e.delta.y < 0f;
                e.Use();
            }
        }
    }
}
