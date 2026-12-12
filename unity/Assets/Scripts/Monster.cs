using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// A monster of the open world: it wanders round its home, notices the
    /// player (aggressive kinds), chases, strikes, gives up past its leash and
    /// comes back after the respawn delay. The numbers are the game's own
    /// (monsters.json and Rules); in this build the simulation is local.
    /// </summary>
    public class Monster : MonoBehaviour
    {
        public static readonly List<Monster> All = new List<Monster>();
        enum State { Idle, Chase, Return, Dead }

        static readonly Dictionary<string, Color> Palette = new Dictionary<string, Color>
        {
            {"boar", new Color(1f, 0.92f, 0.85f)}, {"fox", new Color(1.6f, 0.9f, 0.5f)}, {"jackal", new Color(1.3f, 1.05f, 0.7f)},
            {"shadow", new Color(0.4f, 0.38f, 0.45f)}, {"moon", new Color(1.45f, 1.5f, 1.65f)}, {"elite", new Color(0.85f, 0.78f, 0.78f)},
            {"leopard", new Color(1.12f, 1.1f, 1.08f)}, {"panther", new Color(0.24f, 0.24f, 0.27f)}, {"marsh", new Color(0.8f, 0.86f, 0.68f)},
            {"highland", new Color(1.15f, 1f, 0.85f)}, {"reed", new Color(1.15f, 1.08f, 0.72f)}, {"redstone", new Color(1.35f, 0.8f, 0.58f)},
            {"dire", new Color(0.72f, 0.68f, 0.66f)}, {"frost", new Color(1.5f, 1.58f, 1.75f)}, {"hyena", new Color(1.3f, 1.1f, 0.72f)},
            {"sand", new Color(1.55f, 1.25f, 0.82f)}, {"forest", new Color(0.85f, 1f, 0.62f)}, {"ash", new Color(0.55f, 0.52f, 0.56f)},
            {"cave", new Color(0.78f, 0.78f, 0.9f)}, {"mire", new Color(0.7f, 0.86f, 0.55f)}, {"ravine", new Color(1.35f, 0.72f, 0.5f)},
            {"scorpion", new Color(1.3f, 1.02f, 0.62f)}, {"magma", new Color(0.55f, 0.32f, 0.26f)}, {"crab", new Color(1.65f, 0.72f, 0.5f)},
            {"sandstone", new Color(1.2f, 0.98f, 0.68f)}, {"granite", new Color(0.95f, 0.96f, 1.02f)}, {"redrock", new Color(1.4f, 0.78f, 0.56f)},
            {"rubble", new Color(1.05f, 1f, 0.92f)}, {"bog", new Color(0.68f, 0.82f, 0.55f)}, {"moss", new Color(0.7f, 0.92f, 0.55f)},
            {"ice", new Color(0.85f, 1.15f, 1.55f)}, {"flame", new Color(0.5f, 0.38f, 0.36f)}, {"sun", new Color(1.5f, 1.32f, 0.85f)},
        };
        static readonly Dictionary<string, float[]> Size = new Dictionary<string, float[]>
        {
            {"boar", new[] {1f, 0.45f}}, {"wolf", new[] {1.1f, 0.45f}}, {"cat", new[] {1f, 0.45f}}, {"spider", new[] {1.2f, 0.8f}},
            {"scorpion", new[] {1.6f, 0.8f}}, {"golem", new[] {2.35f, 0.6f}}, {"humanoid", new[] {1.9f, 0.35f}},
        };
        static readonly Dictionary<string, float> HitTime = new Dictionary<string, float>
        {
            {"boar", 0.35f}, {"wolf", 0.35f}, {"cat", 0.35f}, {"spider", 0.38f}, {"scorpion", 0.45f}, {"golem", 0.55f}, {"humanoid", 0.35f},
        };
        static readonly Dictionary<string, Material> furCache = new Dictionary<string, Material>();

        const float Reaction = 0.3f;        // between noticing the player and charging
        const float CorpseTime = 3f;
        const float RespawnTime = 3f;
        const float DrawRange = 150f;
        const float ActiveRange = 90f;

        public string Key = "";
        public string Title = "";
        public int Level = 1;
        public int Hp, MaxHp;
        public float Height = 1f, Radius = 0.45f;
        public bool Alive => state != State.Dead;
        public bool Boss;
        public Vector3 Home => home;
        float respawnTime = RespawnTime;
        public float RespawnSeconds => respawnTime;
        /// <summary>One that does not stand again where it fell (the raiders of a caravan).</summary>
        public bool Temporary;

        /// <summary>It has seen the player already and comes at once.</summary>
        public void Provoke()
        {
            if (!Alive) return;
            state = State.Chase;
            lastPos = transform.position;
            stuck = 0f;
        }

        // what the player's skills leave on a monster
        public float StunFor, SlowFor, SlowMul = 1f, DefDownFor, DefDownPct, AtkDownFor, AtkDownPct;
        class Dot
        {
            public string Tag;
            public int Damage, Ticks;
            public float Every, Next;
            public Color Colour;
        }
        readonly List<Dot> dots = new List<Dot>();
        Vector3 pushVel;
        float pushLeft;

        /// <summary>The share of its defence a monster keeps (Sunder lowers it).</summary>
        public float DefMul => DefDownFor > 0f ? 1f - DefDownPct : 1f;
        public float Def => stats.Def * DefMul;
        public float Parry => stats.Parry;
        /// <summary>Against spells a monster's hide counts for four fifths.</summary>
        public float MDef => Def * 0.8f;
        /// <summary>The element in a monster's blows ("" for most): a third of their damage is of it.</summary>
        public string Element = "";
        public const float ElementShare = 0.35f;

        /// <summary>Which monsters strike with an element: venom, the cold of old bones, the fire in red stone, the wyrm's lightning.</summary>
        public static string ElementOf(string key)
        {
            string k = key.ToLowerInvariant();
            if (k.Contains("spider") || k.Contains("scorpion") || k.Contains("crawler")) return "poison";
            if (k.Contains("bone")) return "cold";
            if (k.Contains("redgolem")) return "fire";
            if (k.Contains("wyrm")) return "lightning";
            return "";
        }

        public void Stun(float seconds)
        {
            if (!Alive) return;
            if (Boss) seconds *= 0.5f;      // the great beasts shake it off sooner
            StunFor = Mathf.Max(StunFor, seconds);
            blowAt = -1f;
        }

        public void Slow(float mul, float seconds)
        {
            SlowMul = Mathf.Min(SlowFor > 0f ? SlowMul : 1f, mul);
            SlowFor = Mathf.Max(SlowFor, seconds);
        }

        public void Sunder(float pct, float seconds)
        {
            DefDownPct = Mathf.Max(DefDownFor > 0f ? DefDownPct : 0f, pct);
            DefDownFor = Mathf.Max(DefDownFor, seconds);
        }

        public void Weaken(float pct, float seconds)
        {
            AtkDownPct = Mathf.Max(AtkDownFor > 0f ? AtkDownPct : 0f, pct);
            AtkDownFor = Mathf.Max(AtkDownFor, seconds);
        }

        /// <summary>Damage over time; a second one of the same tag replaces the first.</summary>
        public void Burn(string tag, int damage, int ticks, float every, Color colour)
        {
            dots.RemoveAll(d => d.Tag == tag);
            dots.Add(new Dot { Tag = tag, Damage = Mathf.Max(1, damage), Ticks = ticks, Every = every, Next = every, Colour = colour });
        }

        public void Push(Vector3 dir, float metres)
        {
            if (Boss) return;
            dir.y = 0f;
            if (dir.sqrMagnitude < 0.0001f) return;
            pushLeft = 0.18f;
            pushVel = dir.normalized * (metres / pushLeft);
        }

        public bool Has(string tag) => dots.Exists(d => d.Tag == tag);

        /// <summary>What ails the monster, for the target frame.</summary>
        public string StatusText
        {
            get
            {
                var o = new List<string>();
                if (StunFor > 0f) o.Add("Stunned " + StunFor.ToString("0.0"));
                if (SlowFor > 0f) o.Add("Slowed");
                if (DefDownFor > 0f) o.Add("Sundered");
                if (AtkDownFor > 0f) o.Add("Weakened");
                foreach (var d in dots) o.Add(d.Tag);
                return string.Join("  ·  ", o.ToArray());
            }
        }

        void ClearStatus()
        {
            StunFor = SlowFor = DefDownFor = AtkDownFor = pushLeft = 0f;
            SlowMul = 1f;
            dots.Clear();
        }

        /// <summary>Runs the timers of what ails it; false when a burn or a bleed killed it.</summary>
        bool TickStatus(float dt)
        {
            if (SlowFor > 0f && (SlowFor -= dt) <= 0f) SlowMul = 1f;
            if (DefDownFor > 0f) DefDownFor -= dt;
            if (AtkDownFor > 0f) AtkDownFor -= dt;
            for (int i = dots.Count - 1; i >= 0; i--)
            {
                var d = dots[i];
                d.Next -= dt;
                if (d.Next > 0f) continue;
                d.Next += d.Every;
                d.Ticks--;
                int dmg = d.Damage;
                Color c = d.Colour;
                if (d.Ticks <= 0) dots.RemoveAt(i);
                if (Player.Me != null) Player.Me.Raw(this, dmg, c);
                if (!Alive) return false;
            }
            if (pushLeft > 0f)
            {
                pushLeft -= dt;
                Vector3 next = transform.position + pushVel * dt;
                if (G.Walkable(next.x, next.z)) transform.position = G.OnGround(next);
            }
            return true;
        }

        object def;
        Rules.Stats stats;
        string family = "humanoid";
        bool human;
        Vector3 home;
        State state = State.Idle;
        float timer, attackCd, notice, wanderWait, blowAt = -1f, stuck;
        Vector3 wanderTo, lastPos;
        bool hasWander;
        GameObject model;
        AnimPlayer anim;
        CapsuleCollider col;
        float speed, attackRange, attackEvery, aggroRange, leash;
        bool aggressive;

        public static Monster Create(object spawn, Transform parent)
        {
            string key = J.S(spawn, "k");
            object d = J.Get(G.Monsters, key);
            if (d == null) return null;
            var go = new GameObject(J.S(d, "name", key));
            go.layer = G.ActorLayer;
            go.transform.SetParent(parent, false);
            var m = go.AddComponent<Monster>();
            m.Key = key;
            m.Element = ElementOf(key);
            m.def = d;
            m.Level = Mathf.Max(1, J.I(spawn, "lv", 1));
            m.Title = go.name;
            m.Boss = J.B(d, "boss");
            m.family = J.S(d, "model", "humanoid");
            if (key == "leopard" || key == "islePanther") m.family = "cat";
            m.human = !Size.ContainsKey(m.family) || m.family == "humanoid";
            if (m.human) m.family = "humanoid";
            float k = J.F(d, "scale", 1f);
            m.Height = Size[m.family][0] * k;
            m.Radius = Size[m.family][1] * k;
            m.speed = J.F(d, "speed", 4.6f);
            m.attackRange = J.F(d, "attackRange", 2f);
            m.attackEvery = J.F(d, "attackCd", 1.8f);
            m.aggressive = J.B(d, "aggressive");
            m.aggroRange = J.F(d, "aggroRange", 0f);
            m.leash = J.F(d, "leash", 34f);
            m.respawnTime = J.F(d, "respawn", RespawnTime);       // a world boss names its own
            m.stats = Rules.MonsterStats(d, m.Level);
            m.MaxHp = m.Hp = m.stats.MaxHp;
            m.home = G.OnGround(G.P(J.Get(spawn, "p")));
            go.transform.position = m.home;
            go.transform.rotation = Quaternion.Euler(0f, Random.Range(0f, 360f), 0f);
            m.col = go.AddComponent<CapsuleCollider>();
            m.col.radius = Mathf.Max(0.5f, m.Radius);
            m.col.height = Mathf.Max(m.Height, m.col.radius * 2f);
            m.col.center = new Vector3(0f, m.col.height * 0.5f, 0f);
            m.col.isTrigger = true;
            m.wanderWait = Random.Range(1f, 6f);
            m.lastPos = m.home;
            All.Add(m);
            return m;
        }

        void BuildModel()
        {
            if (human)
            {
                int look = J.I(J.Get(G.World, "monster_looks"), Key, -1);
                if (look < 0) look = J.I(J.Get(G.World, "monster_looks"), "bandit", 0);
                model = AvatarView.Build(look, transform, out anim);
                if (model != null) model.transform.localScale = Vector3.one * J.F(def, "scale", 1f);
            }
            else
            {
                string path = "creatures/" + family + ".glb";
                var prefab = G.Prefab(path);
                if (prefab != null)
                {
                    model = Instantiate(prefab, transform, false);
                    float grow = family == "wolf" ? 1.15f : family == "spider" ? 1.45f : family == "scorpion" ? 1.7f : 1f;
                    model.transform.localScale = prefab.transform.localScale * (J.F(def, "scale", 1f) * grow);
                    anim = model.AddComponent<AnimPlayer>();
                    anim.Setup(G.Clips(path));
                    string pal = J.S(def, "pal");
                    if (Palette.TryGetValue(pal, out var tint))
                    {
                        foreach (var r in model.GetComponentsInChildren<Renderer>(true))
                        {
                            var mats = r.sharedMaterials;
                            for (int i = 0; i < mats.Length; i++)
                                if (mats[i] != null && mats[i].name.StartsWith("Fur"))
                                {
                                    mats[i] = Fur(mats[i], pal, tint);
                                    if (family == "golem" && Ember.TryGetValue(pal, out var ember)) Smoulder(mats[i], ember);
                                }
                            r.sharedMaterials = mats;
                        }
                    }
                }
            }
            if (model == null)
            {
                model = new GameObject("Missing");
                model.transform.SetParent(transform, false);
            }
            else if (!human && family == "golem" && Ember.TryGetValue(J.S(def, "pal"), out var glow) && col != null)
            {
                // embers, frost or sun motes rise off the stone
                var motes = Fx.Sparkles(transform, new Vector3(0f, col.height * 0.55f, 0f), new Vector3(col.radius * 2.6f, col.height * 0.8f, col.radius * 2.6f),
                    new Color(glow.r, glow.g, glow.b, 0.95f), 16f, 2.4f * Mathf.Max(1f, col.height / 2.4f));
                motes.transform.SetParent(model.transform, true);
            }
            foreach (var t in model.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = G.ActorLayer;
            Play("Idle");
        }

        /// The golems of ice, fire and the sun: the light that comes off the stone.
        static readonly Dictionary<string, Color> Ember = new Dictionary<string, Color>
        {
            {"ice", new Color(0.4f, 0.8f, 1f)}, {"flame", new Color(1f, 0.45f, 0.1f)}, {"sun", new Color(1f, 0.85f, 0.4f)},
        };

        static void Smoulder(Material m, Color c)
        {
            if (m.HasProperty("_RimColor")) m.SetColor("_RimColor", c);
            if (m.HasProperty("_Rim")) m.SetFloat("_Rim", 1.6f);
            if (m.HasProperty("_RimPower")) m.SetFloat("_RimPower", 1.8f);
            if (m.HasProperty("_Scatter")) m.SetColor("_Scatter", new Color(c.r * 0.5f, c.g * 0.5f, c.b * 0.5f, 1f));
        }

        static Material Fur(Material source, string pal, Color tint)
        {
            string key = source.GetInstanceID() + pal;
            if (furCache.TryGetValue(key, out var m)) return m;
            m = new Material(source);
            G.Tint(m, tint);
            furCache[key] = m;
            return m;
        }

        string Clip(string n)
        {
            if (anim == null) return "";
            if (human) return n == "Idle" ? anim.Pick("Sword_Idle", "Idle_Loop") : AvatarView.Clip(anim, n);
            if (n == "Attack")
            {
                string[] all = { "Attack", "Attack2", "Attack3" };
                string pick = all[Random.Range(0, all.Length)];
                return anim.Has(pick) ? pick : anim.Pick("Attack");
            }
            return anim.Pick(n, "Idle");
        }

        // ---------------------------------------------------------------- online: shown, not simulated

        /// <summary>The place in the world file's list: the server names its monsters by it.</summary>
        public int NetId = -1;
        public static readonly Dictionary<int, Monster> ByNet = new Dictionary<int, Monster>();
        public bool NetSeen { get; private set; }
        public int NetAttacks { get; private set; }
        Vector3 netPos;
        float netYaw, netSwing;

        /// <summary>Entering a server's world: every monster waits for the server's word.</summary>
        public void NetBegin()
        {
            NetSeen = false;
            ClearStatus();
            blowAt = -1f;
            if (state == State.Dead) Respawn();
            state = State.Idle;
            Hp = MaxHp;
            transform.position = home;
        }

        /// <summary>Leaving it: back home, alive, on its own again.</summary>
        public void NetEnd()
        {
            NetSeen = false;
            MaxHp = stats.MaxHp;
            Respawn();
        }

        /// <summary>Where the server has it, how it stands, its health, and how many blows it has struck.</summary>
        public void NetState(Vector3 pos, float yawDegrees, int st, int hp, int attacks)
        {
            netPos = G.OnGround(pos);
            netYaw = yawDegrees;
            bool dead = st == 5;
            if (!NetSeen)
            {
                NetSeen = true;
                transform.position = netPos;
                NetAttacks = attacks;
            }
            if (hp > MaxHp) MaxHp = hp;
            Hp = dead ? 0 : Mathf.Max(1, hp);
            bool shown = model != null && model.activeSelf;
            if (dead && state != State.Dead)
            {
                state = State.Dead;
                timer = CorpseTime;
                col.enabled = false;
                if (shown) Play("Death", false, 1f, true);
            }
            else if (!dead && state == State.Dead)
            {
                state = State.Idle;
                col.enabled = true;
                transform.position = netPos;
                NetAttacks = attacks;
                if (model != null)
                {
                    model.SetActive(true);
                    Play("Idle", true, 1f, true);
                }
            }
            else if ((transform.position - netPos).sqrMagnitude > 400f) transform.position = netPos;
            if (attacks != NetAttacks)
            {
                NetAttacks = attacks;
                if (!dead && shown)
                {
                    Play("Attack", false, 1f, true);
                    netSwing = 0.7f;
                }
            }
        }

        void Puppet(Player player, float dt)
        {
            if (state == State.Dead)
            {
                timer -= dt;
                if (model != null && model.activeSelf && timer <= 0f) model.SetActive(false);
                return;
            }
            Vector3 away = player.transform.position - transform.position;
            away.y = 0f;
            if (away.magnitude > DrawRange)
            {
                if (model != null && model.activeSelf) model.SetActive(false);
                return;
            }
            if (model == null)
            {
                try
                {
                    BuildModel();
                }
                catch (System.Exception e)
                {
                    Debug.LogException(e);
                }
                if (model == null)
                {
                    model = new GameObject("Missing");
                    model.transform.SetParent(transform, false);
                }
            }
            if (!model.activeSelf)
            {
                model.SetActive(true);
                Play("Idle", true, 1f, true);
            }
            if (!NetSeen) return;
            Vector3 before = transform.position;
            transform.position = Vector3.Lerp(before, netPos, Mathf.Clamp01(dt * 8f));
            transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.Euler(0f, netYaw, 0f), Mathf.Clamp01(dt * 10f));
            Vector3 d = transform.position - before;
            d.y = 0f;
            float v = d.magnitude / Mathf.Max(dt, 0.001f);
            netSwing -= dt;
            if (netSwing <= 0f) Play(v > 3f ? "Run" : v > 0.4f ? "Walk" : "Idle");
        }

        void Play(string n, bool loop = true, float speedScale = 1f, bool restart = false)
        {
            string c = Clip(n);
            if (c != "") anim.Play(c, loop, 0.15f, speedScale, restart);
        }

        void Update()
        {
            var player = Player.Me;
            if (player == null) return;
            float dt = Time.deltaTime;
            if (Online.Active)
            {
                Puppet(player, dt);
                return;
            }
            Vector3 pos = transform.position;
            Vector3 toPlayer = player.transform.position - pos;
            toPlayer.y = 0f;
            float dist = toPlayer.magnitude;

            if (state == State.Dead)
            {
                timer -= dt;
                if (model != null && model.activeSelf && timer < respawnTime) model.SetActive(false);
                if (timer <= 0f)
                {
                    // one that came for a caravan does not come back
                    if (Temporary) Destroy(gameObject);
                    else Respawn();
                }
                return;
            }
            // far away: neither drawn nor thinking
            if (dist > DrawRange)
            {
                if (model != null && model.activeSelf) model.SetActive(false);
                return;
            }
            if (model == null)
            {
                try
                {
                    BuildModel();
                }
                catch (System.Exception e)
                {
                    Debug.LogException(e);
                }
                if (model == null)
                {
                    model = new GameObject("Missing");
                    model.transform.SetParent(transform, false);
                }
            }
            if (!model.activeSelf)
            {
                model.SetActive(true);
                Play("Idle", true, 1f, true);
            }
            if (dist > ActiveRange && state == State.Idle) return;

            if (!TickStatus(dt)) return;
            if (StunFor > 0f)
            {
                StunFor -= dt;
                if (anim != null && (anim.Finished || anim.Current == Clip("Run") || anim.Current == Clip("Walk"))) Play("Idle");
                return;
            }
            attackCd -= dt;
            if (blowAt >= 0f)
            {
                blowAt -= dt;
                if (blowAt < 0f) Strike(player, dist);
            }

            switch (state)
            {
                case State.Idle:
                    if (aggressive && player.Alive && !player.Travelling && dist < aggroRange)
                    {
                        notice += dt;
                        Face(toPlayer, dt);
                        if (notice >= Reaction) state = State.Chase;
                    }
                    else
                    {
                        notice = 0f;
                        Wander(dt);
                    }
                    break;
                case State.Chase:
                    if (!player.Alive || player.Travelling || (pos - home).magnitude > leash)
                    {
                        state = State.Return;
                        blowAt = -1f;
                        break;
                    }
                    float reach = attackRange + Radius * 0.5f;
                    if (dist > reach)
                    {
                        if (blowAt < 0f) Step(toPlayer / Mathf.Max(dist, 0.01f), speed * SlowMul, dt, "Run");
                    }
                    else
                    {
                        Face(toPlayer, dt);
                        if (attackCd <= 0f && blowAt < 0f)
                        {
                            attackCd = attackEvery;
                            blowAt = HitTime[family];
                            Play("Attack", false, 1f, true);
                        }
                        else if (blowAt < 0f && anim != null && anim.Finished)
                        {
                            Play("Idle");
                        }
                    }
                    // stuck against something for two seconds: give up and go home
                    if ((pos - lastPos).sqrMagnitude > 0.25f || dist <= reach)
                    {
                        lastPos = pos;
                        stuck = 0f;
                    }
                    else if ((stuck += dt) > 2f)
                    {
                        stuck = 0f;
                        state = State.Return;
                    }
                    break;
                case State.Return:
                    Vector3 back = home - pos;
                    back.y = 0f;
                    if (back.magnitude < 0.6f)
                    {
                        state = State.Idle;
                        ClearStatus();
                        Hp = MaxHp;
                        notice = 0f;
                        Play("Idle");
                    }
                    else
                    {
                        Step(back.normalized, speed * 1.3f, dt, "Run", true);
                    }
                    break;
            }
        }

        void Wander(float dt)
        {
            if (!hasWander)
            {
                wanderWait -= dt;
                if (wanderWait > 0f)
                {
                    Play("Idle");
                    return;
                }
                Vector2 r = Random.insideUnitCircle * 7f;
                wanderTo = home + new Vector3(r.x, 0f, r.y);
                hasWander = G.Walkable(wanderTo.x, wanderTo.z);
                if (!hasWander) wanderWait = 1f;
                return;
            }
            Vector3 d = wanderTo - transform.position;
            d.y = 0f;
            if (d.magnitude < 0.4f)
            {
                hasWander = false;
                wanderWait = Random.Range(2.5f, 8f);
                Play("Idle");
                return;
            }
            if (!Step(d.normalized, Mathf.Min(1.6f, speed * 0.4f), dt, "Walk")) hasWander = false;
        }

        bool Step(Vector3 dir, float v, float dt, string clip, bool anywhere = false)
        {
            Vector3 next = transform.position + dir * v * dt;
            if (!anywhere && !G.Walkable(next.x, next.z))
            {
                Play("Idle");
                return false;
            }
            transform.position = G.OnGround(next);
            Face(dir, dt);
            Play(clip);
            return true;
        }

        void Face(Vector3 dir, float dt)
        {
            dir.y = 0f;
            if (dir.sqrMagnitude < 0.0001f) return;
            transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(dir), Mathf.Clamp01(dt * 10f));
        }

        void Strike(Player player, float dist)
        {
            if (!player.Alive || player.Travelling || dist > attackRange + Radius + 1.5f) return;
            var blow = Rules.RollDamage(stats.Atk * (AtkDownFor > 0f ? 1f - AtkDownPct : 1f), stats.Hit, player.Stat("parry"), Level - player.Level);
            if (!blow.Hit)
            {
                Hud.Float(player.transform.position + Vector3.up * 2f, "Miss", new Color(0.8f, 0.8f, 0.8f));
                return;
            }
            player.TakeHit(DamageTo(player, blow.Raw), blow.Crit, this);
        }

        /// <summary>
        /// What a blow of `raw` does to the player: physical defence against the
        /// blow itself; of an elemental monster's blow a third is its element,
        /// met by magical defence and lessened by that resistance.
        /// </summary>
        public int DamageTo(Player player, float raw)
        {
            int diff = Level - player.Level;
            if (Element == "") return Rules.Mitigate(raw, player.Stat("def"), diff);
            float res = Mathf.Clamp(CharStats.Of(player).Resist(Element), 0f, CharStats.ResCap) / 100f;
            int phys = Rules.Mitigate(raw * (1f - ElementShare), player.Stat("def"), diff);
            int elem = Mathf.RoundToInt(Rules.Mitigate(raw * ElementShare, player.Stat("mdef"), diff) * (1f - res));
            return Mathf.Max(1, phys + elem);
        }

        /// <summary>The player's blow lands. Returns true when it kills.</summary>
        public bool TakeHit(int damage, bool crit, Color? colour = null)
        {
            if (!Alive) return false;
            Hp = Mathf.Max(0, Hp - damage);
            Hud.Float(transform.position + Vector3.up * (Height + 0.3f + Random.value * 0.4f) + Random.insideUnitSphere * 0.25f, damage.ToString(),
                colour ?? (crit ? new Color(1f, 0.75f, 0.2f) : Color.white), crit);
            if (Hp <= 0)
            {
                ClearStatus();
                state = State.Dead;
                timer = CorpseTime + respawnTime;
                blowAt = -1f;
                col.enabled = false;
                Play("Death", false, 1f, true);
                return true;
            }
            if (state != State.Chase)
            {
                state = State.Chase;
                lastPos = transform.position;
                stuck = 0f;
            }
            if (blowAt < 0f && (attackCd > 0.5f || StunFor > 0f)) Play("Hit", false, 1f, true);
            return false;
        }

        void Respawn()
        {
            state = State.Idle;
            ClearStatus();
            Hp = MaxHp;
            notice = 0f;
            hasWander = false;
            wanderWait = Random.Range(1f, 4f);
            transform.position = home;
            col.enabled = true;
            if (model != null)
            {
                model.SetActive(true);
                Play("Idle", true, 1f, true);
            }
        }

        public float Exp => J.F(def, "exp", 10f);

        public int RollGold()
        {
            var g = J.L(J.Get(def, "gold"));
            return g.Count >= 2 ? Random.Range(J.I(g[0]), J.I(g[1]) + 1) : 0;
        }

        void OnDestroy()
        {
            All.Remove(this);
            if (NetId >= 0 && ByNet.TryGetValue(NetId, out var m) && m == this) ByNet.Remove(NetId);
        }
    }
}
