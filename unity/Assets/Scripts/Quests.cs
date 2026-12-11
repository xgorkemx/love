using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The quests of Dunhuang Gate (pc/scripts/logic/quests.gd, baked by
    /// tools/unity/bake_quests.py): given and taken back by the city's people,
    /// with things to defeat, to collect and people to speak with, and exp,
    /// gold and items for it. Collected things are counted in the bag and
    /// handed over when the quest is given back.
    /// </summary>
    public static class Quests
    {
        public class Objective
        {
            public string Type, Target, Label;      // "kill" a monster, "collect" an item, "talk" to a person
            public int Count;
        }

        public class Def
        {
            public string Id, Title, Giver, TurnIn, Text, Done, ClassItem = "";
            public int Level = 1, Exp, Gold;
            public string[] Requires = new string[0];
            public Objective[] Objectives;
            public readonly List<KeyValuePair<string, int>> Items = new List<KeyValuePair<string, int>>();
        }

        public class Progress
        {
            public bool Done;
            public int[] Counts;
        }

        public const int MaxActive = 10;
        public static readonly List<Def> All = new List<Def>();
        public static readonly Dictionary<string, Progress> State = new Dictionary<string, Progress>();
        public static readonly Dictionary<string, string> NpcNames = new Dictionary<string, string>();
        public static int Version;                  // rises with every change
        static readonly Dictionary<string, Def> byId = new Dictionary<string, Def>();

        public static void Load()
        {
            All.Clear();
            byId.Clear();
            NpcNames.Clear();
            State.Clear();
            string path = Path.Combine(Application.streamingAssetsPath, "world", "quests.json");
            if (!File.Exists(path)) return;
            object d = MiniJson.Parse(File.ReadAllText(path));
            foreach (var kv in J.D(J.Get(d, "npc_names"))) NpcNames[kv.Key] = J.S(kv.Value);
            foreach (object q in J.L(J.Get(d, "quests")))
            {
                var def = new Def
                {
                    Id = J.S(q, "id"), Title = J.S(q, "title"), Giver = J.S(q, "giver"), Text = J.S(q, "text"), Done = J.S(q, "done"),
                    Level = J.I(q, "level", 1),
                };
                def.TurnIn = J.S(q, "turn_in", def.Giver);
                var req = J.L(J.Get(q, "requires"));
                def.Requires = new string[req.Count];
                for (int i = 0; i < req.Count; i++) def.Requires[i] = J.S(req[i]);
                var objs = J.L(J.Get(q, "objectives"));
                def.Objectives = new Objective[objs.Count];
                for (int i = 0; i < objs.Count; i++)
                {
                    string type = J.S(objs[i], "type");
                    def.Objectives[i] = new Objective
                    {
                        Type = type, Count = Mathf.Max(1, J.I(objs[i], "count", 1)), Label = J.S(objs[i], "label"),
                        Target = J.S(objs[i], type == "kill" ? "monster" : type == "collect" ? "item" : "npc"),
                    };
                }
                object r = J.Get(q, "reward");
                def.Exp = J.I(r, "exp");
                def.Gold = J.I(r, "gold");
                def.ClassItem = J.S(r, "classItem");
                foreach (object e in J.L(J.Get(r, "items")))
                {
                    var pair = J.L(e);
                    if (pair.Count == 2) def.Items.Add(new KeyValuePair<string, int>(J.S(pair[0]), J.I(pair[1])));
                }
                All.Add(def);
                byId[def.Id] = def;
            }
        }

        public static Def Get(string id) => id != null && byId.TryGetValue(id, out var d) ? d : null;
        public static void Reset()
        {
            State.Clear();
            Version++;
        }

        /// <summary>"" not taken, "active" or "done".</summary>
        public static string StateOf(string id) => State.TryGetValue(id, out var s) ? (s.Done ? "done" : "active") : "";

        public static List<Def> Active()
        {
            var a = new List<Def>();
            foreach (var d in All) if (StateOf(d.Id) == "active") a.Add(d);
            return a;
        }

        public static int DoneCount()
        {
            int n = 0;
            foreach (var kv in State) if (kv.Value.Done) n++;
            return n;
        }

        public static string NpcName(string role) => NpcNames.TryGetValue(role, out string n) ? n : "the quest giver";

        /// <summary>Why the quest cannot be taken ("" when it can).</summary>
        public static string CanAccept(Def q, int level)
        {
            if (q == null) return "Unknown quest.";
            string st = StateOf(q.Id);
            if (st != "") return st == "active" ? "Already taken." : "Already done.";
            if (level < q.Level) return "Requires level " + q.Level + ".";
            foreach (string r in q.Requires)
                if (StateOf(r) != "done") return "Finish \"" + (Get(r) != null ? Get(r).Title : r) + "\" first.";
            if (Active().Count >= MaxActive) return "Your quest log is full (" + MaxActive + ").";
            return "";
        }

        public static string Accept(Def q, int level)
        {
            string why = CanAccept(q, level);
            if (why != "") return why;
            State[q.Id] = new Progress { Counts = new int[q.Objectives.Length] };
            Version++;
            return "";
        }

        public static void Abandon(Def q)
        {
            if (q == null || StateOf(q.Id) != "active") return;
            State.Remove(q.Id);
            Version++;
        }

        /// <summary>How far objective `i` is (things to collect are counted in the bag).</summary>
        public static int ProgressOf(Def q, int i)
        {
            var o = q.Objectives[i];
            int n = 0;
            if (o.Type == "collect") n = Items.Count(o.Target);
            else if (State.TryGetValue(q.Id, out var s) && s.Counts != null && i < s.Counts.Length) n = s.Counts[i];
            return Mathf.Min(n, o.Count);
        }

        public static bool IsComplete(Def q)
        {
            if (q == null || StateOf(q.Id) != "active") return false;
            for (int i = 0; i < q.Objectives.Length; i++)
                if (ProgressOf(q, i) < q.Objectives[i].Count) return false;
            return true;
        }

        /// <summary>A monster fell to the player: counts for every active quest that asks for it. Returns the quests that moved on.</summary>
        public static List<Def> OnKill(string monster)
        {
            var moved = new List<Def>();
            foreach (var q in Active())
                for (int i = 0; i < q.Objectives.Length; i++)
                {
                    var o = q.Objectives[i];
                    if (o.Type != "kill" || o.Target != monster) continue;
                    var s = State[q.Id];
                    if (s.Counts[i] >= o.Count) continue;
                    s.Counts[i]++;
                    if (!moved.Contains(q)) moved.Add(q);
                }
            if (moved.Count > 0) Version++;
            return moved;
        }

        /// <summary>Speaking with a person meets the objectives that ask for it.</summary>
        public static List<Def> OnTalk(string npc)
        {
            var moved = new List<Def>();
            if (npc == "") return moved;
            foreach (var q in Active())
                for (int i = 0; i < q.Objectives.Length; i++)
                {
                    var o = q.Objectives[i];
                    if (o.Type != "talk" || o.Target != npc) continue;
                    var s = State[q.Id];
                    if (s.Counts[i] >= o.Count) continue;
                    s.Counts[i] = o.Count;
                    if (!moved.Contains(q)) moved.Add(q);
                }
            if (moved.Count > 0) Version++;
            return moved;
        }

        /// <summary>The items a quest gives this character: the class's own piece, then the rest.</summary>
        public static List<KeyValuePair<string, int>> RewardItems(Def q)
        {
            var a = new List<KeyValuePair<string, int>>();
            if (q.ClassItem != "" && Items.Has(Items.Arch + "_" + q.ClassItem)) a.Add(new KeyValuePair<string, int>(Items.Arch + "_" + q.ClassItem, 1));
            foreach (var e in q.Items) if (Items.Has(e.Key)) a.Add(e);
            return a;
        }

        /// <summary>
        /// Give the quest back: the collected things are taken, the reward is
        /// given. Returns "" or why it could not be done (nothing changes then).
        /// </summary>
        public static string TurnIn(Def q, Player p, out int levels)
        {
            levels = 0;
            if (!IsComplete(q)) return "The quest is not finished yet.";
            var items = RewardItems(q);
            // room for the reward, once the collected things have left the bag
            int need = 0, freed = 0;
            foreach (var e in items)
                if (Items.Count(e.Key) == 0 || Items.MaxStack(e.Key) == 1) need++;
            foreach (var o in q.Objectives)
                if (o.Type == "collect" && Items.Count(o.Target) <= o.Count) freed++;
            if (Items.FreeSlots() + freed < need) return "Make room in your bag for the reward (" + need + " slots).";
            foreach (var o in q.Objectives)
                if (o.Type == "collect") Take(o.Target, o.Count);
            p.Gold += q.Gold;
            foreach (var e in items) Items.Add(e.Key, e.Value);
            int before = p.Level;
            if (q.Exp > 0) p.GrantExp(q.Exp);
            levels = p.Level - before;
            State[q.Id] = new Progress { Done = true };
            Items.Version++;
            Version++;
            return "";
        }

        static void Take(string key, int n)
        {
            for (int i = 0; i < Items.Bag.Length && n > 0; i++)
            {
                var e = Items.Bag[i];
                if (e == null || e.Key != key) continue;
                int t = Mathf.Min(n, e.N);
                e.N -= t;
                n -= t;
                if (e.N <= 0) Items.Bag[i] = null;
            }
        }

        /// <summary>
        /// What a person has for the player: quests to give now (`offer`), to
        /// take back (`turnIn`), still running with them (`active`) and ones
        /// they will give at a higher level (`later`).
        /// </summary>
        public static void ForNpc(string npc, int level, List<Def> offer, List<Def> turnIn, List<Def> active, List<Def> later)
        {
            foreach (var q in All)
            {
                string st = StateOf(q.Id);
                if (st == "active" && q.TurnIn == npc)
                {
                    if (IsComplete(q)) turnIn.Add(q); else active.Add(q);
                }
                else if (st == "" && q.Giver == npc)
                {
                    string why = CanAccept(q, level);
                    if (why == "") offer.Add(q);
                    else if (why.StartsWith("Requires level"))
                    {
                        bool ok = true;
                        foreach (string r in q.Requires) ok &= StateOf(r) == "done";
                        if (ok) later.Add(q);
                    }
                }
            }
        }

        static readonly Dictionary<string, string> markers = new Dictionary<string, string>();
        static int markersAt = -1, markersItems = -1, markersLevel = -1;

        /// <summary>The mark over a person's head: "?" a quest to give back, "!" a quest to take, "" nothing.</summary>
        public static string Marker(string npc, int level)
        {
            if (npc == "" || All.Count == 0) return "";
            if (markersAt != Version || markersItems != Items.Version || markersLevel != level)
            {
                markers.Clear();
                markersAt = Version;
                markersItems = Items.Version;
                markersLevel = level;
            }
            if (markers.TryGetValue(npc, out string m)) return m;
            List<Def> offer = new List<Def>(), turnIn = new List<Def>(), active = new List<Def>(), later = new List<Def>();
            ForNpc(npc, level, offer, turnIn, active, later);
            return markers[npc] = turnIn.Count > 0 ? "?" : offer.Count > 0 ? "!" : "";
        }

        /// <summary>True when the person has anything to say about a quest now.</summary>
        public static bool HasBusiness(string npc, int level)
        {
            if (npc == "" || All.Count == 0) return false;
            List<Def> offer = new List<Def>(), turnIn = new List<Def>(), active = new List<Def>(), later = new List<Def>();
            ForNpc(npc, level, offer, turnIn, active, later);
            if (offer.Count + turnIn.Count + active.Count > 0) return true;
            foreach (var q in Active())
                foreach (var o in q.Objectives)
                    if (o.Type == "talk" && o.Target == npc) return true;
            return false;
        }

        // ------------------------------------------------------------ save

        public static string ToJson()
        {
            var sb = new System.Text.StringBuilder("{");
            bool first = true;
            foreach (var q in All)
            {
                if (!State.TryGetValue(q.Id, out var s)) continue;
                sb.Append(first ? "" : ",").Append('"').Append(q.Id).Append("\":");
                first = false;
                if (s.Done) sb.Append("\"done\"");
                else
                {
                    sb.Append('[');
                    for (int i = 0; i < s.Counts.Length; i++) sb.Append(i > 0 ? "," : "").Append(s.Counts[i]);
                    sb.Append(']');
                }
            }
            return sb.Append('}').ToString();
        }

        public static void FromSave(object o)
        {
            State.Clear();
            foreach (var kv in J.D(o))
            {
                var q = Get(kv.Key);
                if (q == null) continue;
                if (kv.Value is string) State[q.Id] = new Progress { Done = true };
                else
                {
                    var list = J.L(kv.Value);
                    var s = new Progress { Counts = new int[q.Objectives.Length] };
                    for (int i = 0; i < s.Counts.Length && i < list.Count; i++) s.Counts[i] = Mathf.Clamp(J.I(list[i]), 0, q.Objectives[i].Count);
                    State[q.Id] = s;
                }
            }
            Version++;
        }
    }
}
