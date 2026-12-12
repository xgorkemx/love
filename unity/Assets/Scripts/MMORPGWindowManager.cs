using UnityEngine;

namespace Jade
{
    /// <summary>
    /// One place that knows every window of the game: which key opens it,
    /// which others it cannot share the screen with, the order Esc closes
    /// them in, and whether the world should answer the mouse and the skill
    /// keys meanwhile. The windows keep their own drawing; they are opened
    /// and closed through here.
    /// </summary>
    public static class MMORPGWindowManager
    {
        /// <summary>The windows, in the order Esc closes them.</summary>
        public static readonly string[] Ids = { "options", "help", "menu", "mall", "map", "teleport", "skills", "character", "alchemy", "look", "pets", "quests", "caravan", "shop", "bag" };
        public static bool MenuOpen;
        static string menuNote = "";

        public static bool IsOpen(string id)
        {
            switch (id)
            {
                case "options": return OptionsUi.Open;
                case "help": return OptionsUi.HelpOpen;
                case "menu": return MenuOpen;
                case "mall": return MallUi.Busy;
                case "map": return Hud.I != null && Hud.I.MapOpen;
                case "teleport": return Hud.I != null && Hud.I.TeleportOpen;
                case "skills": return SkillWindowController.Open;
                case "character": return CharacterWindowController.Open;
                case "alchemy": return AlchemyUi.Open;
                case "look": return LookUi.Open;
                case "pets": return PetUi.Open;
                case "quests": return QuestUi.LogOpen || QuestUi.DialogOpen;
                case "caravan": return CaravanUi.Open;
                case "shop": return BagUi.ShopOpen;
                case "bag": return BagUi.BagOpen;
            }
            return false;
        }

        /// <summary>Whether any window is open (the bag's potion keys and the skill bar are not windows).</summary>
        public static bool AnyOpen
        {
            get
            {
                foreach (string id in Ids) if (IsOpen(id)) return true;
                return false;
            }
        }

        /// <summary>
        /// The world does not answer the mouse or the skill keys under the Skill
        /// window, the Character window or the game menu: no blow is struck by
        /// accident while a tree is read or points are placed.
        /// </summary>
        public static bool Blocking => SkillWindowController.Open || CharacterWindowController.Open || MenuOpen || MallUi.Busy || OptionsUi.Open || OptionsUi.HelpOpen;

        static void Shut(string id)
        {
            switch (id)
            {
                case "options": OptionsUi.Show(false); break;
                case "help": OptionsUi.ShowHelp(false); break;
                case "menu": MenuOpen = false; break;
                case "mall": MallUi.Show(false); break;
                case "map": if (Hud.I != null) Hud.I.MapOpen = false; break;
                case "teleport": if (Hud.I != null) Hud.I.CloseTeleport(); break;
                case "skills": SkillWindowController.Show(false); break;
                case "character": CharacterWindowController.Show(false); break;
                case "alchemy": AlchemyUi.Show(false); break;
                case "look": LookUi.Show(false); break;
                case "pets": PetUi.Show(false); break;
                case "quests": QuestUi.Close(); QuestUi.LogOpen = false; break;
                case "caravan": CaravanUi.Close(); break;
                case "shop": BagUi.CloseShop(); break;
                case "bag": BagUi.BagOpen = false; break;
            }
        }

        /// <summary>The windows that cannot stay on the screen beside one that opens.</summary>
        static string[] Rivals(string id)
        {
            switch (id)
            {
                case "mall": return new[] { "map", "teleport", "skills", "character", "alchemy", "look", "pets", "quests", "shop", "bag" };
                case "skills": return new[] { "character", "look", "pets", "quests", "alchemy", "shop", "bag", "teleport" };
                case "character": return new[] { "skills", "look", "pets", "quests", "alchemy", "shop", "teleport" };
                case "look": return new[] { "skills", "character", "pets", "quests", "alchemy", "shop" };
                case "pets": return new[] { "skills", "character", "look", "quests", "alchemy" };
                case "quests": return new[] { "skills", "character", "look", "pets" };
                case "alchemy": return new[] { "skills", "character", "look", "pets", "quests" };
                case "bag": return new[] { "skills" };
                case "shop": return new[] { "skills", "character", "look", "pets", "caravan" };
                case "caravan": return new[] { "skills", "character", "look", "pets", "quests", "alchemy", "shop", "teleport" };
            }
            return new string[0];
        }

        /// <summary>Make room for a window that is about to open.</summary>
        public static void Opening(string id)
        {
            foreach (string other in Rivals(id))
                if (IsOpen(other)) Shut(other);
        }

        public static void Set(string id, bool open)
        {
            if (IsOpen(id) == open && id != "quests") return;
            if (!open)
            {
                Shut(id);
                if (id != "skills" && id != "character" && id != "alchemy" && id != "look" && id != "pets" && id != "mall" && id != "options" && id != "help") Sfx.Play("ui_click", 0.5f);
                return;
            }
            Opening(id);
            switch (id)
            {
                case "options": MenuOpen = false; OptionsUi.Show(true); break;
                case "help": MenuOpen = false; OptionsUi.ShowHelp(true); break;
                case "menu": MenuOpen = true; menuNote = ""; Sfx.Play("ui_click", 0.5f); break;
                case "mall": MallUi.Show(true); break;
                case "map": Hud.I.MapOpen = true; break;
                case "skills": SkillWindowController.Show(true); break;
                case "character": CharacterWindowController.Show(true); break;
                case "alchemy": AlchemyUi.Show(true); break;
                case "look": LookUi.Show(true); break;
                case "pets": PetUi.Show(true); break;
                case "quests": QuestUi.Close(); QuestUi.LogOpen = true; Sfx.Play("ui_click", 0.5f); break;
                case "bag": BagUi.BagOpen = true; Sfx.Play("ui_click", 0.5f); break;
            }
        }

        /// <summary>The same key opens and closes.</summary>
        public static void Toggle(string id)
        {
            if (id == "quests") Set(id, !QuestUi.LogOpen);
            else Set(id, !IsOpen(id));
        }

        /// <summary>
        /// Esc: the window on top closes. With none open and nothing targeted
        /// the game menu opens. False when Esc was not used here (the player
        /// then lets go of the target).
        /// </summary>
        public static bool Escape()
        {
            if (OptionsUi.Open && OptionsUi.Listening)
            {
                OptionsUi.StopListening();                              // the key box keeps the key it had
                return true;
            }
            foreach (string id in Ids)
            {
                if (!IsOpen(id)) continue;
                if (id == "alchemy" && AlchemyUi.Busy) continue;        // the work in hand is finished first
                if (id == "options" || id == "help")
                {
                    Shut(id);                                           // Esc in Options is Cancel: back to the menu
                    Set("menu", true);
                    return true;
                }
                if (id == "quests") QuestUi.CloseOne();
                else Shut(id);
                if (id != "skills" && id != "character" && id != "alchemy" && id != "look" && id != "pets" && id != "mall") Sfx.Play("ui_click", 0.5f);
                return true;
            }
            if (Player.Me != null && Player.Me.Target != null) return false;
            Set("menu", true);
            return true;
        }

        /// <summary>Every window shut (on the way into a server's world, or for a picture of the world).</summary>
        public static void CloseAll()
        {
            for (int n = 0; n < 4; n++)
                foreach (string id in Ids)
                    if (IsOpen(id)) Shut(id);
        }

        /// <summary>The keys of the windows, read once a frame.</summary>
        public static void Tick(Player p)
        {
            var h = Hud.I;
            if (h == null || h.Loading != "" || h.Typing || LoginUi.Open) return;
            if (MenuOpen || OptionsUi.Open || OptionsUi.HelpOpen) return;      // only Esc speaks to the menu and its windows
            if (MallUi.Busy) return;                                    // the mall takes the whole screen (and its search line the keys)
            if (KeyboardInputManager.Action("map")) Toggle("map");
            if (p == null || Online.Active) return;                     // a server's world has no bag, skills or sheet yet
            if (h.MapOpen) return;
            if (KeyboardInputManager.Action("skills")) Toggle("skills");
            if (KeyboardInputManager.Action("character")) Toggle("character");
            if (KeyboardInputManager.Action("bag")) Toggle("bag");
            if (KeyboardInputManager.Action("quests")) Toggle("quests");
            if (KeyboardInputManager.Action("pets")) Toggle("pets");
            if (KeyboardInputManager.Action("alchemy")) Toggle("alchemy");
            if (KeyboardInputManager.Action("look")) Toggle("look");
        }

        // ------------------------------------------------------------ the game menu

        public static Rect MenuRect(float w) => new Rect(w * 0.5f - 170f, 210f, 340f, 418f);
        public static bool Contains(Vector2 m, float w) => MenuOpen || OptionsUi.Open || OptionsUi.HelpOpen;

        public static void DrawMenu(Hud h, Player p)
        {
            Rect win = MenuRect(h.W);
            if (!UIAnimationController.Begin("menu", MenuOpen, win)) return;
            UiKit.Ready(h);
            UiKit.Box(new Rect(0f, 0f, h.W, Hud.RefH), new Color(0f, 0f, 0f, 0.45f));
            UiKit.Window(win, "Game Menu");
            float x = win.x + 40f, y = win.y + 58f, bw = win.width - 80f;
            if (UiKit.Button(new Rect(x, y, bw, 40f), "Return to the game", "menu.back")) Set("menu", false);
            if (UiKit.Button(new Rect(x, y + 50f, bw, 40f), "Options", "menu.options")) Set("options", true);
            if (UiKit.Button(new Rect(x, y + 100f, bw, 40f), "Help", "menu.help")) Set("help", true);
            y += 100f;
            if (UiKit.Button(new Rect(x, y + 50f, bw, 40f), Online.Active ? "Leave the server" : "Play online", "menu.online", !SelfTest.Asked, UiKit.Blue))
            {
                MenuOpen = false;
                if (Online.Active) Online.LeaveWorld();
                else LoginUi.Open = true;
            }
            if (UiKit.Button(new Rect(x, y + 100f, bw, 40f), "Save now", "menu.save", !Online.Active))
            {
                Save.Write(p, true);
                menuNote = "Saved.";
            }
            if (UiKit.Button(new Rect(x, y + 150f, bw, 40f), "Quit the game", "menu.quit", !SelfTest.Asked, UiKit.Orange))
            {
                if (!Online.Active) Save.Write(p, true);
                Application.Quit();
            }
            UiKit.Text(new Rect(win.x, win.yMax - 58f, win.width, 22f), menuNote, UiKit.CentreSmall, UiKit.Good);
            UiKit.Text(new Rect(win.x, win.yMax - 34f, win.width, 22f), "Esc: back to the game", UiKit.CentreSmall, UiKit.Dim);
            UIAnimationController.End();
        }
    }
}
