using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// A walk through the build for checking it without a person at the
    /// keyboard: started with "-jadeshot &lt;folder&gt;", it visits the city, a
    /// monster and the teleport, saves a picture of each and a report, and
    /// quits. Does nothing in a normal start.
    /// </summary>
    public class SelfTest : MonoBehaviour
    {
        string dir = "";
        readonly List<string> report = new List<string>();
        int errors;

        /// <summary>True when the build was started for a test walk (nothing is saved then).</summary>
        public static bool Asked => Array.IndexOf(Environment.GetCommandLineArgs(), "-jadeshot") >= 0;

        public static void StartIfAsked(GameObject host)
        {
            string[] args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, "-jadeshot");
            if (i < 0 || i + 1 >= args.Length) return;
            var t = host.AddComponent<SelfTest>();
            t.dir = args[i + 1];
        }

        void OnEnable() => Application.logMessageReceived += OnLog;
        void OnDisable() => Application.logMessageReceived -= OnLog;

        void OnLog(string message, string stack, LogType type)
        {
            if (type != LogType.Error && type != LogType.Exception && type != LogType.Assert) return;
            errors++;
            if (errors <= 40) report.Add("ERROR " + message.Replace('\n', ' '));
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(dir);
            var p = Player.Me;
            Note("screen " + Screen.width + "x" + Screen.height + " device " + SystemInfo.graphicsDeviceName);
            Note("people " + Person.All.Count + " monsters " + Monster.All.Count + " renderers " + FindObjectsByType<Renderer>(FindObjectsSortMode.None).Length);
            Note("player animation: " + p.AnimInfo);
            Note("start " + p.transform.position + " ground " + G.HeightAt(p.transform.position.x, p.transform.position.z));
            yield return Shot("01_start", 40);
            string[] cmd = Environment.GetCommandLineArgs();
            int netArg = Array.IndexOf(cmd, "-jadenet");
            string netWhere = netArg >= 0 && netArg + 1 < cmd.Length ? cmd[netArg + 1] : "";
            // -jadeall: every walk, and the online one too when a server is named
            int presetsArg = Array.IndexOf(cmd, "-jadepresets");
            string presetsWhere = presetsArg >= 0 && presetsArg + 1 < cmd.Length ? cmd[presetsArg + 1] : "";
            if (presetsWhere != "")
            {
                // -jadepresets host:port: the preset characters on the design screen alone
                yield return PresetsWalk(p, presetsWhere);
                Note("errors " + errors + "  fps " + (1f / Mathf.Max(Time.smoothDeltaTime, 0.0001f)).ToString("0.0"));
                File.WriteAllLines(Path.Combine(dir, "report.txt"), report.ToArray());
                Application.Quit(errors > 0 ? 1 : 0);
                yield break;
            }
            if (Array.IndexOf(cmd, "-jadeall") < 0 && (Array.IndexOf(cmd, "-jadeskills") >= 0 || Array.IndexOf(cmd, "-jadearms") >= 0 || Array.IndexOf(cmd, "-jadelook") >= 0 || Array.IndexOf(cmd, "-jadequest") >= 0 || Array.IndexOf(cmd, "-jadepets") >= 0 || Array.IndexOf(cmd, "-jademall") >= 0 || Array.IndexOf(cmd, "-jadestatus") >= 0 || Array.IndexOf(cmd, "-jadebag") >= 0 || Array.IndexOf(cmd, "-jadeicons") >= 0 || Array.IndexOf(cmd, "-jadecity") >= 0 || Array.IndexOf(cmd, "-jadedh") >= 0 || Array.IndexOf(cmd, "-jadebridge") >= 0 || Array.IndexOf(cmd, "-jadeoptions") >= 0 || Array.IndexOf(cmd, "-jadescene") >= 0 || Array.IndexOf(cmd, "-jaderealm") >= 0 || netWhere != ""))
            {
                // only some of the walks (a short run, for working on them)
                if (Array.IndexOf(cmd, "-jadeskills") >= 0)
                {
                    yield return SkillsWalk(p);
                    yield return Part17Walk(p);
                }
                if (Array.IndexOf(cmd, "-jadeskills") >= 0 || Array.IndexOf(cmd, "-jadearms") >= 0) yield return ArmsWalk(p);
                if (Array.IndexOf(cmd, "-jadequest") >= 0) yield return QuestWalk(p);
                if (Array.IndexOf(cmd, "-jaderealm") >= 0) yield return RealmWalk(p);
                if (Array.IndexOf(cmd, "-jadelook") >= 0) yield return LookWalk(p);
                if (Array.IndexOf(cmd, "-jadepets") >= 0) yield return PetsWalk(p);
                if (Array.IndexOf(cmd, "-jademall") >= 0) yield return MallWalk(p);
                if (Array.IndexOf(cmd, "-jadestatus") >= 0) yield return StatusWalk(p);
                if (Array.IndexOf(cmd, "-jadebag") >= 0) yield return BagWalk(p);
                if (Array.IndexOf(cmd, "-jadeicons") >= 0) yield return IconsWalk(p);
                if (Array.IndexOf(cmd, "-jadecity") >= 0) yield return CityWalk(p);
                // -jadedh: Dunhuang's views alone (a short run, for the city's pictures)
                if (Array.IndexOf(cmd, "-jadedh") >= 0 && Array.IndexOf(cmd, "-jadecity") < 0) yield return DunhuangViews(p);
                if (Array.IndexOf(cmd, "-jadebridge") >= 0) yield return BridgeWalk(p);
                if (Array.IndexOf(cmd, "-jadeoptions") >= 0) yield return OptionsWalk(p);
                if (Array.IndexOf(cmd, "-jadescene") >= 0) yield return SceneWalk(p);
                if (netWhere != "") yield return NetWalk(p, netWhere);
                Note("errors " + errors + "  fps " + (1f / Mathf.Max(Time.smoothDeltaTime, 0.0001f)).ToString("0.0"));
                File.WriteAllLines(Path.Combine(dir, "report.txt"), report.ToArray());
                Application.Quit(errors > 0 ? 1 : 0);
                yield break;
            }

            CameraRig.I.SetView(200f, 38f, 30f);
            yield return Shot("02_city_wide", 10);

            // people near the start, seen from close
            Person near = null;
            foreach (var n in Person.All)
                if (near == null || (n.transform.position - p.transform.position).sqrMagnitude < (near.transform.position - p.transform.position).sqrMagnitude) near = n;
            if (near != null)
            {
                p.Place(near.transform.position + near.transform.forward * 3f, Quaternion.LookRotation(-near.transform.forward));
                CameraRig.I.SetView(near.transform.eulerAngles.y + 180f, 12f, 6f);
                Note("person " + near.name + " at " + near.transform.position);
                yield return Shot("03_person", 20);
            }

            // walk: twelve metres along +z, measured
            p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
            Vector3 from = p.transform.position;
            float t0 = Time.time;
            p.WalkTo(from + new Vector3(0f, 0f, 12f));
            while (Time.time - t0 < 4f) yield return null;
            Note("walked " + (p.transform.position - from).magnitude.ToString("0.00") + " m in 4 s, feet " +
                 (p.transform.position.y - G.HeightAt(p.transform.position.x, p.transform.position.z)).ToString("0.00") + " above ground");
            CameraRig.I.SetView(20f, 25f, 12f);
            yield return Shot("04_walk", 5);

            // a monster: stand beside it, fight it
            Monster m = null;
            foreach (var x in Monster.All)
                if (x.Key == "boar" && x.Level <= 2) { m = x; break; }
            if (m != null)
            {
                p.Place(G.OnGround(m.Home + new Vector3(4f, 0f, 0f)), Quaternion.LookRotation(Vector3.left));
                CameraRig.I.SetView(-60f, 20f, 9f);
                yield return Shot("05_monster", 30);
                int hp0 = m.Hp, exp0 = p.Exp, lvl0 = p.Level;
                p.Target = m;
                float t1 = Time.time;
                while (m.Alive && Time.time - t1 < 25f) yield return null;
                Note("fight " + m.Title + " hp " + hp0 + " -> " + m.Hp + " alive " + m.Alive + " in " + (Time.time - t1).ToString("0.0") + " s; player hp " + p.Hp +
                     " exp " + exp0 + " -> " + p.Exp + " level " + lvl0 + " -> " + p.Level + " gold " + p.Gold);
                yield return Shot("06_after_fight", 5);
            }

            yield return Things(p);

            // a humanoid monster of the plains, for its look
            foreach (var x in Monster.All)
            {
                if (x.Key != "marauder") continue;
                p.Place(G.OnGround(x.Home + new Vector3(0f, 0f, 5f)), Quaternion.LookRotation(Vector3.back));
                CameraRig.I.SetView(180f, 14f, 8f);
                yield return Shot("07_marauder", 8);
                // it outmatches a new character: fall, then wake at the gate, on the feet again
                float t2 = Time.time;
                while (p.Alive && Time.time - t2 < 20f) yield return null;
                bool fell = !p.Alive;
                while (!p.Alive) yield return null;
                yield return Shot("07b_after_waking", 12);
                Note("marauder: fell " + fell + ", awake " + p.Alive + " hp " + p.Hp + " at " + p.transform.position + ", " + p.AnimInfo);
                break;
            }

            // the teleport, there and back is one journey here
            Person tp = null;
            foreach (var n in Person.All)
                if (n.TeleportCity == "dunhuang") tp = n;
            if (tp != null)
            {
                p.Place(tp.transform.position + tp.transform.forward * 2.5f, Quaternion.LookRotation(-tp.transform.forward));
                CameraRig.I.SetView(tp.transform.eulerAngles.y + 180f, 18f, 9f);
                yield return Shot("08_teleporter", 20);
                Hud.I.OpenTeleport("dunhuang");
                yield return Shot("09_teleport_window", 5);
                int gold = p.Gold;
                Note("travel problem: '" + p.TravelProblem("dunhuang", "constantinople") + "'");
                p.Travel("dunhuang", "constantinople");
                float t2 = Time.time;
                yield return null;
                while (p.Travelling && Time.time - t2 < 20f) yield return null;
                Note("teleport: at " + p.transform.position + " gold " + gold + " -> " + p.Gold + " travelling " + p.Travelling);
                yield return Shot("10_constantinople", 20);
                CameraRig.I.SetView(120f, 40f, 34f);
                yield return Shot("11_constantinople_wide", 10);
                // pictures without the interface, for the teleport window's art
                Hud.I.Hidden = true;
                CameraRig.I.SetView(120f, 24f, 46f);
                yield return Shot("art_constantinople", 6);
                p.Place(G.OnGround(G.P(0f, 0f, 24f)), Quaternion.identity);
                CameraRig.I.SetView(200f, 22f, 44f);
                yield return Shot("art_dunhuang", 30);
                Hud.I.Hidden = false;
            }

            // the whole map
            Hud.I.MapOpen = true;
            yield return Shot("12_map", 4);
            Hud.I.MapOpen = false;

            // what the Godot client builds in code (tents, footbridges): stand at the largest piece
            var built = GameObject.Find("Built");
            if (built != null)
            {
                MeshFilter big = null;
                foreach (var mf in built.GetComponentsInChildren<MeshFilter>())
                    if (big == null || mf.sharedMesh.vertexCount > big.sharedMesh.vertexCount) big = mf;
                Note("built meshes " + built.transform.childCount + (big != null ? ", largest " + big.sharedMesh.vertexCount + " vertices" : ""));
                if (big != null)
                {
                    Vector3 v0 = big.sharedMesh.vertices[0];
                    p.Place(G.OnGround(v0 + new Vector3(4f, 0f, 6f)), Quaternion.LookRotation(new Vector3(-4f, 0f, -6f)));
                    CameraRig.I.SetView(Quaternion.LookRotation(new Vector3(-4f, 0f, -6f)).eulerAngles.y, 22f, 14f);
                    yield return Shot("13_built", 12);
                }
            }
            yield return SkillsWalk(p);
            yield return Part17Walk(p);
            yield return AlchemyWalk(p);
            yield return LookWalk(p);
            yield return QuestWalk(p);
            yield return RealmWalk(p);
            yield return PetsWalk(p);
            yield return ArmsWalk(p);
            if (netWhere != "") yield return NetWalk(p, netWhere);
            if (Sfx.I != null) Note("sound: " + Sfx.I.Info);
            Note("errors " + errors + "  fps " + (1f / Mathf.Max(Time.smoothDeltaTime, 0.0001f)).ToString("0.0"));
            File.WriteAllLines(Path.Combine(dir, "report.txt"), report.ToArray());
            Application.Quit(errors > 0 ? 1 : 0);
        }

        /// <summary>Loot, the bag, wearing, potions, a merchant and the saved file.</summary>
        IEnumerator Things(Player p)
        {
            Note("items " + J.D(J.Get(Items.Data, "items")).Count + ", bag " + Items.Bag.Length + " slots, worn " + string.Join(",", new List<string>(Items.Worn.Values).ToArray()) +
                 "; attack " + p.Stat("atk") + " defence " + p.Stat("def") + " life " + p.Stat("maxHP"));
            Note("drops lying after the fight: " + Drop.All.Count);

            // the rolls themselves: a thousand boars
            object boar = J.Get(G.Monsters, "boar");
            var got = new Dictionary<string, int>();
            int gear = 0;
            for (int i = 0; i < 1000; i++)
                foreach (string k in Loot.Roll(boar))
                {
                    got[k] = (got.TryGetValue(k, out int n) ? n : 0) + 1;
                    if (Items.Kind(k) == "equip") gear++;
                }
            Note("1000 boars: " + (got.TryGetValue("boarHide", out int hides) ? hides : 0) + " hides (chance 0.5), " +
                 (got.TryGetValue("tusk", out int tusks) ? tusks : 0) + " tusks (0.25), " + gear + " pieces of gear, " + got.Count + " different things");

            // something on the ground: walk over it
            Vector3 at = p.transform.position + new Vector3(0f, 0f, 5f);
            Drop.Spawn("boarHide", 3, at);
            Drop.Spawn("drop_eastern_weapon_3", 1, at + new Vector3(1.2f, 0f, 0.4f));
            Drop.Spawn("hpPotion", 2, at + new Vector3(-1.2f, 0f, 0.4f));
            p.Target = null;
            CameraRig.I.SetView(0f, 28f, 8f);
            yield return Shot("14_drops", 12);
            int lying = Drop.All.Count;
            foreach (var d in new List<Drop>(Drop.All))
            {
                p.WalkTo(d.transform.position);
                float t0 = Time.time;
                while (d != null && Time.time - t0 < 6f) yield return null;
            }
            Note("picked up: " + lying + " lying -> " + Drop.All.Count + "; hides " + Items.Count("boarHide") + ", draughts " + Items.Count("hpPotion") +
                 ", jian " + Items.Count("drop_eastern_weapon_3"));

            // wear the jian that was found (level 3 is asked for)
            int slot = Items.FirstOf("drop_eastern_weapon_3");
            int atk0 = p.Stat("atk"), lvl = p.Level;
            p.UseBagSlot(slot);
            Note("wearing at level " + lvl + ": weapon " + Items.Worn["weapon"] + ", attack " + atk0 + " -> " + p.Stat("atk"));
            p.Level = Mathf.Max(p.Level, 3);
            p.UseBagSlot(Items.FirstOf("drop_eastern_weapon_3"));
            Note("wearing at level " + p.Level + ": weapon " + Items.Worn["weapon"] + ", attack " + atk0 + " -> " + p.Stat("atk") + ", old one in the bag: " + Items.Count("eastern_weapon_1"));

            // a draught
            p.Hp = 10;
            p.UsePotion("hpPotion");
            Note("draught: life 10 -> " + p.Hp + " of " + p.Stat("maxHP") + ", left " + Items.Count("hpPotion") + ", wait " + p.PotionWait.ToString("0.0"));

            // merchants
            foreach (string shop in new[] { "apothecary", "armorer" })
            {
                Person keeper = null;
                foreach (var n in Person.All)
                    if (n.Shop == shop && keeper == null) keeper = n;
                if (keeper == null)
                {
                    Note("no " + shop + " found");
                    continue;
                }
                p.Place(G.OnGround(keeper.transform.position + keeper.transform.forward * 2.6f), Quaternion.LookRotation(-keeper.transform.forward));
                CameraRig.I.SetView(keeper.transform.eulerAngles.y + 180f, 16f, 7f);
                BagUi.OpenShop(keeper);
                var tabs = Economy.Tabs(shop);
                string item = tabs[0].Items[0].Key;
                int price = tabs[0].Items[0].Value, gold = p.Gold, had = Items.Count(item);
                int many = Items.MaxStack(item) > 1 ? 10 : 1;
                bool ok = Economy.Buy(p, shop, item, many, out string msg);
                Note(shop + " (" + keeper.name + "): " + msg + " ok " + ok + "; gold " + gold + " -> " + p.Gold + " (price " + price + " x" + many + "), in bag " + had + " -> " + Items.Count(item));
                if (shop == "armorer")
                {
                    int def0 = p.Stat("def"), hp0 = p.Stat("maxHP");
                    p.UseBagSlot(Items.FirstOf(item));
                    Note("  worn " + item + ": defence " + def0 + " -> " + p.Stat("def") + ", life " + hp0 + " -> " + p.Stat("maxHP"));
                    int g1 = p.Gold, i1 = Items.FirstOf("eastern_weapon_1");
                    bool sold = Economy.Sell(p, i1, out string m1);
                    Note("  " + m1 + " ok " + sold + "; gold " + g1 + " -> " + p.Gold);
                    bool back = Economy.BuyBack(p, 0, out string m2);
                    Note("  " + m2 + " ok " + back + "; gold -> " + p.Gold + ", in bag " + Items.Count("eastern_weapon_1"));
                    bool poor = Economy.Buy(p, shop, tabs[0].Items[tabs[0].Items.Count - 1].Key, 1, out string m3);
                    int all = p.Gold;
                    p.Gold = 5;
                    bool broke = Economy.Buy(p, shop, item, 1, out string m4);
                    p.Gold = all;
                    Note("  with 5 gold: " + m4 + " ok " + broke + " (last item bought with full purse: " + poor + ")");
                    Items.Sort();
                }
                yield return Shot(shop == "armorer" ? "16_armorer" : "15_apothecary", 12);
                BagUi.CloseShop();
            }
            BagUi.BagOpen = false;

            // the saved file: write, spoil, read back
            string json = Save.ToJson(p);
            int goldNow = p.Gold;
            p.Gold = 1;
            Items.Bag[0] = null;
            Items.Worn.Clear();
            Save.Apply(p, json);
            Note("save: " + json.Length + " characters, the same after reading back: " + (Save.ToJson(p) == json) + ", gold " + goldNow + " = " + p.Gold);
        }

        Monster skillHeart;      // where the skills are tried (found once)

        /// <summary>A living monster near the place the skills are tried, its life made whole (and its neighbours').</summary>
        Monster Foe()
        {
            Monster t = null;
            if (skillHeart == null) return null;
            foreach (var x in Monster.All)
            {
                if (!x.Alive || x.Boss || (x.Home - skillHeart.Home).magnitude > 16f) continue;
                x.Hp = x.MaxHp;
                if (t == null || (x.transform.position - skillHeart.Home).sqrMagnitude < (t.transform.position - skillHeart.Home).sqrMagnitude) t = x;
            }
            return t;
        }

        static string SkillState()
        {
            var m = new List<string>();
            foreach (var x in Skills.Masteries) if (Skills.MasteryLevel(x.Id) > 0) m.Add(x.Id + " " + Skills.MasteryLevel(x.Id));
            var r = new List<string>();
            foreach (var d in Skills.All) if (Skills.RankOf(d.Id) > 0) r.Add(d.Id + " " + Skills.RankOf(d.Id));
            return "[" + string.Join(", ", m.ToArray()) + "] [" + string.Join(", ", r.ToArray()) + "] sp " + Skills.Sp + " build '" + Skills.Build + "' str " + CharStats.Str + " int " + CharStats.Int +
                   " bar " + string.Join(",", Skills.Bar);
        }

        /// <summary>
        /// The masteries and skills: the book itself (every tree whole), the
        /// rules of points and levels, every skill cast on living monsters, the
        /// refusals, the file (and files from before the masteries).
        /// </summary>
        IEnumerator SkillsWalk(Player p)
        {
            Note("SKILLS");
            Hud.I.CloseTeleport();
            MMORPGWindowManager.CloseAll();
            Skills.Fresh(1);
            CharStats.Str = CharStats.Int = 0;
            StatAllocationController.Clear();
            p.ClearBuffs();
            p.Level = 1;

            // ---- the book
            int act = 0, buff = 0, pass = 0;
            foreach (var d in Skills.All)
                if (d.Kind == "passive") pass++;
                else if (d.Kind == "buff") buff++;
                else act++;
            var per = new List<string>();
            string broken = "";
            foreach (var m in Skills.Masteries)
            {
                var list = Skills.Of(m.Id);
                per.Add(m.Tab + " " + list.Count);
                var cells = new HashSet<int>();
                foreach (var d in list)
                {
                    if (!cells.Add(d.Row * 100 + d.Col)) broken += " " + d.Id + " shares a cell;";
                    if (d.Run == null) broken += " " + d.Id + " has no move;";
                    if (Icons.Skill(d.Id) == null) broken += " " + d.Id + " has no icon;";
                    foreach (string pre in d.Pre)
                    {
                        var q = Skills.Get(pre);
                        if (q == null || q.Path != d.Path) broken += " " + d.Id + " needs " + pre + " which is not in its tree;";
                        else if (q.Row >= d.Row || q.Req > d.Req) broken += " " + d.Id + " stands above what it needs (" + pre + ");";
                    }
                    if (Skills.Lines(d, 1).Count == 0) broken += " " + d.Id + " has no words;";
                }
            }
            Note("book: " + Skills.All.Count + " skills (" + act + " active, " + buff + " strengthenings, " + pass + " passive) in " + Skills.Masteries.Count + " masteries: " +
                 string.Join(", ", per.ToArray()) + "; " + Skills.Builds.Count + " builds");
            Check(Skills.Masteries.Count == 14 && Skills.Builds.Count == 5 && Skills.All.Count >= 140, "the book is short: " + Skills.Masteries.Count + " masteries, " + Skills.Builds.Count + " builds, " + Skills.All.Count + " skills");
            Check(broken == "", "trees:" + broken);
            int allM = 0, allS = 0;
            for (int i = 0; i < Skills.MasteryCap; i++) allM += Skills.MasteryCost(i);
            foreach (var d in Skills.All)
                for (int r = 1; r <= Skills.TopRank(d); r++) allS += Skills.SpCost(d, r);
            Note("points: " + Skills.StartSp + " to begin, 30+15xlevel at each level, 1+ for a kill; from levels alone at 1/5/10/18/24: " + Skills.SpFromLevels(1) + "/" + Skills.SpFromLevels(5) + "/" +
                 Skills.SpFromLevels(10) + "/" + Skills.SpFromLevels(18) + "/" + Skills.SpFromLevels(24) + ", at 60: " + Skills.SpFromLevels(60) + "; one mastery to " + Skills.MasteryCap + " costs " + allM + ", every skill to its top " + allS);
            // past the old summit: a mastery goes to 60, a skill to 20 (the burning hand to 10), and every mastery has an art at 30 and a master's passive at 40
            int high = 0, tops = 0;
            foreach (var m in Skills.Masteries)
            {
                var art = Skills.Get(m.Id + "_high");
                var mas = Skills.Get(m.Id + "_master");
                if (art != null && mas != null && art.Req == 30 && mas.Req == 40 && art.Pre.Length == 1 && mas.Pre.Length == 1 && Skills.TopRank(art) == 17 && Skills.TopRank(mas) == 13) high++;
            }
            foreach (var d in Skills.All)
                if (Skills.ReqMastery(d, Skills.TopRank(d)) <= Skills.MasteryCap && (d.Grasp ? Skills.TopRank(d) == 10 : d.Req > 21 || Skills.TopRank(d) == Skills.MaxRank)) tops++;
            Note("summit: mastery to " + Skills.MasteryCap + ", skills to " + Skills.MaxRank + "; " + high + " of " + Skills.Masteries.Count + " masteries have their two high arts; " + tops + " of " + Skills.All.Count + " skills top out as they should");
            Check(Skills.MasteryCap == 60 && high == Skills.Masteries.Count && tops == Skills.All.Count, "the summit is wrong: " + high + " high pairs, " + tops + " tops of " + Skills.All.Count);

            // ---- the rules, on a new character
            var twin = Skills.Get("twin");
            var weapon = Skills.MasteryOf("weapon");
            string locked = Skills.CanLearn(twin, 1);
            bool raised = Skills.Raise(weapon, p);
            string past = Skills.CanRaise(weapon, 1);
            bool learned = Skills.Learn(twin, p);
            Note("level 1: Twin Cut before its mastery '" + locked + "'; Blade Arts raised " + raised + ", again '" + past + "'; Twin Cut learned " + learned + ", bar[0] " + Skills.Bar[0] + ", points left " + Skills.Sp);
            Check(locked != "" && raised && past != "" && learned && Skills.Bar[0] == "twin" && Skills.Sp == Skills.StartSp - Skills.MasteryCost(0) - Skills.SpCost(twin, 1),
                  "the rules at level 1 (points " + Skills.Sp + ")");
            p.Level = 2;
            Skills.Sp = 5000;
            foreach (string id in new[] { "weapon", "fire", "fire", "cold", "cold" }) Skills.Raise(Skills.MasteryOf(id), p);
            string full = Skills.CanRaise(Skills.MasteryOf("lightning"), 2);
            Note("level 2: masteries " + Skills.MasteryTotal + " of " + 2 * Skills.MasteryTotalPerLevel + "; one more '" + full + "'");
            Check(Skills.MasteryTotal == 6 && full != "", "all masteries together passed three times the level");
            var bolt = Skills.Get("fire_bolt");
            var cap = Skills.Get("fire_cap");
            var wave = Skills.Get("fire_wave");
            Skills.Sp = 3;
            string poor = Skills.CanLearn(bolt, 2);
            Skills.Sp = 5000;
            string early = Skills.CanLearn(cap, 2), chain = Skills.CanLearn(wave, 2);
            float fire0 = CharStats.Of(p).Elem("fire");
            var ember = Skills.Get("fire_pass");
            bool gotPassive = Skills.Learn(ember, p);
            float fire1 = CharStats.Of(p).Elem("fire");
            Note("  with 3 points: '" + poor + "'; the master skill: '" + early + "'; the wave: '" + chain + "'; passive " + ember.Name + " learned " + gotPassive + ": fire damage +" +
                 fire0.ToString("0.##") + "% -> +" + fire1.ToString("0.##") + "%, on the bar: " + (Array.IndexOf(Skills.Bar, ember.Id) >= 0));
            Check(poor.Contains("skill points") && early != "" && chain != "" && gotPassive && Mathf.Abs(fire1 - fire0 - ember.Mods[0].At(1)) < 0.001f && Array.IndexOf(Skills.Bar, ember.Id) < 0,
                  "refusals or the passive at level 2");

            // mana: what a bar of it buys at different levels
            Skills.Fresh(1);
            foreach (int lv in new[] { 1, 6, 12, 18, 24 })
            {
                p.Level = lv;
                int top = p.Stat("maxMP"), dear = 0;
                string dearest = "";
                foreach (var d in Skills.All)
                {
                    if (d.Req > lv || d.Kind == "passive") continue;
                    int r = Mathf.Clamp(lv - d.Req + 1, 1, Skills.TopRank(d)), c = Skills.Cost(d, r, lv);
                    if (c > dear) { dear = c; dearest = d.Name + " " + r; }
                }
                var spark = Skills.Get("spark");
                Note("  mana at level " + lv + ": " + top + ", " + CharStats.MpPerSecond(CharStats.Of(p), false).ToString("0.#") + " a second in a fight, " +
                     CharStats.MpPerSecond(CharStats.Of(p), true).ToString("0.#") + " at rest; Spark Bolt " + Mathf.Clamp(lv, 1, Skills.TopRank(spark)) + " costs " +
                     Skills.Cost(spark, Mathf.Clamp(lv, 1, Skills.TopRank(spark)), lv) + "; dearest " + dearest + " " + dear);
            }

            // ---- every skill cast. (Beyond the rules, for the trial alone: every mastery at 20 and every skill known.)
            p.Level = 20;
            Skills.Fresh(20);
            foreach (var m in Skills.Masteries) Skills.Mastery[m.Id] = 20;
            foreach (var d in Skills.All) Skills.Rank[d.Id] = Mathf.Clamp(20 - d.Req + 1, 1, Mathf.Min(3, Skills.TopRank(d)));
            CharStats.Version++;
            p.EquipmentChanged();
            p.Hp = p.Stat("maxHP");
            p.Mp = p.Stat("maxMP");
            var sheet = CharStats.Of(p);
            Note("for the trial (level 20, every skill known, so every passive at work): attack " + sheet.Atk + ", magical attack " + sheet.MAtk + ", life " + sheet.MaxHp + ", mana " + sheet.MaxMp +
                 ", fire +" + sheet.Elem("fire").ToString("0.#") + "%");

            // the busiest spot of monsters near that level
            // (in the open: trees between the camera and the fight hide what is to be seen)
            Monster heart = null;
            int most = -1, best = int.MinValue;
            var trunks = GameObject.Find("Trunks");
            foreach (var x in Monster.All)
            {
                if (x.Boss || x.Level < 13 || x.Level > 21) continue;
                int n = 0, trees = 0;
                foreach (var y in Monster.All)
                    if (!y.Boss && (y.Home - x.Home).magnitude < 14f) n++;
                if (trunks != null)
                    foreach (Transform tr in trunks.transform)
                        if ((tr.position - x.Home).sqrMagnitude < 18f * 18f) trees++;
                int score = Mathf.Min(n, 5) * 3 - trees * 4;
                if (score > best) { best = score; most = n; heart = x; }
            }
            skillHeart = heart;
            if (heart == null)
            {
                Check(false, "no monsters of level 13-21 to try the skills on");
                yield break;
            }
            Note("skills tried at " + heart.Title + " (level " + heart.Level + "), " + most + " monsters within 14 m");
            p.HoldBlows = true;
            Rules.Steady = true;        // no misses and no luck: a skill that does nothing is a fault, not a bad roll

            Hold(p, "jian");
            var shots = new Dictionary<string, float>
            {
                { "crescent", 0.36f }, { "lunge", 0.36f }, { "petals", 0.42f }, { "thousand", 0.55f }, { "frost", 0.38f }, { "chain", 0.3f },
                { "pillar", 0.7f }, { "thunder", 0.48f }, { "tempest", 1.3f }, { "charge", 0.42f }, { "thorns", 0.5f }, { "cry", 0.5f },
            };
            // of each element: its wave, its rain and its master skill
            foreach (var d in Skills.All)
                if (d.Element != "" && !shots.ContainsKey(d.Id) && (d.Act == "nova" || d.Act == "rain" || (d.Act == "blast" && d.Row >= 4)))
                    shots[d.Id] = d.Cast + (d.Act == "rain" ? 0.9f : 0.42f);
            // of each weapon: every move of its own
            foreach (var d in Skills.All)
                if (d.Arm != "" && d.Kind == "active" && !shots.ContainsKey(d.Id) && d.Act.Length > 1 && (d.Act[0] == 'w' || d.Arm == "bow" || d.Arm == "spear" || d.Arm == "long"))
                    shots[d.Id] = d.Act == "arain" ? 1.1f : d.Arm == "long" ? 0.5f : d.Arm == "bow" ? 0.4f : d.Arm == "spear" ? 0.38f : 0.32f;
            int shotNo = 0, tried = 0, failed = 0;
            foreach (var d in Skills.All)
            {
                if (d.Kind == "passive") continue;
                // someone to use it on
                Monster t = null;
                float wait0 = Time.time;
                while ((t = Foe()) == null && Time.time - wait0 < 14f) yield return null;
                if (t == null)
                {
                    Check(false, d.Name + ": nothing alive to use it on");
                    continue;
                }
                // the weapon the skill is made for (an element's skill is tried with whatever is in the hand)
                if (d.Arm != "" && Arms.HeldId != d.Arm)
                {
                    Hold(p, d.Arm);
                    yield return Frames(20);
                }
                float away = d.Range >= 10f ? 9f : (d.NeedsTarget ? 2.2f : 2.6f);
                Vector3 side = new Vector3(0.6f, 0f, -0.8f) * (away + t.Radius);
                p.Place(G.OnGround(t.transform.position + side), Quaternion.LookRotation(-side));
                bool shot = !shots.ContainsKey(d.Id);
                if (!shot) CameraRig.I.SetView(Quaternion.LookRotation(-side).eulerAngles.y + 55f, 30f, d.Range >= 10f || d.Radius >= 5f ? 15f : 10f);
                bool heals = (d.Act == "heal" && d.Power > 0f) || d.Id == "breath", givesMana = d.Act == "heal" && d.Rider == "mana";
                p.Hp = heals ? p.Stat("maxHP") / 2 : p.Stat("maxHP");
                p.Mp = givesMana ? p.Stat("maxMP") / 2 : p.Stat("maxMP");
                Skills.ClearWaits();
                Skills.GlobalReady = 0f;
                p.Target = t;
                yield return null;
                long dealt0 = p.Dealt;
                int mp0 = p.Mp, hp0 = p.Hp, thp = t.Hp, level0 = p.Level, rank = Skills.RankOf(d.Id);
                bool began = p.TryCast(d.Id);
                float c0 = Time.time;
                if (!shot) Time.timeScale = 0.3f;
                string during = "";
                int hpTop = p.Hp, mpTop = 0, buffsTop = 0, wardTop = 0, edgeTop = 0;
                void Watch()
                {
                    if (!shot && Time.time - c0 >= shots[d.Id])
                    {
                        shot = true;
                        ScreenCapture.CaptureScreenshot(Path.Combine(dir, "s" + (shotNo++).ToString("00") + "_skill_" + d.Id + ".png"));
                    }
                    if (t.StatusText != "") during = t.StatusText;
                    hpTop = Mathf.Max(hpTop, p.Hp);
                    mpTop = Mathf.Max(mpTop, p.Mp);
                    buffsTop = Mathf.Max(buffsTop, p.Buffs.Count);
                    foreach (var b in p.Buffs)
                    {
                        wardTop = Mathf.Max(wardTop, b.Absorb);
                        if (b.Imbue == d) edgeTop = 1;
                    }
                }
                while (Time.time - c0 < 7f && (p.Busy || Time.time - c0 < 0.2f))
                {
                    Watch();
                    yield return null;
                }
                // what follows the cast: the bolt in flight, the bleeding, the storm
                float after = d.Id == "tempest" ? 8.5f : (d.Id == "thorns" ? 4f : (d.Act == "bolt" || d.Act == "chain" || d.Id == "spark" ? 1.1f : 0.7f));
                if (d.Id != "thorns" && d.Id != "tempest") p.Target = null;
                float a0 = Time.time;
                while (Time.time - a0 < after)
                {
                    Watch();
                    if (Time.time - a0 > 0.45f) Time.timeScale = 1f;
                    yield return null;
                }
                Time.timeScale = 1f;
                var buffs = new List<string>();
                foreach (var b in p.Buffs) buffs.Add(b.Name + " " + b.Left.ToString("0") + "s" + (b.Absorb > 0 ? " ward " + b.Absorb : ""));
                long dealt = p.Dealt - dealt0;
                Note("  " + d.Name + " " + rank + " [" + d.Path + "/" + d.Act + "]: began " + began + ", mana " + mp0 + " -> " + p.Mp + " (cost " + Skills.Cost(d, rank, level0) + "), damage " +
                     dealt + ", " + t.Title + " " + thp + " -> " + (t.Alive ? t.Hp.ToString() : "dead") + (during != "" ? " [" + during + "]" : "") +
                     (buffs.Count > 0 ? ", on me: " + string.Join("; ", buffs.ToArray()) : "") + (hpTop != hp0 ? ", my life " + hp0 + " -> " + hpTop : "") + (givesMana ? ", mana up to " + mpTop : ""));
                tried++;
                string wrong = "";
                if (!began) wrong = "could not be begun";
                else if (d.Act != "imbue" && Skills.DoesDamage(d) && dealt <= 0) wrong = "did no damage";
                else if (d.Kind == "buff" && buffsTop == 0) wrong = "left nothing on the character";
                else if (d.Kind == "buff" && buffs.Count == 0 && d.DurAt(rank) > 3f) wrong = "what it leaves on the character does not last";
                else if (heals && hpTop <= hp0) wrong = "healed nothing";
                else if (givesMana && mpTop <= mp0) wrong = "gave no mana";
                else if (d.Act == "ward" && wardTop <= 0) wrong = "its ward takes nothing";
                else if (d.Act == "imbue" && edgeTop == 0) wrong = "put no edge on the weapon";
                if (wrong != "")
                {
                    failed++;
                    Check(false, d.Name + " (" + d.Id + ") " + wrong);
                }
                p.ClearBuffs();
                p.Target = null;
                if (!p.Alive)
                {
                    while (!p.Alive) yield return null;
                    Note("  (fell during the trial and woke again)");
                }
            }
            Note("skills tried: " + tried + ", at fault: " + failed);

            // an edge on the weapon: every plain blow carries its element
            {
                var t = Foe();
                var edge = Skills.Get("force_edge");
                Hold(p, "sword");
                if (t != null && edge != null)
                {
                    Vector3 side = new Vector3(0.6f, 0f, -0.8f) * (2.2f + t.Radius);
                    p.Place(G.OnGround(t.transform.position + side), Quaternion.LookRotation(-side));
                    p.Target = t;
                    Skills.ClearWaits();
                    Skills.GlobalReady = 0f;
                    long d0 = p.Dealt;
                    p.Blow(t, 1f);
                    long plain = p.Dealt - d0;
                    t.Hp = t.MaxHp;
                    p.TryCast(edge.Id);
                    yield return WaitFor(() => !p.Busy && p.Buffs.Count > 0, 4f);
                    d0 = p.Dealt;
                    p.Blow(t, 1f);
                    long edged = p.Dealt - d0;
                    Note("a plain blow " + plain + "; with " + edge.Name + " on the weapon " + edged + " [" + t.StatusText + "]");
                    Check(edged > plain, "an edge on the weapon added nothing to the blow");
                    p.ClearBuffs();
                    p.Target = null;
                }
            }
            Rules.Steady = false;

            // refusals
            p.HoldBlows = false;
            p.Hp = p.Stat("maxHP");
            p.Mp = 0;
            Skills.ClearWaits();
            Skills.GlobalReady = 0f;
            bool dry = p.TryCast("frost");
            p.Mp = p.Stat("maxMP");
            p.Target = null;
            p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
            yield return null;
            Hold(p, "jian");
            bool noTarget = p.TryCast("twin");
            Hold(p, "sword");
            bool otherWeapon = p.TryCast("twin");
            bool self = p.TryCast("stance");
            float w0 = Time.time;
            while (p.Busy && Time.time - w0 < 4f) yield return null;
            Skills.GlobalReady = 0f;
            bool again = p.TryCast("stance");
            Note("without mana: frost cast " + dry + "; in town: twin without an enemy " + noTarget + ", twin with a dao in the hand " + otherWeapon + " ('" + Arms.Needs(Skills.Get("twin")) + "'), stance " + self + ", stance again at once " + again +
                 " (wait " + Skills.WaitLeft("stance").ToString("0") + " s)");
            Check(!dry && !noTarget && !otherWeapon && self && !again, "a skill was cast that should have been refused (or the other way round)");
            p.ClearBuffs();

            // ---- the file: a character made by the rules
            Skills.Fresh(20);
            CharStats.Str = CharStats.Int = 0;
            foreach (var kv in new Dictionary<string, int> { { "weapon", 10 }, { "fire", 8 }, { "special", 6 } })
                for (int i = 0; i < kv.Value; i++) Skills.Raise(Skills.MasteryOf(kv.Key), p);
            foreach (string id in new[] { "twin", "twin", "twin", "crescent", "lunge", "petals", "fire_edge", "fire_bolt", "fire_bolt", "fire_pass", "fire_body", "fire_wave", "bash", "ss_cut", "stance", "breath" })
                Skills.Learn(Skills.Get(id), p);
            SkillBarController.Put(9, "breath");
            CharStats.Allocate(p, 20, 10);
            string state = SkillState();
            string json = Save.ToJson(p);
            int spent = Skills.Spent, gold = p.Gold, sp = Skills.Sp;
            Skills.Fresh(1);
            CharStats.Str = CharStats.Int = 0;
            Save.Apply(p, json);
            Note("character by the rules: " + state);
            Note("save: " + json.Length + " characters, version 6: " + json.Contains("\"v\":6") + ", the same after reading back: " + (Save.ToJson(p) == json) + ", state the same: " + (SkillState() == state) +
                 ", spent " + spent + " + free " + sp + " = " + (spent + sp) + " (the level's " + Skills.SpFromLevels(20) + ")");
            Check(Save.ToJson(p) == json && SkillState() == state && json.Contains("\"v\":6") && spent + sp == Skills.SpFromLevels(20), "the saved file does not bring the skills back as they were");

            // a file from before the masteries: what was learned is kept, the rest is free
            Save.Apply(p, "{\"v\":4,\"level\":12,\"exp\":10,\"gold\":" + gold + ",\"worn\":{},\"bag\":[],\"skills\":{\"twin\":5,\"spark\":3,\"frost\":2,\"stance\":1},\"bar\":[\"twin\",\"spark\",null,\"stance\"]}");
            Note("a file of version 4 (level 12; twin 5, spark 3, frost 2, stance 1): " + SkillState() + "; spent " + Skills.Spent + " of " + Skills.SpFromLevels(12));
            Check(Skills.RankOf("twin") == 5 && Skills.RankOf("spark") == 3 && Skills.RankOf("frost") == 2 && Skills.RankOf("stance") == 1 && Skills.MasteryLevel("weapon") == 5 &&
                  Skills.MasteryLevel("lightning") == 3 && Skills.MasteryLevel("cold") == 4 && Skills.MasteryLevel("special") == 3 && Skills.Sp == Skills.SpFromLevels(12) - Skills.Spent &&
                  Skills.Bar[0] == "twin" && Skills.Bar[1] == "spark" && Skills.Bar[3] == "stance" && CharStats.Spent == 0, "an old file's skills were not carried over");
            Save.Apply(p, "{\"v\":1,\"level\":7,\"exp\":10,\"gold\":" + gold + ",\"worn\":{},\"bag\":[]}");
            Note("an old file without skills: level " + p.Level + ", spent " + Skills.Spent + ", free " + Skills.Sp + ", stat points free " + CharStats.Free(p.Level));
            Check(Skills.Spent == 0 && Skills.Sp == Skills.SpFromLevels(7) && CharStats.Free(7) == 18, "an old file without skills");

            // unlearning gives every point back for gold; so does taking the stat points back
            Save.Apply(p, json);
            p.Gold = 100;
            string noGold = Skills.Reset(p);
            p.Gold = gold = 9000;
            string ok = Skills.Reset(p);
            string statsBack = CharStats.Reset(p);
            Note("unlearn with 100 gold: '" + noGold + "'; with " + gold + ": '" + ok + "' -> spent " + Skills.Spent + ", free " + Skills.Sp + " (price " + Skills.ResetPrice(p.Level) +
                 "); stat points back '" + statsBack + "' (price " + CharStats.ResetPrice(p.Level) + "): free " + CharStats.Free(p.Level) + ", gold " + p.Gold);
            Check(noGold != "" && ok == "" && statsBack == "" && Skills.Spent == 0 && Skills.Sp == spent + sp && CharStats.Free(20) == 57 && p.Gold == 9000 - Skills.ResetPrice(20) - CharStats.ResetPrice(20),
                  "unlearning did not give everything back");
        }

        /// <summary>The weaponsmith's piece of a kind of weapon: tier 0, 1, 2 (levels 1, 8, 20).</summary>
        static string Smith(string type, int tier)
        {
            var tabs = Economy.Tabs("weaponsmith");
            int i = Arms.Types.FindIndex(t => t.Id == type);
            return i >= 0 && i < tabs.Count && tier < tabs[i].Items.Count ? tabs[i].Items[tier].Key : "";
        }

        /// <summary>Put a kind of weapon into the hand (beyond the rules of the bag: for the trials), a shield beside a dao only.</summary>
        static void Hold(Player p, string type, int tier = 2, int plus = 0)
        {
            Wear("weapon", Smith(type, tier), plus);
            var tabs = Economy.Tabs("weaponsmith");
            Wear("shield", type == "sword" && tabs.Count > 5 ? tabs[5].Items[Mathf.Min(tier, tabs[5].Items.Count - 1)].Key : "", plus);
            CharStats.Version++;
            p.EquipmentChanged();
        }

        Monster Heart(int low, int high, float widest = 99f)
        {
            Monster heart = null;
            int best = int.MinValue;
            var trunks = GameObject.Find("Trunks");
            foreach (var x in Monster.All)
            {
                if (x.Boss || x.Level < low || x.Level > high || x.Radius > widest) continue;
                int n = 0, trees = 0;
                foreach (var y in Monster.All)
                    if (!y.Boss && (y.Home - x.Home).magnitude < 14f) n++;
                if (trunks != null)
                    foreach (Transform tr in trunks.transform)
                        if ((tr.position - x.Home).sqrMagnitude < 18f * 18f) trees++;
                int score = Mathf.Min(n, 5) * 3 - trees * 4;
                if (score > best) { best = score; heart = x; }
            }
            return heart;
        }

        /// <summary>
        /// The five builds: the weaponsmith's fifteen weapons (three of each
        /// kind, at levels 1, 8 and 20, every model its own), the rules (a
        /// shield with a dao only, a weapon's skills with that weapon only),
        /// which of STR and INT makes each build stronger (measured in blows
        /// on a living monster), how each weapon is held and swung (pictures,
        /// and how far the hands are from where they should be), the glow of
        /// "+" on the new models, and a file from before the builds.
        /// </summary>
        IEnumerator ArmsWalk(Player p)
        {
            Note("ARMS");
            Hud.I.CloseTeleport();
            MMORPGWindowManager.CloseAll();
            string keep = Save.ToJson(p);
            p.ClearBuffs();
            p.Level = 20;
            Skills.Fresh(20);
            CharStats.Str = CharStats.Int = 0;
            StatAllocationController.Clear();

            // ---- 1: the weaponsmith's lines
            var tabs = Economy.Tabs("weaponsmith");
            var models = new HashSet<string>();
            string lines = "", wrong = "";
            int smithTabs = 0;
            foreach (string smithShop in new[] { "weaponsmith", "c_weaponsmith" })
            {
            tabs = Economy.Tabs(smithShop);
            smithTabs += tabs.Count;
            string expect = smithShop == "weaponsmith" ? "1 8 20" : "32 42 52";
            lines += "[" + smithShop + "] ";
            for (int i = 0; i < Arms.Types.Count && i < tabs.Count; i++)
            {
                var t = Arms.Types[i];
                string levels = "", names = "";
                foreach (var e in tabs[i].Items)
                {
                    object item = Items.Item(e.Key);
                    string model = J.S(item, "model");
                    levels += J.I(item, "level", 1) + " ";
                    names += J.S(item, "name") + " (attack " + J.I(J.Get(item, "stats"), "atk") + ", " + e.Value + " gold), ";
                    if (Arms.TypeId(e.Key) != t.Id) wrong += " " + e.Key + " is not a " + t.Weapon + ";";
                    if (!models.Add(model)) wrong += " " + model + " is used twice;";
                    var piece = Wardrobe.Piece(model, 0, null, false);
                    if (piece == null || piece.GetComponentsInChildren<MeshFilter>().Length == 0) wrong += " " + model + " has no model;";
                    if (piece != null) Destroy(piece);
                    if (Icons.For(e.Key) == null) wrong += " " + e.Key + " has no icon;";
                }
                if (levels.Trim() != expect) wrong += " " + smithShop + " " + tabs[i].Label + " is not at levels " + expect + " (" + levels.Trim() + ");";
                lines += tabs[i].Label + ": " + names.TrimEnd(',', ' ') + ".  ";
            }
            }
            Note("1  two weaponsmiths, " + smithTabs + " tabs, " + models.Count + " different weapon models. " + lines);
            Check(smithTabs == 12 && models.Count == 30 && wrong == "", "1: the weaponsmiths' lines:" + wrong + " (" + smithTabs + " tabs, " + models.Count + " models)");
            int drops = 0;
            foreach (var kv in J.D(J.Get(Items.Data, "items")))
                if (kv.Key.StartsWith("drop_saber_") || kv.Key.StartsWith("drop_spear_")) drops++;
            Note("   field drops of dao and spear: " + drops + "; a new character wears " + J.S(J.Get(Items.Data, "default_equip"), "weapon") + " and " + J.S(J.Get(Items.Data, "default_equip"), "shield"));
            Check(drops >= 20, "the monsters leave no dao or spear");

            // ---- 2: the rules
            foreach (var m in Skills.Masteries) Skills.Mastery[m.Id] = 20;
            foreach (var d in Skills.All) Skills.Rank[d.Id] = 1;
            CharStats.Version++;
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = null;
            Hold(p, "jian");
            int sh = Put(tabs[5].Items[0].Key);
            string shieldWithJian = Items.EquipFrom(sh, p.Level);
            Hold(p, "sword");
            bool shieldOn = Items.Worn.ContainsKey("shield");
            float block = CharStats.Of(p).Block;
            int sp = Put(Smith("spear", 2));
            string spearUp = Items.EquipFrom(sp, p.Level);
            p.EquipmentChanged();
            bool shieldOff = !Items.Worn.ContainsKey("shield"), inBag = Array.Exists(Items.Bag, b => b != null && J.S(Items.Item(b.Key), "slot") == "shield");
            float blockSpear = CharStats.Of(p).Block;
            string twinNeeds = Arms.Needs(Skills.Get("twin")), thrustNeeds = Arms.Needs(Skills.Get("sp_thrust")), boltNeeds = Arms.Needs(Skills.Get("fire_bolt"));
            Note("2  a shield beside a jian: '" + shieldWithJian + "'; beside a dao: worn " + shieldOn + ", block " + block.ToString("0.#") + "%; taking up a spear '" + spearUp + "': shield off " + shieldOff +
                 ", in the bag " + inBag + ", block " + blockSpear.ToString("0.#") + "%. With the spear: Twin Cut '" + twinNeeds + "', Spear thrust '" + thrustNeeds + "', Fire bolt '" + boltNeeds + "'");
            Check(shieldWithJian != "" && shieldOn && block > 0f && spearUp == "" && shieldOff && inBag && blockSpear <= 0f && twinNeeds != "" && thrustNeeds == "" && boltNeeds == "",
                  "2: the rules of shield and weapon");
            // a weapon's passives are at work only while it is in the hand
            string passives = "";
            bool passOk = true;
            foreach (var t in Arms.Types)
            {
                foreach (var d in Skills.Of(t.Mastery))
                {
                    if (d.Kind != "passive" || d.Mods.Count == 0) continue;
                    foreach (var d2 in Skills.All) Skills.Rank[d2.Id] = 0;
                    Skills.Rank[d.Id] = 3;
                    string other = t.Id == "long" ? "bow" : "long", stat = d.Mods[0].Stat;
                    Hold(p, other);
                    var a = new Dictionary<string, float>();
                    Skills.PassiveMods(a);
                    Hold(p, t.Id);
                    var b = new Dictionary<string, float>();
                    Skills.PassiveMods(b);
                    bool ok = !a.ContainsKey(stat) && b.TryGetValue(stat, out float v) && v != 0f;
                    passOk &= ok;
                    passives += d.Name + " (" + stat + " " + (b.TryGetValue(stat, out float v2) ? v2.ToString("+0.#;-0.#") : "none") + " with a " + t.Weapon + ", " + (a.ContainsKey(stat) ? "still there" : "nothing") + " with a " + Arms.Get(other).Weapon + ")  ";
                    break;
                }
            }
            Note("   passives: " + passives);
            Check(passOk, "2: a weapon's passive works without its weapon (or not with it)");
            foreach (var d in Skills.All) Skills.Rank[d.Id] = 0;
            foreach (var m in Skills.Masteries) Skills.Mastery[m.Id] = 0;
            CharStats.Version++;

            // ---- 3: STR or INT? Blows on a living monster, level 20, the level-20 weapon, all 57 points one way or the other
            // (among enemies no bigger than a man: the pictures are of the character)
            var heart = Heart(8, 21, 0.75f) ?? Heart(4, 24, 1.1f) ?? Heart(1, 30);
            var heartWas = skillHeart;
            skillHeart = heart;
            if (heart == null)
            {
                Check(false, "no monsters of level 13-21 to try the weapons on");
                yield break;
            }
            Monster foe = null;
            float w0 = Time.time;
            while ((foe = Foe()) == null && Time.time - w0 < 14f) yield return null;
            Vector3 side0 = new Vector3(0.6f, 0f, -0.8f) * (2.2f + foe.Radius);
            p.Place(G.OnGround(foe.transform.position + side0), Quaternion.LookRotation(-side0));
            p.HoldBlows = true;
            Rules.Steady = true;
            int points = CharStats.Free(20) + CharStats.Spent;
            Note("3  STR or INT (level 20, " + points + " points, weapon of level 20, on " + foe.Title + " level " + foe.Level + "; a blow, the seconds between blows, damage a second)");
            float low = float.MaxValue, high = 0f;
            string balance = "";
            foreach (var t in Arms.Types)
            {
                Hold(p, t.Id);
                var row = new float[3];
                string cells = "";
                for (int way = 0; way < 3; way++)
                {
                    CharStats.Str = way == 1 ? points : 0;
                    CharStats.Int = way == 2 ? points : 0;
                    CharStats.Version++;
                    var s = CharStats.Of(p);
                    // (life enough for any blow: what is measured is the blow, not the kill)
                    int life = foe.MaxHp;
                    foe.MaxHp = foe.Hp = 1000000;
                    long d0 = p.Dealt;
                    p.Blow(foe, s.BlowMult);
                    long blow = p.Dealt - d0;
                    foe.MaxHp = foe.Hp = life;
                    p.Hp = p.Stat("maxHP");
                    row[way] = blow / s.Every;
                    cells += (way == 0 ? "no points " : way == 1 ? "all STR " : "all INT ") + blow + " / " + s.Every.ToString("0.00") + " s = " + row[way].ToString("0") + (way < 2 ? ";  " : "");
                }
                float main = t.Magic ? row[2] : row[1], off = t.Magic ? row[1] : row[2];
                low = Mathf.Min(low, main);
                high = Mathf.Max(high, main);
                Note("   " + t.Name.PadRight(17) + t.Stat + "  " + cells + "   -> " + t.Stat + " gives " + (main / Mathf.Max(1f, off)).ToString("0.00") + "x the other, reach " + t.Range.ToString("0.#") + " m" + (t.Shield ? ", blocks" : ""));
                if (main < off * 1.2f) balance += " " + t.Name + " is not stronger with " + t.Stat + ";";
                foe.Hp = foe.MaxHp;
            }
            Note("   with their own stat the five builds do " + low.ToString("0") + " to " + high.ToString("0") + " damage a second (" + (high / Mathf.Max(1f, low)).ToString("0.00") + "x between the least and the most)");
            Check(balance == "" && high / Mathf.Max(1f, low) <= 1.6f, "3: the builds are out of balance:" + balance + " spread " + (high / Mathf.Max(1f, low)).ToString("0.00"));
            CharStats.Str = CharStats.Int = 0;
            CharStats.Version++;
            Rules.Steady = false;

            // ---- 4: how each is held and swung
            var pose = Wardrobe.Me != null ? Wardrobe.Me.Pose : null;
            Check(pose != null, "4: the arms have no layer of their own");
            int nth = 0;
            foreach (var t in Arms.Types)
            {
                Hold(p, t.Id);
                w0 = Time.time;
                while ((foe = Foe()) == null && Time.time - w0 < 14f) yield return null;
                if (foe == null) break;
                float away = t.Id == "bow" ? 9f : CharStats.Of(p).Range * 0.8f;
                Vector3 side = new Vector3(0.6f, 0f, -0.8f) * (away + foe.Radius);
                p.Place(G.OnGround(foe.transform.position + side), Quaternion.LookRotation(-side));
                p.Target = null;
                p.Deathless = true;
                p.Hp = p.Stat("maxHP");
                float face = Quaternion.LookRotation(-side).eulerAngles.y;
                yield return Seconds(0.7f);
                pose?.ResetWorst();
                // standing: from the front and from the side
                CameraRig.I.SetView(face + 180f - 28f, 8f, 4.2f);
                yield return Shot("arm_" + nth + "_" + t.Id + "_a_stand", 6);
                yield return Portrait("arm_" + nth + "_" + t.Id + "_b_front", false, 200f);
                yield return Portrait("arm_" + nth + "_" + t.Id + "_c_side", false, 110f);
                float standR = pose != null ? pose.WorstR : 0f, standL = pose != null ? pose.WorstL : 0f, weight = pose != null ? pose.Weight : 0f;
                // a plain blow, caught as it lands
                CameraRig.I.SetView(face + 68f, 10f, t.Id == "bow" ? 5.5f : 4.2f);
                p.HoldBlows = false;
                foe.Hp = foe.MaxHp;
                long d0 = p.Dealt;
                p.Target = foe;
                float b0 = Time.time, every = CharStats.Of(p).Every;
                float hitAt = 0.42f * Mathf.Clamp(every / CharStats.BaseAttackEvery, 0.85f, 1.3f);
                yield return Seconds(hitAt * 0.45f);
                Time.timeScale = 0.25f;
                yield return Shot("arm_" + nth + "_" + t.Id + "_d_windup", 2);
                while (Time.time - b0 < hitAt * 0.92f) yield return null;
                yield return Shot("arm_" + nth + "_" + t.Id + "_e_blow", 1);
                Time.timeScale = 1f;
                yield return WaitFor(() => p.Dealt > d0, 3f);
                float took = Time.time - b0;
                yield return Seconds(every * 2.2f);
                long two = p.Dealt - d0;
                bool drawn = pose != null && pose.PeakDrawn > 0.6f, arrow = pose != null && pose.ArrowSeen;
                p.Target = null;
                p.HoldBlows = true;
                // running with it
                Vector3 from = p.transform.position;
                p.WalkTo(from + Quaternion.Euler(0f, face + 90f, 0f) * Vector3.forward * 7f);
                yield return Seconds(0.55f);
                CameraRig.I.SetView(face + 180f, 10f, 5f);
                yield return Shot("arm_" + nth + "_" + t.Id + "_f_run", 2);
                p.WalkTo(p.transform.position);
                yield return Seconds(0.3f);
                p.Deathless = false;
                Note("4  " + t.Name + " (" + t.Hands + "): arm " + ((pose != null ? pose.ArmLength : 0f) * 100f).ToString("0") + " cm, arms' own layer " + weight.ToString("0.00") + ", hands off their place standing " + (standR * 100f).ToString("0.0") + " / " + (standL * 100f).ToString("0.0") +
                     " cm (right / left), at the worst in the blow " + ((pose != null ? pose.WorstR : 0f) * 100f).ToString("0.0") + " / " + ((pose != null ? pose.WorstL : 0f) * 100f).ToString("0.0") +
                     " cm; first blow landed after " + took.ToString("0.00") + " s, " + two + " damage in about three blows" + (t.Id == "bow" ? "; string drawn " + drawn + ", arrow on it " + arrow : "") +
                     "; worn " + Items.Name(Items.Worn["weapon"]) + (Items.Worn.ContainsKey("shield") ? " + " + Items.Name(Items.Worn["shield"]) : ""));
                Check(two > 0, "4: the " + t.Weapon + " lands no blow");
                if (t.TwoHanded && t.Id != "bow") Check(weight > 0.9f && standR < 0.06f && standL < 0.06f, "4: the " + t.Weapon + " is not held in both hands (" + (standR * 100f).ToString("0.0") + " / " + (standL * 100f).ToString("0.0") + " cm)");
                if (t.Id == "bow") Check(drawn && arrow, "4: the bow is not drawn, or has no arrow on the string");
                if (!t.TwoHanded) Check(weight < 0.05f, "4: a one-handed weapon is moved by the two-handed layer");
                nth++;
            }

            // every move of the two-handed weapons, held still and looked at alone (in town, where nothing bites)
            p.Target = null;
            p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
            yield return Seconds(0.5f);
            if (pose != null)
            {
                string moves = "";
                float worst = 0f;
                foreach (string id in new[] { "spear", "long" })
                {
                    Hold(p, id);
                    yield return Seconds(0.5f);
                    foreach (string style in new[] { "thrust", "alt", "cut", "sweep", "over", "spin", "guard" })
                    {
                        float e = 0f;
                        foreach (float at in new[] { 0.3f, 0.53f })
                        {
                            pose.Freeze(id + "_" + style, at);
                            pose.ResetWorst();
                            yield return Portrait("move_" + id + "_" + style + (at < 0.4f ? "_1" : "_2"), false, 155f);
                            e = Mathf.Max(e, Mathf.Max(pose.WorstR, pose.WorstL));
                        }
                        worst = Mathf.Max(worst, e);
                        moves += id + " " + style + " " + (e * 100f).ToString("0.0") + "  ";
                    }
                    pose.Stop();
                }
                Hold(p, "bow");
                yield return Seconds(0.3f);
                float bowWorst = 0f;
                foreach (string shot in new[] { "draw:0.3", "draw:0.52", "draw_high:0.52" })
                {
                    string[] part = shot.Split(':');
                    pose.Freeze(part[0], float.Parse(part[1], System.Globalization.CultureInfo.InvariantCulture));
                    pose.ResetWorst();
                    yield return Seconds(0.4f);
                    yield return Portrait("move_bow_" + part[0] + "_" + part[1].Replace(".", ""), false, 155f);
                    yield return Portrait("move_bow_" + part[0] + "_" + part[1].Replace(".", "") + "_side", false, 110f);
                    bowWorst = Mathf.Max(bowWorst, Mathf.Max(pose.WorstR, pose.WorstL));
                }
                pose.Stop();
                Note("   every move held still, the hands' worst distance from the weapon in cm: " + moves + " bow drawn " + (bowWorst * 100f).ToString("0.0"));
                Check(worst < 0.04f && bowWorst < 0.05f, "4: in a move a hand leaves the weapon (" + (worst * 100f).ToString("0.0") + " cm, bow " + (bowWorst * 100f).ToString("0.0") + " cm)");
            }
            skillHeart = heart;
            p.Place(G.OnGround(heart.Home + new Vector3(3f, 0f, -4f)), Quaternion.identity);
            p.Deathless = true;

            // ---- 5: the glow of "+" on every kind (and on the new models most of all)
            w0 = Time.time;
            while ((foe = Foe()) == null && Time.time - w0 < 14f) yield return null;
            string glows = "";
            bool glowOk = true;
            foreach (var t in Arms.Types)
            {
                for (int tier = 0; tier < 3; tier++)
                {
                    string model = J.S(Items.Item(Smith(t.Id, tier)), "model");
                    var plain = Wardrobe.Piece(model, 0, null, false);
                    var lit = Wardrobe.Piece(model, 10, null, false);
                    int shells = 0, meshes = plain != null ? plain.GetComponentsInChildren<MeshFilter>().Length : 0;
                    if (lit != null)
                        foreach (var tr in lit.GetComponentsInChildren<Transform>())
                            if (tr.name == "Glow") shells++;
                    glowOk &= meshes > 0 && shells == meshes;
                    if (tier == 2) glows += t.Weapon + " " + shells + "/" + meshes + "  ";
                    if (plain != null) Destroy(plain);
                    if (lit != null) Destroy(lit);
                }
            }
            Note("5  glow shells on the level-20 models at +10 (shells / meshes): " + glows + "; +3 " + Wardrobe.GlowName(3) + ", +6 " + Wardrobe.GlowName(6) + ", +10 " + Wardrobe.GlowName(10));
            Check(glowOk, "5: a weapon model does not take the glow");
            foreach (string id in new[] { "sword", "spear", "jian", "bow", "long" })
            {
                foreach (int plus in new[] { 3, 6, 10 })
                {
                    Hold(p, id, 2, plus);
                    CameraRig.I.SetView(p.transform.eulerAngles.y + 180f - 30f, 6f, 3.6f);
                    yield return Seconds(0.5f);
                    yield return Shot("glow_" + id + "_" + plus.ToString("00"), 4);
                }
            }
            Hold(p, "sword");

            // ---- 5b: the burning hand of fire, cold and lightning
            {
                foreach (var m in Skills.Masteries) Skills.Mastery[m.Id] = 20;
                Rules.Steady = true;
                p.HoldBlows = true;
                string said = "";
                bool graspOk = true;
                foreach (string id in new[] { "fire_edge", "cold_edge", "light_edge" })
                {
                    var d = Skills.Get(id);
                    w0 = Time.time;
                    while ((foe = Foe()) == null && Time.time - w0 < 14f) yield return null;
                    if (d == null || foe == null)
                    {
                        graspOk = false;
                        continue;
                    }
                    Hold(p, id == "light_edge" ? "bow" : id == "cold_edge" ? "spear" : "sword");
                    yield return Frames(6);
                    Vector3 side = new Vector3(0.6f, 0f, -0.8f) * (2.2f + foe.Radius);
                    p.Place(G.OnGround(foe.transform.position + side), Quaternion.LookRotation(-side));
                    int life = foe.MaxHp;
                    string rows = "";
                    foreach (int lv in new[] { 1, 10 })
                    {
                        Skills.Rank[id] = lv;
                        p.ClearBuffs();
                        Skills.ClearWaits();
                        Skills.GlobalReady = 0f;
                        p.Mp = p.Stat("maxMP");
                        p.Target = foe;
                        yield return null;
                        var s = CharStats.Of(p);
                        foe.MaxHp = foe.Hp = 1000000;
                        long d0 = p.Dealt;
                        p.Blow(foe, 1f);
                        long plain = p.Dealt - d0;
                        bool began = p.TryCast(id);
                        yield return WaitFor(() => !p.Busy && p.Buffs.Count > 0, 4f);
                        float lasts = p.Buffs.Count > 0 ? p.Buffs[0].Left : 0f, wait = Skills.WaitLeft(id);
                        int burning = Fx.GraspFx.Alive;
                        d0 = p.Dealt;
                        p.Blow(foe, 1f);
                        long lit = p.Dealt - d0;
                        long want = plain + Mathf.Max(1, Mathf.RoundToInt(plain * d.PowerAt(lv) * (1f + s.Elem(d.Element) / 100f)));
                        rows += "level " + lv + ": a blow of " + plain + " becomes " + lit + " (x" + (lit / (float)Mathf.Max(1, plain)).ToString("0.00") + ", by the sheet " + want + "), burns " + lasts.ToString("0.0") + " s, ready again in " +
                                wait.ToString("0") + " s;  ";
                        graspOk &= began && lit == want && lasts > 9f && lasts <= 10f && burning == 1 && wait > 15f && wait <= 20f && (lv < 10 || lit >= plain * 2.9f);
                        if (lv == 10)
                        {
                            // a blow while it burns, seen from the side, then left to go out
                            p.Target = foe;
                            p.HoldBlows = false;
                            CameraRig.I.SetView(p.transform.eulerAngles.y + 90f, 12f, 5f);
                            yield return Seconds(1.3f);
                            yield return Shot("grasp_" + d.Element + "_3_blow", 3);
                            p.HoldBlows = true;
                            // (by the game's clock: on a slow machine it runs behind the wall's)
                            float out0 = Time.time;
                            while (p.Buffs.Count > 0 && Time.time - out0 < 12f) yield return null;
                            yield return Frames(3);
                            d0 = p.Dealt;
                            foe.Hp = foe.MaxHp;
                            p.Blow(foe, 1f);
                            long after = p.Dealt - d0;
                            rows += "after ten seconds the hand is out (" + Fx.GraspFx.Alive + " burning) and a blow is " + after + " again";
                            graspOk &= p.Buffs.Count == 0 && Fx.GraspFx.Alive == 0 && after == plain;
                        }
                        foe.MaxHp = life;
                        foe.Hp = life;
                    }
                    said += "\n   " + d.Name + " (" + (Arms.Held != null ? Arms.Held.Weapon : "") + "): " + rows;
                    p.Target = null;
                }
                Note("5b the burning hand:" + said);
                Check(graspOk, "5b: the burning hand does not last ten seconds, or does not add what its sheet says");
                p.ClearBuffs();
                Rules.Steady = false;

                // the three hands seen from close, in town, where nothing stands in the way
                p.Target = null;
                p.HoldBlows = true;
                p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
                p.Hp = p.Stat("maxHP");
                foreach (string id in new[] { "fire_edge", "cold_edge", "light_edge" })
                {
                    var d = Skills.Get(id);
                    if (d == null) continue;
                    Hold(p, id == "light_edge" ? "bow" : id == "cold_edge" ? "spear" : "sword");
                    Skills.Rank[id] = 10;
                    p.ClearBuffs();
                    Skills.ClearWaits();
                    Skills.GlobalReady = 0f;
                    p.Mp = p.Stat("maxMP");
                    yield return Frames(8);
                    p.TryCast(id);
                    yield return WaitFor(() => !p.Busy && p.Buffs.Count > 0, 4f);
                    float face = p.transform.eulerAngles.y + 180f;
                    CameraRig.I.SetView(face + (id == "light_edge" ? 40f : -40f), 6f, 2.5f);
                    yield return Seconds(1.2f);
                    yield return Shot("grasp_" + d.Element + "_1", 3);
                    yield return Seconds(0.35f);
                    yield return Shot("grasp_" + d.Element + "_2", 3);
                    CameraRig.I.SetView(face + (id == "light_edge" ? -70f : 70f), 14f, 4.2f);
                    yield return Seconds(0.5f);
                    yield return Shot("grasp_" + d.Element + "_4_far", 3);
                    p.ClearBuffs();
                }
                p.HoldBlows = false;
            }
            Hold(p, "sword");
            p.Hp = p.Stat("maxHP");
            p.Deathless = false;
            skillHeart = heartWas;

            // ---- 6: the windows
            yield return Key(KeyCode.S);
            yield return WaitFor(() => UIAnimationController.Shown("skills") > 0.99f, 4f);
            SkillWindowController.SelectTab(0);
            MasteryWindowController.BuildSel = "spear";
            yield return Shot("p17_arms_1_builds", 4);
            foreach (string id in new[] { "special", "spear", "bow", "long", "fire", "cold", "lightning" })
            {
                SkillWindowController.SelectTab(Skills.Masteries.FindIndex(m => m.Id == id) + 1);
                if (Skills.Get(id == "lightning" ? "light_edge" : id + "_edge") != null) SkillWindowController.Select(id == "lightning" ? "light_edge" : id + "_edge");
                yield return Shot("p17_arms_2_tree_" + id, 4);
            }
            yield return Key(KeyCode.S);
            yield return Key(KeyCode.C);
            yield return WaitFor(() => UIAnimationController.Shown("character") > 0.99f, 4f);
            yield return Shot("p17_arms_3_character", 4);
            yield return Key(KeyCode.C);
            Person smith = null;
            foreach (var n in Person.All)
                if (n.Shop == "weaponsmith" && smith == null) smith = n;
            if (smith != null)
            {
                p.Place(G.OnGround(smith.transform.position + smith.transform.forward * 2.6f), Quaternion.LookRotation(-smith.transform.forward));
                CameraRig.I.SetView(smith.transform.eulerAngles.y + 180f, 16f, 7f);
                BagUi.OpenShop(smith);
                yield return Shot("p17_arms_4_shop", 6);
                int gold = p.Gold;
                p.Gold = 5000;
                string spearKey = Smith("spear", 0);
                int had = Items.Count(spearKey);
                bool bought = Economy.Buy(p, "weaponsmith", spearKey, 1, out string msg);
                Note("6  bought at the weaponsmith: " + Items.Name(spearKey) + " '" + msg + "' " + bought + ", in the bag " + had + " -> " + Items.Count(spearKey));
                Check(bought && Items.Count(spearKey) == had + 1, "6: a spear cannot be bought");
                p.Gold = gold;
                BagUi.CloseShop();
            }
            else Check(false, "6: no weaponsmith");

            // ---- 7: a file from before the builds: a jian and a shield worn
            string jian = Smith("jian", 0), shield = tabs[5].Items[0].Key;
            Save.Apply(p, "{\"v\":5,\"level\":12,\"exp\":0,\"gold\":100,\"worn\":{\"weapon\":\"" + jian + "\",\"shield\":\"" + shield + "\"},\"bag\":[],\"skills\":{\"twin\":2},\"mastery\":{\"weapon\":4},\"sp\":10,\"build\":\"fire_blade\",\"str\":3,\"int\":4,\"bar\":[\"twin\"]}");
            var kinds = new List<string>();
            foreach (var b in Items.Bag)
                if (b != null && Arms.TypeId(b.Key) != "") kinds.Add(Arms.Of(b.Key).Weapon);
            bool shieldInBag = Items.Count(shield) == 1 && !Items.Worn.ContainsKey("shield");
            Note("7  a file of version 5 (jian + shield, build 'fire_blade'): build now " + (Skills.BuildOf(Skills.Build)?.Name ?? "none") + ", shield in the bag " + shieldInBag + ", weapons given to try: " + string.Join(", ", kinds.ToArray()) +
                 "; twin " + Skills.RankOf("twin") + ", Jian Arts " + Skills.MasteryLevel("weapon") + ", STR " + CharStats.Str + " INT " + CharStats.Int);
            Check(Skills.Build == "jian" && shieldInBag && kinds.Count == 4 && Skills.RankOf("twin") == 2 && Skills.MasteryLevel("weapon") == 4 && CharStats.Str == 3 && CharStats.Int == 4, "7: an older file is not carried into the builds");
            string v6 = Save.ToJson(p);
            Save.Apply(p, v6);
            Check(Save.ToJson(p) == v6, "7: reading the new file twice gives the weapons twice");

            Save.Apply(p, keep);
            p.HoldBlows = false;
            p.ClearBuffs();
        }

        static bool Has(List<CharacterStatUI.Row> rows, params string[] labels)
        {
            foreach (string l in labels)
                if (!rows.Exists(r => r.Label == l)) return false;
            return true;
        }

        static string Rows(List<CharacterStatUI.Row> rows)
        {
            var o = new List<string>();
            foreach (var r in rows) o.Add(r.Label + " " + r.Value);
            return string.Join("; ", o.ToArray());
        }

        IEnumerator Key(KeyCode k)
        {
            KeyboardInputManager.Press(k);
            yield return null;
            yield return null;
            yield return null;
        }

        /// <summary>
        /// Part 17, test by test: the Skill window (S) and the Character window
        /// (C), their keys, the tabs, the tree, upgrading and what it does to a
        /// real blow, STR and INT, the equipment on the figure, the controls
        /// coming back, and Esc among the other windows.
        /// </summary>
        IEnumerator Part17Walk(Player p)
        {
            Note("PART 17: the Skill window (S) and the Character window (C)");
            string keep = Save.ToJson(p);
            MMORPGWindowManager.CloseAll();
            foreach (string slot in new List<string>(Items.Worn.Keys)) Items.SetWorn(slot, null);
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = null;
            Items.Version++;
            Skills.Fresh(20);
            CharStats.Str = CharStats.Int = 0;
            StatAllocationController.Clear();
            p.ClearBuffs();
            p.Level = 20;
            p.Gold = 60000;
            p.Target = null;
            p.HoldBlows = true;
            Vector3 town = G.OnGround(G.P(0f, 0f, 60f));
            p.Place(town, Quaternion.identity);
            CameraRig.I.SetView(20f, 22f, 9f);
            yield return Frames(4);

            // ---- one source: with nothing worn, placed or learned the sheet is the level table
            string off = "";
            for (int lv = 1; lv <= p.MaxLevel; lv++)
            {
                p.Level = lv;
                var s = CharStats.Of(p);
                void Same(string name, int mine)
                {
                    int theirs = Mathf.RoundToInt(p.TableValue(lv, name));
                    if (mine != theirs) off += " L" + lv + " " + name + " " + mine + "/" + theirs;
                }
                Same("maxHP", s.MaxHp);
                Same("maxMP", s.MaxMp);
                Same("atk", s.Atk);
                Same("def", s.Def);
                Same("hit", s.Hit);
                Same("parry", s.Parry);
            }
            p.Level = 20;
            p.Hp = p.Stat("maxHP");
            p.Mp = p.Stat("maxMP");
            var bare = CharStats.Of(p);
            Note("one source (" + Items.Arch + "): the sheet with nothing worn, placed or learned equals the level table at every level 1-" + p.MaxLevel + ": " + (off == "" ? "yes" : "NO") +
                 "; at 20: life " + bare.MaxHp + ", mana " + bare.MaxMp + ", attack " + bare.Atk + ", magical attack " + bare.MAtk + ", defence " + bare.Def + "/" + bare.MDef);
            Check(off == "", "the sheet and the level table differ:" + off);
            Check(p.Stat("maxHP") == bare.MaxHp && p.Stat("atk") == bare.Atk && p.Stat("maxMP") == bare.MaxMp, "the bars and the sheet read different numbers");

            // ---- 1 and 2: S opens, S closes
            bool controls0 = p.Controls;
            yield return Key(KeyCode.S);
            bool opened = SkillWindowController.Open;
            yield return WaitFor(() => UIAnimationController.Shown("skills") > 0.99f, 4f);
            float shown = UIAnimationController.Shown("skills");
            Note("1  S opens the Skill window: open " + opened + ", drawn " + shown.ToString("0.00") + ", masteries listed " + MasteryWindowController.LastRows + ", builds listed " + MasteryWindowController.LastBuilds);
            Check(opened && shown > 0.99f, "1: S did not open the Skill window");
            Check(MasteryWindowController.LastRows == 14 && MasteryWindowController.LastBuilds == 5, "the Mastery tab does not list 14 masteries and 5 builds");
            yield return Shot("p17_01_s_mastery_new", 3);
            yield return Key(KeyCode.S);
            bool closed = !SkillWindowController.Open;
            yield return WaitFor(() => UIAnimationController.Shown("skills") < 0.01f, 4f);
            Note("2  S again closes it: closed " + closed + ", drawn " + UIAnimationController.Shown("skills").ToString("0.00") + ", controls back " + p.Controls);
            Check(closed && UIAnimationController.Shown("skills") < 0.01f && p.Controls && controls0, "2: S did not close the Skill window");

            // ---- 3: the tabs
            yield return Key(KeyCode.S);
            string tabs = "";
            bool tabsOk = SkillWindowController.TabCount == 15;
            for (int i = 0; i < SkillWindowController.TabCount; i++)
            {
                SkillTreeController.LastDrawn = "";
                SkillWindowController.SelectTab(i);
                yield return Frames(3);
                bool ok = SkillWindowController.Tab == i;
                if (i > 0)
                {
                    string id = Skills.Masteries[i - 1].Id;
                    ok &= SkillTreeController.LastDrawn == id && SkillTreeController.LastNodes == Skills.Of(id).Count && SkillTreeController.LastLinks == SkillTreeController.Links(id) &&
                          Skills.Get(SkillWindowController.Selected)?.Path == id;
                    tabs += (i + 1) + " " + SkillWindowController.TabName(i) + " (" + SkillTreeController.LastNodes + " skills, " + SkillTreeController.LastLinks + " joins)  ";
                }
                else tabs += "1 " + SkillWindowController.TabName(0) + "  ";
                if (!ok) tabsOk = false;
            }
            Note("3  tabs: " + tabs);
            Check(tabsOk, "3: a tab did not show its own tree");

            // the build: the weapon taken up from the Mastery tab, and at work in the numbers
            SkillWindowController.SelectTab(0);
            Hold(p, "sword");
            for (int i = 0; i < Items.Bag.Length; i++)
                if (Items.Bag[i] != null && Arms.TypeId(Items.Bag[i].Key) != "") Items.Bag[i] = null;
            Items.Version++;
            string none = MasteryWindowController.PressBuild(p, "spear");
            int spearAt = Put(Smith("spear", 0));
            var sheet0 = CharStats.Of(p);
            float every0 = sheet0.Every, range0 = sheet0.Range;
            bool magic0 = sheet0.Magical, shield0 = Items.Worn.ContainsKey("shield");
            string took = MasteryWindowController.PressBuild(p, "spear");
            var sheet1 = CharStats.Of(p);
            string same = MasteryWindowController.PressBuild(p, "spear");
            string toDao = MasteryWindowController.PressBuild(p, "sword");
            Note("   build by the weapon: no spear in the bag '" + none + "'; with one '" + took + "': a blow every " + every0.ToString("0.##") + " -> " + sheet1.Every.ToString("0.##") + " s, reach " + range0.ToString("0.#") + " -> " +
                 sheet1.Range.ToString("0.#") + " m, magical " + magic0 + " -> " + sheet1.Magical + ", shield worn " + shield0 + " -> after the spear it went to the bag; the same again '" + same +
                 "'; back to the dao '" + toDao + "', shield on the arm " + Items.Worn.ContainsKey("shield") + "; " + Skills.BuildGift(Skills.BuildOf("spear")) + " " + Skills.BuildAdvice(Skills.BuildOf("spear")));
            Check(none != "" && took == "" && same != "" && toDao == "" && !magic0 && sheet1.Magical && sheet1.Range > range0 && shield0 && Items.Worn.ContainsKey("shield") && Skills.Build == "sword",
                  "the build is not taken up with its weapon, or changes nothing");

            // ---- 4: the tree: dark where locked, marked where it can be learned
            SkillWindowController.SelectTab(Skills.Masteries.FindIndex(m => m.Id == "fire") + 1);
            yield return Frames(3);
            int dark0 = SkillTreeController.LastDark, ready0 = SkillTreeController.LastReady, known0 = SkillTreeController.LastKnown, nodes = SkillTreeController.LastNodes;
            string raise = "";
            for (int i = 0; i < 8; i++) raise = MasteryWindowController.PressRaise(p, "fire");
            for (int i = 0; i < 4; i++) MasteryWindowController.PressRaise(p, "weapon");
            yield return Frames(3);
            int dark1 = SkillTreeController.LastDark, ready1 = SkillTreeController.LastReady;
            Note("4  the Fire tree: " + nodes + " skills, " + SkillTreeController.LastLinks + " joins; mastery 0: dark " + dark0 + ", can be learned " + ready0 + ", known " + known0 +
                 "; mastery " + Skills.MasteryLevel("fire") + ": dark " + dark1 + ", can be learned " + ready1 + " ('" + raise + "')");
            Check(nodes == Skills.Of("fire").Count && dark0 == nodes && ready0 == 0 && ready1 > 0 && dark1 < dark0 && dark1 + ready1 + SkillTreeController.LastKnown == nodes && Skills.MasteryLevel("fire") == 8,
                  "4: the tree does not show what is locked and what can be learned");

            // ---- 5: upgrading
            var bolt = Skills.Get("fire_bolt");
            SkillWindowController.Select("fire_bolt");
            int sp0 = Skills.Sp;
            string up1 = SkillWindowController.PressUpgrade(p);
            int costs1 = sp0 - Skills.Sp;
            var facts = SkillTooltipController.Facts(bolt, p);
            var fl = new List<string>();
            foreach (var f in facts) fl.Add(f.Label + " " + f.Now + " > " + f.Next + (f.Short ? " (short)" : ""));
            Note("5  " + bolt.Name + ": Upgrade '" + up1 + "' -> level " + Skills.RankOf("fire_bolt") + " for " + costs1 + " points, on the bar at " + (Array.IndexOf(Skills.Bar, "fire_bolt") + 1) + "; \"" + SkillWindowController.Note + "\"");
            Note("   the detail panel: " + string.Join("; ", fl.ToArray()));
            Check(up1 == "" && Skills.RankOf("fire_bolt") == 1 && costs1 == Skills.SpCost(bolt, 1) && Array.IndexOf(Skills.Bar, "fire_bolt") >= 0, "5: the skill could not be upgraded");
            Check(facts.Count == 9 && facts[0].Label == "MP cost" && facts[1].Label == "Cooldown" && facts[2].Label == "Cast time" && facts[3].Label == "Range" && facts[4].Label == "Damage" &&
                  facts[5].Label == "Area" && facts[6].Label == "Character level" && facts[7].Label.EndsWith("level") && facts[8].Label == "Skill points", "the detail panel lacks a row");
            yield return Shot("p17_02_s_fire_tree", 3);
            // a skill whose mastery is too low, and one whose points are short
            SkillWindowController.Select("fire_cap");
            string capWhy = SkillWindowController.PressUpgrade(p);
            SkillWindowController.Select("fire_wave");
            int spKeep = Skills.Sp;
            Skills.Sp = 4;
            string shortWhy = SkillWindowController.PressUpgrade(p);
            var shortFacts = SkillTooltipController.Facts(Skills.Get("fire_wave"), p);
            Note("   the master skill at mastery 8: '" + capWhy + "'; with 4 points: '" + shortWhy + "' (the row marked: " + shortFacts[8].Short + ")");
            Check(capWhy.Contains("level 18") && Skills.RankOf("fire_cap") == 0 && shortWhy.Contains("skill points") && Skills.RankOf("fire_wave") == 0 && shortFacts[8].Short, "5: an upgrade went through that should not have");
            yield return Shot("p17_03_s_points_short", 3);
            Skills.Sp = spKeep;
            SkillWindowController.Select("twin");
            string upTwin = SkillWindowController.PressUpgrade(p);
            SkillWindowController.Select("fire_bolt");

            // ---- 11 (first half): nothing in the world answers under the window
            var cam = Camera.main;
            Ray ground = cam.ScreenPointToRay(new Vector3(Screen.width * 0.5f, Screen.height * 0.34f, 0f));
            bool barUnder = p.PressBar(Array.IndexOf(Skills.Bar, "fire_bolt")), clickUnder = p.ClickWorld(ground, true);
            bool controlsUnder = p.Controls;
            yield return Key(KeyCode.S);
            Check(!SkillWindowController.Open, "S did not close the window before the fight");

            // ---- 6: a level of a skill is a harder blow
            Rules.Steady = true;
            Monster foe = null;
            float waitFoe = Time.time;
            while ((foe = Foe()) == null && Time.time - waitFoe < 14f) yield return null;
            if (foe == null) Check(false, "6: no monster to strike");
            else
            {
                long[] got = new long[2], want = new long[2];
                long[] twinGot = new long[2], twinWant = new long[2];
                for (int round = 0; round < 2; round++)
                {
                    // the bolt: its first hit alone (the burning comes after)
                    foe = Foe() ?? foe;
                    Vector3 side = new Vector3(0.6f, 0f, -0.8f) * (8f + foe.Radius);
                    p.Place(G.OnGround(foe.transform.position + side), Quaternion.LookRotation(-side));
                    CameraRig.I.SetView(Quaternion.LookRotation(-side).eulerAngles.y + 55f, 30f, 14f);
                    p.Hp = p.Stat("maxHP");
                    p.Mp = p.Stat("maxMP");
                    Skills.ClearWaits();
                    Skills.GlobalReady = 0f;
                    p.Target = foe;
                    yield return null;
                    var s = CharStats.Of(p);
                    int lv = Skills.RankOf("fire_bolt");
                    want[round] = Rules.Mitigate(s.MAtk * (1f + (s.MagDmg + s.Elem("fire")) / 100f) * bolt.PowerAt(lv), foe.MDef * (1f - s.MagPen / 100f), p.Level - foe.Level);
                    long d0 = p.Rolled;
                    bool cast = p.PressBar(Array.IndexOf(Skills.Bar, "fire_bolt"));
                    yield return WaitFor(() => p.Rolled != d0, 6f);
                    got[round] = p.Rolled - d0;
                    Note("6  " + bolt.Name + " level " + lv + " from key " + (Array.IndexOf(Skills.Bar, "fire_bolt") + 1) + " (began " + cast + ") on " + foe.Title + ": " + got[round] + " (by the sheet " + want[round] + ")");
                    yield return WaitFor(() => !p.Busy, 4f);
                    // two cuts of the sword: Twin Cut is the jian's own skill
                    Hold(p, "jian");
                    foe = Foe() ?? foe;
                    side = new Vector3(0.6f, 0f, -0.8f) * (2.2f + foe.Radius);
                    p.Place(G.OnGround(foe.transform.position + side), Quaternion.LookRotation(-side));
                    Skills.ClearWaits();
                    Skills.GlobalReady = 0f;
                    p.Target = foe;
                    yield return null;
                    s = CharStats.Of(p);
                    int tl = Skills.RankOf("twin");
                    float def = foe.Def;
                    twinWant[round] = 2 * Rules.Mitigate(Arms.BlowAttack(s) * Skills.Get("twin").PowerAt(tl), s.Magical ? foe.MDef * (1f - s.MagPen / 100f) : def * (1f - s.PhysPen / 100f), p.Level - foe.Level);
                    d0 = p.Rolled;
                    bool cut = p.TryCast("twin");
                    yield return WaitFor(() => !p.Busy && p.Rolled != d0, 5f);
                    twinGot[round] = p.Rolled - d0;
                    Note("   Twin Cut level " + tl + " with a jian (began " + cut + "): " + twinGot[round] + " (by the sheet " + twinWant[round] + ")");
                    Hold(p, "sword");
                    p.Target = null;
                    if (round == 0)
                    {
                        // back to the window: one more level of each
                        p.Place(town, Quaternion.identity);
                        yield return Key(KeyCode.S);
                        SkillWindowController.Select("fire_bolt");
                        string a = SkillWindowController.PressUpgrade(p);
                        SkillWindowController.Select("twin");
                        string b = SkillWindowController.PressUpgrade(p);
                        yield return Key(KeyCode.S);
                        Note("   upgraded in the window: " + bolt.Name + " '" + a + "' -> " + Skills.RankOf("fire_bolt") + ", Twin Cut '" + b + "' -> " + Skills.RankOf("twin"));
                    }
                }
                Check(upTwin == "" && got[0] > 0 && got[1] > got[0] && got[0] == want[0] && got[1] == want[1], "6: a level of " + bolt.Name + " did not change the blow as the sheet says");
                Check(twinGot[1] > twinGot[0] && twinGot[0] == twinWant[0] && twinGot[1] == twinWant[1], "6: a level of Twin Cut did not change the blow as the sheet says");
            }

            // the bar: what lies on a key is what the key does
            {
                foe = Foe() ?? foe;
                Vector3 side = new Vector3(0.6f, 0f, -0.8f) * (2.2f + (foe != null ? foe.Radius : 0.5f));
                if (foe != null) p.Place(G.OnGround(foe.transform.position + side), Quaternion.LookRotation(-side));
                int at = Array.IndexOf(Skills.Bar, "fire_bolt"), tw = Array.IndexOf(Skills.Bar, "twin");
                bool put = SkillBarController.Put(4, "twin");
                bool swapped = SkillBarController.Put(tw < 0 ? 0 : tw, "fire_bolt");
                bool passiveOnBar = SkillBarController.Put(6, "fire_pass");
                Hold(p, "jian");
                Skills.ClearWaits();
                Skills.GlobalReady = 0f;
                p.Target = foe;
                p.Mp = p.Stat("maxMP");
                yield return null;
                bool key5 = p.PressBar(4);
                float used = Skills.SinceUsed("twin");
                yield return WaitFor(() => !p.Busy, 4f);
                Skills.GlobalReady = 0f;
                bool empty = p.PressBar(7);
                bool waits = p.PressBar(4);
                p.Mp = 0;
                Skills.ClearWaits();
                Skills.GlobalReady = 0f;
                bool dry = p.PressBar(4);
                p.Mp = p.Stat("maxMP");
                Note("   the bar: Twin Cut put on key 5 " + put + ", " + bolt.Name + " moved to key " + ((tw < 0 ? 0 : tw) + 1) + " " + swapped + " (it lay on " + (at + 1) + "), a passive on the bar " + passiveOnBar +
                     "; key 5 casts Twin Cut " + key5 + " (" + used.ToString("0.00") + " s ago), an empty key " + empty + ", while it waits " + waits + ", without mana " + dry + "; bar " + string.Join(",", Skills.Bar));
                Check(put && swapped && !passiveOnBar && key5 && used < 0.5f && !empty && !waits && !dry && Skills.Bar[4] == "twin", "the skill bar does not do what lies on it");
                p.Target = null;
                Hold(p, "sword");
            }
            Rules.Steady = false;
            p.Place(town, Quaternion.identity);
            CameraRig.I.SetView(20f, 22f, 9f);
            p.Hp = p.Stat("maxHP");
            p.Mp = p.Stat("maxMP");
            yield return Frames(3);

            // the window with a character that has learned something, and the bar under it
            yield return Key(KeyCode.S);
            SkillWindowController.SelectTab(0);
            yield return Shot("p17_04_s_mastery", 4);
            SkillWindowController.SelectTab(Skills.Masteries.FindIndex(m => m.Id == "weapon") + 1);
            SkillWindowController.Select("twin");
            yield return Shot("p17_05_s_weapon_tree", 3);
            SkillWindowController.SelectTab(Skills.Masteries.FindIndex(m => m.Id == "dragon") + 1);
            yield return Shot("p17_06_s_dragon_tree", 3);
            yield return Key(KeyCode.S);

            // ---- 7: C opens the Character window
            yield return Key(KeyCode.C);
            bool cOpen = CharacterWindowController.Open;
            yield return WaitFor(() => UIAnimationController.Shown("character") > 0.99f, 4f);
            yield return Frames(2);
            int filled = CharacterModelPreview.Filled();
            var atk = CharacterStatUI.Attack(p);
            var dfn = CharacterStatUI.Defense(p);
            var vit = CharacterStatUI.Vitality(p);
            var mov = CharacterStatUI.Movement(p);
            Note("7  C opens the Character window: open " + cOpen + ", drawn " + UIAnimationController.Shown("character").ToString("0.00") + ", the figure fills " + filled + " of " + 520 * 940 + " pixels, slots " +
                 EquipmentSlotController.Slots.Length);
            Note("   " + p.Title + ", level " + p.Level + ", exp " + p.Exp + "/" + p.Stat("expNext") + ", build " + (Skills.BuildOf(Skills.Build)?.Name ?? "none") + ", mastery " + (Skills.Main?.Name ?? "none") +
                 ", stat points " + CharStats.Free(p.Level) + ", skill points " + Skills.Sp);
            Note("   ATTACK: " + Rows(atk));
            Note("   DEFENSE: " + Rows(dfn));
            Note("   VITALITY: " + Rows(vit));
            Note("   MOVEMENT: " + Rows(mov));
            Check(cOpen && UIAnimationController.Shown("character") > 0.99f && CharacterModelPreview.Shown && filled > 20000, "7: C did not open the Character window with its figure");
            Check(EquipmentSlotController.Slots.Length == 13, "the Character window does not have 13 slots");
            Check(Has(atk, "Physical Attack", "Magical Attack", "Critical Rate", "Attack Speed", "Hit Rate", "Physical Penetration", "Magical Penetration") &&
                  Has(dfn, "Physical Defense", "Magical Defense", "Block Rate", "Parry Rate", "Evasion", "Fire Resistance", "Cold Resistance", "Lightning Resistance", "Poison Resistance") &&
                  Has(vit, "Max HP", "Current HP", "Max MP", "Current MP", "HP Regeneration", "MP Regeneration") && Has(mov, "Movement Speed", "Attack Range", "Cast Speed"), "a number is missing from the Character window");
            yield return Shot("p17_07_c_window", 3);

            // ---- 8: STR
            Rules.Steady = true;
            foe = Foe() ?? foe;
            long Strike(bool spell)
            {
                if (foe == null) return 0;
                foe.Hp = foe.MaxHp;
                long d0 = p.Rolled;
                if (spell) p.Spell(foe, 1f, "fire");
                else p.Blow(foe, 1f);
                long d = p.Rolled - d0;
                foe.Hp = foe.MaxHp;
                return d;
            }
            var s0 = CharStats.Of(p);
            int hp0 = s0.MaxHp, mp0 = s0.MaxMp, at0 = s0.Atk, ma0 = s0.MAtk, de0 = s0.Def, md0 = s0.MDef, free0 = CharStats.Free(p.Level);
            float pd0 = s0.PhysDmg, el0 = s0.Elem("fire");
            long blow0 = Strike(false), spell0 = Strike(true);
            p.Hp = p.Stat("maxHP") / 2;
            bool marked = StatAllocationController.Add(p, "str", 10);
            bool before = CharStats.Of(p).MaxHp == hp0 && CharStats.Str == 0;
            var pv = CharStats.Preview(p, StatAllocationController.PendStr, StatAllocationController.PendInt);
            var pl = new List<string>();
            foreach (var row in pv) pl.Add(row[0] + " " + row[1] + " > " + row[2]);
            yield return Shot("p17_08_c_str_marked", 3);
            string conf = StatAllocationController.Confirm(p);
            var s1 = CharStats.Of(p);
            long blow1 = Strike(false), spellSame = Strike(true);
            Note("8  STR +10: marked " + marked + " (nothing changes before Confirm: " + before + "); the preview: " + string.Join("; ", pl.ToArray()));
            Note("   Confirm '" + conf + "': life " + hp0 + " -> " + s1.MaxHp + " (now " + p.Hp + "), physical attack " + at0 + " -> " + s1.Atk + ", physical damage +" + pd0.ToString("0.0") + "% -> +" + s1.PhysDmg.ToString("0.0") +
                 "%, physical defence " + de0 + " -> " + s1.Def + "; a blow on " + (foe != null ? foe.Title : "?") + " " + blow0 + " -> " + blow1 + "; a spell " + spell0 + " -> " + spellSame + "; points left " + CharStats.Free(p.Level));
            Check(marked && before && conf == "" && s1.MaxHp == hp0 + 50 && s1.Atk == at0 + 22 && s1.Def == de0 + 5 && s1.MaxMp == mp0 && s1.MAtk == ma0 && blow1 > blow0 && spellSame == spell0 &&
                  CharStats.Free(p.Level) == free0 - 10 && p.Stat("maxHP") == s1.MaxHp && p.Stat("atk") == s1.Atk, "8: STR did not change life and physical attack");
            Check(Mathf.Abs(p.Hp - Mathf.RoundToInt(s1.MaxHp * 0.5f)) <= 1, "placing STR healed or hurt the character (" + p.Hp + " of " + s1.MaxHp + ")");

            // ---- 9: INT
            StatAllocationController.Add(p, "int", 10);
            string conf2 = StatAllocationController.Confirm(p);
            var s2 = CharStats.Of(p);
            long spell1 = Strike(true), blowSame = Strike(false);
            Note("9  INT +10 '" + conf2 + "': mana " + mp0 + " -> " + s2.MaxMp + ", magical attack " + ma0 + " -> " + s2.MAtk + ", fire damage +" + el0.ToString("0.0") + "% -> +" + s2.Elem("fire").ToString("0.0") +
                 "%, magical defence " + md0 + " -> " + s2.MDef + "; a spell " + spell0 + " -> " + spell1 + "; a blow " + blow1 + " -> " + blowSame + "; points left " + CharStats.Free(p.Level));
            Check(conf2 == "" && s2.MaxMp == mp0 + 100 && s2.MAtk == ma0 + 23 && s2.MDef == md0 + 12 && s2.Elem("fire") > el0 && s2.MaxHp == s1.MaxHp && s2.Atk == s1.Atk && spell1 > spell0 && blowSame == blow1 &&
                  CharStats.Free(p.Level) == free0 - 20 && p.Stat("maxMP") == s2.MaxMp && p.Stat("matk") == s2.MAtk, "9: INT did not change mana and magical attack");
            // more than there are cannot be marked; Reset is paid in gold and gives everything back exactly
            while (StatAllocationController.Add(p, "str", 5)) { }
            int many = StatAllocationController.PendStr, leftAll = StatAllocationController.Left(p);
            StatAllocationController.Clear();
            p.Gold = 100;
            string resetPoor = StatAllocationController.Reset(p);
            p.Gold = 60000;
            string reset = StatAllocationController.Reset(p);
            var s3 = CharStats.Of(p);
            Note("   every point marked: " + many + " (left " + leftAll + "); Reset with 100 gold '" + resetPoor + "'; with gold '" + reset + "' for " + (60000 - p.Gold) + ": life " + s3.MaxHp + ", mana " + s3.MaxMp +
                 ", attack " + s3.Atk + "/" + s3.MAtk + ", points " + CharStats.Free(p.Level));
            Check(many == free0 - 20 && leftAll == 0 && resetPoor != "" && reset == "" && 60000 - p.Gold == CharStats.ResetPrice(20) && s3.MaxHp == hp0 && s3.MaxMp == mp0 && s3.Atk == at0 && s3.MAtk == ma0 &&
                  s3.Def == de0 && s3.MDef == md0 && CharStats.Free(p.Level) == free0, "Reset did not bring the sheet back exactly");
            StatAllocationController.Add(p, "str", 30);
            StatAllocationController.Add(p, "int", 12);
            StatAllocationController.Confirm(p);
            Rules.Steady = false;
            p.Hp = p.Stat("maxHP");
            p.Mp = p.Stat("maxMP");

            // ---- 10: what is worn shows on the figure (it starts with empty hands)
            Hold(p, "");
            int bagBare = Items.Bag.Length - Items.FreeSlots();
            Time.timeScale = 0f;        // the figure holds still: only what is worn changes the picture
            yield return Frames(3);
            var pic0 = CharacterModelPreview.Pixels();
            yield return Frames(3);
            var pic0b = CharacterModelPreview.Pixels();
            SaveFigure(pic0b, "p17_fig_0_bare");
            int still = CharacterModelPreview.Differ(pic0, pic0b);
            string body0 = Wardrobe.Me != null ? Wardrobe.Me.Describe() : "";
            int atkBare = CharStats.Of(p).Atk, defBare = CharStats.Of(p).Def;
            int chest = Put(Gear("chest", "armor", 1)), blade = Put(Gear("weapon", "", 0, "shop/blade_2")), ear1 = Put(FirstFor("earring")), ear2 = Put(FirstFor("earring"));
            string w1 = EquipmentSlotController.Wear(p, chest);
            yield return Frames(4);
            var pic1 = CharacterModelPreview.Pixels();
            SaveFigure(pic1, "p17_fig_1_chest");
            string body1 = Wardrobe.Me != null ? Wardrobe.Me.Describe() : "";
            string w2 = EquipmentSlotController.Wear(p, blade);
            yield return Frames(4);
            var pic2 = CharacterModelPreview.Pixels();
            SaveFigure(pic2, "p17_fig_2_weapon");
            string body2 = Wardrobe.Me != null ? Wardrobe.Me.Describe() : "";
            string w3 = EquipmentSlotController.Wear(p, ear1), w4 = EquipmentSlotController.Wear(p, ear2);
            int atkWorn = CharStats.Of(p).Atk, defWorn = CharStats.Of(p).Def;
            int dChest = CharacterModelPreview.Differ(pic0b, pic1), dBlade = CharacterModelPreview.Differ(pic1, pic2);
            Time.timeScale = 1f;
            yield return Shot("p17_09_c_dressed", 4);
            Time.timeScale = 0f;
            Note("10 the figure standing still differs by " + still + " pixels from itself; with " + Items.Name(Items.Worn.TryGetValue("chest", out string ck) ? ck : "") + " on ('" + w1 + "') by " + dChest +
                 "; then with " + Items.Name(Items.Worn.TryGetValue("weapon", out string wk) ? wk : "") + " in hand ('" + w2 + "') by " + dBlade + "; two earrings '" + w3 + "' '" + w4 + "' in " +
                 (Items.Worn.ContainsKey("earring") ? "Accessory 1" : "-") + " and " + (Items.Worn.ContainsKey("earring2") ? "Accessory 2" : "-"));
            Note("   the body: " + body0 + "  ->  " + body1 + "  ->  " + body2 + "; attack " + atkBare + " -> " + atkWorn + ", defence " + defBare + " -> " + defWorn);
            Check(w1 == "" && w2 == "" && dChest > 1500 && dChest > still * 10 && dBlade > 300 && dBlade > still * 10 && body1 != body0 && body2 != body1 && atkWorn > atkBare && defWorn > defBare,
                  "10: what is worn does not show on the figure of the Character window");
            Check(w3 == "" && w4 == "" && Items.Worn.ContainsKey("earring") && Items.Worn.ContainsKey("earring2"), "the two accessory slots do not take two earrings");
            // taken off again: the figure and the numbers go back
            string t1 = EquipmentSlotController.TakeOff(p, "chest"), t2 = EquipmentSlotController.TakeOff(p, "weapon");
            EquipmentSlotController.TakeOff(p, "earring");
            EquipmentSlotController.TakeOff(p, "earring2");
            yield return Frames(4);
            var pic3 = CharacterModelPreview.Pixels();
            SaveFigure(pic3, "p17_fig_3_off_again");
            int back = CharacterModelPreview.Differ(pic0b, pic3);
            Note("   taken off ('" + t1 + "' '" + t2 + "'): the figure differs from the first by " + back + " pixels; attack " + CharStats.Of(p).Atk + ", defence " + CharStats.Of(p).Def + "; the bag holds " +
                 (Items.Bag.Length - Items.FreeSlots()) + " pieces");
            string body3 = Wardrobe.Me != null ? Wardrobe.Me.Describe() : "";
            Check(t1 == "" && t2 == "" && body3 == body0 && back < dChest / 4 && CharStats.Of(p).Atk == atkBare && CharStats.Of(p).Def == defBare && Items.Bag.Length - Items.FreeSlots() == bagBare + 4,
                  "taking the pieces off did not bring the figure and the numbers back");
            // the figure turns
            CharacterModelPreview.Rotate(90f);
            yield return Frames(3);
            int turned = CharacterModelPreview.Differ(pic3, CharacterModelPreview.Pixels());
            CharacterModelPreview.Rotate(-90f);
            Time.timeScale = 1f;
            Note("   turned by a quarter: " + turned + " pixels differ");
            Check(turned > 1500, "the figure does not turn");
            EquipmentSlotController.Wear(p, Array.FindIndex(Items.Bag, b => b != null && Items.TargetSlot(b.Key) == "chest"));
            EquipmentSlotController.Wear(p, Array.FindIndex(Items.Bag, b => b != null && Items.TargetSlot(b.Key) == "weapon"));
            yield return Frames(3);

            // ---- 11: the controls come back when the windows close
            bool cUnder = p.Controls, cBar = p.PressBar(4), cClick = p.ClickWorld(ground, true);
            yield return Key(KeyCode.C);
            bool cClosed = !CharacterWindowController.Open;
            yield return WaitFor(() => UIAnimationController.Shown("character") < 0.01f, 4f);
            bool previewOff = !CharacterModelPreview.Shown;
            ground = Camera.main.ScreenPointToRay(new Vector3(Screen.width * 0.5f, Screen.height * 0.34f, 0f));
            Vector3 from = p.transform.position;
            bool click = p.ClickWorld(ground, true);
            yield return Seconds(0.8f);
            float walked = Flat(p.transform.position - from);
            Skills.ClearWaits();
            Skills.GlobalReady = 0f;
            p.Mp = p.Stat("maxMP");
            bool barBack = p.PressBar(Array.IndexOf(Skills.Bar, "fire_body") >= 0 ? Array.IndexOf(Skills.Bar, "fire_body") : 4);
            Note("11 under the Skill window: controls " + controlsUnder + ", a key of the bar " + barUnder + ", a click on the world " + clickUnder + "; under the Character window: " + cUnder + ", " + cBar + ", " + cClick +
                 "; both closed (C closed " + cClosed + ", its camera off " + previewOff + "): controls " + p.Controls + ", a click walks " + click + " (" + walked.ToString("0.0") + " m), any window open " + MMORPGWindowManager.AnyOpen);
            Check(!controlsUnder && !barUnder && !clickUnder && !cUnder && !cBar && !cClick, "11: the world answered under a window");
            Check(cClosed && previewOff && p.Controls && click && walked > 0.3f && !MMORPGWindowManager.AnyOpen, "11: the controls did not come back");
            p.Place(town, Quaternion.identity);
            p.ClearBuffs();
            yield return Frames(2);

            // ---- 12: Esc among the windows
            string esc = "";
            bool escOk = true;
            void Step(string what, bool ok)
            {
                esc += what + (ok ? "" : " (WRONG)") + "; ";
                if (!ok) escOk = false;
            }
            yield return Key(KeyCode.S);
            yield return Key(KeyCode.C);
            Step("S then C: the Character window takes the Skill window's place", CharacterWindowController.Open && !SkillWindowController.Open);
            yield return Key(KeyCode.I);
            Step("I beside C: both open", CharacterWindowController.Open && BagUi.BagOpen);
            yield return Shot("p17_10_c_with_bag", 3);
            yield return Key(KeyCode.Escape);
            Step("Esc closes the Character window first", !CharacterWindowController.Open && BagUi.BagOpen && !MMORPGWindowManager.MenuOpen);
            yield return Key(KeyCode.Escape);
            Step("Esc closes the bag", !BagUi.BagOpen && !MMORPGWindowManager.AnyOpen);
            yield return Key(KeyCode.S);
            yield return Key(KeyCode.M);
            Step("M over S: the map above the Skill window", Hud.I.MapOpen && SkillWindowController.Open);
            yield return Key(KeyCode.Escape);
            Step("Esc closes the map, the Skill window stays", !Hud.I.MapOpen && SkillWindowController.Open);
            yield return Key(KeyCode.K);
            Step("K: the quest log takes the Skill window's place", QuestUi.LogOpen && !SkillWindowController.Open);
            yield return Key(KeyCode.P);
            Step("P: the pets take the quest log's place", PetUi.Open && !QuestUi.LogOpen);
            yield return Key(KeyCode.O);
            Step("O: the look window", LookUi.Open && !PetUi.Open);
            yield return Key(KeyCode.A);
            Step("A: alchemy, with the bag beside it", AlchemyUi.Open && BagUi.BagOpen && !LookUi.Open);
            yield return Key(KeyCode.Escape);
            Step("Esc closes alchemy", !AlchemyUi.Open && BagUi.BagOpen);
            yield return Key(KeyCode.Escape);
            Step("Esc closes the bag it opened", !MMORPGWindowManager.AnyOpen);
            p.Target = foe;
            yield return Key(KeyCode.Escape);
            Step("Esc with an enemy targeted lets go of it, no menu", p.Target == null && !MMORPGWindowManager.MenuOpen);
            yield return Key(KeyCode.Escape);
            Step("Esc with nothing open: the game menu", MMORPGWindowManager.MenuOpen && !p.Controls);
            yield return Shot("p17_11_menu", 3);
            yield return Key(KeyCode.S);
            Step("S under the menu does nothing", MMORPGWindowManager.MenuOpen && !SkillWindowController.Open);
            yield return Key(KeyCode.Escape);
            Step("Esc closes the menu", !MMORPGWindowManager.MenuOpen && p.Controls);
            Note("12 " + esc);
            Check(escOk, "12: Esc or a window key clashed with another window");
            MMORPGWindowManager.CloseAll();

            // the file keeps all of it
            string json = Save.ToJson(p);
            string state = SkillState();
            Skills.Fresh(1);
            CharStats.Str = CharStats.Int = 0;
            Save.Apply(p, json);
            Note("the file: " + state + "; the same after reading back: " + (SkillState() == state && Save.ToJson(p) == json));
            Check(SkillState() == state && Save.ToJson(p) == json, "the file did not keep the windows' work");

            // as the walk found things
            Save.Apply(p, keep);
            Skills.Fresh(20);
            CharStats.Str = CharStats.Int = 0;
            StatAllocationController.Clear();
            p.Level = 20;
            p.Gold = 5000;
            p.HoldBlows = false;
            p.Hp = p.Stat("maxHP");
            p.Mp = p.Stat("maxMP");
        }

        /// <summary>The Character window's figure, as its camera drew it, saved as a picture.</summary>
        void SaveFigure(Color32[] px, string name)
        {
            var rt = CharacterModelPreview.Picture;
            if (rt == null || px == null || px.Length != rt.width * rt.height) return;
            var t = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
            t.SetPixels32(px);
            t.Apply();
            File.WriteAllBytes(Path.Combine(dir, name + ".png"), t.EncodeToPNG());
            Destroy(t);
        }

        /// <summary>The lowest piece that goes into a slot (whatever its kind).</summary>
        static string FirstFor(string slot)
        {
            string best = "";
            int low = int.MaxValue;
            foreach (var kv in J.D(J.Get(Items.Data, "items")))
            {
                object it = kv.Value;
                if (J.S(it, "kind") != "equip" || J.S(it, "slot") != slot || !Items.CanUseClass(it)) continue;
                int level = J.I(it, "level", 1);
                if (level < low || (level == low && string.CompareOrdinal(kv.Key, best) < 0))
                {
                    low = level;
                    best = kv.Key;
                }
            }
            return best;
        }

        /// <summary>The first (lowest) piece of equipment that fits: a slot, and an armour set or a held model.</summary>
        static string Gear(string slot, string cat, int band, string model = "")
        {
            string best = "";
            int low = int.MaxValue;
            foreach (var kv in J.D(J.Get(Items.Data, "items")))
            {
                object it = kv.Value;
                if (J.S(it, "kind") != "equip" || J.S(it, "slot") != slot || !Items.CanUseClass(it)) continue;
                if (model != "" ? J.S(it, "model") != model : (J.S(it, "category") != cat || J.I(it, "band", 0) != band)) continue;
                int level = J.I(it, "level", 1);
                if (level < low || (level == low && string.CompareOrdinal(kv.Key, best) < 0))
                {
                    low = level;
                    best = kv.Key;
                }
            }
            return best;
        }

        static int Put(string key, int plus = 0)
        {
            int i = System.Array.IndexOf(Items.Bag, null);
            Items.Bag[i] = new Stack(key, 1, plus);
            Items.Version++;
            return i;
        }

        static Alchemy.Result Try(string tab, int idx, string main, float r0, float r1, params string[] extra)
        {
            var req = new Alchemy.Request { Tab = tab, Idx = idx, Main = main };
            req.Extra.AddRange(extra);
            return Alchemy.Resolve(req, r0, r1);
        }

        static string Opts(Stack e)
        {
            if (e == null || e.Opts == null) return "{}";
            var o = new List<string>();
            foreach (var kv in e.Opts) o.Add(kv.Key + " " + kv.Value);
            return "{" + string.Join(", ", o.ToArray()) + "}";
        }

        /// <summary>
        /// Alchemy and what the character wears: the rules with fixed rolls
        /// (success, keep, drop, destroy, every helper stone, magic and attribute
        /// stones), what they do to the numbers, the glows +1 .. +10, the armour
        /// sets on the body, the window, the file.
        /// </summary>
        IEnumerator AlchemyWalk(Player p)
        {
            Hud.I.CloseTeleport();
            SkillUi.Open = false;
            BagUi.CloseShop();
            p.ClearBuffs();
            p.Target = null;
            p.Level = 24;
            p.Gold = 500000;
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = null;
            foreach (string slot in new List<string>(Items.Worn.Keys)) Items.SetWorn(slot, null);
            foreach (var kv in J.D(J.Get(Items.Data, "default_equip"))) Items.SetWorn(kv.Key, new Stack(J.S(kv.Value), 1));
            Items.Version++;
            p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
            yield return null;
            yield return null;
            var wd = Wardrobe.Me;
            if (wd == null)
            {
                Note("wardrobe: MISSING (the world file has none)");
                errors++;
                yield break;
            }
            Note("dressed (default): " + wd.Describe());

            // the settings as the window shows them
            int blade = Put(Gear("weapon", "", 0, "shop/blade_2"));
            Stack sword = Items.Bag[blade];
            foreach (var kv in J.D(J.Get(Alchemy.Cfg, "boosters"))) Items.Add(kv.Key, 20);
            foreach (string tab in Alchemy.Tabs)
                foreach (string k in Alchemy.MainsFor(tab)) Items.Add(k, 40);
            string rates = "", fails = "";
            for (int plus = 0; plus < Alchemy.MaxPlus; plus++)
            {
                sword.Plus = plus;
                var pv = Alchemy.Look(new Alchemy.Request { Tab = "elixir", Idx = blade, Main = "weapon_elixir" });
                rates += (plus > 0 ? " " : "") + pv.Rate.ToString("0");
                string kind = Alchemy.FailOutcome(plus + 1, new Dictionary<string, object>(), out int levels);
                fails += (plus > 0 ? " " : "") + (kind == "drop" ? "-" + levels : kind);
            }
            sword.Plus = 0;
            Note("alchemy: chance for +1..+10: " + rates + "; a failure: " + fails);
            Note("  refusals: no piece '" + Alchemy.Check(new Alchemy.Request { Tab = "elixir", Idx = -1, Main = "weapon_elixir" }) + "'; armour elixir on a sword '" +
                 Alchemy.Check(new Alchemy.Request { Tab = "elixir", Idx = blade, Main = "protector_elixir" }) + "'; no material '" +
                 Alchemy.Check(new Alchemy.Request { Tab = "elixir", Idx = blade }) + "'");

            // enhancement with fixed rolls
            int elixirs = Items.Count("weapon_elixir");
            string steps = "";
            for (int i = 0; i < 3; i++) steps += " +" + Try("elixir", blade, "weapon_elixir", 0f, 0f).PlusTo;
            var keep = Try("elixir", blade, "weapon_elixir", 0.999f, 0f);                         // at +3: a failure costs a level
            steps += " fail>+" + keep.PlusTo + "(" + keep.Outcome + ")";
            var astral = Try("elixir", blade, "weapon_elixir", 0.999f, 0f, "astral_stone");
            steps += " fail+astral>+" + astral.PlusTo + "(" + astral.Outcome + ")";
            var guard = Try("elixir", blade, "weapon_elixir", 0.999f, 0f, "protection_stone");
            steps += " fail+protection>+" + guard.PlusTo + "(" + guard.Outcome + ")";
            int before = Items.Count("weapon_elixir");
            var stab = Try("elixir", blade, "weapon_elixir", 0.999f, 0f, "enhancement_stabilizer", "protection_stone");
            steps += " fail+stabilizer: elixirs " + before + ">" + Items.Count("weapon_elixir");
            var lucky = Alchemy.Look(new Alchemy.Request { Tab = "elixir", Idx = blade, Main = "weapon_elixir", Extra = new List<string> { "lucky_stone" } });
            steps += "; lucky chance " + Alchemy.Look(new Alchemy.Request { Tab = "elixir", Idx = blade, Main = "weapon_elixir" }).Rate.ToString("0") + ">" + lucky.Rate.ToString("0");
            Note("  sword:" + steps + "; elixirs used " + (elixirs - Items.Count("weapon_elixir")));
            while (sword.Plus < 8) Try("elixir", blade, "weapon_elixir", 0f, 0f);
            var immortal = Try("elixir", blade, "weapon_elixir", 0.999f, 0f, "immortal_stone");
            string high = "at +8 fail+immortal>+" + immortal.PlusTo + "(" + immortal.Outcome + ")";
            while (sword.Plus < 8) Try("elixir", blade, "weapon_elixir", 0f, 0f);
            high += "; protection at +8 '" + Alchemy.Check(new Alchemy.Request { Tab = "elixir", Idx = blade, Main = "weapon_elixir", Extra = new List<string> { "protection_stone" } }) + "'";
            int spare = Put(Gear("weapon", "", 0, "shop/blade_1"), 8);
            var broken = Try("elixir", spare, "weapon_elixir", 0.999f, 0f);
            high += "; a spare blade at +8 fails bare: destroyed " + broken.Destroyed + ", slot empty " + (Items.Bag[spare] == null) + " ('" + broken.Msg + "')";
            while (sword.Plus < 10) Try("elixir", blade, "weapon_elixir", 0f, 0f);
            high += "; then +" + sword.Plus + ", once more '" + Alchemy.Check(new Alchemy.Request { Tab = "elixir", Idx = blade, Main = "weapon_elixir" }) + "'";
            Note("  " + high);

            // what +10 is worth, worn
            int atk0 = p.Stat("atk");
            string plain = Items.Worn["weapon"];
            p.UseBagSlot(blade);
            yield return null;
            int baseAtk = J.I(J.Get(Items.Item(sword.Key), "stats"), "atk");
            Note("  worn: " + Items.Title(Items.Worn["weapon"], Items.PlusOf("weapon")) + " (base attack " + baseAtk + ", +" + Mathf.RoundToInt(baseAtk * 0.8f) + " from +10); attack " + atk0 +
                 " with " + Items.Name(plain) + " -> " + p.Stat("atk") + "; glow '" + Wardrobe.GlowName(10) + "', shells " + (wd.Main != null ? wd.Main.GetComponentsInChildren<MeshRenderer>().Length : 0) +
                 ", light " + (wd.Main != null && wd.Main.GetComponentInChildren<Light>() != null) + ", sparks " + (wd.Main != null && wd.Main.GetComponentInChildren<ParticleSystem>() != null));

            // magic stones (in the bag again: alchemy works on what lies there)
            Items.Unequip("weapon", p.Level, -1);
            blade = System.Array.FindIndex(Items.Bag, e => e != null && e.Plus == 10);
            sword = Items.Bag[blade];
            var m1 = Try("magic", blade, "stone_patk", 0f, 0.999f);
            var m2 = Try("magic", blade, "stone_patk", 0.999f, 0f);
            var m3 = Try("magic", blade, "stone_crit", 0f, 0f, "advanced_alchemy_stone");
            string wrong = Alchemy.Check(new Alchemy.Request { Tab = "magic", Idx = blade, Main = "stone_pdef" });
            int tries = 0;
            while (Alchemy.Check(new Alchemy.Request { Tab = "magic", Idx = blade, Main = "stone_patk" }) == "" && tries++ < 30) Try("magic", blade, "stone_patk", 0f, 0.999f);
            Note("  magic stones: attack stone took " + m1.Success + " (+" + m1.Value + "), a failed one '" + m2.Msg + "', critical with the advanced stone +" + m3.Value + "; defence stone on a sword '" + wrong +
                 "'; filled to the limit after " + tries + " more: '" + Alchemy.Check(new Alchemy.Request { Tab = "magic", Idx = blade, Main = "stone_patk" }) + "' " + Opts(sword));

            // attribute stones
            var a1 = Try("attr", blade, "attr_fire", 0f, 0.5f);
            string clash = Alchemy.Check(new Alchemy.Request { Tab = "attr", Idx = blade, Main = "attr_ice" });
            var a2 = Try("attr", blade, "attr_ice", 0f, 0.5f, "elemental_stone");
            Note("  attribute stones: fire '" + a1.Msg + "'; ice over fire '" + clash + "'; with the elemental stone '" + a2.Msg + "' " + Opts(sword) + ", element " + Alchemy.ElementOf(sword.Opts));
            float crit0 = p.StatF("crit");
            p.UseBagSlot(blade);
            yield return null;
            Monster dummy = null;
            foreach (var m in Monster.All)
                if (m.Alive && (dummy == null || m.MaxHp > dummy.MaxHp)) dummy = m;
            if (dummy != null)
            {
                dummy.Hp = dummy.MaxHp;
                p.HoldBlows = true;
                long d0 = p.Dealt;
                int floats = Hud.I.FloatCount;
                p.Blow(dummy, 1f, true);
                Note("  worn with its stones: attack " + p.Stat("atk") + ", critical " + (crit0 * 100f).ToString("0.#") + "% -> " + (p.StatF("crit") * 100f).ToString("0.#") + "%, frost share " + Items.Bonus("el_ice") +
                     "%; one blow on " + dummy.Title + ": " + (p.Dealt - d0) + " in " + (Hud.I.FloatCount - floats) + " numbers (the blow and the frost)");
                dummy.Hp = dummy.MaxHp;
                p.HoldBlows = false;
            }

            // armour: a stone and an element on a breastplate, an accessory elixir on a ring
            int chest = Put(Gear("chest", "armor", 1));
            var c1 = Try("elixir", chest, "protector_elixir", 0f, 0f);
            var c2 = Try("magic", chest, "stone_pdef", 0f, 0.999f);
            var c3 = Try("attr", chest, "attr_fire", 0f, 0.999f);
            int def0 = p.Stat("def"), hp0 = p.Stat("maxHP");
            string chestKey = Items.Bag[chest].Key, chestOpts = Opts(Items.Bag[chest]);
            p.UseBagSlot(chest);
            Note("  armour: " + Items.Title(chestKey, 1) + " " + chestOpts + " ('" + c3.Msg + "'); defence " + def0 + " -> " + p.Stat("def") + ", life " + hp0 + " -> " + p.Stat("maxHP") +
                 " (a plain one gives pdef " + J.I(J.Get(Items.Item(chestKey), "stats"), "pdef") + ", hp " + J.I(J.Get(Items.Item(chestKey), "stats"), "hp") + ")");

            // the file keeps all of it; an older file has none of it
            string json = Save.ToJson(p);
            string wornNow = Items.Title(Items.Worn["weapon"], Items.PlusOf("weapon"));
            Items.SetWorn("weapon", null);
            Items.Version++;
            Save.Apply(p, json);
            Note("save with alchemy: " + json.Length + " characters, the same after reading back: " + (Save.ToJson(p) == json) + ", weapon " + wornNow + " = " + Items.Title(Items.Worn["weapon"], Items.PlusOf("weapon")) +
                 " " + Opts(Items.WornPiece("weapon")));
            Save.Apply(p, "{\"v\":2,\"level\":24,\"exp\":0,\"gold\":1000,\"worn\":{\"weapon\":\"" + Items.Worn["weapon"] + "\"},\"bag\":[[\"" + chestKey + "\",1]],\"skills\":{},\"bar\":[]}");
            Note("an older file: weapon +" + Items.PlusOf("weapon") + " " + Opts(Items.WornPiece("weapon")) + ", bag piece +" + Items.Bag[0].Plus);
            Save.Apply(p, json);
            int g0 = p.Gold;
            Items.Unequip("weapon", p.Level, -1);
            int si = System.Array.FindIndex(Items.Bag, e => e != null && e.Plus == 10);
            bool sold = Economy.Sell(p, si, out string sm);
            bool back = Economy.BuyBack(p, 0, out string bm);
            si = System.Array.FindIndex(Items.Bag, e => e != null && e.Plus == 10);
            Note("sold and bought back: '" + sm + "' " + sold + ", '" + bm + "' " + back + ", it is still +" + (si >= 0 ? Items.Bag[si].Plus + " " + Opts(Items.Bag[si]) : "LOST") + ", gold " + g0 + " -> " + p.Gold);
            if (si >= 0) p.UseBagSlot(si);

            // pictures: the glows side by side, then the body in each armour set
            p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
            Hud.I.Hidden = true;
            var rack = new GameObject("GlowRack");
            int shells = 0;
            for (int plus = 0; plus <= 10; plus++)
            {
                Vector3 at = p.transform.position + p.transform.right * ((5 - plus) * 0.42f) + p.transform.forward * 1.6f + Vector3.up * 1.05f;
                var piece = Wardrobe.Piece(plus <= 3 ? "shop/blade_1" : plus <= 7 ? "shop/blade_2" : "shop/blade_3", plus, rack.transform, false);
                if (piece == null) continue;
                piece.transform.position = at;
                piece.transform.rotation = p.transform.rotation;
                shells += piece.GetComponentsInChildren<MeshRenderer>().Length;
            }
            Note("glow rack: blades +0 .. +10 left to right, " + rack.transform.childCount + " pieces, " + shells + " renderers");
            CameraRig.I.SetView(p.transform.eulerAngles.y + 180f, 4f, 4.4f);
            yield return Shot("40_glow_rack", 20);
            Destroy(rack);
            CameraRig.I.SetView(p.transform.eulerAngles.y + 205f, 6f, 2.5f);
            yield return Shot("41_worn_plus10", 14);
            CameraRig.I.SetView(p.transform.eulerAngles.y + 205f, 8f, 3.6f);
            foreach (string set in new[] { "armor/0", "armor/2", "protector/1", "garment/2" })
            {
                string cat = set.Split('/')[0];
                int band = int.Parse(set.Split('/')[1]);
                int worn = 0;
                foreach (string slot in new[] { "head", "shoulders", "chest", "legs", "hands", "feet" })
                {
                    string k = Gear(slot, cat, band);
                    if (k == "") continue;
                    int i = Put(k);
                    if (Items.EquipFrom(i, p.Level, slot) == "") worn++;
                    if (Items.Bag[i] != null) Items.Bag[i] = null;       // what it replaced is not kept
                }
                int ws = Put(Gear("shield", "", 0, band == 0 ? "shop/shield_round_1" : band == 1 ? "shop/shield_round_2" : "shop/shield_round_3"), band * 3);
                Items.EquipFrom(ws, p.Level, "shield");
                Items.Bag[ws] = null;
                Items.Version++;
                p.EquipmentChanged();
                yield return null;
                yield return null;
                Note("set " + set + ": " + worn + " pieces worn -> " + wd.Describe());
                yield return Shot("42_set_" + cat + "_" + band, 12);
            }
            Hud.I.Hidden = false;

            // the window, at the alchemist's stall
            Person keeper = null;
            foreach (var n in Person.All)
                if (keeper == null && Economy.IsAlchemist(n.Shop)) keeper = n;
            if (keeper == null)
            {
                Note("no alchemist found");
                errors++;
                yield break;
            }
            p.Place(G.OnGround(keeper.transform.position + keeper.transform.forward * 2.6f), Quaternion.LookRotation(-keeper.transform.forward));
            CameraRig.I.SetView(keeper.transform.eulerAngles.y + 180f, 16f, 7f);
            int stones = Items.Count("lucky_stone");
            var shopTabs = Economy.Tabs(keeper.Shop);
            bool bought = Economy.Buy(p, keeper.Shop, "lucky_stone", 1, out string buyMsg);
            Note("alchemist (" + keeper.name + "): " + shopTabs.Count + " tabs; " + buyMsg + " ok " + bought + ", lucky stones " + stones + " -> " + Items.Count("lucky_stone"));
            BagUi.OpenShop(keeper);
            AlchemyUi.Show(true);
            int six = Put(Gear("weapon", "", 0, "shop/blade_3"), 6);
            bool o1 = AlchemyUi.Offer(six), o2 = AlchemyUi.Offer(Items.FirstOf("weapon_elixir")), o3 = AlchemyUi.Offer(Items.FirstOf("lucky_stone")), o4 = AlchemyUi.Offer(Items.FirstOf("immortal_stone"));
            bool o5 = AlchemyUi.Offer(Items.FirstOf("hpPotion"));
            var look = Alchemy.Look(AlchemyUi.Request());
            Note("window: piece " + o1 + ", elixir " + o2 + ", lucky " + o3 + ", immortal " + o4 + ", a potion " + o5 + "; tab " + AlchemyUi.Tab + ", chance " + look.Rate.ToString("0") + "%, '" + look.Fail + "'");
            yield return Shot("43_alchemy_window", 10);
            int e0 = Items.Count("weapon_elixir");
            bool began = AlchemyUi.Begin();
            yield return Shot("44_alchemy_working", 1);
            float w0 = Time.unscaledTime;
            while (AlchemyUi.Busy && Time.unscaledTime - w0 < 20f) yield return null;
            var res = AlchemyUi.Last;
            Note("  began " + began + ", worked " + (Time.unscaledTime - w0).ToString("0.0") + " s after the picture; rolled " + (res != null ? res.Roll.ToString("0.0") + " against " + res.Rate.ToString("0") + ": '" + res.Msg + "'" : "NOTHING") +
                 "; elixirs " + e0 + " -> " + Items.Count("weapon_elixir"));
            if (res == null) errors++;
            yield return Shot("45_alchemy_result", 10);
            AlchemyUi.SetTab("attr");
            AlchemyUi.Offer(Items.FirstOf("attr_light"));
            yield return Shot("46_alchemy_attribute", 8);
            AlchemyUi.Show(false);
            BagUi.CloseShop();
            BagUi.BagOpen = false;
        }

        IEnumerator WaitFor(System.Func<bool> done, float seconds)
        {
            float t0 = Time.unscaledTime;
            while (!done() && Time.unscaledTime - t0 < seconds) yield return null;
        }

        static float Flat(Vector3 d)
        {
            d.y = 0f;
            return d.magnitude;
        }

        /// <summary>
        /// The preset characters on CHARACTER CUSTOMIZE (a real game server at
        /// `where`, host:port, with a data folder of its own): a new account, the
        /// design screen, every preset of both bodies at the face and two of each
        /// whole; each must show its face (blend shape), its face texture and its
        /// hairstyle with its facial hair. Nothing is made: Cancel, and out.
        /// </summary>
        IEnumerator PresetsWalk(Player p, string where)
        {
            Note("PRESETS (" + where + ")");
            string host = where;
            int port = 24600;
            int colon = where.LastIndexOf(':');
            if (colon > 0)
            {
                host = where.Substring(0, colon);
                int.TryParse(where.Substring(colon + 1), out port);
            }
            LoginUi.Open = true;
            LoginUi.Registering = false;
            LoginUi.ServerText = host + ":" + port;
            yield return WaitFor(() => LoginUi.Showing == LoginUi.Page.Connect, 6f);
            var rnd = new System.Random();
            string user = "unity_" + rnd.Next(100000, 999999), secret = Guid.NewGuid().ToString("N");
            LoginUi.UserText = user;
            LoginUi.TypePassword(secret);
            LoginUi.PressConnect();
            yield return WaitFor(() => (Online.At == Online.Step.Login && Online.Note != "") || Online.At == Online.Step.Off || Online.At == Online.Step.Chars, 30f);
            yield return Frames(3);
            Check(Online.At == Online.Step.Chars && !Online.Local, "no game server answered at " + where + ": " + Online.Note);
            if (Online.At != Online.Step.Chars || Online.Local)
            {
                Online.Close();
                TestHero.End(p);
                TestHero.Forget(user);
                LoginUi.TypePassword("");
                LoginUi.Open = false;
                yield break;
            }
            yield return WaitFor(() => LoginUi.Showing == LoginUi.Page.Select, 6f);
            LoginUi.PressCreate();
            yield return WaitFor(() => LoginUi.Showing == LoginUi.Page.Design, 6f);
            Check(LoginUi.Showing == LoginUi.Page.Design && Stage.I.Showing == Stage.View.Design, "Create did not open the design screen");
            for (int g = 0; g < 2 && LoginUi.Showing == LoginUi.Page.Design; g++)
            {
                int n = Physique.Count(g);
                Check(n == 8, (g == 0 ? "men" : "women") + ": " + n + " presets, not 8");
                for (int i = 0; i < n; i++)
                {
                    LoginUi.ChoosePreset(g, i);
                    Stage.I.Turn = 0f;
                    Stage.I.Near = true;
                    yield return Seconds(1.2f);
                    var pr = Physique.Get(g, i);
                    string head = Stage.I.HeadOf(-1);
                    Note("  " + (g == 0 ? "man" : "woman") + " " + (i + 1) + " " + pr.Name + ": " + head + "  (" + Stage.I.Describe(-1) + ")");
                    string[] part = head.Split('|');
                    var hairs = new List<string>(part[0].Trim().Split(' '));
                    var want = new List<string> { pr.HairName };
                    if (pr.FacialHair != "") want.Add(pr.FacialHair);
                    want.Sort(StringComparer.Ordinal);
                    Check(string.Join(" ", hairs.ToArray()) == string.Join(" ", want.ToArray()), pr.Name + " shows the hair " + part[0].Trim() + ", not " + string.Join(" ", want.ToArray()));
                    Check(part.Length > 2 && part[1].Contains(pr.Face) && !part[1].Contains(","), pr.Name + " does not show its face " + pr.Face + " alone: " + (part.Length > 1 ? part[1] : ""));
                    Check(part.Length > 2 && pr.FaceTex != "" && part[2].Trim() == System.IO.Path.GetFileNameWithoutExtension(pr.FaceTex), pr.Name + " has the head texture " + (part.Length > 2 ? part[2] : "") + ", not " + pr.FaceTex);
                    yield return Shot("98_preset_" + (g == 0 ? "m" : "f") + (i + 1) + "_face", 3);
                    if (i == 0 || i == 5)
                    {
                        Stage.I.Near = false;
                        Stage.I.Turn = i == 0 ? 0f : -30f;
                        yield return Seconds(1.2f);
                        yield return Shot("98_preset_" + (g == 0 ? "m" : "f") + (i + 1) + "_whole", 3);
                    }
                }
            }
            LoginUi.PressCancel();
            yield return Frames(4);
            Online.Close();
            yield return WaitFor(() => LoginUi.Showing == LoginUi.Page.Connect, 6f);
            LoginUi.TypePassword("");
            LoginUi.Open = false;
            Check(!LoginUi.HoldsPassword, "the password is still held after the walk");
        }

        /// <summary>
        /// On a real game server (the Godot server of pc/, started beside this
        /// test with its own data folder; `where` is host:port): a new account,
        /// a character, the shared world with a second client in it, the
        /// server's monsters and a fight the server decides, and back out.
        /// </summary>
        IEnumerator NetWalk(Player p, string where)
        {
            Note("ONLINE (" + where + ")");
            string host = where;
            int port = 24600;
            int colon = where.LastIndexOf(':');
            if (colon > 0)
            {
                host = where.Substring(0, colon);
                int.TryParse(where.Substring(colon + 1), out port);
            }
            int gold0 = p.Gold, level0 = p.Level, gender0 = Looks.Gender;
            string title0 = p.Title, weapon0 = Items.Worn.TryGetValue("weapon", out string w0) ? w0 : "";
            Vector3 home0 = p.transform.position;
            CameraRig.I.SetView(p.transform.eulerAngles.y + 160f, 14f, 7f);
            // CONNECT: the story film behind the logo and the fields
            LoginUi.Open = true;
            LoginUi.Registering = false;
            LoginUi.ServerText = host + ":" + port;
            yield return WaitFor(() => LoginUi.Showing == LoginUi.Page.Connect, 6f);
            Check(LoginUi.Showing == LoginUi.Page.Connect && Stage.I != null && Stage.I.Showing == Stage.View.City && CameraRig.Free, "the connect screen did not open");
            yield return WaitFor(() => StoryFilm.Showing || StoryFilm.Failed, 40f);
            Check(StoryFilm.Showing, "the story film does not play behind the connect screen: " + StoryFilm.Why);
            if (StoryFilm.Showing)
            {
                long f0 = StoryFilm.Frames;
                double at0 = StoryFilm.Time;
                yield return WaitFor(() => StoryFilm.Frames > f0 + 3, 30f);
                Note("  the film: " + StoryFilm.Picture.width + " x " + StoryFilm.Picture.height + ", " + StoryFilm.Length.ToString("0.0") + " s long, at " + at0.ToString("0.0") + " -> " + StoryFilm.Time.ToString("0.0")
                    + " s, " + StoryFilm.Frames + " frames shown, caption '" + StoryFilm.CaptionAt(StoryFilm.Time, out _) + "'");
                Check(StoryFilm.Frames > f0 + 3 && StoryFilm.Time != at0, "the film stands still");
                Check(StoryFilm.Length > 20.0, "the film is only " + StoryFilm.Length.ToString("0.0") + " s long");
            }
            yield return Shot("96_net_connect", 3);
            var rnd = new System.Random();
            string user = "unity_" + rnd.Next(100000, 999999), secret = Guid.NewGuid().ToString("N");
            LoginUi.UserText = user;
            LoginUi.TypePassword(secret);
            LoginUi.ServerText = host + ":none";
            LoginUi.PressConnect();
            Check(LoginUi.LocalNote != "" && Online.At == Online.Step.Off, "a server address with a bad port was taken");
            LoginUi.ServerText = host + ":" + port;
            yield return Shot("96_net_login", 3);
            // ID and password are all there is: an ID the server does not know is made an account by its first login
            LoginUi.PressConnect();
            yield return WaitFor(() => (Online.At == Online.Step.Login && Online.Note != "") || Online.At == Online.Step.Off || Online.At == Online.Step.Chars, 30f);
            yield return Frames(3);
            Check(Online.At != Online.Step.Off && !Online.Local, "no game server answered at " + where + ": " + Online.Note);
            if (Online.At == Online.Step.Off || Online.Local)
            {
                // with nobody listening the profile on this computer opened instead: put everything back
                Online.Close();
                TestHero.End(p);
                TestHero.Forget(user);
                LoginUi.TypePassword("");
                LoginUi.Open = false;
                yield break;
            }
            Check(Online.At == Online.Step.Chars && Online.User == user && Online.NewAccount && Online.Roster.Count == 0, "the first login of a new ID did not make its account: " + Online.Note);
            Check(!LoginUi.HoldsPassword, "the password is still held after the login was sent");
            if (Online.At != Online.Step.Chars)
            {
                Online.Close();
                LoginUi.Open = false;
                yield break;
            }
            // the account now stands: another password is refused (and makes nothing), the right one comes in
            Online.Close();
            yield return WaitFor(() => LoginUi.Showing == LoginUi.Page.Connect, 6f);
            LoginUi.TypePassword(secret + "x");
            LoginUi.PressConnect();
            yield return WaitFor(() => (Online.At == Online.Step.Login && Online.Note != "") || Online.At == Online.Step.Off || Online.At == Online.Step.Chars, 30f);
            Check(Online.At == Online.Step.Login && Online.Note != "" && Online.User == "", "a wrong password was not refused");
            Note("  a wrong password is told: '" + Online.Note + "'");
            yield return Shot("96_net_refused", 3);
            LoginUi.TypePassword(secret);
            LoginUi.PressConnect();
            yield return WaitFor(() => Online.At == Online.Step.Chars || Online.At == Online.Step.Off, 30f);
            Check(Online.At == Online.Step.Chars && Online.User == user && !Online.NewAccount && Online.Roster.Count == 0, "the account's own password did not come in: " + Online.Note);
            Check(!LoginUi.HoldsPassword, "the password is still held after the login");
            if (Online.At != Online.Step.Chars)
            {
                Online.Close();
                LoginUi.Open = false;
                yield break;
            }

            // CHARACTER SELECT, empty, and CHARACTER CUSTOMIZE
            yield return WaitFor(() => LoginUi.Showing == LoginUi.Page.Select, 6f);
            Check(LoginUi.Showing == LoginUi.Page.Select && Stage.I.Showing == Stage.View.Select, "the character screen did not come after the login");
            yield return Shot("97_net_select_empty", 3);
            // the six designs of the test: class, woman, hair, hair colour, skin, clothes, height, weight
            int[][] designs =
            {
                new[] { 0, 1, 2, 5, 1, 1, 3, 1 }, new[] { 1, 0, 0, 2, 2, 0, 4, 4 }, new[] { 2, 1, 1, 3, 0, 2, 0, 0 },
                new[] { 0, 0, 3, 0, 3, 2, 2, 2 }, new[] { 1, 1, 0, 6, 1, 0, 1, 3 }, new[] { 2, 0, 1, 1, 2, 1, 4, 0 },
            };
            var names = new List<string>();
            for (int k = 0; k < designs.Length; k++)
            {
                string nm = "Uni";
                for (int i = 0; i < 6; i++) nm += (char)('a' + rnd.Next(26));
                names.Add(nm);
            }
            string name = names[0];
            int answers = 0;
            for (int k = 0; k < designs.Length; k++)
            {
                int[] d = designs[k];
                Check(LoginUi.Showing == LoginUi.Page.Select, "not on the character screen before design " + (k + 1));
                LoginUi.PressCreate();
                yield return WaitFor(() => LoginUi.Showing == LoginUi.Page.Design, 6f);
                Check(LoginUi.Showing == LoginUi.Page.Design && Stage.I.Showing == Stage.View.Design, "Create did not open the design screen");
                LoginUi.Arch = d[0];
                LoginUi.Gender = d[1];
                LoginUi.Hair = d[2];
                LoginUi.HairColour = d[3];
                LoginUi.Skin = d[4];
                LoginUi.Outfit = d[5];
                LoginUi.Gear = k % 3;
                LoginUi.Height = d[6];
                LoginUi.Weight = d[7];
                if (k == 0)
                {
                    // the name is checked by the server before the character is made
                    LoginUi.NameText = "x";
                    answers = Online.NameAnswers;
                    LoginUi.PressCheck();
                    yield return WaitFor(() => Online.NameAnswers > answers, 10f);
                    Check(Online.NameChecked == "x" && !Online.NameOk && Online.NameMsg != "", "the server did not refuse a name of one letter at the check");
                    Note("  a bad name is told at the check: '" + Online.NameMsg + "'");
                    yield return Shot("97_net_name_refused", 3);
                    // and again when the character is asked for: the design screen stays, with the server's word
                    LoginUi.PressConfirm();
                    yield return WaitFor(() => Online.At == Online.Step.Chars && Online.CreateResult != 0, 10f);
                    yield return Frames(3);
                    Check(Online.CreateResult < 0 && Online.Roster.Count == 0 && Online.Note != "" && LoginUi.Showing == LoginUi.Page.Design, "a name of one letter was not refused by the server, or the design screen was left");
                }
                if (k == 1)
                {
                    LoginUi.NameText = names[0];
                    answers = Online.NameAnswers;
                    LoginUi.PressCheck();
                    yield return WaitFor(() => Online.NameAnswers > answers, 10f);
                    Check(Online.NameChecked == names[0] && !Online.NameOk, "a name already in use passed the check");
                    Note("  a name in use is told: '" + Online.NameMsg + "'");
                }
                LoginUi.NameText = names[k];
                answers = Online.NameAnswers;
                LoginUi.PressCheck();
                yield return WaitFor(() => Online.NameAnswers > answers, 10f);
                Check(Online.NameChecked == names[k] && Online.NameOk, "a free name did not pass the check: " + Online.NameMsg);
                yield return Frames(4);
                Vector3 size = Stage.I.SizeOf(-1), should = Looks.BodyScale(d[6], d[7]);
                int holds = Stage.I.HeldBy(-1);
                Note("  design " + (k + 1) + ": " + LoginUi.ArchNames[d[0]] + ", " + (d[1] == 1 ? "woman" : "man") + ", height " + d[6] + " weight " + d[7] + ": " + Stage.I.Describe(-1));
                Check((size - should).magnitude < 0.001f, "the designed figure is not of the chosen height and weight: " + size.ToString("0.000") + ", should be " + should.ToString("0.000"));
                Check(holds == (d[0] == 2 ? 1 : 2), "the designed figure holds " + holds + " pieces (the " + LoginUi.ArchNames[d[0]] + ")");
                // the gear chosen is what the figure stands in: its chest, legs and feet, and nothing that is not gear or plain cloth
                string kind = LoginUi.Gears[k % 3], designed = Stage.I.WornBy(-1);
                Note("    in " + kind + ": " + designed);
                foreach (string slot in LoginUi.GearSlots)
                    Check(designed.Contains("A_" + kind + "_" + slot), "the designed figure does not wear the " + kind + " " + slot + " piece");
                Check(!designed.Contains("L_Pauldron") && !designed.Contains("L_Strap") && !designed.Contains("Wraps"), "the designed figure still wears pieces that are not its gear: " + designed);
                if (k < 3)
                {
                    Stage.I.Turn = k == 1 ? -35f : k == 2 ? 30f : 0f;
                    yield return Shot("97_net_design_" + (k + 1), 4);
                }
                if (k == 2)
                {
                    Stage.I.Near = true;
                    yield return Seconds(1.2f);
                    yield return Shot("97_net_design_face", 3);
                    Stage.I.Near = false;
                }
                LoginUi.PressConfirm();
                yield return WaitFor(() => Online.At == Online.Step.Chars && Online.CreateResult != 0, 14f);
                yield return WaitFor(() => LoginUi.Showing == LoginUi.Page.Select, 6f);
                yield return Frames(4);
                Check(Online.CreateResult > 0 && Online.Roster.Count == k + 1, "character " + (k + 1) + " was not made: " + Online.Note);
                Check(LoginUi.Showing == LoginUi.Page.Select && Stage.I.Showing == Stage.View.Select, "after Confirm the character screen did not come back");
                if (Online.Roster.Count != k + 1) break;
                object made = Online.Roster[k];
                Check(J.S(made, "name") == names[k] && J.I(made, "height", -1) == d[6] && J.I(made, "weight", -1) == d[7] && J.S(made, "archetype") == LoginUi.Archetypes[d[0]],
                    "the server keeps another character than the one designed (height " + J.I(made, "height", -1) + ", weight " + J.I(made, "weight", -1) + ")");
                Check(Stage.I.Selected == k && Stage.I.Count == k + 1, "the new character is not the chosen one of the row (" + Stage.I.Selected + " of " + Stage.I.Count + ")");
                // the server gave the first set of the chosen kind, and the row shows the character in exactly what the design showed
                foreach (string slot in LoginUi.GearSlots)
                    Check(J.S(J.Get(made, "equip"), slot) == "shop_" + kind + "_" + slot + "_1", "the server did not give the " + kind + " " + slot + " piece: '" + J.S(J.Get(made, "equip"), slot) + "'");
                Check(Stage.I.WornBy(k) == designed, "the character of the row is not dressed as it was designed: " + Stage.I.WornBy(k));
                if (k == 0) yield return Shot("97_net_select_one", 3);
            }
            Check(Online.Roster.Count == 6, "the account does not hold six characters: " + Online.Roster.Count);
            if (Online.Roster.Count == 0)
            {
                Online.Close();
                LoginUi.Open = false;
                yield break;
            }
            // six in the row: each of its own size, armed, and found under the pointer
            yield return Seconds(1f);
            string row = "";
            for (int i = 0; i < Stage.I.Count; i++)
            {
                Rect fr = Stage.I.RectOf(i);
                int[] d = designs[Mathf.Min(i, designs.Length - 1)];
                row += (i > 0 ? ", " : "") + Mathf.RoundToInt(fr.center.x) + "/" + Mathf.RoundToInt(fr.height);
                Check(Stage.I.FigureAt(fr.center) == i, "figure " + (i + 1) + " is not found under the pointer");
                Check(fr.xMin > 0f && fr.xMax < Hud.I.W && fr.yMin > Deco.BandH && fr.yMax < Hud.RefH - Deco.BandH, "figure " + (i + 1) + " does not stand between the bands: " + fr);
                Check((Stage.I.SizeOf(i) - Looks.BodyScale(d[6], d[7])).magnitude < 0.001f, "figure " + (i + 1) + " is not of its height and weight");
                Check(Stage.I.HeldBy(i) == (d[0] == 2 ? 1 : 2), "figure " + (i + 1) + " holds " + Stage.I.HeldBy(i) + " pieces");
            }
            Note("  the row of " + Stage.I.Count + " (x / height on the 900 canvas): " + row);
            yield return Shot("97_net_select_six", 3);
            // a seventh is refused; Delete asks first, then takes one away
            Online.CreateCharacter("Seventh", "eastern", false, 0, 0, 0, 0);
            yield return WaitFor(() => Online.At == Online.Step.Chars && Online.CreateResult != 0, 10f);
            Check(Online.CreateResult < 0 && Online.Roster.Count == 6, "a seventh character was made");
            Note("  a seventh character is told: '" + Online.Note + "'");
            Online.Note = "";
            Stage.I.Selected = 5;
            LoginUi.PressDelete(false);
            yield return Shot("97_net_delete_asked", 3);
            Check(Online.Roster.Count == 6, "Delete did not ask first");
            LoginUi.PressDelete(true);
            yield return WaitFor(() => Online.At == Online.Step.Chars && Online.Roster.Count == 5, 10f);
            yield return Frames(4);
            Check(Online.Roster.Count == 5 && Stage.I.Count == 5, "the character was not deleted");
            Stage.I.Selected = 2;
            Stage.I.Greet();
            yield return Seconds(0.6f);
            yield return Shot("97_net_characters", 3);
            // START: into the world with the first one
            Stage.I.Selected = 0;
            yield return Frames(3);
            string selectWore = Stage.I.WornBy(0);
            int serverGold = J.I(Online.Roster[0], "gold");
            LoginUi.PressStart();
            yield return WaitFor(() => Online.Active, 45f);
            Check(Online.Active, "did not enter the server's world: " + Online.Note);
            if (!Online.Active)
            {
                Online.Close();
                LoginUi.Open = false;
                yield break;
            }
            yield return Frames(8);
            string weapon = Items.Worn.TryGetValue("weapon", out string w1) ? w1 : "";
            Note("  in the world as " + p.Title + " Lv " + p.Level + ", gold " + p.Gold + ", health " + p.Hp + "/" + p.Stat("maxHP") + ", " + Looks.GenderName + ", weapon '" + weapon
                + "', at " + p.transform.position.ToString("0.0") + "; own id " + Online.MyId);
            Check(p.Title == name && p.Level == 1 && p.Gold == serverGold, "the character is not the server's");
            Check(Looks.Gender == 1 && Looks.Hair == 2 && Looks.Skin == 1, "the character does not look as it was made");
            Check(Stage.I.Showing == Stage.View.None && !CameraRig.Free && Camera.main.rect.height > 0.99f, "the start screens still hold the camera in the world");
            Check(Wardrobe.Me != null && (Wardrobe.Me.transform.localScale - Looks.BodyScale(3, 1)).magnitude < 0.001f, "in the world the body is not of the designed height and weight");
            string serverWeapon = Online.Roster.Count > 0 ? J.S(J.Get(Online.Roster[0], "equip"), "weapon") : "";
            Check(weapon != "" && weapon == serverWeapon, "the server's equipment is not worn ('" + weapon + "', the server says '" + serverWeapon + "')");
            // in the world the character is seen in what the character screen showed: the same gear, piece by piece, and the same arms
            Note("  the character screen showed: " + selectWore);
            Note("  in the world it wears:      " + Wardrobe.Me.WornNow);
            Check(selectWore != "" && Wardrobe.Me.WornNow == selectWore, "the character does not wear in the world what the character screen showed");
            yield return Shot("97_net_world_gear", 4);
            Check(Flat(p.transform.position - new Vector3(0f, 0f, 24f)) < 3f, "not at the server's starting point");
            Check(!LoginUi.Open && !Save.Enabled, "the start window is still open, or the single-player file is still written");
            Check(!p.TryCast(Skills.All[0].Id), "a single-player skill can be cast on the server");

            // the second client of this test: seen, walking, facing its way, talking
            yield return WaitFor(() => RemotePlayer.All.Count > 0, 120f);
            Check(RemotePlayer.All.Count > 0, "no other player was seen (the second client of the test)");
            RemotePlayer other = null;
            foreach (var r in RemotePlayer.All.Values) other = r;
            if (other != null)
            {
                yield return Seconds(1.5f);
                float t0 = Time.time, moved = 0f, facing = 0f;
                int n = 0;
                Vector3 last = other.transform.position, lastWay = Vector3.zero;
                while (Time.time - t0 < 5f)
                {
                    yield return null;
                    Vector3 d = other.transform.position - last;
                    d.y = 0f;
                    if (d.magnitude > 0.05f)
                    {
                        moved += d.magnitude;
                        // only along a straight stretch: at a few frames a second every other frame is a corner of its round
                        if (Vector3.Dot(d.normalized, lastWay) > 0.9f)
                        {
                            facing += Vector3.Dot(other.transform.forward, d.normalized);
                            n++;
                        }
                        lastWay = d.normalized;
                    }
                    last = other.transform.position;
                }
                Note("  " + other.Title + " Lv " + other.Level + " (" + other.Wearing + ", " + other.Surfaces + " surfaces): walked " + moved.ToString("0.0") + " m in 5 s, facing its way "
                    + (n > 0 ? facing / n : 0f).ToString("0.00") + ", " + Online.PosPackets + " position packets");
                Check(moved > 3f, "the other player does not move");
                Check(n > 0 && facing / n > 0.5f, "the other player does not face the way it walks");
                Check(other.Surfaces > 0, "the other player has no body");
                // the test's second client is an Iron Knight of the tallest, heaviest build
                Note("  it holds " + other.Held + " pieces, body scale " + other.Size.ToString("0.000"));
                Check(other.Held == 2, "the other player's sword and shield are not in its hands (" + other.Held + ")");
                Check((other.Size - Looks.BodyScale(4, 4)).magnitude < 0.001f, "the other player is not of its height and weight");
                p.FaceTo(other.transform.position);
                CameraRig.I.SetView(p.transform.eulerAngles.y, 16f, 9f);
                yield return Shot("98_net_other_player", 4);
                int chats = Online.Chats;
                yield return WaitFor(() => Online.Chats > chats && Online.LastChatFrom == other.Title, 20f);
                Check(Online.LastChatFrom == other.Title, "no chat line from the other player");
                Note("  chat heard: [" + Online.LastChatFrom + "] " + Online.LastChat);
                Online.Chat("hello from the Unity client");
                string mine = name + "\thello from the Unity client";
                yield return WaitFor(() => Online.Heard.Contains(mine), 20f);
                Check(Online.Heard.Contains(mine), "the own chat line did not come back from the server (the last heard: " + Online.LastChatFrom + ": " + Online.LastChat + ")");
            }

            // out to the nearest of the server's monsters, on foot
            Monster prey = null;
            foreach (var m in Monster.All)
                if (m.NetId >= 0 && (prey == null || Flat(m.Home - p.transform.position) < Flat(prey.Home - p.transform.position))) prey = m;
            float far = Flat(prey.Home - p.transform.position), tw = Time.unscaledTime, asked = -9f;
            int fixes0 = Online.Fixes;
            Online.BiggestFix = 0f;
            // the way out of the city: along the east avenue and through the east gate (the canal and the walls stand in a straight line's way)
            var way = new List<Vector3> { G.P(10f, 0f, 2f), G.P(150f, 0f, 0f), G.P(168f, 0f, 60f) };
            float walked = 0f;
            Vector3 was = p.transform.position;
            while (Time.unscaledTime - tw < 200f && !(way.Count == 0 && prey.NetSeen && Flat(prey.transform.position - p.transform.position) < 12f))
            {
                if (way.Count > 0 && Flat(way[0] - p.transform.position) < 3f) { way.RemoveAt(0); asked = -9f; }
                if (Time.unscaledTime - asked > 1f)
                {
                    asked = Time.unscaledTime;
                    p.WalkTo(way.Count > 0 ? G.OnGround(way[0]) : prey.NetSeen ? prey.transform.position : prey.Home);
                }
                walked += Flat(p.transform.position - was);
                was = p.transform.position;
                yield return null;
            }
            Check(way.Count == 0, "stopped " + (way.Count > 0 ? Flat(way[0] - p.transform.position).ToString("0") : "0") + " m short of a turn of the way, at " + p.transform.position.ToString("0.0"));
            int seen = 0;
            foreach (var m in Monster.All) if (m.NetSeen) seen++;
            Note("  walked " + walked.ToString("0") + " m (" + far.ToString("0") + " m as the crow flies) to " + prey.Title + " (server monster " + prey.NetId + ") in " + (Time.unscaledTime - tw).ToString("0.0") + " s; corrections from the server "
                + (Online.Fixes - fixes0) + " (the biggest " + Online.BiggestFix.ToString("0.0") + " m); " + Online.MonsPackets + " monster packets, " + seen + " monsters placed by the server");
            Check(prey.NetSeen, "the server sent nothing of monster " + prey.NetId);
            Check(Online.Fixes == fixes0, "the server refused part of the walk");
            Check(seen >= 1 && seen < Monster.All.Count, "the server's monsters are not the near ones only");

            // the fight: this client asks, the server strikes, its numbers come back
            int hp0 = prey.Hp, floats0 = Online.Floats, exp0 = p.Exp, dealt0 = (int)p.Dealt;
            float tf = Time.unscaledTime;
            bool shot = false;
            p.Target = prey;
            while (Time.unscaledTime - tf < 60f && prey.Alive)
            {
                if (!shot && prey.Hp < hp0)
                {
                    shot = true;
                    CameraRig.I.SetView(p.transform.eulerAngles.y + 150f, 18f, 8f);
                    yield return Shot("99_net_fight", 1);
                }
                yield return null;
            }
            float took = Time.unscaledTime - tf;
            yield return WaitFor(() => p.Exp > exp0 || p.Level > 1, 8f);
            Note("  fought it: health " + hp0 + " -> " + prey.Hp + " in " + took.ToString("0.0") + " s, " + (Online.Floats - floats0) + " numbers from the server, exp " + exp0 + " -> " + p.Exp
                + " (level " + p.Level + "), own health " + p.Hp + "/" + p.Stat("maxHP") + ", damage worked out here " + ((int)p.Dealt - dealt0));
            Check(!prey.Alive, "the monster did not die on the server");
            Check(Online.Floats > floats0, "no damage numbers came from the server");
            Check(p.Exp > exp0 || p.Level > 1, "the kill's experience did not arrive from the server");
            Check((int)p.Dealt == dealt0, "this client struck on its own while on a server");
            yield return Shot("99_net_after_fight", 2);

            // out again: the single-player character and its world are as they were
            Online.LeaveWorld();
            yield return WaitFor(() => Online.At == Online.Step.Chars, 12f);
            yield return Frames(6);
            Check(Online.At == Online.Step.Chars && !Online.Active, "did not leave the server's world");
            Check(Online.Roster.Count == 5 && J.I(Online.Roster[0], "exp") + J.I(Online.Roster[0], "level", 1) * 100000 > exp0 + 100000, "the server did not keep what the character earned");
            yield return WaitFor(() => LoginUi.Showing == LoginUi.Page.Select, 6f);
            Check(LoginUi.Open && LoginUi.Showing == LoginUi.Page.Select, "leaving the world did not bring the character screen back");
            Check(p.Title == title0 && p.Gold == gold0 && p.Level == level0 && Looks.Gender == gender0, "the single-player character did not come back: " + p.Title + " Lv " + p.Level + " gold " + p.Gold);
            Check((Items.Worn.TryGetValue("weapon", out string w2) ? w2 : "") == weapon0, "the single-player equipment did not come back");
            Check(Flat(p.transform.position - home0) < 0.5f, "not back where the single-player character stood");
            Check(RemotePlayer.All.Count == 0, "other players are still shown");
            Check(prey.Alive && Flat(prey.transform.position - prey.Home) < 1f && !prey.NetSeen, "the monsters are not on their own again");
            Note("  back in single player: " + p.Title + " Lv " + p.Level + ", gold " + p.Gold + "; on the server the character has exp " + J.I(Online.Roster[0], "exp"));
            Online.Close();
            yield return Frames(3);
            Check(LoginUi.Showing == LoginUi.Page.Connect, "Exit did not go back to the connect screen");
            LoginUi.Open = false;
            Check(Online.At == Online.Step.Off, "the connection was not closed");
            yield return Frames(3);
            Check(Stage.I.Showing == Stage.View.None && !CameraRig.Free && Camera.main.rect.height > 0.99f, "the camera did not come back to the player");

            // a server with test rosters (the next port), then nobody at all (the port after it)
            yield return TestRoster(p, host, port + 1);
            yield return LocalHero(p, host, port + 2);
        }

        /// <summary>A server started without --keep-rosters: an account's roster is the test character alone.</summary>
        IEnumerator TestRoster(Player p, string host, int port)
        {
            Note("TEST ROSTER (" + host + ":" + port + ")");
            string user = "unity_" + new System.Random().Next(100000, 999999), secret = Guid.NewGuid().ToString("N");
            LoginUi.Open = true;
            LoginUi.ServerText = host + ":" + port;
            LoginUi.UserText = user;
            LoginUi.TypePassword(secret);
            LoginUi.PressConnect();
            yield return WaitFor(() => Online.At == Online.Step.Chars || Online.At == Online.Step.Off || (Online.At == Online.Step.Login && Online.Note != ""), 30f);
            yield return Frames(3);
            Check(Online.At == Online.Step.Chars && !Online.Local, "no test-roster server answered at " + host + ":" + port + ": " + Online.Note);
            if (Online.At != Online.Step.Chars || Online.Local)
            {
                Online.Close();
                TestHero.End(p);
                TestHero.Forget(user);
                LoginUi.TypePassword("");
                LoginUi.Open = false;
                yield break;
            }
            Check(Online.Roster.Count == 1, "the test-roster server gave " + Online.Roster.Count + " characters, not the test character alone");
            if (Online.Roster.Count > 0)
            {
                object c = Online.Roster[0];
                int plus = J.I(J.Get(c, "equip_plus"), "weapon"), worn = J.D(J.Get(c, "equip")).Count, known = J.D(J.Get(c, "skills")).Count;
                Note("  the server's test character: " + J.S(c, "name") + " Lv " + J.I(c, "level", 1) + ", gold " + J.I(c, "gold") + ", " + J.S(J.Get(c, "equip"), "weapon") + " +" + plus
                    + ", " + worn + " pieces worn, " + known + " skills, sp " + J.I(c, "sp"));
                Check(J.S(c, "name").StartsWith(TestHero.Name) && J.I(c, "level", 1) >= 24 && J.I(c, "gold") == TestHero.MaxGold && plus == Alchemy.MaxPlus && worn >= 10 && known >= 10,
                    "the server's test character is not at the top");
                yield return WaitFor(() => LoginUi.Showing == LoginUi.Page.Select, 6f);
                yield return Frames(12);
                Note("  on the character screen it wears: " + Stage.I.WornBy(0));
                yield return Shot("95_net_test_select", 3);
                LoginUi.PressStart();
                yield return WaitFor(() => Online.Active, 45f);
                yield return Frames(12);
                Check(Online.Active && p.Level == J.I(c, "level", 1) && p.Gold == J.I(c, "gold") && Items.PlusOf("weapon") == plus && p.Title == J.S(c, "name"),
                    "in the server's world the test character is not itself: " + p.Title + " Lv " + p.Level + " gold " + p.Gold + " weapon +" + Items.PlusOf("weapon"));
                CameraRig.I.SetView(p.transform.eulerAngles.y + 160f, 12f, 4.5f);
                yield return Shot("95_net_test_world", 4);
                if (Online.Active)
                {
                    Online.LeaveWorld();
                    yield return WaitFor(() => Online.At == Online.Step.Chars, 12f);
                }
            }
            Online.Close();
            LoginUi.Open = false;
            yield return Frames(3);
        }

        /// <summary>Nobody listening: the ID and the password open the profile on this computer, with the test character.</summary>
        IEnumerator LocalHero(Player p, string host, int port)
        {
            Note("NO SERVER (" + host + ":" + port + "): the profile on this computer");
            int gold0 = p.Gold, level0 = p.Level;
            string title0 = p.Title, weapon0 = Items.Worn.TryGetValue("weapon", out string w0) ? w0 : "";
            string user = "local_" + new System.Random().Next(100000, 999999), secret = Guid.NewGuid().ToString("N");
            LoginUi.Open = true;
            LoginUi.ServerText = host + ":" + port;
            LoginUi.UserText = user;
            LoginUi.TypePassword(secret);
            LoginUi.PressConnect();
            yield return WaitFor(() => Online.At == Online.Step.Chars || LoginUi.LocalNote != "" || (Online.At == Online.Step.Login && Online.Note != ""), 30f);
            Check(Online.At == Online.Step.Chars && Online.Local && Online.User == user, "with no server the profile on this computer did not open: " + LoginUi.LocalNote + " " + Online.Note);
            Check(!LoginUi.HoldsPassword, "the password is still held after the profile opened");
            if (!Online.Local)
            {
                Online.Close();
                LoginUi.TypePassword("");
                LoginUi.Open = false;
                yield break;
            }
            Check(TestHero.Made && TestHero.Active && Online.Roster.Count == 1 && J.S(Online.Roster[0], "name") == TestHero.Name && J.I(Online.Roster[0], "level", 1) == p.MaxLevel,
                "the roster of the profile is not the test character alone");
            yield return WaitFor(() => LoginUi.Showing == LoginUi.Page.Select, 6f);
            yield return Frames(12);
            Note("  on the character screen it wears: " + Stage.I.WornBy(0));
            yield return Shot("94_local_select", 3);
            LoginUi.PressCreate();
            Check(!LoginUi.Creating && Online.Roster.Count == 1, "a character could be designed without a server");
            LoginUi.PressStart();
            yield return WaitFor(() => !LoginUi.Open, 6f);
            yield return Frames(12);
            Check(!LoginUi.Open && !Online.Active && Online.At == Online.Step.Off && TestHero.Active && p.Title == TestHero.Name, "Start did not bring the test character into the game");
            Note("  " + TestHero.Describe(p));

            // the top of everything
            var kinds = new HashSet<string>();
            if (Items.PlusOf("weapon") >= Alchemy.MaxPlus) kinds.Add(Arms.HeldId);
            foreach (var e in Items.Bag)
                if (e != null && Arms.TypeId(e.Key) != "" && e.Plus >= Alchemy.MaxPlus) kinds.Add(Arms.TypeId(e.Key));
            Check(kinds.Count == TestHero.Kinds.Length, "weapons at +" + Alchemy.MaxPlus + " of " + kinds.Count + " kinds, not of all " + TestHero.Kinds.Length);
            string low = "";
            foreach (var kv in Items.Worn)
                if (Alchemy.Category(kv.Value) != "" && Items.PlusOf(kv.Key) < Alchemy.MaxPlus) low += " " + kv.Key;
            Check(low == "" && Items.Worn.Count >= 12, "worn " + Items.Worn.Count + " pieces; below +" + Alchemy.MaxPlus + ":" + low);
            string wornNow = "";
            foreach (var kv in Items.Worn) wornNow += " " + kv.Key + "=" + kv.Value + "+" + Items.PlusOf(kv.Key);
            Note("  worn:" + wornNow);
            int short1 = 0, short2 = 0;
            foreach (var m in Skills.Masteries) if (Skills.MasteryLevel(m.Id) < Skills.MasteryCap) short1++;
            foreach (var d in Skills.All) if (Skills.RankOf(d.Id) < Skills.TopRank(d)) short2++;
            Check(short1 == 0 && short2 == 0, short1 + " masteries and " + short2 + " skills are not at the top");
            Check(p.Level == p.MaxLevel && p.Gold == TestHero.MaxGold && Skills.Sp == TestHero.MaxSp, "level " + p.Level + ", gold " + p.Gold + ", sp " + Skills.Sp);
            Check(Skills.Bar[0] != null && Arms.Fits(Skills.Get(Skills.Bar[0])), "the skill bar does not start with an art of the weapon in the hand");
            var sheet = CharStats.Of(p);
            Note("  attack " + Mathf.RoundToInt(Arms.BaseAttack(sheet)) + ", life " + p.Stat("maxHP") + ", STR " + CharStats.Str + " INT " + CharStats.Int + " (free " + CharStats.Free(p.Level) + ")");

            // nothing runs out: what is spent is there again a second later
            string potion = "hpPotion";
            int potions0 = Items.Count(potion), at = Items.FirstOf(potion);
            p.Gold -= 123456;
            Skills.Sp -= 5000;
            if (at >= 0) Items.Bag[at].N = Mathf.Max(1, Items.Bag[at].N - 7);
            Items.Version++;
            yield return WaitFor(() => p.Gold == TestHero.MaxGold && Skills.Sp == TestHero.MaxSp && Items.Count(potion) == potions0, 6f);
            Check(p.Gold == TestHero.MaxGold && Skills.Sp == TestHero.MaxSp && Items.Count(potion) == potions0 && potions0 > 0,
                "what was spent did not come back: gold " + p.Gold + ", sp " + Skills.Sp + ", potions " + Items.Count(potion) + " of " + potions0);
            // another weapon out of the bag: its build, and still at the top
            string why = Skills.SetBuild(p, "bow");
            yield return Frames(6);
            Check(why == "" && Arms.HeldId == "bow" && Items.PlusOf("weapon") == Alchemy.MaxPlus, "the bow could not be taken up at +" + Alchemy.MaxPlus + ": " + why);
            Skills.SetBuild(p, TestHero.Kinds[0]);
            yield return Frames(6);
            Check(Arms.HeldId == TestHero.Kinds[0], "the dao did not come back into the hand");

            CameraRig.I.SetView(p.transform.eulerAngles.y + 160f, 12f, 4.5f);
            yield return Shot("94_local_world", 4);
            BagUi.BagOpen = true;
            yield return Shot("94_local_bag", 4);
            BagUi.BagOpen = false;
            SkillWindowController.Open = true;
            yield return Shot("94_local_skills", 4);
            SkillWindowController.Open = false;
            CharacterWindowController.Open = true;
            yield return Shot("94_local_character", 4);
            CharacterWindowController.Open = false;

            // its own file beside the profile; the same ID with another password stays out, with the right one it is read back
            // (a test walk writes no files: only here, where the file is the profile's own, which is deleted at the end)
            bool saveWas = Save.Enabled;
            Save.Enabled = true;
            Save.Write(p, true);
            Check(System.IO.File.Exists(TestHero.CharacterPath(user)), "the test character has no file of its own");
            LoginUi.Open = true;
            LoginUi.UserText = user;
            LoginUi.TypePassword(secret + "x");
            LoginUi.PressConnect();
            yield return WaitFor(() => Online.At == Online.Step.Chars || LoginUi.LocalNote != "", 30f);
            Note("  another password: '" + LoginUi.LocalNote + "'");
            Check(Online.At != Online.Step.Chars && LoginUi.LocalNote.StartsWith("Invalid") && !LoginUi.HoldsPassword, "another password opened the profile");
            yield return Shot("94_local_refused", 3);
            LoginUi.TypePassword(secret);
            LoginUi.PressConnect();
            yield return WaitFor(() => Online.At == Online.Step.Chars || LoginUi.LocalNote != "", 30f);
            Check(Online.At == Online.Step.Chars && Online.Local && !TestHero.Made, "the second login did not read the character from its file: " + LoginUi.LocalNote);
            short2 = 0;
            foreach (var d in Skills.All) if (Skills.RankOf(d.Id) < Skills.TopRank(d)) short2++;
            Check(p.Level == p.MaxLevel && Items.PlusOf("weapon") == Alchemy.MaxPlus && short2 == 0 && Items.Worn.Count >= 12, "the character read from its file is less than it was: " + TestHero.Describe(p));

            // out, and everything as before
            Online.Close();
            LoginUi.Open = false;
            Save.Enabled = saveWas;
            TestHero.End(p);
            TestHero.Forget(user);
            yield return Frames(4);
            Check(!TestHero.Active && p.Title == title0 && p.Gold == gold0 && p.Level == level0 && (Items.Worn.TryGetValue("weapon", out string w1) ? w1 : "") == weapon0,
                "the character of before did not come back: " + p.Title + " Lv " + p.Level + " gold " + p.Gold);
            Check(Save.FilePath.EndsWith("character.json") && !System.IO.File.Exists(TestHero.CharacterPath(user)), "the profile of the test was left behind");
        }

        void Check(bool ok, string what)
        {
            if (ok) return;
            errors++;
            Note("  WRONG: " + what);
        }

        static void Wear(string slot, string key, int plus = 0)
        {
            Items.SetWorn(slot, key == "" ? null : new Stack(key, 1, plus));
            Items.Version++;
        }

        Person Who(string npc)
        {
            foreach (var n in Person.All) if (n.NpcId == npc) return n;
            return null;
        }

        IEnumerator Meet(Player p, Person n)
        {
            p.Place(G.OnGround(n.transform.position + n.transform.forward * 2.4f), Quaternion.LookRotation(-n.transform.forward));
            CameraRig.I.SetView(n.transform.eulerAngles.y + 160f, 14f, 6.5f);
            yield return Frames(6);
        }

        /// <summary>
        /// The quests: every one can be given and taken back by someone standing
        /// in the city; one of each kind is played through (speak, defeat,
        /// collect) with its marks, tracker, reward and the saved file.
        /// </summary>
        IEnumerator QuestWalk(Player p)
        {
            Note("QUESTS");
            Quests.Reset();
            int level0 = p.Level, exp0 = p.Exp, gold0 = p.Gold;
            var bag0 = (Stack[])Items.Bag.Clone();
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = null;
            Items.Version++;

            // every quest has its people, its monsters and its rewards in this world
            var standing = new HashSet<string>();
            foreach (var m in Monster.All) standing.Add(m.Key);
            int kills = 0, collects = 0, talks = 0;
            foreach (var q in Quests.All)
            {
                Check(Who(q.Giver) != null, q.Id + ": nobody is the " + q.Giver);
                Check(Who(q.TurnIn) != null, q.Id + ": nobody is the " + q.TurnIn);
                foreach (string r in q.Requires) Check(Quests.Get(r) != null, q.Id + " requires an unknown quest " + r);
                foreach (var o in q.Objectives)
                {
                    if (o.Type == "kill") { kills++; Check(standing.Contains(o.Target), q.Id + ": no " + o.Target + " stands in the world"); }
                    else if (o.Type == "collect") { collects++; Check(Items.Has(o.Target), q.Id + ": no item " + o.Target); }
                    else { talks++; Check(Who(o.Target) != null, q.Id + ": nobody is the " + o.Target); }
                }
                Check(q.ClassItem == "" || Items.Has(Items.Arch + "_" + q.ClassItem), q.Id + ": no class item " + q.ClassItem);
                foreach (var e in q.Items) Check(Items.Has(e.Key), q.Id + ": no reward item " + e.Key);
            }
            Note("  " + Quests.All.Count + " quests: " + kills + " to defeat, " + collects + " to collect, " + talks + " to speak with; people named " + Quests.NpcNames.Count);
            Check(Quests.All.Count >= 10, "only " + Quests.All.Count + " quests were read");

            // 1. a word at the gate: taken from the guard, given back to the governor
            p.Level = 1;
            p.Exp = 0;
            Person guard = Who("guard"), governor = Who("governor"), merchant = Who("merchant");
            if (guard == null || governor == null || merchant == null) yield break;
            yield return Meet(p, guard);
            Check(Quests.Marker("guard", p.Level) == "!", "the guard shows '" + Quests.Marker("guard", p.Level) + "', not !");
            Check(Quests.Marker("governor", p.Level) == "", "the governor shows a mark before anything is taken");
            p.Talk(guard);
            Check(QuestUi.DialogOpen && QuestUi.Selected == "q_welcome", "speaking with the guard did not open his quest");
            yield return Shot("80_quest_offer", 8);
            var welcome = Quests.Get("q_welcome");
            Check(QuestUi.Take(welcome, p) == "" && Quests.StateOf("q_welcome") == "active", "the first quest could not be taken");
            Check(QuestUi.Take(welcome, p) != "", "a quest could be taken twice");
            Check(!Quests.IsComplete(welcome), "the quest is finished before the governor is spoken with");
            QuestUi.Close();
            yield return Meet(p, governor);
            int potions = Items.Count("hpPotion"), g1 = p.Gold;
            p.Talk(governor);
            Check(Quests.IsComplete(welcome), "speaking with the governor did not meet the objective");
            Check(QuestUi.DialogOpen && Quests.Marker("governor", p.Level) == "?", "the governor does not show ? for the finished quest");
            yield return Shot("81_quest_hand_in", 8);
            int lv = p.Level, xp = p.Exp;
            Check(QuestUi.Complete(welcome, p) == "" && Quests.StateOf("q_welcome") == "done", "the first quest could not be given back");
            Note("  A Word at the Gate: gold " + g1 + " -> " + p.Gold + ", draughts " + potions + " -> " + Items.Count("hpPotion") + ", level " + lv + " exp " + xp + " -> level " + p.Level + " exp " + p.Exp);
            Check(p.Gold == g1 + welcome.Gold && Items.Count("hpPotion") == potions + 3 && (p.Level > lv || p.Exp == xp + welcome.Exp), "the first quest's reward is wrong");
            Check(QuestUi.Complete(welcome, p) != "", "a quest could be given back twice");

            // 2. boars on the road: it opens only now, and counts what falls
            var meadow = Quests.Get("q_meadow");
            Check(Quests.Marker("governor", p.Level) == "!", "the governor does not offer the next quest");
            Check(QuestUi.Take(meadow, p) == "", "the boar quest could not be taken");
            QuestUi.Close();
            int need = meadow.Objectives[0].Count, fell = 0;
            p.Level = 30;                     // strong enough to end each boar with one blow
            foreach (var m in new List<Monster>(Monster.All))
            {
                if (m.Key != meadow.Objectives[0].Target || !m.Alive || fell >= need - 1) continue;
                p.Raw(m, m.Hp + 10, Color.white);
                fell++;
            }
            yield return Frames(4);
            Check(Quests.ProgressOf(meadow, 0) == fell && !Quests.IsComplete(meadow), "the boars counted " + Quests.ProgressOf(meadow, 0) + " of " + fell + " fallen");
            var lines = QuestUi.TrackerLines();
            Note("  tracker: " + lines.Count + " lines, e.g. '" + (lines.Count > 2 ? lines[2].Key : "") + "'");
            Check(lines.Count == 3 && lines[2].Key.EndsWith(fell + "/" + need), "the tracker does not show the count");
            yield return Shot("82_quest_tracker", 8);
            foreach (var m in new List<Monster>(Monster.All))
            {
                if (m.Key != meadow.Objectives[0].Target || !m.Alive || fell >= need + 2) continue;
                p.Raw(m, m.Hp + 10, Color.white);
                fell++;
            }
            Check(Quests.ProgressOf(meadow, 0) == need && Quests.IsComplete(meadow), "the boar quest is not finished after " + fell + " boars");
            Check(Quests.Marker("governor", p.Level) == "?", "the governor does not show ? for the boars");
            // the bag full: the reward cannot be taken, and nothing changes
            for (int i = 0; i < Items.Bag.Length; i++) if (Items.Bag[i] == null) Items.Bag[i] = new Stack("jackalPelt", Items.MaxStack("jackalPelt"));
            for (int i = 0; i < Items.Bag.Length; i++) if (Items.Bag[i] != null && Items.Bag[i].Key == "hpPotion") Items.Bag[i].N = Items.MaxStack("hpPotion");
            Items.Version++;
            int goldFull = p.Gold;
            string full = Quests.TurnIn(meadow, p, out _);
            Check(full != "" && Quests.StateOf("q_meadow") == "active" && p.Gold == goldFull, "a quest was given back into a full bag");
            Note("  with a full bag: " + full);
            for (int i = 0; i < Items.Bag.Length; i++) if (Items.Bag[i] != null && Items.Bag[i].Key == "jackalPelt") Items.Bag[i] = null;
            Items.Version++;
            Check(Quests.TurnIn(meadow, p, out _) == "" && Items.Count("ring_1") == 1, "the boar quest did not give its ring");

            // 3. tails for the market: collected things are counted in the bag and taken
            var tails = Quests.Get("q_foxtails");
            yield return Meet(p, merchant);
            p.Talk(merchant);
            Check(QuestUi.DialogOpen, "the merchant has nothing to say");
            Check(QuestUi.Take(tails, p) == "", "the fox tail quest could not be taken");
            Items.Add("foxTail", 3);
            Check(Quests.ProgressOf(tails, 0) == 3 && !Quests.IsComplete(tails), "three tails are not counted");
            Items.Add("foxTail", 4);
            Check(Quests.IsComplete(tails) && Quests.Marker("merchant", p.Level) == "?", "seven tails do not finish the quest");
            yield return Shot("83_quest_collect", 8);
            Check(QuestUi.Complete(tails, p) == "" && Items.Count("foxTail") == 2, "the tails were not taken: " + Items.Count("foxTail") + " left");
            QuestUi.Close();

            // the saved file keeps what is done and how far the rest is
            var crawl = Quests.Get("q_crawlers");
            Check(Quests.Accept(crawl, p.Level) == "", "the crawler quest could not be taken");
            foreach (var m in new List<Monster>(Monster.All))
                if (m.Key == "crawler" && m.Alive && Quests.ProgressOf(crawl, 0) < 2) p.Raw(m, m.Hp + 10, Color.white);
            string json = Save.ToJson(p), was = Quests.ToJson();
            Quests.Reset();
            Save.Apply(p, json);
            Note("  saved: " + was);
            Check(Quests.ToJson() == was && Quests.StateOf("q_welcome") == "done" && Quests.ProgressOf(crawl, 0) == 2, "the quests are not the same after the file is read back");
            Save.Apply(p, "{\"v\":4,\"level\":30,\"exp\":0,\"gold\":" + p.Gold + ",\"worn\":{},\"bag\":[]}");
            Check(Quests.State.Count == 0, "a file from before the quests leaves quests behind");
            Save.Apply(p, json);

            // the log, and letting a quest go
            QuestUi.LogOpen = true;
            yield return Shot("84_quest_log", 8);
            Quests.Abandon(crawl);
            Check(Quests.StateOf("q_crawlers") == "" && Quests.Marker("guard", p.Level) == "!", "an abandoned quest cannot be taken again");
            QuestUi.LogOpen = false;
            // a chain: the gang opens after the boars, the matriarch only after the wood
            Check(Quests.CanAccept(Quests.Get("q_bandits"), 30) == "" && Quests.CanAccept(Quests.Get("q_matriarch"), 30) != "", "the chains of quests are not kept");
            Check(Quests.CanAccept(Quests.Get("q_wolves"), 5) != "", "a level 10 quest is given at level 5");
            Note("  done " + Quests.DoneCount() + " of " + Quests.All.Count + "; at level 30 the governor shows '" + Quests.Marker("governor", 30) + "', the armorer '" + Quests.Marker("armorer", 30) + "'");

            // leave things as they were
            Quests.Reset();
            p.Level = level0;
            p.Exp = exp0;
            p.Gold = gold0;
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = bag0[i];
            Items.Version++;
            p.EquipmentChanged();
            p.Place(G.OnGroundMin(G.P(J.Get(J.Get(G.World, "player"), "start"))), Quaternion.identity);
            yield return Frames(6);
        }

        Person CaravanMaster(string city)
        {
            foreach (var n in Person.All) if (n.Caravan == city) return n;
            return null;
        }

        /// <summary>
        /// The realm past Lv 30: the caravan trade between the two cities (buy,
        /// the camel, raiders on the road, selling, the rank, a fall, the
        /// teleporter's refusal, the saved file), the set bonuses of the city
        /// armour, the glow of the + weapons, the new hunting grounds and the
        /// Sun Colossus at its altar.
        /// </summary>
        IEnumerator RealmWalk(Player p)
        {
            Note("REALM");
            Note("  book: " + Skills.All.Count + " skills in " + Skills.Masteries.Count + " masteries, mastery cap " + Skills.MasteryCap + ", skill ranks to " + Skills.MaxRank);
            int level0 = p.Level, gold0 = p.Gold, hp0 = p.Hp;
            bool deathless0 = p.Deathless;
            var worn0 = new Dictionary<string, Stack>();
            foreach (string slot in Items.SetSlots) worn0[slot] = Items.WornPiece(slot);

            // ---- the caravan
            Caravan.Reset();
            Person hong = CaravanMaster("dunhuang"), yusuf = CaravanMaster("constantinople");
            Check(hong != null && yusuf != null, "the caravan masters do not stand in both cities (" + (hong != null) + ", " + (yusuf != null) + ")");
            if (hong != null && yusuf != null)
            {
                Check(Caravan.CityAt(hong.transform.position) == "dunhuang" && Caravan.CityAt(yusuf.transform.position) == "constantinople", "a caravan master stands outside his city");
                p.Level = Mathf.Max(p.Level, 30);
                p.Gold = 50000;
                p.Hp = p.Stat("maxHP");
                yield return Meet(p, hong);
                p.Talk(hong);
                Check(CaravanUi.Open && CaravanUi.City == "dunhuang" && MMORPGWindowManager.IsOpen("caravan"), "speaking with the caravan master did not open his window");
                yield return Shot("84_caravan_window", 8);
                // goods of this city only, no more than the camel carries, no more than the purse pays
                Check(CaravanUi.Buy(p, "amber", 1) != "", "Constantinople's amber could be bought in Dunhuang");
                Check(CaravanUi.Buy(p, "jade", 6) == "" && CaravanUi.Buy(p, "tea", 4) == "", "ten crates could not be loaded");
                Check(Caravan.Load == 10 && Caravan.Capacity == 10 && p.Gold == 50000 - 6 * 900 - 4 * 150, "the load is " + Caravan.Load + "/" + Caravan.Capacity + ", gold " + p.Gold);
                Check(CaravanUi.Buy(p, "tea", 1) != "", "an eleventh crate went on a porter's camel");
                p.Gold = 100;
                Caravan.Cargo["tea"] = 3;
                Check(CaravanUi.Buy(p, "silk", 1) != "", "a crate was sold on credit");
                Caravan.Cargo["tea"] = 4;
                p.Gold = 50000 - 6 * 900 - 4 * 150;
                Caravan.Version++;
                yield return Frames(3);
                yield return Shot("84_caravan_loaded", 6);
                // sold back at home: four fifths, and no profit towards the rank
                int g1 = p.Gold;
                Check(Caravan.PriceIn(Caravan.Get("tea"), "dunhuang") == 120 && Caravan.Worth("constantinople") == 6 * 1500 + 4 * 240, "prices: tea back home " + Caravan.PriceIn(Caravan.Get("tea"), "dunhuang") + ", the load abroad " + Caravan.Worth("constantinople"));
                Check(Caravan.Bound == "constantinople" && CaravanUi.RoadLine().Contains("Constantinople"), "the load is not bound for Constantinople: " + CaravanUi.RoadLine());
                // the teleporter takes no loaded caravan
                string why = p.TravelProblem("dunhuang", "constantinople");
                Check(why.Contains("caravan"), "the teleporter would take a loaded caravan: '" + why + "'");
                CaravanUi.Close();
                yield return Frames(3);
                Check(Caravan.Camel != null && Caravan.Camel.HasModel && Caravan.Camel.Crates >= 2, "no pack camel with crates follows the trader (" + (Caravan.Camel != null ? Caravan.Camel.Crates + " crates, model " + Caravan.Camel.HasModel : "none") + ")");
                Note("  loaded 6 jade + 4 tea for " + (50000 - g1) + " gold; worth " + Caravan.Worth("constantinople") + " in Constantinople; camel crates " + (Caravan.Camel != null ? Caravan.Camel.Crates : 0) + "; teleporter: " + why);

                // the road: raiders of each stretch, at the trader's level, gone when dead (no respawn)
                Check(Caravan.RaiderKinds(G.P(300f, 0f, 0f))[0] == "bandit" && Caravan.RaiderKinds(G.P(800f, 0f, 0f))[0] == "mineRaider" && Caravan.RaiderKinds(G.P(1300f, 0f, 200f))[0] == "corsair", "the raiders of the road are not bandits, marauders and corsairs");
                p.Place(G.OnGround(G.P(420f, 0f, 0f)), Quaternion.LookRotation(Vector3.left));
                p.Deathless = true;
                yield return Frames(4);
                Check(Caravan.CityAt(p.transform.position) == "" && Caravan.RaidersAlive == 0, "the road at 420 m counts as a city, or raiders stand there already");
                int came = Caravan.Ambush(p);
                yield return Frames(6);
                var first = new List<Monster>(Caravan.Raiders);
                Check(came >= 3 && Caravan.RaidersAlive == came && first.TrueForAll(m => m != null && m.Temporary && Mathf.Abs(m.Level - p.Level) <= 2), "the ambush: " + came + " came, " + Caravan.RaidersAlive + " alive");
                CameraRig.I.SetView(p.transform.eulerAngles.y + 200f, 22f, 15f);
                yield return Shot("84_caravan_ambush", 30);
                Check(Caravan.Camel != null && (Caravan.Camel.transform.position - p.transform.position).magnitude < 9f, "the camel did not come along to the road");
                int alive0 = Monster.All.Count;
                foreach (var m in first) if (m != null) m.TakeHit(9999999, false);
                yield return WaitFor(() => Caravan.RaidersAlive == 0, 3f);
                Check(Caravan.RaidersAlive == 0, "the raiders did not fall");
                Note("  ambush at 420 m: " + came + " raiders (" + (first.Count > 0 && first[0] != null ? first[0].Key + " Lv " + first[0].Level : "?") + "), all down; monsters in the world " + alive0);

                // a fall on the road: half the load is lost, the dearest first
                p.Deathless = false;
                p.TakeHit(9999999, false, null);
                Check(!p.Alive && Caravan.Load == 5 && Caravan.Count("jade") == 1 && Caravan.Count("tea") == 4 && Caravan.LostCrates == 5, "after the fall the load is " + Caravan.Load + " (jade " + Caravan.Count("jade") + ", tea " + Caravan.Count("tea") + "), lost " + Caravan.LostCrates);
                yield return WaitFor(() => p.Alive, 40f);
                Check(p.Alive, "the trader did not wake at the gate");
                p.Deathless = true;

                // sold in Constantinople: full price, profit, a run, the rank
                yield return Meet(p, yusuf);
                p.Talk(yusuf);
                Check(CaravanUi.Open && CaravanUi.City == "constantinople", "Yusuf's window did not open");
                int g2 = p.Gold;
                int got = CaravanUi.SellAll(p);
                Check(got == 1500 + 4 * 240 && p.Gold == g2 + got && !Caravan.Loaded && Caravan.Runs == 1 && Caravan.Profit == 600 + 4 * 90, "the sale made " + got + " gold, profit " + Caravan.Profit + ", runs " + Caravan.Runs);
                yield return Frames(3);
                Check(Caravan.Camel == null, "the camel stays though nothing is loaded");
                Check(p.TravelProblem("constantinople", "dunhuang").Contains("caravan") == false, "the teleporter still refuses an empty-handed trader");
                // the way back, and the rank that carries more
                Check(CaravanUi.Buy(p, "jade", 1) != "" && CaravanUi.Buy(p, "amber", 2) == "", "the goods of Constantinople are not sold by Yusuf");
                yield return Shot("84_caravan_constantinople", 8);
                Check(Caravan.Rank == 0, "a porter is of rank " + Caravan.Rank);
                Caravan.Profit = Caravan.RankProfit[1];
                Check(Caravan.Rank == 1 && Caravan.Capacity == Caravan.RankCrates[1] && Caravan.RankCrates[1] > Caravan.RankCrates[0], "20 000 gold of profit does not make a trader");
                Caravan.Profit = Caravan.RankProfit[4] * 3L;
                Check(Caravan.Rank == 4 && Caravan.Capacity == 30, "the highest rank is " + Caravan.Rank);
                Caravan.Profit = 960;

                // the saved file keeps the load, the profit and the runs
                string json = Save.ToJson(p);
                Caravan.Reset();
                Check(!Caravan.Loaded && Caravan.Runs == 0, "the caravan is not emptied by a reset");
                Save.Apply(p, json);
                Check(Caravan.Count("amber") == 2 && Caravan.Profit == 960 && Caravan.Runs == 1 && Caravan.LostCrates == 5, "the saved caravan came back as amber " + Caravan.Count("amber") + ", profit " + Caravan.Profit + ", runs " + Caravan.Runs);
                Note("  sold in Constantinople for " + got + " gold; saved and read back: amber " + Caravan.Count("amber") + ", profit " + Caravan.Profit + ", runs " + Caravan.Runs + ", lost " + Caravan.LostCrates);
                CaravanUi.Close();
                Caravan.Reset();
                yield return Frames(2);
            }

            // ---- the set bonuses of the city armour
            foreach (string slot in Items.SetSlots) Wear(slot, "");
            var plain = new Dictionary<string, float>(CharStats.Mods(p));
            int sets = 0;
            foreach (string cat in new[] { "armor", "protector", "garment" })
                for (int band = 3; band <= 5; band++)
                {
                    foreach (string slot in Items.SetSlots) Wear(slot, "");
                    string firstKey = Gear("chest", cat, band);
                    object piece = Items.Item(firstKey);
                    string set = Items.SetOf(piece);
                    var steps = Items.SetSteps(piece);
                    Check(set != "" && steps.Count == 3, "the " + cat + " of band " + band + " has no set of three steps (" + set + ")");
                    if (set == "" || steps.Count != 3) continue;
                    sets++;
                    int n = 0;
                    string said = "";
                    foreach (string slot in Items.SetSlots)
                    {
                        Wear(slot, Gear(slot, cat, band));
                        n++;
                        var mods = CharStats.Mods(p);
                        foreach (var st in steps)
                            for (int i = 0; i < st.Stats.Length; i++)
                            {
                                float was = plain.TryGetValue(st.Stats[i], out float v0) ? v0 : 0f, now = mods.TryGetValue(st.Stats[i], out float v1) ? v1 : 0f;
                                float want = n >= st.Pieces ? st.Amounts[i] : 0f;
                                Check(Mathf.Abs(now - was - want) < 0.01f, set + " with " + n + " pieces: " + st.Stats[i] + " is +" + (now - was) + "%, not +" + want + "%");
                            }
                        Check(Items.SetCount(set) == n, set + " counts " + Items.SetCount(set) + " of " + n + " pieces");
                    }
                    foreach (var st in steps) said += " " + st.Pieces + ": " + st.Text + ";";
                    var lines = Items.SetLines(piece);
                    Check(lines.Count == 4 && lines[0].Key.Contains("6/6") && lines.TrueForAll(l => l.Value), set + ": the tooltip does not show a full set (" + (lines.Count > 0 ? lines[0].Key : "nothing") + ")");
                    Note("  set " + set + " (Lv " + J.I(piece, "level", 1) + ")" + said);
                }
            Check(sets == 9, sets + " of the nine city sets give bonuses");
            // a Dunhuang piece gives no set, a mixed dress gives only what is worn twice
            foreach (string slot in Items.SetSlots) Wear(slot, "");
            Check(Items.SetOf(Items.Item(Gear("chest", "armor", 1))) == "", "a Dunhuang chest counts as a set piece");
            Wear("chest", Gear("chest", "armor", 5));
            Wear("legs", Gear("legs", "armor", 5));
            Wear("head", Gear("head", "garment", 5));
            Check(Items.SetsWorn().Count == 1, "two armour pieces and one garment piece make " + Items.SetsWorn().Count + " sets");
            int def2 = p.Stat("def");
            Wear("legs", "");
            Check(p.Stat("def") < def2, "taking a piece off does not take the bonus away");
            // the character window names the set
            foreach (string slot in Items.SetSlots) Wear(slot, Gear(slot, "armor", 5));
            yield return Frames(3);
            yield return Key(KeyCode.C);
            yield return Shot("85_set_bonus_character", 10);
            yield return Key(KeyCode.C);
            foreach (string slot in Items.SetSlots) Items.SetWorn(slot, worn0[slot]);
            Items.Version++;

            // ---- the glow of the + weapons grows with every step that matters
            Check(Wardrobe.GlowLight(4) == 0f && Wardrobe.GlowLight(5) > 0f && Wardrobe.GlowLight(7) > Wardrobe.GlowLight(5) && Wardrobe.GlowLight(10) > Wardrobe.GlowLight(9) * 1.5f, "the light of the + weapons does not grow from +5 to +7 to +10");
            Check(Wardrobe.GlowSparks(6) == 0 && Wardrobe.GlowSparks(7) > 0 && Wardrobe.GlowSparks(10) >= Wardrobe.GlowSparks(9) * 3, "the sparks of the + weapons do not start at +7 and burst at +10");
            Stack weapon0 = Items.WornPiece("weapon");
            if (weapon0 != null)
            {
                p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
                foreach (int plus in new[] { 0, 5, 7, 10 })
                {
                    Wear("weapon", weapon0.Key, plus);
                    yield return Frames(4);
                    int lights = 0, sparks = 0;
                    foreach (var l in p.GetComponentsInChildren<Light>()) if (l.name == "GlowLight") lights++;
                    foreach (var ps in p.GetComponentsInChildren<ParticleSystem>()) if (ps.transform.parent != null && ps.GetComponentInParent<Light>() == null && ps.name.Contains("Spark")) sparks++;
                    Check((lights > 0) == (plus >= 5), "+" + plus + " weapon: " + lights + " glow lights");
                    Note("  +" + plus + " weapon: glow lights " + lights + ", spark systems " + sparks);
                    CameraRig.I.SetView(p.transform.eulerAngles.y + 150f, 6f, 3.4f);
                    yield return Shot("86_glow_plus" + plus, 14);
                }
                Items.SetWorn("weapon", weapon0);
                Items.Version++;
            }

            // ---- the new grounds past the plains, and the Sun Colossus at its altar
            var want2 = new Dictionary<string, int[]> {
                { "corsair", new[] { 40, 46 } }, { "corsairGunner", new[] { 42, 48 } }, { "captainVane", new[] { 46, 50 } }, { "iceGolem", new[] { 44, 50 } },
                { "flameGolem", new[] { 48, 54 } }, { "magmaScorpion", new[] { 48, 55 } }, { "sunGuardian", new[] { 52, 58 } }, { "sunColossus", new[] { 60, 60 } } };
            Monster colossus = null;
            foreach (var kv in want2)
            {
                int n = 0, lo = 99, hi = 0;
                foreach (var m in Monster.All)
                {
                    if (m.Key != kv.Key || m.Temporary) continue;
                    n++;
                    lo = Mathf.Min(lo, m.Level);
                    hi = Mathf.Max(hi, m.Level);
                    if (m.Key == "sunColossus") colossus = m;
                    Check(-m.Home.x > 1150f && Caravan.CityAt(m.Home) == "", kv.Key + " stands at " + m.Home + ", not on the plains");
                }
                Check(n >= 1, "no " + kv.Key + " stands in the world");
                Note("  " + kv.Key + ": " + n + " on the plains, Lv " + lo + "-" + hi);
            }
            if (colossus != null)
            {
                Check(colossus.Level == 60 && colossus.RespawnSeconds >= 100f, "the Sun Colossus is Lv " + colossus.Level + " and wakes again after " + colossus.RespawnSeconds + " s");
                var q = Quests.Get("q_c_colossus");
                Check(q != null && q.Level >= 56 && Array.Exists(q.Objectives, o => o.Type == "kill" && o.Target == "sunColossus"), "no quest sends anyone to the Sun Colossus");
                p.Place(G.OnGround(colossus.Home + new Vector3(8f, 0f, -13f)), Quaternion.LookRotation(new Vector3(-8f, 0f, 13f)));
                CameraRig.I.SetView(p.transform.eulerAngles.y, 12f, 13f);
                yield return Shot("87_sun_colossus", 40);
                var body = colossus.GetComponentInChildren<Renderer>(true);
                Check(body != null && body.bounds.size.y > 4.5f, "the Sun Colossus has " + (body == null ? "no body" : "a body " + body.bounds.size.y.ToString("0.0") + " m tall"));
                CameraRig.I.SetView(p.transform.eulerAngles.y, 38f, 40f);
                yield return Shot("87_sun_altar", 10);
            }
            foreach (string key in new[] { "corsair", "corsairGunner", "captainVane", "iceGolem", "flameGolem", "magmaScorpion", "sunGuardian" })
            {
                Monster m = null;
                foreach (var x in Monster.All) if (x.Key == key && !x.Temporary && x.Alive) { m = x; break; }
                if (m == null) continue;
                p.Place(G.OnGround(m.transform.position + new Vector3(3f, 0f, -5f)), Quaternion.LookRotation(new Vector3(-3f, 0f, 5f)));
                CameraRig.I.SetView(p.transform.eulerAngles.y + 35f, 14f, 9f);
                if (key == "corsairGunner" || key == "captainVane") yield return Frames(20);
                else yield return Shot("87_ground_" + key, 20);
                Check(m.GetComponentInChildren<Renderer>(true) != null, "the " + key + " next to the traveller has no body");
            }
            // the Constantinople quests have their people and run from Lv 30 to the Colossus
            int cq = 0, cTop = 0;
            foreach (var q in Quests.All) if (q.Id.StartsWith("q_c_")) { cq++; cTop = Mathf.Max(cTop, q.Level); Check(q.Level >= 28, q.Id + " is a Lv " + q.Level + " quest"); }
            Check(cq >= 18 && cTop >= 58, "Constantinople has " + cq + " quests up to Lv " + cTop);
            Note("  Constantinople quests: " + cq + ", up to Lv " + cTop);

            p.Deathless = deathless0;
            p.Level = level0;
            p.Gold = gold0;
            p.Hp = Mathf.Min(hp0, p.Stat("maxHP"));
            p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
            yield return Frames(2);
        }


        IEnumerator Seconds(float t)
        {
            float t0 = Time.time;
            while (Time.time - t0 < t) yield return null;
        }

        /// <summary>How far the character gets in `seconds` towards `to` (after a moment to get going).</summary>
        IEnumerator Ride(Player p, Vector3 to, float seconds, System.Action<float> done)
        {
            p.WalkTo(to);
            yield return Seconds(0.4f);
            Vector3 a = p.transform.position;
            float t0 = Time.time;
            yield return Seconds(seconds);
            Vector3 d = p.transform.position - a;
            d.y = 0f;
            done(d.magnitude / Mathf.Max(0.01f, Time.time - t0));
        }

        /// <summary>
        /// The pets and mounts: every animal's model and clips, buying, one
        /// that collects bringing a drop to the bag, one that fights biting the
        /// monster fought and growing with its owner, every mount ridden (the
        /// seat, the gait, the speed), what takes the rider off, the window
        /// and the saved file.
        /// </summary>
        IEnumerator PetsWalk(Player p)
        {
            Note("PETS AND MOUNTS");
            Pets.Reset();
            Pets.Tick(p);
            int level0 = p.Level, exp0 = p.Exp, gold0 = p.Gold;
            var bag0 = (Stack[])Items.Bag.Clone();
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = null;
            Items.Version++;
            bool save0 = Save.Enabled;
            Save.Enabled = false;

            // every animal: its model, the clips its kind needs, sensible numbers
            int clipsMissing = 0;
            foreach (var d in Pets.All)
            {
                var prefab = G.Prefab(d.Model);
                Check(prefab != null, d.Name + ": no model " + d.Model);
                var names = new HashSet<string>();
                foreach (var c in G.Clips(d.Model)) names.Add(c.name);
                foreach (string need in d.Kind == "attack" ? new[] { "Idle", "Walk", "Run", "Attack" } : new[] { "Idle", "Walk", "Run" })
                    if (!names.Contains(need)) { clipsMissing++; Note("  " + d.Name + " has no clip " + need); }
                Check(d.Price > 0 && d.Scale > 0f, d.Name + ": price or size missing");
                if (d.Kind == "mount") Check(d.MountSpeed >= 0.3f && d.Seat.y > 0.5f, d.Name + ": speed " + d.MountSpeed + " seat " + d.Seat);
            }
            Note("  " + Pets.All.Count + " animals: " + Pets.Of("pickup").Count + " collect, " + Pets.Of("attack").Count + " fight, " + Pets.Of("mount").Count + " mounts; clips missing " + clipsMissing);
            Check(Pets.Of("pickup").Count == 5 && Pets.Of("attack").Count == 5 && Pets.Of("mount").Count == 10 && clipsMissing == 0, "the animals are not all there");

            // buying
            p.Gold = 100;
            var corgi = Pets.Get("pet_corgi");
            Check(PetUi.Press(corgi, p) != "" && !Pets.Owned.Contains("pet_corgi") && p.Gold == 100, "an animal was bought without the gold");
            p.Gold = 50000;
            Check(PetUi.Press(corgi, p) == "" && Pets.Owned.Contains("pet_corgi") && p.Gold == 50000 - corgi.Price, "the corgi could not be bought");
            Check(Pets.Buy(p, "pet_corgi") != "" && p.Gold == 50000 - corgi.Price, "an animal was bought twice");
            Check(Pets.Toggle(p, "pet_tiger") != "", "an animal that is not owned came out");

            // somewhere in the open, near a monster that can stand a few bites
            Monster prey = null;
            foreach (var m in Monster.All)
                if (m.Alive && !m.Boss && m.Level >= 3 && (prey == null || m.Level < prey.Level)) prey = m;
            if (prey == null) { Note("no monster to try the pets on"); yield break; }
            Vector3 start = G.P(J.Get(J.Get(G.World, "player"), "start"));
            Vector3 away = start - prey.Home;
            away.y = 0f;
            away = away.normalized;
            Vector3 spot = G.OnGround(prey.Home + away * 16f);
            p.Level = prey.Level;
            p.Hp = p.Stat("maxHP");
            p.HoldBlows = true;
            p.Target = null;
            p.Place(spot, Quaternion.LookRotation(away));
            CameraRig.I.SetView(p.transform.eulerAngles.y + 150f, 16f, 8f);
            yield return Frames(10);

            // one that collects: out, and it brings a drop lying eight metres off
            Check(PetUi.Press(corgi, p) == "" && Pets.IsOut("pet_corgi"), "the corgi did not come out");
            yield return Frames(3);
            var dog = PetActor.All.Find(a => a.Def == corgi);
            Check(dog != null, "no corgi in the world");
            if (dog != null)
            {
                Check(dog.Anim != null && dog.Anim.Has("Run"), "the corgi has no animation");
                foreach (var old in Drop.All.ToArray()) if (old != null) Destroy(old.gameObject);      // what earlier fights left lying about
                yield return Frames(2);
                int tails = Items.Count("foxTail"), had = dog.Collected;
                var dr = Drop.Spawn("foxTail", 3, p.transform.position + p.transform.right * 6f + p.transform.forward * 5f);
                float t0 = Time.time;
                bool shot = false;
                while (dr != null && Time.time - t0 < 8f)
                {
                    if (!shot && Time.time - t0 > 0.45f)
                    {
                        shot = true;
                        Note("  the corgi on its way: " + dog.AnimInfo() + ", carrying " + (dog.Carrying != null));
                        yield return Shot("90_pet_collect", 0);
                    }
                    yield return null;
                }
                Note("  a drop 8 m off was in the bag after " + (Time.time - t0).ToString("0.0") + " s; fox tails " + tails + " -> " + Items.Count("foxTail"));
                Check(dr == null && Items.Count("foxTail") == tails + 3 && dog.Collected == had + 1, "the corgi did not bring the drop (it collected " + (dog.Collected - had) + ")");
                // out of its range it stays where it is; a full bag is left alone
                var far = Drop.Spawn("foxTail", 1, p.transform.position + p.transform.forward * (corgi.Range + 6f));
                yield return Seconds(0.6f);
                Check(far != null && !far.Claimed, "a drop out of range was gone for");
                if (far != null) Destroy(far.gameObject);
                for (int i = 0; i < Items.Bag.Length; i++) if (Items.Bag[i] == null) Items.Bag[i] = new Stack("jackalPelt", Items.MaxStack("jackalPelt"));
                Items.Version++;
                var full = Drop.Spawn("boarTusk", 1, p.transform.position + p.transform.right * 4f);
                yield return Seconds(0.6f);
                Check(full != null && !full.Claimed, "a drop was gone for with a full bag");
                if (full != null) Destroy(full.gameObject);
                for (int i = 0; i < Items.Bag.Length; i++) if (Items.Bag[i] != null && Items.Bag[i].Key == "jackalPelt") Items.Bag[i] = null;
                Items.Version++;
                yield return Seconds(1.2f);
                Vector3 beside = dog.transform.position - p.transform.position;
                beside.y = 0f;
                Note("  back at its owner's side: " + beside.magnitude.ToString("0.0") + " m away");
                Check(beside.magnitude < 2.5f, "the corgi did not come back");
            }
            // what each one goes for first
            var kitten = Pets.Get("pet_kitten");
            var piglet = Pets.Get("pet_piglet");
            string gear = "";
            foreach (var kv in J.D(J.Get(Items.Data, "items"))) { if (Alchemy.Category(kv.Key) != "") { gear = kv.Key; break; } }
            Check(Pets.PickScore(kitten, 12f, gear, 1) < Pets.PickScore(kitten, 2f, "foxTail", 1), "the kitten does not go for gear first (" + gear + ")");
            Check(Pets.PickScore(piglet, 12f, gear, 1) < Pets.PickScore(piglet, 2f, "foxTail", 1) == (Economy.SellPrice(gear) > Economy.SellPrice("foxTail")), "the piglet does not go for the most valuable first");
            Check(float.IsInfinity(Pets.PickScore(kitten, kitten.Range + 1f, gear, 1)), "a drop out of range has a score");

            // one that fights: it bites the monster its owner fights, and only that
            var tiger = Pets.Get("pet_tiger");
            Check(PetUi.Press(tiger, p) == "" && PetUi.Press(tiger, p) == "" && Pets.IsOut("pet_tiger") && Pets.IsOut("pet_corgi"), "the tiger did not come out beside the corgi");
            yield return Frames(3);
            var cat = PetActor.All.Find(a => a.Def == tiger);
            Check(cat != null && cat.Level == 1, "no tiger in the world");

            // both stand in the bar at the top right, beside the minimap, with their pictures
            var barList = PetUi.BarPets();
            Check(barList.Count == 2 && barList[0] == corgi && barList[1] == tiger, "the bar beside the minimap does not show the corgi and the tiger");
            float barW = Hud.I.W;
            Rect slotA = PetUi.BarSlot(barW, 0, 2), slotB = PetUi.BarSlot(barW, 1, 2);
            Check(slotA.x > barW * 0.5f && slotA.xMax <= slotB.x && slotB.xMax <= barW - 204f && slotA.y >= 0f, "the pet portraits are not left of the minimap: " + slotA + " " + slotB);
            Check(PetUi.BarContains(slotB.center, barW) && !PetUi.BarContains(new Vector2(barW * 0.5f, 450f), barW), "the pet portraits do not take the mouse where they stand");
            yield return Frames(8);
            Check(Pets.ItemPicture(Pets.ItemOf("pet_corgi")) != null && Pets.ItemPicture(Pets.ItemOf("pet_tiger")) != null, "a pet portrait has no picture");
            yield return Shot("96_pet_bar", 2);
            if (cat != null)
            {
                float small = cat.Height;
                p.Place(G.OnGround(prey.transform.position + away * 5f), Quaternion.LookRotation(-away));
                CameraRig.I.SetView(p.transform.eulerAngles.y + 120f, 18f, 9f);
                p.Target = prey;
                yield return Seconds(1.0f);
                Check(cat.Bites == 0, "the tiger bit a monster its owner is not fighting");
                int hp0 = prey.Hp;
                long dealt0 = p.Dealt;
                // measured before the fight: a strong owner's tiger can end it within the three bites
                int xp0 = Pets.ExpOf("pet_tiger"), lv0 = Pets.Level("pet_tiger");
                p.Blow(prey, 0.02f, true);              // the fight is on
                long mine = p.Dealt - dealt0;
                float t0 = Time.time;
                bool shot = false;
                while (prey.Alive && cat.Bites < 3 && Time.time - t0 < 14f)
                {
                    if (p.Target != prey) p.Target = prey;
                    if (!p.Fighting(prey)) p.Blow(prey, 0.02f, true);
                    if (!shot && cat.Bites >= 1)
                    {
                        shot = true;
                        yield return Shot("91_pet_fight", 6);
                    }
                    yield return null;
                }
                float every = cat.Bites > 1 ? (Time.time - t0) / cat.Bites : 0f;
                Note("  the tiger: " + cat.Bites + " bites in " + (Time.time - t0).ToString("0.0") + " s (one every " + Pets.Cooldown(tiger.Cd, 1, p.MaxLevel).ToString("0.00") + " s at level 1), "
                    + prey.Title + " " + hp0 + " -> " + prey.Hp + " of " + prey.MaxHp + ", " + cat.AnimInfo() + (prey.StatusText != "" ? ", " + prey.StatusText : ""));
                Check(cat.Bites >= 3 || !prey.Alive, "the tiger did not bite");
                Check(p.Dealt - dealt0 > mine + 2, "the tiger's bites did no damage");
                // growing: the owner's kills feed it, it is never above its owner, and it gets larger
                if (prey.Alive) p.Raw(prey, prey.Hp + 10, Color.white);
                yield return Frames(3);
                Note("  after the kill: tiger level " + lv0 + " exp " + xp0 + " -> level " + Pets.Level("pet_tiger") + " exp " + Pets.ExpOf("pet_tiger") + " (next at " + Pets.ExpToNext(Pets.Level("pet_tiger")) + ")");
                Check(Pets.Level("pet_tiger") > lv0 || Pets.ExpOf("pet_tiger") > xp0, "the kill gave the tiger nothing");
                Check(Pets.ExpOf("pet_corgi") == 0 && Pets.Level("pet_corgi") == 1, "a pet that collects grew");
                int limit = Pets.MaxLevel(p.Level, p.MaxLevel);
                Pets.Grant("pet_tiger", 100000000, limit);
                Check(Pets.Level("pet_tiger") == limit && Pets.ExpOf("pet_tiger") == Pets.ExpToNext(limit) - 1, "the tiger is not held at its owner's level: " + Pets.Level("pet_tiger") + " of " + limit);
                cat.Grew();
                yield return Seconds(0.8f);
                Note("  at level " + cat.Level + " it stands " + cat.Height.ToString("0.00") + " m (" + small.ToString("0.00") + " m at level 1); a bite is "
                    + (Pets.BiteMult(tiger, 1, 60, 1f) * 100f).ToString("0") + " % of the attack at level 1, " + (Pets.BiteMult(tiger, 60, 60, 1f) * 100f).ToString("0") + " % at 60, "
                    + (Pets.BiteMult(Pets.Get("pet_wild_dog"), 60, 60, 0.4f) / Pets.BiteMult(Pets.Get("pet_wild_dog"), 60, 60, 0.6f)).ToString("0.00") + " x for the wild dog on weak prey");
                Check(limit <= 1 || cat.Height > small, "the tiger did not grow larger");
                Check(Mathf.Abs(Pets.BiteMult(tiger, 60, 60, 1f) - 0.975f) < 0.001f && Mathf.Abs(Pets.BiteMult(tiger, 1, 60, 1f) - 0.4125f) < 0.001f, "the bite numbers are not the game's");
                Check(Pets.ExpToNext(1) == 100 && Pets.ExpToNext(10) == Mathf.RoundToInt(100f * Mathf.Pow(10f, 1.85f)), "the pets' experience table is wrong");
            }
            p.Target = null;

            // riding: every mount, the seat, the gait, the speed
            p.Place(spot, Quaternion.LookRotation(away));
            yield return Frames(5);
            float onFoot = 0f;
            yield return Ride(p, spot + away * 60f, 1.2f, v => onFoot = v);
            p.Place(spot, Quaternion.LookRotation(away));
            p.WalkTo(spot);
            yield return Frames(5);
            Note("  on foot " + onFoot.ToString("0.00") + " m/s");
            int mountNo = 0;
            foreach (var d in Pets.Of("mount"))
            {
                Check(Pets.Buy(p, d.Id) == "", d.Name + " could not be bought");
                Check(PetUi.Press(d, p) == "" && p.Mounted && MountActor.Me != null && MountActor.Me.Def == d, d.Name + " could not be ridden");
                if (MountActor.Me == null) continue;
                yield return Seconds(0.5f);
                var w = Wardrobe.Me;
                float hip = w.Bone("pelvis").position.y - p.transform.position.y;
                float feet = (w.Bone("foot_l").position - w.Bone("foot_r").position).magnitude;
                float gapStill = MountActor.Me.SeatGap();
                string gait0 = MountActor.Me.Gait;
                CameraRig.I.SetView(p.transform.eulerAngles.y + 125f, 10f, 7.5f);
                yield return Shot("94_mount_" + mountNo.ToString("00") + "_" + d.Id.Substring(6), 4);
                float riding = 0f;
                string gait = "";
                float gap = 0f;
                yield return Ride(p, spot + away * 70f, 1.2f, v => { riding = v; gait = MountActor.Me != null ? MountActor.Me.Gait : "?"; gap = MountActor.Me != null ? MountActor.Me.SeatGap() : 9f; });
                if (mountNo == 1) yield return Shot("92_mount_gallop", 0);
                Note("  " + d.Name + ": hip " + hip.ToString("0.00") + " m up, feet " + feet.ToString("0.00") + " m apart, standing '" + gait0 + "', riding '" + gait + "' at " + riding.ToString("0.00") + " m/s ("
                    + (riding / Mathf.Max(0.01f, onFoot)).ToString("0.00") + " x, should be " + (1f + d.MountSpeed).ToString("0.00") + "), hip off the saddle " + (gapStill * 1000f).ToString("0") + " / " + (gap * 1000f).ToString("0") + " mm");
                Check(hip > 0.7f && hip < 2.6f, d.Name + ": the rider's hip is " + hip.ToString("0.00") + " m up");
                Check(gapStill < 0.02f && gap < 0.02f, d.Name + ": the rider is off the saddle");
                Check(gait0 == "Idle" && gait == "Run", d.Name + ": gaits '" + gait0 + "' / '" + gait + "'");
                Check(Mathf.Abs(riding / Mathf.Max(0.01f, onFoot) - (1f + d.MountSpeed)) < 0.09f, d.Name + ": riding is " + (riding / Mathf.Max(0.01f, onFoot)).ToString("0.00") + " x walking");
                Check(feet > 0.35f, d.Name + ": the rider's legs are not astride");
                p.Place(spot, Quaternion.LookRotation(away));
                p.WalkTo(spot);
                mountNo++;
                yield return Frames(2);
            }
            // one mount at a time; off it, the rider stands on the ground as before
            Check(MountActor.Me != null && p.GetComponentsInChildren<MountActor>().Length == 1, "more than one mount under the rider");
            Check(PetUi.Press(Pets.Mount, p) == "" && !p.Mounted, "the rider could not dismount");
            yield return Frames(3);
            Check(MountActor.Me == null && Wardrobe.Me.transform.localPosition.magnitude < 0.001f, "off the mount the body is not back on the ground");
            float after = 0f;
            yield return Ride(p, spot + away * 60f, 0.8f, v => after = v);
            Check(Mathf.Abs(after - onFoot) < 0.5f, "off the mount the character still moves at " + after.ToString("0.0") + " m/s");
            // attacking takes the rider off; so does a skill; so does falling
            var horse = Pets.Get("mount_black_stallion");
            p.HoldBlows = false;
            Monster near = null;
            foreach (var m in Monster.All)
                if (m.Alive && !m.Boss && (near == null || (m.transform.position - p.transform.position).sqrMagnitude < (near.transform.position - p.transform.position).sqrMagnitude)) near = m;
            if (near != null)
            {
                p.Place(G.OnGround(near.transform.position + away * 2f), Quaternion.LookRotation(-away));
                PetUi.Press(horse, p);
                yield return Frames(3);
                Check(p.Mounted, "not riding before the fight");
                p.Target = near;
                float t0 = Time.time;
                while (p.Mounted && Time.time - t0 < 3f) yield return null;
                Check(!p.Mounted && MountActor.Me == null, "attacking did not take the rider off the mount");
                p.HoldBlows = true;
                p.Target = null;
            }
            p.HoldBlows = true;
            PetUi.Press(horse, p);
            yield return Frames(3);
            int hp = p.Hp;
            p.TakeHit(p.Hp + 50, false, null);
            Check(!p.Alive && !p.Mounted, "falling did not take the rider off the mount");
            float fell = Time.time;
            while (!p.Alive && Time.time - fell < 8f) yield return null;
            Check(p.Alive, "the character did not get up again");
            p.Target = null;

            // the saved file
            PetUi.Press(horse, p);
            string was = Pets.ToJson(), json = Save.ToJson(p);
            Pets.Reset();
            Pets.Tick(p);
            yield return Frames(2);
            Check(PetActor.All.Count == 0 && MountActor.Me == null && !p.Mounted, "sent away, the animals are still there");
            Save.Apply(p, json);
            yield return Frames(3);
            Note("  saved: " + was);
            Check(Pets.ToJson() == was && PetActor.All.Count == 2 && MountActor.Me != null && Pets.Level("pet_tiger") == Pets.MaxLevel(p.Level, p.MaxLevel), "the animals are not the same after the file is read back");
            int lvSaved = p.Level;
            Save.Apply(p, json.Replace("\"level\":" + lvSaved, "\"level\":1"));
            Check(Pets.Level("pet_tiger") == 1, "a pet read from a file is above its owner: " + Pets.Level("pet_tiger"));
            Save.Apply(p, "{\"v\":4,\"level\":" + lvSaved + ",\"exp\":0,\"gold\":" + p.Gold + ",\"worn\":{},\"bag\":[]}");
            Check(Pets.Owned.Count == 0 && !p.Mounted, "a file from before the pets leaves animals behind");
            Save.Apply(p, json);
            yield return Frames(3);

            // the window: three pages, every animal's picture
            p.Place(G.OnGroundMin(start), Quaternion.identity);
            CameraRig.I.SetView(p.transform.eulerAngles.y + 150f, 14f, 8f);
            yield return Frames(4);
            PetUi.Show(true);
            for (int tab = 0; tab < 3; tab++)
            {
                PetUi.Tab = tab;
                yield return Frames(14);
                yield return Shot("95_pets_" + new[] { "collectors", "fighters", "mounts" }[tab], 4);
            }
            Note("  window: " + PetUi.IconCount + " pictures of animals");
            Check(PetUi.IconCount == Pets.All.Count, "not every animal has its picture");
            PetUi.Show(false);

            // leave things as they were
            Pets.Reset();
            Pets.Tick(p);
            p.HoldBlows = false;
            p.Level = level0;
            p.Exp = exp0;
            p.Gold = gold0;
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = bag0[i];
            Items.Version++;
            p.EquipmentChanged();
            p.Hp = p.Stat("maxHP");
            Save.Enabled = save0;
            p.Place(G.OnGroundMin(start), Quaternion.identity);
            yield return Frames(6);
        }

        /// <summary>
        /// The Item Mall: F10 asks, Yes opens; the pages and their cards with
        /// their pictures; the search; a piece tried on, bought, worn and taken
        /// off; a piece of the other body refused; the animals; the lists; the
        /// file; the keys held back while it is open; and a portrait of every
        /// dress, from the front and from behind.
        /// </summary>
        IEnumerator MallWalk(Player p)
        {
            Note("ITEM MALL");
            Hud.I.CloseWindows();
            bool save0 = Save.Enabled;
            Save.Enabled = false;
            p.ClearBuffs();
            p.Target = null;
            Looks.Reset();
            Pets.Reset();
            Pets.Tick(p);
            Mall.Reset();
            p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
            p.EquipmentChanged();
            yield return Frames(3);
            var wd = Wardrobe.Me;
            Check(wd != null, "no wardrobe");
            if (wd == null) yield break;

            // the catalogue
            int hats = Mall.Of("avatar", "hat").Count, dresses = Mall.Of("avatar", "dress").Count, atts = Mall.Of("avatar", "att").Count;
            int growth = Mall.Of("pet", "growth").Count, ability = Mall.Of("pet", "ability").Count, vehicles = Mall.Of("pet", "vehicle").Count;
            Note("  catalogue " + Mall.Items.Count + ": hats " + hats + ", dresses " + dresses + ", attachments " + atts + ", growth pets " + growth + ", ability pets " + ability + ", vehicles " + vehicles
                + "; Silk " + Mall.Silk + (Mall.TestMode ? " (test mode)" : ""));
            Check(hats == 20 && dresses == 20 && atts == 20 && growth == 5 && ability == 5 && vehicles == 10, "the mall's catalogue is not whole");
            foreach (var it in Mall.Items) Check(it.Name != "" && it.Price > 0, it.Id + " has no name or price");

            // F10 asks first; No leaves the world as it was
            KeyboardInputManager.Press(KeyCode.F10);
            yield return Frames(3);
            bool asked = MallUi.Asking && !MallUi.Open;
            yield return Frames(14);
            yield return Shot("mall_01_ask", 2);
            MallUi.Answer(false);
            yield return Frames(2);
            bool refused = !MallUi.Busy && p.Controls;
            KeyboardInputManager.Press(KeyCode.F10);
            yield return Frames(3);
            bool asked2 = MallUi.Asking;
            MallUi.Answer(true);
            yield return Frames(3);
            Note("  F10 asks " + asked + ", No closes " + refused + ", asks again " + asked2 + ", Yes opens " + MallUi.Open + ", the world's keys held back " + !p.Controls);
            Check(asked && refused && asked2 && MallUi.Open && !p.Controls && MMORPGWindowManager.IsOpen("mall"), "F10 does not open the mall as it should");

            // the keys of the other windows do nothing while it is open
            KeyboardInputManager.Press(KeyCode.S);
            yield return Frames(3);
            Check(!SkillWindowController.Open && MallUi.Open, "the Skill window opened over the mall");

            // the main page and its pictures
            MallUi.Go(-1);
            var page = MallUi.Shown();
            yield return WaitFor(() => Pictures(page) == page.Count, 60f);
            Note("  main page: " + page.Count + " cards, pictures " + Pictures(page) + ", studio at work " + MallUi.Shooting);
            Check(page.Count >= 12 && Pictures(page) == page.Count, "the main page lacks cards or pictures");
            yield return Shot("mall_02_main", 6);

            // the dresses: twenty cards, the pieces of this body first
            MallUi.Go(0, 1);
            page = MallUi.Shown();
            yield return WaitFor(() => Pictures(page) == page.Count, 90f);
            bool mineFirst = page.Count == 20 && page[0].Gender == Looks.Gender && page[10].Gender != Looks.Gender;
            Note("  dress page: " + page.Count + " cards, pictures " + Pictures(page) + ", this body's first " + mineFirst + "; " + MallUi.PageName);
            Check(page.Count == 20 && Pictures(page) == 20 && mineFirst, "the dress page is not whole");
            yield return Shot("mall_03_dress", 6);

            // a click tries a dress on: the figure wears it, nothing is owned
            var dress = page[0];
            string part = Looks.Part(dress.Theme, "dress");
            MallUi.Click(dress, false, p);
            yield return Frames(4);
            bool tried = wd.Shown(part), ownedYet = Mall.Owned(dress);
            Note("  " + dress.Name + " tried on: shown " + tried + ", owned " + ownedYet + ", state " + Mall.State(dress) + ", button " + Mall.ButtonText(dress) + ", shaders " + wd.Shaders());
            Note("  fabric: " + Fabrics.LastSpan + "; garments prepared " + Fabrics.Garments + ", fabrics made " + Fabrics.Count + ", patterns painted " + Fabrics.Tiles + "; kinds " + wd.Kinds(part));
            Check(tried && !ownedYet && Mall.State(dress) == "1 Unit" && Mall.ButtonText(dress) == "Buy", "trying a dress on in the mall went wrong");
            Check(wd.Shaders().Contains("Jade/Fabric") && Fabrics.Garments > 0 && wd.Kinds(part).Contains("fabric:"), "the dress is not made of the new fabrics: " + wd.Kinds(part));
            yield return Shot("mall_04_try", 8);

            // Original: the character as it is
            MallUi.Original();
            yield return Frames(3);
            Check(!wd.Shown(part) && !Looks.TryingAny, "Original did not take the tried dress off");

            // a double click buys it and puts it on; the button then takes it off and puts it on again
            int silk0 = Mall.Silk;
            MallUi.Click(dress, true, p);
            yield return Frames(4);
            bool bought = Mall.Owned(dress) && Mall.Active(dress) && wd.Shown(part) && Mall.Log.Count == 1 && Mall.State(dress) == "Worn";
            string note1 = MallUi.Note;
            MallUi.Press(p);
            yield return Frames(3);
            bool off = !Mall.Active(dress) && !wd.Shown(part) && Mall.State(dress) == "Owned" && Mall.ButtonText(dress) == "Wear";
            MallUi.Press(p);
            yield return Frames(3);
            bool on = Mall.Active(dress) && wd.Shown(part) && Mall.Log.Count == 1;
            Note("  double click: \"" + note1 + "\" bought and worn " + bought + ", taken off " + off + ", worn again without buying twice " + on + ", Silk " + silk0 + " -> " + Mall.Silk
                + ", in the look window's wardrobe " + Looks.Has(dress.Theme, "dress"));
            Check(bought && off && on && Looks.Has(dress.Theme, "dress"), "buying and wearing a dress went wrong");
            MallUi.ListTab = 0;
            yield return Shot("mall_05_bought", 6);

            // a piece cut for the other body is shown but cannot be bought
            var other = page[10];
            MallUi.Click(other, true, p);
            yield return Frames(3);
            Note("  " + other.Name + " (the other body): state " + Mall.State(other) + ", button " + Mall.ButtonText(other) + ", note \"" + MallUi.Note + "\"");
            Check(!MallUi.NoteGood && Mall.Log.Count == 1 && Mall.State(other).EndsWith("only") && Looks.Dress == dress.Theme, "a piece for the other body was bought");

            // a hat and an attachment over the dress
            MallUi.Go(0, 0);
            page = MallUi.Shown();
            yield return WaitFor(() => Pictures(page) == page.Count, 90f);
            MallUi.Click(page[1], true, p);
            yield return Frames(4);
            Check(Mall.Active(page[1]) && wd.Shown(Looks.Part(page[1].Theme, "hat")), "the hat was not put on");
            yield return Shot("mall_06_hat", 6);
            MallUi.Go(0, 2);
            page = MallUi.Shown();
            yield return WaitFor(() => Pictures(page) == page.Count, 90f);
            MallUi.Click(page[2], true, p);
            yield return Frames(4);
            Check(Mall.Active(page[2]) && wd.Shown(Looks.Part(page[2].Theme, "att")), "the attachment was not put on");
            MallUi.ListTab = 1;
            yield return Shot("mall_07_attachment", 6);
            Note("  worn now: dress " + Looks.Dress + ", hat " + Looks.Hat + ", attachment " + Looks.Extra + "; bought " + Mall.Log.Count + ", obtained " + Mall.Obtained().Count);
            Check(Mall.Log.Count == 3 && Mall.Obtained().Count == 3, "the lists do not hold the three pieces");

            // the animals: a growth pet called and sent back, an ability pet, a vehicle
            for (int s = 0; s < 3; s++)
            {
                MallUi.Go(1, s);
                page = MallUi.Shown();
                yield return WaitFor(() => Pictures(page) == page.Count, 60f);
                var pet = page[0];
                MallUi.Click(pet, false, p);
                yield return Frames(4);
                string b0 = Mall.ButtonText(pet);
                MallUi.Press(p);                                   // buys
                yield return Frames(3);
                bool ownedNow = Mall.Owned(pet) && !Pets.IsOut(pet.Id) && Mall.State(pet) == "Owned";
                MallUi.Press(p);                                   // calls (or mounts)
                yield return Frames(6);
                bool outNow = ownedNow && Pets.IsOut(pet.Id);
                string b1 = Mall.ButtonText(pet), st = Mall.State(pet);
                Note("  " + MallUi.PageName + ": " + page.Count + " cards; " + pet.Name + " " + b0 + " -> out " + outNow + ", state " + st + ", button " + b1 + (s == 2 ? ", riding " + (MountActor.Me != null) : ""));
                Check(page.Count == (s == 2 ? 10 : 5) && b0 == "Buy" && outNow && st == "Out", "an animal of the mall could not be bought and called: " + pet.Name);
                if (s == 2) Check(MountActor.Me != null && b1 == "Dismount", "the vehicle is not ridden");
                yield return Shot("mall_" + (8 + s).ToString("00") + "_" + Mall.Subs[1][s], 6);
                MallUi.Press(p);
                yield return Frames(6);
                Check(!Pets.IsOut(pet.Id) && Mall.State(pet) == "Owned", pet.Name + " did not go back");
                // bought, its summon item lies in the bag; used there, it calls the animal and sends it back
                string call = Pets.ItemOf(pet.Id);
                int at = Array.FindIndex(Items.Bag, e => e != null && e.Key == call);
                Check(Items.Count(call) == 1 && at >= 0 && Items.Kind(call) == "pet", pet.Name + " left no summon item in the bag");
                if (at >= 0)
                {
                    p.UseBagSlot(at);
                    yield return Frames(4);
                    bool came = Pets.IsOut(pet.Id);
                    p.UseBagSlot(at);
                    yield return Frames(4);
                    Note("  bag: " + Items.Name(call) + " in slot " + at + ", called " + came + ", sent back " + !Pets.IsOut(pet.Id) + ", still in the bag " + (Items.Count(call) == 1));
                    Check(came && !Pets.IsOut(pet.Id) && Items.Count(call) == 1, "the summon item of " + pet.Name + " does not call it and send it back");
                    bool sold = Economy.Sell(p, at, out string _);
                    Check(!sold && Items.Count(call) == 1, "a summon item could be sold");
                    // one that went missing comes back for an animal that is owned
                    Items.Bag[at] = null;
                    Check(Pets.StockBag() == 1 && Items.Count(call) == 1, "a missing summon item was not put back");
                }
            }
            Check(MountActor.Me == null, "still mounted after Dismount");

            // the search
            int moon = MallUi.Search("moon"), none = MallUi.Search("zzzz");
            int all = MallUi.Search("a");
            Note("  search: \"moon\" " + moon + ", \"zzzz\" " + none + " (\"" + MallUi.Note + "\"), \"a\" " + all);
            Check(moon >= 2 && none == 0 && all > moon, "the search does not find by name");
            MallUi.Search("wolf");
            page = MallUi.Shown();
            yield return WaitFor(() => Pictures(page) == page.Count, 60f);
            yield return Shot("mall_11_search", 6);

            // the file: what was bought comes back
            string json = Mall.ToJson(), look = Looks.ToJson();
            int log0 = Mall.Log.Count;
            string first = Mall.Log[0].Name;
            Mall.Reset();
            bool emptied = Mall.Log.Count == 0;
            Mall.FromSave(MiniJson.Parse(json));
            Note("  file: " + json.Length + " characters, list emptied " + emptied + ", back " + Mall.Log.Count + " of " + log0 + ", newest \"" + Mall.Log[0].Name + "\"");
            Check(emptied && Mall.Log.Count == log0 && Mall.Log[0].Name == first && look.Contains(dress.Theme), "the mall's list does not survive the file");

            // Take off all, then Esc closes the mall and what was only tried goes with it
            MallUi.Go(0, 1);
            page = MallUi.Shown();
            Mall.TakeOffAll();
            MallUi.Click(page[3], false, p);
            yield return Frames(3);
            bool triedAgain = wd.Shown(Looks.Part(page[3].Theme, "dress"));
            bool used = MMORPGWindowManager.Escape();
            yield return Frames(3);
            Note("  Esc: used " + used + ", mall open " + MallUi.Busy + ", tried piece shown before " + triedAgain + " and after " + wd.Shown(Looks.Part(page[3].Theme, "dress")) + ", keys back " + p.Controls);
            Check(used && !MallUi.Busy && triedAgain && !wd.Shown(Looks.Part(page[3].Theme, "dress")) && p.Controls && !MMORPGWindowManager.MenuOpen, "Esc does not close the mall cleanly");
            yield return Frames(20);

            // every dress on its figure, from the front and from behind
            int shots = 0;
            foreach (var it in Mall.Of("avatar", "dress"))
            {
                for (int side = 0; side < 2; side++)
                {
                    var tex = MallUi.Portrait(it, 360, 600, side == 0 ? 14f : 194f);
                    if (tex == null) continue;
                    File.WriteAllBytes(Path.Combine(dir, "dress_" + it.Id + (side == 0 ? "_front" : "_back") + ".png"), tex.EncodeToPNG());
                    Destroy(tex);
                    shots++;
                    yield return null;
                }
            }
            Note("  dress portraits " + shots + "; garments prepared " + Fabrics.Garments + ", fabrics made " + Fabrics.Count + ", patterns painted " + Fabrics.Tiles);
            Check(shots == 40, "not every dress has its portraits");

            // three dresses in the world's own light
            Hud.I.Hidden = true;
            float yaw = p.transform.eulerAngles.y + 200f;
            foreach (int i in new[] { 1, 5, 8 })
            {
                Looks.Wear(0, Looks.Themes[i].Key);
                Looks.Touch();
                yield return Frames(3);
                CameraRig.I.SetView(yaw, 8f, 3.1f);
                yield return Shot("mall_world_" + Looks.Themes[i].Key, 6);
            }
            Looks.SetGender(1 - Looks.Gender);
            yield return Frames(3);
            foreach (int i in new[] { 1, 4, 9 })
            {
                Looks.Wear(0, Looks.Themes[i].Key);
                Looks.Touch();
                yield return Frames(3);
                CameraRig.I.SetView(yaw, 8f, 3.1f);
                yield return Shot("mall_world_f_" + Looks.Themes[i].Key, 6);
            }
            Looks.SetGender(1 - Looks.Gender);
            Hud.I.Hidden = false;
            // the bag with the three summon items, each with the animal's own picture
            Hud.I.CloseWindows();
            BagUi.BagOpen = true;
            string firstCall = Pets.ItemOf(Mall.Of("pet", "growth")[0].Id);
            yield return WaitFor(() => Pets.ItemPicture(firstCall) != null, 20f);
            Check(Pets.ItemPicture(firstCall) != null && Icons.For(firstCall) == Pets.ItemPicture(firstCall), "a summon item has no picture of its animal");
            yield return Shot("mall_bag_pets", 8);
            BagUi.BagOpen = false;
            for (int i = 0; i < Items.Bag.Length; i++)
                if (Items.Bag[i] != null && Items.Kind(Items.Bag[i].Key) == "pet") Items.Bag[i] = null;
            Items.Version++;
            Looks.Reset();
            Pets.Reset();
            Pets.Tick(p);
            Mall.Reset();
            p.EquipmentChanged();
            Save.Enabled = save0;
            yield return Frames(3);
        }

        /// <summary>
        /// The status frame in the corner: the painted plate, ring and bars, the
        /// live face, a blow's trail, the pulse of a low life, the signs of what
        /// strengthens the character with their clock hands, the flash of a new
        /// level, and the target's bar.
        /// </summary>
        IEnumerator StatusWalk(Player p)
        {
            Note("STATUS FRAME");
            Hud.I.CloseWindows();
            bool save0 = Save.Enabled, deathless0 = p.Deathless;
            Save.Enabled = false;
            p.Deathless = true;
            p.ClearBuffs();
            p.Target = null;
            int level0 = p.Level, exp0 = p.Exp;
            p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
            p.Hp = p.Stat("maxHP");
            p.Mp = p.Stat("maxMP");
            yield return Frames(6);
            StatusUi.Snap();
            yield return Frames(4);

            // painted, and a face in the ring that is not one flat colour
            int tones = 0;
            if (StatusUi.Face != null)
            {
                var old = RenderTexture.active;
                RenderTexture.active = StatusUi.Face;
                var tex = new Texture2D(StatusUi.Face.width, StatusUi.Face.height, TextureFormat.RGB24, false);
                tex.ReadPixels(new Rect(0f, 0f, tex.width, tex.height), 0, 0);
                tex.Apply();
                RenderTexture.active = old;
                var seenTones = new HashSet<int>();
                foreach (var c in tex.GetPixels32()) seenTones.Add((c.r >> 4) << 8 | (c.g >> 4) << 4 | (c.b >> 4));
                tones = seenTones.Count;
                File.WriteAllBytes(Path.Combine(dir, "status_face.png"), tex.EncodeToPNG());
                Destroy(tex);
            }
            Note("  painted " + StatusUi.Painted + ", face " + (StatusUi.Face != null) + " with " + tones + " tones; life shown " + StatusUi.Hp.Shown.ToString("0.00") + ", spirit " + StatusUi.Mp.Shown.ToString("0.00"));
            Check(StatusUi.Painted && StatusUi.Face != null && tones > 24, "the status frame is not painted, or the face is empty");
            Check(Mathf.Abs(StatusUi.Hp.Shown - 1f) < 0.01f && Mathf.Abs(StatusUi.Mp.Shown - 1f) < 0.01f, "the bars are not full at full life");
            yield return Shot("status_01_full", 4);

            // a blow: the bar eases down and the pale trail stays behind it for a moment
            int max = p.Stat("maxHP");
            p.Hp = Mathf.RoundToInt(max * 0.55f);
            p.Mp = Mathf.RoundToInt(p.Stat("maxMP") * 0.4f);
            yield return Frames(2);
            float shownSoon = StatusUi.Hp.Shown, trailSoon = StatusUi.Hp.Trail;
            yield return Shot("status_02_blow", 1);
            yield return WaitFor(() => Mathf.Abs(StatusUi.Hp.Shown - StatusUi.Hp.Frac) < 0.01f && StatusUi.Hp.Trail - StatusUi.Hp.Shown < 0.01f, 8f);
            Note("  blow to 55 %: just after shown " + shownSoon.ToString("0.00") + " trail " + trailSoon.ToString("0.00") + "; settled shown " + StatusUi.Hp.Shown.ToString("0.00") + " trail " + StatusUi.Hp.Trail.ToString("0.00"));
            Check(shownSoon > 0.56f && shownSoon < 1f && trailSoon > shownSoon + 0.05f, "the life does not ease down with a trail behind it");
            Check(Mathf.Abs(StatusUi.Hp.Shown - StatusUi.Hp.Frac) < 0.03f && StatusUi.Hp.Trail - StatusUi.Hp.Shown < 0.03f && StatusUi.Hp.Frac < 0.9f, "the life bar does not settle on the real life");

            // what strengthens the character: signs beside the frame, each with its clock hand
            var signs = new List<SkillDef>();
            foreach (var d in Skills.All)
                if ((d.Act == "imbue" || d.Act == "ward" || d.Act == "body") && signs.Count < 4 && !signs.Exists(o => o.Act == d.Act && o.Element == d.Element)) signs.Add(d);
            float[] spans = { 10f, 30f, 120f, 8f };
            float[] lefts = { 7f, 12f, 95f, 2.4f };
            for (int i = 0; i < signs.Count; i++)
                p.AddBuff(new Player.Buff { Id = signs[i].Id, Name = signs[i].Name, Span = spans[i], Left = lefts[i] });
            yield return Frames(2);
            Rect b0 = StatusUi.BuffRect(Hud.I.W, 0), b1 = StatusUi.BuffRect(Hud.I.W, 1);
            bool beside = b0.x > StatusUi.FrameRect.xMax && b0.y < StatusUi.FrameRect.yMax && b1.x > b0.xMax;
            Note("  strengthenings " + p.Buffs.Count + " (" + string.Join(", ", signs.ConvertAll(d => d.Name).ToArray()) + "): first at " + b0 + ", beside the frame " + beside);
            Check(p.Buffs.Count == signs.Count && signs.Count >= 3 && beside, "the signs of the strengthenings are not beside the frame");
            yield return Shot("status_03_buffs_in", 1);
            yield return Shot("status_04_buffs", 3);
            int before = p.Buffs.Count;
            yield return WaitFor(() => p.Buffs.Count < before, 6f);
            Note("  the shortest one ran out: " + before + " -> " + p.Buffs.Count);
            Check(p.Buffs.Count == before - 1, "a strengthening did not run out");

            // low life pulses
            p.Hp = Mathf.Max(1, Mathf.RoundToInt(max * 0.15f));
            yield return WaitFor(() => StatusUi.Hp.Shown < 0.2f, 6f);
            yield return Shot("status_05_low", 2);

            // a new level: the ring flashes
            p.Hp = max;
            p.Level = Mathf.Min(p.MaxLevel, p.Level + 1);
            yield return Frames(2);
            float flash = StatusUi.Glow;
            yield return Shot("status_06_level", 1);
            yield return WaitFor(() => StatusUi.Glow <= 0f, 6f);
            Note("  new level: flash " + flash.ToString("0.00") + ", gone " + (StatusUi.Glow <= 0f));
            Check(flash > 0.3f && StatusUi.Glow <= 0f, "the ring does not flash on a new level");

            // the target's bar
            Monster near = null;
            foreach (var m in Monster.All)
                if (m != null && m.Alive && (near == null || (m.transform.position - p.transform.position).sqrMagnitude < (near.transform.position - p.transform.position).sqrMagnitude)) near = m;
            if (near != null)
            {
                p.Target = near;
                yield return Frames(3);
                Note("  target " + near.Title + ": bar shown " + StatusUi.Foe.Shown.ToString("0.00"));
                Check(Mathf.Abs(StatusUi.Foe.Shown - near.Hp / (float)Mathf.Max(1, near.MaxHp)) < 0.02f, "the target's bar does not show its life");
                yield return Shot("status_07_target", 3);
                p.Target = null;
            }
            p.ClearBuffs();
            p.Level = level0;
            p.Exp = exp0;
            p.Hp = p.Stat("maxHP");
            p.Mp = p.Stat("maxMP");
            p.Deathless = deathless0;
            Save.Enabled = save0;
            yield return Frames(3);
        }

        /// <summary>
        /// The inventory window: the pages down the left and the figure with
        /// what it wears round it, the Avatar slots and their wardrobe, wearing
        /// and taking off, sorting, and how it folds or makes room for the
        /// Character window, alchemy and a merchant.
        /// </summary>
        IEnumerator BagWalk(Player p)
        {
            Note("INVENTORY");
            Hud.I.CloseWindows();
            bool save0 = Save.Enabled;
            Save.Enabled = false;
            p.ClearBuffs();
            p.Target = null;
            int level0 = p.Level, gold0 = p.Gold;
            var bag0 = (Stack[])Items.Bag.Clone();
            var slots = new List<string>(Items.Slots) { "earring2" };
            var worn0 = new Dictionary<string, Stack>();
            foreach (string s in slots) worn0[s] = Items.WornPiece(s);
            var owned0 = new HashSet<string>(Looks.Owned);
            string dress0 = Looks.Dress, hat0 = Looks.Hat, extra0 = Looks.Extra;
            float turn0 = CharacterModelPreview.Turn, zoom0 = CharacterModelPreview.Zoom;
            p.Level = 30;
            p.Gold = 1234567;
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = null;
            Looks.Wear(0, "");
            Looks.Wear(1, "");
            Looks.Wear(2, "");
            p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
            CharacterModelPreview.Turn = 200f;
            CharacterModelPreview.Zoom = 0f;

            // what goes into the bag: a piece for every slot the character can wear at this level, and things that stack
            var pieces = new List<string>();
            foreach (string want in new[] { "weapon", "shield", "head", "shoulders", "chest", "hands", "legs", "feet", "earring", "earring", "necklace", "ring", "ring" })
            {
                string best = "";
                int bestLevel = -1;
                foreach (var kv in J.D(J.Get(Items.Data, "items")))
                {
                    if (J.S(kv.Value, "kind") != "equip" || J.S(kv.Value, "slot") != want || pieces.Contains(kv.Key)) continue;
                    int lv = J.I(kv.Value, "level", 1);
                    if (lv > p.Level || lv <= bestLevel || !Items.CanUseClass(kv.Value)) continue;
                    if (want == "weapon" && Arms.Of(kv.Key)?.Shape != "dao") continue;      // a dao leaves a hand for the shield
                    best = kv.Key;
                    bestLevel = lv;
                }
                if (best != "") pieces.Add(best);
            }
            foreach (string k in pieces) Items.Add(k, 1);
            Items.Add("hpPotion", 37);
            Items.Add("mpPotion", 12);
            foreach (string k in new[] { "foxTail", "jackalPelt", "boarHide", "attr_fire", "astral_stone", "protector_elixir", "oldTusk" })
                if (Items.Has(k)) Items.Add(k, k.Length % 7 + 2);
            p.EquipmentChanged();
            yield return Frames(3);

            // ---- I opens it: the pages on the left, the figure and its slots on the right
            yield return Key(KeyCode.I);
            yield return Frames(8);
            float W = Hud.I.W;
            Rect win = BagUi.BagRect(W), well = BagUi.WellRect(win), doll = BagUi.DollRect(win), fig = BagUi.FigureRect(win);
            int filled = CharacterModelPreview.Filled();
            Note("  open " + BagUi.BagOpen + ", folded " + BagUi.Folded + ", window " + win + "; page " + Items.Cols + " x " + Items.Rows + " of " + Items.Pages + "; figure shown " + CharacterModelPreview.Shown + " filling " + filled + " px");
            Check(BagUi.BagOpen && !BagUi.Folded && BagUi.ShowsFigure, "I does not open the whole inventory");
            Check(Items.Cols == 4 && Items.Rows == 8 && Items.Pages == 3 && Items.Bag.Length == 96, "a page is not four across and eight down");
            Check(CharacterModelPreview.Shown && filled > 15000, "the figure is not in the inventory's picture");
            bool inside = win.x >= 0f && win.xMax <= W && win.y >= 204f && win.yMax <= Hud.RefH - 44f;
            bool clearOfBar = !win.Overlaps(SkillBarController.BarArea(W));
            bool pagesLeft = well.xMax < doll.x && Contained(win, well) && Contained(win, doll) && Contained(well, BagUi.CellRect(win, 0)) && Contained(well, BagUi.CellRect(win, Items.PageSize - 1)) && Contained(win, BagUi.FootRect(win));
            Check(inside && clearOfBar, "the inventory is not clear of the map, the skill bar and the screen's edge: " + win);
            Check(pagesLeft, "the pages are not on the left with the figure's panel on their right");

            // every slot has its place: weapon and shield above, a column either side, nothing over the figure or each other
            var rects = new List<Rect>();
            string places = "";
            bool placed = true;
            foreach (string s in slots)
            {
                Rect r = BagUi.DollSlot(win, s);
                if (r.width <= 0f || !Contained(doll, r) || r.Overlaps(fig)) placed = false;
                foreach (Rect o in rects) if (o.Overlaps(r)) placed = false;
                rects.Add(r);
                places += s + " " + Mathf.RoundToInt(r.x - doll.x) + "," + Mathf.RoundToInt(r.y - doll.y) + "  ";
            }
            for (int n = 0; n < 3; n++)
            {
                Rect r = BagUi.AvatarRect(win, n);
                if (!Contained(doll, r) || r.y < fig.yMax || r.Overlaps(BagUi.TurnRect(win))) placed = false;
                foreach (Rect o in rects) if (o.Overlaps(r)) placed = false;
                rects.Add(r);
            }
            Rect rw = BagUi.DollSlot(win, "weapon"), rs = BagUi.DollSlot(win, "shield"), rh = BagUi.DollSlot(win, "head"), rc = BagUi.DollSlot(win, "chest"), rl = BagUi.DollSlot(win, "legs");
            Rect re = BagUi.DollSlot(win, "earring"), rr = BagUi.DollSlot(win, "ring"), rsh = BagUi.DollSlot(win, "shoulders"), rha = BagUi.DollSlot(win, "hands"), rf = BagUi.DollSlot(win, "feet"), rn = BagUi.DollSlot(win, "necklace"), rr2 = BagUi.DollSlot(win, "ring2");
            bool layout = rw.xMax <= fig.x && rs.x >= fig.xMax && rw.y < rh.y && Mathf.Approximately(rw.y, rs.y)
                && rh.x == rw.x && rh.y < rc.y && rc.y < rl.y && rl.y < re.y && re.y < rr.y && rr.x == rh.x
                && rsh.x == rs.x && rsh.y < rha.y && rha.y < rf.y && rf.y < rr2.y && rr2.y < rn.y && Mathf.Approximately(rr.y, rr2.y) && Mathf.Approximately(re.y, BagUi.DollSlot(win, "earring2").y);
            Note("  places (from the panel's corner): " + places);
            Check(placed, "a slot of the inventory has no place of its own");
            Check(layout, "the slots do not stand round the figure as laid out");
            yield return Shot("bag_01_open", 3);

            // ---- wearing: every piece goes from the bag to its slot, and the figure changes with it
            var before = CharacterModelPreview.Pixels();
            int put = 0;
            string refused = "";
            foreach (string k in pieces)
            {
                int idx = Items.FirstOf(k);
                string slot = Items.TargetSlot(k);
                string why = idx >= 0 ? BagUi.WearFromBag(p, idx, slot) : "not in the bag";
                if (why == "" && Items.Worn.TryGetValue(slot, out string on) && on == k) put++;
                else refused += k + " (" + why + ") ";
            }
            yield return Frames(4);
            int wornNow = 0;
            foreach (string s in slots) if (Items.Worn.ContainsKey(s)) wornNow++;
            int changed = CharacterModelPreview.Differ(before, CharacterModelPreview.Pixels());
            Note("  worn from the bag " + put + " of " + pieces.Count + (refused != "" ? "; refused: " + refused : "") + "; slots filled " + wornNow + " of " + slots.Count + "; the figure changed in " + changed + " px");
            Check(put == pieces.Count && pieces.Count >= 12, "not every piece could be worn from the bag");
            Check(changed > 400, "the figure does not change with what is worn");
            yield return Shot("bag_02_worn", 3);

            // ---- taking off into a named slot of the bag, and back on from there
            string headKey = Items.Worn.TryGetValue("head", out string hk) ? hk : "";
            int last = Items.PageSize - 1;
            string off = Items.Bag[last] == null ? BagUi.TakeOffSlot(p, "head", last) : "the last slot is taken";
            bool lies = Items.Bag[last] != null && Items.Bag[last].Key == headKey && !Items.Worn.ContainsKey("head");
            string on2 = lies ? BagUi.WearFromBag(p, last, "head") : "nothing to wear";
            bool back = Items.Worn.TryGetValue("head", out string hk2) && hk2 == headKey;
            string wrong = Items.FirstOf("hpPotion") >= 0 ? BagUi.WearFromBag(p, Items.FirstOf("hpPotion"), "") : "";
            Note("  head piece off into slot " + last + ": " + (off == "" ? "done" : off) + ", lies there " + lies + "; on again: " + (on2 == "" ? "done" : on2) + "; a potion on the body: \"" + wrong + "\"");
            Check(off == "" && lies && on2 == "" && back, "a piece does not come off into the bag slot it is dropped on, or back");
            Check(wrong != "" && Items.Count("hpPotion") == 37, "a potion can be worn");

            // ---- the pages, and sorting
            int filledSlots = 0;
            foreach (var st in Items.Bag) if (st != null) filledSlots++;
            int from = Items.FirstOf("mpPotion");
            Items.Move(from, Items.PageSize + 5);
            Items.Move(Items.FirstOf("hpPotion"), 2 * Items.PageSize + 9);
            BagUi.Page = 1;
            yield return Shot("bag_03_page2", 3);
            bool onTwo = BagUi.Page == 1 && Items.Bag[Items.PageSize + 5] != null && Items.Bag[Items.PageSize + 5].Key == "mpPotion";
            BagUi.Page = 9;
            bool clamps = BagUi.Page == Items.Pages - 1;
            Items.Sort();
            BagUi.Page = 0;
            int firstGap = System.Array.FindIndex(Items.Bag, st => st == null), after = 0;
            foreach (var st in Items.Bag) if (st != null) after++;
            Note("  page 2 holds what was moved there " + onTwo + ", the page number stays within the pages " + clamps + "; sorted: " + after + " stacks, the first empty slot is " + firstGap);
            Check(onTwo && clamps, "the pages of the bag do not turn");
            Check(after == filledSlots && firstGap == after && Items.Count("hpPotion") == 37 && Items.Count("mpPotion") == 12, "sorting does not gather the bag from its first slot");
            yield return Shot("bag_04_sorted", 3);

            // ---- the Avatar slots: owned pieces only, chosen from the slot's wardrobe, taken off again
            Looks.Owned.Clear();
            foreach (string own in new[] { "ninja/hat", "wizard/hat", "royal/dress", "desert/dress", "winter/att" }) Looks.Owned.Add(own);
            before = CharacterModelPreview.Pixels();
            string w1 = BagUi.WearPiece(1, "ninja"), w0 = BagUi.WearPiece(0, "royal"), w2 = BagUi.WearPiece(2, "winter");
            string notMine = BagUi.WearPiece(0, "pirate");
            yield return Frames(6);
            int dressed = CharacterModelPreview.Differ(before, CharacterModelPreview.Pixels());
            Note("  Avatar: hats owned " + BagUi.OwnedPieces(1).Count + ", outfits " + BagUi.OwnedPieces(0).Count + ", companions " + BagUi.OwnedPieces(2).Count + "; wearing " + Looks.Hat + " / " + Looks.Dress + " / " + Looks.Extra
                + " (" + BagUi.PieceName(Looks.Hat, 1) + ", " + BagUi.PieceName(Looks.Dress, 0) + ", " + BagUi.PieceName(Looks.Extra, 2) + "); a piece not owned: \"" + notMine + "\"; the figure changed in " + dressed + " px");
            Check(BagUi.OwnedPieces(1).Count == 2 && BagUi.OwnedPieces(0).Count == 2 && BagUi.OwnedPieces(2).Count == 1, "the Avatar slots do not list the owned pieces");
            Check(w1 == "" && w0 == "" && w2 == "" && Looks.Hat == "ninja" && Looks.Dress == "royal" && Looks.Extra == "winter", "an owned piece is not put on from its Avatar slot");
            Check(notMine != "" && Looks.Dress == "royal", "a piece that is not owned can be worn");
            Check(dressed > 400, "the figure does not show the costume");
            BagUi.Pick(0);
            yield return Frames(2);
            Rect fly = BagUi.FlyRect(win, 0);
            bool flyOk = BagUi.Picking == 0 && Contained(doll, fly) && fly.yMax <= BagUi.AvatarRect(win, 0).y;
            yield return Shot("bag_05_wardrobe", 3);
            BagUi.Pick(0);
            bool shut = BagUi.Picking < 0;
            string offHat = BagUi.WearPiece(1, "");
            Note("  the outfit's wardrobe: open " + flyOk + " at " + fly + ", shut again " + shut + "; headpiece off: " + (offHat == "" ? "done" : offHat) + " -> \"" + Looks.Hat + "\"");
            Check(flyOk && shut, "the wardrobe of an Avatar slot does not open over the figure and shut");
            Check(offHat == "" && Looks.Hat == "" && Looks.Has("ninja", "hat"), "a piece taken off is not kept");
            yield return Shot("bag_06_avatar", 3);

            // ---- beside the Character window the figure's side folds away; it comes back when that shuts
            yield return Key(KeyCode.C);
            yield return Frames(8);
            Rect folded = BagUi.BagRect(W), cw = CharacterWindowController.WinRect(W);
            bool foldOk = CharacterWindowController.Open && BagUi.BagOpen && BagUi.Folded && !BagUi.ShowsFigure && folded.width < win.width - 300f && Mathf.Approximately(folded.xMax, win.xMax);
            bool apart = W < 1500f || !folded.Overlaps(cw);
            Note("  with the Character window: folded " + BagUi.Folded + ", inventory " + folded + ", Character " + cw + ", apart " + apart);
            Check(foldOk, "the inventory does not fold beside the Character window");
            Check(apart, "the folded inventory lies over the Character window");
            yield return Shot("bag_07_with_character", 3);
            yield return Key(KeyCode.Escape);
            yield return Frames(8);
            Check(!CharacterWindowController.Open && BagUi.BagOpen && !BagUi.Folded && BagUi.ShowsFigure, "the inventory does not unfold when the Character window shuts");

            // ---- alchemy stands to its left
            yield return Key(KeyCode.A);
            yield return Frames(8);
            Rect al = AlchemyUi.WinRect(W);
            bool alOk = AlchemyUi.Open && BagUi.BagOpen && !BagUi.Folded && (W < 1500f || !al.Overlaps(BagUi.BagRect(W)));
            Note("  with alchemy: " + al + " beside " + BagUi.BagRect(W) + ": " + alOk);
            Check(alOk, "alchemy does not stand beside the inventory");
            yield return Shot("bag_08_with_alchemy", 3);

            // ---- a merchant as well: three windows side by side, the figure's side folded
            Person keeper = null;
            foreach (var who in FindObjectsByType<Person>(FindObjectsSortMode.None))
                if (who.Shop != "" && Economy.Open(who.Shop) && (keeper == null || (who.transform.position - p.transform.position).sqrMagnitude < (keeper.transform.position - p.transform.position).sqrMagnitude)) keeper = who;
            if (keeper != null)
            {
                p.Place(G.OnGround(keeper.transform.position + keeper.transform.forward * 2.6f), Quaternion.LookRotation(-keeper.transform.forward));
                BagUi.OpenShop(keeper);
                yield return Frames(6);
                Rect shop = BagUi.ShopRect(), bagNow = BagUi.BagRect(W);
                al = AlchemyUi.WinRect(W);
                bool three = BagUi.ShopOpen && AlchemyUi.Open && BagUi.BagOpen && BagUi.Folded;
                bool room = W < 1500f || (!shop.Overlaps(al) && !al.Overlaps(bagNow) && !shop.Overlaps(bagNow));
                Note("  with " + keeper.name + "'s shop and alchemy: shop " + shop + ", alchemy " + al + ", inventory " + bagNow + "; folded " + BagUi.Folded + ", room for all " + room);
                Check(three && room, "the shop, alchemy and the inventory do not stand side by side");
                yield return Shot("bag_09_shop_alchemy", 3);
                AlchemyUi.Show(false);
                yield return Frames(6);
                bagNow = BagUi.BagRect(W);
                int potions = Items.Count("hpPotion"), gold = p.Gold;
                bool sold = Economy.Sell(p, Items.FirstOf("hpPotion"), out string sellMsg);
                Note("  with the shop alone: inventory " + bagNow + " unfolded " + !BagUi.Folded + ", apart " + !shop.Overlaps(bagNow) + "; " + sellMsg + " (gold " + gold + " -> " + p.Gold + ")");
                Check(BagUi.ShopOpen && !BagUi.Folded && (W < 1500f || !shop.Overlaps(bagNow)), "the whole inventory does not stand beside the shop");
                Check(sold && p.Gold > gold && Items.Count("hpPotion") < potions, "a stack cannot be sold from the bag");
                yield return Shot("bag_10_shop", 3);
                BagUi.CloseShop();
            }
            else
            {
                Note("  no merchant found for the shop's picture");
                errors++;
            }

            // ---- Esc shuts what is open, one by one
            Hud.I.CloseWindows();
            yield return Frames(8);
            Check(!BagUi.BagOpen && !BagUi.ShopOpen && !AlchemyUi.Open && !BagUi.ShowsFigure && !CharacterModelPreview.Shown, "the inventory does not shut, or its picture stays on");

            // as it was
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = bag0[i];
            foreach (string s in slots) Items.SetWorn(s, worn0[s]);
            Looks.Owned.Clear();
            foreach (string o in owned0) Looks.Owned.Add(o);
            Looks.Wear(0, dress0);
            Looks.Wear(1, hat0);
            Looks.Wear(2, extra0);
            CharacterModelPreview.Turn = turn0;
            CharacterModelPreview.Zoom = zoom0;
            p.Level = level0;
            p.Gold = gold0;
            p.EquipmentChanged();
            p.Hp = p.Stat("maxHP");
            p.Mp = p.Stat("maxMP");
            Save.Enabled = save0;
            yield return Frames(3);
        }

        /// <summary>
        /// Every item's own picture: all of them are made, none is empty, no two
        /// pieces of one slot share a picture, a found piece shows its base
        /// piece's, and the bag, the equipment and a shop show them.
        /// </summary>
        IEnumerator IconsWalk(Player p)
        {
            Note("ITEM PICTURES");
            Hud.I.CloseWindows();
            bool save0 = Save.Enabled;
            Save.Enabled = false;
            int level0 = p.Level, gold0 = p.Gold;
            var bag0 = (Stack[])Items.Bag.Clone();
            p.Level = 60;
            p.Gold = 500000;
            var all = J.D(J.Get(Items.Data, "items"));

            // ---- asked for in passing, a picture comes in the next frames (the pictogram stands in until then)
            string first = "shop_armor_head_1";
            Texture2D before = Icons.For(first);
            bool stoodIn = before != null && ItemPics.Of(first) == null && ItemPics.Waiting > 0;
            yield return Frames(4);
            Texture2D after = Icons.For(first);
            Note("  " + first + ": a pictogram first " + stoodIn + ", then its own picture " + (after != null && after != before) + " (" + ItemPics.LastInfo + "), tint " + Icons.TintFor(first));
            Check(stoodIn && after != null && after != before && Icons.TintFor(first) == Color.white, "a picture asked for in passing is not made in the next frames");

            // ---- every item has a picture of its own kind
            int art = 0, model = 0, none = 0, found = 0;
            string without = "";
            var bases = new List<string>();
            foreach (var kv in all)
            {
                string kind = ItemPics.KindOf(kv.Key);
                if (kind == "art") art++; else if (kind == "model") model++; else { none++; if (without.Length < 200) without += " " + kv.Key; }
                if (ItemPics.BaseOf(kv.Key) == kv.Key) bases.Add(kv.Key); else found++;
            }
            bases.Sort(System.StringComparer.Ordinal);
            Note("  " + all.Count + " items: " + model + " photographed from their models, " + art + " drawn, " + none + " without a picture" + without + "; " + bases.Count + " pictures for them, " + found + " found pieces share their base piece's");
            Check(none == 0, "an item has no picture of its own");

            // ---- make them all
            var made = new Dictionary<string, Texture2D>();
            string empty = "";
            int n = 0;
            foreach (string k in bases)
            {
                var t = ItemPics.Now(k);
                made[k] = t;
                float cover = ItemPics.Cover(t, out Color mean);
                if (t == null || cover < 0.04f || cover > 0.97f) empty += " " + k + "(" + cover.ToString("0.00") + ")";
                if (++n % 8 == 0) yield return null;
            }
            Note("  made: " + ItemPics.Photographed + " photographs, " + ItemPics.Painted + " drawings" + (empty != "" ? "; EMPTY OR FULL:" + empty : ", none empty"));
            Check(empty == "", "a picture is empty");

            // ---- no two pieces of one slot (and no two of the other things) look the same
            var groups = new Dictionary<string, List<string>>();
            foreach (string k in bases)
            {
                object it = Items.Item(k);
                string g = J.S(it, "kind") == "equip" ? J.S(it, "slot") : "things";
                if (!groups.TryGetValue(g, out var list)) groups[g] = list = new List<string>();
                list.Add(k);
            }
            float closest = 1f;
            string pair = "", same = "";
            foreach (var g in groups)
                for (int i = 0; i < g.Value.Count; i++)
                    for (int j = i + 1; j < g.Value.Count; j++)
                    {
                        float d = ItemPics.Apart(made[g.Value[i]], made[g.Value[j]]);
                        if (d < closest) { closest = d; pair = g.Value[i] + " / " + g.Value[j]; }
                        if (d < 0.02f && same.Length < 400) same += " " + g.Value[i] + "=" + g.Value[j] + "(" + d.ToString("0.000") + ")";
                    }
            Note("  closest two of one slot: " + pair + " (" + closest.ToString("0.0000") + " apart)" + (same != "" ? "; THE SAME:" + same : ""));
            Check(same == "", "two items of one slot share a picture");
            yield return null;

            // ---- a found piece shows the picture of the piece it is made as; its frame tells its quality
            string drop = "", dropBase = "";
            foreach (var kv in all)
                if (ItemPics.BaseOf(kv.Key) != kv.Key) { drop = kv.Key; dropBase = ItemPics.BaseOf(kv.Key); break; }
            bool shares = drop != "" && Icons.For(drop) == made[dropBase] && Icons.TintFor(drop) == Color.white;
            Note("  " + drop + " (" + J.S(Items.Item(drop), "name") + ") shows the picture of " + dropBase + ": " + shares);
            Check(shares, "a found piece does not show its base piece's picture");

            // ---- the sheets of them all, for the eye
            var equip = new List<string>();
            var things = new List<string>();
            foreach (string k in bases) (J.S(Items.Item(k), "kind") == "equip" ? equip : things).Add(k);
            SaveSheet("icons_sheet_equipment", equip, made, 12);
            SaveSheet("icons_sheet_things", things, made, 12);

            // ---- in the bag, on the character and at a merchant's
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = null;
            int slot = 0;
            string[] show =
            {
                "shop_armor_head_3", "shop_armor_chest_3", "shop_armor_shoulders_3", "shop_armor_hands_3", "shop_protector_head_2", "shop_protector_chest_2", "shop_protector_legs_2", "shop_protector_feet_2",
                "shop_garment_head_1", "shop_garment_chest_2", "shop_garment_hands_3", "shop_garment_feet_3", "eastern_weapon_3", "western_weapon_5", "archer_weapon_4", "smith_blade_3",
                "smith_sword_2", "smith_bow_3", "smith_round_2", "smith_kite_3", "shield_4", "eastern_chest_6", "boots_5", "jewel_necklace_3",
                "jewel_earring_2", "ring_6", "hpPotion", "mpPotion", "weapon_elixir", "stone_patk", "attr_fire", "wolfPelt",
            };
            foreach (string k in show)
            {
                if (!Items.Has(k) || slot >= Items.Bag.Length) continue;
                bool stacks = J.S(Items.Item(k), "kind") != "equip";
                Items.Bag[slot++] = new Stack(k, stacks ? 7 : 1);
            }
            Items.Version++;
            p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
            BagUi.BagOpen = true;
            yield return Frames(8);
            yield return Shot("icons_01_bag", 4);
            BagUi.Page = 1;
            for (int i = 0; i < 32 && i < things.Count && Items.Cols * Items.Rows + i < Items.Bag.Length; i++) Items.Bag[Items.Cols * Items.Rows + i] = new Stack(things[i], 3);
            Items.Version++;
            yield return Shot("icons_02_bag_things", 6);
            BagUi.Page = 0;
            foreach (string shopName in new[] { "weaponsmith", "armorer" })
            {
                Person keeper = null;
                foreach (var who in Person.All) if (who.Shop == shopName && keeper == null) keeper = who;
                if (keeper == null) { Note("  no " + shopName + " for the picture"); continue; }
                p.Place(G.OnGround(keeper.transform.position + keeper.transform.forward * 2.6f), Quaternion.LookRotation(-keeper.transform.forward));
                CameraRig.I.SetView(keeper.transform.eulerAngles.y + 180f, 16f, 7f);
                BagUi.OpenShop(keeper);
                yield return Frames(10);
                yield return Shot("icons_03_shop_" + shopName, 6);
                // the merchant's window: everything inside its frame, the list scrolls and stops at its end
                Rect sw = BagUi.ShopRect(), sl = BagUi.ShopListRect(sw);
                var shopTabs = Economy.Tabs(shopName);
                bool within = Contained(sw, sl) && sl.y >= BagUi.ShopTabRect(sw, 0, shopTabs.Count).yMax;
                for (int t = 0; t < shopTabs.Count; t++) within &= Contained(sw, BagUi.ShopTabRect(sw, t, shopTabs.Count));
                for (int b = 0; b < Economy.BuybackSize; b++) within &= Contained(sw, BagUi.ShopBackRect(sw, b)) && BagUi.ShopBackRect(sw, b).y >= sl.yMax;
                int last = shopTabs.Count - 1;
                BagUi.ShopTab = last;
                BagUi.ShopScroll = 100000f;
                yield return Frames(3);
                float end = Mathf.Max(0f, shopTabs[last].Items.Count * BagUi.ShopRow - 4f - (sl.height - 12f));
                bool stops = Mathf.Abs(BagUi.ShopScroll - end) < 0.5f;
                Note("  " + shopName + ": window " + sw + ", list " + sl + ", inside " + within + "; shown " + UIAnimationController.Shown("shop").ToString("0.00") + "; tab '" + shopTabs[last].Label + "' of " + shopTabs[last].Items.Count + " wares scrolled to " + BagUi.ShopScroll.ToString("0") + " of " + end.ToString("0") + ": " + stops);
                Check(within, "parts of the shop window stand outside it");
                Check(UIAnimationController.Shown("shop") > 0.95f, "the shop window has not opened");
                Check(stops, "the shop's list does not stop at its end");
                yield return Shot("icons_04_shop_" + shopName + "_end", 4);
                BagUi.CloseShop();
            }
            yield return Frames(8);
            Check(UIAnimationController.Shown("shop") < 0.05f, "the shop window stays after it is shut");
            Hud.I.CloseWindows();
            yield return Frames(4);
            Check(ItemPics.Waiting == 0, "pictures are still waiting to be made");

            // as it was
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = bag0[i];
            Items.Version++;
            p.Level = level0;
            p.Gold = gold0;
            Save.Enabled = save0;
            yield return Frames(3);
        }

        /// <summary>A sheet of pictures on the dark of a bag cell, with nothing else: for looking at them all at once.</summary>
        void SaveSheet(string name, List<string> keys, Dictionary<string, Texture2D> made, int cols)
        {
            if (dir == "" || keys.Count == 0) return;
            const int cell = 104, pic = 96;
            int rows = (keys.Count + cols - 1) / cols, w = cols * cell, h = rows * cell;
            var px = new Color32[w * h];
            var back = new Color32(30, 33, 40, 255);
            for (int i = 0; i < px.Length; i++) px[i] = back;
            for (int k = 0; k < keys.Count; k++)
            {
                if (!made.TryGetValue(keys[k], out var t) || t == null || !t.isReadable) continue;
                var src = t.GetPixels32();
                int ox = (k % cols) * cell + 4, oy = h - (k / cols + 1) * cell + 4;
                for (int y = 0; y < pic; y++)
                    for (int x = 0; x < pic; x++)
                    {
                        Color32 c = src[(y * t.height / pic) * t.width + x * t.width / pic];
                        int i = (oy + y) * w + ox + x;
                        float a = c.a / 255f;
                        px[i] = new Color32((byte)(c.r * a + px[i].r * (1f - a)), (byte)(c.g * a + px[i].g * (1f - a)), (byte)(c.b * a + px[i].b * (1f - a)), 255);
                    }
            }
            var sheet = new Texture2D(w, h, TextureFormat.RGBA32, false);
            sheet.SetPixels32(px);
            sheet.Apply();
            File.WriteAllBytes(Path.Combine(dir, name + ".png"), sheet.EncodeToPNG());
            File.WriteAllText(Path.Combine(dir, name + ".txt"), string.Join("\n", keys.ToArray()));
            Destroy(sheet);
        }

        static bool Contained(Rect outer, Rect inner) => inner.x >= outer.x - 0.01f && inner.y >= outer.y - 0.01f && inner.xMax <= outer.xMax + 0.01f && inner.yMax <= outer.yMax + 0.01f;

        static int Pictures(List<MallItem> page)
        {
            int n = 0;
            foreach (var it in page) if (MallUi.PicOf(it.Id) != null) n++;
            return n;
        }

        IEnumerator Frames(int n)
        {
            for (int i = 0; i < n; i++) yield return null;
        }

        /// <summary>
        /// The look: both bodies, every outfit, the dyes, hair and headwear, the
        /// armour's materials, every costume (bought, tried, worn over armour),
        /// the jewellery on the body and over every kind of chest, the window,
        /// the file, and the people of the city in the same materials.
        /// </summary>
        IEnumerator LookWalk(Player p)
        {
            Hud.I.CloseTeleport();
            SkillUi.Open = false;
            AlchemyUi.Show(false);
            BagUi.CloseShop();
            BagUi.BagOpen = false;
            p.ClearBuffs();
            p.Target = null;
            p.Level = 24;
            p.Gold = 0;
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = null;
            foreach (string slot in new List<string>(Items.Worn.Keys)) Items.SetWorn(slot, null);
            // the clothes of the look are judged without armour over them: only what is held stays
            foreach (var kv in J.D(J.Get(Items.Data, "default_equip"))) if (kv.Key == "weapon" || kv.Key == "shield") Items.SetWorn(kv.Key, new Stack(J.S(kv.Value), 1));
            Items.Version++;
            Looks.Reset();
            p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
            p.EquipmentChanged();
            yield return Frames(3);
            var wd = Wardrobe.Me;
            if (wd == null)
            {
                Note("look: NO WARDROBE");
                errors++;
                yield break;
            }
            Hud.I.Hidden = true;
            float yaw = p.transform.eulerAngles.y + 200f;
            CameraRig.I.SetView(yaw, 8f, 3.1f);
            Note("look: body parts " + wd.PartCount + ", shaders " + wd.Shaders() + ", materials made " + CharMat.Count);
            Note("  default " + wd.Describe());
            Check(wd.Shaders().StartsWith("Jade/Character") && !wd.Shaders().Contains("glTF"), "a shown surface is not in the character shader");
            Check(wd.Kinds("Body_Head") == "skin" && wd.Kinds("Eyes") == "eyes" && wd.Kinds("Brows") == "hair", "skin, eyes or brows have the wrong material: " + wd.Kinds("Body_Head") + " " + wd.Kinds("Eyes") + " " + wd.Kinds("Brows"));

            // every outfit of both bodies: its parts show, the skin under them does not
            for (int g = 0; g < 2; g++)
            {
                Looks.SetGender(g);
                yield return Frames(3);
                wd = Wardrobe.Me;
                Check(wd != null && wd.BuiltGender == g, "the body was not rebuilt for " + Looks.GenderName);
                if (wd == null) yield break;
                if (g == 0) Check(wd.Fitted, "the man's long hair was not seated on his head");
                Note("  " + Looks.GenderName + ": parts " + wd.PartCount + ", hairs " + Looks.Hairs.Length + ", headwear " + Looks.Headwears.Length + ", outfits " + Looks.Outfits.Length);
                for (int o = 0; o < Looks.Outfits.Length; o++)
                {
                    Looks.Outfit0 = o;
                    Looks.Hair = o % Looks.Hairs.Length;
                    Looks.HairColour = (o * 2 + g) % Looks.HairColours.Length;
                    Looks.Skin = (o + g) % Looks.Skins.Length;
                    Looks.Eyes = o % Looks.EyeColours.Length;
                    Looks.Touch();
                    yield return Frames(2);
                    int shownParts = 0, wrong = 0;
                    string kinds = "";
                    foreach (var kv in Looks.Worn.Parts)
                    {
                        // a shoulder guard, a strap and bound wrists read as gear: the player's own body leaves them off
                        if (Wardrobe.GearLike(kv.Key)) { if (wd.Shown(kv.Key)) wrong++; continue; }
                        if (wd.Shown(kv.Key)) shownParts++; else wrong++;
                        if (Looks.Covers.TryGetValue(kv.Key, out string cv))
                            foreach (string r in cv.Split(',')) if (wd.Shown("Body_" + r)) wrong++;
                        kinds += (kinds == "" ? "" : " ") + kv.Key.Substring(2) + ":" + wd.Kinds(kv.Key);
                    }
                    Note("  outfit " + Looks.Worn.Name + ": " + shownParts + "/" + Looks.Worn.Parts.Count + " parts, hair " + Looks.Hairs[Looks.Hair].Name + " " + Looks.HairColours[Looks.HairColour].Name +
                         ", skin " + Looks.Skins[Looks.Skin].Name + ", eyes " + Looks.EyeColours[Looks.Eyes].Name + " | " + kinds);
                    Check(wrong == 0, "outfit " + Looks.Worn.Name + ": " + wrong + " parts missing or skin showing through");
                    yield return Shot("50_outfit_" + (g == 0 ? "m" : "f") + o, 8);
                    yield return Portrait("70_body_" + (g == 0 ? "m" : "f") + o, false, 200f);
                    yield return Portrait("71_face_" + (g == 0 ? "m" : "f") + o, true, 205f);
                }
                // the dyes: the first surface of the first dyed part takes the dye's colour
                Looks.Outfit0 = 0;
                string dyed = "";
                foreach (var kv in Looks.Worn.Parts) if (dyed == "" && kv.Value[0].StartsWith("*")) dyed = kv.Key;
                string dyes = "";
                for (int d = 0; d < Looks.Dyes.Length; d++)
                {
                    Looks.Dye = d;
                    Looks.Touch();
                    yield return null;
                    yield return null;
                    var m = wd.MaterialOf(dyed, 0);
                    string hex = m != null ? ColorUtility.ToHtmlStringRGB(m.GetColor("_Color")).ToLowerInvariant() : "none";
                    dyes += " " + Looks.Dyes[d].Name + "=" + hex;
                    if (d > 0) Check(hex == Looks.Dyes[d].Hex, "dye " + Looks.Dyes[d].Name + " gave " + hex + " on " + dyed);
                }
                Note("  dyes on " + dyed + ":" + dyes);
                Looks.Dye = 2;
                // headwear, and what a helmet does to it
                string heads = "";
                for (int hw = 0; hw < Looks.Headwears.Length; hw++)
                {
                    Looks.Headwear = hw;
                    Looks.Hair = 1;                                   // long hair
                    Looks.Touch();
                    yield return null;
                    yield return null;
                    bool all = true;
                    foreach (string part in Looks.Headwears[hw][1].Split('|')) if (part != "" && !wd.Shown(part)) all = false;
                    heads += " " + Looks.Headwears[hw][0] + (all ? "" : " MISSING") + (Looks.Headwears[hw][1] == "East_StrawHat" ? " (long hair " + (wd.Shown("Hair_Long") ? "shown" : "tucked away") + ")" : "");
                    Check(all, "headwear " + Looks.Headwears[hw][0] + " does not show");
                }
                Looks.Headwear = 1;
                Looks.Touch();
                yield return null;
                yield return null;
                string helm = Gear("head", "armor", 1);
                Wear("head", helm);
                yield return null;
                yield return null;
                string first = Looks.Headwears[1][1].Split('|')[0];
                heads += "; under a helmet: " + first + " " + (wd.Shown(first) ? "SHOWN" : "hidden") + ", hair " + (wd.Shown("Hair_Long") ? "SHOWN" : "hidden") + ", helmet " + wd.Shown("A_armor_head");
                Check(!wd.Shown(first) && !wd.Shown("Hair_Long") && wd.Shown("A_armor_head"), "a helmet does not cover the hair and the headwear");
                Wear("head", "");
                Note("  headwear:" + heads);
                yield return Shot("51_dyed_" + (g == 0 ? "m" : "f"), 8);
                if (g == 0)
                {
                    // beard and tattoo: the tattoo only on a bare chest
                    Looks.Beard = Looks.Tattoo = true;
                    Looks.Outfit0 = 0;
                    Looks.Touch();
                    yield return null;
                    yield return null;
                    bool shirtTattoo = wd.Shown("L_Tattoo"), beard = wd.Shown("Hair_Beard");
                    Looks.Outfit0 = 2;
                    Looks.Dye = 0;
                    Looks.Headwear = 0;
                    Looks.Hair = 2;
                    Looks.Touch();
                    yield return null;
                    yield return null;
                    Note("  marks: beard " + beard + ", tattoo under a shirt " + shirtTattoo + ", on a bare chest " + wd.Shown("L_Tattoo") + " (" + wd.Kinds("L_Tattoo") + ")");
                    Check(beard && !shirtTattoo && wd.Shown("L_Tattoo"), "beard or tattoo shown wrongly");
                    yield return Shot("52_marks", 8);
                    Looks.Beard = Looks.Tattoo = false;
                }
            }

            // armour in its materials, on the woman (the alchemy walk shows four sets on the man)
            Looks.Dye = 0;
            Looks.Headwear = 0;
            Looks.Outfit0 = 1;
            Looks.Touch();
            foreach (string set in new[] { "armor/1", "protector/2", "garment/1" })
            {
                string cat = set.Split('/')[0];
                int band = int.Parse(set.Split('/')[1]);
                foreach (string slot in new[] { "head", "shoulders", "chest", "legs", "hands", "feet" }) Wear(slot, Gear(slot, cat, band));
                yield return Frames(2);
                Note("  armour " + set + " (" + Looks.Armours[set].Name + "): chest " + wd.Kinds("A_" + cat + "_chest") + ", skirt " + wd.Kinds("A_" + cat + "_chest_Skirt") + ", helmet " + wd.Kinds("A_" + cat + "_head") +
                     "; outfit parts still shown: " + CountShown(wd, "L_"));
                Check(wd.Shown("A_" + cat + "_chest") && wd.Shown("A_" + cat + "_legs") && wd.Kinds("A_" + cat + "_chest") != "", "armour " + set + " does not show");
                yield return Shot("53_armour_f_" + cat + "_" + band, 8);
            }

            // the gear of Constantinople: nine sets (Lv 32, 42, 52) with meshes of their own, on both bodies
            int cityGender = Looks.Gender;
            var cityNames = new HashSet<string>();
            for (int g = 0; g < 2; g++)
            {
                Looks.SetGender(g);
                Looks.Touch();
                yield return Frames(3);
                wd = Wardrobe.Me;
                foreach (string cat in new[] { "armor", "protector", "garment" })
                    for (int band = 3; band <= 5; band++)
                    {
                        string set = cat + "/" + band, prefix = Wardrobe.Prefix(set), missing = "";
                        foreach (string slot in new[] { "head", "shoulders", "chest", "legs", "hands", "feet" })
                        {
                            string key = Gear(slot, cat, band);
                            if (key == "") { missing += " no item for " + slot + ";"; continue; }
                            cityNames.Add(J.S(Items.Item(key), "name"));
                            if (J.I(Items.Item(key), "level", 1) != new[] { 32, 42, 52 }[band - 3]) missing += " " + key + " is at level " + J.I(Items.Item(key), "level", 1) + ";";
                            if (Icons.For(key) == null) missing += " " + key + " has no icon;";
                            Wear(slot, key);
                        }
                        yield return Frames(2);
                        foreach (string slot in new[] { "head", "shoulders", "chest", "legs", "hands", "feet" })
                            if (!wd.Shown(prefix + slot)) missing += " " + prefix + slot + " not shown;";
                        if (wd.Shown("A_" + cat + "_chest")) missing += " the Dunhuang mesh shows too;";
                        Note("  city armour " + Looks.GenderName + " " + set + " (" + Looks.Armours[set].Name + "): chest " + wd.Kinds(prefix + "chest") + "; outfit parts still shown: " + CountShown(wd, "L_") + (missing == "" ? "" : " WRONG:" + missing));
                        Check(missing == "", "city armour " + set + " on " + Looks.GenderName + ":" + missing);
                        yield return Portrait("57_city_" + (g == 0 ? "m" : "f") + "_" + cat + "_" + (band + 1), false, 205f);
                    }
                foreach (string slot in new[] { "head", "shoulders", "chest", "legs", "hands", "feet" }) Wear(slot, "");
                for (int tier = 4; tier <= 6; tier++)
                {
                    Wear("ring", "jewel_ring_" + tier);
                    yield return Frames(2);
                    Note("  city ring " + tier + " (" + J.S(Items.Item("jewel_ring_" + tier), "name") + ", level " + J.I(Items.Item("jewel_ring_" + tier), "level", 1) + "): " + wd.Jewels.Pieces + " pieces: " + wd.Jewels.Info);
                    Check(Items.Has("jewel_ring_" + tier) && wd.Jewels.Pieces >= 1 && Icons.For("jewel_ring_" + tier) != null, "the ring jewel_ring_" + tier + " is not there, not worn or has no icon");
                    yield return Portrait("57_city_ring_" + (g == 0 ? "m" : "f") + tier, true, 120f, wd.Bone("ring_01_l"));
                }
                Wear("ring", "");
                // the earrings and the necklace of the same three sets
                for (int tier = 4; tier <= 6; tier++)
                {
                    string ear = "jewel_earring_" + tier, neck = "jewel_necklace_" + tier;
                    Wear("earring", ear);
                    Wear("necklace", neck);
                    yield return Frames(3);
                    var de = Jewels.Of(ear);
                    Note("  city jewels " + tier + " (" + J.S(Items.Item(ear), "name") + " + " + J.S(Items.Item(neck), "name") + ", level " + J.I(Items.Item(neck), "level", 1) + ", form " + (de != null ? de.Form : "?") + "): " + wd.Jewels.Pieces + " pieces: " + wd.Jewels.Info + "; chain off the chest " + (wd.Jewels.NecklaceGap * 1000f).ToString("0.0") + " mm");
                    Check(Items.Has(ear) && Items.Has(neck) && wd.Jewels.Pieces >= 3 && Icons.For(ear) != null && Icons.For(neck) != null, "the jewels of tier " + tier + " are not there, not worn or have no icon (" + wd.Jewels.Pieces + " pieces)");
                    Check(J.I(Items.Item(ear), "level", 1) == new[] { 32, 42, 52 }[tier - 4] && J.S(Items.Item(ear), "set") == J.S(Items.Item("jewel_ring_" + tier), "set"), ear + " is not of its ring's set and level");
                    Check(wd.Jewels.NecklaceGap > -0.0005f, neck + " cuts " + (-wd.Jewels.NecklaceGap * 1000f).ToString("0.0") + " mm into the chest");
                    yield return Portrait("57_city_jewels_" + (g == 0 ? "m" : "f") + tier, true, 205f);
                    yield return Portrait("57_city_jewels_side_" + (g == 0 ? "m" : "f") + tier, true, 130f);
                    yield return Portrait("57_city_jewels_body_" + (g == 0 ? "m" : "f") + tier, false, 190f);
                }
                Wear("earring", "");
                Wear("necklace", "");
            }
            // back into the first gear, for the costumes that go over it
            foreach (var kv in J.D(J.Get(Items.Data, "default_equip"))) Items.SetWorn(kv.Key, new Stack(J.S(kv.Value), 1));
            Items.Version++;
            p.EquipmentChanged();
            yield return Frames(2);
            Check(cityNames.Count == 54, "the armourer of Constantinople has " + cityNames.Count + " different names, not 54");
            foreach (string cityShop in new[] { "c_armorer", "c_weaponsmith", "c_jeweller" })
            {
                Person keeper = null;
                foreach (var n in Person.All)
                    if (n.Shop == cityShop && keeper == null) keeper = n;
                int wares = 0;
                foreach (var tb in Economy.Tabs(cityShop)) wares += tb.Items.Count;
                Note("  " + cityShop + ": " + (keeper != null ? keeper.name : "nobody") + ", " + Economy.Tabs(cityShop).Count + " tabs, " + wares + " wares");
                Check(keeper != null && wares == (cityShop == "c_armorer" ? 54 : cityShop == "c_jeweller" ? 9 : 21), cityShop + " has " + wares + " wares" + (keeper == null ? " and no keeper" : ""));
                if (keeper == null) continue;
                BagUi.OpenShop(keeper);
                yield return Shot("57_city_shop_" + cityShop, 6);
                BagUi.CloseShop();
            }
            Looks.SetGender(cityGender);
            Looks.Touch();
            yield return Frames(3);
            wd = Wardrobe.Me;

            // costumes: the price, buying, taking off, wearing again; over armour; trying on
            var t0 = Looks.Themes[0];
            string acts = LookUi.Act(p, t0, 0);
            int total = Looks.PriceOf(t0, 0) + Looks.PriceOf(t0, 1) + Looks.PriceOf(t0, 2);
            p.Gold = 100000;
            acts += " " + LookUi.Act(p, t0, 0) + " " + LookUi.Act(p, t0, 1) + " " + LookUi.Act(p, t0, 2);
            int paid = 100000 - p.Gold;
            acts += " " + LookUi.Act(p, t0, 0) + " " + LookUi.Act(p, t0, 0);
            yield return Frames(2);
            Note("  costume " + t0.Name + ": " + acts + "; paid " + paid + " of " + total + ", gold after wearing again " + p.Gold + "; armour parts shown under it: " + CountShown(wd, "A_") +
                 ", outfit parts: " + CountShown(wd, "L_") + ", weapon " + (wd.Main != null) + ", stats unchanged: defence " + p.Stat("def"));
            Check(acts == "poor bought bought bought off worn" && paid == total && p.Gold == 100000 - total, "buying a costume went wrong: " + acts);
            Check(CountShown(wd, "A_") == 0 && wd.Main != null, "a costume does not cover the armour, or hides the weapon");
            for (int s = 0; s < 3; s++) Looks.Wear(s, "");
            Looks.Trying = Looks.Themes[3].Key;
            Looks.Touch();
            yield return Frames(2);
            bool tried = wd.Shown(Looks.Part(Looks.Themes[3].Key, "dress")), ownedTried = Looks.Has(Looks.Themes[3].Key, "dress");
            LookUi.Open = true;
            LookUi.Show(false);
            yield return Frames(2);
            Note("  trying on " + Looks.Themes[3].Name + ": shown " + tried + ", owned " + ownedTried + ", after closing the window shown " + wd.Shown(Looks.Part(Looks.Themes[3].Key, "dress")) + ", armour back " + (CountShown(wd, "A_") > 0));
            Check(tried && !ownedTried && !wd.Shown(Looks.Part(Looks.Themes[3].Key, "dress")) && CountShown(wd, "A_") > 0, "trying a costume on went wrong");
            foreach (string slot in new[] { "head", "shoulders", "chest", "legs", "hands", "feet" }) Wear(slot, "");
            foreach (var kv in J.D(J.Get(Items.Data, "default_equip"))) Items.SetWorn(kv.Key, new Stack(J.S(kv.Value), 1));
            Items.Version++;
            for (int g = 0; g < 2; g++)
            {
                Looks.SetGender(g);
                Looks.Hair = g == 0 ? 0 : 1;
                Looks.HairColour = g == 0 ? 1 : 0;
                Looks.Skin = 1;
                yield return Frames(3);
                wd = Wardrobe.Me;
                foreach (var t in Looks.Themes)
                {
                    int have = 0;
                    for (int s = 0; s < 3; s++)
                    {
                        if (!Looks.CostumeExists(Looks.Part(t.Key, Looks.Slots[s]))) continue;
                        Looks.Owned.Add(t.Key + "/" + Looks.Slots[s]);
                        Looks.Wear(s, t.Key);
                        have++;
                    }
                    yield return Frames(2);
                    int on = 0;
                    string kinds = "";
                    for (int s = 0; s < 3; s++)
                    {
                        string part = Looks.Part(t.Key, Looks.Slots[s]);
                        if (wd.Shown(part)) on++;
                        if (s == 0) kinds = wd.Kinds(part);
                    }
                    string hatPart = Looks.Part(t.Key, "hat");
                    Note("  " + Looks.GenderName + " " + t.Name + ": " + on + "/" + have + " pieces (" + Looks.PieceName(t, 0) + ": " + kinds + "), hair " +
                         (wd.Shown(Looks.Hairs[Looks.Hair].Hex) ? "shown" : "covered") + (Looks.CostumeFlag(hatPart, 'h') ? " (the headpiece leaves it)" : "") + ", shaders " + wd.Shaders());
                    Check(on == have && have == 3, t.Name + " for " + Looks.GenderName + " shows " + on + " of " + have + " pieces");
                    Check(wd.Shown(Looks.Hairs[Looks.Hair].Hex) == Looks.CostumeFlag(hatPart, 'h'), t.Name + ": the hair is shown or covered against the headpiece's rule");
                    yield return Shot("54_costume_" + (g == 0 ? "m" : "f") + "_" + t.Key, 8);
                    yield return Portrait("72_costume_" + (g == 0 ? "m" : "f") + "_" + t.Key, false, 200f);
                }
                for (int s = 0; s < 3; s++) Looks.Wear(s, "");
            }

            // jewellery: every set on both bodies, over a bare chest, cloth, armour and a costume
            for (int g = 0; g < 2; g++)
            {
                Looks.SetGender(g);
                Looks.Outfit0 = g == 0 ? 2 : 0;                          // the least on the chest
                Looks.Hair = g == 0 ? 2 : 3;
                Looks.Touch();
                yield return Frames(3);
                wd = Wardrobe.Me;
                for (int tier = 1; tier <= 3; tier++)
                {
                    Wear("earring", "jewel_earring_" + tier);
                    Wear("necklace", "jewel_necklace_" + tier);
                    Wear("ring", "jewel_ring_" + tier);
                    Wear("ring2", tier == 1 ? "ring_1" : tier == 2 ? "ring_2" : "ring_3");
                    yield return Frames(2);
                    Note("  " + Looks.GenderName + " jewellery " + tier + ": " + wd.Jewels.Pieces + " pieces: " + wd.Jewels.Info + "; the hand's bones are " + wd.Rest("ring_01_l").lossyScale.x.ToString("0.###") + " of a metre");
                    Check(wd.Jewels.Pieces == 5, "jewellery set " + tier + " made " + wd.Jewels.Pieces + " pieces, not 5");
                    Check(wd.Jewels.NecklaceGap > -0.0005f && wd.Jewels.NecklaceGap < 0.03f, "the necklace is " + (wd.Jewels.NecklaceGap * 1000f).ToString("0.0") + " mm off the bare chest");
                    string tag = (g == 0 ? "m" : "f") + tier;
                    yield return Portrait("55_jewels_" + tag, true, 205f);
                    yield return Portrait("55_jewels_side_" + tag, true, 150f);
                    yield return Portrait("56_ring_" + tag, true, 120f, wd.Bone("ring_01_l"));
                    yield return Portrait("56_ring2_" + tag, true, 250f, wd.Bone("ring_01_r"));
                    if (tier == 3)
                    {
                        // open hands show the rings on the fingers
                        Wear("weapon", "");
                        Wear("shield", "");
                        yield return Frames(3);
                        yield return Portrait("56_ring_bare_" + tag, true, 120f, wd.Bone("ring_01_l"));
                        yield return Portrait("56_ring2_bare_" + tag, true, 250f, wd.Bone("ring_01_r"));
                        foreach (var kv in J.D(J.Get(Items.Data, "default_equip"))) if (kv.Key == "weapon" || kv.Key == "shield") Items.SetWorn(kv.Key, new Stack(J.S(kv.Value), 1));
                        Items.Version++;
                        yield return null;
                    }
                }
                // the necklace over what is worn on the chest
                string gaps = "bare " + (wd.Jewels.NecklaceGap * 1000f).ToString("0.0");
                for (int o = 0; o < Looks.Outfits.Length; o++)
                {
                    Looks.Outfit0 = o;
                    Looks.Touch();
                    yield return null;
                    yield return null;
                    gaps += ", " + Looks.Worn.Name + " " + (wd.Jewels.NecklaceGap * 1000f).ToString("0.0");
                    Check(wd.Jewels.NecklaceGap > -0.0005f, "the necklace cuts into " + Looks.Worn.Name);
                }
                foreach (string cat in new[] { "armor", "protector", "garment" })
                {
                    Wear("chest", Gear("chest", cat, 1));
                    yield return null;
                    yield return null;
                    gaps += ", " + cat + " " + (wd.Jewels.NecklaceGap * 1000f).ToString("0.0");
                    Check(wd.Jewels.NecklaceGap > -0.0005f, "the necklace cuts into the " + cat + " chest piece");
                }
                yield return Portrait("57_necklace_on_armour_" + (g == 0 ? "m" : "f"), true, 200f);
                Wear("chest", "");
                yield return null;
                yield return null;
                Looks.Outfit0 = 1;
                Looks.Touch();
                yield return Portrait("57_necklace_on_outfit_" + (g == 0 ? "m" : "f"), true, 200f);
                foreach (var t in Looks.Themes)
                {
                    Looks.Wear(0, t.Key);
                    yield return null;
                    yield return null;
                    gaps += ", " + t.Name + " " + (wd.Jewels.NecklaceGap * 1000f).ToString("0.0");
                    Check(wd.Jewels.NecklaceGap > -0.0005f, "the necklace cuts into " + t.Name);
                }
                Looks.Wear(0, "");
                Note("  " + Looks.GenderName + " necklace, mm off the chest: " + gaps);
                // the necklace is bound to the skin: bent low, it stays with the chest
                {
                    p.Pose("Crouch_Idle_Loop");
                    yield return Frames(20);
                    SkinnedMeshRenderer chain = null;
                    foreach (var r in wd.GetComponentsInChildren<SkinnedMeshRenderer>())
                        if (r.name == "Stone" && r.transform.parent != null && r.transform.parent.name == "Necklace") chain = r;
                    float moved = -1f;
                    if (chain != null)
                    {
                        var baked = new Mesh();
                        chain.BakeMesh(baked);
                        Vector3 now = Vector3.zero, was = Vector3.zero;
                        var bv = baked.vertices;
                        var rv = chain.sharedMesh.vertices;
                        foreach (var v in bv) now += v;
                        foreach (var v in rv) was += v;
                        now = chain.transform.TransformPoint(now / Mathf.Max(1, bv.Length));
                        // where a pendant fixed to the chest bone alone would be
                        Vector3 rigid = wd.Bone("spine_03").TransformPoint(wd.Rest("spine_03").MultiplyPoint3x4(was / Mathf.Max(1, rv.Length)));
                        moved = (now - rigid).magnitude;
                        Destroy(baked);
                    }
                    Note("  " + Looks.GenderName + " necklace bound to " + wd.Jewels.NecklaceBones + " bones; crouched, its pendant is " + (moved * 1000f).ToString("0.0") + " mm from where the chest bone alone would carry it; ring radius " + (wd.Jewels.RingRadius * 1000f).ToString("0.0") + " mm");
                    Check(chain != null && wd.Jewels.NecklaceBones >= 3 && moved >= 0f && moved < 0.08f, "the necklace is not bound to the skin (" + wd.Jewels.NecklaceBones + " bones)");
                    LookUi.FocusDist = 1.1f;
                    yield return Portrait("57_necklace_crouch_" + (g == 0 ? "m" : "f"), true, 200f, wd.Bone("spine_03"));
                    yield return Portrait("57_necklace_crouch_side_" + (g == 0 ? "m" : "f"), true, 110f, wd.Bone("spine_03"));
                    LookUi.FocusDist = 0.42f;
                    p.Pose("");
                    yield return Frames(4);
                }
                // gloves hide the rings, a helmet the earrings; an enhanced piece glows
                Wear("hands", Gear("hands", "armor", 1));
                Wear("head", Gear("head", "armor", 1));
                yield return null;
                yield return null;
                int covered = wd.Jewels.Pieces;
                Wear("hands", "");
                Wear("head", "");
                Wear("necklace", "jewel_necklace_3", 7);
                yield return null;
                yield return null;
                int glowing = 0;
                foreach (var tr in wd.GetComponentsInChildren<Transform>()) if (tr.name == "Glow" && tr.parent != null && tr.parent.name == "Necklace") glowing++;
                Note("  " + Looks.GenderName + ": with gloves and a helmet " + covered + " piece shows; a +7 necklace has " + glowing + " glowing shells");
                Check(covered == 1 && glowing >= 2, "gloves, helmet or the glow of jewellery went wrong (" + covered + " pieces, " + glowing + " shells)");
                Wear("necklace", "jewel_necklace_3");
            }

            // the icons of the jewellery, each set its own drawing
            string icons = "";
            var seen = new HashSet<string>();
            foreach (string k in new[] { "jewel_earring_1", "jewel_earring_2", "jewel_earring_3", "jewel_necklace_1", "jewel_necklace_2", "jewel_necklace_3", "jewel_ring_1", "jewel_ring_2", "jewel_ring_3", "ring_1", "ring_2", "ring_3", "ring_4", "ring_5", "ring_6" })
            {
                if (!Items.Has(k)) continue;
                Put(k);
                seen.Add(Icons.ShapeFor(k));
                icons += " " + Icons.ShapeFor(k) + (Icons.For(k) != null ? "" : "(NO PICTURE)");
            }
            Note("  icons:" + icons + " (" + seen.Count + " drawings)");
            Check(seen.Count >= 11, "the jewellery icons are not distinct");

            // the file: the look goes in and comes back; an older file keeps the first look
            Looks.SetGender(1);
            Looks.Outfit0 = 3;
            Looks.Dye = 4;
            Looks.Skin = 3;
            Looks.Hair = 0;
            Looks.HairColour = 7;
            Looks.Eyes = 4;
            Looks.Headwear = 1;
            Looks.Wear(0, "royal");
            Looks.Wear(1, "royal");
            string json = Save.ToJson(p);
            string lookNow = Looks.ToJson();
            Looks.Reset();
            Save.Apply(p, json);
            bool same = Save.ToJson(p) == json && Looks.ToJson() == lookNow;
            yield return Frames(3);
            wd = Wardrobe.Me;
            bool back = wd.BuiltGender == 1 && wd.Shown("X_f_dress_royal") && wd.Shown("X_f_hat_royal");
            Save.Apply(p, "{\"v\":3,\"level\":24,\"exp\":0,\"gold\":1000,\"worn\":{},\"bag\":[],\"skills\":{},\"bar\":[]}");
            string old = Looks.GenderName + " " + Looks.Worn.Name + ", costume '" + Looks.Dress + "', owned " + Looks.Owned.Count;
            Save.Apply(p, "{\"v\":4,\"level\":24,\"exp\":0,\"gold\":1000,\"worn\":{},\"bag\":[],\"skills\":{},\"bar\":[],\"look\":{\"gender\":0,\"dress\":\"royal\",\"hat\":\"nonsense\",\"owned\":[]}}");
            string cheat = "costume '" + Looks.Dress + "' hat '" + Looks.Hat + "'";
            Save.Apply(p, json);
            yield return Frames(3);
            wd = Wardrobe.Me;
            Note("  save with the look: " + json.Length + " characters, the same after reading back: " + same + ", the body rebuilt and dressed: " + back + "; an older file: " + old +
                 "; a file wearing what it does not own: " + cheat);
            Check(same && back && old == "male Indigo Caravaner, costume '', owned 0" && cheat == "costume '' hat ''", "the look does not survive the file");

            // the window's three pages (one costume owned, the others for sale)
            var keep = new List<string>();
            foreach (string k in Looks.Owned) if (k.StartsWith("royal/")) keep.Add(k);
            Looks.Owned.Clear();
            foreach (string k in keep) Looks.Owned.Add(k);
            Hud.I.Hidden = false;
            p.Gold = 4321;
            LookUi.Open = false;
            LookUi.Show(true);
            LookUi.Turn = 200f;
            LookUi.Tab = 0;
            yield return Shot("58_look_body", 8);
            LookUi.Tab = 1;
            yield return Shot("59_look_outfit", 6);
            LookUi.Tab = 2;
            Looks.Trying = "wizard";
            Looks.Touch();
            yield return Shot("60_look_costumes", 8);
            Check(LookUi.Picture != null && LookUi.Picture.IsCreated(), "the look window has no picture");
            LookUi.Show(false);
            BagUi.BagOpen = true;
            yield return Shot("61_jewel_icons", 6);
            BagUi.BagOpen = false;

            // the people of both cities: everyone on the body model, in the Unity designs, by what they do
            Hud.I.Hidden = true;
            for (int city = 0; city < 2; city++)
            {
                if (city == 1)
                {
                    Person far = null;
                    foreach (var n in Person.All) if (n.Shop == "jeweller" && n.Title.Contains("Leyla")) far = n;
                    if (far == null) break;
                    p.Place(far.transform.position + far.transform.forward * 3f, Quaternion.LookRotation(-far.transform.forward));
                    yield return Frames(30);
                }
                int people = 0, surfaces = 0, mixed = 0, own = 0;
                var roles = new SortedDictionary<string, int>(System.StringComparer.Ordinal);
                var looks = new HashSet<string>();
                foreach (var n in Person.All)
                {
                    if (n.Design == null) continue;
                    if ((n.transform.position - p.transform.position).sqrMagnitude > 400f * 400f) continue;
                    int jade = 0, other = 0;
                    foreach (var r in n.GetComponentsInChildren<SkinnedMeshRenderer>())
                    {
                        if (!r.enabled) continue;
                        foreach (var m in r.sharedMaterials)
                        {
                            if (m == null) continue;
                            surfaces++;
                            if ((m.shader.name.StartsWith("Jade/Character") || m.shader.name == "Jade/Fabric")) jade++; else other++;
                        }
                    }
                    if (jade > 0) people++;
                    if (jade > 0 && other > 0) mixed++;
                    if (jade == 0) own++;
                    roles[n.Design.Role] = (roles.TryGetValue(n.Design.Role, out int c) ? c : 0) + 1;
                    looks.Add(n.Design.Describe() + n.Design.Hair + "/" + n.Design.HairColour + "/" + n.Design.Dye + "/" + n.Design.Headwear);
                    Check(n.Surfaces >= 4, "a " + n.Design.Role + " has only " + n.Surfaces + " dressed surfaces");
                }
                var rl = new List<string>();
                foreach (var kv in roles) rl.Add(kv.Key + " " + kv.Value);
                Note("  city " + (city + 1) + ": people in the character shader " + people + ", not on the body model " + own + ", with a surface left in another shader " + mixed
                    + ", surfaces " + surfaces + ", different looks " + looks.Count + "; " + string.Join(", ", rl.ToArray()) + "; materials made " + CharMat.Count);
                Check(people >= 20 && mixed == 0 && own == 0, "the people of city " + (city + 1) + " are not all in the new designs");
                Check(looks.Count >= people * 2 / 3, "the people of city " + (city + 1) + " look too much alike: " + looks.Count + " looks for " + people);
                var shot = new HashSet<string>();
                foreach (var n in Person.All)
                {
                    if (n.Design == null || (n.transform.position - p.transform.position).sqrMagnitude > 400f * 400f) continue;
                    if (n.Design.Role == "crowd" ? shot.Count > 40 : !shot.Add(n.Design.Role)) continue;
                    if (n.Design.Role == "crowd" && !shot.Add("crowd" + (n.Index % 3))) continue;
                    Note("    " + (n.Title == "" ? "someone" : n.Title.Split('\n')[0]) + ": " + n.Design.Describe());
                    p.Place(n.transform.position + n.transform.forward * 2.2f + n.transform.right * 0.9f, Quaternion.LookRotation(-n.transform.forward));
                    CameraRig.I.SetView(n.transform.eulerAngles.y + 165f, 6f, 3.4f);
                    yield return Shot("62_folk_" + (city + 1) + "_" + n.Design.Role + (n.Design.Role == "crowd" ? "_" + n.Index : ""), 10);
                }
            }
            Hud.I.Hidden = false;
            p.Place(G.OnGroundMin(G.P(J.Get(J.Get(G.World, "player"), "start"))), Quaternion.identity);
            yield return Frames(10);

            // leave things as a new character has them
            foreach (string slot in new List<string>(Items.Worn.Keys)) Items.SetWorn(slot, null);
            foreach (var kv in J.D(J.Get(Items.Data, "default_equip"))) Items.SetWorn(kv.Key, new Stack(J.S(kv.Value), 1));
            for (int i = 0; i < Items.Bag.Length; i++) Items.Bag[i] = null;
            Items.Version++;
            Looks.Reset();
            p.EquipmentChanged();
            yield return Frames(3);
        }

        static int CountShown(Wardrobe wd, string prefix)
        {
            int n = 0;
            foreach (string part in wd.ShownParts) if (part.StartsWith(prefix)) n++;
            return n;
        }

        void Note(string s)
        {
            report.Add(s);
            Debug.Log("[SelfTest] " + s);
        }

        /// <summary>The look window's own picture of the character, saved as it is drawn.</summary>
        IEnumerator Portrait(string shot, bool close, float turn, Transform focus = null)
        {
            bool was = LookUi.Open;
            LookUi.Open = true;
            LookUi.Close = close;
            LookUi.Turn = turn;
            LookUi.Focus = focus;
            for (int i = 0; i < 4; i++) yield return null;
            yield return new WaitForEndOfFrame();
            var rt = LookUi.Picture;
            if (rt != null)
            {
                var before = RenderTexture.active;
                RenderTexture.active = rt;
                var tex = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
                tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
                tex.Apply();
                RenderTexture.active = before;
                File.WriteAllBytes(Path.Combine(dir, shot + ".png"), tex.EncodeToPNG());
                Destroy(tex);
                Note("portrait " + shot);
            }
            else Check(false, "no picture for " + shot);
            LookUi.Focus = null;
            LookUi.Close = false;
            LookUi.Open = was;
            yield return null;
        }

        /// <summary>
        /// Constantinople as rebuilt from the Blender kit: the gate, the streets,
        /// the great church, the market, from the ground and from above; and
        /// Dunhuang once, to see what the camera's finishing passes do there.
        /// </summary>
        /// <summary>Every bridge of the region, walked from one bank to the other and back.</summary>
        /// <summary>The land itself: the ground's surface, rock slopes, water, grass and the air, pictured at a few places.</summary>
        IEnumerator SceneWalk(Player p)
        {
            Hud.I.Hidden = true;
            Note("scene: ground " + (TerrainBuilder.Full ? "full surface" : "colour only") + ", possible " + TerrainBuilder.FullPossible + ", grass level " + GrassField.Level);
            Check(TerrainBuilder.FullPossible, "the full ground surface could not be made (texture arrays or the layer maps)");
            Check(GrassField.I != null, "no grass field stands");
            // place (unity x, z), the way the camera looks, its tilt and its distance
            var views = new (string name, float x, float z, float yaw, float pitch, float dist)[]
            {
                // the ranges (TERRAIN): from the plain, the foothills, toward the mesas, the karst, the far rows
                ("mtn_north_plain", 0f, -170f, 180f, 4f, 10f),
                ("mtn_foothills", 120f, -220f, 210f, 4f, 10f),
                ("mtn_mesas", 330f, 60f, 90f, 5f, 10f),
                ("mtn_mesas_sw", 300f, 250f, 45f, 5f, 10f),
                ("mtn_south", -60f, 330f, 0f, 5f, 10f),
                ("mtn_east_karst", -250f, -60f, 280f, 8f, 10f),
                ("mtn_plains_far", -1300f, -200f, 180f, 4f, 10f),
                ("plain", -1500f, 400f, 200f, 10f, 9f),
                ("plain_near", -1500f, 400f, 60f, 24f, 6f),
                ("bank_a", -420f, 180f, 180f, 12f, 10f),
                ("bank_a2", -420f, 180f, 0f, 16f, 10f),
                ("bank_b", -60f, 300f, 90f, 12f, 10f),
                ("bank_b2", -60f, 300f, 270f, 20f, 12f),
                ("bank_c", 340f, 260f, 135f, 12f, 10f),
                ("slope_a", 60f, 470f, 0f, 6f, 12f),
                ("slope_b", 540f, 180f, 270f, 6f, 12f),
                ("forest", -1220f, -440f, 180f, 12f, 9f),
                ("forest2", -1220f, -440f, 40f, 18f, 8f),
                ("city_edge", -84f, 120f, 180f, 14f, 12f),
                // the rock towers (Peaks): out of the north gate, down the south road, the desert edge, the ravine mouth, Constantinople's plains
                ("peaks_north_gate", 5f, -200f, 180f, 3f, 12f),
                ("peaks_south_road", -25f, 400f, 0f, 3f, 12f),
                ("peaks_west_desert", 400f, -5f, 90f, 3f, 12f),
                ("peaks_ravine", -560f, -40f, 200f, 3f, 12f),       // up onto the rim by the ravine mouth
                ("peaks_plains", -1300f, -230f, 180f, 3f, 12f),
            };
            foreach (var v in views)
            {
                // the nearest ground that can be stood on: out of the water and not on a cliff
                Vector3 at = new Vector3(v.x, 0f, v.z);
                for (int r = 0; r < 30; r++)
                {
                    bool found = false;
                    for (int k = 0; k < 16 && !found; k++)
                    {
                        float ang = k * Mathf.PI / 8f;
                        float tx = v.x + Mathf.Cos(ang) * r * 2f, tz = v.z + Mathf.Sin(ang) * r * 2f;
                        float ty = G.TerrainAt(tx, tz);
                        if (ty > G.WaterY + 0.15f && Mathf.Abs(G.TerrainAt(tx + 2f, tz) - ty) < 1.4f && Mathf.Abs(G.TerrainAt(tx, tz + 2f) - ty) < 1.4f)
                        {
                            at = new Vector3(tx, ty, tz);
                            found = true;
                        }
                    }
                    if (found) break;
                }
                at.y = G.TerrainAt(at.x, at.z) + 0.05f;
                p.Place(at, Quaternion.Euler(0f, v.yaw, 0f));
                CameraRig.I.SetView(v.yaw, v.pitch, v.dist);
                CameraRig.I.Snap();
                yield return Shot("scene_" + v.name, 14);
                Note("scene " + v.name + " at " + at + " patches " + (GrassField.I != null ? GrassField.I.PatchCount : 0));
            }
            // the heights (LANDMARKS): each landmark framed from 25-40 m at eye height, centred, from
            // the side where the ground does not hide it (the terrain is sampled along the line of
            // sight); the rig is held still while the picture is taken
            var lmMarks = J.L(J.Get(G.World, "landmarks"));
            Note("scene: landmarks " + lmMarks.Count + ", mist cards " + Mist.Cards);
            Check(lmMarks.Count > 10, "only " + lmMarks.Count + " landmarks stand on the heights");
            Check(Mist.Cards > 10, "only " + Mist.Cards + " mist cards lie in the valleys");
            bool LmClear(Vector3 eye, Vector3 at)
            {
                for (int i = 1; i < 40; i++)
                {
                    Vector3 q = Vector3.Lerp(eye, at, i / 40f);
                    if (G.TerrainAt(q.x, q.z) > q.y - 0.4f) return false;
                }
                return true;
            }
            // the eye: tried round the landmark, the plain's side first, near distances first
            bool LmEye(Vector3 at, float[] dists, float lift, out Vector3 eye)
            {
                float home = Mathf.Atan2(-at.x, -at.z);
                foreach (float d in dists)
                    for (int k = 0; k < 24; k++)
                    {
                        float ang = home + ((k % 2 == 0 ? 1 : -1) * ((k + 1) / 2)) * Mathf.PI / 12f;
                        float x = at.x + Mathf.Sin(ang) * d, z = at.z + Mathf.Cos(ang) * d;
                        float gy = G.TerrainAt(x, z);
                        if (gy < G.WaterY + 0.2f) continue;
                        eye = new Vector3(x, gy + lift, z);
                        if (LmClear(eye, at)) return true;
                    }
                eye = Vector3.zero;
                return false;
            }
            IEnumerator LmShoot(string name, Vector3 at, float[] dists, float lift)
            {
                if (!LmEye(at, dists, lift, out Vector3 eye))
                {
                    Note("scene " + name + ": no clear line of sight to " + at);
                    yield break;
                }
                p.Place(new Vector3(eye.x, G.TerrainAt(eye.x, eye.z) + 0.05f, eye.z), Quaternion.LookRotation(new Vector3(at.x - eye.x, 0f, at.z - eye.z)));
                CameraRig.I.Snap();
                CameraRig.I.enabled = false;
                var cam = CameraRig.I.GetComponent<Camera>();
                cam.transform.position = eye;
                cam.transform.LookAt(at);
                yield return Shot("scene_" + name, 14);
                CameraRig.I.enabled = true;
                Note("scene " + name + " eye " + eye + " looking at " + at + " (" + Vector3.Distance(eye, at).ToString("0") + " m)");
            }
            var lmLooks = new (string name, string kind, float up, float[] dists, float lift)[]
            {
                ("lm_wall", "frontier_wall", 2.5f, new[] { 34f, 40f, 28f, 48f }, 1.7f),
                ("lm_tower", "watchtower_ruin", 4f, new[] { 32f, 38f, 26f, 46f }, 1.7f),
                ("lm_temple", "cliff_temple", 3f, new[] { 34f, 40f, 28f, 50f }, 1.7f),
                ("lm_gate", "stone_gate", 3f, new[] { 22f, 28f, 18f }, 1.7f),
                ("lm_shrine", "wayside_shrine", 1.2f, new[] { 9f, 12f, 7f }, 1.7f),
                ("lm_stele", "stele", 1.8f, new[] { 10f, 14f, 8f }, 1.7f),
                // the pine slopes: the wall's ridge from further out, so the clothed slopes fill the frame
                ("lm_pine_slopes", "frontier_wall", 0f, new[] { 130f, 160f, 110f, 190f }, 6f),
            };
            foreach (var lmK in lmLooks)
            {
                Vector3 lmTarget = Vector3.zero;
                bool lmHave = false;
                foreach (object lmO in lmMarks)
                {
                    var lmL = J.L(lmO);
                    if (lmL.Count < 4 || J.S(lmL[0]) != lmK.kind) continue;
                    lmTarget = G.P(J.F(lmL[1]), J.F(lmL[2]), J.F(lmL[3])) + Vector3.up * lmK.up;
                    lmHave = true;
                    break;
                }
                if (!lmHave) { Note("scene " + lmK.name + ": no " + lmK.kind); continue; }
                yield return LmShoot(lmK.name, lmTarget, lmK.dists, lmK.lift);
            }
            {
                // the mist: the card nearest the plain, from 60-120 m off, a little above the ground
                Vector3 lmBest = Vector3.zero;
                float lmLeast = float.MaxValue;
                foreach (object lmO in J.L(J.Get(G.World, "mist")))
                {
                    var lmL = J.L(lmO);
                    if (lmL.Count < 6) continue;
                    var lmC = G.P(J.F(lmL[0]), J.F(lmL[1]), J.F(lmL[2]));
                    float lmD = new Vector2(lmC.x, lmC.z).magnitude;
                    if (lmD < lmLeast) { lmLeast = lmD; lmBest = lmC; }
                }
                if (lmLeast < float.MaxValue) yield return LmShoot("lm_mist", lmBest, new[] { 80f, 100f, 60f, 120f }, 4f);
            }
            Note("scene: peaks " + Peaks.Placed + " placed, " + Peaks.Solid + " solid, from " + Peaks.Templates + " models");
            Check(Peaks.Placed > 60, "only " + Peaks.Placed + " rock towers and cliffs stand round the region");
            // the scans from nature: they stand in the world, and one of each kind is looked at from close by
            Note("scene: scans ready " + Nature.Ready + ", placed " + Nature.Placed + " in " + Nature.Stands.Count + " spots");
            Check(Nature.Ready, "the scanned trees, rocks and plants are not in this build");
            Check(Nature.Placed > 1500, "only " + Nature.Placed + " scanned models stand in the world");
            var close = new (string kind, float back, float pitch, float dist)[]
            {
                ("tree", 6f, 8f, 7f), ("fir", 7f, 6f, 8f), ("bush", 3.5f, 14f, 4f), ("rock", 3f, 16f, 3.5f),
                ("fern", 2.2f, 22f, 2.6f), ("weed", 2f, 24f, 2.4f), ("flower", 2f, 26f, 2.4f), ("log", 4f, 16f, 4f),
            };
            foreach (var c in close)
            {
                // the nearest of the kind to the forest's edge that has dry, even ground in front of it
                Vector3 from = new Vector3(-1220f, 0f, -440f), best = Vector3.zero;
                float least = float.MaxValue, yawTo = 0f;
                foreach (var st in Nature.Stands)
                {
                    if (st.Key != c.kind) continue;
                    float d = (st.Value.x - from.x) * (st.Value.x - from.x) + (st.Value.z - from.z) * (st.Value.z - from.z);
                    if (d >= least) continue;
                    for (int k = 0; k < 8; k++)
                    {
                        float yaw = k * 45f + 20f;
                        Vector3 dir = Quaternion.Euler(0f, yaw, 0f) * Vector3.forward;
                        Vector3 foot = st.Value - dir * c.back;
                        float fy = G.TerrainAt(foot.x, foot.z);
                        if (fy < G.WaterY + 0.15f || Mathf.Abs(fy - st.Value.y) > 1.2f) continue;
                        least = d;
                        best = new Vector3(foot.x, fy + 0.05f, foot.z);
                        yawTo = yaw;
                        break;
                    }
                }
                Check(least < float.MaxValue, "no scanned " + c.kind + " stands anywhere");
                if (least == float.MaxValue) continue;
                p.Place(best, Quaternion.Euler(0f, yawTo, 0f));
                CameraRig.I.SetView(yawTo, c.pitch, c.dist);
                CameraRig.I.Snap();
                yield return Shot("scene_close_" + c.kind, 14);
                Note("scene close " + c.kind + " at " + best);
            }
            // the haze's own check: bands every 5 m of height must lie level across the land, the same from two sides
            JadePost.HazeDebug = 1f;
            CameraRig.I.SetView(0f, 10f, 12f);
            yield return Shot("scene_haze_bands_a", 6);
            CameraRig.I.SetView(120f, 10f, 12f);
            yield return Shot("scene_haze_bands_b", 6);
            JadePost.HazeDebug = 0f;
            // Low textures: the plain ground; no grass
            var keep = Options.Now.Copy();
            var low = Options.Now.Copy();
            Options.Preset(low, 0);
            low.Grass = 0;
            Options.Now = low;
            Options.Apply(false);
            Check(!TerrainBuilder.Full, "Low textures still draw the full ground surface");
            yield return Shot("scene_low", 10);
            Check(GrassField.I == null || GrassField.I.PatchCount == 0, "grass Off leaves " + (GrassField.I != null ? GrassField.I.PatchCount : 0) + " patches standing");
            Options.Now = keep;
            Options.Apply(false);
            Check(TerrainBuilder.Full == TerrainBuilder.FullPossible, "the full ground surface did not come back");
            Hud.I.Hidden = false;
        }

        IEnumerator BridgeWalk(Player p)
        {
            Note("bridges: " + G.DeckCount);
            Check(G.DeckCount >= 11, "world.json lists " + G.DeckCount + " bridges, 11 stand in the region");
            Hud.I.Hidden = true;
            var shown = new HashSet<string>();
            for (int i = 0; i < G.DeckCount; i++)
            {
                // the ends lie just off the deck: in the city a house or a wall may stand a few steps beyond a bridge
                G.DeckEnds(i, 1.5f, out Vector3 a, out Vector3 b, out string kind);
                Check(G.Walkable(a.x, a.z) && G.Walkable(b.x, b.z), "bridge " + i + " (" + kind + "): a bank end is not walkable");
                Vector3 mid = (a + b) * 0.5f;
                Check(G.DeckAt(mid.x, mid.z, out float deckY) && deckY > G.TerrainAt(mid.x, mid.z) + 0.3f && G.Walkable(mid.x, mid.z), "bridge " + i + " (" + kind + "): the middle is not a deck over the stream bed");
                for (int way = 0; way < 2; way++)
                {
                    Vector3 from = way == 0 ? a : b, to = way == 0 ? b : a;
                    p.Place(from, Quaternion.LookRotation(new Vector3(to.x - from.x, 0f, to.z - from.z)));
                    CameraRig.I.SetView(Quaternion.LookRotation(to - from).eulerAngles.y + 35f, 22f, 16f);
                    yield return null;
                    p.WalkTo(to);
                    float limit = Time.time + Vector3.Distance(from, to) / Mathf.Max(1f, p.MoveSpeed) * 4f + 6f, top = float.MinValue;
                    bool shot = false;
                    while (p.HasGoal && Time.time < limit)
                    {
                        top = Mathf.Max(top, p.transform.position.y);
                        if (way == 0 && !shot && !shown.Contains(kind + "!") && Vector3.Distance(p.transform.position, mid) < 2.5f)
                        {
                            shot = true;
                            shown.Add(kind + "!");
                            yield return Shot("bridge_" + kind, 2);
                        }
                        yield return null;
                    }
                    float off = Vector2.Distance(new Vector2(p.transform.position.x, p.transform.position.z), new Vector2(to.x, to.z));
                    Note("bridge " + i + " " + kind + " way " + way + ": ended " + off.ToString("0.00") + " m from the far bank, highest " + top.ToString("0.00"));
                    if (off >= 0.15f)
                    {
                        // what stands in the way: the solid things within reach of where the walk ended
                        string near = "";
                        foreach (var c in Physics.OverlapSphere(p.transform.position + Vector3.up, 1.6f, ~0, QueryTriggerInteraction.Ignore))
                            if (!c.transform.IsChildOf(p.transform)) near += c.name + " (" + (c.transform.parent != null ? c.transform.parent.name : "-") + ") ";
                        Note("  in the way at " + p.transform.position + ", goal " + to + ": " + (near == "" ? "nothing solid" : near)
                             + "; can step on " + G.CanStep(p.transform.position.y, to.x, to.z, 0.2f) + ", ground there " + G.HeightAt(to.x, to.z).ToString("0.00"));
                        Hud.I.Hidden = false;
                        yield return Shot("bridge_stuck_" + i + "_" + way, 3);
                        Hud.I.Hidden = true;
                    }
                    Check(off < 0.5f && !p.HasGoal, "bridge " + i + " (" + kind + ") way " + way + ": the walk stopped " + off.ToString("0.0") + " m short");
                }
            }
            Hud.I.Hidden = false;
        }

        // Dunhuang's views, by the places in StreamingAssets/world/city1.json:
        // Godot x, z; the way the camera looks; pitch; distance
        static readonly (string, float, float, float, float, float)[] DhViews =
        {
            ("dh_01_south_gate", 0f, -146f, 0f, 7f, 22f),
            ("dh_02_main_street", 0f, -104f, 0f, 8f, 10f),
            ("dh_03_plaza", 0f, -26f, 0f, 14f, 15f),
            ("dh_04_plaza_water", 0f, -12f, 0f, 32f, 10f),
            ("dh_05_weapon_shop", 14f, -24f, 270f, 8f, 12f),
            ("dh_06_jewel_shop", -14f, 24f, 90f, 8f, 12f),
            ("dh_07_hall", 0f, -50f, 180f, 10f, 18f),
            // the palace stands at (-80, -90), 69 m wide, its front to the north at about z -55
            ("dh_08_palace", -80f, -56f, 180f, 24f, 62f),
            ("dh_08b_palace_above", -80f, -88f, 150f, 42f, 105f),
            // the brick pagoda at (98, 50): far enough back that its top is in the picture
            ("dh_09_pagoda", 98f, 34f, 0f, 16f, 58f),
            ("dh_10_canal", 30f, 70f, 270f, 22f, 12f),
            ("dh_11_east_street", 60f, 0f, 270f, 8f, 10f),
            // the lane at x 50.5 that runs from the stalls' street up to the canal, between the houses
            ("dh_12_houses", 51f, 30f, 0f, 10f, 10f),
            ("dh_12b_houses_south", 50.5f, 50f, 180f, 12f, 11f),
            ("dh_13_above_south", 0f, -40f, 0f, 38f, 120f),
            ("dh_14_above_north", 10f, 60f, 200f, 30f, 95f),
            // the gates seen whole from the road outside (south: gate_0, east: gate_1)
            ("dh_01c_south_gate_far", 0f, -152f, 0f, 3f, 42f),
            ("dh_01d_east_gate_out", 152f, 0f, 90f, 3f, 42f),
        };

        // views the camera rig cannot give (looking up close): name; the eye (Godot x, height
        // above the ground, z); the point looked at (x, height above its ground, z); where the player stands (x, z)
        static readonly (string, float, float, float, float, float, float, float, float)[] DhEyes =
        {
            // the brick pagoda (98, 50) from the canal walk north-west of it, filling the picture
            ("dh_09b_pagoda_near", 74f, 1.7f, 65f, 98f, 14.6f, 50f, 82f, 60f),
            // the great hall of the palace from its court, on the marble way inside the gate hall
            ("dh_08c_palace_front", -80f, 1.8f, -66.5f, -80f, 8.5f, -100f, -78.5f, -72f),
        };

        IEnumerator DunhuangViews(Player p)
        {
            Hud.I.Hidden = true;
            foreach (var v in DhViews)
            {
                p.Place(G.OnGround(G.P(v.Item2, 0f, v.Item3)), Quaternion.Euler(0f, v.Item4, 0f));
                CameraRig.I.SetView(v.Item4, v.Item5, v.Item6);
                yield return Shot(v.Item1, v.Item1 == "dh_01_south_gate" ? 50 : 14);
            }
            foreach (var e in DhEyes)
            {
                Vector3 eye = G.OnGround(G.P(e.Item2, 0f, e.Item4), e.Item3);
                Vector3 at = G.OnGround(G.P(e.Item5, 0f, e.Item7), e.Item6);
                Vector3 stand = G.OnGround(G.P(e.Item8, 0f, e.Item9));
                Vector3 face = Vector3.ProjectOnPlane(at - stand, Vector3.up);
                p.Place(stand, Quaternion.LookRotation(face.sqrMagnitude > 0.01f ? face : Vector3.forward));
                CameraRig.Free = true;
                Camera.main.transform.position = eye;
                Camera.main.transform.LookAt(at);
                yield return Shot(e.Item1, 14);
                CameraRig.Free = false;
            }
            // the four gates: through each passage from the road outside to the street inside
            // (the gate guards stand 4.6 m off the middle line, the way between them stays clear)
            foreach (var (gx, gz) in new[] { (0f, -1f), (0f, 1f), (1f, 0f), (-1f, 0f) })
            {
                Vector3 from = G.OnGround(G.P(gx * 150f, 0f, gz * 150f)), to = G.OnGround(G.P(gx * 110f, 0f, gz * 110f));
                p.Place(from, Quaternion.LookRotation(Vector3.ProjectOnPlane(to - from, Vector3.up)));
                yield return null;
                p.WalkTo(to);
                float limit = Time.time + 30f;
                while (p.HasGoal && Time.time < limit) yield return null;
                float off = Vector2.Distance(new Vector2(p.transform.position.x, p.transform.position.z), new Vector2(to.x, to.z));
                Note("gate walk (" + gx * 130f + ", " + gz * 130f + "): ended " + off.ToString("0.00") + " m from the street inside");
                Check(off < 1f, "the way through the gate at (" + gx * 130f + ", " + gz * 130f + ") is shut: the walk stopped " + off.ToString("0.0") + " m short");
            }
        }

        IEnumerator CityWalk(Player p)
        {
            Note("city kit: ready " + City2.Ready + ", models " + City2.Models.Count);
            Check(City2.Ready && City2.Models.Count > 200, "the rebuilt city is not in this build");
            Hud.I.Hidden = true;
            // Godot x, z; the way the camera looks (Unity degrees); pitch; distance
            var views = new (string, float, float, float, float, float)[]
            {
                ("city_01_gate", 1128f, 0f, 270f, 6f, 20f),
                ("city_02_main_street", 1178f, 0f, 270f, 9f, 9f),
                ("city_03_square", 1220f, -2f, 270f, 14f, 13f),
                ("city_04_church", 1280f, 4f, 180f, 5f, 24f),
                ("city_05_atrium", 1280f, -38f, 180f, 0f, 7f),
                ("city_06_market", 1292f, 6f, 0f, 9f, 16f),
                ("city_07_caravanserai", 1322f, -48f, 270f, 8f, 14f),
                ("city_08_above_west", 1250f, 0f, 250f, 38f, 70f),
                ("city_09_above_east", 1290f, -10f, 130f, 30f, 95f),
            };
            foreach (var v in views)
            {
                p.Place(G.OnGround(G.P(v.Item2, 0f, v.Item3)), Quaternion.Euler(0f, v.Item4, 0f));
                CameraRig.I.SetView(v.Item4, v.Item5, v.Item6);
                yield return Shot(v.Item1, v.Item1 == "city_01_gate" ? 60 : 14);
            }
            // the streets, where the townsfolk stand
            int seen = 0;
            foreach (var n in Person.All)
            {
                if (n.transform.position.x > -1160f || seen >= 5) continue;
                if (seen > 0 && Person.All.IndexOf(n) % 6 != 0) continue;
                p.Place(n.transform.position + n.transform.forward * 4f, Quaternion.LookRotation(-n.transform.forward));
                CameraRig.I.SetView(n.transform.eulerAngles.y + 180f + 25f, 7f, 8f);
                yield return Shot("city_1" + seen + "_street", 14);
                seen++;
            }
            Check(p.transform.position.y - G.HeightAt(p.transform.position.x, p.transform.position.z) < 0.6f, "the player is not on the ground in the city");

            // ---- Dunhuang, rebuilt from its own kit (tools/unity/dunhuang)
            Note("dunhuang kit: ready " + City1.Ready + ", models " + City1.Models.Count + ", pools " + City1.Kit.Water.Count);
            Check(City1.Ready && City1.Models.Count > 150, "the rebuilt Dunhuang is not in this build");
            int mirrors0 = Reflections.MirrorsDrawn;
            yield return DunhuangViews(p);
            int perCity = 0;
            foreach (var kit in Cities.All) perCity += kit.Models.Count > 0 ? 1 : 0;
            Note("reflections: level " + Reflections.Level + ", probes " + Reflections.Probes + " (drawn " + Reflections.ProbesDrawn + "), mirror pictures " + (Reflections.MirrorsDrawn - mirrors0) + " on the Dunhuang tour, mirrors " + Reflections.Mirrors.Count);
            Check(Reflections.Probes >= perCity * 4 && Reflections.ProbesDrawn == Reflections.Probes, "the cities' reflection probes were not all drawn");
            Check(Reflections.MirrorsDrawn - mirrors0 > 0, "no water was mirrored on the Dunhuang tour");
            // the same canal with the sky alone and with the mirror, side by side in the pictures
            p.Place(G.OnGround(G.P(30f, 0f, 70f)), Quaternion.Euler(0f, 270f, 0f));
            CameraRig.I.SetView(270f, 22f, 12f);
            Reflections.Apply(0);
            yield return Shot("dh_20_canal_sky_only", 10);
            Reflections.Apply(1);
            yield return Shot("dh_21_canal_city_probes", 10);
            Reflections.Apply(2);
            yield return Shot("dh_22_canal_mirror", 10);
            // nobody stands inside a new wall: every townsperson of Dunhuang has open ground round them
            int boxed = 0;
            foreach (var n in Person.All)
            {
                Vector3 at = n.transform.position;
                if (Mathf.Abs(at.x) > 150f || Mathf.Abs(at.z) > 150f) continue;
                int open = 0;
                for (int k = 0; k < 8; k++)
                {
                    Vector3 dir = Quaternion.Euler(0f, k * 45f, 0f) * Vector3.forward;
                    if (!Physics.Raycast(at + Vector3.up * 1f, dir, 1.2f, ~(1 << G.ActorLayer), QueryTriggerInteraction.Ignore)) open++;
                }
                if (open < 2) { boxed++; Note("  walled in: " + n.name + " at " + at); }
            }
            Check(boxed == 0, boxed + " people of Dunhuang stand walled in");
            p.Place(G.OnGround(G.P(0f, 0f, 24f)), Quaternion.identity);
            CameraRig.I.SetView(200f, 22f, 44f);
            yield return Shot("city_20_dunhuang", 40);
            CameraRig.I.SetView(200f, 10f, 7f);
            yield return Shot("city_21_dunhuang_close", 10);
            Hud.I.Hidden = false;
            yield return Shot("city_22_dunhuang_hud", 6);
        }

        /// <summary>
        /// Esc, Options: the menu, the four tabs, what the rows really change in
        /// the game, the keys, Cancel and Default, and what is kept for the next run.
        /// </summary>
        IEnumerator OptionsWalk(Player p)
        {
            Options.Forget();
            Options.Use(new Options.Set());
            Hud.I.CloseWindows();
            p.Target = null;
            p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
            CameraRig.I.SetView(200f, 24f, 16f);
            for (int i = 0; i < 20; i++) yield return null;
            var cam = Camera.main;
            float far0 = cam.farClipPlane, actor0 = cam.layerCullDistances[G.ActorLayer], fog0 = RenderSettings.fogEndDistance;
            yield return Shot("opt_00_world_ultra", 10);

            // the menu and its two new buttons
            yield return Key(KeyCode.Escape);
            Check(MMORPGWindowManager.MenuOpen && !p.Controls, "Esc does not open the game menu");
            yield return Shot("opt_01_menu", 30);
            MMORPGWindowManager.Set("help", true);
            Check(OptionsUi.HelpOpen && !MMORPGWindowManager.MenuOpen && !p.Controls, "Help does not take the menu's place");
            yield return Shot("opt_02_help", 30);
            yield return Key(KeyCode.Escape);
            Check(!OptionsUi.HelpOpen && MMORPGWindowManager.MenuOpen, "Esc in Help does not go back to the menu");
            MMORPGWindowManager.Set("options", true);
            for (int i = 0; i < 3; i++) yield return null;
            Check(OptionsUi.Open && !MMORPGWindowManager.MenuOpen && !p.Controls, "Options does not take the menu's place");
            yield return Key(KeyCode.S);
            Check(!SkillWindowController.Open, "a window key works under the Options window");
            string[] shots = { "opt_03_video", "opt_04_sound", "opt_05_keys", "opt_06_game_display" };
            for (int t = 0; t < 4; t++)
            {
                OptionsUi.Tab = t;
                OptionsUi.GameTab = 0;
                yield return Shot(shots[t], t == 0 ? 30 : 8);
            }
            OptionsUi.GameTab = 1;
            yield return Shot("opt_07_game_names", 8);
            OptionsUi.GameTab = 2;
            yield return Shot("opt_08_game_other", 8);

            // the picture: the Low quality, brighter, and what the game then really runs with
            OptionsUi.Tab = 0;
            Options.Preset(OptionsUi.Edit, 0);
            OptionsUi.Edit.Brightness = 2;
            OptionsUi.Edit.VSync = false;
            OptionsUi.Edit.FrameLimit = 1;
            Check(!OptionsUi.Edit.Same(Options.Now), "a changed row is not seen as a change");
            Check(cam.farClipPlane == far0 && QualitySettings.shadows == ShadowQuality.All, "a row changed the game before Apply");
            OptionsUi.Apply();
            for (int i = 0; i < 3; i++) yield return null;
            Note("options low: shadows " + QualitySettings.shadows + ", far " + cam.farClipPlane.ToString("0") + " (was " + far0.ToString("0") + "), fog end " + RenderSettings.fogEndDistance.ToString("0")
                 + " (was " + fog0.ToString("0") + "), actors " + cam.layerCullDistances[G.ActorLayer].ToString("0") + " (was " + actor0.ToString("0") + "), mip limit " + QualitySettings.globalTextureMipmapLimit
                 + ", msaa " + QualitySettings.antiAliasing + ", glow " + JadePost.Bloom + ", soft shade " + JadePost.SoftShade + ", smoothing " + JadePost.Smooth + ", brightness " + JadePost.Brightness.ToString("0.00")
                 + ", vsync " + QualitySettings.vSyncCount + ", frame limit " + Application.targetFrameRate);
            Check(QualitySettings.shadows == ShadowQuality.Disable, "Low: the shadows are still on");
            Check(cam.farClipPlane < far0 * 0.6f && RenderSettings.fogEndDistance < fog0 * 0.6f, "Low: the view is as far as before");
            Check(cam.layerCullDistances[G.ActorLayer] < actor0 * 0.7f, "Low: people are drawn as far as before");
            Check(QualitySettings.globalTextureMipmapLimit == 2 && QualitySettings.anisotropicFiltering == AnisotropicFiltering.Disable, "Low: the textures are as before");
            Check(QualitySettings.antiAliasing == 0 && !JadePost.Bloom && !JadePost.SoftShade && !JadePost.Smooth, "Low: a finishing pass is still on");
            Check(JadePost.Brightness > 1.1f, "Bright: the picture is as bright as before");
            Check(QualitySettings.vSyncCount == 0 && Application.targetFrameRate == 60, "vertical sync off with a limit of 60 is not what runs");
            Check(Options.Now.Quality == 0 && OptionsUi.Edit.Same(Options.Now), "after Apply the window and the game differ");
            yield return Shot("opt_09_video_low", 8);
            OptionsUi.Show(false);
            yield return Shot("opt_10_world_low", 20);
            MMORPGWindowManager.Set("options", true);
            OptionsUi.Edit.Shadows = 2;
            OptionsUi.Apply();
            Check(Options.Now.Quality == 4 && QualitySettings.shadows == ShadowQuality.All && QualitySettings.shadowDistance == 100f, "one row changed by hand: the quality does not read Custom, or medium shadows are not what runs");
            OptionsUi.Default();
            OptionsUi.Apply();
            for (int i = 0; i < 3; i++) yield return null;
            Check(Options.Now.Quality == 3 && cam.farClipPlane == far0 && RenderSettings.fogEndDistance == fog0 && QualitySettings.shadowDistance == 150f && QualitySettings.globalTextureMipmapLimit == 0
                  && JadePost.Bloom && JadePost.SoftShade && JadePost.Smooth && JadePost.Brightness == 1f && QualitySettings.vSyncCount == 1 && Application.targetFrameRate == 120,
                  "Default on the Video tab does not bring the first picture back");

            // sound: heard while the slider moves, and Cancel puts it back
            OptionsUi.Tab = 1;
            OptionsUi.Edit.Music = 0.5f;
            OptionsUi.Edit.EffectsOn = false;
            for (int i = 0; i < 3; i++) yield return null;
            Check(Mathf.Abs(Sfx.MusicGain - 0.25f) < 0.01f && Sfx.EffectGain == 0f, "the sliders are not heard while they are moved");
            yield return Shot("opt_11_sound_changed", 6);
            yield return Key(KeyCode.Escape);
            for (int i = 0; i < 3; i++) yield return null;
            Check(!OptionsUi.Open && MMORPGWindowManager.MenuOpen, "Esc in Options does not go back to the menu");
            Check(Sfx.MusicGain == 1f && Sfx.EffectGain == 1f && Options.Now.Music == 1f && Options.Now.EffectsOn, "Cancel does not put the sound back");
            MMORPGWindowManager.Set("options", true);
            OptionsUi.Tab = 1;
            OptionsUi.Edit.Music = 0.5f;
            OptionsUi.Edit.AmbienceOn = false;
            OptionsUi.Apply();
            OptionsUi.Show(false);
            for (int i = 0; i < 3; i++) yield return null;
            Check(Mathf.Abs(Sfx.MusicGain - 0.25f) < 0.01f && Sfx.AmbienceGain == 0f && Sfx.EffectGain == 1f, "applied sound levels do not stay after the window closes");

            // keys: a new key, a key taken from another action, Esc and Delete in a waiting box
            MMORPGWindowManager.Set("options", true);
            OptionsUi.Tab = 2;
            OptionsUi.Listen("bag", 0);
            yield return Key(KeyCode.G);
            Check(!OptionsUi.Listening && OptionsUi.Edit.Keys["bag"].Length == 2 && OptionsUi.Edit.Keys["bag"][0] == KeyCode.G, "a pressed key does not land in its box");
            OptionsUi.Listen("pets", 0);
            yield return Key(KeyCode.C);
            Check(OptionsUi.Edit.Keys["pets"][0] == KeyCode.C && OptionsUi.Edit.Keys["character"].Length == 0, "a key in use is not taken from the action that had it");
            OptionsUi.Listen("map", 1);
            yield return Key(KeyCode.Escape);
            Check(OptionsUi.Open && !OptionsUi.Listening && OptionsUi.Edit.Keys["map"].Length == 1, "Esc in a waiting key box closes the window or changes the key");
            OptionsUi.Listen("quests", 1);
            yield return Key(KeyCode.Delete);
            Check(OptionsUi.Edit.Keys["quests"].Length == 1 && OptionsUi.Edit.Keys["quests"][0] == KeyCode.K, "Delete does not empty a key box");
            OptionsUi.Listen("mall", 0);
            yield return Key(KeyCode.Alpha1);
            Check(OptionsUi.Listening && OptionsUi.Edit.Keys["mall"][0] == KeyCode.F10, "a skill bar key can be given away");
            OptionsUi.StopListening();
            yield return Shot("opt_12_keys_changed", 6);
            OptionsUi.Confirm();
            for (int i = 0; i < 3; i++) yield return null;
            Check(!OptionsUi.Open && MMORPGWindowManager.MenuOpen, "Confirm does not close the window");
            yield return Key(KeyCode.Escape);
            Check(!MMORPGWindowManager.AnyOpen && p.Controls, "the menu does not close after Options");
            yield return Key(KeyCode.I);
            Check(!BagUi.BagOpen, "the old bag key still opens the bag");
            yield return Key(KeyCode.G);
            Check(BagUi.BagOpen, "the new bag key does not open the bag");
            yield return Key(KeyCode.G);
            yield return Key(KeyCode.C);
            Check(PetUi.Open && !CharacterWindowController.Open, "C, given to Pets, does not open the Pets window");
            yield return Key(KeyCode.C);
            Check(KeyboardInputManager.Hint("bag") == "G" && KeyboardInputManager.Hint("character") == "", "the hint lines do not follow the keys");
            yield return Shot("opt_13_world_new_keys", 10);

            // kept for the next run: forget what is in force, read it back
            Options.Now = new Options.Set();
            Options.Apply(false);
            Check(KeyboardInputManager.Hint("bag") == "I" && Sfx.MusicGain == 1f, "the test could not put the defaults in force");
            Options.Load();
            Check(KeyboardInputManager.Hint("bag") == "G" && Options.Now.Keys["pets"][0] == KeyCode.C && Mathf.Abs(Sfx.MusicGain - 0.25f) < 0.01f && !Options.Now.AmbienceOn,
                  "what was applied is not read back at the next start");

            // Default on the Keys tab
            MMORPGWindowManager.Set("options", true);
            OptionsUi.Tab = 2;
            OptionsUi.Default();
            OptionsUi.Apply();
            OptionsUi.Show(false);
            yield return Key(KeyCode.I);
            Check(BagUi.BagOpen && KeyboardInputManager.Hint("character") == "C", "Default on the Keys tab does not bring the first keys back");
            yield return Key(KeyCode.I);

            // what the screen shows
            MMORPGWindowManager.Set("options", true);
            OptionsUi.Tab = 3;
            OptionsUi.Edit.MiniMap = false;
            OptionsUi.Edit.Hints = false;
            OptionsUi.Edit.Tracker = false;
            OptionsUi.Edit.NpcNames = false;
            OptionsUi.Edit.MyName = true;
            OptionsUi.Edit.Fps = true;
            OptionsUi.Apply();
            OptionsUi.Show(false);
            yield return Shot("opt_14_world_plain", 12);
            int hp = p.Hp;
            p.Hp = Mathf.Max(1, p.Stat("maxHP") / 8);
            yield return Shot("opt_15_low_health", 12);
            p.Hp = hp;

            // as it was found
            Options.Use(new Options.Set());
            Options.Forget();
            Hud.I.CloseWindows();
            for (int i = 0; i < 3; i++) yield return null;
            Check(cam.farClipPlane == far0 && Sfx.MusicGain == 1f && KeyboardInputManager.Hint("bag") == "I", "the walk does not leave the options as it found them");
        }

        IEnumerator Shot(string shot, int frames)
        {
            // the pointer rests mid-screen in a test run: the window pictures are taken without it, one keeps its tooltip
            UiKit.Blind = shot.StartsWith("p17_") && shot != "p17_02_s_fire_tree";
            for (int i = 0; i < frames; i++) yield return null;
            ScreenCapture.CaptureScreenshot(Path.Combine(dir, shot + ".png"));
            yield return null;
            yield return null;
            UiKit.Blind = false;
            Note("shot " + shot);
        }
    }
}
