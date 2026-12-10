using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The alchemy rules (pc/scripts/logic/alchemy.gd): enhancement with elixirs
    /// (+0 .. +10), magic stones and attribute stones, and the helper stones.
    /// The settings are the Godot client's own (data/alchemy.json), baked into
    /// items.json. An attempt is made on a piece lying in the bag.
    /// </summary>
    public static class Alchemy
    {
        public class Request
        {
            public string Tab = "elixir";       // elixir | magic | attr
            public int Idx = -1;                // bag slot of the piece
            public string Main = "";            // the elixir or the stone
            public List<string> Extra = new List<string>();
        }

        public class Preview
        {
            public bool Ok;
            public string Why = "", Fail = "", FailKind = "keep", Protect = "", OptLabel = "";
            public float Rate;
            public int Cur, Next, Max, RollLo, RollHi, OptNow, Cap;
        }

        public class Result
        {
            public bool Ok, Success, Destroyed;
            public string Msg = "", Tab = "", Key = "", Outcome = "", Opt = "";
            public int PlusFrom, PlusTo, Value, Total;
            public float Rate, Roll;
            public List<string> Used = new List<string>();
        }

        public static readonly string[] Tabs = { "magic", "attr", "elixir" };
        public static readonly string[] Elements = { "fire", "ice", "light", "dark", "earth" };
        static readonly string[] Groups = { "elixirs", "boosters", "magic_stones", "attribute_stones" };
        public const int MaxExtra = 3;

        public static object Cfg => J.Get(Items.Data, "alchemy");
        public static int MaxPlus => Mathf.Clamp(J.I(Cfg, "max_plus", 10), 1, 10);
        public static float ProcessTime => J.F(Cfg, "process_time", 2f);
        public static int RareFrom => J.I(Cfg, "rare_from", 7);

        public static string TabName(string tab) => tab == "magic" ? "Magic Stone" : tab == "attr" ? "Attribute Stone" : "Elixir";

        public static string TabInfo(string tab)
        {
            switch (tab)
            {
                case "magic": return "Magic stones add a lasting bonus to one piece: attack, defence, critical, hit rate, parry, HP or MP. Each stone fits only some kinds of equipment, and every stone used raises the bonus up to its limit. A stone that does not take is used up, but the item is never harmed.";
                case "attr": return "Attribute stones give a piece an element. On a weapon every hit adds fire, frost, lightning, shadow or crushing damage; on armour, shields and accessories they give resistance or defence. A piece carries one element: an Elemental Stone lets a new one replace it.";
                default: return "Elixirs raise a piece's enhancement level by one, up to +10, and every level adds to its base stats. Use the elixir for the item's kind. The higher the level, the lower the chance; a failure can keep, lower or destroy the item. Helper stones protect against these outcomes.";
            }
        }

        /// <summary>The settings of a material, and its group ("" when it is none).</summary>
        public static object Material(string k, out string group)
        {
            foreach (string g in Groups)
            {
                object m = J.Get(J.Get(Cfg, g), k);
                if (m != null)
                {
                    group = g;
                    return m;
                }
            }
            group = "";
            return null;
        }

        public static string CategoryLabel(string cat) => cat == "weapon" ? "weapons" : cat == "protector" ? "armour and shields" : cat == "accessory" ? "accessories" : cat;

        static string Cats(object list, string sep)
        {
            var o = new List<string>();
            foreach (object x in J.L(list)) o.Add(CategoryLabel(J.S(x)));
            return string.Join(sep, o.ToArray());
        }

        /// <summary>"weapon", "protector", "accessory", or "" for what alchemy cannot work on.</summary>
        public static string Category(string key)
        {
            object it = Items.Item(key);
            if (J.S(it, "kind") != "equip") return "";
            string slot = J.S(it, "slot");
            foreach (var kv in J.D(J.Get(Cfg, "categories")))
                foreach (object s in J.L(kv.Value))
                    if (J.S(s) == slot) return kv.Key;
            return "";
        }

        public static Stack Piece(int idx)
        {
            if (idx < 0 || idx >= Items.Bag.Length) return null;
            var e = Items.Bag[idx];
            return e != null && Category(e.Key) != "" ? e : null;
        }

        static object Boost(string k) => J.Get(J.Get(Cfg, "boosters"), k);

        /// <summary>The helper stones a tab accepts.</summary>
        public static List<string> HelpersFor(string tab)
        {
            var o = new List<string>();
            foreach (var kv in J.D(J.Get(Cfg, "boosters")))
            {
                string t = J.S(kv.Value, "tab");
                if (t == tab || (J.S(kv.Value, "effect") == "advanced" && (tab == "magic" || tab == "attr"))) o.Add(kv.Key);
            }
            return o;
        }

        /// <summary>The main materials a tab accepts.</summary>
        public static List<string> MainsFor(string tab)
        {
            string g = tab == "elixir" ? "elixirs" : tab == "magic" ? "magic_stones" : tab == "attr" ? "attribute_stones" : "";
            return new List<string>(J.D(J.Get(Cfg, g)).Keys);
        }

        /// <summary>Which tab a material belongs in as its main ingredient ("" for helpers and others).</summary>
        public static string TabOfMain(string k)
        {
            foreach (string t in Tabs)
                if (MainsFor(t).Contains(k)) return t;
            return "";
        }

        static Dictionary<string, object> Effects(List<string> extra)
        {
            var fx = new Dictionary<string, object>();
            foreach (string k in extra)
            {
                object b = Boost(k);
                if (b != null) fx[J.S(b, "effect")] = b;
            }
            return fx;
        }

        /// <summary>The element an attribute stone has already put on a piece ("" = none).</summary>
        public static string ElementOf(Dictionary<string, int> opts)
        {
            if (opts == null) return "";
            foreach (string el in Elements)
                if (opts.ContainsKey("el_" + el) || opts.ContainsKey("res_" + el)) return el;
            if (opts.ContainsKey("mres")) return "dark";
            if (opts.ContainsKey("eres")) return "earth";
            return "";
        }

        static string AttrSide(string cat) => cat == "weapon" ? "weapon" : "armor";
        static int Opt(Dictionary<string, int> opts, string o) => opts != null && opts.TryGetValue(o, out int v) ? v : 0;

        /// <summary>The stone's settings for the piece's kind: opt, label, roll, cap, chance.</summary>
        static object Stone(string tab, string k, string cat, out float chance)
        {
            if (tab == "magic")
            {
                object ms = J.Get(J.Get(Cfg, "magic_stones"), k);
                chance = J.F(ms, "chance", 100f);
                return ms;
            }
            object at = J.Get(J.Get(Cfg, "attribute_stones"), k);
            chance = J.F(at, "chance", 100f);
            return J.Get(at, AttrSide(cat));
        }

        // ------------------------------------------------------------ checking

        /// <summary>"" if the request can be attempted, otherwise why not.</summary>
        public static string Check(Request req)
        {
            if (System.Array.IndexOf(Tabs, req.Tab) < 0) return "Choose Magic Stone, Attribute Stone or Elixir.";
            var e = Piece(req.Idx);
            if (e == null) return "Place a weapon, armour, shield or accessory in the item slot.";
            string cat = Category(e.Key);
            if (req.Main == "") return "Place " + (req.Tab == "elixir" ? "an elixir" : req.Tab == "magic" ? "a magic stone" : "an attribute stone") + " in the material slot.";
            if (!MainsFor(req.Tab).Contains(req.Main)) return "That material does not belong in this tab.";
            int plus = e.Plus;
            if (req.Tab == "elixir")
            {
                object el = J.Get(J.Get(Cfg, "elixirs"), req.Main);
                if (J.S(el, "category") != cat) return J.S(el, "name") + " only works on " + CategoryLabel(J.S(el, "category")) + ".";
                if (plus >= MaxPlus) return "+" + MaxPlus + " is the highest enhancement level.";
            }
            else if (req.Tab == "magic")
            {
                object ms = J.Get(J.Get(Cfg, "magic_stones"), req.Main);
                bool fits = false;
                foreach (object f in J.L(J.Get(ms, "fits"))) fits |= J.S(f) == cat;
                if (!fits) return J.S(ms, "name") + " only works on " + Cats(J.Get(ms, "fits"), " or ") + ".";
                if (Opt(e.Opts, J.S(ms, "opt")) >= J.I(ms, "cap")) return "This piece already has the most " + J.S(ms, "name").Replace(" Stone", "").ToLowerInvariant() + " it can hold.";
            }
            else
            {
                object at = J.Get(J.Get(Cfg, "attribute_stones"), req.Main);
                object side = J.Get(at, AttrSide(cat));
                string have = ElementOf(e.Opts);
                if (have != "" && have != J.S(at, "element") && !req.Extra.Contains("elemental_stone"))
                    return "This piece already carries " + char.ToUpperInvariant(have[0]) + have.Substring(1) + ". An Elemental Stone lets a new element replace it.";
                if (Opt(e.Opts, J.S(side, "opt")) >= J.I(side, "cap")) return "This piece already holds as much of this element as it can.";
            }
            var seen = new HashSet<string>();
            var helpers = HelpersFor(req.Tab);
            foreach (string k in req.Extra)
            {
                if (!seen.Add(k)) return "Each helper material can be used once per attempt.";
                if (!helpers.Contains(k)) return Items.Name(k) + " cannot be used here.";
                object b = Boost(k);
                if (J.S(b, "effect") == "protect" && req.Tab == "elixir" && plus + 1 > J.I(b, "max_target", 10))
                    return J.S(b, "name") + " only protects attempts up to +" + J.I(b, "max_target", 10) + ".";
                if (J.S(b, "effect") == "overwrite" && ElementOf(e.Opts) == "") return "The Elemental Stone is only needed when the piece already has an element.";
            }
            if (Items.Count(req.Main) < 1) return "You have no " + Items.Name(req.Main) + ".";
            foreach (string k in req.Extra)
                if (Items.Count(k) < 1) return "You have no " + Items.Name(k) + ".";
            return "";
        }

        static float RateFor(int target) => J.F(J.Get(Cfg, "rates"), target.ToString());

        /// <summary>What a failed enhancement to `target` does, after the helpers: keep, drop (levels) or destroy.</summary>
        public static string FailOutcome(int target, Dictionary<string, object> fx, out int levels)
        {
            string outcome = "keep";
            levels = 0;
            foreach (object r in J.L(J.Get(Cfg, "failure")))
            {
                if (target > J.I(r, "max_target")) continue;
                outcome = J.S(r, "outcome", "keep");
                levels = J.I(r, "levels");
                break;
            }
            object fb = J.Get(Cfg, "destroy_fallback");
            if (outcome == "destroy" && !J.B(Cfg, "destroy_enabled"))
            {
                outcome = J.S(fb, "outcome", "drop");
                levels = J.I(fb, "levels", 3);
            }
            if (fx.ContainsKey("protect") && target <= J.I(fx["protect"], "max_target", 7))
            {
                levels = 0;
                return "keep";
            }
            if (outcome == "destroy" && fx.ContainsKey("no_destroy"))
            {
                outcome = "drop";
                levels = J.I(fb, "levels", 3);
            }
            if (outcome == "drop" && fx.ContainsKey("no_drop"))
            {
                outcome = "keep";
                levels = 0;
            }
            return outcome;
        }

        static string FailText(string outcome, int levels, int plus)
        {
            if (outcome == "drop") return "On failure: the item drops to +" + Mathf.Max(0, plus - levels) + ".";
            if (outcome == "destroy") return "On failure: the item is DESTROYED.";
            return "On failure: the item keeps +" + plus + ".";
        }

        /// <summary>Everything the window shows before the attempt.</summary>
        public static Preview Look(Request req)
        {
            string why = Check(req);
            var o = new Preview { Ok = why == "", Why = why, Max = MaxPlus };
            var e = Piece(req.Idx);
            if (e == null) return o;
            o.Cur = e.Plus;
            o.Next = Mathf.Min(e.Plus + 1, MaxPlus);
            var fx = Effects(req.Extra);
            if (req.Tab == "elixir")
            {
                float rate = RateFor(e.Plus + 1);
                if (fx.ContainsKey("luck")) rate += J.F(fx["luck"], "value");
                o.Rate = Mathf.Clamp(rate, 0f, 100f);
                o.FailKind = FailOutcome(e.Plus + 1, fx, out int levels);
                o.Fail = FailText(o.FailKind, levels, e.Plus);
                var p = new List<string>();
                if (fx.ContainsKey("protect")) p.Add("Protection Stone: no loss of level and no destruction (up to +" + J.I(fx["protect"], "max_target", 7) + ").");
                if (fx.ContainsKey("no_destroy")) p.Add("Immortal Stone: the item cannot be destroyed.");
                if (fx.ContainsKey("no_drop")) p.Add("Astral Stone: the item keeps its level.");
                if (fx.ContainsKey("refund")) p.Add("Enhancement Stabilizer: the elixir is kept if the attempt fails.");
                if (fx.ContainsKey("luck")) p.Add("Lucky Stone: +" + J.I(fx["luck"], "value") + "% success chance.");
                o.Protect = string.Join("\n", p.ToArray());
            }
            else if (MainsFor(req.Tab).Contains(req.Main))
            {
                object d = Stone(req.Tab, req.Main, Category(e.Key), out float chance);
                o.Rate = fx.ContainsKey("advanced") ? 100f : chance;
                var roll = J.L(J.Get(d, "roll"));
                o.RollLo = roll.Count > 0 ? J.I(roll[0]) : 0;
                o.RollHi = roll.Count > 1 ? J.I(roll[1]) : o.RollLo;
                if (fx.ContainsKey("advanced")) o.RollLo = Mathf.CeilToInt((o.RollLo + o.RollHi) / 2f);
                o.OptLabel = J.S(d, "label");
                o.OptNow = Opt(e.Opts, J.S(d, "opt"));
                o.Cap = J.I(d, "cap");
                o.Fail = "On failure only the stone is used up; the item is not harmed.";
                if (fx.ContainsKey("advanced")) o.Protect = "Advanced Alchemy Stone: the stone always takes, from the upper half of its range.";
                if (fx.ContainsKey("overwrite")) o.Protect += (o.Protect != "" ? "\n" : "") + "Elemental Stone: the old element is removed first.";
            }
            return o;
        }

        // ------------------------------------------------------------ resolving

        static bool Take(string k, int skip)
        {
            for (int i = 0; i < Items.Bag.Length; i++)
            {
                var e = Items.Bag[i];
                if (i == skip || e == null || e.Key != k || e.N <= 0) continue;
                Items.RemoveOne(i);
                return true;
            }
            return false;
        }

        /// <summary>
        /// Carry out the request with two rolls in 0..1 (success, then the value a
        /// stone adds). Checks again, takes the materials and changes the piece.
        /// Nothing is changed when Ok is false.
        /// </summary>
        public static Result Resolve(Request req, float r0, float r1)
        {
            string why = Check(req);
            if (why != "") return new Result { Ok = false, Msg = why };
            var pv = Look(req);
            var e = Items.Bag[req.Idx];
            string name = Items.Name(e.Key), cat = Category(e.Key);
            var fx = Effects(req.Extra);
            r0 = Mathf.Clamp(r0, 0f, 0.999999f);
            r1 = Mathf.Clamp(r1, 0f, 0.999999f);
            bool success = r0 * 100f < pv.Rate;
            var res = new Result { Ok = true, Success = success, Tab = req.Tab, Key = e.Key, Rate = pv.Rate, Roll = Mathf.Round(r0 * 10000f) / 100f, PlusFrom = e.Plus };
            // materials: the main one (kept by the stabilizer on a failed enhancement), then every helper
            if (success || req.Tab != "elixir" || !fx.ContainsKey("refund"))
            {
                int n = req.Tab == "elixir" ? Mathf.Max(1, J.I(Cfg, "elixir_consume", 1)) : 1;
                for (int i = 0; i < n; i++) res.Used.Add(req.Main);
            }
            res.Used.AddRange(req.Extra);
            foreach (string k in res.Used)
                if (!Take(k, req.Idx)) return new Result { Ok = false, Msg = "Materials are missing." };
            Items.Version++;
            int plus = e.Plus;
            if (req.Tab == "elixir")
            {
                if (success)
                {
                    plus = Mathf.Min(plus + 1, MaxPlus);
                    res.Msg = "Success! " + name + " is now +" + plus + ".";
                }
                else
                {
                    res.Outcome = FailOutcome(plus + 1, fx, out int levels);
                    if (res.Outcome == "drop")
                    {
                        plus = Mathf.Max(0, plus - levels);
                        res.Msg = "The enhancement failed. " + name + " fell to +" + plus + ".";
                    }
                    else if (res.Outcome == "destroy")
                    {
                        Items.Bag[req.Idx] = null;
                        res.Destroyed = true;
                        res.Msg = "The enhancement failed and " + name + " +" + res.PlusFrom + " shattered.";
                        return res;
                    }
                    else res.Msg = "The enhancement failed. " + name + " keeps +" + plus + ".";
                }
                e.Plus = plus;
                res.PlusTo = plus;
                return res;
            }
            // a magic or an attribute stone
            res.PlusTo = plus;
            object d = Stone(req.Tab, req.Main, cat, out float _);
            if (!success)
            {
                res.Msg = "The " + Items.Name(req.Main) + " did not take. The item is unharmed.";
                return res;
            }
            var opts = e.Opts != null ? new Dictionary<string, int>(e.Opts) : new Dictionary<string, int>();
            if (req.Tab == "attr" && fx.ContainsKey("overwrite"))
                foreach (string k in new List<string>(opts.Keys))
                    if (k.StartsWith("el_") || k.StartsWith("res_") || k == "mres" || k == "eres") opts.Remove(k);
            int v = pv.RollLo + Mathf.FloorToInt(r1 * (pv.RollHi - pv.RollLo + 1));
            string o = J.S(d, "opt");
            int before = Opt(opts, o);
            opts[o] = Mathf.Min(J.I(d, "cap"), before + v);
            e.Opts = opts;
            res.Opt = o;
            res.Value = opts[o] - before;
            res.Total = opts[o];
            res.Msg = "Success! " + name + ": " + J.S(d, "label").Replace("{v}", res.Total.ToString()) + ".";
            return res;
        }

        // ------------------------------------------------------------ the stats

        /// <summary>Add the enhancement and the stones of one worn piece to the equipment's sums.</summary>
        public static void PieceBonus(Dictionary<string, float> b, Dictionary<string, object> stats, int plus, Dictionary<string, int> opts)
        {
            float Base(string k) => stats.TryGetValue(k, out object v) ? J.F(v) : 0f;
            void Add(string k, float v) => b[k] = (b.TryGetValue(k, out float old) ? old : 0f) + v;
            if (plus > 0)
            {
                float f = J.F(Cfg, "plus_stat_pct", 8f) * Mathf.Clamp(plus, 0, 10) / 100f;
                foreach (string k in new[] { "atk", "def", "pdef", "mdef", "hp", "mp" })
                    if (stats.ContainsKey(k)) Add(k, Mathf.Round(Base(k) * f));
            }
            if (opts == null) return;
            foreach (var kv in opts)
            {
                float v = kv.Value;
                switch (kv.Key)
                {
                    case "patk_pct": Add("atk", Mathf.Round(Base("atk") * v / 100f)); break;
                    case "pdef_pct": Add("def", Mathf.Round((Base("def") + Base("pdef")) * v / 100f)); break;
                    case "mdef_pct": Add("mdef", Mathf.Round(Base("mdef") * v / 100f)); break;
                    case "crit": Add("crit", v / 100f); break;
                    default: Add(kv.Key, v); break;     // matk, hit, parry, hp, mp, el_*, res_*, mres, eres
                }
            }
        }

        /// <summary>The label of an option key ("" when it is unknown).</summary>
        public static string OptLabel(string o)
        {
            foreach (var kv in J.D(J.Get(Cfg, "magic_stones")))
                if (J.S(kv.Value, "opt") == o) return J.S(kv.Value, "label");
            foreach (var kv in J.D(J.Get(Cfg, "attribute_stones")))
                foreach (string side in new[] { "weapon", "armor" })
                    if (J.S(J.Get(kv.Value, side), "opt") == o) return J.S(J.Get(kv.Value, side), "label");
            return "";
        }

        /// <summary>The highest value an option key can reach (0 when it is unknown).</summary>
        public static int OptCap(string o)
        {
            foreach (var kv in J.D(J.Get(Cfg, "magic_stones")))
                if (J.S(kv.Value, "opt") == o) return J.I(kv.Value, "cap");
            foreach (var kv in J.D(J.Get(Cfg, "attribute_stones")))
                foreach (string side in new[] { "weapon", "armor" })
                    if (J.S(J.Get(kv.Value, side), "opt") == o) return J.I(J.Get(kv.Value, side), "cap");
            return 0;
        }

        /// <summary>Extra tooltip lines of a piece: its enhancement and its stones.</summary>
        public static List<string> TooltipLines(int plus, Dictionary<string, int> opts)
        {
            var o = new List<string>();
            if (plus > 0) o.Add("Enhancement +" + plus + ": base stats +" + Mathf.RoundToInt(J.F(Cfg, "plus_stat_pct", 8f) * plus) + "%");
            if (opts != null)
                foreach (var kv in opts)
                {
                    string l = OptLabel(kv.Key);
                    if (l != "") o.Add("◆ " + l.Replace("{v}", kv.Value.ToString()));
                }
            return o;
        }

        public static Color ElementColour(string el)
        {
            switch (el)
            {
                case "fire": return new Color(1f, 0.45f, 0.15f);
                case "ice": return new Color(0.45f, 0.82f, 1f);
                case "light": return new Color(1f, 0.95f, 0.45f);
                case "dark": return new Color(0.7f, 0.4f, 1f);
                default: return new Color(0.8f, 0.65f, 0.4f);
            }
        }
    }
}
