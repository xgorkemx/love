using UnityEngine;

namespace Jade
{
    /// <summary>The combat numbers of the game (pc/scripts/logic/rules.gd), unchanged.</summary>
    public static class Rules
    {
        public struct Stats
        {
            public int MaxHp, Atk, Def, Hit, Parry;
        }

        public struct Blow
        {
            public bool Hit, Crit;
            public float Raw;
        }

        public static Stats MonsterStats(object def, int level)
        {
            object curve = J.Get(def, "curve");
            float l = level - 1;
            return new Stats
            {
                MaxHp = Mathf.RoundToInt((60f + 22f * l + 0.25f * l * l) * J.F(curve, "hp", 1f)),
                Atk = Mathf.RoundToInt((10f + 4f * l + 0.07f * l * l) * J.F(curve, "atk", 1f)),
                Def = Mathf.RoundToInt((4f + 1.3f * l) * J.F(curve, "def", 1f)),
                Hit = 10 + 3 * level,
                Parry = 6 + 2 * level,
            };
        }

        public const float CritBase = 1.75f;
        /// <summary>No luck at all: every blow lands at its mean and none is critical (the test walk compares exact numbers).</summary>
        public static bool Steady;

        /// <summary>The spread of a blow round its mean (0.9 to 1.1).</summary>
        public static float Spread() => Steady ? 1f : Random.Range(0.9f, 1.1f);
        public static bool Chance(float p) => !Steady && p > 0f && Random.value < p;

        public static Blow RollDamage(float atk, float hit, float parry, int levelDiff, float mult = 1f, float critChance = 0.08f)
        {
            if (Steady) return new Blow { Hit = true, Crit = critChance >= 1f, Raw = Mathf.Max(1f, atk * mult * (critChance >= 1f ? CritBase : 1f)) };
            float chance = Mathf.Clamp(0.88f + (hit - parry) * 0.004f + levelDiff * 0.01f, 0.55f, 0.99f);
            if (Random.value > chance) return new Blow { Hit = false };
            bool crit = Random.value < critChance;
            float raw = atk * mult * Random.Range(0.9f, 1.1f);
            if (crit) raw *= 1.75f;
            return new Blow { Hit = true, Crit = crit, Raw = Mathf.Max(1f, raw) };
        }

        public static int Mitigate(float raw, float armour, int levelDiff)
        {
            float v = raw * 100f / (100f + armour * 1.6f) * (1f + Mathf.Clamp(levelDiff, -10, 10) * 0.02f);
            return Mathf.Max(1, Mathf.RoundToInt(v));
        }

        public static int ExpForKill(float baseExp, int playerLevel, int monsterLevel)
        {
            int diff = monsterLevel - playerLevel;
            float k = diff >= 0 ? 1f + Mathf.Min(diff, 8) * 0.1f : Mathf.Max(0.02f, 1f + diff * 0.15f);
            return Mathf.Max(1, Mathf.RoundToInt(baseExp * k * (1f + monsterLevel * 0.08f)));
        }
    }
}
