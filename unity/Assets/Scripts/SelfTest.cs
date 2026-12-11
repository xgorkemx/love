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
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-jadelook") >= 0)
            {
                // only the look (a short run, for working on it)
                yield return LookWalk(p);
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
            yield return AlchemyWalk(p);
            yield return LookWalk(p);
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

        /// <summary>The skills: points, learning, every one of the eighteen cast on living monsters, the window, the file.</summary>
        IEnumerator SkillsWalk(Player p)
        {
            Hud.I.CloseTeleport();
            BagUi.BagOpen = false;
            Skills.Rank.Clear();
            for (int i = 0; i < Skills.BarSize; i++) Skills.Bar[i] = null;
            p.Level = 1;
            Note("skills: " + Skills.All.Count + " in " + Skills.Paths.Length + " paths; points at level 1/5/10/18/24: " + Skills.Earned(1) + "/" + Skills.Earned(5) + "/" +
                 Skills.Earned(10) + "/" + Skills.Earned(18) + "/" + Skills.Earned(24) + " (all ranks would take " + Skills.All.Count * Skills.MaxRank + ")");
            Note("level 1: lunge -> '" + Skills.CanLearn(Skills.Get("lunge"), 1) + "', twin learned " + Skills.Learn(Skills.Get("twin"), p) + ", bar[0] " + Skills.Bar[0] +
                 ", then spark -> '" + Skills.CanLearn(Skills.Get("spark"), 1) + "'");

            // mana: what a bar of it buys at different levels
            foreach (int lv in new[] { 1, 6, 12, 18, 24 })
            {
                p.Level = lv;
                int top = p.Stat("maxMP"), dear = 0, all = 0;
                string dearest = "";
                foreach (var d in Skills.All)
                {
                    if (d.Req > lv) continue;
                    int r = Mathf.Clamp(lv - d.Req + 1, 1, Skills.MaxRank), c = Skills.Cost(d, r, lv);
                    all += c;
                    if (c > dear) { dear = c; dearest = d.Name + " r" + r; }
                }
                var sp = Skills.Get("spark");
                Note("  mana at level " + lv + ": " + top + ", comes back " + (top * 0.008f * 10f).ToString("0") + " in 10 s; Spark Bolt costs " +
                     Skills.Cost(sp, Mathf.Clamp(lv, 1, Skills.MaxRank), lv) + "; dearest " + dearest + " " + dear + "; one of everything learnable " + all);
            }

            // a seasoned character: one rank of everything, the rest into the first skills of each path
            p.Level = 20;
            foreach (var d in Skills.All) Skills.Learn(d, p);
            foreach (string id in new[] { "twin", "spark", "bash", "crescent", "frost", "stance" })
                while (Skills.Learn(Skills.Get(id), p)) { }
            p.Hp = p.Stat("maxHP");
            p.Mp = p.Stat("maxMP");
            Note("level 20: spent " + Skills.Spent + " of " + Skills.Earned(20) + ", free " + Skills.Free(20) + "; blade/storm/guard points " + Skills.PathPoints("blade") + "/" +
                 Skills.PathPoints("storm") + "/" + Skills.PathPoints("guard") + "; attack " + p.Stat("atk") + " mana " + p.Stat("maxMP") + " life " + p.Stat("maxHP") +
                 "; bar " + string.Join(",", Skills.Bar));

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
            p.HoldBlows = true;
            if (heart == null)
            {
                Note("no monsters of level 15-21 to try the skills on");
                yield break;
            }
            Note("skills tried at " + heart.Title + " (level " + heart.Level + "), " + most + " monsters within 14 m");

            var shots = new Dictionary<string, float>
            {
                { "crescent", 0.36f }, { "lunge", 0.36f }, { "petals", 0.42f }, { "thousand", 0.55f }, { "frost", 0.38f }, { "chain", 0.3f },
                { "pillar", 0.7f }, { "thunder", 0.48f }, { "tempest", 1.3f }, { "charge", 0.42f }, { "thorns", 0.5f }, { "cry", 0.5f },
            };
            int shotNo = 0;
            foreach (var d in Skills.All)
            {
                // someone to use it on
                Monster t = null;
                float wait0 = Time.time;
                while (t == null && Time.time - wait0 < 12f)
                {
                    foreach (var x in Monster.All)
                    {
                        if (!x.Alive || x.Boss || (x.Home - heart.Home).magnitude > 16f) continue;
                        if (t == null || (x.transform.position - heart.Home).sqrMagnitude < (t.transform.position - heart.Home).sqrMagnitude) t = x;
                    }
                    if (t == null) yield return null;
                }
                if (t == null)
                {
                    Note("  " + d.Name + ": nothing alive to use it on");
                    continue;
                }
                float away = d.Range >= 10f ? 9f : (d.NeedsTarget ? 2.2f : 2.6f);
                Vector3 side = new Vector3(0.6f, 0f, -0.8f) * (away + t.Radius);
                p.Place(G.OnGround(t.transform.position + side), Quaternion.LookRotation(-side));
                CameraRig.I.SetView(Quaternion.LookRotation(-side).eulerAngles.y + 55f, 30f, d.Range >= 10f || d.Radius >= 6f ? 15f : 10f);
                p.Hp = p.Stat("maxHP");
                p.Mp = p.Stat("maxMP");
                Skills.ClearWaits();
                p.Target = t;
                yield return null;
                long dealt0 = p.Dealt;
                int mp0 = p.Mp, hp0 = p.Hp, thp = t.Hp, level0 = p.Level;
                bool began = p.TryCast(d.Id);
                float c0 = Time.time;
                bool shot = !shots.ContainsKey(d.Id);
                Time.timeScale = 0.3f;
                string during = "";
                while (Time.time - c0 < 6f && (p.Busy || Time.time - c0 < 0.2f))
                {
                    if (!shot && Time.time - c0 >= shots[d.Id])
                    {
                        shot = true;
                        ScreenCapture.CaptureScreenshot(Path.Combine(dir, "s" + (shotNo++).ToString("00") + "_skill_" + d.Id + ".png"));
                    }
                    if (t.StatusText != "") during = t.StatusText;
                    yield return null;
                }
                // what follows the cast: the bolt in flight, the bleeding, the storm
                float after = d.Id == "tempest" ? 8.5f : (d.Id == "thorns" ? 4f : 1.6f);
                if (d.Id != "thorns" && d.Id != "tempest") p.Target = null;
                float a0 = Time.time;
                while (Time.time - a0 < after)
                {
                    if (!shot && Time.time - c0 >= shots[d.Id])
                    {
                        shot = true;
                        ScreenCapture.CaptureScreenshot(Path.Combine(dir, "s" + (shotNo++).ToString("00") + "_skill_" + d.Id + ".png"));
                    }
                    if (t.StatusText != "") during = t.StatusText;
                    if (Time.time - a0 > 0.5f) Time.timeScale = 1f;
                    yield return null;
                }
                Time.timeScale = 1f;
                var buffs = new List<string>();
                foreach (var b in p.Buffs) buffs.Add(b.Name + " " + b.Left.ToString("0") + "s" + (b.Absorb > 0 ? " ward " + b.Absorb : ""));
                Note("  " + d.Name + " r" + Skills.RankOf(d.Id) + ": began " + began + ", mana " + mp0 + " -> " + p.Mp + " (cost " + Skills.Cost(d, Skills.RankOf(d.Id), level0) + "), damage " +
                     (p.Dealt - dealt0) + ", target " + t.Title + " " + thp + " -> " + (t.Alive ? t.Hp.ToString() : "dead") + (during != "" ? " [" + during + "]" : "") +
                     ", wait left " + Skills.WaitLeft(d.Id).ToString("0.0") + " s" + (buffs.Count > 0 ? ", on me: " + string.Join("; ", buffs) : "") +
                     (p.Hp != hp0 ? ", my life " + hp0 + " -> " + p.Hp : ""));
                p.ClearBuffs();
                p.Target = null;
                if (!p.Alive)
                {
                    while (!p.Alive) yield return null;
                    Note("  (fell during the trial and woke again)");
                }
            }

            // refusals
            p.HoldBlows = false;
            p.Hp = p.Stat("maxHP");
            p.Mp = 0;
            Skills.ClearWaits();
            Note("without mana: frost cast " + p.TryCast("frost") + "; life steady");
            p.Mp = p.Stat("maxMP");
            p.Target = null;
            p.Place(G.OnGround(G.P(0f, 0f, 60f)), Quaternion.identity);
            yield return null;
            bool noTarget = p.TryCast("twin");
            bool self = p.TryCast("stance");
            float w0 = Time.time;
            while (p.Busy && Time.time - w0 < 4f) yield return null;
            Skills.GlobalReady = 0f;
            bool again = p.TryCast("stance");
            Note("in town: twin without an enemy " + noTarget + ", stance " + self + ", stance again at once " + again + " (wait " + Skills.WaitLeft("stance").ToString("0") + " s)");

            // the window and the bar
            CameraRig.I.SetView(20f, 22f, 9f);
            SkillUi.Open = true;
            yield return Shot("30_skill_window", 8);
            SkillUi.Open = false;

            // the file keeps them; unlearning gives every point back for gold
            string json = Save.ToJson(p);
            int spent = Skills.Spent, gold = p.Gold;
            Skills.Rank.Clear();
            Skills.Bar[0] = null;
            Save.Apply(p, json);
            Note("save with skills: " + json.Length + " characters, the same after reading back: " + (Save.ToJson(p) == json) + ", spent " + spent + " = " + Skills.Spent);
            Save.Apply(p, "{\"v\":1,\"level\":7,\"exp\":10,\"gold\":" + gold + ",\"worn\":{},\"bag\":[]}");
            Note("an old file without skills: level " + p.Level + ", spent " + Skills.Spent + ", free " + Skills.Free(p.Level));
            Save.Apply(p, json);
            p.ClearBuffs();
            p.Gold = 100;
            string poor = Skills.Reset(p);
            p.Gold = gold = 9000;
            string ok = Skills.Reset(p);
            Note("unlearn with 100 gold: '" + poor + "'; with " + gold + ": '" + ok + "' -> spent " + Skills.Spent + ", free " + Skills.Free(p.Level) + ", gold " + p.Gold +
                 " (price " + Skills.ResetPrice(p.Level) + ")");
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
            foreach (var kv in J.D(J.Get(Items.Data, "default_equip"))) Items.SetWorn(kv.Key, new Stack(J.S(kv.Value), 1));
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
                foreach (var tr in wd.Bone("spine_03").GetComponentsInChildren<Transform>()) if (tr.name == "Glow") glowing++;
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

            // the people of the city wear the same materials
            // (a few merchants are other models with their own textures; they keep their own shader)
            int people = 0, surfaces = 0, mixed = 0, own = 0;
            foreach (var n in Person.All)
            {
                int jade = 0, other = 0;
                foreach (var r in n.GetComponentsInChildren<SkinnedMeshRenderer>())
                {
                    if (!r.enabled) continue;
                    foreach (var m in r.sharedMaterials)
                    {
                        if (m == null) continue;
                        surfaces++;
                        if (m.shader.name.StartsWith("Jade/Character")) jade++; else other++;
                    }
                }
                if (jade > 0) people++;
                if (jade > 0 && other > 0) mixed++;
                if (jade == 0 && other > 0) own++;
            }
            Note("  people in the character shader: " + people + " of " + Person.All.Count + " (" + own + " are models of their own), surfaces " + surfaces + ", people with a surface left in another shader " + mixed + "; materials made " + CharMat.Count);
            Check(people > 0 && mixed == 0, "people are not wholly in the character shader");
            Person someone = null;
            foreach (var n in Person.All)
                if (someone == null || (n.transform.position - p.transform.position).sqrMagnitude < (someone.transform.position - p.transform.position).sqrMagnitude) someone = n;
            if (someone != null)
            {
                Hud.I.Hidden = true;
                p.Place(someone.transform.position + someone.transform.forward * 2.2f + someone.transform.right * 0.9f, Quaternion.LookRotation(-someone.transform.forward));
                CameraRig.I.SetView(someone.transform.eulerAngles.y + 165f, 6f, 3.4f);
                yield return Shot("62_person_and_player", 12);
                Hud.I.Hidden = false;
            }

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

        IEnumerator Shot(string shot, int frames)
        {
            for (int i = 0; i < frames; i++) yield return null;
            ScreenCapture.CaptureScreenshot(Path.Combine(dir, shot + ".png"));
            yield return null;
            yield return null;
            Note("shot " + shot);
        }
    }
}
