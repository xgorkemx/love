using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The Unity client's own design of how the player looks: the body's
    /// choices (build, skin, hair, eyes), the outfits made from the body
    /// model's garment parts, the colours and materials of the nine armour
    /// sets and the ten costumes, and what the player has chosen of all that.
    /// Wardrobe shows it; LookUi edits it; Save keeps it.
    /// </summary>
    public static class Looks
    {
        public class Named
        {
            public string Name, Hex;
            public Named(string name, string hex) { Name = name; Hex = hex; }
            public Color Colour => CharMat.Hex(Hex);
        }

        public class Outfit
        {
            public string Name, Blurb;
            public Dictionary<string, string[]> Parts;     // part -> a colour per surface; "*" dyed, "+" dyed darker, "@kind" another material
        }

        public class Armour
        {
            public string Name;
            public string Main, Trim, Accent;              // "hex@kind"
        }

        public class Theme
        {
            public string Key, Name, Blurb;
            public int Price;                               // the outfit; the headpiece and the companion piece cost less
            public string[] Pieces;                         // names: male outfit, headpiece, companion, then the female three
        }

        // ------------------------------------------------------------ the player's choices

        public static int Version;                          // rises with every change (Wardrobe watches it)
        public static int Gender, Skin, Hair, HairColour, Eyes, Headwear, Outfit0, Dye;
        public static bool Beard, Tattoo;
        public static int Height = 2, Weight = 2;                   // the build of a server character: five steps each, 2 the middle
        public static int Preset = -1;                              // one of the preset faces and builds (Physique), -1 the plain body
        public static string Dress = "", Hat = "", Extra = "";      // the costume pieces worn (theme keys)
        public static string Trying = "";                           // a costume tried on in the look window (all three pieces, not kept)
        public static readonly string[] TrySlot = new string[3];    // a piece tried on in the Item Mall, slot by slot (null: what is worn)
        public static readonly HashSet<string> Owned = new HashSet<string>();   // "moonshadow/dress", ...

        public static readonly string[] Genders = { "male", "female" };
        public static string GenderName => Genders[Mathf.Clamp(Gender, 0, 1)];
        public static bool Male => Gender == 0;

        public static void Reset()
        {
            Gender = Skin = Hair = HairColour = Eyes = Headwear = Outfit0 = Dye = 0;
            Skin = 1;
            HairColour = 1;
            Beard = Tattoo = false;
            Height = Weight = 2;
            Preset = -1;
            Dress = Hat = Extra = Trying = "";
            TrySlot[0] = TrySlot[1] = TrySlot[2] = null;
            Owned.Clear();
            Version++;
        }

        public static void Touch() => Version++;

        /// <summary>The body's scale for a height and a weight of 0-4 (the Godot client's Avatar.body_scale).</summary>
        public static Vector3 BodyScale(int height, int weight)
        {
            float tall = 1f + (Mathf.Clamp(height, 0, 4) - 2) * 0.03f;
            float wide = tall * (1f + (Mathf.Clamp(weight, 0, 4) - 2) * 0.05f);
            return new Vector3(wide, tall, wide);
        }

        // ------------------------------------------------------------ body

        // The tones as they are seen. The skin texture is a mid tan of its own, so the
        // material's colour is the tone over the texture's colour (in linear light).
        public static readonly Named[] Skins =
        {
            new Named("Porcelain", "e8c6b2"), new Named("Fair", "dcb094"), new Named("Wheat", "c99a72"),
            new Named("Bronze", "ad7a50"), new Named("Umber", "85573a"), new Named("Ebony", "573726"),
        };
        static readonly Vector3 skinOwn = new Vector3(0.4f, 0.2f, 0.092f), hairOwn = new Vector3(0.31f, 0.31f, 0.3f);

        /// <summary>The material colour that shows `seen` on a texture whose own colour is `own` (linear).</summary>
        static Color Over(Color seen, Vector3 own)
        {
            Color l = seen.linear;
            return new Color(Mathf.LinearToGammaSpace(l.r / own.x), Mathf.LinearToGammaSpace(l.g / own.y), Mathf.LinearToGammaSpace(l.b / own.z), 1f);
        }

        public static Color SkinTint => Over(Skins[Mathf.Clamp(Skin, 0, Skins.Length - 1)].Colour, skinOwn);
        public static Color HairTint => Over(HairColours[Mathf.Clamp(HairColour, 0, HairColours.Length - 1)].Colour, hairOwn);

        public static readonly Named[] HairColours =
        {
            new Named("Ink", "1a1614"), new Named("Walnut", "4a2e1c"), new Named("Chestnut", "7a4424"), new Named("Copper", "b8562a"),
            new Named("Sand", "d8b070"), new Named("Ash", "9a9a9c"), new Named("Snow", "eeeeea"), new Named("Jade", "2f8a74"),
            new Named("Plum", "6a2c6e"), new Named("Ember", "b82a20"),
        };

        public static readonly Named[] EyeColours =
        {
            new Named("Brown", "6a4020"), new Named("Amber", "d8902a"), new Named("Hazel", "6a8a3a"),
            new Named("Grey", "9aa6b4"), new Named("Blue", "3a7ae0"), new Named("Violet", "8a5ad8"),
        };

        // the kit's four first (saved designs keep their index), then the sculpted styles of the
        // preset characters (tools/pc/hair_<gender>.py), at the same places as in the Godot client
        static readonly Named[][] hairs =
        {
            new[]
            {
                new Named("Parted", "Hair_SimpleParted"), new Named("Long", "Hair_Long"), new Named("Cropped", "Hair_Buzzed"), new Named("Shaved", ""),
                new Named("Topknot", "Hair_Topknot"), new Named("Low Ponytail", "Hair_LowPonytail"), new Named("Slicked Knot", "Hair_SlickedKnot"),
                new Named("Crown Bun", "Hair_CrownBun"), new Named("Warrior Cut", "Hair_WarriorCut"), new Named("Flowing Mane", "Hair_LongFlowing"),
            },
            new[]
            {
                new Named("Twin Buns", "Hair_Buns"), new Named("Long", "Hair_Long"), new Named("Parted", "Hair_SimpleParted"), new Named("Cropped", "Hair_BuzzedFemale"),
                new Named("Chignon", "Hair_Chignon"), new Named("Double Buns", "Hair_TwinBuns"), new Named("Straight Bangs", "Hair_StraightBangs"),
                new Named("High Ponytail", "Hair_HighPonytail"), new Named("Side Swept", "Hair_SideSwept"), new Named("Half Up", "Hair_HalfUp"),
                new Named("Side Braid", "Hair_SideBraid"),
            },
        };
        public static Named[] Hairs => hairs[Mathf.Clamp(Gender, 0, 1)];

        /// <summary>Facial hair, worn with a hairstyle: a helmet leaves it, only a mask-like hat hides it.</summary>
        public static bool FacialHair(string part) => part == "Hair_Beard" || part == "Hair_MoustacheGoatee";

        /// <summary>
        /// Styles that come through the straw hat, hidden under it: the kit's long hair, the looped
        /// chignon and the high ponytail (every other style, the men's topknot and crown bun too, sits inside its cone).
        /// </summary>
        public static readonly HashSet<string> HatHides = new HashSet<string> { "Hair_Long", "Hair_Chignon", "Hair_HighPonytail" };

        /// <summary>
        /// The sculpted styles bring their own knot, band, pins and ribbons: the cloth topknot
        /// wrap (L_Topknot) and the hair ornament (L_Ornament), made for the kit's hair, are not put over them.
        /// </summary>
        public static readonly HashSet<string> OwnKnot = new HashSet<string>
        {
            "Hair_Topknot", "Hair_LowPonytail", "Hair_SlickedKnot", "Hair_CrownBun", "Hair_WarriorCut", "Hair_LongFlowing",
            "Hair_Chignon", "Hair_TwinBuns", "Hair_StraightBangs", "Hair_HighPonytail", "Hair_SideSwept", "Hair_HalfUp", "Hair_SideBraid",
        };

        /// <summary>The gold, jade and ribbon of the sculpted hair (M_Orn_*): they keep their own colours, the hair colour is not laid on them.</summary>
        public static bool Ornament(string materialName) => CharMat.Clean(materialName).StartsWith("M_Orn_");

        // Headwear: name, the parts it shows ("|"-separated), their colours
        static readonly string[][][] headwear =
        {
            new[]
            {
                new[] { "None", "", "" },
                new[] { "Headband", "L_Headband|L_Headband_Tail", "*a8261e" },
                new[] { "Topknot Wrap", "L_Topknot", "#hair,2a8a6a" },
                new[] { "Straw Hat", "East_StrawHat", "e2c98a" },
            },
            new[]
            {
                new[] { "None", "", "" },
                new[] { "Hair Ornament", "L_Ornament", "f0cf70,e86a8a@gem" },
                new[] { "Straw Hat", "East_StrawHat", "e2c98a" },
            },
        };
        public static string[][] Headwears => headwear[Mathf.Clamp(Gender, 0, 1)];

        // ------------------------------------------------------------ outfits

        public static readonly Named[] Dyes =
        {
            new Named("Tailor's own", ""), new Named("Indigo", "2f4a7a"), new Named("Madder", "9a2f2a"), new Named("Saffron", "d9a441"),
            new Named("Jade", "2a8a6a"), new Named("Plum", "5a2a6a"), new Named("Ink", "26262c"), new Named("Bone", "e8e0cc"),
            new Named("Rose", "d87a8e"), new Named("Sky", "5a9ad0"),
        };

        static Dictionary<string, string[]> P(params string[] kv)
        {
            var d = new Dictionary<string, string[]>();
            for (int i = 0; i + 1 < kv.Length; i += 2) d[kv[i]] = kv[i + 1].Split(',');
            return d;
        }

        static readonly Outfit[][] outfits =
        {
            new[]
            {
                new Outfit { Name = "Indigo Caravaner", Blurb = "A dyed work shirt, sand trousers and a shoulder guard for the long road.", Parts = P(
                    "L_Shirt", "*2f4a7a,e8dcc0", "L_Trousers", "c8b088,a8926c", "L_Boots", "4a3424,33241a", "L_Belt", "2e2018",
                    "L_Belt_Buckle", "c9a24a", "L_Strap", "5a3c22", "L_Pauldron_L", "6e4a2a") },
                new Outfit { Name = "River Scholar", Blurb = "A silk tunic over wide trousers, sashed in gold.", Parts = P(
                    "L_Tunic", "*1f6f6a,e8dcc0", "L_TunicSkirt", "*1f6f6a,e8dcc0", "L_Collar", "e8dcc0,c9a24a", "L_Sash", "c9a24a,7a2a22",
                    "L_WideTrousers", "d8d2c4,c4bcaa", "L_Shoes", "2a2624,1f6f6a") },
                new Outfit { Name = "Steppe Wrestler", Blurb = "Bare-chested, in brick-red trousers with bound wrists and shins.", Parts = P(
                    "L_WideTrousers", "*8a2f22,+5a2018", "L_Sash", "d8b060,2a2420", "L_ArmWraps", "d8cfc0", "L_ShinWraps", "d8cfc0",
                    "L_Strap", "4a3020", "L_Shoes", "3a2a20,2a1e16") },
                new Outfit { Name = "Dune Courier", Blurb = "Saffron against the sun, a pale collar and shins wrapped for running.", Parts = P(
                    "L_Shirt", "*d9a441,+b07a2a", "L_Collar", "f0e8d8,2f4a7a", "L_Trousers", "5a4632,46362a", "L_ShinWraps", "e6dcc8",
                    "L_Shoes", "4a3626,3a2a1e", "L_Belt", "2a2420", "L_Belt_Buckle", "d8dde6") },
                new Outfit { Name = "Jade Envoy", Blurb = "An ivory court tunic edged in jade, with a guard of green leather.", Parts = P(
                    "L_Tunic", "*f0ece0,2a8a6a", "L_TunicSkirt", "*f0ece0,2a8a6a", "L_Belt", "1f5a48", "L_Belt_Buckle", "e8c860",
                    "L_Trousers", "2a3a36,223030", "L_Boots", "2a2624,1a1816", "L_Pauldron_L", "1f5a48@polished") },
            },
            new[]
            {
                new Outfit { Name = "Oasis Scout", Blurb = "Terracotta leather cut short for the heat, with bound forearms.", Parts = P(
                    "L_CropTop", "*c0603a,+8a3e24", "L_ShortSkirt", "*c0603a,+8a3e24", "L_Belt", "3a2618", "L_Belt_Buckle", "d8b060",
                    "L_Boots", "5a4030,3a2a20", "L_ArmWraps", "e6dcc8") },
                new Outfit { Name = "Lotus Dancer", Blurb = "A pink silk dress with pale sleeves that follow every turn.", Parts = P(
                    "L_Dress", "*e88aa6,f6efe0", "L_DressSkirt", "*e88aa6,f6efe0", "L_Sash", "f6efe0,d8b060", "L_Sleeves", "f6efe0,e88aa6",
                    "L_Shoes", "e8dcc8,e88aa6") },
                new Outfit { Name = "Court Archivist", Blurb = "A long violet robe trimmed in gold, collar closed high.", Parts = P(
                    "L_Robe", "*3a2a6a,d8b060", "L_RobeSkirt", "*3a2a6a,d8b060", "L_Collar", "f0ece0,d8b060", "L_Sash", "d8b060,2a8a6a",
                    "L_Shoes", "2a2440,d8b060") },
                new Outfit { Name = "Silk Road Trader", Blurb = "A river-blue dress over riding trousers, belted for coin and ledger.", Parts = P(
                    "L_Dress", "*1f6f8a,e8c860", "L_WideTrousers", "e6dcc8,d0c4a8", "L_Belt", "5a3a22", "L_Belt_Buckle", "e8c860",
                    "L_Shoes", "5a3a22,3a2618", "L_ArmWraps", "e6dcc8") },
                new Outfit { Name = "Pass Ranger", Blurb = "Forest leather, pale sleeves and tall boots for the mountain passes.", Parts = P(
                    "L_CropTop", "*3a5a34,+2a4226", "L_Sleeves", "d8d0bc,3a5a34", "L_Trousers", "4a3c2e,3a2e24", "L_ShinWraps", "d8d0bc",
                    "L_Boots", "3a2a1e,2a1e16", "L_Belt", "2a1e16", "L_Belt_Buckle", "b8bcc4") },
            },
        };
        public static Outfit[] Outfits => outfits[Mathf.Clamp(Gender, 0, 1)];
        public static Outfit[] OutfitsOf(int gender) => outfits[Mathf.Clamp(gender, 0, 1)];
        public static Named[] HairsOf(int gender) => hairs[Mathf.Clamp(gender, 0, 1)];
        public static string[][] HeadwearsOf(int gender) => headwear[Mathf.Clamp(gender, 0, 1)];
        public static Color SkinTintOf(int skin) => Over(Skins[Mathf.Clamp(skin, 0, Skins.Length - 1)].Colour, skinOwn);
        public static Color HairTintOf(int colour) => Over(HairColours[Mathf.Clamp(colour, 0, HairColours.Length - 1)].Colour, hairOwn);
        public static Outfit Worn => Outfits[Mathf.Clamp(Outfit0, 0, Outfits.Length - 1)];

        // What a garment hides of the skin under it, and the armour slot that replaces it.
        public static readonly Dictionary<string, string> Covers = new Dictionary<string, string>
        {
            {"L_Shirt", "Torso,UpperArms"}, {"L_Tunic", "Torso"}, {"L_Dress", "Torso"}, {"L_Sleeves", "UpperArms,LowerArms"},
            {"L_Robe", "Torso,UpperArms,LowerArms,Hips"}, {"L_Trousers", "Hips,Thighs,Calves"}, {"L_WideTrousers", "Hips,Thighs"},
            {"L_Boots", "Feet"}, {"L_Shoes", "Feet"},
        };
        public static readonly Dictionary<string, string> Zone = new Dictionary<string, string>
        {
            {"L_Shirt", "chest"}, {"L_Tunic", "chest"}, {"L_TunicSkirt", "chest"}, {"L_Dress", "chest"}, {"L_DressSkirt", "chest"},
            {"L_CropTop", "chest"}, {"L_ShortSkirt", "chest"}, {"L_Robe", "chest"}, {"L_RobeSkirt", "chest"}, {"L_Collar", "chest"},
            {"L_Strap", "chest"}, {"L_Belt", "chest"}, {"L_Belt_Buckle", "chest"}, {"L_Sash", "chest"}, {"L_Tattoo", "chest"}, {"L_Sleeves", "chest"},
            {"L_Pauldron_L", "shoulders"}, {"L_Trousers", "legs"}, {"L_WideTrousers", "legs"}, {"L_ShinWraps", "legs"},
            {"L_Boots", "feet"}, {"L_Shoes", "feet"}, {"L_ArmWraps", "hands"},
            {"L_Headband", "head"}, {"L_Headband_Tail", "head"}, {"L_Ornament", "head"}, {"L_Topknot", "head"}, {"East_StrawHat", "head"},
        };

        // ------------------------------------------------------------ armour

        public static readonly Dictionary<string, Armour> Armours = new Dictionary<string, Armour>
        {
            {"armor/0", new Armour { Name = "Frontier Lamellar", Main = "4a4e58@plates", Trim = "b87a44@trim", Accent = "5a3324@leather" }},
            {"armor/1", new Armour { Name = "Bronze Scale", Main = "8a6a40@plates", Trim = "145250@lacquer", Accent = "16383a@cloth" }},
            {"armor/2", new Armour { Name = "Bright Mirror", Main = "36404f@plates", Trim = "c4a04e@trim", Accent = "a8261e@silk" }},
            {"protector/0", new Armour { Name = "Rawhide", Main = "7a5434@leather", Trim = "cdbf98@cloth", Accent = "9c3424@cloth" }},
            {"protector/1", new Armour { Name = "Oxblood Hide", Main = "6a221c@polished", Trim = "c9a24a@trim", Accent = "2a2420@leather" }},
            {"protector/2", new Armour { Name = "Stormhide", Main = "2a4a6a@leather", Trim = "9aa2ad@plates", Accent = "e8e0cc@cloth" }},
            {"garment/0", new Armour { Name = "Hemp Robe", Main = "b8a888@cloth", Trim = "4f5f3c@cloth", Accent = "b89a5a@cloth" }},
            {"garment/1", new Armour { Name = "Cloudsilk", Main = "3f5a78@silk", Trim = "e3dcc8@trim", Accent = "1b2136@silk" }},
            {"garment/2", new Armour { Name = "Sunweave", Main = "c08a34@silk", Trim = "7e2419@trim", Accent = "4d7a68@silk" }},
            // Constantinople (Lv 32, 42, 52): each set is a mesh of its own (tools/pc/city_armour.py)
            {"armor/3", new Armour { Name = "Sea-Wall", Main = "4c6685@plates", Trim = "d1d6e0@metal", Accent = "0a737a@silk" }},
            {"armor/4", new Armour { Name = "Cataphract", Main = "1a1a1f@plates", Trim = "e6ad38@trim", Accent = "9e0f14@silk" }},
            {"armor/5", new Armour { Name = "Sunforged", Main = "ede6cc@plates", Trim = "fac742@trim", Accent = "ff8c1a@silk" }},
            {"protector/3", new Armour { Name = "Tidehunter", Main = "1a4c3d@leather", Trim = "b8803d@trim", Accent = "cc4233@silk" }},
            {"protector/4", new Armour { Name = "Lionguard", Main = "9e662e@polished", Trim = "ebb842@trim", Accent = "402112@leather" }},
            {"protector/5", new Armour { Name = "Dawnfeather", Main = "1f4099@polished", Trim = "f2c247@trim", Accent = "f7f2eb@silk" }},
            {"garment/3", new Armour { Name = "Seafoam", Main = "dbf2ed@silk", Trim = "f2f2f7@metal", Accent = "142966@silk" }},
            {"garment/4", new Armour { Name = "Imperial Brocade", Main = "5c146e@silk", Trim = "ebb23b@trim", Accent = "f0ebe0@silk" }},
            {"garment/5", new Armour { Name = "Sunveil", Main = "cc290f@silk", Trim = "facc47@trim", Accent = "ff9e1f@silk" }},
        };

        // ------------------------------------------------------------ costumes

        public static readonly Theme[] Themes =
        {
            new Theme { Key = "ninja", Name = "Moonshadow", Price = 1800, Blurb = "Indigo and teal for work done after dark.",
                Pieces = new[] { "Moonshadow Suit", "Moonshadow Hood", "Back-slung Blade", "Moonshadow Garb", "Moonshadow Mask", "Teal Scarf" } },
            new Theme { Key = "wedding", Name = "Jade Ceremony", Price = 2600, Blurb = "Deep jade and ivory for the day of a promise.",
                Pieces = new[] { "Ceremony Coat", "Ceremony Hat", "Balloon and Peony", "Ceremony Gown", "Veil and Tiara", "Gown Train" } },
            new Theme { Key = "desert", Name = "Dune Wind", Price = 2200, Blurb = "Saffron, indigo and turquoise of the far oases.",
                Pieces = new[] { "Dune Robe", "Dune Headdress", "Curved Blade", "Dune Silks", "Dune Circlet", "Coin Hip Scarf" } },
            new Theme { Key = "carnival", Name = "Harvest Fair", Price = 2000, Blurb = "Teal, coral and cream for the night the fields are in.",
                Pieces = new[] { "Fair Motley", "Fair Cap", "Fair Drum", "Fair Dress", "Plume Crown", "Feather Fan" } },
            new Theme { Key = "vampire", Name = "Midnight Court", Price = 2400, Blurb = "Plum velvet and cold silver.",
                Pieces = new[] { "Court Tailcoat", "Crown and Mask", "Court Cape", "Court Gown", "Little Hat", "Night Wings" } },
            new Theme { Key = "wizard", Name = "Stargazer", Price = 2200, Blurb = "Deep teal sewn with stars, copper and a mint light.",
                Pieces = new[] { "Stargazer Robe", "Stargazer Hat", "Stargazer Staff", "Stargazer Gown", "Stargazer Hat", "Circling Orbs" } },
            new Theme { Key = "pirate", Name = "River Corsair", Price = 2000, Blurb = "Navy, cream and brass of the river fleets.",
                Pieces = new[] { "Corsair Coat", "Corsair Tricorn", "Shoulder Parrot", "Corsair Outfit", "Corsair Bandana", "Corsair Kit" } },
            new Theme { Key = "royal", Name = "Imperial Dawn", Price = 3200, Blurb = "Vermilion, purple and gold, set with jade.",
                Pieces = new[] { "Imperial Regalia", "Imperial Crown", "Ermine Mantle", "Imperial Gown", "Imperial Tiara", "Lace Collar" } },
            new Theme { Key = "winter", Name = "Snowpass", Price = 1600, Blurb = "Glacier colours and white fur for the high road.",
                Pieces = new[] { "Snowpass Suit", "Snowpass Hat", "Traveller's Sack", "Snowpass Coat", "Frost Crown", "Crystal Wings" } },
            new Theme { Key = "pharaoh", Name = "Sun Oracle", Price = 2200, Blurb = "White linen, turquoise and coral under gold.",
                Pieces = new[] { "Oracle Kilt", "Oracle Headcloth", "Crook and Flail", "Oracle Gown", "Oracle Crown", "Sun Wings" } },
        };
        public static readonly string[] Slots = { "dress", "hat", "att" };
        public static readonly string[] SlotNames = { "Outfit", "Headpiece", "Companion" };

        // part -> { colours per material, skin it hides, flags: "h" the hair stays, "f" the beard is hidden }
        // a colour may name another kind of cloth ("hex@satin") or a worked design of Fabrics ("hex~jade_gown"):
        // the twenty outfits are this client's own designs, woven and embroidered
        static readonly Dictionary<string, string[]> costumes = new Dictionary<string, string[]>
        {
            {"X_m_hat_ninja", new[] {"M_Cloth:1c2440,M_Cloth2:1fa3a0,M_Metal:e4e8f0", "", "f"}},
            {"X_m_hat_wedding", new[] {"M_Cloth:12493c,M_Silk:d9b65a", "", ""}},
            {"X_m_hat_desert", new[] {"M_Cloth:e9b04a,M_Leather2:3a2412", "", ""}},
            {"X_m_hat_carnival", new[] {"M_Diamond:1f8f8a,M_Silk:f2efe0,M_Silk2:e8643c,M_Metal:f0c64a", "", ""}},
            {"X_m_hat_vampire", new[] {"M_Leather2:2a1638,M_Metal:cfd6e4,M_Gem:7fd0ff", "", "h"}},
            {"X_m_hat_wizard", new[] {"M_Stars:0f4a55,M_Silk:d0824a,M_Glow:7ff0e0", "", "h"}},
            {"X_m_hat_pirate", new[] {"M_Leather2:2a1e16,M_Trim:c89a4a,M_Silk:1c3a6e,M_Cloth2:f2ead8", "", ""}},
            {"X_m_hat_royal", new[] {"M_Metal:f4cc50,M_Silk:5a2a8a,M_Fur:f6f2e6,M_Cloth2:f6f2e6,M_Gem:2fc890", "", ""}},
            {"X_m_hat_winter", new[] {"M_Cloth:2a7f9a,M_Fur:f4f6f8", "", ""}},
            {"X_m_hat_pharaoh", new[] {"M_Wraps:e86a4a,M_Metal:f0c048,M_Gem:1fa89a", "", ""}},
            {"X_f_hat_ninja", new[] {"M_Cloth:1c2440,M_Cloth2:2f6fb0,M_Metal:e4e8f0", "", "h"}},
            {"X_f_hat_wedding", new[] {"M_Metal:f0d890,M_Gem:3fd0a0,M_Veil:e6ffee78", "", "h"}},
            {"X_f_hat_desert", new[] {"M_Metal:f0c048,M_Gem:1fa0a8,M_Veil:f4d06a70", "", "h"}},
            {"X_f_hat_carnival", new[] {"M_Metal:f0c64a,M_Gem:e8f0ff,M_Silk:e8643c,M_Silk2:f2c040,M_Trim:f6e6b0", "", "h"}},
            {"X_f_hat_vampire", new[] {"M_Cloth:2a1638,M_Silk:6fb8e8,M_Gem:7fd0ff,M_Veil:2a163890,M_Leather2:1e1230", "", "h"}},
            {"X_f_hat_wizard", new[] {"M_Stars:0f4a55,M_Silk:d0824a,M_Metal:e0b090,M_Gem:7ff0e0", "", "h"}},
            {"X_f_hat_pirate", new[] {"M_Silk:1f8f9a,M_Metal:c89a4a", "", "h"}},
            {"X_f_hat_royal", new[] {"M_Metal:f4cc50,M_Gem:2fc890,M_Cloth2:f6f2e6", "", "h"}},
            {"X_f_hat_winter", new[] {"M_Metal:e6dcf2,M_Ice:e0b8ffb0,M_Glow:f0d8ff", "", "h"}},
            {"X_f_hat_pharaoh", new[] {"M_Metal:f0c048,M_Wraps:1fa89a,M_Gem:e86a4a", "", ""}},
            {"X_m_dress_ninja", new[] {"M_Cloth:151b33~moon_suit,M_Wraps:6f7890,M_Silk2:1fa3a0~moon_sash,M_Cloth2:232c4d~moon_panel", "Torso,UpperArms,LowerArms,Hips,Thighs,Calves,Feet", ""}},
            {"X_m_dress_wedding", new[] {"M_Cloth:0f4538~jade_coat,M_Silk:0b3128@satin,M_Cloth2:f3ecd6~weave,M_Leather2:2a1c12,M_Metal:f0cf70", "Torso,UpperArms,LowerArms,Hips,Thighs,Calves,Feet", ""}},
            {"X_m_dress_desert", new[] {"M_Cloth2:e2a53c~dune_robe,M_Trim:f4ead0,M_Silk:24327a~dune_sash,M_Silk2:1fa0a8@satin", "Torso,UpperArms,LowerArms,Hips,Thighs,Calves,Feet", ""}},
            {"X_m_dress_carnival", new[] {"M_Diamond:1f8f8a~fair_motley,M_Silk2:f2efe0@satin,M_Trim:f2c87a,M_Cloth2:f6f4ef~weave,M_Silk:2c2440~fair_dark,M_Metal:f0c64a", "Torso,UpperArms,LowerArms,Hips,Thighs,Calves,Feet", ""}},
            {"X_m_dress_vampire", new[] {"M_Silk:2a1638~court_velvet,M_Silk2:6fb8e8@satin,M_Cloth2:e8ecf4~weave,M_Cloth:1e1230~court_weave,M_Leather2:1a1226,M_Trim:c8d0e0", "Torso,UpperArms,LowerArms,Hips,Thighs,Calves,Feet", ""}},
            {"X_m_dress_wizard", new[] {"M_Stars:0f4a55~star_robe,M_Trim:d0824a,M_Wraps:d0824a,M_Leather:4a3020", "Torso,UpperArms,LowerArms,Hips,Thighs,Calves,Feet", ""}},
            {"X_m_dress_pirate", new[] {"M_Silk:16305a~corsair_coat,M_Trim:c89a4a,M_Cloth2:f2ead8~weave,M_Cloth:22303a~corsair_stripe,M_Leather2:2a1e16,M_Silk2:b8c4d0@satin", "UpperArms,LowerArms,Hips,Thighs,Calves,Feet", ""}},
            {"X_m_dress_royal", new[] {"M_Silk:c02a1a~dawn_regalia,M_Trim:f4cc50,M_Cloth:f6f2e6~ermine,M_Leather:3a2218,M_Metal:f4cc50,M_Gem:2fc890", "Torso,UpperArms,LowerArms,Hips,Thighs,Calves,Feet", ""}},
            {"X_m_dress_winter", new[] {"M_Cloth:2a7f9a~snow_knit,M_Fur:f4f6f8,M_Leather2:3a2c22,M_Metal:d8dde6", "Torso,UpperArms,LowerArms,Hips,Thighs,Calves,Feet", ""}},
            {"X_m_dress_pharaoh", new[] {"M_Cloth2:f4ecd8~oracle_linen,M_Trim:f0c048,M_Wraps:1fa89a~oracle_bands,M_Metal:f0c048,M_Leather:8a5a2a", "Hips", ""}},
            {"X_f_dress_ninja", new[] {"M_Cloth:151b33~moon_suit,M_Cloth2:2a5f9e~moon_panel_f,M_Silk2:1fa3a0~moon_sash,M_Wraps:6f7890,M_Leather:1a1c26", "Torso,Hips,Calves,Feet", ""}},
            {"X_f_dress_wedding", new[] {"M_Silk2:f4f8f0~jade_gown,M_Trim:d9b65a,M_Veil:e6ffee70,M_Cloth2:f4f8f0~pearl_lace", "Hips,Thighs,Calves,Hands,Feet", ""}},
            {"X_f_dress_desert", new[] {"M_Silk2:d2451e~dune_silks,M_Trim:f0c048,M_Veil:f0a03a80,M_Silk:f08a3a~dune_flame,M_Metal:f0c048", "Hips,Thighs,Calves,Feet", ""}},
            {"X_f_dress_carnival", new[] {"M_Silk:25a898~fair_plume,M_Trim:f6e6b0,M_Silk2:e8643c~fair_ruffle,M_Leather:f4f2ee", "Torso,Hips,Hands,Calves,Feet", ""}},
            {"X_f_dress_vampire", new[] {"M_Leather2:2a1638~court_bodice,M_Silk2:6fb8e8@satin,M_Veil:2a1638a0,M_Silk:2a1638~court_gown,M_Trim:b8c4d8", "Hips,Thighs,Calves,Feet", ""}},
            {"X_f_dress_wizard", new[] {"M_Stars:0f4a55~star_gown,M_Trim:e0b090,M_Silk:7fc8c0@satin,M_Metal:e0b090,M_Glow:7ff0e0", "UpperArms,LowerArms,Hips,Thighs,Calves,Feet", ""}},
            {"X_f_dress_pirate", new[] {"M_Cloth2:f2ead8~weave,M_Leather:5a3a22,M_Trim:c89a4a,M_Silk:1c3a6e~corsair_sash,M_Cloth:22303a~corsair_stripe,M_Leather2:2a1e16,M_Silk2:16305a~corsair_coat", "UpperArms,LowerArms,Hips,Thighs,Calves,Feet", ""}},
            {"X_f_dress_royal", new[] {"M_Silk:55278a~dawn_gown,M_Trim:f4cc50,M_Silk2:f0c44a~dawn_gold,M_Gem:2fc890,M_Cloth2:f6f2e6~ermine", "UpperArms,LowerArms,Hips,Thighs,Calves,Feet", ""}},
            {"X_f_dress_winter", new[] {"M_Silk:b48ad8~snow_coat,M_Trim:f0e6f6,M_Fur:f4f6f8", "Torso,UpperArms,LowerArms,Hips,Thighs,Calves,Feet", ""}},
            {"X_f_dress_pharaoh", new[] {"M_Cloth2:f4ecd8~oracle_linen,M_Trim:f0c048,M_Wraps:1fa89a~oracle_bands,M_Metal:f0c048", "Hips,Thighs,Calves", ""}},
            {"X_m_att_ninja", new[] {"M_Leather2:14182a,M_Metal:e4e8f0,M_Wraps:1fa3a0,M_Leather:1a1c26", "", ""}},
            {"X_m_att_wedding", new[] {"M_Gem:e86a8a,M_Jade:2a8a5a,M_Cloth2:f3ecd6,M_Silk:f08aa0", "", ""}},
            {"X_m_att_desert", new[] {"M_Leather:4a2e1a,M_Metal:f0c048,M_Silk:1fa0a8", "", ""}},
            {"X_m_att_carnival", new[] {"M_Silk:1f8f8a,M_Cloth2:f6f4ef,M_Metal:f0c64a,M_Trim:f2c87a,M_Leather:6a4428", "", ""}},
            {"X_m_att_vampire", new[] {"M_Silk:2a1638,M_Silk2:6fb8e8", "", ""}},
            {"X_m_att_wizard", new[] {"M_Leather:4a3020,M_Glow:7ff0e0,M_Metal:d0824a", "", ""}},
            {"X_m_att_pirate", new[] {"M_Silk:c8502a,M_Silk2:1f8f9a,M_Gem:f0c020,M_Trim:f0c020,M_Leather2:2a1e16", "", ""}},
            {"X_m_att_royal", new[] {"M_Silk:5a2a8a,M_Fur:f6f2e6,M_Leather2:2a1638", "", ""}},
            {"X_m_att_winter", new[] {"M_Cloth:7a5a36,M_Trim:d8dde6,M_Silk:2a7f9a,M_Jade:1f8a6a", "", ""}},
            {"X_m_att_pharaoh", new[] {"M_Wraps:e86a4a,M_Metal:f0c048,M_Gem:1fa89a", "", ""}},
            {"X_f_att_ninja", new[] {"M_Silk:1fa3a0", "", ""}},
            {"X_f_att_wedding", new[] {"M_Veil:e6ffee80,M_Silk:eef6ea", "", ""}},
            {"X_f_att_desert", new[] {"M_Silk:24327a,M_Trim:f0c048,M_Metal:f0c048", "", ""}},
            {"X_f_att_carnival", new[] {"M_Silk:e8643c,M_Silk2:f2c040,M_Trim:f6e6b0,M_Gem:e8f0ff", "", ""}},
            {"X_f_att_vampire", new[] {"M_Leather2:3a2a5a,M_Leather:1a1226,M_Metal:cfd6e4", "", ""}},
            {"X_f_att_wizard", new[] {"M_Glow:7ff0e0,M_Metal:e0b090,M_Silk:0f4a55,M_Cloth2:efe3c4", "", ""}},
            {"X_f_att_pirate", new[] {"M_Leather:5a3a22,M_Metal:c89a4a,M_Leather2:2a1e16,M_Cloth2:f2ead8", "", ""}},
            {"X_f_att_royal", new[] {"M_Silk:5a2a8a,M_Veil:f6e8ffb0,M_Cloth2:f6f2e6,M_Gem:2fc890", "", ""}},
            {"X_f_att_winter", new[] {"M_Ice:e0b8ffa0,M_Glow:f0d8ff", "", ""}},
            {"X_f_att_pharaoh", new[] {"M_Metal:f0c048,M_Silk:1fa89a,M_Silk2:e86a4a,M_Gem:e86a4a", "", ""}},
        };

        public static Theme ThemeOf(string key)
        {
            foreach (var t in Themes) if (t.Key == key) return t;
            return null;
        }

        /// <summary>The body part of a costume piece for the body now: "X_m_dress_ninja".</summary>
        public static string Part(string theme, string slot) => theme == "" ? "" : "X_" + (Male ? "m" : "f") + "_" + slot + "_" + theme;
        public static string PieceName(Theme t, int slot) => t.Pieces[(Male ? 0 : 3) + slot];
        public static int PriceOf(Theme t, int slot) => slot == 0 ? t.Price : slot == 1 ? Mathf.RoundToInt(t.Price * 0.4f / 10f) * 10 : Mathf.RoundToInt(t.Price * 0.5f / 10f) * 10;
        public static bool Has(string theme, string slot) => Owned.Contains(theme + "/" + slot);

        /// <summary>The colour of each material of a costume part.</summary>
        public static Dictionary<string, Color> CostumeColours(string part)
        {
            var d = new Dictionary<string, Color>();
            if (!costumes.TryGetValue(part, out var c)) return d;
            foreach (string kv in c[0].Split(','))
            {
                int i = kv.IndexOf(':');
                if (i <= 0) continue;
                string hex = kv.Substring(i + 1);
                int cut = hex.IndexOfAny(new[] { '~', '@' });
                d[kv.Substring(0, i)] = CharMat.Hex(cut >= 0 ? hex.Substring(0, cut) : hex);
            }
            return d;
        }

        /// <summary>What a material of a costume part is made as: a design of Fabrics ("~name"), another kind ("@kind"), or "".</summary>
        public static string CostumeMake(string part, string material)
        {
            if (!costumes.TryGetValue(part, out var c)) return "";
            foreach (string kv in c[0].Split(','))
            {
                int i = kv.IndexOf(':');
                if (i <= 0 || kv.Substring(0, i) != material) continue;
                int cut = kv.IndexOfAny(new[] { '~', '@' }, i);
                return cut >= 0 ? kv.Substring(cut) : "";
            }
            return "";
        }

        /// <summary>The names of the designs a costume part is made in ("jade_gown, pearl_lace"), for the window and the test.</summary>
        public static string CostumeDesigns(string part)
        {
            var a = new List<string>();
            if (costumes.TryGetValue(part, out var c))
                foreach (string kv in c[0].Split(','))
                {
                    int cut = kv.IndexOf('~');
                    if (cut >= 0 && !a.Contains(kv.Substring(cut + 1))) a.Add(kv.Substring(cut + 1));
                }
            return string.Join(", ", a.ToArray());
        }

        /// <summary>
        /// The material of one surface of a costume part: the worked cloth of
        /// its design where it has one, else its kind in its colour.
        /// `kind` comes back as what was made ("fabric:jade_gown", "satin", ...).
        /// </summary>
        public static Material CostumeMaterial(string part, string material, Color c, Texture tex, Renderer r, int slot, ref string kind)
        {
            string how = CostumeMake(part, material);
            if (how.StartsWith("~"))
            {
                var made = Fabrics.Make(how.Substring(1), c, r, slot);
                if (made != null)
                {
                    kind = "fabric:" + how.Substring(1);
                    return made;
                }
                var d = Fabrics.Get(how.Substring(1));
                if (d != null) { kind = d.Kind; tex = null; }
            }
            else if (how.StartsWith("@")) { kind = how.Substring(1); tex = null; }
            return CharMat.Make(kind, c, tex);
        }

        public static string[] CostumeCovers(string part) => costumes.TryGetValue(part, out var c) && c[1] != "" ? c[1].Split(',') : new string[0];
        public static bool CostumeFlag(string part, char flag) => costumes.TryGetValue(part, out var c) && c[2].IndexOf(flag) >= 0;
        public static bool CostumeExists(string part) => costumes.ContainsKey(part);

        public static string WornIn(int slot) => slot == 0 ? Dress : slot == 1 ? Hat : Extra;

        /// <summary>What shows in a slot now: the piece tried on in the mall, the theme tried in the look window, or what is worn.</summary>
        public static string ShownIn(int slot) => TrySlot[slot] != null ? TrySlot[slot] : Trying != "" ? Trying : WornIn(slot);

        /// <summary>Try a piece on in one slot (null: back to what is worn there).</summary>
        public static void TryOn(int slot, string theme)
        {
            if (TrySlot[slot] == theme) return;
            TrySlot[slot] = theme;
            Version++;
        }

        public static bool TryingAny => TrySlot[0] != null || TrySlot[1] != null || TrySlot[2] != null;

        /// <summary>Nothing tried on in the mall any more.</summary>
        public static void ClearTry()
        {
            if (!TryingAny) return;
            TrySlot[0] = TrySlot[1] = TrySlot[2] = null;
            Version++;
        }
        public static void Wear(int slot, string theme)
        {
            if (slot == 0) Dress = theme; else if (slot == 1) Hat = theme; else Extra = theme;
            Version++;
        }

        /// <summary>A colour of a design: "hex", "hex@kind", "*hex" (dyed), "+hex" (dyed, darker), "#hair".</summary>
        public static Color Design(string spec, out string kind) => Design(spec, out kind, Dye, HairTint);

        /// <summary>The same for someone else: their dye and their hair.</summary>
        public static Color Design(string spec, out string kind, int dyeOf, Color hairOf)
        {
            kind = "";
            int at = spec.IndexOf('@');
            if (at >= 0)
            {
                kind = spec.Substring(at + 1);
                spec = spec.Substring(0, at);
            }
            if (spec == "#hair")
            {
                Color h = hairOf;
                h.a = 1f;
                return h;
            }
            bool dyed = spec.StartsWith("*"), shade = spec.StartsWith("+");
            if (dyed || shade) spec = spec.Substring(1);
            int dye = Mathf.Clamp(dyeOf, 0, Dyes.Length - 1);
            if ((dyed || shade) && dye > 0)
            {
                Color d = Dyes[dye].Colour;
                return shade ? new Color(d.r * 0.72f, d.g * 0.72f, d.b * 0.72f, 1f) : d;
            }
            return CharMat.Hex(spec);
        }

        // ------------------------------------------------------------ save

        public static string ToJson()
        {
            var owned = new List<string>(Owned);
            owned.Sort(System.StringComparer.Ordinal);
            var sb = new System.Text.StringBuilder();
            sb.Append("{\"gender\":").Append(Gender).Append(",\"skin\":").Append(Skin).Append(",\"hair\":").Append(Hair).Append(",\"hairColour\":").Append(HairColour);
            sb.Append(",\"eyes\":").Append(Eyes).Append(",\"headwear\":").Append(Headwear).Append(",\"outfit\":").Append(Outfit0).Append(",\"dye\":").Append(Dye);
            sb.Append(",\"preset\":").Append(Preset);
            sb.Append(",\"beard\":").Append(Beard ? "true" : "false").Append(",\"tattoo\":").Append(Tattoo ? "true" : "false");
            sb.Append(",\"dress\":\"").Append(Dress).Append("\",\"hat\":\"").Append(Hat).Append("\",\"extra\":\"").Append(Extra).Append("\",\"owned\":[");
            for (int i = 0; i < owned.Count; i++) sb.Append(i > 0 ? "," : "").Append('"').Append(owned[i]).Append('"');
            return sb.Append("]}").ToString();
        }

        public static void FromSave(object o)
        {
            Reset();
            if (o == null) return;
            Gender = Mathf.Clamp(J.I(o, "gender", 0), 0, 1);
            Skin = Mathf.Clamp(J.I(o, "skin", 1), 0, Skins.Length - 1);
            Hair = Mathf.Clamp(J.I(o, "hair", 0), 0, Hairs.Length - 1);
            HairColour = Mathf.Clamp(J.I(o, "hairColour", 1), 0, HairColours.Length - 1);
            Eyes = Mathf.Clamp(J.I(o, "eyes", 0), 0, EyeColours.Length - 1);
            Headwear = Mathf.Clamp(J.I(o, "headwear", 0), 0, Headwears.Length - 1);
            Outfit0 = Mathf.Clamp(J.I(o, "outfit", 0), 0, Outfits.Length - 1);
            Dye = Mathf.Clamp(J.I(o, "dye", 0), 0, Dyes.Length - 1);
            Beard = J.B(o, "beard") && Male;
            Preset = Mathf.Clamp(J.I(o, "preset", -1), -1, Physique.Count(Gender) - 1);
            Tattoo = J.B(o, "tattoo") && Male;
            foreach (object k in J.L(J.Get(o, "owned"))) Owned.Add(J.S(k));
            // only what is owned, and what this body has, can be worn
            string d = J.S(o, "dress"), h = J.S(o, "hat"), x = J.S(o, "extra");
            Dress = Has(d, "dress") && CostumeExists(Part(d, "dress")) ? d : "";
            Hat = Has(h, "hat") && CostumeExists(Part(h, "hat")) ? h : "";
            Extra = Has(x, "att") && CostumeExists(Part(x, "att")) ? x : "";
            Version++;
        }

        /// <summary>Change the body: what the other body does not have falls back to its first choice.</summary>
        public static void SetGender(int g)
        {
            g = Mathf.Clamp(g, 0, 1);
            if (g == Gender) return;
            Gender = g;
            Hair = Mathf.Min(Hair, Hairs.Length - 1);
            Headwear = 0;
            Outfit0 = Mathf.Min(Outfit0, Outfits.Length - 1);
            Preset = Mathf.Min(Preset, Physique.Count(Gender) - 1);
            if (!Male) Beard = Tattoo = false;
            Version++;
        }
    }
}
