using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The start window: play alone, or on a game server (address, account,
    /// characters). The password is typed into a masked field, is never
    /// drawn, logged or stored, and is forgotten as soon as the login is sent.
    /// </summary>
    public static class LoginUi
    {
        public static bool Open;
        public static string HostText = "127.0.0.1", PortText = "24600", UserText = "", NameText = "";
        public static bool Creating;                    // the new-character form
        public static int Arch, Gender, Hair, HairColour, Skin, Outfit;
        static string passText = "", confirmDelete = "", localNote = "";

        public static readonly string[] Archetypes = { "eastern", "western", "archer" };
        public static readonly string[] ArchNames = { "Blade Warden", "Iron Knight", "Wind Archer" };
        static readonly Color Panel = new Color(0.07f, 0.08f, 0.1f, 0.96f), Bar = new Color(0.1f, 0.12f, 0.16f, 0.98f);
        static readonly Color Gold = new Color(1f, 0.85f, 0.4f), Dim = new Color(0.72f, 0.72f, 0.7f), Paper = new Color(0.95f, 0.93f, 0.85f), Bad = new Color(1f, 0.6f, 0.5f);
        static GUIStyle field, wrap;

        public static Rect WinRect(float w) => new Rect(w * 0.5f - 300f, 150f, 600f, 560f);

        /// <summary>For the test walk's picture of the masked field: something typed, never shown.</summary>
        public static void TypePassword(string text) => passText = text ?? "";

        public static string ArchName(string key)
        {
            int i = System.Array.IndexOf(Archetypes, key);
            return i >= 0 ? ArchNames[i] : key;
        }

        static string Field(Hud h, Rect r, string label, string text, int max, bool masked = false)
        {
            h.Text(new Rect(r.x, r.y, 150f, r.height), label, h.Small2, Dim);
            var fr = new Rect(r.x + 150f, r.y, r.width - 150f, r.height);
            return masked ? GUI.PasswordField(fr, text, '*', max, field) : GUI.TextField(fr, text, max, field);
        }

        static int Pick(Hud h, Rect r, string label, int value, int count, string shown)
        {
            h.Text(new Rect(r.x, r.y, 150f, r.height), label, h.Small2, Dim);
            if (GUI.Button(new Rect(r.x + 150f, r.y, 34f, r.height), "<", h.Button)) value = (value + count - 1) % count;
            h.Text(new Rect(r.x + 190f, r.y, r.width - 230f, r.height), shown, h.Small2, Paper);
            if (GUI.Button(new Rect(r.xMax - 34f, r.y, 34f, r.height), ">", h.Button)) value = (value + 1) % count;
            return value;
        }

        public static void Draw(Hud h)
        {
            if (!Open) return;
            if (field == null)
            {
                field = new GUIStyle(GUI.skin.textField) { fontSize = 16, alignment = TextAnchor.MiddleLeft };
                wrap = new GUIStyle(h.Small2) { wordWrap = true, alignment = TextAnchor.UpperLeft };
            }
            h.Box(new Rect(0f, 0f, h.W, Hud.RefH), new Color(0f, 0f, 0f, 0.45f));
            Rect r = WinRect(h.W);
            h.Box(r, Panel, 12f);
            h.Box(new Rect(r.x, r.y, r.width, 46f), Bar, 12f);
            h.Text(new Rect(r.x, r.y + 6f, r.width, 34f), "Jade Caravan Online", h.Head, Gold);
            float x = r.x + 30f, y = r.y + 66f, wd = r.width - 60f;
            string note = Online.Note != "" ? Online.Note : localNote;

            switch (Online.At)
            {
                case Online.Step.Off:
                    h.Text(new Rect(x, y, wd, 44f), "Play alone with the character kept on this PC, or on a game server with other players.", wrap, Paper);
                    y += 56f;
                    if (GUI.Button(new Rect(x, y, wd, 44f), "Single player", h.Button))
                    {
                        Open = false;
                        Sfx.Play("ui_click", 0.6f);
                    }
                    y += 74f;
                    h.Text(new Rect(x, y, wd, 22f), "Game server", h.Label, Gold);
                    y += 30f;
                    HostText = Field(h, new Rect(x, y, wd, 30f), "Address", HostText, 60);
                    y += 38f;
                    PortText = Field(h, new Rect(x, y, 260f, 30f), "UDP port", PortText, 5);
                    y += 46f;
                    if (GUI.Button(new Rect(x, y, wd, 44f), "Connect", h.Button))
                    {
                        localNote = "";
                        if (!int.TryParse(PortText, out int port) || port < 1 || port > 65535) localNote = "The port is a number from 1 to 65535.";
                        else if (HostText.Trim() == "") localNote = "Type the server's address.";
                        else Online.Connect(HostText, port);
                    }
                    y += 56f;
                    h.Text(new Rect(x, y, wd, 80f), "A server is started from the Godot build of the game:  Launcher.exe --headless --server  (UDP 24600 must be reachable). On a server, this Unity build walks, fights and chats; bags, shops, skills, quests and companions stay single player for now.", wrap, Dim);
                    break;

                case Online.Step.Login:
                    h.Text(new Rect(x, y, wd, 22f), "Server " + Online.Host + ":" + Online.Port, h.Label, Gold);
                    y += 34f;
                    UserText = Field(h, new Rect(x, y, wd, 30f), "Account ID", UserText, 16);
                    y += 38f;
                    passText = Field(h, new Rect(x, y, wd, 30f), "Password", passText, 64, true);
                    y += 46f;
                    bool login = GUI.Button(new Rect(x, y, wd * 0.5f - 6f, 44f), "Log in", h.Button);
                    bool make = GUI.Button(new Rect(x + wd * 0.5f + 6f, y, wd * 0.5f - 6f, 44f), "Create account", h.Button);
                    if (login || make)
                    {
                        Online.Login(UserText, passText, make);
                        passText = "";              // not kept a moment longer than needed
                    }
                    y += 56f;
                    h.Text(new Rect(x, y, wd, 60f), "The password is not sent to the server: a new account stores a value derived from it, and a login answers the server's challenge with a proof.", wrap, Dim);
                    if (GUI.Button(new Rect(x, r.yMax - 60f, 170f, 38f), "Back", h.Button)) Online.Close();
                    break;

                case Online.Step.Chars:
                    if (Creating) CreateForm(h, x, y, wd, r);
                    else Characters(h, x, y, wd, r);
                    break;

                default:
                    string doing = Online.At == Online.Step.Connecting || Online.At == Online.Step.Hello ? "Connecting to " + Online.Host + ":" + Online.Port + " ..."
                        : Online.At == Online.Step.Entering ? "Entering the world ..." : "Waiting for the server ...";
                    h.Text(new Rect(x, y + 60f, wd, 30f), doing, h.Head, Paper);
                    if (GUI.Button(new Rect(x, r.yMax - 60f, 170f, 38f), "Cancel", h.Button)) Online.Close();
                    break;
            }
            if (note != "") h.Text(new Rect(x + 190f, r.yMax - 62f, wd - 190f, 44f), note, wrap, Bad);
        }

        static void Characters(Hud h, float x, float y, float wd, Rect r)
        {
            h.Text(new Rect(x, y, wd, 22f), "Account " + Online.User + "   —   characters on " + Online.Host, h.Label, Gold);
            y += 32f;
            var list = Online.Roster;
            if (list.Count == 0) h.Text(new Rect(x, y, wd, 22f), "No characters yet.", h.Small2, Dim);
            for (int i = 0; i < list.Count && i < 6; i++)
            {
                object c = list[i];
                string id = J.S(c, "id");
                var row = new Rect(x, y + i * 56f, wd, 50f);
                h.Box(row, new Color(0.12f, 0.13f, 0.16f, 0.95f), 7f);
                h.Text(new Rect(row.x + 12f, row.y + 3f, 300f, 24f), J.S(c, "name"), h.Label, Paper);
                h.Text(new Rect(row.x + 12f, row.y + 25f, 330f, 20f), "Lv " + J.I(c, "level", 1) + "   " + ArchName(J.S(c, "archetype")) + "   " + J.S(c, "location"), h.Small2, Dim);
                if (confirmDelete == id)
                {
                    if (GUI.Button(new Rect(row.xMax - 232f, row.y + 8f, 110f, 34f), "Delete!", h.Button))
                    {
                        confirmDelete = "";
                        Online.DeleteCharacter(id);
                    }
                    if (GUI.Button(new Rect(row.xMax - 116f, row.y + 8f, 108f, 34f), "Keep", h.Button)) confirmDelete = "";
                }
                else
                {
                    if (GUI.Button(new Rect(row.xMax - 232f, row.y + 8f, 110f, 34f), "Enter", h.Button)) Online.Enter(id);
                    if (GUI.Button(new Rect(row.xMax - 116f, row.y + 8f, 108f, 34f), "Delete", h.Button)) confirmDelete = id;
                }
            }
            if (GUI.Button(new Rect(x, r.yMax - 110f, 200f, 38f), "New character", h.Button))
            {
                Creating = true;
                Online.Note = "";
            }
            if (GUI.Button(new Rect(x, r.yMax - 60f, 170f, 38f), "Log out", h.Button)) Online.Close();
        }

        static void CreateForm(Hud h, float x, float y, float wd, Rect r)
        {
            h.Text(new Rect(x, y, wd, 22f), "A new character", h.Label, Gold);
            y += 32f;
            NameText = Field(h, new Rect(x, y, wd, 30f), "Name", NameText, 14);
            y += 40f;
            Arch = Pick(h, new Rect(x, y, wd, 30f), "Class", Arch, Archetypes.Length, ArchNames[Arch]);
            y += 38f;
            Gender = Pick(h, new Rect(x, y, wd, 30f), "Body", Gender, 2, Gender == 0 ? "Man" : "Woman");
            y += 38f;
            Hair = Pick(h, new Rect(x, y, wd, 30f), "Hair", Hair, 4, "Style " + (Hair + 1));
            y += 38f;
            HairColour = Pick(h, new Rect(x, y, wd, 30f), "Hair colour", HairColour, 16, "Colour " + (HairColour + 1));
            y += 38f;
            Skin = Pick(h, new Rect(x, y, wd, 30f), "Skin", Skin, 4, "Tone " + (Skin + 1));
            y += 38f;
            Outfit = Pick(h, new Rect(x, y, wd, 30f), "Clothes", Outfit, 3, "Outfit " + (Outfit + 1));
            if (GUI.Button(new Rect(x, r.yMax - 110f, 200f, 38f), "Create", h.Button))
            {
                Online.CreateCharacter(NameText, Archetypes[Arch], Gender == 1, Hair, HairColour, Skin, Outfit);
                Creating = false;
            }
            if (GUI.Button(new Rect(x, r.yMax - 60f, 170f, 38f), "Cancel", h.Button)) Creating = false;
        }
    }
}
