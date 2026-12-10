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

        void Note(string s)
        {
            report.Add(s);
            Debug.Log("[SelfTest] " + s);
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
