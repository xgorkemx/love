using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// How one of the townspeople looks, in the Unity client's own designs
    /// (Looks): a body, a skin, hair and eyes of their own, one of the outfits
    /// in a dye, pieces of an armour set over it for those whose trade asks
    /// for it, or a costume. Guards, shopkeepers and the people of the two
    /// cities are designed by what they do; the crowd is drawn by lot, the
    /// same lot every time.
    /// </summary>
    public class Folk
    {
        public int Gender, Skin = 1, Hair, HairColour = 1, Eyes, Headwear, Outfit, Dye;
        public bool Beard;
        public int Preset = -1;          // a preset face and build (Physique), -1 the plain body
        public string Armour = "";       // "armor/1": pieces of this set over the outfit
        public string Slots = "";        // the slots it is worn in: "head,chest,shoulders,hands,legs,feet"
        public Dictionary<string, string> Wear = new Dictionary<string, string>();   // a player: the set of each worn piece, slot -> "protector/0"
        public string Costume = "";      // a costume theme, outfit and headpiece
        public string Pieces = "dress,hat";   // the pieces of it that are worn ("att" is the companion piece)
        public string Role = "crowd";

        const string All = "head,chest,shoulders,hands,legs,feet";

        /// <summary>The design of person `index` of the world file.</summary>
        public static Folk For(object person, int index)
        {
            var rng = new System.Random(index * 7919 + 13);
            object look = LookOf(person);
            string name = J.S(person, "name"), shop = J.S(person, "shop"), id = J.S(person, "npc_id");
            var at = J.L(J.Get(person, "p"));
            bool second = at.Count > 0 && J.F(at[0]) > 600f;         // the western city
            if (shop.StartsWith("c_")) shop = shop.Substring(2);      // its merchants keep shops of their own (c_armorer, ...)
            var f = new Folk();
            f.Gender = look != null ? (J.S(look, "gender", "male") == "female" ? 1 : 0) : (name.Contains("Lan Yue") || name.Contains("Leyla") ? 1 : 0);
            // a face of their own
            int[] skins = { 0, 1, 1, 1, 2, 2, 2, 3, 3, 4, 5 };
            f.Skin = skins[rng.Next(skins.Length)];
            if (second && rng.Next(3) == 0) f.Skin = Mathf.Min(f.Skin + 1, 5);
            f.Hair = rng.Next(Looks.HairsOf(f.Gender).Length);
            int[] hairs = { 0, 0, 0, 1, 1, 1, 2, 2, 3, 4, 5 };
            f.HairColour = hairs[rng.Next(hairs.Length)];
            f.Eyes = rng.Next(4);
            f.Beard = f.Gender == 0 && rng.Next(3) == 0;
            f.Outfit = rng.Next(Looks.OutfitsOf(f.Gender).Length);
            f.Dye = rng.Next(4) == 0 ? 0 : 1 + rng.Next(Looks.Dyes.Length - 1);
            f.Headwear = rng.Next(4) == 0 ? 1 + rng.Next(Looks.HeadwearsOf(f.Gender).Length - 1) : 0;

            if (id == "guard")
            {
                f.Role = "guard";
                f.Gender = 0;
                f.Armour = "armor/1";
                f.Slots = All;
                f.Outfit = 0;
                f.Dye = 2;
            }
            else if (name == "Janissary")
            {
                f.Role = "guard";
                f.Gender = 0;
                f.Armour = "armor/2";
                f.Slots = All;
                f.Outfit = 3;
                f.Dye = 2;
                f.Beard = rng.Next(2) == 0;
            }
            else if (id == "governor")
            {
                f.Role = "governor";
                f.Armour = "garment/2";
                f.Slots = "chest,legs,feet";
                f.Headwear = 2;
                f.Hair = 1;
                f.HairColour = 5;
                f.Beard = true;
                f.Skin = 2;
            }
            else if (J.S(person, "teleport") != "")
            {
                f.Role = "teleporter";
                f.Costume = "wizard";
                f.HairColour = f.Gender == 0 ? 5 : 0;
            }
            else if (shop == "armorer")
            {
                f.Role = "armorer";
                f.Gender = 0;
                f.Outfit = second ? 3 : 0;
                f.Dye = second ? 6 : 1;
                f.Armour = second ? "armor/4" : "protector/1";       // Constantinople's armourer shows his own Cataphract scale
                f.Slots = second ? "chest,shoulders,hands" : "chest,hands";
                f.Headwear = 1;
                f.Hair = 2;
                f.Beard = second;
            }
            else if (shop == "weaponsmith")
            {
                f.Role = "weaponsmith";
                f.Gender = 0;
                f.Outfit = 2;                    // bare-chested at the forge
                f.Dye = second ? 6 : 0;
                f.Armour = second ? "armor/0" : "protector/0";
                f.Slots = "hands,feet";
                f.Headwear = 0;
                f.Hair = second ? 2 : 3;
                f.Beard = true;
                f.Skin = second ? 3 : 2;
            }
            else if (shop == "jeweller")
            {
                f.Role = "jeweller";
                f.Gender = 1;
                f.Outfit = second ? 1 : 2;
                f.Dye = second ? 5 : 0;
                f.Headwear = 1;                  // the hair ornament
                f.Hair = second ? 1 : 0;
                f.HairColour = 0;
                f.Skin = second ? 2 : 0;
            }
            else if (shop == "apothecary")
            {
                f.Role = "apothecary";
                f.Outfit = f.Gender == 1 ? (second ? 4 : 3) : 1;
                f.Dye = 4;
                f.Headwear = 0;
            }
            else if (shop == "alchemist")
            {
                f.Role = "alchemist";
                f.Outfit = second ? 0 : 2;
                f.Dye = second ? 6 : 2;
                f.Armour = second ? "protector/1" : "protector/0";
                f.Slots = "hands,feet";
                f.Beard = true;
                f.Headwear = second ? 1 : 0;
            }
            else if (id == "merchant")
            {
                f.Role = "merchant";
                f.Outfit = f.Gender == 1 ? 3 : 4;
                f.Dye = 3;
                f.Headwear = f.Gender == 1 ? 1 : 0;
            }
            else if (name == "Scribe") { f.Outfit = f.Gender == 0 ? 1 : 2; f.Dye = 6; f.Headwear = 0; }
            else if (name == "Pilgrim") { f.Outfit = f.Gender == 0 ? 4 : 2; f.Dye = 7; f.Headwear = Looks.HeadwearsOf(f.Gender).Length - 1; }
            else if (name.Contains("Porter") || name.Contains("Carrier")) { f.Outfit = f.Gender == 0 ? 2 : 0; f.Headwear = f.Gender == 0 ? 1 : 0; }
            else if (name != "") f.Role = "trader";
            else if (look != null && HasPart(look, "A_"))
            {
                f.Role = "guard";
                f.Armour = "armor/0";
                f.Slots = All;
            }
            else if (look != null && HasPart(look, "X_"))
            {
                // the ones in their feast-day best
                f.Role = "reveller";
                f.Costume = Looks.Themes[rng.Next(Looks.Themes.Length)].Key;
            }
            if (f.Gender == 1) f.Beard = false;
            f.Hair = Mathf.Min(f.Hair, Looks.HairsOf(f.Gender).Length - 1);
            f.Outfit = Mathf.Min(f.Outfit, Looks.OutfitsOf(f.Gender).Length - 1);
            f.Headwear = Mathf.Min(f.Headwear, Looks.HeadwearsOf(f.Gender).Length - 1);
            return f;
        }

        static object LookOf(object person)
        {
            var looks = J.L(J.Get(G.World, "looks"));
            int id = J.I(person, "look", -1);
            return id >= 0 && id < looks.Count ? looks[id] : null;
        }

        static bool HasPart(object look, string prefix)
        {
            foreach (var kv in J.D(J.Get(look, "parts"))) if (kv.Key.StartsWith(prefix)) return true;
            return false;
        }

        /// <summary>What the person holds: what they hold in the world file, and a smith's own blade for the weaponsmiths.</summary>
        static List<object> HeldOf(object person)
        {
            object look = LookOf(person);
            if (look != null) return J.L(J.Get(look, "held"));
            if (!J.S(person, "shop").EndsWith("weaponsmith")) return new List<object>();
            foreach (object l in J.L(J.Get(G.World, "looks")))
            {
                var held = J.L(J.Get(l, "held"));
                if (held.Count == 1 && J.S(held[0], "m").Contains("longsword")) return held;
            }
            return new List<object>();
        }

        /// <summary>A player as the server describes one: body, face, clothes, and the armour set of what is worn.</summary>
        public static Folk FromLook(object look)
        {
            var f = new Folk { Role = "player" };
            f.Gender = J.S(look, "gender") == "female" ? 1 : 0;
            f.Skin = Mathf.Clamp(J.I(look, "skin"), 0, Looks.Skins.Length - 1);
            f.Hair = Mathf.Clamp(J.I(look, "hair"), 0, Looks.HairsOf(f.Gender).Length - 1);
            f.HairColour = Mathf.Clamp(J.I(look, "hairColor"), 0, Looks.HairColours.Length - 1);
            f.Outfit = Mathf.Clamp(J.I(look, "outfit"), 0, Looks.OutfitsOf(f.Gender).Length - 1);
            f.Preset = Mathf.Clamp(J.I(look, "preset", -1), -1, Physique.Count(f.Gender) - 1);
            f.Dye = 0;
            f.Headwear = 0;
            // every piece in its own kind, as the character wears it in the world
            var slots = new List<string>();
            foreach (string slot in All.Split(','))
            {
                string set = Wardrobe.SetOf(J.S(J.Get(look, "equip"), slot));
                if (set == "" || !Looks.Armours.ContainsKey(set)) continue;
                f.Wear[slot] = set;
                if (slot == "chest" || f.Armour == "") f.Armour = set;
                slots.Add(slot);
            }
            f.Slots = string.Join(",", slots.ToArray());
            return f;
        }

        /// <summary>
        /// The model of a worn weapon or shield: the item's own, or the plain
        /// one of its class (a jian and a round shield in the east, a longsword
        /// and a kite shield in the west, a bow for the archers).
        /// </summary>
        public static string ArmOf(string itemKey, string arch, bool shield)
        {
            object data = Wardrobe.Data;
            object item = !string.IsNullOrEmpty(itemKey) && Items.Has(itemKey) ? Items.Item(itemKey) : null;
            string own = J.S(item, "model");
            if (own != "") return own;
            object models = J.Get(data, "models");
            if (shield) return arch == "western" && J.Has(models, "shop/shield_kite_1") ? "shop/shield_kite_1" : J.S(data, "default_shield", "shield_round");
            var cls = J.L(J.Get(item, "cls"));
            string c = cls.Count == 1 ? J.S(cls[0]) : arch;
            if (c == "western" && J.Has(models, "shop/sword_1")) return "shop/sword_1";
            if (c == "archer" && J.Has(models, "shop/bow_1")) return "shop/bow_1";
            return J.S(data, "default_weapon", "jian");
        }

        /// <summary>
        /// Put the weapon and the shield of a look in the hands of a built body
        /// (a design not yet made holds the arms its class starts with).
        /// Returns how many pieces are held.
        /// </summary>
        public static int Arm(GameObject body, object look)
        {
            object data = Wardrobe.Data;
            if (body == null || data == null) return 0;
            string arch = J.S(look, "archetype", "eastern");
            object equip = J.Get(look, "equip"), plus = J.Get(look, "equip_plus");
            bool design = equip == null;
            string wk = J.S(equip, "weapon"), sk = J.S(equip, "shield");
            string wm = wk != "" || design ? ArmOf(wk, arch, false) : "";
            string sm = sk != "" || (design && arch != "archer") ? ArmOf(sk, arch, true) : "";
            bool bow = J.S(J.Get(J.Get(data, "models"), wm), "kind") == "bow";
            if (bow) sm = "";
            Transform right = AvatarView.Find(body.transform, "hand_r"), left = AvatarView.Find(body.transform, "hand_l");
            int held = 0;
            Transform main = bow ? left : right;
            if (wm != "" && main != null && Wardrobe.Piece(wm, J.I(plus, "weapon"), main, true) != null) held++;
            if (sm != "" && left != null && Wardrobe.Piece(sm, J.I(plus, "shield"), left, true) != null) held++;
            return held;
        }

        /// <summary>A player's worn pieces in a line: "chest=garment/0,feet=garment/0".</summary>
        public string Worn
        {
            get
            {
                var sb = new System.Text.StringBuilder();
                foreach (string slot in All.Split(','))
                    if (Wear.TryGetValue(slot, out string set)) sb.Append(sb.Length > 0 ? "," : "").Append(slot).Append('=').Append(set);
                return sb.ToString();
            }
        }

        public string Describe()
        {
            string wear = Costume != "" ? "costume " + Costume : Looks.OutfitsOf(Gender)[Outfit].Name + (Wear.Count > 0 ? " + " + Worn : Armour != "" ? " + " + Armour + " (" + Slots + ")" : "");
            return Role + ", " + Looks.Genders[Gender] + ", " + Looks.Skins[Skin].Name + ", " + wear;
        }

        /// <summary>The person's body under `parent`, dressed, with what they hold and an animation player.</summary>
        public static GameObject Build(Folk f, object person, Transform parent, out AnimPlayer anim, out int surfaces)
        {
            anim = null;
            surfaces = 0;
            var prefab = G.Prefab("characters/body_" + Looks.Genders[f.Gender] + ".gltf");
            if (prefab == null) return null;
            var body = new GameObject("Body");
            body.transform.SetParent(parent, false);
            var armature = Object.Instantiate(prefab, body.transform, false);
            armature.name = "Armature";              // the clips address bones as "Armature/root/..."
            armature.transform.localPosition = Vector3.zero;
            armature.transform.localRotation = Quaternion.identity;
            surfaces = Dress(body, f);
            Physique.Apply(body, f.Gender, f.Preset);
            // the long hair is one mesh for both bodies, made for the woman's head: the man's skull stands higher
            if (f.Gender == 0 && Looks.HairsOf(0)[f.Hair].Hex == "Hair_Long") Lift(body.transform, "Hair_Long", new Vector3(0f, 0.043f, 0.004f));

            foreach (object h in HeldOf(person))
            {
                Transform bone = AvatarView.Find(body.transform, J.S(h, "bone"));
                var item = G.Prefab(J.S(h, "m"));
                if (bone == null || item == null) continue;
                var go = Object.Instantiate(item, bone, false);
                go.transform.localPosition = G.P(J.Get(h, "p"));
                go.transform.localRotation = G.Q(J.Get(h, "q"));
                go.transform.localScale = G.Scale(J.Get(h, "s"));
            }
            anim = body.AddComponent<AnimPlayer>();
            anim.Setup(AvatarView.HumanClips());
            return body;
        }

        /// <summary>
        /// Show and colour the parts of a built body for a design (again, when
        /// the design has changed: the Item Mall's figures change their costume
        /// piece by piece). Returns the number of surfaces made.
        /// </summary>
        public static int Dress(GameObject body, Folk f)
        {
            int surfaces = 0;
            var plain = body.GetComponent<FolkPlain>();
            if (plain == null)
            {
                plain = body.AddComponent<FolkPlain>();
                foreach (var r in body.GetComponentsInChildren<Renderer>(true)) plain.Of[r] = r.sharedMaterials;
            }
            object data = Wardrobe.Data;
            bool male = f.Gender == 0;
            var worn = new Dictionary<string, string>();            // slot -> set
            if (f.Armour != "" && Looks.Armours.ContainsKey(f.Armour))
                foreach (string slot in f.Slots.Split(',')) if (slot != "") worn[slot] = f.Armour;
            foreach (var kv in f.Wear) worn[kv.Key] = kv.Value;
            bool player = f.Role == "player";
            string dress = f.Costume != "" && f.Pieces.Contains("dress") ? "X_" + (male ? "m" : "f") + "_dress_" + f.Costume : "";
            string hat = f.Costume != "" && f.Pieces.Contains("hat") ? "X_" + (male ? "m" : "f") + "_hat_" + f.Costume : "";
            string extra = f.Costume != "" && f.Pieces.Contains("att") ? "X_" + (male ? "m" : "f") + "_att_" + f.Costume : "";
            if (dress != "" && !Looks.CostumeExists(dress)) dress = "";
            if (hat != "" && !Looks.CostumeExists(hat)) hat = "";
            if (extra != "" && !Looks.CostumeExists(extra)) extra = "";
            if (dress != "") worn.Clear();
            bool helmet = worn.ContainsKey("head") || hat != "";
            bool hideHair = worn.ContainsKey("head") || (hat != "" && !Looks.CostumeFlag(hat, 'h'));
            bool hideBeard = hat != "" && Looks.CostumeFlag(hat, 'f');

            var covered = new HashSet<string>();
            var cloth = new Dictionary<string, string[]>();
            if (dress == "")
                foreach (var kv in Looks.OutfitsOf(f.Gender)[f.Outfit].Parts)
                {
                    if (player && Wardrobe.GearLike(kv.Key)) continue;
                    if (Looks.Zone.TryGetValue(kv.Key, out string zone) && worn.ContainsKey(zone)) continue;
                    cloth[kv.Key] = kv.Value;
                    if (Looks.Covers.TryGetValue(kv.Key, out string cv)) foreach (string r in cv.Split(',')) covered.Add(r);
                }
            bool strawHat = false;
            var head = Looks.HeadwearsOf(f.Gender)[f.Headwear];
            if (!helmet && head[1] != "")
                foreach (string p in head[1].Split('|'))
                {
                    cloth[p] = head[2].Split(',');
                    strawHat |= p == "East_StrawHat";
                }
            foreach (string r in Looks.CostumeCovers(dress)) covered.Add(r);
            foreach (var kv in worn)
                foreach (object r in J.L(J.Get(J.Get(J.Get(data, "covers"), kv.Key), kv.Value.Split('/')[0])))
                    covered.Add(J.S(r));
            string hair = Looks.HairsOf(f.Gender)[f.Hair].Hex;
            // the preset's face: its facial hair, and its face and eye textures
            string facial = male ? Physique.FacialHair(f.Gender, f.Preset) : "";
            Texture faceTex = Physique.FaceTexture(f.Gender, f.Preset), eyeTex = Physique.EyeTexture(f.Gender, f.Preset);
            Color skin = Looks.SkinTintOf(f.Skin), hairCol = Looks.HairTintOf(f.HairColour);
            skin.a = hairCol.a = 1f;
            var eye = Looks.EyeColours[Mathf.Clamp(f.Eyes, 0, Looks.EyeColours.Length - 1)];

            var count = new Dictionary<string, int>();              // part -> surfaces seen so far
            foreach (var pr in plain.Of)
            {
                Renderer r = pr.Key;
                if (r == null) continue;
                Transform t = r.transform;
                string n = t.parent != null && t.parent.GetComponent<Renderer>() != null ? t.parent.name : t.name;
                bool show;
                string[] specs = null;
                Looks.Armour armour = null;
                Dictionary<string, Color> costume = null;
                if (n == "Eyes" || n == "Brows") show = true;
                else if (n.StartsWith("Body_")) show = !covered.Contains(n.Substring(5));
                else if (Looks.FacialHair(n)) show = male && !hideBeard && ((n == "Hair_Beard" && f.Beard) || n == facial || n == hair);
                else if (n.StartsWith("Hair_")) show = n == hair && !hideHair && !(strawHat && Looks.HatHides.Contains(n));
                else if (n == "L_Topknot" || n == "L_Ornament") show = !Looks.OwnKnot.Contains(hair) && cloth.TryGetValue(n, out specs);
                else if (n.StartsWith("L_") || n == "East_StrawHat") show = cloth.TryGetValue(n, out specs);
                else if (n.StartsWith("A_"))
                {
                    foreach (var s in worn)
                        if (n.StartsWith(Wardrobe.Prefix(s.Value) + s.Key)) armour = Looks.Armours[s.Value];
                    show = armour != null;
                }
                else if (n.StartsWith("X_"))
                {
                    show = n == dress || n == hat || n == extra;
                    if (show) costume = Looks.CostumeColours(n);
                }
                else show = false;
                r.enabled = show;
                if (!show) continue;
                if (r is SkinnedMeshRenderer smr) smr.updateWhenOffscreen = f.Role == "figure";
                var mats = (Material[])pr.Value.Clone();
                count.TryGetValue(n, out int at);
                for (int slot = 0; slot < mats.Length; slot++, at++)
                {
                    Material src = mats[slot];
                    if (src == null) continue;
                    string name = CharMat.Clean(src.name), kind = CharMat.KindOf(name), over;
                    Texture tex = CharMat.SourceTexture(src);
                    Material made;
                    if (n == "Eyes") made = CharMat.Make("eyes", Color.white, eyeTex != null ? eyeTex : tex, f.Eyes > 0, eye.Colour);
                    else if (n.StartsWith("Body_")) made = CharMat.Make("skin", skin, n == "Body_Head" && faceTex != null ? faceTex : tex);
                    else if (Looks.Ornament(name)) made = CharMat.Make(kind, CharMat.SourceColour(src));
                    else if (n == "Brows" || n.StartsWith("Hair_")) made = CharMat.Make("hair", hairCol, tex);
                    else if (specs != null)
                    {
                        Color c = Looks.Design(specs[Mathf.Min(at, specs.Length - 1)], out over, f.Dye, hairCol);
                        if (over != "") { kind = over; tex = null; }
                        made = CharMat.Make(kind, c, tex);
                    }
                    else if (armour != null)
                    {
                        Color c = Looks.Design(name == "AM_trim" ? armour.Trim : name == "AM_accent" ? armour.Accent : armour.Main, out over, f.Dye, hairCol);
                        made = CharMat.Make(over != "" ? over : kind, c);
                    }
                    else if (costume != null) made = Looks.CostumeMaterial(n, name, costume.TryGetValue(name, out Color cc) ? cc : Color.white, tex, r, slot, ref kind);
                    else made = CharMat.Make(kind, Color.white, tex);
                    if (made != null)
                    {
                        mats[slot] = made;
                        surfaces++;
                    }
                }
                count[n] = at;
                r.sharedMaterials = mats;
            }
            return surfaces;
        }

        /// <summary>Move a part that hangs on the head by `by` (body space, at rest): its head bone is replaced by a shifted stand-in.</summary>
        static void Lift(Transform body, string part, Vector3 by)
        {
            Transform head = AvatarView.Find(body, "Head");
            if (head == null) return;
            Transform stand = null;
            foreach (var r in body.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                Transform t = r.transform;
                string n = t.parent != null && t.parent.GetComponent<Renderer>() != null ? t.parent.name : t.name;
                if (n != part) continue;
                var bs = r.bones;
                bool changed = false;
                for (int i = 0; i < bs.Length; i++)
                {
                    if (bs[i] != head) continue;
                    if (stand == null)
                    {
                        stand = new GameObject("Head " + part).transform;
                        stand.SetParent(head, false);
                        stand.localPosition = (head.worldToLocalMatrix * body.localToWorldMatrix).MultiplyVector(by);
                    }
                    bs[i] = stand;
                    changed = true;
                }
                if (changed) r.bones = bs;
                if (r.rootBone == head && stand != null) r.rootBone = stand;
            }
        }
    }

    /// <summary>The materials a built body's surfaces came with: what Folk.Dress reads when it dresses the body again.</summary>
    public class FolkPlain : MonoBehaviour
    {
        public readonly Dictionary<Renderer, Material[]> Of = new Dictionary<Renderer, Material[]>();
    }
}
