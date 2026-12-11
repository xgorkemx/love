using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// How skills work. The masteries' skills are data (SkillBook); each names
    /// one of the ways here: a bolt, a strike, a nova, a blast, a rain, a
    /// chain, an edge on the weapon, a ward, a strengthening of the body, a
    /// healing, a curse, a step. The element decides the colours and what the
    /// skill leaves on its target. The weapons' skills have ways of their
    /// own (a strike, a line run through, a sweep, a spin, a leap, a slam,
    /// arrows shot, fanned, rained and sent through a line), swung the way
    /// the weapon in the hand is swung. The first eighteen skills keep their
    /// hand-made moves at the end of the file.
    /// </summary>
    public static class SkillActs
    {
        static WaitForSeconds W(float s) => new WaitForSeconds(s);
        static Color C(SkillDef d) => Skills.Colour(d);
        public const float MarkSeconds = 8f;      // how long a curse's second marks last
        public static int Jumps(int level) => 2 + (level >= 3 ? 1 : 0) + (level >= 5 ? 1 : 0) + (level >= 8 ? 1 : 0);

        public static IEnumerator Run(SkillDef d, Player p, Monster t, int lv)
        {
            switch (d.Act)
            {
                case "bolt": return Bolt(d, p, t, lv);
                case "strike": return Strike(d, p, t, lv);
                case "nova": return Nova(d, p, t, lv);
                case "blast": return Blast(d, p, t, lv);
                case "rain": return Rain(d, p, t, lv);
                case "chain": return ChainAct(d, p, t, lv);
                case "imbue": return Imbue(d, p, t, lv);
                case "ward": return Ward(d, p, t, lv);
                case "body": return Body(d, p, t, lv);
                case "heal": return HealAct(d, p, t, lv);
                case "curse": return Curse(d, p, t, lv);
                case "step": return Step(d, p, t, lv);
                case "wstrike": return WStrike(d, p, t, lv);
                case "wline": return WLine(d, p, t, lv);
                case "wcone": return WCone(d, p, t, lv);
                case "wspin": return WSpin(d, p, t, lv);
                case "wleap": return WLeap(d, p, t, lv);
                case "wslam": return WSlam(d, p, t, lv);
                case "shot": return Shot(d, p, t, lv);
                case "volley": return Volley(d, p, t, lv);
                case "arain": return ArrowRain(d, p, t, lv);
                case "bline": return ArrowLine(d, p, t, lv);
            }
            return Nothing();
        }

        static IEnumerator Nothing()
        {
            yield break;
        }

        // ------------------------------------------------------------ what a skill leaves behind

        /// <summary>One hit of a skill on one monster, with what the skill leaves on it. True when it lands.</summary>
        public static bool Hit(SkillDef d, Player p, Monster m, int lv, float scale = 1f, bool sure = false)
        {
            if (m == null || !m.Alive) return false;
            long before = p.Dealt;
            // a weapon's own skill is a blow of that weapon (the weapon decides what it is counted from); an element's spell is a spell
            bool ok = d.Arm == "" && d.Magic ? p.Spell(m, d.PowerAt(lv) * scale, d.Element, sure) : p.Blow(m, d.PowerAt(lv) * scale, sure, d.Element != "" || d.Arm != "" ? (Color?)C(d) : null);
            if (ok) Rider(d, p, m, lv, p.Dealt - before);
            return ok;
        }

        /// <summary>Burning, poison, slowing and the rest: the mark an element leaves.</summary>
        public static void Rider(SkillDef d, Player p, Monster m, int lv, long dealt)
        {
            if (d.Rider == "") return;
            float a = d.AmtAt(lv), t = d.RDurAt(lv);
            if (d.Rider == "leech")
            {
                p.Heal(Mathf.RoundToInt(dealt * a));
                return;
            }
            if (d.Rider == "mana")
            {
                p.GainMana(Mathf.RoundToInt(dealt * a));
                return;
            }
            if (m == null || !m.Alive) return;
            var s = CharStats.Of(p);
            float atk = d.Arm != "" ? Arms.BlowAttack(s) : d.Magic ? s.MAtk * (1f + (s.MagDmg + s.Elem(d.Element)) / 100f) : s.Atk * (1f + s.PhysDmg / 100f);
            switch (d.Rider)
            {
                case "burn": m.Burn("Burning", Mathf.RoundToInt(atk * a), 4, 0.8f, Skills.Flame); break;
                case "poison": m.Burn("Poisoned", Mathf.RoundToInt(atk * a), 6, 1f, Skills.Venom); break;
                case "bleed": m.Burn("Bleeding", Mathf.RoundToInt(atk * a), 5, 1f, Skills.Blood); break;
                case "slow": m.Slow(1f - Mathf.Clamp(a, 0.05f, 0.8f), t); break;
                case "stun": m.Stun(t); break;
                case "weaken": m.Weaken(a, t); break;
                case "sunder": m.Sunder(a, t); break;
                case "push":
                    m.Push(m.transform.position - p.transform.position, a);
                    m.Stun(0.5f);
                    break;
            }
        }

        // ------------------------------------------------------------ how each element looks

        static void Gather(SkillDef d, Player p)
        {
            Color c = C(d);
            Fx.Ring(p.transform.position, 1.6f, c, 0.4f, 1.6f);
            Fx.Flash(p.Hand, c, 5f, 1.8f, 0.25f);
        }

        /// <summary>What a skill looks like where it lands.</summary>
        public static void Impact(SkillDef d, Vector3 at, float radius, bool big)
        {
            Color c = C(d);
            Vector3 up = at + Vector3.up * 0.4f;
            Fx.Ring(at, Mathf.Max(1.4f, radius), c, big ? 0.7f : 0.45f);
            switch (d.Element)
            {
                case "fire":
                    Fx.Column(at, Mathf.Max(0.8f, radius * 0.8f), big ? 7f : 4f, c, big ? 1.6f : 0.7f, null, big ? 120f : 70f, 0.5f);
                    Fx.Burst(up, new Color(1f, 0.85f, 0.4f), big ? 40 : 18, 7f, 0.22f, 0.5f, 1.2f);
                    Fx.Flash(up + Vector3.up, c, 10f, 3f, 0.6f);
                    break;
                case "cold":
                    Fx.Ring(at, Mathf.Max(1f, radius * 0.7f), Color.white, 0.4f, 0.1f);
                    Fx.Burst(up, c, big ? 50 : 24, big ? 12f : 8f, 0.22f, 0.55f, 0f);
                    Fx.Flash(up, c, 8f, 2.2f, 0.4f);
                    break;
                case "lightning":
                    Fx.SkyBolt(at, Color.white, big ? 0.7f : 0.4f);
                    Fx.SkyBolt(at, c, big ? 0.45f : 0.28f);
                    Fx.Burst(up, c, big ? 36 : 18, 9f, 0.2f, 0.45f, 1f);
                    break;
                case "force":
                    Fx.Ring(at, Mathf.Max(1.2f, radius * 0.6f), Color.white, 0.3f, 0.1f);
                    Fx.Burst(up, c, big ? 34 : 16, 8f, 0.26f, 0.4f, 2f);
                    Fx.Shake(big ? 0.22f : 0.1f, big ? 0.4f : 0.2f);
                    break;
                case "poison":
                    Fx.Column(at, Mathf.Max(1f, radius * 0.9f), 1.6f, c, big ? 2.6f : 1.2f, null, big ? 90f : 50f, 0.6f);
                    Fx.Burst(up, c, big ? 30 : 14, 3f, 0.3f, 0.9f, -0.2f);
                    break;
                case "shadow":
                    Fx.Burst(up, c, big ? 44 : 20, 6f, 0.3f, 0.6f, -0.4f);
                    Fx.Burst(up, new Color(0.15f, 0.08f, 0.3f), big ? 30 : 12, 3f, 0.5f, 0.7f, 0f);
                    Fx.Flash(up, c, 7f, 2f, 0.4f);
                    break;
                case "blood":
                    Fx.Burst(up, c, big ? 46 : 22, 7f, 0.2f, 0.5f, 1.8f);
                    Fx.Ring(at, Mathf.Max(1f, radius * 0.5f), Skills.Blood, 0.5f, 0.1f);
                    break;
                case "spirit":
                    Fx.Column(at, Mathf.Max(0.6f, radius * 0.5f), big ? 9f : 5f, c, big ? 1.4f : 0.7f, null, 70f, 0.3f);
                    Fx.Ring(at, Mathf.Max(1f, radius * 0.6f), Color.white, 0.6f, 0.1f);
                    Fx.Flash(up + Vector3.up, c, 9f, 2.5f, 0.5f);
                    break;
                case "dragon":
                    Fx.Column(at, Mathf.Max(0.9f, radius * 0.7f), big ? 8f : 4.5f, c, big ? 1.5f : 0.7f, null, big ? 110f : 60f, 0.5f);
                    Fx.Burst(up, new Color(0.55f, 1f, 0.7f), big ? 36 : 16, 8f, 0.24f, 0.5f, 0.8f);
                    Fx.Shake(big ? 0.25f : 0.1f, big ? 0.45f : 0.2f);
                    Fx.Flash(up + Vector3.up, c, 11f, 3.2f, 0.6f);
                    break;
                default:
                    Fx.Burst(up, c, big ? 30 : 16, 6f, 0.22f, 0.4f, 1.2f);
                    break;
            }
        }

        static string Sound(SkillDef d) => d.Element == "lightning" || d.Element == "force" ? "cast_2" : d.Element == "spirit" || d.Element == "poison" ? "cast_3" : "cast";

        // ------------------------------------------------------------ the ways

        static IEnumerator Bolt(SkillDef d, Player p, Monster t, int lv)
        {
            p.Act("Spell_Simple_Shoot", 1.3f);
            yield return W(0.2f);
            Sfx.At(Sound(d), p.Chest, 0.7f);
            Fx.Flash(p.Hand, C(d), 5f, 2f, 0.2f);
            Fx.Missile(p.Hand, t, 28f, C(d), 0.5f, at =>
            {
                Impact(d, t != null && t.Alive ? t.transform.position : at, 1.2f, false);
                Hit(d, p, t, lv);
            });
            yield return W(0.25f);
        }

        static IEnumerator Strike(SkillDef d, Player p, Monster t, int lv)
        {
            for (int i = 0; i < d.Hits; i++)
            {
                if (t == null || !t.Alive) break;
                p.FaceTo(t.transform.position);
                p.Act(d.Hits > 1 ? (i % 2 == 0 ? "Sword_Regular_A" : "Sword_Regular_B") : "Sword_Attack", d.Hits > 2 ? 2.2f : 1.3f);
                yield return W(d.Hits > 2 ? 0.16f : 0.3f);
                Sfx.At("swing", p.Chest, 0.8f);
                Fx.Slash(p.Chest, p.transform.forward, 2.8f, 140f, C(d), i % 2 == 0 ? 25f : -25f);
                if (d.Element != "" && i == d.Hits - 1) Impact(d, t.transform.position, 1.4f, false);
                Hit(d, p, t, lv);
            }
            yield return W(0.25f);
        }

        static IEnumerator Nova(SkillDef d, Player p, Monster t, int lv)
        {
            p.Act(d.Magic ? "Spell_Simple_Enter" : "Sword_Regular_C", 1.4f);
            yield return W(0.28f);
            Sfx.At(Sound(d), p.Chest, 0.8f);
            Color c = C(d);
            Fx.Ring(p.transform.position, d.Radius, c, 0.6f, 0.1f);
            Fx.Ring(p.transform.position, d.Radius * 0.75f, Color.white, 0.45f, 0.1f);
            Fx.Burst(p.Chest, c, 40, d.Radius * 2f, 0.25f, 0.5f, 0f);
            Fx.Flash(p.Chest, c, 9f, 2.5f, 0.4f);
            if (!d.Magic) Fx.Slash(p.Chest, p.transform.forward, d.Radius, 180f, c, 0f, 0.35f);
            foreach (var m in Skills.Near(p.transform.position, d.Radius)) Hit(d, p, m, lv);
            yield return W(0.3f);
        }

        static IEnumerator Blast(SkillDef d, Player p, Monster t, int lv)
        {
            p.Act("Spell_Simple_Shoot", 1.1f);
            Vector3 at = t.transform.position;
            Fx.Ring(at, d.Radius, C(d), 0.4f, 1f);
            yield return W(0.3f);
            if (t.Alive) at = t.transform.position;
            Sfx.At(Sound(d), at, 0.9f);
            Sfx.At("hit", at, 0.8f);
            bool big = d.Req >= 18;
            Impact(d, at, d.Radius, big);
            foreach (var m in Skills.Near(at, d.Radius)) Hit(d, p, m, lv, 1f, false);
            yield return W(big ? 0.45f : 0.3f);
        }

        static IEnumerator Rain(SkillDef d, Player p, Monster t, int lv)
        {
            p.Act("Spell_Simple_Enter", 1f);
            Vector3 at = t.transform.position;
            yield return W(0.3f);
            Sfx.At(Sound(d), at, 0.9f);
            Color c = C(d);
            Fx.Ring(at, d.Radius, c, d.Hits * 0.6f + 0.3f, 1f);
            int left = d.Hits;
            // the rain goes on by itself: the caster is free again after the call
            var b = new Player.Buff { Id = d.Id, Name = d.Name, Left = d.Hits * 0.6f + 0.1f, TickEvery = 0.6f };
            b.OnTick = () =>
            {
                if (left-- <= 0) return;
                Vector3 spot = at + new Vector3(Random.Range(-1f, 1f), 0f, Random.Range(-1f, 1f)) * d.Radius * 0.5f;
                Impact(d, spot, d.Radius * 0.6f, false);
                Sfx.At("hit", spot, 0.5f);
                foreach (var m in Skills.Near(at, d.Radius)) Hit(d, p, m, lv);
            };
            p.AddBuff(b);
            yield return W(0.3f);
        }

        static IEnumerator ChainAct(SkillDef d, Player p, Monster t, int lv)
        {
            p.Act("Spell_Simple_Shoot", 1.3f);
            yield return W(0.22f);
            Sfx.At(Sound(d), p.Chest, 0.8f);
            var struck = new List<Monster>();
            Vector3 from = p.Hand;
            Monster now = t;
            float scale = 1f;
            for (int i = 0; i <= Jumps(lv) && now != null; i++)
            {
                Vector3 at = now.transform.position + Vector3.up * now.Height * 0.6f;
                Fx.Bolt(from, at, C(d));
                Hit(d, p, now, lv, scale);
                struck.Add(now);
                scale *= 0.8f;
                from = at;
                Monster next = null;
                float best = 7f;
                foreach (var m in Skills.Near(now.transform.position, 7f))
                {
                    float dist = (m.transform.position - now.transform.position).magnitude;
                    if (struck.Contains(m) || dist >= best) continue;
                    best = dist;
                    next = m;
                }
                now = next;
                yield return W(0.1f);
            }
            yield return W(0.15f);
        }

        static Dictionary<string, float> ModsAt(SkillDef d, int lv)
        {
            if (d.Mods.Count == 0) return null;
            var o = new Dictionary<string, float>();
            foreach (var m in d.Mods) o[m.Stat] = m.At(lv);
            return o;
        }

        static IEnumerator Imbue(SkillDef d, Player p, Monster t, int lv)
        {
            p.Act("Sword_Block", 1.2f);
            yield return W(0.22f);
            Sfx.At(Sound(d), p.Chest, 0.7f);
            Color c = C(d);
            float dur = d.DurAt(lv);
            if (d.Grasp)
            {
                // the hand that holds the weapon takes the element and keeps it
                for (int i = p.Buffs.Count - 1; i >= 0; i--)
                    if (p.Buffs[i].Imbue != null && p.Buffs[i].Id != d.Id) p.RemoveBuff(p.Buffs[i]);
                var w = Wardrobe.Me;
                Transform hand = w != null ? w.Bone(Arms.HeldId == "bow" ? "hand_l" : "hand_r") : null;
                p.AddBuff(new Player.Buff
                {
                    Id = d.Id, Name = d.Name, Left = dur, Imbue = d, ImbueLevel = lv, Mods = ModsAt(d, lv),
                    Fx = Fx.Grasp(hand != null ? hand : p.transform, hand == null ? Vector3.up * 1.2f : Vector3.zero, d.Element, c, dur),
                });
                yield return W(0.2f);
                yield break;
            }
            Fx.Ring(p.transform.position, 2f, c, 0.6f, 1.4f);
            Fx.Burst(p.Hand, c, 20, 4f, 0.2f, 0.5f, 0f);
            // one edge at a time: a new one takes the place of the old
            for (int i = p.Buffs.Count - 1; i >= 0; i--)
                if (p.Buffs[i].Imbue != null && p.Buffs[i].Id != d.Id) p.RemoveBuff(p.Buffs[i]);
            p.AddBuff(new Player.Buff
            {
                Id = d.Id, Name = d.Name, Left = dur, Imbue = d, ImbueLevel = lv, Mods = ModsAt(d, lv),
                Fx = Fx.Column(p.transform.position, 0.5f, 1.5f, c, dur, p.transform, 12f, 0.14f),
            });
            yield return W(0.2f);
        }

        static IEnumerator Ward(SkillDef d, Player p, Monster t, int lv)
        {
            p.Act("Sword_Block", 1f);
            yield return W(0.25f);
            Sfx.At(Sound(d), p.Chest, 0.7f);
            Color c = C(d);
            Fx.Ring(p.transform.position, 2f, c, 0.6f, 1.5f);
            Fx.Burst(p.Chest, c, 24, 5f, 0.2f, 0.5f, 0f);
            float dur = d.DurAt(lv);
            p.AddBuff(new Player.Buff
            {
                Id = d.Id, Name = d.Name, Left = dur, Absorb = Mathf.RoundToInt(p.Stat("maxHP") * d.PowerAt(lv)), Mods = ModsAt(d, lv),
                Reflect = d.Rider == "reflect" ? d.AmtAt(lv) : 0f,
                Fx = Fx.Column(p.transform.position, 0.9f, 1.2f, c, dur, p.transform, 14f, 0.15f),
            });
            yield return W(0.25f);
        }

        static IEnumerator Body(SkillDef d, Player p, Monster t, int lv)
        {
            p.Act(d.Req >= 18 ? "Idle_Rail_Call" : "Spell_Simple_Enter", 1.2f);
            yield return W(0.28f);
            Sfx.At(d.Req >= 18 ? "levelup" : Sound(d), p.Chest, 0.7f);
            Color c = C(d);
            Fx.Ring(p.transform.position, d.Req >= 18 ? 5f : 2.4f, c, 0.6f, 0.6f);
            Fx.Burst(p.Chest, c, 22, 3f, 0.22f, 0.7f, -0.4f);
            float dur = d.DurAt(lv);
            p.AddBuff(new Player.Buff
            {
                Id = d.Id, Name = d.Name, Left = dur, Mods = ModsAt(d, lv),
                Fx = Fx.Column(p.transform.position, 0.7f, 1.6f, c, dur, p.transform, 10f, 0.16f),
            });
            yield return W(0.25f);
        }

        static IEnumerator HealAct(SkillDef d, Player p, Monster t, int lv)
        {
            p.Act("Spell_Simple_Enter", 1.2f);
            yield return W(0.3f);
            Sfx.At("cast_3", p.Chest, 0.8f);
            Color c = C(d);
            Fx.Ring(p.transform.position, 2.2f, c, 0.7f, 0.2f);
            Fx.Burst(p.Chest, c, 20, 2.5f, 0.25f, 0.9f, -0.6f);
            if (d.Power > 0f) p.Heal(Mathf.RoundToInt(p.Stat("maxHP") * d.PowerAt(lv)));
            if (d.Rider == "mana") p.GainMana(Mathf.RoundToInt(p.Stat("maxMP") * d.AmtAt(lv)));
            else if (d.Amt > 0f)
            {
                float dur = d.RDurAt(lv);
                p.AddBuff(new Player.Buff
                {
                    Id = d.Id, Name = d.Name, Left = dur, Regen = d.AmtAt(lv), Mods = ModsAt(d, lv),
                    Fx = Fx.Column(p.transform.position, 0.8f, 2.2f, c, dur, p.transform, 16f, 0.2f),
                });
            }
            yield return W(0.25f);
        }

        static IEnumerator Curse(SkillDef d, Player p, Monster t, int lv)
        {
            p.Act("Spell_Simple_Shoot", 1.2f);
            yield return W(0.25f);
            Vector3 at = t.transform.position;
            Sfx.At(Sound(d), at, 0.8f);
            Impact(d, at, Mathf.Max(1.5f, d.Radius), false);
            var marked = d.Radius > 0f ? Skills.Near(at, d.Radius) : new List<Monster> { t };
            foreach (var m in marked)
            {
                if (d.Power > 0f) Hit(d, p, m, lv);
                else Rider(d, p, m, lv, 0);
                // a curse may carry second marks, named with their size in its list of modifiers
                foreach (var extra in d.Mods)
                {
                    if (!m.Alive) break;
                    float v = extra.At(lv);
                    if (extra.Stat == "sunder") m.Sunder(v / 100f, MarkSeconds);
                    else if (extra.Stat == "slow") m.Slow(1f - v / 100f, MarkSeconds);
                    else if (extra.Stat == "weaken") m.Weaken(v / 100f, MarkSeconds);
                }
            }
            yield return W(0.3f);
        }

        static IEnumerator Step(SkillDef d, Player p, Monster t, int lv)
        {
            Vector3 from = p.transform.position;
            Color c = C(d);
            Sfx.At("swing", p.Chest, 0.9f);
            Fx.Burst(p.Chest, c, 18, 4f, 0.22f, 0.4f, 0f);
            Vector3 to;
            if (d.NeedsTarget)
            {
                Vector3 dir = t.transform.position - from;
                dir.y = 0f;
                // a strike from the dark arrives behind its enemy; a rush stops in front of it
                to = t.transform.position + dir.normalized * (d.Element == "shadow" ? 1.4f + t.Radius : -(1.4f + t.Radius));
            }
            else to = from + p.transform.forward * d.Range;
            p.Act(d.NeedsTarget ? "Sword_Dash" : "Jog_Fwd", 1.4f);
            yield return p.Dash(to, 0.16f);
            Fx.Streak(from + Vector3.up, p.transform.position + Vector3.up, c, 0.7f);
            Fx.Ring(p.transform.position, 1.8f, c, 0.4f);
            if (d.NeedsTarget && t != null && t.Alive)
            {
                p.FaceTo(t.transform.position);
                p.Act("Sword_Attack", 1.6f);
                yield return W(0.18f);
                Impact(d, t.transform.position, 1.2f, false);
                Hit(d, p, t, lv, 1f, d.Rider == "sure");
            }
            if (d.Mods.Count > 0)
            {
                float dur = d.DurAt(lv);
                p.AddBuff(new Player.Buff { Id = d.Id, Name = d.Name, Left = dur, Mods = ModsAt(d, lv), Fx = Fx.Column(p.transform.position, 0.5f, 0.8f, c, dur, p.transform, 10f, 0.12f) });
            }
            yield return W(0.2f);
        }

        // ============================================================ the weapons' ways

        /// <summary>How long after a swing begins its blow lands, for the weapon in the hand.</summary>
        static float HitAt(string style)
        {
            string id = Arms.HeldId;
            return id == "long" ? 0.44f : id == "spear" ? 0.32f : id == "bow" ? 0.36f : style == "over" ? 0.38f : 0.26f;
        }

        static string Other(string style) => style == "cut" ? "alt" : style == "alt" ? "cut" : style == "thrust" && Arms.HeldId == "spear" ? "alt" : style;

        /// <summary>The mark a swing leaves in the air.</summary>
        static void Trail(SkillDef d, Player p, Vector3 at, string style, int i, float reach)
        {
            Color c = Color.Lerp(C(d), Color.white, 0.35f);
            if (style == "thrust" || (Arms.HeldId == "spear" && style != "over" && style != "sweep"))
            {
                Vector3 from = p.Chest + p.transform.forward * 0.5f;
                Fx.Streak(from, from + p.transform.forward * (reach + 0.6f), c, 0.3f, 0.22f);
                Fx.Burst(at + Vector3.up, c, 8, 4f, 0.16f, 0.3f, 1f);
            }
            else if (style == "over") Fx.Slash(p.Chest + Vector3.up * 0.5f, p.transform.forward, reach + 0.5f, 110f, c, 82f, 0.32f);
            else Fx.Slash(p.Chest, p.transform.forward, reach + 0.4f, 140f, c, i % 2 == 0 ? 25f : -25f);
        }

        static float DistToLine(Vector3 point, Vector3 a, Vector3 b)
        {
            point.y = a.y = b.y = 0f;
            Vector3 ab = b - a;
            float t = ab.sqrMagnitude > 0.0001f ? Mathf.Clamp01(Vector3.Dot(point - a, ab) / ab.sqrMagnitude) : 0f;
            return (point - (a + ab * t)).magnitude;
        }

        static List<Monster> Along(Vector3 a, Vector3 b, float width)
        {
            var o = new List<Monster>();
            foreach (var m in Monster.All)
                if (m.Alive && DistToLine(m.transform.position, a, b) <= width + m.Radius) o.Add(m);
            return o;
        }

        /// <summary>One blow, or several one after another, on the enemy.</summary>
        static IEnumerator WStrike(SkillDef d, Player p, Monster t, int lv)
        {
            bool fast = d.Hits > 2, heavy = d.PowerAt(1) >= 3f;
            float reach = CharStats.Of(p).Range;
            if (heavy)
            {
                Gather(d, p);
                Fx.Column(p.transform.position, 0.8f, 2.4f, C(d), 0.5f, p.transform, 40f, 0.2f);
            }
            for (int i = 0; i < d.Hits; i++)
            {
                if (t == null || !t.Alive) break;
                p.FaceTo(t.transform.position);
                string style = d.Hits > 1 && i % 2 == 1 ? Other(d.Style) : d.Style;
                Arms.Swing(p, style, fast ? 1.9f : heavy ? 0.8f : 1f);
                yield return W(fast ? 0.17f : HitAt(style) / (heavy ? 0.8f : 1f));
                if (t == null || !t.Alive) break;
                Sfx.At("swing", p.Chest, fast ? 0.6f : 0.9f);
                Trail(d, p, t.transform.position, style, i, reach);
                bool last = i == d.Hits - 1;
                Hit(d, p, t, lv, 1f, d.Rider == "sure");
                if (heavy)
                {
                    Vector3 at = t.transform.position;
                    Fx.Ring(at, 3f, C(d), 0.5f);
                    Fx.Burst(at + Vector3.up * 0.5f, C(d), 30, 8f, 0.24f, 0.5f, 1.4f);
                    Fx.Flash(at + Vector3.up, C(d), 9f, 3f, 0.4f);
                    Fx.Shake(0.2f, 0.35f);
                }
                else if (last && fast) Fx.Shake(0.08f, 0.18f);
                if (!last && !fast) yield return W(0.12f);
            }
            yield return W(heavy ? 0.4f : 0.25f);
        }

        /// <summary>A thrust that goes through everything in a line.</summary>
        static IEnumerator WLine(SkillDef d, Player p, Monster t, int lv)
        {
            bool big = d.Req >= 18;
            Color c = C(d);
            if (big) Fx.Column(p.transform.position, 0.9f, 2.6f, c, 0.4f, p.transform, 50f, 0.2f);
            p.FaceTo(t.transform.position);
            Arms.Swing(p, "thrust", big ? 0.85f : 1f);
            yield return W(HitAt("thrust") / (big ? 0.85f : 1f));
            Sfx.At("swing", p.Chest, 1f);
            Vector3 from = p.transform.position, to = from + p.transform.forward * d.Range;
            Vector3 lift = Vector3.up * 1.1f;
            Fx.Streak(from + lift + p.transform.forward * 0.6f, to + lift, c, big ? 0.9f : 0.4f, big ? 0.4f : 0.25f);
            Fx.Streak(from + lift + p.transform.forward * 0.6f, to + lift, Color.white, big ? 0.3f : 0.14f, 0.2f);
            Fx.Ring(to, big ? 2.4f : 1.2f, c, 0.4f);
            if (big)
            {
                Fx.Flash(to + lift, c, 10f, 3f, 0.4f);
                Fx.Shake(0.18f, 0.3f);
                Sfx.At("cast_2", p.Chest, 0.9f);
            }
            foreach (var m in Along(from, to, big ? 1.5f : 1.1f))
            {
                Fx.Burst(m.transform.position + Vector3.up * m.Height * 0.6f, c, 10, 4f, 0.16f, 0.35f, 1f);
                Hit(d, p, m, lv);
            }
            yield return W(big ? 0.4f : 0.28f);
        }

        /// <summary>A wide stroke in front.</summary>
        static IEnumerator WCone(SkillDef d, Player p, Monster t, int lv)
        {
            Color c = C(d);
            Arms.Swing(p, "sweep");
            yield return W(HitAt("sweep"));
            Sfx.At("swing", p.Chest, 0.9f);
            Fx.Slash(p.Chest, p.transform.forward, d.Radius, d.Arc, c, 0f, 0.35f);
            Fx.Slash(p.Chest + Vector3.up * 0.15f, p.transform.forward, d.Radius * 0.8f, d.Arc, Color.Lerp(c, Color.white, 0.5f), 0f, 0.3f);
            foreach (var m in Skills.Cone(p, d.Radius, d.Arc)) Hit(d, p, m, lv);
            Fx.Shake(0.05f, 0.15f);
            yield return W(0.3f);
        }

        /// <summary>Full turns with the weapon held out.</summary>
        static IEnumerator WSpin(SkillDef d, Player p, Monster t, int lv)
        {
            Color c = C(d);
            for (int i = 0; i < d.Hits; i++)
            {
                Arms.Swing(p, "spin", 1.2f);
                yield return p.Turn(360f, 0.3f);
                Sfx.At("swing", p.Chest, 0.8f);
                Fx.Ring(p.transform.position, d.Radius, c, 0.4f, 0.3f);
                Fx.Slash(p.Chest, p.transform.forward, d.Radius, 180f, c, 0f, 0.3f);
                Fx.Slash(p.Chest, -p.transform.forward, d.Radius, 180f, c, 0f, 0.3f);
                Fx.Burst(p.Chest, Color.Lerp(c, Color.white, 0.4f), 12, d.Radius * 1.4f, 0.2f, 0.4f, 0.4f);
                foreach (var m in Skills.Near(p.transform.position, d.Radius)) Hit(d, p, m, lv);
            }
            Wardrobe.Me?.Pose?.Stop();
            yield return W(0.15f);
        }

        /// <summary>Across the ground to the enemy, and a blow on arriving.</summary>
        static IEnumerator WLeap(SkillDef d, Player p, Monster t, int lv)
        {
            Color c = C(d);
            Vector3 from = p.transform.position;
            Vector3 dir = t.transform.position - from;
            dir.y = 0f;
            p.Act("Sword_Dash", 1.4f);
            yield return W(0.1f);
            Sfx.At("swing", p.Chest, 1f);
            yield return p.Dash(t.transform.position - dir.normalized * (Mathf.Min(CharStats.Of(p).Range, 2.6f) * 0.6f + t.Radius), 0.2f);
            Fx.Streak(from + Vector3.up, p.transform.position + Vector3.up, c, 0.8f);
            if (t.Alive) p.FaceTo(t.transform.position);
            Arms.Swing(p, d.Style, 1.5f);
            yield return W(HitAt(d.Style) / 1.5f);
            Vector3 at = t.Alive ? t.transform.position : p.transform.position + p.transform.forward * 1.5f;
            Sfx.At("hit", at, 1f);
            Fx.Ring(at, Mathf.Max(1.8f, d.Radius), c, 0.45f);
            Fx.Burst(at + Vector3.up * 0.4f, c, 24, 7f, 0.22f, 0.45f, 1.2f);
            Fx.Shake(0.14f, 0.25f);
            if (d.Radius > 0f)
                foreach (var m in Skills.Near(at, d.Radius)) Hit(d, p, m, lv);
            else Hit(d, p, t, lv);
            yield return W(0.3f);
        }

        /// <summary>A blow from above that shakes the ground round the enemy.</summary>
        static IEnumerator WSlam(SkillDef d, Player p, Monster t, int lv)
        {
            Color c = C(d);
            p.FaceTo(t.transform.position);
            Arms.Swing(p, "over", 0.9f);
            Vector3 at = t.transform.position;
            Fx.Ring(at, d.Radius, c, 0.45f, 1f);
            yield return W(HitAt("over") / 0.9f);
            if (t.Alive) at = t.transform.position;
            Sfx.At("hit", at, 1f);
            Fx.Slash(p.Chest + Vector3.up * 0.5f, p.transform.forward, 3.4f, 110f, c, 82f, 0.35f);
            Fx.Ring(at, d.Radius, Color.white, 0.4f, 0.1f);
            Fx.Ring(at, d.Radius, c, 0.6f, 0.2f);
            Fx.Column(at, d.Radius * 0.6f, 1.2f, new Color(0.8f, 0.72f, 0.55f), 0.5f, null, 90f, 0.35f);
            Fx.Burst(at + Vector3.up * 0.3f, c, 34, 8f, 0.26f, 0.5f, 2f);
            Fx.Shake(0.22f, 0.4f);
            foreach (var m in Skills.Near(at, d.Radius)) Hit(d, p, m, lv);
            yield return W(0.35f);
        }

        // ---- the bow

        /// <summary>One arrow, or several from quick draws.</summary>
        static IEnumerator Shot(SkillDef d, Player p, Monster t, int lv)
        {
            Color c = Color.Lerp(C(d), Color.white, 0.3f);
            for (int i = 0; i < d.Hits; i++)
            {
                if (t == null || !t.Alive) break;
                p.FaceTo(t.transform.position);
                float speed = d.Hits > 1 ? 1.7f : 1.1f;
                Arms.Swing(p, "draw", speed);
                yield return W(HitAt("draw") / speed);
                if (t == null || !t.Alive) break;
                Fx.Flash(p.Hand, c, 4f, 1.6f, 0.15f);
                bool pin = d.Rider == "stun";
                Arms.Loose(p, t, c, () =>
                {
                    if (pin && t.Alive) Fx.Ring(t.transform.position, 1.4f, c, 0.6f, 1f);
                    Hit(d, p, t, lv);
                }, d.Hits > 1 ? 1f : 1.25f);
                yield return W(0.1f);
            }
            yield return W(0.22f);
        }

        /// <summary>An arrow for every enemy in front.</summary>
        static IEnumerator Volley(SkillDef d, Player p, Monster t, int lv)
        {
            Color c = Color.Lerp(C(d), Color.white, 0.3f);
            p.FaceTo(t.transform.position);
            Arms.Swing(p, "draw", 1f);
            yield return W(HitAt("draw"));
            Fx.Slash(p.Chest + p.transform.forward * 0.8f, p.transform.forward, 2.2f, d.Arc, c, 0f, 0.25f);
            var all = Skills.Cone(p, d.Range, d.Arc);
            if (t != null && t.Alive && !all.Contains(t)) all.Add(t);
            foreach (var m in all)
            {
                var each = m;
                Arms.Loose(p, each, c, () => Hit(d, p, each, lv));
            }
            // the arrows that find no one still fly
            for (int i = all.Count; i < 5; i++)
            {
                float a = Mathf.Lerp(-d.Arc * 0.5f, d.Arc * 0.5f, (i + 0.5f) / 5f);
                Arms.LooseAt(p, p.Chest + Quaternion.Euler(0f, a, 0f) * p.transform.forward * d.Range, c, null);
            }
            yield return W(0.3f);
        }

        /// <summary>Arrows sent up come down on a patch of ground, again and again.</summary>
        static IEnumerator ArrowRain(SkillDef d, Player p, Monster t, int lv)
        {
            Color c = Color.Lerp(C(d), Color.white, 0.3f);
            Vector3 at = t.transform.position;
            p.FaceTo(at);
            Arms.Swing(p, "over", 0.9f);
            yield return W(HitAt("draw") / 0.9f);
            for (int i = 0; i < 3; i++) Arms.LooseAt(p, p.Chest + Vector3.up * 14f + p.transform.forward * (3f + i), c, null);
            Fx.Ring(at, d.Radius, c, d.Hits * 0.6f + 0.5f, 1f);
            int left = d.Hits;
            var b = new Player.Buff { Id = d.Id, Name = d.Name, Left = d.Hits * 0.6f + 0.5f, TickEvery = 0.6f };
            b.OnTick = () =>
            {
                if (left-- <= 0) return;
                for (int i = 0; i < 7; i++)
                {
                    Vector3 spot = at + new Vector3(Random.Range(-1f, 1f), 0f, Random.Range(-1f, 1f)) * d.Radius * 0.8f;
                    Fx.Streak(spot + Vector3.up * 11f + new Vector3(1.5f, 0f, -1.5f), spot, c, 0.1f, 0.25f);
                    Fx.Burst(spot + Vector3.up * 0.1f, c, 4, 2.5f, 0.12f, 0.25f, 1f);
                }
                Sfx.At("hit", at, 0.5f);
                foreach (var m in Skills.Near(at, d.Radius)) Hit(d, p, m, lv);
            };
            p.AddBuff(b);
            yield return W(0.3f);
        }

        /// <summary>One great arrow through everything on its way.</summary>
        static IEnumerator ArrowLine(SkillDef d, Player p, Monster t, int lv)
        {
            Color c = d.Rider == "burn" ? Skills.Flame : C(d);
            p.FaceTo(t.transform.position);
            Arms.Swing(p, "draw", 0.75f);
            Fx.Column(p.transform.position, 0.8f, 2.4f, c, 0.5f, p.transform, 50f, 0.22f);
            yield return W(HitAt("draw") / 0.75f);
            Sfx.At("cast_3", p.Chest, 0.9f);
            Vector3 from = p.transform.position, to = from + p.transform.forward * d.Range, lift = Vector3.up * 1.3f;
            Arms.LooseAt(p, to + lift, c, () => Fx.Ring(to, 2.5f, c, 0.5f), 2f);
            Fx.Streak(from + lift + p.transform.forward, to + lift, c, 1f, 0.5f);
            Fx.Streak(from + lift + p.transform.forward, to + lift, new Color(1f, 0.9f, 0.6f), 0.35f, 0.35f);
            Fx.Flash(p.Hand, c, 9f, 3f, 0.3f);
            Fx.Shake(0.15f, 0.3f);
            foreach (var m in Along(from, to, 1.5f))
            {
                Fx.Column(m.transform.position, 0.8f, 2.5f, c, 0.7f, null, 60f, 0.3f);
                Hit(d, p, m, lv);
            }
            yield return W(0.4f);
        }

        // ============================================================ the first eighteen, made by hand

        static float P(string id, int r) => Skills.Get(id).PowerAt(r);
        static float A(string id, int r) => Skills.Get(id).AmtAt(r);
        static float T(string id, int r) => Skills.Get(id).RDurAt(r);

        // ---- the Blade

        public static IEnumerator Twin(Player p, Monster t, int r)
        {
            p.Act("Sword_Regular_A", 1.5f);
            yield return W(0.2f);
            Sfx.At("swing", p.Chest, 0.7f);
            Fx.Slash(p.Chest, p.transform.forward, 2.6f, 130f, Skills.Steel, 28f);
            p.Blow(t, P("twin", r));
            p.Act("Sword_Regular_B", 1.5f);
            yield return W(0.28f);
            Sfx.At("swing", p.Chest, 0.7f);
            Fx.Slash(p.Chest, p.transform.forward, 2.6f, 130f, Skills.Steel, -28f);
            p.Blow(t, P("twin", r));
            yield return W(0.2f);
        }

        public static IEnumerator Crescent(Player p, Monster t, int r)
        {
            p.Act("Sword_Regular_C", 1.3f);
            yield return W(0.3f);
            Sfx.At("swing", p.Chest, 0.9f);
            Fx.Slash(p.Chest, p.transform.forward, 4.4f, 170f, Skills.Steel, 0f, 0.35f);
            Fx.Slash(p.Chest + Vector3.up * 0.15f, p.transform.forward, 3.6f, 170f, new Color(1f, 0.62f, 0.5f), 0f, 0.3f);
            foreach (var m in Skills.Cone(p, 4.2f, 150f)) p.Blow(m, P("crescent", r));
            Fx.Shake(0.05f, 0.15f);
            yield return W(0.3f);
        }

        public static IEnumerator Lunge(Player p, Monster t, int r)
        {
            Vector3 from = p.transform.position;
            Vector3 dir = t.transform.position - from;
            dir.y = 0f;
            p.Act("Sword_Dash", 1.4f);
            yield return W(0.12f);
            Sfx.At("swing", p.Chest, 1f);
            yield return p.Dash(t.transform.position - dir.normalized * (1.6f + t.Radius), 0.2f);
            Fx.Streak(from, p.transform.position, Skills.Steel, 0.7f);
            Fx.Burst(t.transform.position + Vector3.up * t.Height * 0.6f, Skills.Blood, 16, 4f, 0.18f, 0.4f, 1.5f);
            if (p.Blow(t, P("lunge", r)) && t.Alive)
                t.Burn("Bleeding", Mathf.RoundToInt(Arms.BlowAttack(CharStats.Of(p)) * A("lunge", r)), 5, 1f, Skills.Blood);
            yield return W(0.3f);
        }

        public static IEnumerator Petals(Player p, Monster t, int r)
        {
            p.Act("Sword_Heavy_Combo", 1.6f);
            for (int i = 0; i < 3; i++)
            {
                yield return p.Turn(360f, 0.26f);
                Sfx.At("swing", p.Chest, 0.8f);
                Fx.Ring(p.transform.position, 4.5f, Skills.Petal, 0.4f, 0.3f);
                Fx.Slash(p.Chest, p.transform.forward, 4.5f, 180f, Skills.Petal, 0f, 0.3f);
                Fx.Slash(p.Chest, -p.transform.forward, 4.5f, 180f, Skills.Petal, 0f, 0.3f);
                Fx.Burst(p.Chest, Skills.Petal, 14, 6f, 0.3f, 0.7f, 0.5f, true);
                foreach (var m in Skills.Near(p.transform.position, 4.5f)) p.Blow(m, P("petals", r));
            }
            yield return W(0.15f);
        }

        public static IEnumerator Sunder(Player p, Monster t, int r)
        {
            p.Act("Sword_Attack", 0.8f);
            yield return W(0.45f);
            Sfx.At("swing", p.Chest, 1f);
            Vector3 at = t.transform.position;
            Fx.Slash(p.Chest + Vector3.up * 0.5f, p.transform.forward, 3.2f, 110f, Skills.Gold, 82f, 0.35f);
            Fx.Ring(at, 2.6f, Skills.Gold, 0.5f);
            Fx.Burst(at + Vector3.up * 0.4f, Skills.Gold, 22, 6f, 0.2f, 0.5f, 1.4f);
            Fx.Shake(0.12f, 0.25f);
            if (p.Blow(t, P("sunder", r)) && t.Alive) t.Sunder(A("sunder", r), 8f);
            yield return W(0.35f);
        }

        public static IEnumerator Thousand(Player p, Monster t, int r)
        {
            for (int i = 0; i < 6; i++)
            {
                if (!t.Alive) break;
                p.FaceTo(t.transform.position);
                p.Act(i % 2 == 0 ? "Sword_Regular_A" : "Sword_Regular_B", 2.4f);
                yield return W(0.15f);
                bool last = i == 5;
                Sfx.At("swing", p.Chest, 0.6f);
                Fx.Slash(t.transform.position + Vector3.up * t.Height * 0.55f, p.transform.forward, last ? 3f : 1.9f, 150f, last ? Skills.Gold : Skills.Steel, Random.Range(-80f, 80f), 0.2f);
                p.Blow(t, last ? P("thousand", r) * 2f : P("thousand", r), last);
                if (last) Fx.Shake(0.1f, 0.2f);
            }
            yield return W(0.25f);
        }

        // ---- the Storm (now of the Lightning, Cold and Fire masteries: their damage is magical)

        public static IEnumerator SparkBolt(Player p, Monster t, int r)
        {
            p.Act("Spell_Simple_Shoot", 1.3f);
            yield return W(0.22f);
            Sfx.At("cast", p.Chest, 0.6f);
            Fx.Flash(p.Hand, Skills.Spark, 5f, 2f, 0.2f);
            Fx.Missile(p.Hand, t, 28f, Skills.Spark, 0.45f, at => p.Spell(t, P("spark", r), "lightning"));
            yield return W(0.25f);
        }

        public static IEnumerator FrostRing(Player p, Monster t, int r)
        {
            p.Act("Spell_Simple_Enter", 1.4f);
            yield return W(0.3f);
            Sfx.At("cast_2", p.Chest, 0.7f);
            Fx.Ring(p.transform.position, 6f, Skills.Frost, 0.6f, 0.1f);
            Fx.Ring(p.transform.position, 4.5f, Color.white, 0.45f, 0.1f);
            Fx.Burst(p.Chest, Skills.Frost, 40, 12f, 0.25f, 0.5f, 0f);
            Fx.Flash(p.Chest, Skills.Frost, 9f, 2.5f, 0.4f);
            foreach (var m in Skills.Near(p.transform.position, 6f))
                if (p.Spell(m, P("frost", r), "cold") && m.Alive) m.Slow(0.5f, T("frost", r));
            yield return W(0.3f);
        }

        public static IEnumerator Chain(Player p, Monster t, int r) => ChainAct(Skills.Get("chain"), p, t, r);

        public static IEnumerator Pillar(Player p, Monster t, int r)
        {
            p.Act("Spell_Simple_Shoot", 1.1f);
            yield return W(0.3f);
            Vector3 at = t.transform.position;
            Sfx.At("cast_3", at, 0.9f);
            Fx.Ring(at, 3.5f, Skills.Flame, 0.6f);
            Fx.Column(at, 3f, 6f, Skills.Flame, 2.6f, null, 110f, 0.55f);
            Fx.Column(at, 1.2f, 8f, new Color(1f, 0.85f, 0.4f), 1.2f, null, 60f, 0.4f);
            Fx.Flash(at + Vector3.up * 1.5f, Skills.Flame, 11f, 3.5f, 1.6f);
            var d = Skills.Get("pillar");
            foreach (var m in Skills.Near(at, 3.5f)) Hit(d, p, m, r);
            yield return W(0.3f);
        }

        public static IEnumerator Thunder(Player p, Monster t, int r)
        {
            p.Act("Spell_Simple_Enter", 1.2f);
            Vector3 at = t.transform.position;
            Fx.Ring(at, 4f, Skills.Spark, 0.45f, 1f);
            yield return W(0.4f);
            if (t.Alive) at = t.transform.position;
            Sfx.At("hit", at, 1f);
            Sfx.At("cast_2", at, 1f);
            Fx.SkyBolt(at, Color.white, 0.7f);
            Fx.SkyBolt(at, Skills.Spark, 0.45f);
            Fx.Ring(at, 4f, Color.white, 0.5f);
            Fx.Burst(at + Vector3.up * 0.3f, Skills.Spark, 36, 9f, 0.22f, 0.5f, 1f);
            Fx.Shake(0.2f, 0.35f);
            var d = Skills.Get("thunder");
            foreach (var m in Skills.Near(at, 4f)) Hit(d, p, m, r);
            yield return W(0.3f);
        }

        public static IEnumerator Tempest(Player p, Monster t, int r)
        {
            p.Act("Spell_Simple_Enter", 1f);
            yield return W(0.35f);
            Sfx.At("cast_2", p.Chest, 0.9f);
            Fx.Ring(p.transform.position, 9f, Skills.Spark, 0.7f, 0.1f);
            float mult = P("tempest", r);
            var b = new Player.Buff { Id = "tempest", Name = "Tempest", Left = 8f, TickEvery = 0.8f };
            b.Fx = Fx.Column(p.transform.position, 1.2f, 3f, Skills.Spark, 8f, p.transform, 24f, 0.22f);
            b.OnTick = () =>
            {
                var near = Skills.Near(p.transform.position, 9f);
                Fx.Ring(p.transform.position, 2.2f, Skills.Spark, 0.5f, 0.4f, p.transform, 90f);
                if (near.Count == 0) return;
                var m = near[Random.Range(0, near.Count)];
                Fx.SkyBolt(m.transform.position, Skills.Spark, 0.4f);
                Sfx.At("hit", m.transform.position, 0.6f);
                p.Spell(m, mult, "lightning");
            };
            p.AddBuff(b);
            yield return W(0.25f);
        }

        // ---- the Guard

        public static IEnumerator Bash(Player p, Monster t, int r)
        {
            p.Act("Shield_OneShot", 1.4f);
            yield return W(0.25f);
            Sfx.At("hit", p.Chest, 1f);
            Vector3 at = t.transform.position + Vector3.up * t.Height * 0.6f;
            Fx.Burst(at, Skills.Gold, 20, 6f, 0.22f, 0.35f, 0.8f);
            Fx.Ring(t.transform.position, 1.8f, Skills.Gold, 0.35f);
            Fx.Shake(0.08f, 0.18f);
            if (p.Blow(t, P("bash", r)) && t.Alive) t.Stun(T("bash", r));
            yield return W(0.3f);
        }

        public static IEnumerator Stance(Player p, Monster t, int r)
        {
            p.Act("Sword_Block", 1f);
            yield return W(0.25f);
            Sfx.At("cast_3", p.Chest, 0.7f);
            Fx.Ring(p.transform.position, 2.4f, Skills.Gold, 0.6f, 1.6f);
            p.AddBuff(new Player.Buff
            {
                Id = "stance", Name = "Iron Stance", Left = 20f, Def = A("stance", r),
                Fx = Fx.Column(p.transform.position, 0.7f, 1.4f, Skills.Gold, 20f, p.transform, 9f, 0.16f),
            });
            yield return W(0.3f);
        }

        public static IEnumerator Breath(Player p, Monster t, int r)
        {
            p.Act("Spell_Simple_Enter", 1.2f);
            yield return W(0.3f);
            Sfx.At("cast_3", p.Chest, 0.8f);
            Fx.Ring(p.transform.position, 2.2f, Skills.Leaf, 0.7f, 0.2f);
            Fx.Burst(p.Chest, Skills.Leaf, 20, 2.5f, 0.25f, 0.9f, -0.6f);
            p.Heal(Mathf.RoundToInt(p.Stat("maxHP") * A("breath", r)));
            p.AddBuff(new Player.Buff
            {
                Id = "breath", Name = "Mending Breath", Left = 5f, Regen = 0.02f,
                Fx = Fx.Column(p.transform.position, 0.8f, 2.2f, Skills.Leaf, 5f, p.transform, 16f, 0.2f),
            });
            yield return W(0.25f);
        }

        public static IEnumerator Charge(Player p, Monster t, int r)
        {
            Vector3 from = p.transform.position;
            Vector3 dir = t.transform.position - from;
            dir.y = 0f;
            p.Act("Shield_Dash", 1.3f);
            yield return W(0.12f);
            yield return p.Dash(t.transform.position - dir.normalized * (1.3f + t.Radius), 0.25f);
            Sfx.At("hit", p.Chest, 1f);
            Fx.Streak(from, p.transform.position, Skills.Gold, 1f);
            Fx.Ring(p.transform.position, 2.8f, Skills.Gold, 0.45f);
            Fx.Burst(p.Chest + p.transform.forward, Skills.Gold, 26, 7f, 0.24f, 0.45f, 1f);
            Fx.Shake(0.15f, 0.25f);
            foreach (var m in Skills.Near(p.transform.position, 2.8f))
            {
                if (!p.Blow(m, P("charge", r)) || !m.Alive) continue;
                m.Stun(1f);
                m.Push(m.transform.position - p.transform.position, 2.5f);
            }
            yield return W(0.3f);
        }

        public static IEnumerator Thorns(Player p, Monster t, int r)
        {
            p.Act("Sword_Block", 1f);
            yield return W(0.25f);
            Sfx.At("cast", p.Chest, 0.7f);
            Fx.Ring(p.transform.position, 2f, Skills.Thorn, 0.6f, 1.5f);
            Fx.Burst(p.Chest, Skills.Thorn, 24, 5f, 0.2f, 0.5f, 0f);
            p.AddBuff(new Player.Buff
            {
                Id = "thorns", Name = "Thorn Guard", Left = 10f, Reflect = A("thorns", r), Absorb = Mathf.RoundToInt(p.Stat("maxHP") * P("thorns", r)),
                Fx = Fx.Column(p.transform.position, 0.9f, 1.2f, Skills.Thorn, 10f, p.transform, 14f, 0.15f),
            });
            yield return W(0.3f);
        }

        public static IEnumerator Cry(Player p, Monster t, int r)
        {
            p.Act("Idle_Rail_Call", 1.2f);
            yield return W(0.35f);
            Sfx.At("levelup", p.Chest, 0.6f);
            Fx.Ring(p.transform.position, 8f, Skills.Blood, 0.7f, 0.1f);
            Fx.Ring(p.transform.position, 6f, Skills.Gold, 0.55f, 0.1f);
            Fx.Shake(0.1f, 0.3f);
            p.AddBuff(new Player.Buff
            {
                Id = "cry", Name = "War Cry", Left = 15f, Atk = A("cry", r), Crit = 0.06f + 0.01f * (r - 1),
                Fx = Fx.Column(p.transform.position, 0.7f, 1.8f, Skills.Blood, 15f, p.transform, 10f, 0.16f),
            });
            foreach (var m in Skills.Near(p.transform.position, 8f)) m.Weaken(0.15f, 8f);
            yield return W(0.3f);
        }
    }
}
