using System.Collections.Generic;
using Jade.Net;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Playing on a Jade Caravan game server (the Godot server of pc/, the
    /// same one the Godot client uses): account, characters, and the shared
    /// world. Online, the server owns the character and the monsters: this
    /// client sends where it walks and what it attacks, and shows what the
    /// server answers. Nothing of the single-player rules runs meanwhile; the
    /// single-player character is put away on entering and comes back on
    /// leaving.
    /// </summary>
    public static class Online
    {
        public enum Step { Off, Connecting, Hello, Login, Working, Chars, Entering, World }

        public static Step At = Step.Off;
        public static bool Active => At == Step.World;
        public static bool Busy => At == Step.Connecting || At == Step.Hello || At == Step.Working || At == Step.Entering;
        public static string Host = "127.0.0.1";
        public static int Port = NetClient.DefaultPort;
        public static string User = "", Note = "";
        public static List<object> Roster = new List<object>();
        public static long MyId;
        public static int MaxHp, MaxMp;
        // what has come so far (shown with F3, and read by the test walk)
        public static int MonsPackets, PosPackets, Floats, Chats, Syncs, Fixes;
        /// <summary>The longest way the server has pulled the player back, in metres.</summary>
        public static float BiggestFix;
        public static string LastChat = "", LastChatFrom = "";
        /// <summary>The last chat lines heard, "from\ttext" (the newest last).</summary>
        public static readonly List<string> Heard = new List<string>();
        /// <summary>How the last character asked for came out: 1 made, -1 refused, 0 not answered yet.</summary>
        public static int CreateResult;
        // the answer to the last name check
        public static string NameChecked = "", NameMsg = "";
        public static bool NameOk;
        public static int NameAnswers;
        public static int RoundTripMs => net != null ? net.RoundTripMs : 0;

        static NetClient net;
        static string secret, pendingUser;
        static string snapshot, lookSig = "";
        static Vector3 homePos;
        static Quaternion homeRot;
        static bool saveWas;
        static int combat = -1;
        static float posAt;
        static Vector3 sentAt;
        static readonly List<Dictionary<string, object>> inbox = new List<Dictionary<string, object>>();
        static readonly Dictionary<long, Drop> drops = new Dictionary<long, Drop>();

        // ------------------------------------------------------------ what the player asks for

        /// <summary>The last Connect found nobody listening (not a refusal: there was no server to refuse).</summary>
        public static bool NoServer { get; private set; }
        /// <summary>The roster is the test character of the profile on this computer: no server answered (TestHero).</summary>
        public static bool Local { get; private set; }

        /// <summary>
        /// No server answered: the ID and the password open the profile kept
        /// on this computer, and its test character stands in the roster.
        /// "" or why not.
        /// </summary>
        public static string LocalLogin(string user, string password)
        {
            Close();
            string why = TestHero.Login(user, password);
            if (why != "") return why;
            var line = TestHero.Begin(Player.Me);
            if (line == null) return "The game is not ready yet.";
            Local = true;
            NewAccount = false;
            User = TestHero.User;
            Roster = new List<object> { line };
            At = Step.Chars;
            return "";
        }

        public static void Connect(string host, int port)
        {
            Close();
            NoServer = false;
            Host = host.Trim();
            Port = port;
            Note = "";
            net = new NetClient();
            try
            {
                net.Connect(Host, Port);
                At = Step.Connecting;
            }
            catch (System.Exception e)
            {
                Note = "Cannot reach " + Host + ": " + e.Message;
                net = null;
                At = Step.Off;
                NoServer = true;
            }
        }

        /// <summary>Log in, or make the account. The password stays here: the server is sent a proof made from it.</summary>
        /// <summary>Whether the last login made its account (an ID the server did not know).</summary>
        public static bool NewAccount { get; private set; }
        static string again;            // the password once more, only until the server has answered the first try
        static string refusal = "";     // what the server said to that first try
        static bool creating;

        public static void Login(string user, string password, bool create, bool orCreate = false)
        {
            if (At != Step.Login || net == null) return;
            pendingUser = user.Trim().ToLowerInvariant();
            if (pendingUser.Length < 3 || password.Length < 4)
            {
                Note = pendingUser.Length < 3 ? "Account IDs are 3–16 characters long." : "The password is too short.";
                return;
            }
            secret = password;
            // with `orCreate` an ID the server does not know becomes an account with this password
            again = orCreate && !create ? password : null;
            refusal = "";
            creating = create;
            NewAccount = false;
            Note = "";
            At = Step.Working;
            net.Send("auth_salt", "user", pendingUser, "new", create);
        }

        /// <summary>Ask the server whether a character may be called `name` (answered in NameChecked, NameOk, NameMsg).</summary>
        public static void CheckName(string name)
        {
            if (At == Step.Chars && net != null) net.Send("name_check", "name", name.Trim());
        }

        public static void CreateCharacter(string name, string archetype, bool female, int hair, int hairColour, int skin, int outfit, int height = 2, int weight = 2, string gear = "", int preset = -1)
        {
            if (At != Step.Chars) return;
            if (Local) { Note = "Characters are made on a server. Without one there is the test character."; return; }
            Note = "";
            CreateResult = 0;
            At = Step.Working;
            net.Send("char_create", "name", name.Trim(), "app", new Dictionary<string, object>
            {
                { "archetype", archetype }, { "gender", female ? "female" : "male" }, { "hair", hair }, { "hairColor", hairColour },
                { "skin", skin }, { "outfit", outfit }, { "hat", false }, { "height", height }, { "weight", weight }, { "gear", gear }, { "preset", preset },
            });
        }

        public static void DeleteCharacter(string id)
        {
            if (At != Step.Chars) return;
            if (Local) { Note = "The test character cannot be deleted."; return; }
            At = Step.Working;
            net.Send("char_delete", "id", id);
        }

        public static void Enter(string id)
        {
            if (At != Step.Chars) return;
            if (Local)
            {
                // the test character is already the one in play: the login screen only has to step aside
                Close();
                LoginUi.Open = false;
                Hud.Log("No game server answered: this is the test character of your profile on this computer.");
                return;
            }
            Note = "";
            At = Step.Entering;
            net.Send("enter", "id", id);
        }

        /// <summary>Back to the character list; the single-player character returns.</summary>
        public static void LeaveWorld()
        {
            if (Active) net.Send("leave_world");
        }

        public static void Chat(string text)
        {
            text = text.Trim();
            if (Active && text != "") net.Send("chat", "text", text.Length > 200 ? text.Substring(0, 200) : text);
        }

        /// <summary>Log out and close the connection.</summary>
        public static void Close()
        {
            if (net != null)
            {
                net.Disconnect();
                net = null;
            }
            if (Active) Restore();
            secret = again = null;
            creating = false;
            refusal = "";
            Local = false;
            At = Step.Off;
            User = "";
            Roster = new List<object>();
        }

        // ------------------------------------------------------------ every frame

        public static void Poll()
        {
            if (net == null) return;
            inbox.Clear();
            net.Poll(inbox);
            if (At == Step.Connecting && net.Connected)
            {
                At = Step.Hello;
                net.Send("hello", "v", NetClient.Version);
            }
            foreach (var m in inbox)
            {
                try
                {
                    Handle(m);
                }
                catch (System.Exception e)
                {
                    Debug.LogException(e);
                }
                if (net == null) return;
            }
            if (net.State == EnetClient.Status.Closed)
            {
                string why = net.Why != "" ? net.Why : "The connection to the server was closed.";
                bool nobody = At == Step.Connecting;
                if (nobody) why = "No game server answered at " + Host + ":" + Port + ".";
                string keep = Note;
                Close();
                NoServer = nobody;
                Note = keep != "" ? keep : why;
                LoginUi.Open = true;
                return;
            }
            if (Active) Tick();
        }

        static void Tick()
        {
            var p = Player.Me;
            if (p == null) return;
            if (Time.unscaledTime - posAt >= 0.08f)
            {
                posAt = Time.unscaledTime;
                Vector3 u = p.transform.position, step = u - sentAt;
                step.y = 0f;
                double yaw = -p.transform.eulerAngles.y * Mathf.Deg2Rad;
                // The server allows a step by the time it measured since the packet before, and never less than
                // 1.5 m. At a few frames a second one frame's walk is longer than that, so the way walked is
                // reported in pieces the server takes whenever they arrive.
                int pieces = step.magnitude < 12f ? Mathf.CeilToInt(step.magnitude / 1.2f) : 1;
                for (int i = 1; i <= Mathf.Max(1, pieces); i++)
                {
                    Vector3 at = pieces > 1 ? Vector3.Lerp(sentAt, u, i / (float)pieces) : u;
                    net.Send(new Dictionary<string, object>
                    {
                        { "t", "pos" }, { "p", new V3(-at.x, at.y, at.z) }, { "r", yaw }, { "a", p.NetAnim },
                    }, false);
                }
                sentAt = u;
            }
            int want = p.Alive && p.Target != null && p.Target.Alive ? p.Target.NetId : -1;
            if (want != combat)
            {
                combat = want;
                if (want >= 0) net.Send("attack", "m", want);
                else net.Send("stop");
            }
        }

        // ------------------------------------------------------------ what the server says

        static void Handle(Dictionary<string, object> m)
        {
            string t = J.S(m, "t");
            switch (t)
            {
                case "hello_ok":
                    At = Step.Login;
                    return;
                case "error":
                    Note = J.S(m, "text");
                    return;
                case "salt":
                    if (secret == null) return;
                    string v = NetAuth.Verifier(pendingUser, secret, J.S(m, "salt"));
                    secret = null;
                    if (J.B(m, "new")) net.Send("auth_register", "user", pendingUser, "verifier", v);
                    else net.Send("auth_login", "proof", NetAuth.Proof(v, J.S(m, "nonce")));
                    return;
                case "auth_ok":
                    NewAccount = creating;
                    again = null;
                    creating = false;
                    refusal = "";
                    User = J.S(m, "user");
                    Roster = J.L(J.Get(m, "list"));
                    At = Step.Chars;
                    Note = "";
                    return;
                case "auth_fail":
                    string said = J.S(m, "text");
                    if (again != null && !creating && !said.StartsWith("Too many"))
                    {
                        // the login was refused: ask for the account to be made. A known ID answers that it is taken,
                        // and then the refusal of the login stands (a wrong password).
                        refusal = said;
                        secret = again;
                        again = null;
                        creating = true;
                        net.Send("auth_salt", "user", pendingUser, "new", true);
                        return;
                    }
                    Note = refusal != "" && said.Contains("taken") ? refusal : said;
                    again = null;
                    creating = false;
                    refusal = "";
                    At = Step.Login;
                    return;
                case "chars":
                    Roster = J.L(J.Get(m, "list"));
                    if (Active) Restore();
                    At = Step.Chars;
                    return;
                case "char_created":
                    Roster = J.L(J.Get(m, "list"));
                    Note = J.B(m, "ok") ? "" : J.S(m, "msg");
                    CreateResult = J.B(m, "ok") ? 1 : -1;
                    At = Step.Chars;
                    return;
                case "name_ok":
                    NameChecked = J.S(m, "name");
                    NameOk = J.B(m, "ok");
                    NameMsg = J.S(m, "msg");
                    NameAnswers++;
                    return;
                case "enter_fail":
                    Note = J.S(m, "text");
                    At = Step.Chars;
                    return;
                case "enter_ok":
                    EnterWorld(m);
                    return;
            }
            if (!Active) return;
            var p = Player.Me;
            switch (t)
            {
                case "pos":
                    PosPackets++;
                    foreach (object row in J.L(J.Get(m, "list")))
                    {
                        var r = J.L(row);
                        if (r.Count < 4 || !(r[1] is V3 at)) continue;
                        long id = Id(r[0]);
                        if (id != MyId && RemotePlayer.All.TryGetValue(id, out var rp)) rp.Moved(U(at), -(float)J.F(r[2]) * Mathf.Rad2Deg, J.S(r[3]));
                    }
                    break;
                case "mons":
                    MonsPackets++;
                    foreach (object row in J.L(J.Get(m, "list")))
                    {
                        var r = J.L(row);
                        if (r.Count < 6 || !(r[1] is V3 at)) continue;
                        if (Monster.ByNet.TryGetValue(J.I(r[0]), out var mon)) mon.NetState(U(at), -(float)J.F(r[2]) * Mathf.Rad2Deg, J.I(r[3]), J.I(r[4]), J.I(r[5]));
                    }
                    break;
                case "me":
                    p.NetVitals(J.I(m, "hp"), J.I(m, "mp"), J.B(m, "d"));
                    MaxHp = Mathf.Max(MaxHp, p.Hp);
                    MaxMp = Mathf.Max(MaxMp, p.Mp);
                    break;
                case "pos_fix":
                    Fixes++;
                    if (J.Get(m, "p") is V3 fix)
                    {
                        Vector3 back = G.OnGroundMin(U(fix)), off = back - p.transform.position;
                        off.y = 0f;
                        BiggestFix = Mathf.Max(BiggestFix, off.magnitude);
                        sentAt = back;
                        // a small pull back leaves the walk and the fight as they were; a far one (waking in the city) ends them
                        if (off.magnitude < 8f) p.PullBack(back);
                        else { p.Place(back, p.transform.rotation); combat = -1; }
                    }
                    break;
                case "csync":
                    Syncs++;
                    ApplyChar(J.Get(m, "c"), false);
                    break;
                case "join":
                    RemotePlayer.Add(J.Get(m, "player"));
                    Hud.Log(J.S(J.Get(m, "player"), "name") + " entered the world.");
                    break;
                case "leave":
                    RemotePlayer.Remove(Id(J.Get(m, "id")));
                    break;
                case "look":
                    if (RemotePlayer.All.TryGetValue(Id(J.Get(m, "id")), out var who)) who.Look(J.Get(m, "look"), J.I(m, "level", who.Level));
                    break;
                case "msg":
                case "info":
                    Hud.Log(J.S(m, "text"));
                    break;
                case "float":
                    Floats++;
                    if (J.Get(m, "p") is V3 fp) Hud.Float(U(fp), J.S(m, "text"), Colour(J.S(m, "col")));
                    break;
                case "chat":
                    Chats++;
                    LastChat = J.S(m, "text");
                    LastChatFrom = J.S(m, "from");
                    Heard.Add(LastChatFrom + "\t" + LastChat);
                    if (Heard.Count > 16) Heard.RemoveAt(0);
                    Hud.Log("[" + LastChatFrom + "] " + LastChat);
                    break;
                case "drop_add":
                    if (J.Get(m, "p") is V3 dp) AddDrop(Id(J.Get(m, "id")), J.S(m, "k"), J.I(m, "n", 1), dp);
                    break;
                case "drop_del":
                case "drop_take":
                    RemoveDrop(Id(J.Get(m, "id")));
                    break;
            }
        }

        /// <summary>A peer id as the server writes it (too long for a float).</summary>
        public static long Id(object o) => o is double d ? (long)d : 0;

        static Vector3 U(V3 godot) => new Vector3(-godot.X, godot.Y, godot.Z);

        static Color Colour(string html) => ColorUtility.TryParseHtmlString("#" + html, out Color c) ? c : Color.white;

        static void AddDrop(long id, string key, int n, V3 at)
        {
            if (drops.ContainsKey(id) || !Items.Has(key)) return;
            drops[id] = Drop.Spawn(key, n, G.OnGround(U(at)));
        }

        static void RemoveDrop(long id)
        {
            if (!drops.TryGetValue(id, out var d)) return;
            drops.Remove(id);
            if (d != null) Object.Destroy(d.gameObject);
        }

        // ------------------------------------------------------------ in and out of the server's world

        static void EnterWorld(Dictionary<string, object> m)
        {
            var p = Player.Me;
            if (p == null) return;
            // the single-player character is put away, as it is now
            Save.Write(p, true);
            snapshot = Save.ToJson(p);
            homePos = p.transform.position;
            homeRot = p.transform.rotation;
            saveWas = Save.Enabled;
            Save.Enabled = false;
            Hud.I.CloseWindows();
            foreach (var old in Drop.All.ToArray()) if (old != null) Object.Destroy(old.gameObject);
            System.Array.Clear(Items.Bag, 0, Items.Bag.Length);
            Quests.Reset();
            Pets.Reset();
            Pets.Tick(p);
            // a server's character has no skills, masteries or placed points in this client yet
            Skills.Fresh(1);
            CharStats.Str = CharStats.Int = 0;
            StatAllocationController.Clear();
            p.ClearBuffs();

            At = Step.World;
            MyId = Id(J.Get(m, "id"));
            combat = -1;
            lookSig = "";
            MonsPackets = PosPackets = Floats = Chats = Syncs = Fixes = 0;
            object c = J.Get(m, "char");
            ApplyChar(c, true);
            MaxHp = p.Stat("maxHP");
            MaxMp = p.Stat("maxMP");
            p.NetVitals(J.I(c, "hp", -1) > 0 ? J.I(c, "hp") : MaxHp, J.I(c, "mp", -1) > 0 ? J.I(c, "mp") : MaxMp, false);
            if (J.Get(m, "pos") is V3 at) p.Place(G.OnGroundMin(U(at)), G.Yaw(J.F(m, "yaw")));
            if (CameraRig.I != null) CameraRig.I.Snap();
            foreach (var mon in Monster.All) mon.NetBegin();
            foreach (object other in J.L(J.Get(m, "players"))) RemotePlayer.Add(other);
            foreach (object row in J.L(J.Get(m, "drops")))
            {
                var r = J.L(row);
                if (r.Count >= 4 && r[3] is V3 dp) AddDrop(Id(r[0]), J.S(r[1]), J.I(r[2]), dp);
            }
            LoginUi.Open = false;
            Hud.Log("You are in the server's world as " + p.Title + ". Enter: chat. F9: leave.");
        }

        /// <summary>The character as the server has it: name, level, gold, face and what is worn.</summary>
        static void ApplyChar(object c, bool first)
        {
            var p = Player.Me;
            if (p == null || c == null) return;
            p.Title = J.S(c, "name", p.Title);
            p.Level = Mathf.Clamp(J.I(c, "level", 1), 1, p.MaxLevel);
            p.Exp = Mathf.Max(0, J.I(c, "exp"));
            p.Gold = Mathf.Max(0, J.I(c, "gold"));
            object equip = J.Get(c, "equip"), plus = J.Get(c, "equip_plus");
            var sb = new System.Text.StringBuilder();
            sb.Append(J.S(c, "gender")).Append(J.I(c, "hair")).Append('.').Append(J.I(c, "hairColor")).Append('.').Append(J.I(c, "skin")).Append('.').Append(J.I(c, "outfit"))
                .Append('.').Append(J.I(c, "height", 2)).Append('.').Append(J.I(c, "weight", 2)).Append('.').Append(J.I(c, "preset", -1));
            foreach (var kv in J.D(equip)) sb.Append('|').Append(kv.Key).Append('=').Append(J.S(kv.Value)).Append('+').Append(J.I(plus, kv.Key));
            if (sb.ToString() == lookSig) return;
            lookSig = sb.ToString();
            Items.Arch = J.S(c, "archetype", "eastern");
            Looks.Gender = J.S(c, "gender") == "female" ? 1 : 0;
            Looks.Skin = Mathf.Clamp(J.I(c, "skin"), 0, Looks.Skins.Length - 1);
            Looks.Hair = Mathf.Clamp(J.I(c, "hair"), 0, Looks.Hairs.Length - 1);
            Looks.HairColour = Mathf.Clamp(J.I(c, "hairColor"), 0, Looks.HairColours.Length - 1);
            Looks.Outfit0 = Mathf.Clamp(J.I(c, "outfit"), 0, Looks.Outfits.Length - 1);
            Looks.Headwear = 0;
            Looks.Height = J.I(c, "height", 2);
            Looks.Weight = J.I(c, "weight", 2);
            Looks.Preset = Mathf.Clamp(J.I(c, "preset", -1), -1, Physique.Count(Looks.Gender) - 1);
            Looks.Beard = Looks.Tattoo = false;
            Looks.Dress = Looks.Hat = Looks.Extra = Looks.Trying = "";
            Looks.ClearTry();
            Items.Worn.Clear();
            Items.WornPlus.Clear();
            Items.WornOpts.Clear();
            foreach (var kv in J.D(equip))
            {
                string key = J.S(kv.Value);
                if (!Items.Has(key) || !Items.Slots.Contains(kv.Key)) continue;
                Items.SetWorn(kv.Key, new Stack(key, 1, J.I(plus, kv.Key)));
            }
            Items.Version++;
            Looks.Touch();
            p.EquipmentChanged();
        }

        /// <summary>Out of the server's world: its players, monsters and drops go, the single-player character and world return.</summary>
        static void Restore()
        {
            At = Step.Chars;
            RemotePlayer.Clear();
            foreach (var d in drops.Values) if (d != null) Object.Destroy(d.gameObject);
            drops.Clear();
            foreach (var mon in Monster.All) mon.NetEnd();
            var p = Player.Me;
            if (p == null) return;
            p.NetVitals(1, 0, false);
            p.Title = "Wanderer";
            Items.Arch = "eastern";
            Looks.Height = Looks.Weight = 2;
            Looks.Preset = -1;
            if (snapshot != null) Save.Apply(p, snapshot);
            snapshot = null;
            p.Hp = p.Stat("maxHP");
            p.Mp = p.Stat("maxMP");
            p.Place(homePos, homeRot);
            if (CameraRig.I != null) CameraRig.I.Snap();
            Items.Version++;
            Looks.Touch();
            p.EquipmentChanged();
            Save.Enabled = saveWas;
            LoginUi.Open = true;
        }
    }

    /// <summary>Keeps the connection going whatever else the game does.</summary>
    public class OnlineDriver : MonoBehaviour
    {
        void Update() => Online.Poll();

        void OnApplicationQuit() => Online.Close();
    }

    /// <summary>Another player of the server's world, shown where the server says they are.</summary>
    public class RemotePlayer : MonoBehaviour
    {
        public static readonly Dictionary<long, RemotePlayer> All = new Dictionary<long, RemotePlayer>();

        public long Id;
        public string Title = "";
        public int Level = 1;
        public float Speed;                 // metres a second, as shown
        public int Surfaces;
        public string Wearing = "";
        public int Held;                    // weapon and shield in the hands
        public Vector3 Size = Vector3.one;  // the body's scale (height and weight)
        Vector3 to;
        float yaw;
        string said = "Idle";
        AnimPlayer anim;
        GameObject body;
        string sig = "";
        float swing;

        public static RemotePlayer Add(object pub)
        {
            long id = Online.Id(J.Get(pub, "id"));
            if (id == Online.MyId || id == 0) return null;
            Remove(id);
            var go = new GameObject("Player " + J.S(pub, "name"));
            go.layer = G.ActorLayer;
            var r = go.AddComponent<RemotePlayer>();
            r.Id = id;
            r.Title = J.S(pub, "name");
            r.Level = J.I(pub, "level", 1);
            Vector3 at = J.Get(pub, "pos") is V3 v ? new Vector3(-v.X, v.Y, v.Z) : Vector3.zero;
            r.to = G.OnGroundMin(at);
            r.yaw = -J.F(pub, "yaw") * Mathf.Rad2Deg;
            go.transform.SetPositionAndRotation(r.to, Quaternion.Euler(0f, r.yaw, 0f));
            All[id] = r;
            r.Look(J.Get(pub, "look"), r.Level);
            return r;
        }

        public static void Remove(long id)
        {
            if (!All.TryGetValue(id, out var r)) return;
            All.Remove(id);
            if (r != null) Destroy(r.gameObject);
        }

        public static void Clear()
        {
            foreach (var r in All.Values) if (r != null) Destroy(r.gameObject);
            All.Clear();
        }

        /// <summary>Dressed as the server describes them: body, face, clothes, and the armour set of what they wear.</summary>
        public void Look(object look, int level)
        {
            Level = level;
            var f = Folk.FromLook(look);
            object equip = J.Get(look, "equip");
            int tall = J.I(look, "height", 2), heavy = J.I(look, "weight", 2);
            string now = f.Gender + "." + f.Preset + "." + f.Skin + "." + f.Hair + "." + f.HairColour + "." + f.Outfit + "." + f.Worn + "." + tall + "." + heavy
                + "." + J.S(look, "archetype") + "." + J.S(equip, "weapon") + "+" + J.I(J.Get(look, "equip_plus"), "weapon") + "." + J.S(equip, "shield");
            if (now == sig) return;
            sig = now;
            Wearing = f.Describe();
            if (body != null) Destroy(body);
            anim = null;
            if (G.Prefab("characters/body_" + Looks.Genders[f.Gender] + ".gltf") == null || Wardrobe.Data == null) return;
            body = Folk.Build(f, null, transform, out anim, out Surfaces);
            if (body != null)
            {
                body.transform.localScale = Looks.BodyScale(tall, heavy);
                Size = body.transform.localScale;
                Held = Folk.Arm(body, look);
            }
            foreach (var tr in GetComponentsInChildren<Transform>(true)) tr.gameObject.layer = G.ActorLayer;
            if (anim != null) anim.Play(AvatarView.Clip(anim, "Idle"));
        }

        public void Moved(Vector3 at, float yawDegrees, string animName)
        {
            to = G.OnGroundMin(at);
            yaw = yawDegrees;
            if (animName != said)
            {
                said = animName;
                if (anim != null && (animName.Contains("Attack") || animName.StartsWith("Sword")))
                {
                    anim.Play(AvatarView.Clip(anim, "Attack"), false, 0.1f, 1f, true);
                    swing = 0.7f;
                }
            }
        }

        void Update()
        {
            float dt = Time.deltaTime;
            Vector3 before = transform.position;
            if ((to - before).sqrMagnitude > 900f) transform.position = to;
            else transform.position = Vector3.Lerp(before, to, Mathf.Clamp01(dt * 8f));
            transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.Euler(0f, yaw, 0f), Mathf.Clamp01(dt * 10f));
            Vector3 d = transform.position - before;
            d.y = 0f;
            Speed = Mathf.Lerp(Speed, d.magnitude / Mathf.Max(dt, 0.001f), Mathf.Clamp01(dt * 6f));
            swing -= dt;
            if (anim != null && swing <= 0f) anim.Play(AvatarView.Clip(anim, Speed > 0.6f ? "Run" : "Idle"));
        }

        void OnDestroy()
        {
            if (All.TryGetValue(Id, out var r) && r == this) All.Remove(Id);
        }
    }
}
