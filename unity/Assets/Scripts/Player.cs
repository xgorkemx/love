using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The player's character: click to walk (or hold the button), click a
    /// monster to fight it, click a person to walk up and talk. Levels, life
    /// and damage use the game's own tables (world.json "player").
    /// </summary>
    public class Player : MonoBehaviour
    {
        public static Player Me;
        const float WalkSpeed = 6.6f;
        const float AttackEvery = 1.25f;
        const float AttackRange = 2.4f;
        const float HitTime = 0.35f;
        const float TalkRange = 3.2f;

        public string Title = "Wanderer";
        public int Level = 1, Exp, Gold = 6000;
        public int Hp, Mp;
        public bool Alive = true;
        public bool Travelling;             // locked while the teleport runs
        public Monster Target;
        public Person Talking;
        public float PotionWait;            // seconds until the next potion can be drunk

        List<object> table;
        CharacterController body;
        AnimPlayer anim;
        public string AnimInfo => anim != null ? anim.Info : "no animation player";
        Vector3 goal;
        bool hasGoal;
        Person walkTo;
        float attackCd, blowAt = -1f, regen, deadFor, lastHit = -99f, manaDrip;
        Monster blowOn;
        Vector3 start;
        float startYaw;
        GameObject marker;
        Material markerMat;
        float markerLife;

        public static Player Create(Transform parent)
        {
            object d = J.Get(G.World, "player");
            var go = new GameObject("Player");
            go.transform.SetParent(parent, false);
            var p = go.AddComponent<Player>();
            p.table = J.L(J.Get(d, "stats"));
            p.start = G.OnGroundMin(G.P(J.Get(d, "start")));
            p.startYaw = J.F(d, "yaw");
            go.transform.position = p.start;
            go.transform.rotation = G.Yaw(p.startYaw);
            p.body = go.AddComponent<CharacterController>();
            p.body.height = 1.8f;
            p.body.radius = 0.35f;
            p.body.center = new Vector3(0f, 0.95f, 0f);
            p.body.stepOffset = 0.4f;
            p.body.slopeLimit = 80f;
            Looks.Reset();
            Quests.Reset();
            Pets.Reset();
            // dressed in what is worn; the baked look only where the world file has no wardrobe
            if (Wardrobe.Build(go.transform, out p.anim) == null) AvatarView.Build(J.I(d, "look", 0), go.transform, out p.anim);
            p.Hp = p.Stat("maxHP");
            p.Mp = p.Stat("maxMP");
            p.markerMat = Shapes.Glow(new Color(1f, 0.85f, 0.35f, 0.9f), true, true);
            p.markerMat.SetColor("_Color2", new Color(1f, 0.8f, 0.3f));
            p.marker = Shapes.Object("MoveMarker", Shapes.Quad(1.6f), p.markerMat, parent, Vector3.zero);
            p.marker.SetActive(false);
            Me = p;
            p.Play("Idle");
            return p;
        }

        /// <summary>A number of the character at its level, with what it wears added (CharacterStats.compute).</summary>
        public int Stat(string name)
        {
            if (table == null || table.Count == 0) return 1;
            int v = J.I(table[Mathf.Clamp(Level - 1, 0, table.Count - 1)], name, 1);
            // equipment adds; the skill paths and what is cast on the character then scale the sum
            switch (name)
            {
                case "maxHP": return Mathf.Max(Online.Active ? Online.MaxHp : 0, Mathf.RoundToInt((v + Items.Bonus("hp")) * (1f + 0.01f * Skills.PathPoints("guard"))));
                case "maxMP": return Mathf.Max(Online.Active ? Online.MaxMp : 0, Mathf.RoundToInt((v + Items.Bonus("mp")) * (1f + 0.015f * Skills.PathPoints("storm"))));
                case "atk": return Mathf.RoundToInt((v + Items.Bonus("atk")) * (1f + 0.01f * Skills.PathPoints("blade") + BuffSum(b => b.Atk)));
                case "def": return Mathf.RoundToInt((v + Items.Bonus("def")) * (1f + BuffSum(b => b.Def)));
            }
            if (name == "hit" || name == "parry") return v + Mathf.RoundToInt(Items.Bonus(name));
            return v;
        }

        public float StatF(string name)
        {
            float v = J.F(table[Mathf.Clamp(Level - 1, 0, table.Count - 1)], name);
            return name == "crit" ? Mathf.Min(0.5f, v + Items.Bonus("crit") + BuffSum(b => b.Crit)) : v;
        }

        // ---------------------------------------------------------------- skills

        /// <summary>Something cast on the character that lasts a while.</summary>
        public class Buff
        {
            public string Id = "", Name = "";
            public float Left, Span, Atk, Def, Crit, Reflect, Regen, TickEvery;
            public int Absorb;
            public System.Action OnTick;
            public GameObject Fx;
            internal float tick, heal;
        }

        public bool HoldBlows;                      // no plain blows (the test walk measures skills alone)
        public long Dealt;                          // all the damage done so far (for the test walk)
        public readonly List<Buff> Buffs = new List<Buff>();
        public bool Busy { get; private set; }      // in the middle of a skill
        SkillDef pending;                           // waiting to come into range
        string lastNote = "";
        float lastNoteAt = -9f;

        public Vector3 Chest => transform.position + Vector3.up * 1.15f;
        public Vector3 Hand => transform.position + Vector3.up * 1.3f + transform.forward * 0.7f;

        float BuffSum(System.Func<Buff, float> f)
        {
            float n = 0f;
            for (int i = 0; i < Buffs.Count; i++) n += f(Buffs[i]);
            return n;
        }

        public void AddBuff(Buff b)
        {
            for (int i = Buffs.Count - 1; i >= 0; i--)
            {
                if (Buffs[i].Id != b.Id) continue;
                if (Buffs[i].Fx != null) Destroy(Buffs[i].Fx);
                Buffs.RemoveAt(i);
            }
            b.Span = b.Left;
            b.tick = b.TickEvery;
            Buffs.Add(b);
        }

        public void ClearBuffs()
        {
            foreach (var b in Buffs)
                if (b.Fx != null) Destroy(b.Fx);
            Buffs.Clear();
        }

        void TickBuffs(float dt)
        {
            for (int i = Buffs.Count - 1; i >= 0; i--)
            {
                var b = Buffs[i];
                b.Left -= dt;
                if (b.Regen > 0f)
                {
                    b.heal += Stat("maxHP") * b.Regen * dt;
                    if (b.heal >= 1f)
                    {
                        Hp = Mathf.Min(Stat("maxHP"), Hp + (int)b.heal);
                        b.heal -= (int)b.heal;
                    }
                }
                if (b.OnTick != null && b.TickEvery > 0f && (b.tick -= dt) <= 0f)
                {
                    b.tick += b.TickEvery;
                    b.OnTick();
                }
                if (b.Left > 0f) continue;
                if (b.Fx != null) Destroy(b.Fx);
                Buffs.Remove(b);
            }
        }

        public void Heal(int amount)
        {
            if (!Alive || amount <= 0) return;
            Hp = Mathf.Min(Stat("maxHP"), Hp + amount);
            Hud.Float(transform.position + Vector3.up * 2.2f, "+" + amount, new Color(0.5f, 1f, 0.55f));
        }

        void Say(string note)
        {
            if (note == lastNote && Time.time - lastNoteAt < 1.5f) return;
            lastNote = note;
            lastNoteAt = Time.time;
            Hud.Log(note);
        }

        /// <summary>Use a skill (a key of the bar, or a click on it). False when it could not even be started.</summary>
        public bool TryCast(string id)
        {
            var d = Skills.Get(id);
            int rank = Skills.RankOf(id);
            if (d == null || rank <= 0 || !Alive || Travelling || Online.Active) return false;
            if (Busy || Time.time < Skills.GlobalReady) return false;
            if (Skills.WaitLeft(id) > 0f)
            {
                Say(d.Name + " is not ready yet.");
                return false;
            }
            if (Mp < Skills.Cost(d, rank, Level))
            {
                Say("Not enough mana.");
                return false;
            }
            if (d.NeedsTarget)
            {
                if (Target == null || !Target.Alive) Target = Nearest(d.Range + 10f);
                if (Target == null)
                {
                    Say("No enemy to use " + d.Name + " on.");
                    return false;
                }
                Vector3 to = Target.transform.position - transform.position;
                to.y = 0f;
                if (to.magnitude > d.Range + Target.Radius)
                {
                    pending = d;        // walk into range first
                    hasGoal = false;
                    walkTo = null;
                    return true;
                }
            }
            DismountToFight();
            StartCoroutine(Cast(d, rank));
            return true;
        }

        IEnumerator Cast(SkillDef d, int rank)
        {
            Busy = true;
            pending = null;
            hasGoal = false;
            blowAt = -1f;
            Mp -= Skills.Cost(d, rank, Level);
            Skills.StartWait(d);
            Skills.GlobalReady = Time.time + Skills.GlobalWait;
            lastHit = Time.time;
            if (d.NeedsTarget && Target != null) FaceTo(Target.transform.position);
            yield return d.Run(this, Target, rank);
            Busy = false;
            attackCd = Mathf.Max(attackCd, 0.35f);
        }

        /// <summary>Play one of the body's clips once, for a skill.</summary>
        public void Act(string clip, float speed = 1f)
        {
            if (anim == null) return;
            string c = anim.Pick(clip, "Sword_Attack", "Sword_Regular_A", "Punch_Cross");
            if (c != "") anim.Play(c, false, 0.08f, speed, true);
        }

        public void FaceTo(Vector3 point) => Face(point - transform.position, 1f);

        /// <summary>Rush in a straight line to a point (stopped by walls and the edge of the world).</summary>
        public IEnumerator Dash(Vector3 to, float seconds)
        {
            Vector3 from = transform.position;
            Vector3 flat = to - from;
            flat.y = 0f;
            Face(flat, 1f);
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                Vector3 want = from + flat * Mathf.Clamp01((t + Time.deltaTime) / seconds);
                if (!G.Walkable(want.x, want.z)) break;
                Vector3 step = want - transform.position;
                step.y = G.HeightAt(want.x, want.z) - transform.position.y;
                body.Move(step);
                yield return null;
            }
            Settle();
        }

        /// <summary>Turn on the spot by an angle over a time (the spin of Whirling Petals).</summary>
        public IEnumerator Turn(float degrees, float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                transform.Rotate(0f, degrees * Time.deltaTime / seconds, 0f);
                yield return null;
            }
        }

        /// <summary>A blow of `mult` times the attack, rolled by the game's rules. True when it lands.</summary>
        public bool Blow(Monster m, float mult, bool sureCrit = false)
        {
            if (m == null || !m.Alive || !Alive) return false;
            lastHit = Time.time;
            int diff = Level - m.Level;
            var blow = Rules.RollDamage(Stat("atk"), Stat("hit"), m.Parry, diff, mult, sureCrit ? 2f : StatF("crit"));
            if (!blow.Hit && !sureCrit)
            {
                Hud.Float(m.transform.position + Vector3.up * (m.Height + 0.3f), "Miss", new Color(0.8f, 0.8f, 0.8f));
                return false;
            }
            if (!blow.Hit) blow = new Rules.Blow { Hit = true, Crit = true, Raw = Stat("atk") * mult * 1.75f };
            Sfx.At("hit", m.transform.position + Vector3.up, blow.Crit ? 1f : 0.8f);
            int dealt = Rules.Mitigate(blow.Raw, m.Def, diff);
            Dealt += dealt;
            if (m.TakeHit(dealt, blow.Crit))
            {
                Killed(m);
                return true;
            }
            // an attribute stone in the weapon: each blow adds a share of the attack as its element
            foreach (string el in Alchemy.Elements)
            {
                float pct = Items.Bonus("el_" + el);
                if (pct <= 0f || !m.Alive) continue;
                int extra = Mathf.Max(1, Mathf.RoundToInt(Stat("atk") * pct / 100f * mult * Random.Range(0.9f, 1.1f)));
                Raw(m, extra, Alchemy.ElementColour(el));
            }
            return true;
        }

        /// <summary>Damage that is not rolled: a bleed, a burn, a blow thrown back.</summary>
        public void Raw(Monster m, int damage, Color colour)
        {
            if (m == null || !m.Alive) return;
            Dealt += damage;
            if (m.TakeHit(damage, false, colour)) Killed(m);
        }

        /// <summary>The bite of the character's pet: its damage is the character's, and so is the kill.</summary>
        public void PetHit(Monster m, int damage, bool crit)
        {
            if (m == null || !m.Alive) return;
            Dealt += damage;
            if (m.TakeHit(damage, crit, Pets.Green)) Killed(m);
        }

        /// <summary>In a fight with this monster: it is the target, and blows were traded a moment ago.</summary>
        public bool Fighting(Monster m) => m != null && m == Target && m.Alive && Alive && Time.time - lastHit < 8f;

        public bool Mounted => Pets.OutOf("mount") != "";

        /// <summary>Attacking or casting takes the character off its mount.</summary>
        void DismountToFight()
        {
            if (!Pets.Dismount()) return;
            Pets.Tick(this);
            Hud.Log("You dismount to fight.");
        }

        void Killed(Monster m)
        {
            int gold = m.RollGold();
            Gold += gold;
            if (gold > 0) Sfx.Play("coin", 0.6f);
            int exp = Rules.ExpForKill(m.Exp, Level, m.Level);
            GainExp(exp);
            Pets.OnOwnerExp(this, exp);
            Hud.Log(m.Title + " defeated." + (gold > 0 ? "  +" + gold + " gold" : ""));
            foreach (var q in Quests.OnKill(m.Key))
                Hud.Log("Quest updated: " + q.Title + (Quests.IsComplete(q) ? "  (return to " + Quests.NpcName(q.TurnIn) + ")" : ""));
            DropLoot(m);
            if (Target == m) Target = null;
        }

        /// <summary>After a change of equipment: life and mana cannot stay above their new tops.</summary>
        public void EquipmentChanged()
        {
            Hp = Mathf.Min(Hp, Stat("maxHP"));
            Mp = Mathf.Min(Mp, Stat("maxMP"));
        }

        /// <summary>Use or wear what lies in a bag slot (a right click or a double click in the bag).</summary>
        public void UseBagSlot(int i)
        {
            if (i < 0 || i >= Items.Bag.Length || Items.Bag[i] == null || !Alive) return;
            string k = Items.Bag[i].Key;
            object it = Items.Item(k);
            switch (J.S(it, "kind"))
            {
                case "consumable":
                    if (PotionWait > 0f) return;
                    object heal = J.Get(it, "heal");
                    Hp = Mathf.Min(Stat("maxHP"), Hp + (int)(Stat("maxHP") * J.F(heal, "hp")));
                    Mp = Mathf.Min(Stat("maxMP"), Mp + (int)(Stat("maxMP") * J.F(heal, "mp")));
                    Items.RemoveOne(i);
                    PotionWait = J.F(it, "cooldown", 1.5f);
                    Hud.Log("Used " + Items.Name(k) + ".");
                    Hud.Float(transform.position + Vector3.up * 2.2f, J.Has(heal, "hp") ? "+" + (int)(Stat("maxHP") * J.F(heal, "hp")) : "+" + (int)(Stat("maxMP") * J.F(heal, "mp")),
                        J.Has(heal, "hp") ? new Color(0.5f, 1f, 0.55f) : new Color(0.55f, 0.75f, 1f));
                    Sfx.Play("cast_3", 0.5f);
                    break;
                case "equip":
                    string why = Items.EquipFrom(i, Level);
                    Hud.Log(why != "" ? why : "Equipped " + Items.Title(k, Items.PlusOf(J.S(it, "slot"))) + ".");
                    Sfx.Play("ui_click", 0.6f);
                    EquipmentChanged();
                    break;
                default:
                    Hud.Log(Items.Name(k) + " cannot be used.");
                    break;
            }
        }

        /// <summary>Drink the first potion of a kind in the bag (keys 1 and 2).</summary>
        public void UsePotion(string key)
        {
            int i = Items.FirstOf(key);
            if (i >= 0) UseBagSlot(i);
            else Hud.Log("No " + Items.Name(key) + " left.");
        }
        public int MaxLevel => table.Count;

        // ---------------------------------------------------------------- on a game server

        /// <summary>What the others are told this character is doing.</summary>
        public string NetAnim => !Alive ? "Death01" : blowAt >= 0f ? "Sword_Attack" : lastPlayed == "Run" ? "Jog_Fwd" : "Idle";

        /// <summary>Health, mana and death as the server has them.</summary>
        public void NetVitals(int hp, int mp, bool dead)
        {
            Hp = Mathf.Max(0, hp);
            Mp = Mathf.Max(0, mp);
            if (dead && Alive)
            {
                Alive = false;
                deadFor = 0f;
                Target = null;
                hasGoal = false;
                blowAt = -1f;
                Play("Death", false, true);
                Hud.Log("You have fallen. The server will return you to the city.");
            }
            else if (!dead && !Alive)
            {
                Alive = true;
                Play("Idle", true, true);
            }
        }

        static float onlineNoteAt = -9f;

        /// <summary>True (with a line in the log) when a single-player thing is asked for on a server.</summary>
        public static bool OnlineOnly(string what)
        {
            if (!Online.Active) return false;
            if (Time.unscaledTime - onlineNoteAt > 2.5f)
            {
                onlineNoteAt = Time.unscaledTime;
                Hud.Log(what + " not connected to the server in this build; leave the server (F10) to use them.");
            }
            return true;
        }

        void OnApplicationQuit()
        {
            if (!Online.Active) Save.Write(this, true);
        }

        string lastPlayed = "Idle";
        bool lastLoop = true;

        string posed = "";

        /// <summary>Hold a clip by its own name ("Crouch_Idle_Loop") whatever the player does; "" lets go. For the test walk's pictures.</summary>
        public void Pose(string clip)
        {
            posed = clip;
            if (anim == null) return;
            if (clip != "" && anim.Has(clip)) anim.Play(clip, true, 0.1f, 1f, true);
            else
            {
                posed = "";
                Play(lastLoop ? lastPlayed : "Idle", true, true);
            }
        }

        void Play(string n, bool loop = true, bool restart = false)
        {
            lastPlayed = n;
            lastLoop = loop;
            if (anim == null || posed != "") return;
            string c = n == "Idle" && Target != null && Target.Alive ? anim.Pick("Sword_Idle", "Idle_Loop") : AvatarView.Clip(anim, n);
            if (c != "") anim.Play(c, loop, 0.15f, 1f, restart);
        }

        void Update()
        {
            float dt = Time.deltaTime;
            if (Wardrobe.Me != null && Wardrobe.Me.Stale)
            {
                // the other body: a new model, dressed the same
                Destroy(Wardrobe.Me.gameObject);
                Wardrobe.Build(transform, out anim);
                Play(lastLoop ? lastPlayed : "Idle", true, true);
            }
            if (markerLife > 0f)
            {
                markerLife -= dt;
                markerMat.SetFloat("_Power", Mathf.Clamp01(markerLife * 2f));
                markerMat.SetFloat("_Spin", Time.time * 2f);
                if (markerLife <= 0f) marker.SetActive(false);
            }
            if (!Alive)
            {
                deadFor += dt;
                if (deadFor > 4f && !Online.Active) Revive();
                return;
            }
            Pets.Tick(this);
            if (Travelling) return;
            Save.Write(this);

            attackCd -= dt;
            PotionWait = Mathf.Max(0f, PotionWait - dt);
            if (!Online.Active) Regen(dt);
            TickBuffs(dt);
            ReadInput();
            if (Target != null && !Target.Alive) Target = null;
            if (Busy)
            {
                Settle();
                return;
            }
            if (pending != null)
            {
                // the skill asked for waits until its enemy is near enough
                if (Target == null || hasGoal) pending = null;
                else
                {
                    Vector3 to = Target.transform.position - transform.position;
                    to.y = 0f;
                    if (to.magnitude <= pending.Range + Target.Radius && Time.time >= Skills.GlobalReady)
                    {
                        var d = pending;
                        pending = null;
                        if (TryCast(d.Id) && Busy)
                        {
                            Settle();
                            return;
                        }
                    }
                }
            }
            if (blowAt >= 0f)
            {
                blowAt -= dt;
                if (blowAt < 0f) Land();
            }

            Vector3 pos = transform.position;
            Vector3 move = Vector3.zero;
            if (hasGoal)
            {
                Vector3 d = goal - pos;
                d.y = 0f;
                float stop = walkTo != null ? TalkRange - 0.6f : 0.15f;
                if (d.magnitude <= stop)
                {
                    hasGoal = false;
                    if (walkTo != null)
                    {
                        Face(walkTo.transform.position - pos, 1f);
                        Talk(walkTo);
                        walkTo = null;
                    }
                }
                else
                {
                    move = d.normalized;
                }
            }
            else if (Target != null)
            {
                Vector3 d = Target.transform.position - pos;
                d.y = 0f;
                float reach = (pending != null ? pending.Range : AttackRange) + Target.Radius;
                if (d.magnitude > reach)
                {
                    if (blowAt < 0f) move = d.normalized;
                }
                else if (pending == null && !HoldBlows)
                {
                    Face(d, dt * 12f);
                    if (attackCd <= 0f && blowAt < 0f)
                    {
                        DismountToFight();
                        attackCd = AttackEvery;
                        blowAt = HitTime;
                        blowOn = Target;
                        Play("Attack", false, true);
                        Sfx.At("swing", transform.position + Vector3.up, 0.7f);
                    }
                }
            }

            if (move != Vector3.zero && blowAt < 0f)
            {
                Walk(move, dt);
                Play("Run");
            }
            else if (blowAt < 0f && (anim == null || anim.Finished || anim.Current == AvatarView.Clip(anim, "Run")))
            {
                Play("Idle");
            }
            Settle();
        }

        void ReadInput()
        {
            if (LoginUi.Open || Hud.I.Typing) return;
            if (Input.GetKeyDown(KeyCode.Escape))
            {
                if (Hud.I.MapOpen) Hud.I.MapOpen = false;
                else if (Hud.I.TeleportOpen) Hud.I.CloseTeleport();
                else if (SkillUi.Open) SkillUi.Open = false;
                else if (AlchemyUi.Open && !AlchemyUi.Busy) AlchemyUi.Show(false);
                else if (LookUi.Open) LookUi.Show(false);
                else if (PetUi.Open) PetUi.Open = false;
                else if (QuestUi.CloseOne()) { }
                else if (BagUi.CloseOne()) { }
                else Target = null;
            }
            if (Input.GetKeyDown(KeyCode.Tab)) Target = Nearest(40f);
            if (Online.Active)
            {
                if (Input.GetKeyDown(KeyCode.Q) || Input.GetKeyDown(KeyCode.W)) OnlineOnly("Potions are");
            }
            else
            {
                if (Input.GetKeyDown(KeyCode.Q)) UsePotion("hpPotion");
                if (Input.GetKeyDown(KeyCode.W)) UsePotion("mpPotion");
                for (int i = 0; i < Skills.BarSize; i++)
                    if (Input.GetKeyDown(KeyCode.Alpha1 + i) && Skills.Bar[i] != null) TryCast(Skills.Bar[i]);
            }
            if (Input.GetKeyDown(KeyCode.E) && !Online.Active)
            {
                var t = NearTeleporter() ?? NearPerson(4.5f);
                if (t != null) Talk(t);
            }
            if (Hud.I.MouseOverUi) return;
            var cam = Camera.main;
            if (cam == null) return;
            bool down = Input.GetMouseButtonDown(0);
            bool held = Input.GetMouseButton(0);
            if (!down && !held) return;
            Ray ray = cam.ScreenPointToRay(Input.mousePosition);
            if (down && Physics.Raycast(ray, out RaycastHit hit, 250f, 1 << G.ActorLayer, QueryTriggerInteraction.Collide))
            {
                var m = hit.collider.GetComponentInParent<Monster>();
                if (m != null && m.Alive)
                {
                    Target = m;
                    hasGoal = false;
                    walkTo = null;
                    return;
                }
                var drop = hit.collider.GetComponentInParent<Drop>();
                if (drop != null)
                {
                    WalkTo(drop.transform.position);
                    return;
                }
                var person = hit.collider.GetComponentInParent<Person>();
                if (person != null)
                {
                    Target = null;
                    walkTo = person;
                    goal = person.transform.position;
                    hasGoal = true;
                    return;
                }
            }
            if (G.RayGround(ray, 400f, out Vector3 ground))
            {
                goal = ground;
                hasGoal = true;
                walkTo = null;
                if (down)
                {
                    Target = null;
                    marker.transform.position = ground + Vector3.up * 0.08f;
                    marker.SetActive(true);
                    markerLife = 0.8f;
                }
                if (Hud.I.TeleportOpen && down) Hud.I.CloseTeleport();
            }
        }

        /// <summary>Metres a second: the run, what is worn, and the mount ridden.</summary>
        public float MoveSpeed => WalkSpeed * (1f + Items.Bonus("speed") + Pets.MountSpeed);

        void Walk(Vector3 dir, float dt)
        {
            Vector3 pos = transform.position;
            Vector3 step = dir * MoveSpeed * dt;
            Vector3 next = pos + step;
            if (!G.Walkable(next.x, next.z))
            {
                hasGoal = false;
                return;
            }
            step.y = G.HeightAt(next.x, next.z) - pos.y;
            body.Move(step);
            Face(dir, dt * 12f);
        }

        /// <summary>Keep the feet on the ground (the ground itself has no collider).</summary>
        void Settle()
        {
            Vector3 pos = transform.position;
            float y = G.HeightAt(pos.x, pos.z);
            if (Mathf.Abs(pos.y - y) > 0.01f) body.Move(new Vector3(0f, y - pos.y, 0f));
        }

        void Face(Vector3 dir, float t)
        {
            dir.y = 0f;
            if (dir.sqrMagnitude < 0.0001f) return;
            transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(dir), Mathf.Clamp01(t));
        }

        void Land()
        {
            var m = blowOn;
            blowOn = null;
            if (Online.Active) return;          // the server strikes; its numbers come back
            Blow(m, 1f);
        }

        /// <summary>What the monster leaves lies on the ground around where it fell.</summary>
        void DropLoot(Monster m)
        {
            var counts = new Dictionary<string, int>();
            foreach (string k in Loot.Roll(J.Get(G.Monsters, m.Key)))
                counts[k] = (counts.TryGetValue(k, out int n) ? n : 0) + 1;
            int i = 0;
            foreach (var kv in counts)
            {
                float a = (i++ * 2.4f) + Random.value;
                Drop.Spawn(kv.Key, kv.Value, m.transform.position + new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)) * (0.6f + 0.25f * i));
            }
        }

        void GainExp(int amount)
        {
            Hud.Float(transform.position + Vector3.up * 2.3f, "+" + amount + " EXP", new Color(0.6f, 0.85f, 1f));
            if (Level >= MaxLevel) return;
            Exp += amount;
            while (Level < MaxLevel && Exp >= Stat("expNext"))
            {
                Exp -= Stat("expNext");
                Level++;
                Hp = Stat("maxHP");
                Mp = Stat("maxMP");
                Sfx.Play("levelup", 0.9f);
                Hud.Log("Level up! You are now level " + Level + ".");
                Hud.Float(transform.position + Vector3.up * 2.7f, "LEVEL " + Level, new Color(1f, 0.85f, 0.3f), true);
            }
        }

        public void TakeHit(int damage, bool crit, Monster from)
        {
            if (!Alive || Travelling) return;
            lastHit = Time.time;
            Sfx.At("hit", transform.position + Vector3.up, 0.7f);
            for (int i = 0; i < Buffs.Count; i++)
            {
                var b = Buffs[i];
                if (b.Reflect > 0f && from != null) Raw(from, Mathf.Max(1, Mathf.RoundToInt(damage * b.Reflect)), Skills.Thorn);
                if (b.Absorb <= 0) continue;
                int taken = Mathf.Min(b.Absorb, damage);
                b.Absorb -= taken;
                damage -= taken;
            }
            if (damage <= 0)
            {
                Hud.Float(transform.position + Vector3.up * 2f, "Warded", Skills.Thorn);
                return;
            }
            Hp = Mathf.Max(0, Hp - damage);
            Hud.Float(transform.position + Vector3.up * 2f, "-" + damage, new Color(1f, 0.35f, 0.3f), crit);
            if (Target == null && !hasGoal) Target = from;
            if (Hp > 0) return;
            Alive = false;
            if (Pets.Dismount()) Pets.Tick(this);
            deadFor = 0f;
            hasGoal = false;
            Target = null;
            blowAt = -1f;
            Hud.I.CloseTeleport();
            BagUi.CloseShop();
            StopAllCoroutines();
            Busy = false;
            pending = null;
            ClearBuffs();
            if (anim != null) anim.Play(AvatarView.Clip(anim, "Death"), false, 0.1f, 1f, true);
            Hud.Log("You have fallen. You will wake at the gate of Dunhuang.");
        }

        void Revive()
        {
            Alive = true;
            Hp = Stat("maxHP");
            Mp = Stat("maxMP");
            Place(start, G.Yaw(startYaw));
            Play("Idle", true, true);
        }

        void Regen(float dt)
        {
            // mana trickles back even in a fight (0.8% a second), so skills stay in play
            manaDrip += Stat("maxMP") * 0.008f * dt;
            if (manaDrip >= 1f)
            {
                Mp = Mathf.Min(Stat("maxMP"), Mp + (int)manaDrip);
                manaDrip -= (int)manaDrip;
            }
            if (Time.time - lastHit < 6f) return;
            regen += dt;
            if (regen < 1f) return;
            regen = 0f;
            Hp = Mathf.Min(Stat("maxHP"), Hp + Mathf.Max(1, Stat("maxHP") / 40));
            Mp = Mathf.Min(Stat("maxMP"), Mp + Mathf.Max(1, Stat("maxMP") / 30));
        }

        Monster Nearest(float range)
        {
            Monster best = null;
            float bestD = range * range;
            foreach (var m in Monster.All)
            {
                if (!m.Alive || m == Target) continue;
                float d = (m.transform.position - transform.position).sqrMagnitude;
                if (d < bestD)
                {
                    bestD = d;
                    best = m;
                }
            }
            return best;
        }

        /// <summary>The teleporter within reach, if any (the [E] prompt and the E key).</summary>
        public Person NearTeleporter()
        {
            float range = J.F(J.Get(G.World, "teleport"), "range", 8f);
            foreach (var p in Person.All)
            {
                if (p.TeleportCity == "") continue;
                if ((p.transform.position - transform.position).magnitude <= range) return p;
            }
            return null;
        }

        public void Talk(Person p)
        {
            if (OnlineOnly("Shops, quests and the teleporters are")) return;
            Talking = p;
            foreach (var q in Quests.OnTalk(p.NpcId)) Hud.Log("Quest updated: " + q.Title);
            if (p.TeleportCity != "")
            {
                hasGoal = false;
                Hud.I.OpenTeleport(p.TeleportCity);
            }
            else if (Quests.Marker(p.NpcId, Level) != "" || (p.Shop == "" && Quests.HasBusiness(p.NpcId, Level)))
            {
                // someone with a quest speaks first; their stall is a button away
                hasGoal = false;
                BagUi.CloseShop();
                AlchemyUi.Show(false);
                QuestUi.OpenNpc(p, this);
            }
            else if (p.Shop != "") OpenShop(p);
            else
            {
                Hud.Log(p.name + " nods at you.");
            }
        }

        /// <summary>Open a shopkeeper's stall.</summary>
        public void OpenShop(Person p)
        {
            Talking = p;
            hasGoal = false;
            if (Economy.Open(p.Shop)) BagUi.OpenShop(p);
            else Hud.Log(p.name + " has nothing to sell.");
            // the alchemist's bench: the window opens beside the stall
            if (Economy.IsAlchemist(p.Shop)) AlchemyUi.Show(true);
        }

        /// <summary>The nearest person within `range` who has a stall or a quest.</summary>
        public Person NearPerson(float range)
        {
            Person best = null;
            float bestD = range * range;
            foreach (var n in Person.All)
            {
                if (n.TeleportCity != "" || (n.Shop == "" && !Quests.HasBusiness(n.NpcId, Level))) continue;
                float d = (n.transform.position - transform.position).sqrMagnitude;
                if (d < bestD)
                {
                    bestD = d;
                    best = n;
                }
            }
            return best;
        }

        /// <summary>Experience from something other than a kill (a quest's reward).</summary>
        public void GrantExp(int amount) => GainExp(amount);

        /// <summary>Walk to a point, as a click on the ground does.</summary>
        public void WalkTo(Vector3 point)
        {
            goal = point;
            hasGoal = true;
            walkTo = null;
            Target = null;
        }

        /// <summary>The server's word on where the player stands: only the place changes, what the player was doing goes on.</summary>
        public void PullBack(Vector3 pos)
        {
            body.enabled = false;
            transform.position = pos;
            body.enabled = true;
        }

        public void Place(Vector3 pos, Quaternion rot)
        {
            body.enabled = false;
            transform.SetPositionAndRotation(pos, rot);
            body.enabled = true;
            hasGoal = false;
            walkTo = null;
            Target = null;
            pending = null;
            blowAt = -1f;
        }

        // ---------------------------------------------------------------- teleport

        /// <summary>Why the journey from `from` to `to` cannot start, or "".</summary>
        public string TravelProblem(string from, string to)
        {
            object tp = J.Get(G.World, "teleport");
            object cities = J.Get(tp, "cities");
            if (!J.Has(cities, from) || !J.Has(cities, to)) return "That destination is not available.";
            if (!Alive) return "You cannot travel now.";
            var npc = J.L(J.Get(J.Get(cities, from), "npc"));
            Vector3 at = G.P(J.F(npc[0]), 0f, J.F(npc[1]));
            Vector3 d = at - transform.position;
            d.y = 0f;
            if (d.magnitude > J.F(tp, "range", 8f)) return "You are too far from the teleporter.";
            if (Gold < J.I(tp, "fee", 2500)) return "You do not have enough gold.";
            return "";
        }

        public void Travel(string from, string to)
        {
            if (Travelling || TravelProblem(from, to) != "") return;
            StartCoroutine(TravelRun(to));
        }

        IEnumerator TravelRun(string to)
        {
            object tp = J.Get(G.World, "teleport");
            object city = J.Get(J.Get(tp, "cities"), to);
            Travelling = true;
            hasGoal = false;
            Target = null;
            blowAt = -1f;
            Play("Idle", true, true);
            Hud.I.CloseTeleport();
            Sfx.Play("cast_2", 0.8f);
            var ringMat = Shapes.Glow(new Color(0.35f, 0.75f, 1f), true, true);
            var ring = Shapes.Object("TravelRing", Shapes.Quad(4.4f), ringMat, null, transform.position + Vector3.up * 0.1f);
            float charge = J.F(tp, "charge", 1.6f);
            for (float t = 0f; t < charge; t += Time.deltaTime)
            {
                ringMat.SetFloat("_Spin", t * 3f);
                ringMat.SetFloat("_Power", 0.4f + 1.6f * t / charge);
                ring.transform.position = transform.position + Vector3.up * (0.1f + 0.5f * t / charge);
                Hud.I.Charge = t / charge;
                yield return null;
            }
            Hud.I.Charge = -1f;
            for (float t = 0f; t < 0.35f; t += Time.deltaTime)
            {
                Hud.I.Fade = t / 0.35f;
                yield return null;
            }
            Hud.I.Fade = 1f;
            Destroy(ring);
            Destroy(ringMat);
            Gold -= J.I(tp, "fee", 2500);
            Sfx.Play("cast", 0.9f);
            var gate = J.L(J.Get(city, "gate"));
            Vector3 at = G.OnGround(G.P(J.F(gate[0]), 0f, J.F(gate[1])));
            Place(at, G.Yaw(J.F(city, "arrive_yaw")));
            CameraRig.I.Snap();
            yield return null;
            yield return null;
            Hud.Log("You arrive in " + J.S(city, "name") + ".");
            for (float t = 0f; t < 0.5f; t += Time.deltaTime)
            {
                Hud.I.Fade = 1f - t / 0.5f;
                yield return null;
            }
            Hud.I.Fade = 0f;
            Travelling = false;
        }
    }
}
