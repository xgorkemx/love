using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The quests on screen: what a person of the city has to say (opened by
    /// walking up to them), the tracker under the small map, and the quest
    /// log (L).
    /// </summary>
    public static class QuestUi
    {
        public static Person Npc;                 // the person spoken with, or null
        public static bool LogOpen;
        public static string Note = "";
        static string sel = "", logSel = "";
        static GUIStyle wrap, mid, big;
        static readonly Color Panel = new Color(0.07f, 0.08f, 0.1f, 0.95f), Bar = new Color(0.16f, 0.13f, 0.08f, 0.96f);
        static readonly Color Gold = new Color(1f, 0.85f, 0.4f), Green = new Color(0.55f, 0.95f, 0.55f), Dim = new Color(0.72f, 0.72f, 0.7f), Paper = new Color(0.95f, 0.93f, 0.85f);

        public static bool DialogOpen => Npc != null;
        public static string Selected => sel;
        public static Rect DialogRect(float w) => new Rect(w * 0.5f - 320f, 110f, 640f, 600f);
        public static Rect LogRect(float w) => new Rect(40f, 110f, 660f, 600f);
        public static bool Contains(Vector2 m, float w) => (DialogOpen && DialogRect(w).Contains(m)) || (LogOpen && LogRect(w).Contains(m));

        /// <summary>Speak with a person about their quests.</summary>
        public static void OpenNpc(Person n, Player p)
        {
            Npc = n;
            Note = "";
            LogOpen = false;
            LookUi.Show(false);
            SkillUi.Open = false;
            List<Quests.Def> offer = new List<Quests.Def>(), turnIn = new List<Quests.Def>(), active = new List<Quests.Def>(), later = new List<Quests.Def>();
            Quests.ForNpc(n.NpcId, p.Level, offer, turnIn, active, later);
            sel = turnIn.Count > 0 ? turnIn[0].Id : offer.Count > 0 ? offer[0].Id : active.Count > 0 ? active[0].Id : later.Count > 0 ? later[0].Id : "";
            Sfx.Play("ui_click", 0.5f);
        }

        public static void Close()
        {
            Npc = null;
            Note = "";
        }

        /// <summary>Close the window on top; false when none was open.</summary>
        public static bool CloseOne()
        {
            if (DialogOpen) { Close(); return true; }
            if (LogOpen) { LogOpen = false; return true; }
            return false;
        }

        public static void Tick(Player p)
        {
            if (Input.GetKeyDown(KeyCode.L))
            {
                LogOpen = !LogOpen;
                if (LogOpen) Close();
                Sfx.Play("ui_click", 0.5f);
            }
            if (DialogOpen && (!p.Alive || p.Travelling || (Npc.transform.position - p.transform.position).magnitude > 9f)) Close();
        }

        static void Styles(Hud h)
        {
            if (wrap != null) return;
            wrap = new GUIStyle(h.Small2) { wordWrap = true, alignment = TextAnchor.UpperLeft, fontSize = 15 };
            mid = new GUIStyle(h.Small2) { alignment = TextAnchor.MiddleCenter };
            big = new GUIStyle(h.Small2) { fontSize = 19, fontStyle = FontStyle.Bold };
        }

        public static void Draw(Hud h, Player p)
        {
            Styles(h);
            Tracker(h, p);
            if (DialogOpen) Dialog(h, p);
            if (LogOpen) Log(h, p);
        }

        /// <summary>The lines the tracker shows now (also read by the test walk).</summary>
        public static List<KeyValuePair<string, Color>> TrackerLines()
        {
            var lines = new List<KeyValuePair<string, Color>>();
            var active = Quests.Active();
            if (active.Count == 0) return lines;
            lines.Add(new KeyValuePair<string, Color>("<b>Quests</b>  (L)", Gold));
            for (int n = 0; n < active.Count && n < 5; n++)
            {
                var q = active[n];
                bool done = Quests.IsComplete(q);
                lines.Add(new KeyValuePair<string, Color>("<b>" + q.Title + "</b>", done ? Green : Paper));
                if (done)
                {
                    lines.Add(new KeyValuePair<string, Color>("Return to " + Quests.NpcName(q.TurnIn), Green));
                    continue;
                }
                for (int i = 0; i < q.Objectives.Length; i++)
                {
                    int have = Quests.ProgressOf(q, i);
                    lines.Add(new KeyValuePair<string, Color>(q.Objectives[i].Label + "  " + have + "/" + q.Objectives[i].Count, have >= q.Objectives[i].Count ? Dim : Color.white));
                }
            }
            return lines;
        }

        static void Tracker(Hud h, Player p)
        {
            var lines = TrackerLines();
            float y = 232f;
            foreach (var l in lines)
            {
                h.Text(new Rect(h.W - 334f, y, 320f, 20f), l.Key, h.Right, l.Value);
                y += 20f;
            }
        }

        static string RewardLine(Quests.Def q)
        {
            var parts = new List<string>();
            if (q.Exp > 0) parts.Add(q.Exp.ToString("N0") + " exp");
            if (q.Gold > 0) parts.Add(q.Gold.ToString("N0") + " gold");
            foreach (var e in Quests.RewardItems(q)) parts.Add(Items.Name(e.Key) + (e.Value > 1 ? " x" + e.Value : ""));
            return string.Join(",  ", parts.ToArray());
        }

        /// <summary>A quest's text, what it asks and what it gives, from `y` down; returns where it ends.</summary>
        static float Detail(Hud h, Quests.Def q, Rect r, float y, bool handing)
        {
            h.Text(new Rect(r.x, y, r.width, 26f), q.Title, big, Gold);
            y += 30f;
            string text = handing ? q.Done : q.Text;
            float tall = wrap.CalcHeight(new GUIContent(text), r.width);
            h.Text(new Rect(r.x, y, r.width, tall), text, wrap, Paper);
            y += tall + 14f;
            string st = Quests.StateOf(q.Id);
            for (int i = 0; i < q.Objectives.Length; i++)
            {
                int have = st == "done" ? q.Objectives[i].Count : st == "active" ? Quests.ProgressOf(q, i) : 0;
                bool full = have >= q.Objectives[i].Count;
                h.Text(new Rect(r.x + 8f, y, r.width - 8f, 20f), (full ? "<color=#8cf28c>done</color>  " : "-  ") + q.Objectives[i].Label + (st == "" ? "  (" + q.Objectives[i].Count + ")" : "  " + have + "/" + q.Objectives[i].Count),
                    h.Small2, full ? Dim : Color.white);
                y += 21f;
            }
            y += 8f;
            h.Text(new Rect(r.x, y, r.width, 20f), "Reward", h.Small2, Dim);
            y += 20f;
            string reward = RewardLine(q);
            tall = wrap.CalcHeight(new GUIContent(reward), r.width - 8f);
            h.Text(new Rect(r.x + 8f, y, r.width - 8f, tall), reward, wrap, Gold);
            return y + tall + 8f;
        }

        static bool Row(Hud h, Rect r, string mark, Color markColour, string text, Color colour, bool chosen)
        {
            if (chosen) h.Box(r, new Color(0.24f, 0.2f, 0.12f, 0.9f), 5f);
            h.Text(new Rect(r.x + 6f, r.y, 22f, r.height), mark, mid, markColour);
            h.Text(new Rect(r.x + 30f, r.y, r.width - 34f, r.height), text, h.Small2, colour);
            return GUI.Button(r, GUIContent.none, GUIStyle.none);
        }

        static void Dialog(Hud h, Player p)
        {
            Rect r = DialogRect(h.W);
            h.Box(r, Panel, 10f);
            h.Box(new Rect(r.x, r.y, r.width, 40f), Bar, 10f);
            h.Text(new Rect(r.x, r.y + 4f, r.width, 32f), Npc.Title.Split('\n')[0], h.Head, Gold);
            List<Quests.Def> offer = new List<Quests.Def>(), turnIn = new List<Quests.Def>(), active = new List<Quests.Def>(), later = new List<Quests.Def>();
            Quests.ForNpc(Npc.NpcId, p.Level, offer, turnIn, active, later);
            // the list on the left
            float y = r.y + 54f;
            var all = new List<Quests.Def>();
            foreach (var q in turnIn)
            {
                if (Row(h, new Rect(r.x + 10f, y, 210f, 26f), "?", Green, q.Title, Green, sel == q.Id)) Pick(q.Id);
                all.Add(q);
                y += 28f;
            }
            foreach (var q in offer)
            {
                if (Row(h, new Rect(r.x + 10f, y, 210f, 26f), "!", Gold, q.Title, Paper, sel == q.Id)) Pick(q.Id);
                all.Add(q);
                y += 28f;
            }
            foreach (var q in active)
            {
                if (Row(h, new Rect(r.x + 10f, y, 210f, 26f), "..", Dim, q.Title, Dim, sel == q.Id)) Pick(q.Id);
                all.Add(q);
                y += 28f;
            }
            foreach (var q in later)
            {
                if (Row(h, new Rect(r.x + 10f, y, 210f, 26f), "", Dim, q.Title + "  (Lv " + q.Level + ")", new Color(0.55f, 0.55f, 0.55f), sel == q.Id)) Pick(q.Id);
                all.Add(q);
                y += 28f;
            }
            if (all.Count == 0) h.Text(new Rect(r.x + 16f, r.y + 60f, r.width - 32f, 22f), "\"Safe roads, traveller.\"", h.Small2, Paper);
            h.Box(new Rect(r.x + 228f, r.y + 50f, 1f, r.height - 116f), new Color(1f, 1f, 1f, 0.12f));

            // the chosen quest on the right
            var chosen = Quests.Get(sel);
            if (chosen != null && !all.Contains(chosen)) chosen = all.Count > 0 ? all[0] : null;
            if (chosen != null)
            {
                sel = chosen.Id;
                bool handing = turnIn.Contains(chosen);
                var area = new Rect(r.x + 242f, r.y + 54f, r.width - 258f, r.height - 130f);
                float end = Detail(h, chosen, area, area.y, handing);
                var b = new Rect(area.x, Mathf.Min(end + 6f, r.yMax - 112f), 190f, 36f);
                if (handing)
                {
                    if (GUI.Button(b, "Complete", h.Button)) Complete(chosen, p);
                }
                else if (offer.Contains(chosen))
                {
                    if (GUI.Button(b, "Accept", h.Button)) Take(chosen, p);
                }
                else if (later.Contains(chosen)) h.Text(b, "Come back at level " + chosen.Level + ".", h.Small2, Dim);
                else h.Text(b, "In progress.", h.Small2, Dim);
            }
            if (Note != "") h.Text(new Rect(r.x + 16f, r.yMax - 76f, r.width - 32f, 22f), Note, h.Small2, new Color(1f, 0.6f, 0.5f));
            if (Npc.Shop != "" && GUI.Button(new Rect(r.x + 16f, r.yMax - 50f, 170f, 36f), "Trade", h.Button))
            {
                var keeper = Npc;
                Close();
                p.OpenShop(keeper);
                return;
            }
            if (GUI.Button(new Rect(r.xMax - 186f, r.yMax - 50f, 170f, 36f), "Close", h.Button))
            {
                Sfx.Play("ui_click", 0.6f);
                Close();
            }
        }

        static void Pick(string id)
        {
            sel = id;
            Note = "";
            Sfx.Play("ui_click", 0.4f);
        }

        /// <summary>Take a quest from the person spoken with. Returns "" or why not.</summary>
        public static string Take(Quests.Def q, Player p)
        {
            Note = Quests.Accept(q, p.Level);
            if (Note != "") return Note;
            Sfx.Play("ui_click", 0.7f);
            Hud.Log("Quest accepted: " + q.Title);
            // someone to speak with who is the giver is already spoken with
            if (Npc != null) Quests.OnTalk(Npc.NpcId);
            return "";
        }

        /// <summary>Give a finished quest back. Returns "" or why not.</summary>
        public static string Complete(Quests.Def q, Player p)
        {
            Note = Quests.TurnIn(q, p, out int levels);
            if (Note != "") return Note;
            Sfx.Play("coin", 0.8f);
            Hud.Log("Quest completed: " + q.Title + "  (" + RewardLine(q) + ")");
            Hud.Float(p.transform.position + Vector3.up * 2.5f, "Quest completed", Gold, true);
            return "";
        }

        static void Log(Hud h, Player p)
        {
            Rect r = LogRect(h.W);
            h.Box(r, Panel, 10f);
            h.Box(new Rect(r.x, r.y, r.width, 40f), Bar, 10f);
            h.Text(new Rect(r.x, r.y + 4f, r.width, 32f), "Quest Log", h.Head, Gold);
            var active = Quests.Active();
            float y = r.y + 54f;
            h.Text(new Rect(r.x + 14f, y, 220f, 20f), "Active  " + active.Count + "/" + Quests.MaxActive, h.Small2, Dim);
            y += 24f;
            foreach (var q in active)
            {
                bool done = Quests.IsComplete(q);
                if (Row(h, new Rect(r.x + 10f, y, 220f, 26f), done ? "?" : "..", done ? Green : Dim, q.Title, done ? Green : Paper, logSel == q.Id)) logSel = q.Id;
                y += 28f;
            }
            if (active.Count == 0)
            {
                h.Text(new Rect(r.x + 14f, y, 220f, 40f), "No quests yet. People with a\ngold ! over their heads have work.", h.Small2, Paper);
                y += 44f;
            }
            y += 10f;
            h.Text(new Rect(r.x + 14f, y, 220f, 20f), "Completed  " + Quests.DoneCount() + "/" + Quests.All.Count, h.Small2, Dim);
            y += 24f;
            foreach (var q in Quests.All)
            {
                if (Quests.StateOf(q.Id) != "done" || y > r.yMax - 80f) continue;
                if (Row(h, new Rect(r.x + 10f, y, 220f, 24f), "", Dim, q.Title, new Color(0.6f, 0.6f, 0.58f), logSel == q.Id)) logSel = q.Id;
                y += 25f;
            }
            h.Box(new Rect(r.x + 238f, r.y + 50f, 1f, r.height - 116f), new Color(1f, 1f, 1f, 0.12f));
            var chosen = Quests.Get(logSel);
            if (chosen == null || Quests.StateOf(chosen.Id) == "") chosen = active.Count > 0 ? active[0] : null;
            if (chosen != null)
            {
                logSel = chosen.Id;
                var area = new Rect(r.x + 252f, r.y + 54f, r.width - 268f, r.height - 130f);
                float end = Detail(h, chosen, area, area.y, false);
                bool running = Quests.StateOf(chosen.Id) == "active";
                h.Text(new Rect(area.x, end, area.width, 20f), running ? (Quests.IsComplete(chosen) ? "Return to " : "Given back to ") + Quests.NpcName(chosen.TurnIn) + "." : "Completed.", h.Small2,
                    running && Quests.IsComplete(chosen) ? Green : Dim);
                if (running && GUI.Button(new Rect(area.x, r.yMax - 50f, 170f, 36f), "Abandon", h.Button))
                {
                    Sfx.Play("ui_click", 0.6f);
                    Hud.Log("Quest abandoned: " + chosen.Title);
                    Quests.Abandon(chosen);
                }
            }
            if (GUI.Button(new Rect(r.xMax - 186f, r.yMax - 50f, 170f, 36f), "Close", h.Button))
            {
                Sfx.Play("ui_click", 0.6f);
                LogOpen = false;
            }
        }
    }
}
