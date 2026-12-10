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
