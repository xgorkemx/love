# Jade Caravan Online — PC client (Godot 4)

A desktop (Windows / Linux) version of Jade Caravan Online, made in Godot 4.7.
It is fully 3D with a Silk Road look: semi-realistic Eastern and Western
characters, a walled Chinese caravan city, steppe, dunes, a river and mountains.
All characters, buildings and creatures are original. Nothing is copied from
any existing MMORPG.

The web client in the repository root is unchanged. This folder is a separate
project that reuses the game data (monsters, items, skills, quests), which is
exported from `src/logic` by `tools/pc/export_logic.mjs`.

## What works now (tested)

- **Running:** the run (`Avatar.RUN`) is built from the Jog clip with a
  shorter stride, less bounce and a quicker cadence (about 172 steps a
  minute), tuned so the planted foot does not slide at 6.6 m/s (was 6.2). A
  small forward lean of the upper body eases in while running (`PoseLayer`).
- **Title, login, realm list, character select, character creation and delete.**
  - Login uses the same account hashes as the web client, with a lockout after
    5 failed tries.
  - The password field is masked and is never printed or saved. Only the
    account ID can be remembered.
  - Character creation offers two races / three archetypes:
    - Blade Warden: Eastern, jian and round shield.
    - Iron Knight: Western, longsword and kite shield.
    - Wind Archer: Eastern, recurve bow.
  - Each character can be male or female and picks one of **six original
    looks**, three per body (`Avatar.LOOKS`):
    - male: Wanderer (linen shirt, bandolier, leather shoulder guard, tall
      boots), Blade Disciple (sleeveless white tunic with jade hems, split
      skirt, wide trousers, topknot), Fist Monk (bare chest with ink tattoos,
      headband, wraps, wide trousers);
    - female: Crimson Dancer (red high-collar short dress with gold hems, dark
      sleeves, boots), Sand Rover (leather crop top and short skirt, belt,
      boots), Court Lady (blue robe with bell sleeves, hair ornaments).
    - A look brings its hairstyle and hair colour; 4 hairstyles, 9 hair
      colours, 4 complexions and an optional straw hat can still be changed.
    - Old characters keep their saved look index (0-2), so saves stay valid.
  - The clothes are built in Blender from the body itself
    (`tools/pc/build_characters.py`): faces of the body are copied, relaxed and
    pushed out, and keep the body's skin weights, so they fit and move with
    every animation. Body regions under a garment are hidden.
- **The world around Dunhuang Gate.**
  - A 1.28 × 1.28 km heightfield with PBR splat texturing and LOD chunks.
  - The walled city has four gate towers, the governor's hall, pagodas,
    paifang arches, merchant streets, market stalls and lanterns that light up
    at dusk.
  - Dense districts: about 80 houses in walled blocks with alleys, shop rows
    along the avenues, and gold, jade, red and blue glazed roofs.
  - Landmarks: an imperial palace compound (gold roofs, terraces, side halls),
    a four-storey inn (two in the city), a walled caravanserai with corner
    towers and arcades, a jade temple, pavilions and a drum tower.
  - A stone canal crosses the city east-west, with quays, mooring rings and
    three bridges.
  - A river and lakes with an animated water shader, and a timber bridge.
  - Trees, bushes, rocks and grass.
  - A 24-minute day/night cycle.
  - Named NPCs: guards, the governor, a merchant, a smith and townsfolk.
    - Two guards stand upright just inside each gate, either side of the
      passage, facing into the city.
    - The merchant, the smith and the townsfolk stand in front of shop doors;
      the governor stands at the steps of his hall.
    - Every market stall has a seller (decoration only: no name, no click,
      but solid). Each of the 32 sellers wears its own outfit: one of the
      Blender-made garment sets of the body, recoloured with its own palette,
      with its own hair, skin and headwear (`World._vendor_look`).
  - The flanking towers at the gates join the gatehouse and the wall
    without gaps.
- **The east: the Nightshade Ravine and Constantinople** (`Terrain._east`,
  `Constantinople`; models from `tools/pc/build_ottoman.py`).
  - The terrain runs on east past the old border (x -640…1600, z ±640) as
    one heightfield, so the server, the walls, the map and the minimap all
    cover it. The east is mountains; the ravine, the city plateau and the
    plains round the city (`Terrain.PLAINS`) are cut out of them.
  - The Caravan Road (the east road) runs into the Nightshade Ravine: a
    track about 20 m wide wandering between sheer walls 70-120 m high,
    stepped with ledges, opening into four hollows. Its rock is darkened
    in the terrain (vertex tint) and, down in it, the light dims, the fog
    thickens and colours drain (`World.gloom`, from `Terrain.ravine_at`).
    Braziers burn along the track day and night with flickering light; a
    ruined watch post at the mouth, gibbets with cages, wrecked carts,
    bones, broken columns, dead trees and fallen rock line the way. The
    ravine is a quiet passage: no monsters live in it.
  - The Plains of Constantinople: open grassland north, east and south of
    the city's walls, reached through its north, east and south gates.
    Monsters, Lv 30-58, one field for each tier of the city's gear (Lv 32,
    42, 52): in the north (Lv 30-40) Canyon Marauders and their archers,
    Cave Spiders, Red Golems and Warlord Kasgar (Lv 40); in the south
    (Lv 40-49) Mine Raiders, Ravine Widows, Bone Soldiers and the Echo
    Wyrm (Lv 48); to the east (Lv 50-58) Rubble Golems and Plateau Hyenas.
    These levels are set for the PC and Unity clients in
    tools/pc/export_logic.mjs (PLAINS_LEVELS).
  - The far plains, beyond those fields: the corsairs' landing in the north
    (Corsairs, Corsair Gunners and Captain Vane), ice golems and flame
    golems in the north-east, magma scorpions in the south-east, and in the
    far north-east the **Sun Altar** (`Outskirts._sun_altar`): a ring of
    standing stones and broken columns with a gate to the north-west, an
    altar and a fire light, where Sun Guardians keep the **Celestial Colossus**,
    the Lv 60 world boss. A monster may name its own `respawn` seconds in
    the data: the Colossus wakes two minutes after it falls
    (`export_logic.mjs`), everything else after the usual few seconds.
  - Two caravan masters stand across the road from the teleporters
    (Hong in Dunhuang, Yusuf in Constantinople). The caravan trade itself
    is only in the Unity client's single-player rules (see
    `unity/README.md`); here and on the game server they are townsfolk.
  - Constantinople, the Ottoman city at the road's end, on a level plateau.
    Land walls of limestone banded with brick, square and octagonal
    towers, a lower outer wall before the west side; four gates: the great
    triple-arched marble gate on the west and lesser gates north, south
    and east. The avenue bends gently from the great gate past the plaza
    to the palace gate (octagonal towers with pointed lead caps, a
    portico of marble columns, a cypress garden behind); streets wind to
    the other gates and lanes link them. The plaza: an obelisk, a square
    fountain kiosk, two arcades of shops with sellers, stalls. The great
    mosque: a central lead dome on a drum of windows, half domes and
    exedrae, weight turrets, corner domes, arcaded side galleries, a court
    ringed by a domed arcade on marble columns round an ablution fountain,
    four minarets with galleries on corbels and tall lead spires. A
    covered bazaar under lead domes, a two-storey caravanserai round a
    court, a bath house with glass oculi, a neighbourhood mosque with a
    domed porch and its graveyard, a round watch tower. Timber houses
    (konak, eight kinds) line every street facing it: stone ground floors,
    jettied upper floors in painted weatherboarding with white trim, sash
    and latticed windows, bay windows on braces, broad eaves, hipped clay
    roofs and chimneys. Plane trees and cypresses fill the gaps; iron
    lamps light the streets at dusk. The models are smooth-shaded where
    curved, with real open arches and windows built out from the walls.
  - People: Janissaries at all four gates and the palace gate; the
    armorer, the swordsmith, the jeweller, the herbalist and the smith keep
    shops on the plaza; townsfolk in the streets. The herbalist and the
    smith sell what Dunhuang's do; the other three keep **wares of their
    own, at levels 32, 42 and 52** (shop ids `c_armorer`, `c_weaponsmith`,
    `c_jeweller`; Dunhuang's merchants do not sell them):
    - the armourer: nine sets, six pieces each, every piece a mesh of its
      own on both bodies (`tools/pc/city_armour.py`, called by
      `build_characters.py`; meshes `A_<kind><4|5|6>_<slot>`). Each set
      has an outline and colours of its own: layered pauldrons, plates
      and panels hanging from the belt, tall helmets and crowns, capes
      and wings. Heavy armour: Sea-Wall (sea steel and teal: stepped
      square pauldrons, six lamed tassets over a skirt, a fin helm),
      Cataphract (black scales, gold, a crimson cape and plume on a
      spired helm), Sunforged (white gold: winged pauldrons, sharp
      tassets, a crown of rays, an amber cape). Protectors: Tidehunter
      (sea green and coral: a baldric, a sash, coat tails, one great
      barbed pauldron), Lionguard (tawny leather: a lion-head helm, a
      mane, a kilt of tongues, a pelt), Dawnfeather (azure and white:
      two wings on the back, tail feathers). Garments: Seafoam (white
      and navy: trumpet sleeves, an overskirt of petals, a shell fan),
      Imperial Brocade (purple and gold: a closed crown, a trailing
      ivory mantle), Sunveil (vermilion: a rayed halo, an overskirt of
      flames, a flame crown);
    - the swordsmith: a jian, a longsword, a bow, a round shield and a
      kite shield at each level, fifteen models in three themes
      (Tidewatch: sea steel, silver, teal; Porphyry: purple and gold;
      Sunfire: white gold and amber), made by `build_shop_weapons.py`;
    - the jeweller: three sets of earrings, necklace and ring (Tidewatch
      Pearl, Porphyry Signet, Sunfire Halo), made by
      `build_shop_jewelry.py`.
    `tools/pc/tests/citygear_test.gd` checks the three shops. Dying past the ravine's middle brings you back inside the
    great gate (`Player.town_spawn`).
  - The world map and the minimap draw the city (walls, towers and gates,
    streets, domes, minarets, roofs) and the ravine road; the area name
    shows "Nightshade Ravine", "Plains of Constantinople" and
    "Constantinople".
- **City teleport** (`TeleportDatabase`, `TeleportManager`, `TeleportWindow`,
  `TeleportGate`, `TeleportEffect`): a teleporter and a round platform stand
  in each city (Teleporter Mei Lan in Dunhuang, Teleporter Selim on the
  plaza of Constantinople).
  - Click the teleporter, or press E or G by it or on its platform: the
    window shows the destination with its picture, the fee (2,500 gold a
    journey) and your gold, with Confirm and Cancel; Confirm is off and a
    warning shows when the gold is short.
  - Online the game server decides: it checks that you stand by that city's
    teleporter, that the route exists and that you can pay, takes the fee,
    moves its own copy of the character and saves it. Single player runs
    the same rules locally. The client only plays the spell (the character
    stands locked while it gathers), the fade and the arrival on the other
    platform with the camera behind.
  - A new city is one more entry in `TeleportDatabase.CITIES` and `LINKS`.
  - Tests: `teleport_test` (the server over real UDP, 23 checks) and
    `teleport_ui_test` (the real game window, 18 checks).
- **The land outside the walls** (`Sites`, `Outskirts`, `Horizon`, `Wilds`,
  `Nature._regional`; models from `tools/pc/build_outskirts.py` and
  `tools/pc/build_wilds.py`).
  - Settlements and landmarks, each on a levelled pad with uneven edges and
    its own ground (`Sites.SITES`, shaped into the terrain by `Terrain`):
    - Bandit Road: the Bandit Stockade (palisade ring, two watchtowers, the
      chief's round tent and six ridge tents, a campfire with a light,
      weapon racks) and a wrecked caravan by the road.
    - Singing Dunes: the Ruins of Kelan (rammed-earth walls and corners, a
      gate, a stupa, broken and fallen columns) and the Crescent Oasis (a
      pond, date palms, a well with a sweep, a caravan camp).
    - Pinewind Heights: the Pinewind Shrine (a ruined hall and pagoda, a
      paifang, stone lanterns) and the woodcutters' huts with log piles.
    - Jade River: Reedwater village (houses, a water mill on the bank, a
      pier with two boats, crop and wheat fields, fences, haystacks).
    - Roads: the North Waystation (inn and stables), beacon towers on four
      hills, signposts outside the gates and milestones every 110 m.
  - Boss arenas, each round its boss's spawn point: Tusk Wallow (Old Tusk:
    a giant ribcage and tusked skull, a ring of broken columns), Moonfang
    Circle (standing stones with two lintels and a moon altar with a blue
    light), the Matriarch's Nest (webbed cocoons, bones) and the Colossus
    Arena (a ruined amphitheatre of five wall arcs, a fallen statue, a ring
    of broken columns, bones).
  - Solid pieces collide on the client and on the server (the server world
    builds them too), and monster spawns are pushed out of them.
  - The world map draws every piece with its own icon, and the site names.
  - The rim: the mountains round the region rise from a foot that wanders
    120-200 m in and out with the bearing, with rounded corners and valleys
    left open round every monster ground and site, so neither the land nor
    the map shows a square frame (`Terrain.rim`).
  - Distant ranges beyond the border: one ring mesh from the terrain's edge
    out to 2.35 km, ridged peaks with snow, hazed in the colour of the
    hour's fog (`Horizon`, `shaders/horizon.gdshader`).
  - The edge: invisible walls stand at `Terrain.WALK_LIMIT` (36 m inside the
    border, behind the mountains), and the server refuses any position
    past it.
  - Brooks (`Terrain.STREAMS`): Pinewind Brook, Willow Creek, Ashen Run and
    Dune Spring run from spring ponds through the green land into the river
    and the lakes, in valleys as wide as the land is high (gentle in the
    lowlands, a ravine in the foothills), with pebbly beds. The area name
    shows the brook's name.
  - Bridges (`Terrain.bridges()`, built by `World._build_bridges` on the
    client and the server, drawn on the map): 8 in all. Every road over
    water has one: the timber bridge on the river and a stone arch bridge
    on each of the four road crossings of the brooks; three arched timber
    footbridges carry the field paths over Pinewind Brook, Willow Creek
    and the river below Reedwater. Monsters do not spawn in the brooks.
  - The green land: everything between the far-western dunes and the pines
    is grass. The photo grass of the terrain is tinted green per layer
    (`layer_tint` in `shaders/terrain.gdshader`), bare earth is rare, the
    dunes have drawn back to the far west with a drier fringe, and a dense
    grass carpet grows round the camera (`GrassField`,
    `shaders/grass_field.gdshader`): one MultiMesh of blade clumps follows
    the camera in grid steps, each clump anchored to its world cell and
    lifted onto the terrain in the shader, growing only where the terrain
    is grass. Its radius and density follow the graphics level (26 m on
    Low, 40 m Medium, 55 m High, 70 m Ultra).
  - Region plants: willows and reeds on every shore (river, brooks, lakes,
    ponds), rows of poplars along the roads through the green land, tamarisk
    shrubs on the dunes, and 72 wild-flower patches, most in the eastern
    meadows (poppies, buttercups, chamomile, irises;
    `shaders/blossom.gdshader`).
  - The dunes: sharper barchan-like crests, four sandstone arches (they
    collide) and camel skeletons, and sand that blows past the player in
    streaks and dust veils while they are in the dunes.
  - Life (client-side decoration; it does not affect play): two flocks of
    sheep and two herds of horses that wander, stop, graze with their heads
    down and look about, and five flocks of birds circling over the river,
    the meadows, the pines, the oasis and the steppe by day.
  - Region ambience: a base wind and five layers (sand wind, meadow birds,
    river water, pine wind with a cuckoo and a woodpecker, night crickets)
    crossfade by where the player stands and the hour (`Wilds.weights_at`,
    `Sound.set_ambience`).
  - Terrain LOD fix: chunks no longer vanish at the switch distance after a
    jump (teleport, respawn), and steep rim chunks have deeper skirts.
- **Movement and camera.**
  - Move by clicking on the ground (there are no movement keys).
  - MMO camera: right-drag to orbit, mouse wheel to zoom. It does not pass
    through walls.
- **Monsters.** 134 monsters in 25 spawn zones, Lv 1–25:
  - Steppe Boar and Red Fox, Lv 1–3
  - Sand Jackal, Lv 4–6
  - Bandits and bandit archers, Lv 7–9
  - Wolves, cave crawlers and pine spiders, Lv 10–12 (Old Tusk, boss)
  - Kelan sands (far west): scorpions and sand guardians, Lv 13–18
  - Ashen thicket (far east): shadow wolves and cultists (Moonfang, boss)
  - River marsh, southern foothills and Redstone draw, Lv 19–25: marsh boars,
    reed stalkers, leopards, pass wardens, gorge stalkers, red scorpions
    (Matriarch and Colossus, bosses)

  The world map (M) shows each hunting zone with its monster levels.

  Their AI wanders, aggressive species notice the player, chase, attack, leash
  back home, die, and respawn after `RESPAWN_SECONDS` (3 s). The same AI runs
  on the game server (`monster.gd`):
  - they look around 8 times a second (not every frame), staggered so that
    monsters do not all look in the same frame;
  - they only notice a player they can see: two rays (chest and head height)
    against the world (walls, buildings, terrain);
  - after noticing they turn towards the player for 0.3 s before charging, so
    a player who walks past at the edge of the range has time to react;
  - a stuck guard: a monster that makes less than 0.5 m of progress in 2 s
    gives up a wander point, stops a chase and walks home, and one that
    cannot walk home is put back at its spawn with full HP.
- **Monster models.** The six creature bodies (boar, wolf, big cat, spider,
  scorpion, golem) are free CC0 models from the Mint library
  (mint.gg/free-3d-models), rigged onto the project's own monster skeletons
  and animations (Idle, Walk, Run, Attack, Hit, Death) by
  `tools/pc/rig_mint.py`:
  - each model is cut to a game budget (about 9 000 triangles, 1024 px
    textures);
  - the skeleton is stretched to the model and every leg is moved onto the
    model's own foot before skinning;
  - each species still gets its own tint (shadow wolf, sand jackal, red
    scorpion...) through the "Fur" material.
  Sources, slugs and the licence are in `tools/pc/mint_sources.json`;
  re-run with
  `blender -b --factory-startup --python tools/pc/rig_mint.py [-- name ...]`.
- **Monster attacks.** Every creature has three attacks (Attack, Attack2,
  Attack3), picked at random for each swing. Each has a wind-up, a fast
  strike with an overshoot, a follow-through and a slow recovery
  (`tools/pc/anim_kit.py`, keyed every frame):
  | Model | Attack | Attack2 | Attack3 |
  |---|---|---|---|
  | boar | crouch and lunging bite, head shake | head-down charge and tusk toss | two snapping bites |
  | wolf | crouch and lunging bite, head shake | rears up, rakes down with a fore paw | two snapping bites |
  | big cat | crouch and lunging bite, head shake | rears up, rakes down with a fore paw | crouch, leap and land on the prey |
  | spider | rears up, plunges the fangs | stabs with the left, then the right front leg | crouch, leap, land fangs first |
  | scorpion | cocks the tail, holds, stings over its head, quiver | left then right pincer, body twisting | seizes with both pincers, then stings |
  | golem | both fists overhead, held, slammed down | winds back, right hook across | lifts a foot high and stamps |
  The damage lands at the moment of the strike: 0.35 s for the quadrupeds,
  0.38 s spider, 0.45 s scorpion, 0.55 s golem (`CreatureModel.HIT_TIME`;
  the server uses the same timing). Checked by `mobanim_test`.
- **Combat.**
  - Uses the shared combat rules (`Rules`, a 1:1 port of the web logic):
    hit/miss, crits, mitigation, EXP and level-ups, gold and loot drops,
    and a death penalty with return to the city.
  - Targeting: click a monster, or press Tab for the nearest one.
  - Attacks: double-click or F starts auto-attack. Keys 1–4 use the
    archetype's skills (strike, area, buff), with MP costs and cooldowns.
  - Q / E drink potions.
- **HUD.**
  - Character status frame in the top-left corner:
    - a round, live 3D portrait of your character in a forged metal ring;
    - the name, and the level ("Lv. 43");
    - HP and MP bars with current / maximum numbers.

    The bars ease to new values. A pale trail shows what was just lost, HP
    pulses when it drops below 25%, and the ring flashes on level-up. All of
    it is drawn with shaders in `shaders/ui`, with no external textures.
    `scripts/ui/character_status.gd` provides `set_character_name`,
    `set_level`, `set_hp`, `set_mp`, `set_exp` and `set_appearance`.
  - Bottom action bar across the whole screen (`scripts/ui/skill_bar.gd`):
    - left: gold, level and EXP percentage;
    - centre: twelve hotkey slots 1–0, Q and E. Slots 1–4 hold the class
      skills, 5 is attack, Q / E are HP / MP potions with their counts, and
      6–0 are empty for now. Icons are drawn procedurally
      (`scripts/ui/skill_icon.gd`). A radial shader sweep shows cooldowns;
      slots dim when locked by level, MP or an empty potion stack;
    - right: MENU with round buttons for inventory, world map and the system
      menu;
    - underneath: a thin full-width EXP bar with the percentage and numbers.
  - Chat window in the bottom-left corner (`scripts/ui/chat_window.gd`):
    - tabs All / Local / System / Combat;
    - Enter opens the input line, Enter sends, Esc cancels;
    - commands /help, /clear, /pos, /time, /who;
    - game messages go to System or Combat (damage, EXP, loot).

    There is no server yet, so only your own lines appear under Local. No
    other players' messages are shown or faked. While you type, the
    hotkeys are ignored.
  - Target frame and floating damage numbers.
- **Gold economy** (`scripts/logic/economy.gd`). Every balance read and every
  purchase goes through `Economy`.
  - `const TEST_MODE := true` (test build):
    - the balance shown everywhere is 999,999,999;
    - purchases cost nothing;
    - the character's real gold (`c.gold`) is never reduced by purchases, but
      loot gold is still added to it.
  - `TEST_MODE := false`:
    - purchases deduct the price from the real gold;
    - a purchase is refused if the character cannot afford it.

  Switching the flag back is all that is needed to return to the normal
  economy. Prices always come from the shop catalogue, never from the UI.
- **Armor merchant** (Armorer Gao Jin, standing in front of his clothing shop
  on the east side of the plaza in Dunhuang Gate). The shop is a
  project-original Blender model (`tailor_shop` in
  `tools/pc/build_architecture.py`): an open front with a counter, robes on
  stands, shelves of silk bolts, hanging garments and a signboard.
  - Open the shop by walking up to him and pressing **G**, or by clicking him:
    the hero walks over and the shop opens on arrival.
  - Tabs ARMOR / PROTECTOR / GARMENT each keep their own filter and
    selection.
  - Each tab has three sets (Lv 1–8, 9–16, 17–24) × Head, Shoulder, Chest,
    Legs, Hands, Foot: 54 items in all (`scripts/logic/armor_shop.gd`).
  - Compact merchant window (`scripts/ui/shop_window.gd`): tabs, a 4 × 4
    item grid with page arrows, a buy-back row, the gold line and a Buy
    button. Hovering an item shows its details (level, Phy/Mag Def, extra
    stats, price). The bag opens next to the shop.
    - Click selects, double-click or right-click buys.
    - Every item icon is a real 3D render of that piece
      (`scripts/ui/armor_icons.gd`, rendered once and cached).
  - Items go into the bag and can be worn from the inventory.
  - Pieces above your level can be bought but not worn: equipping is refused
    with a message and the piece stays in the bag.
  - Physical defence adds to DEF. Magical defence is a new stat (M.DEF in the
    inventory) that reduces magical hits; current monsters only deal physical
    damage.
  - **Selling:** while the shop is open, right-click a bag item or drag it
    onto the shop. The whole stack is sold for the item's value
    (`Economy.sell_price`); the gold always goes to the real wallet, even in
    `TEST_MODE`. Worn items must be taken off first. The last 5 sales stay
    in the buy-back row and can be bought back at the price they were sold
    for, paid from the real wallet (also in `TEST_MODE`, so selling and
    buying back cannot create gold).
  - **Worn armor changes the character's look**: every piece (3 categories ×
    6 slots, both bodies) is modelled in Blender from the body, like the
    clothes. Armor is laced lamellar with pauldrons and a crested helmet,
    Protector is leather with a short skirt, Garment is a cloth / silk robe
    with a long skirt and hood. The level band sets the colours
    (`scripts/character/armor_visual.gd`). A worn piece replaces the look's
    clothes in its slot, and a head piece hides the hair.
  - Gate guards wear the Lamellar set, the governor a Moon-Silk robe and
    bandits leather; other NPCs use the six looks.
  - The armorer is a redesigned Quaternius warrior (`tools/pc/build_armorer.py`,
    Blender): bronze-and-steel recolour and a smith's hammer instead of the
    sword. He stands upright (idle only).
- **Weapon merchant** (Weaponsmith Tie Shan, standing in front of his forge
  across the east-west avenue from the armorer, on the plaza in Dunhuang
  Gate). Talk to him with **G** or by clicking him, as with the armorer.
  - The forge is a project-original Blender model (`weapon_shop` in
    `tools/pc/build_architecture.py`): a stone ground storey with an open
    timber front, a glowing hearth with a hood and a tall chimney (with a
    real orange light), bellows, an anvil with a hot blade on it, a quench
    trough, racks of swords and spears, bows and shields on the walls, a
    counter with blades, display stands and spear barrels outside and a
    signboard with crossed blades.
  - The weaponsmith is a redesigned Quaternius monk
    (`tools/pc/build_weaponsmith.py`, Blender), so his face and build differ
    from the armorer's: bald, with a full dark beard (the bead necklace is
    removed), a soot-dark tunic, a leather smith's apron with straps and
    rivets, and a forging hammer and tongs on his belt. The source's idle is
    a fighting stance, so he has his own upright idle (arms down, breathing).
  - Tabs BLADE / SWORD / BOW / SHIELD (`scripts/logic/weapon_shop.gd`): each
    class has its own weapons at Lv 1, 8 and 20, every one a different
    project-original Blender model (`tools/pc/build_shop_weapons.py`,
    `assets/weapons/shop/`). Like the armour shop, the 15 items are generated
    at start-up and registered into the item table:

    | Class | Lv 1 | Lv 8 | Lv 20 |
    |---|---|---|---|
    | Blade Warden (jian) | Bamboo Grove Jian | Azure Cloud Jian | Crimson Phoenix Jian |
    | Blade Warden (round shield) | Rattan Shield | Horned Qilin Ward | Vermilion Sun Shield |
    | Iron Knight (longsword) | Militia Arming Sword | Knight-Captain's Sword | Dawnbreaker Claymore |
    | Iron Knight (kite shield) | Oak Heater | Lion Kite | Aegis of Dawn |
    | Wind Archer (bow) | Hunter's Shortbow | Crimson Lacquer Recurve | Celestial Dragon Bow |

    - The shields are sculpted: `relief()` in the build script displaces a
      painted sheet (beast mask, sun rays and flame crown, lion head, sun
      medallion), then decimates it; the painting keeps the fine detail.
    - A worn weaponsmith item is the model in the character's hand (and on
      the inventory preview); other weapons keep the class's default model
      (`Props.held`, `Avatar.hold_equipment`). Bag and shop icons are
      rendered from the models.
    - Every held model sits in the fist (`Avatar.mount`, by kind from the
      file name): a sword or jian is gripped at its hilt with the blade out of
      the thumb side; a shield is held by its inner handle, the inside against
      the forearm and the face pointing outward; a bow is held at its grip
      with the string toward the archer.
    - The older G1–G6 weapons stay in the game as monster drops.
    - Buying, selling and buy-back work as in the armor shop (same window,
      `scripts/ui/shop_window.gd`; the shop list is in `scripts/logic/shops.gd`).
  - **Enhancement glow +1 … +10** (`scripts/character/weapon_glow.gd`,
    `shaders/enhance_glow.gdshader`). A worn piece's + level is kept in
    `equip_plus` (slot → level); in the bag it rides on the entry as
    `{key, n, plus}`, and equipping or unequipping moves it along
    (`Items.plus_of` / `Items.set_plus`). The tooltip shows "+N" after the
    name. The held model glows by level:
    +1 Silver sheen, +2 Bright sheen, +3 Frost edge, +4 Azure aura,
    +5 Azure pulse (with a light from here on), +6 Violet aura,
    +7 Violet surge (sparks from here on), +8 Golden flow, +9 Phoenix flame,
    +10 Radiant (rainbow, a wide halo, a strong light and a burst of sparks).
    The steps at +5, +7 and +10 are made clearly stronger than the ones
    before them (`WeaponGlow.light_energy`, `WeaponGlow.sparks`).
    The glow is an additive pass over the weapon's own materials (rim light,
    a sweeping band, flowing streaks, a pulse). Alchemy (below) raises the
    level; every level adds 8 % to the piece's base stats.
  - Round minimap in the top-right corner. It shows the area name, the X / Y
    coordinates, a compass ring, monster and NPC dots and the player arrow,
    and it can be zoomed with + / −.
- **World map (M).**
  - An illustrated, hand-drawn style map generated from the real world
    (`WorldMapArt`, `shaders/map_paper.gdshader`). The minimap uses the
    same picture.
    - Land: soft painted colours (no stepped bands) and relief light from
      the north-west. Contour lines fade out on flat ground. Forests have a
      crown texture and sand has ripples. Water shades from shallow to
      deep, with shore lines and a pale beach.
    - Mountains: spaced by height (big peaks stand alone, foothills fill in
      between, no rows of equal triangles). Each has its own ridge line,
      lit and shaded faces, hatching and snow on the highest peaks.
    - Vegetation: forests of round crowns and conifers, groves and
      river-side trees, dune crests with shaded lee sides, grass tufts.
    - Smooth roads with edges and wheel ruts, and the timber bridges.
    - The city from its real layout (`City.footprints`):
      - every building's footprint with a hipped roof in its own colour;
      - the palace and the caravanserai as courtyards, pagodas as
        octagons, market stalls with striped awnings and wells;
      - the avenues, the plaza, the canal and its three bridges;
      - the walls with battlements, the towers and the four gatehouses.
    - A compass rose with degree ticks, a scale bar, a scroll title, and a
      frame with a segmented border and corner rosettes.
    - The texture is 3072 px from the Medium preset up (sharper when
      zoomed) and 2048 px on Low.
  - The region borders bend naturally in the world itself, not only on the
    map (`Terrain._warp`). This covers the desert, the eastern meadows, the
    northern mountains and the rim. Outside the walls the city plateau now
    slopes back into the land along the distance to the walls, so the
    corners are round and its reach varies. Only a strip round the walls
    is paved; before, a large square of paving surrounded the city.
  - The player's live position is shown as an arrow pointing the way they
    face.
  - Region and hunting-zone labels show the monster levels.
  - Mouse wheel zooms, dragging pans, and "Centre on me" recentres the map.
  - A menu (Esc) with Character Select / Quit.
- **Inventory (I or B).**
  - Three bag pages of 4 × 8 slots (96 in total) and the gold total.
  - The character is shown in 3D: turn it with the arrow buttons or by
    dragging it.
  - 12 equipment slots around the character: weapon, shield, head,
    shoulders, chest, hands, legs, feet, earring, necklace and two rings.
  - Drag and drop moves, stacks or swaps items, and equips or unequips them.
    Double-click or right-click uses a potion, equips an item or unequips it.
  - Class and level requirements are checked. Equipment bonuses (attack,
    defence, HP, MP, critical, speed) count in combat.
  - Tooltips show each item's stats.
  - Item icons are original vector drawings.
  - Head, shoulders, hands, legs, earring and necklace items do not exist in
    the game data yet, so those slots stay empty for now.
- **Item Mall** (F10, or the Mall button in the menu bar):
  - It first asks "Enter Item Mall": Yes opens it, No closes the question.
  - Categories:
    - **Avatar** has three tabs: Hat, Dress and Attachment.
    - **Pet** has three tabs: Growth Pet, Ability Pet and Vehicle.
      - Ability Pet: Honey Bee, Jewel Hummingbird and Skating Penguin. These
        pickup pets collect the gold and items that drop near you.
      - Growth Pet: Loyal Shiba. This attack pet runs to the monster you are
        fighting and bites it (damage from your attack; the monster keeps
        attacking you). The model has no running clip, so the game builds
        a trot from its standing pose (diagonal legs together, folding
        joints, a wagging tail).
      - **Ten more pets**, each a different animal with its own abilities
        (`ItemMall.PETS`; the first four pets keep the defaults: 14 m, 9 m/s;
        40 % of your attack every 1.5 s, 5 % critical):

        | Pet | Kind | What makes it different |
        |---|---|---|
        | Sunny Corgi | pickup | searches 18 m around you |
        | Swift Ferret | pickup | fastest (14 m/s), searches 12 m |
        | Truffle Piglet | pickup | takes gold first, then items |
        | Tabby Kitten | pickup | takes items first, then gold |
        | Ember Red Panda | pickup | widest search (22 m), slow (7.5 m/s) |
        | Bengal Tiger | attack | 75 % of your attack every 2.2 s; 35 % chance to make the target bleed |
        | Frost Lynx | attack | 35 % every 0.9 s, 30 % critical bites |
        | Crimson Fox | attack | 30 % every 1.0 s; 40 % chance to slow the target by 30 % for 3 s |
        | Brown Bear Cub | attack | 65 % every 2.4 s; 15 % chance to stun for 1.2 s |
        | Painted Wild Dog | attack | 45 % every 1.3 s; +60 % once the target is below half health |

        The models are CC0 animals from Mint (corgi, ferret, piglet, kitten,
        red panda, Bengal tiger, Canada lynx, red fox, brown bear cub,
        African wild dog), rigged onto the project's own four-legged
        skeletons by `tools/pc/rig_pets.py` with Idle, Walk, Run and three
        attacks; each bite plays one of the three at random. The leg swing
        is scaled per animal (`stride`) so short legs and round bodies do
        not stretch. Bite effects use the skills' status effects (bleed,
        slow, stun, with the monster's resistance). Online, the server's copy
        of the pet bites (the same code), so the effects are real there too.
      - **Attack pets grow** (`PetGrowth`). Every attack pet starts at
        level 1.
        - While it is out, it gains the same EXP as you from each kill,
          alone or as a party share.
        - It can never be above your level, nor above the game's last
          level (`Game.level_cap()`, 24 in chapter 1). At your level its
          EXP stops one point short of the next level, so it levels up with
          you.
        - From level 1 to the last level:

          | Stat | Level 1 | Last level |
          |---|---|---|
          | Model size | 60 % | 125 % |
          | Bite damage | 55 % of its listed share of your attack | 130 % |
          | Bonus damage | +3 per level | +3 per level |
          | Time between bites | 120 % of its own | 80 % |
          | Critical chance | its own | +6 points |
          | Effect chance | 60 % of its own | 120 % |

          The pet's level is also used for its hit chance and the
          level-difference rule.
        - Where it shows:
          - the pet's name tag reads "Lv N";
          - its portrait (left of the minimap) shows an EXP bar;
          - the pet window's Info page shows level, EXP, the current bite
            numbers and size.
        - A level-up plays a growth pop, "Pet Lv N!" and a message.
        - The level is saved per character in `c.pet_lv`. Online the
          server counts the kills, so the server's copy grows and the
          client receives it with the character sync.
        - Pets bought before this change start at level 1.
      - **Vehicle: ten mounts** (`ItemMall.PETS`, `kind "mount"`), paid in Silk:

        | Mount | Silk | Speed |
        |---|---|---|
        | Desert Arabian | 1 800 | +70 % |
        | Black Stallion | 2 200 | +75 % |
        | Steppe Wild Horse | 1 500 | +65 % |
        | Silk Road Bactrian (two humps) | 1 600 | +55 % |
        | Desert Dromedary | 1 500 | +55 % |
        | Highland Yak | 1 400 | +50 % |
        | Savanna Zebra | 1 700 | +65 % |
        | Frost Reindeer | 1 900 | +60 % |
        | Siberian War Tiger | 2 600 | +70 % |
        | Dire Wolf | 2 400 | +65 % |

        - Double-click the mount's item (or press Ride in the mall) to get on;
          again to get off. Attacking, casting or dying gets you off first.
        - Riding is server-side: the server keeps `pets_out.mount`, uses the
          faster speed when it checks your moves (`Player.move_speed()`), and
          sends the mount in your look, so other players see you riding.
        - The rider sits on the mount's back (`Mount`, the seat measured on
          each model) with a riding pose: legs spread round the barrel,
          knees bent, heels down (`PoseLayer`). The mount walks, trots or
          gallops to match your speed; the horses use a four-beat walk and a
          real gallop (diagonal pairs with a lead leg).
        - The bodies are Mint.gg CC0 models, rigged onto the project's own
          quadruped skeletons and animations by `tools/pc/rig_mounts.py`.
      - A bought pet's item goes into the inventory and stays there.
        Double-click it (or press Call pet in the mall) to call the pet;
        double-click again to send it back. One pickup pet and one attack
        pet can be out at the same time, and they come back when you log in.
        Right-click also calls it.
- **Pets next to the minimap:** each pet that is out shows a portrait left of
  the minimap: its picture in a frame (gold for pickup, red for attack), its
  name, and for a pickup pet a bar of how full its storage is (red when
  full). Click the portrait to open the pet's window:
  - **Info:** picture, what the pet does, and Send back.
  - **Storage** (pickup pets): everything the pet picks up goes here, not
    into your bag. It has 3 pages of 7 × 4 slots (84). Gold is kept as one
    stack. Double- or right-click a slot to take it (gold goes to the wallet,
    items to the bag; what does not fit stays with the pet). Drag to
    rearrange. Take All and Auto Sort (gold, boss trophies, equipment by
    grade, materials, potions).
  - **Pick Filter** (pickup pets), saved with Confirm:
    - General: pickup On/Off, Gold, boss trophies.
    - Equipment: grades G1–G6 (by item level: 1, 8, 20, 35, 45 and 55 and
      up), and the kind (eastern/western weapons and armour, bows, archer
      robes, shields, boots, rings, armour-set pieces, jewellery).
    - Materials: hides and pelts, monster parts, ores and gems, insignias.
    - Others: HP potions, MP potions, other items.
    - The options come from what monsters drop now (levels 1–60), and all of
      them start on. A pet leaves a drop it may not take, or one with no room
      in its storage, on the ground for you.
  - Like the rest of this preview, the pet's storage is saved locally with the
    character; there is no server for it yet.
- **Jewelry shop** (Jeweller Lan Yue, on the west side of the Dunhuang Gate
  plaza; the well moved a little to make room). Talk with **G** or a click.
  - Tabs EARRING / NECKLACE / RING (`scripts/logic/jewelry_shop.gd`), three
    sets at Lv 1, 8 and 20: Caravan Copper (copper, bronze coin, turquoise),
    Silver Lotus (silver, jade, lotus) and Golden Phoenix (gold, ruby, pearls,
    phoenix feathers). Any class can wear them. Earrings give magic defence
    and critical chance, necklaces HP and magic defence, rings MP and
    critical chance. Buying, selling and buy-back as in the other shops; the
    server checks the price and that you stand at the jeweller.
  - The nine pieces are project-original Blender models
    (`tools/pc/build_shop_jewelry.py`, `assets/jewelry/shop/`); the icons are
    rendered from them.
  - **Worn earrings and necklace show on the character** over whatever is
    worn (`scripts/character/jewelry_visual.gd`): an earring hangs from each
    ear lobe (Head bone); the necklace sits round the base of the neck
    (spine_03 bone), its front leaning out over the chest, and every part of
    the chain that would sink into the shoulders or the clothes is lifted onto
    them (from a height map of the visible body and clothes). Rings are too
    small to see. Other players see them too (the server sends the worn
    equipment).
  - The shop is a project-original building (`jewel_shop` in
    `tools/pc/build_architecture.py`): glass display cases, necklace busts,
    caskets, a strongbox, a balance scale and a ring-and-ruby signboard.
  - The jeweller is a redesigned Quaternius wizard
    (`tools/pc/build_jeweller.py`): smaller head, plum silk robe, silver hair,
    a scholar's cap, a jade bead necklace and a brass loupe; no staff.
- **Potion shop** (Apothecary Su He, on the south-west corner of the Dunhuang
  Gate plaza, beside the jeweller and facing the weaponsmith's forge; the
  second well moved to make room). Talk with **G** or a click.
  - Sells the **Herbal Draught** (restores 35 % HP) and the **Lotus Tea**
    (restores 35 % MP) at 30 gold each (`Shops.APOTHECARY` in
    `scripts/logic/shops.gd`; the price is the item's `price` in
    `data/items.json`).
  - Potions stack, so they are bought **by the amount**: the Qty box (with 1 /
    10 / 50 buttons) appears under the grid when a stacking item is selected,
    and the Buy button shows the amount and its total. Up to one full stack
    (50) at a time; the bag must have room for all of them (open stacks of
    the same potion count). Selling and buy-back work as in every shop.
  - Online the server does the purchase on its own copy of the character: it
    checks that you stand at the apothecary, that the shop sells the item,
    the price times the amount and that it fits, then sends the character
    back (`net_test` #42–44).
  - The shop is a project-original building (`herb_shop` in
    `tools/pc/build_architecture.py`): a dark-wood front with jade trim and a
    green glazed double roof, a counter of red and blue potion flasks (they
    glow softly), a wall-high medicine cabinet of 112 little drawers,
    shelves of flasks, porcelain jars and gourds, dried herb bundles hanging
    from the beams, a copper pot on a glowing brazier, a mortar and pestle,
    herbs drying in baskets outside, and a gourd sign. The apothecary is an
    Eastern woman in robes with a hat.
- **Loot on the ground:** gold and items from a defeated monster fall around
  its body. Walk over them or click them to pick them up, or let a pickup pet
  collect them into its storage. They disappear after one minute; for the
  last 10 seconds they blink, faster and faster (`scripts/world/drop.gd`).
  Online the game server removes them, so every player sees them go at once.
- **Wearable gear from monsters** (`scripts/logic/drop_gear.gd`): every
  monster can drop equipment of its own level range. A Lv 1–3 monster drops
  Lv 1, 2 or 3 gear, a Lv 21–25 monster Lv 21–25 gear, and so on up to Lv 60.
  - The shops and base items only exist at a few levels (1, 8/9, 17/20, 35,
    45, 55). For the levels in between, 30 lines (three class weapons, three
    class chests, shields, boots, rings, the jeweller's earrings, necklaces and
    rings, and every armour-set piece: armor / protector / garment × head,
    shoulders, chest, legs, hands, feet) get a "field" piece at every level
    1–60, generated at start-up (1 683 items). At a level where the line has
    a real item, that item drops instead.
  - A field piece's stats, price and value are interpolated by level between
    the line's items (past the last one they keep growing at the same rate).
    It looks like the line's highest item at or below its level (the same
    weaponsmith model, armour mesh, tint and icon) and is named after it:
    Sturdy / Honed / Masterwork (between two items), Ancient / Exalted (past
    the last one), e.g. "Honed Azure Cloud Jian" (Lv 14).
  - Chance per kill: normal 7 %, elite 25 %, boss 2 pieces. Class and level
    requirements apply as usual. This is in `Rules.roll_loot`, which both
    single player and the game server use.
  - Each Avatar tab has 10 items for male and 10 for female characters. Male
    items are listed on the left and female items on the right.
  - There are ten themes: ninja, wedding (groom's tuxedo / bridal gown),
    desert, carnival, vampire, wizard, pirate, royal, winter festival and
    pharaoh. That makes 60 different pieces.
  - All the pieces are original Blender models (`tools/pc/mall_models.py`).
    Garments are cut from the body and move with it.
  - Prices are in Silk. In test mode every purchase is free.
  - You can only buy items for your own body. You can still select the other
    body's items and see them on a stand-in figure in the 3D preview.
  - A bought item goes into the inventory (one bag slot; it cannot be sold).
    Double-click it, drag it onto the Avatar slots (Hat / Dress / Attachment)
    under the character in the inventory, or press Wear in the mall to put it
    on. Double-clicking an Avatar slot takes the item off and puts it back in
    the bag.
  - You can wear one item per tab:
    - A dress replaces the outfit and hides armour (stats are unchanged).
    - A hat replaces the helmet. Tiara-like hats keep the hair visible.
    - An attachment (wings, capes, katana, parrot, …) is added on top.
  - Bought items are saved with the character, along with the Buying list and
    the Obtained list.
- **Saving.** Progress (level, EXP, gold, items, HP/MP) is saved on this PC in
  the user data folder:
  - Windows: `%APPDATA%\Godot\app_userdata\Jade Caravan Online\accounts\`
  - Linux: `~/.local/share/godot/app_userdata/Jade Caravan Online/accounts/`

- **Graphics quality** (system menu, Esc → Graphics: Low / Medium / High / Ultra),
  saved in `user://settings.cfg`. The first start picks Low on an integrated
  or software GPU, High on a discrete one (`scripts/logic/gfx.gd`).
  - Low: 67 % render scale with FSR upscaling and FXAA, no SSAO or glow,
    one 1024 px hard sun shadow map out to 45 m, a lighter terrain shader
    (one texture read per ground layer instead of four, faint layers
    skipped, no normal / roughness maps), a small sky reflection map
    refreshed a slice per frame, shorter grass / tree distance, NPCs drawn
    within 45 m, lantern lights off (the lanterns still glow), 60 FPS cap.
  - **Graphics memory** (all levels): every texture on a 3D model or the
    ground (`assets/materials`, `characters`, `nature`, `creatures`,
    `pets`, `weapons`, `npcs`) is imported block-compressed with mipmaps
    (`compress/mode=2`), and the terrain's layer arrays are compressed when
    they are built (512 px layers on Low, 1024 px otherwise). They used to be
    stored uncompressed: the 60 ground and building textures alone took
    1.27 GB of graphics memory, so integrated graphics (which share a small
    slice of the PC's memory) are likely to run out and close the game while
    the world is first drawn. Measured on Low after entering the world: 1691 MB → 725 MB in all,
    textures 1260 MB → 278 MB.
  - **Weak-PC frame rate** (all levels):
    - monsters farther than 90 m from every player sleep (no physics, no
      wandering; a monster that is chasing, returning, dying or under an
      effect stays awake), and a standing monster skips its physics step;
    - a slow frame runs at most 3 physics steps on Low (4 on Medium), so a
      slow frame no longer makes the next one slower still;
    - the day / night cycle changes the sky's brightness in steps: every
      change re-filters the whole sky reflection map, which it used to do
      every frame.
    - Measured in the software-renderer test at 1280x720 on Low: the city
      went from 1.1 to 5.0 FPS, the hills from 1.3 to 6.6 FPS, the dunes
      from 1.4 to 4.8 FPS; monster physics from 35–57 ms to 3–4 ms a frame.
      (The software renderer draws on the CPU and is many times slower than
      any real graphics card; on real hardware only the ratio carries over.)
  - Medium: 90 % scale, FXAA, glow, soft 2048 px shadows to 140 m, NPCs
    within 70 m.
  - High: the full picture (4x MSAA, SSAO, 4096 px shadows to 220 m).
  - **Ultra** (never chosen automatically; for strong graphics cards), on
    top of High:
    - lighting: SDFGI real-time global illumination (bounced sunlight in
      streets and under roofs; tuned so it no longer leaves bright blotches
      on the ground), SSIL indirect light, volumetric fog with
      sun shafts (the lanterns light the haze at night);
    - glow: HDR bloom with a threshold, so only what is brighter than white
      blooms (skill effects, infusion orbs, lanterns, enhanced weapons),
      wide soft glow levels. (Auto exposure was tried and left out: with
      the day / night cycle it turned dusk into daylight.)
    - image: TAA on top of 4x MSAA, 8192 px sun shadows out to 420 m with
      soft contact-hardening (PCSS) edges, a colour-grading LUT (warm
      highlights, slightly cool shadows, soft S-curve), optional depth of
      field (Esc → Depth of field, off by default, Ultra only);
    - materials: characters and weapons get rim light, metal armour and
      blades clearcoat and a sharper metallic sheen, leather a softer
      sheen, skin subsurface scattering (`Gfx.dress`). Changing the level
      rebuilds the materials of every character on the spot.
    - Leaving Ultra restores the scene's own High look exactly (the base
      values are remembered per environment).
  - Far NPCs are hidden and their animation stops at every level. In the
    software-renderer test the same city view took 2.3 s per frame on High
    and 0.52 s on Low (about 4.5 times faster).
- Wearing an Item Mall costume no longer hides the weapon and shield in the
  hands.

## Skills, masteries and builds (chapter 1)

- **Level cap:** characters level to **60** (`LEVEL_CAP`), so that the
  gear of Constantinople (levels 32, 42, 52) can be worn. Masteries and
  skills of chapter 1 still stop at **24**: a character above 24 counts
  as 24 for them.
- **Six masteries**, each with its own icon and colour:
  - Shadowblade (dark crimson)
  - Arcanum (royal purple)
  - Phantom Marksman (emerald)
  - Inferno (fire orange)
  - Frostborn (ice blue)
  - Stormcaller (electric violet)
- **60 skills in total,** about ten per mastery. They are basic, advanced,
  passive, active, elemental, enhancement and ultimate skills, and each goes
  from level 1 to 10.
- **One data file holds every skill property:**
  `scripts/skills/skill_data.gd`. It sets damage, MP, cooldown, range,
  radius, delay, chance, duration and tick damage. The tooltip and combat
  read the same numbers.
- **Builds:**
  - **Shadow Reaper:** Shadowblade, with Inferno and Stormcaller as support.
  - **Arcane Destroyer:** Arcanum, with all three elements and the meteor.
  - **Phantom Ranger:** Marksman, with elemental arrows. This is the only
    build for archers, because they use a bow.
  - Skills outside your build stay visible but are locked, and the tooltip
    says why. They cannot be learned or used.
  - A skill whose prerequisite the build cannot learn is locked the same
    way. For example, Phantom Ranger cannot learn Frost Strike, so Frost
    Nova and Deep Freeze are also locked for it.
  - Changing build resets your skills and masteries and refunds all SP.
- **Skill points (SP):**
  - You earn SP from levelling up and from **every kill** (about 1 SP per
    30 EXP, at least 1; "+N SP" floats over your head). Your SP are shown
    bottom-left on the skill bar (where gold used to be; gold is in the
    inventory, I).
  - Learning a skill level or raising a mastery spends real SP, also in
    test mode; with too few points the Skill window says how many are
    missing.
  - Raising a mastery costs SP. A mastery cannot go above your level, and
    all masteries together cannot go above level × 3.
  - Each skill level needs a character level, a mastery level, enough SP
    and its prerequisite skills. You cannot skip a prerequisite.
- **Combat effects** are real and run in the combat code:
  - **Meteor:** falls after a delay and hits everything in its radius.
    Enhanced Meteor makes the radius larger, the delay shorter and the
    damage higher.
  - **Burn:** chance, duration, damage per second.
  - **Slow and freeze.**
  - **Chain lightning:** jumps between enemies.
  - **Stun:** the monster cannot move or attack.
  - **Bleed, shields, buffs and elemental infusion.**
  - **Weapon infusions** (Ember Brand, Rime Edge, Static Edge) burn for 10
    seconds and then go out (the flame on the weapon disappears); the skill
    has a 10-second cooldown that runs with the flame (it starts when the
    weapon catches fire), so it is ready again the moment the flame goes
    out.
  - **Buffs** (each lasts 10 minutes):

    | Buff | Mastery | What it does |
    | --- | --- | --- |
    | Killing Intent | Shadowblade | Attack power and critical chance |
    | Arcane Surge | Arcanum | Magical attack |
    | Hawk's Focus | Phantom Marksman | Bow range (+2 to +6 m) and hit rate |
    | Blazing Fury | Inferno | Fire damage on every melee hit, plus more fire damage. Phantom Ranger cannot learn it. |
    | Frost Armour | Frostborn | Defence and magic defence |
    | Galvanize | Stormcaller | Movement speed |
    | Storm Tempo | Stormcaller | Attack speed |

  - **Opening animation:** buffs, weapon infusions and Ice Aegis play an
    animation when you cast them. It takes about 0.9 s:
    1. The character raises their hands.
    2. A rune circle opens and spins under their feet.
    3. Sparks in the skill's colour are drawn into the body.
    4. The power is released as a flash, a pillar of light, a rising spiral
       of sparks and a shock ring.
    5. The buff's icon pops in as a small framed icon to the right of the character panel, with the minutes left under it. It blinks during the
       last 5 seconds.
  - Monsters resist elements depending on their type.
  - Higher-level monsters resist status effects.
  - After a freeze or stun, a monster cannot be frozen or stunned again for
    1.5 s.
  - Status effects show as icons with their remaining time, under your
    portrait and in the target frame.
- **Bow effects** (`scripts/skills/skill_fx.gd`, visual only; who is hit and
  for how much is decided by the combat code, on the server when online):
  - The archer holds the bow in the left hand and draws the string with the
    right; each bow skill nocks and shoots its own arrow: golden (True Shot,
    Horizon Shot), fire (Ember Arrow), ice (Rime Arrow), lightning (Thunder
    Arrow), explosive (Deadeye Shot), silver (Twin Arrows, Trinity Volley).
  - In flight a coloured arrow leaves a glowing ribbon that faces the camera
    and fades, sheds its own particles (embers, frost, sparkles, sparks) and
    carries a small light.
  - On impact: gold sparkles and a ring; a fire burst with embers; ice
    shards, a frost ring and mist; lightning bolts; the explosive arrow's
    blast with a shock ring and flying sparks; each with a flash of light.
  - Volleys: Twin Arrows (2) and Trinity Volley (3, then 4 and 5 as the skill
    grows) fan out by the skill's `spread` (narrow / medium / wide,
    `SkillData.SPREADS`). The number of arrows comes from the skill level
    the server holds, so a client cannot shoot more.
  - Performance: puffs and sparks come from a pool and are reused; at most
    6 effect lights exist at once and only from the Medium graphics level up;
    far from the camera (over 38 m) there are no lights, past 60 m no trail
    particles, and a window-less server draws none of them.
- **Skill window (S):**
  - **Opening:** tap S to open or close it. Holding S still walks backwards.
  - **Tabs:**
    - **Weapon:** Shadowblade, Arcanum and Phantom Marksman.
    - **Force:** Inferno, Frostborn and Stormcaller.
  - **Skill tree:**
    - Each row is one skill line. The line's icon is on the left, and the
      skills go up in level from left to right, with ADD / MAX under each
      one.
    - Arrows show the prerequisites, and empty slots are drawn as dark
      frames.
    - Skills show as locked, available, learned or maxed.
  - **Also shown:** the build, your level, the mastery levels, and a bottom
    bar with your skill points and the mastery level total.
  - **Buttons:** Raise mastery, Learn / Upgrade and Change Build.
  - **Window:** drag it by the title bar, resize it from the corner, and
    scroll the tree.
- **Tooltip:**
  - Shows the icon, the description and the requirements (✔ / ✘).
  - A CURRENT LEVEL | NEXT LEVEL table shows better values in green and
    worse ones in red.
  - It follows the mouse and stays on screen.
- **Hotbar:**
  - 12 slots, keys 1–0, Q and E, with **five pages**: F1–F5 show page 1–5
    (rebindable in Settings → Controls), ` shows the next page, and the
    ▲/▼ buttons step through them. Each page keeps its own skills. A bar
    saved with the old two pages keeps them and gets three empty ones.
  - Drag skills from the window, drag slots to move them, and drag a slot
    out of the bar to clear it.
  - Each slot shows its cooldown (sweep and seconds) and the MP it costs,
    and turns red or grey when it cannot be used.
  - The bar, all five pages and the running cooldowns are saved with the
    character.
- **TEST_MODE:** `Economy.TEST_MODE`, currently on.
  - Gold shows as 999,999,999 and nothing is deducted, so you can try every
    item. Skill points are always real.
  - Set it to `false` for normal play.
  - Chat commands while it is on: `/level N` sets the level, `/sp` shows SP.
  - Tests may set `SkillBook.free_skills` for unlimited SP.

## Alchemy and enhancement (K)

- **Window:** K, the Alchemy button in the inventory, or Smith Hadrik's
  Alchemy Shop (he sells every material). There are three tabs:
  - **Elixir:** + level, +0 to +10. +10 is the hard maximum.
  - **Magic Stone:** adds an option, such as physical / magical attack,
    defence, critical, hit, parry, HP or MP.
  - **Attribute Stone:** fire, ice, lightning, dark or earth. On a weapon it
    adds elemental damage to every hit; on armour it adds a resistance.
- **Using it:**
  - Drag items from the bag in (or click them while the window is open);
    right-click takes them out.
  - The success chance, what a failure would do and the materials needed are
    shown before every attempt.
  - Start → confirm → progress bar (Cancel is still possible) → result, with
    its animation and sounds.
  - Items in the window are locked: they cannot be sold, used, equipped,
    moved, traded or sorted.
  - The window scales down on small screens.
- **Rates** for the target level (+1 … +10): 90, 80, 70, 55, 40, 25, 15, 10,
  6, 3 %.
- **Failure:**
  - up to +3: the item keeps its level;
  - +4–6: −1;
  - +7–8: −2;
  - +9–10: the item is destroyed.
- **Helpers:**
  - Lucky (+5 %), Immortal (no destroy), Astral (no level loss),
    Protection (no loss up to +7), Enhancement Stabilizer (the elixir is
    kept on failure);
  - Advanced Alchemy (stone always takes, upper half of its range);
  - Elemental Stone (replaces an existing element).
- **The server decides:**
  - The client only sends the request.
  - The server checks it again (materials, category, caps, the +10 limit,
    locks, rate limit, not while trading) and rolls the result with a
    cryptographic RNG.
  - It saves the character before answering, so a disconnect cannot
    duplicate or undo a result.
  - Every attempt is logged to `user://logs/alchemy.log` on the server.
  - In single player the same rules run locally.
- **Admin settings:** `data/alchemy.json` holds the rates, failure rules,
  destroy on/off, materials, stone ranges and caps, cooldown and sounds. A
  copy at `user://alchemy.json` on the server overrides it without a rebuild,
  and clients receive the server's copy when they enter the world.
- **Tests:** `tools/pc/tests/alchemy_test.gd` (43 checks).

## Character window and STR / INT (C)

Press **C** to open the Character window; press C (or Esc) again to close
it. The Char button in the menu at the bottom right also opens it.

- **One source of truth:** `scripts/logic/character_stats.gd`
  (`CharacterStats.compute`) works out every player statistic. The window,
  combat, skills, equipment and buffs all read `player.stats`, which comes
  from it.
  - Its inputs are the class attributes, the STR / INT points, worn
    equipment, passive skills and active buffs.
  - `Player.stat_mods` merges the passive and buff modifiers, so each bonus
    is counted only once.
- **Attribute points:** every level gives +1 STR and +1 INT automatically,
  plus 3 free points (`POINTS_PER_LEVEL`).
  - Old characters get the points for the levels they already have.
  - Points can never go negative, and you cannot spend more than you have.
- **What STR and INT do.** The per-point values are constants at the top of
  `character_stats.gd`:

  | Attribute | Raises | Never raises |
  | --- | --- | --- |
  | STR | Max HP +5, physical attack +2.2 (archer: +0.9; DEX also counts), physical damage +0.08 %, physical critical damage +0.0015× (base ×1.75, max ×2.5), physical defence +0.5 | Magical attack |
  | INT | Max MP +10, magical attack +2.3, magical damage +0.08 %, fire / frost / lightning damage +0.05 %, magic defence +1.2 | Physical attack |

  DEX and VIT stay fixed class attributes. They grow by half a point per
  level and set hit rate, parry, critical chance and base HP.
- **Spending points:**
  - Each (+) button adds 1 point; hold Shift to add 5.
  - **Auto distribution** offers these modes:
    - Build recommendation: Shadow Reaper and Phantom Ranger 80 % STR,
      Arcane Destroyer 80 % INT.
    - Full STR.
    - Full INT.
    - Balanced.
    - Manual.
  - "Distribute now" spends the free points. An automatic mode also spends
    new points on every level up. Manual keeps them free.
  - The build only recommends a split; any STR / INT mix is allowed.
- **Window layout:**
  - **Left side:** the character in 3D (drag to turn), name, level, class,
    build and the 12 worn equipment slots. Equipment changes in the
    Inventory (I).
  - **Right side:** experience, gold, free points, STR / INT with (+), and
    HP / MP bars.
  - **Statistics:** attack (physical and magical attack ranges, damage
    bonuses, critical rate and damage, hit rate, attack and casting speed,
    range), defence (HP, MP, defences, parry), resistances, elemental
    damage and movement.
  - Every statistic has a hover explanation.
  - The STR and INT tooltips list exactly what one more point would change.
  - Blocking is not shown because the game has no block chance; parry plays
    the role of evasion.
- **Saving:** STR / INT points (`attr`), free points (`stat_points`) and the
  distribution mode (`attr_mode`) are saved with the character.

## Launcher

The game now opens in a small launcher window (960 × 560, borderless; drag
the top bar to move it) before the menus:

- **START** (or Enter) opens the client: first a small loading window (the
  game's picture, the logo and a loading bar, about 6.5 s while the next
  screen loads), then the game goes full screen on the **CONNECT** screen:
  a looping flight over Dunhuang in the background (a video recorded in the
  game, `assets/video/connect_loop.ogv`), the logo, and **ID / Password /
  Server** with **Connect** and **Exit**. Connect signs in with the same
  accounts as before and opens character selection on the chosen realm (or
  the multiplayer server's own sign-in when a server address is set). Wrong
  details, a full realm or one under maintenance are shown in a message box.
  The game now starts full screen by default (Settings → window mode).
- **Enter World** (character selection) fades to a loading screen: the
  game's picture, the logo, the character and realm, a loading bar with
  what is being built (land, rivers, city, oases, townsfolk) and a tip. It
  fades away when the world is ready.
- **✕** (or Esc) closes the launcher.
- **Discord / Facebook / Home** open their links in the web browser.
- **⚙ Settings**: graphics quality, game window mode, resolution, VSync,
  master / music / effect volume (saved in `user://settings.cfg`, the same
  file the in-game settings use).
- **Announcements** list the news.

Links and announcements are in `data/launcher.json` (the links there are
placeholders). A `launcher.json` in the user folder
(`%APPDATA%/Godot/app_userdata/Jade Caravan Online/` on Windows) overrides it
without a rebuild, and `announcements_url` may point to a JSON file on the web
(a list of `{date, title, body}`) to load the news from.

The launcher is skipped for the dedicated server (`--server`), the
self-tests (`JC_TEST`, `JC_SCREEN`), headless runs and with `--no-launcher`.
All art in it is drawn by the game (no images).

## Test character

The development build starts the local accounts (`demo`, `merchant`) from one
test character, **Tester** (Blade Warden):

- level 60 (the level cap; masteries at their cap of 24), 999,999,999 gold and skill points;
- the strongest piece the class can wear in every slot (armour from the
  line that suits the build: Dragonscale heavy armour for the Blade Warden,
  Moon-Silk robes for the Arcane Destroyer, Wolfhide leather for the archer),
  each at +10 with
  every magic stone option at its cap and one attribute stone (fire damage
  on the weapon, a different resistance on each other piece);
- two full stacks of every alchemy material (elixirs, boosters, magic and
  attribute stones) and of both potions, plus a clean +0 weapon and chest
  piece to try alchemy on; about 40 bag slots stay free;
- the masteries of the build to the total limit (24 × 3 = 72) and every
  skill they open at level 10, already on the hotbar.

It is made through the normal rules (`scripts/logic/test_hero.gd`), so the
save checks keep it as it is. The roster of each account and realm is
replaced **once**; the characters that were there are not deleted but copied
to `user://accounts/backup/` (copy a file back over
`user://accounts/<account>_<realm>.json` to restore it). New characters made
after that stay. Online characters live on the game server: a dedicated
server replaces its accounts' rosters the same way, once, unless it is
started with `--keep-rosters` (see "Test rosters" under the server's
flags). `tools/pc/tests/testhero_test.gd` checks all of this (43 checks).

## Quests, settings, multiplayer (party and trade)

### Quests (L)
- Named NPCs give quests: Gate Guard, Governor Shen Yao, merchant,
  blacksmith, armorer and weaponsmith in Dunhuang (12 quests, from talk
  quests to kill and collect quests up to the Ash Matriarch), and the
  janissaries, the swordsmith, the armorer, the jeweller, the herbalist and
  the smith of Constantinople (18 quests, Lv 30 to 58: the walls and the
  marauders, the beasts of the plains, the corsairs and Captain Vane's
  compass, the frost and ember fields, the Sun Guardians and the Sun
  Colossus).
- **!** above an NPC means a quest to take, **?** a quest to hand in.
- G talks to the NPC in range. The dialog shows the story, objectives and
  rewards (exp, gold, items).
- The tracker on the right shows up to 10 active quests. L opens the quest
  log, where you can also abandon a quest.

### Settings (Esc → Settings)
- **Audio:** master, music, effects and ambience volumes. The music and
  sounds are original, made by `tools/pc/build_sounds.py`.
  - The sliders follow a squared curve (50 % on the slider is a quarter of
    the power, about −12 dB), so the whole slider is useful; 0 mutes the bus.
    Volumes saved with the older linear sliders are converted once when the
    settings are loaded, so they sound the same as before.
  - Hits, swings, coins and spell casts have three takes each; a take is
    never played twice in a row, and each play has a small pitch change.
- **Video:** graphics level (Low to Ultra), depth of field, window mode,
  resolution, vsync and the FPS counter.
  - **Interface size:** 90 %–150 %. It scales every window, the HUD and the
    text (`content_scale_factor`); the 3D view keeps its resolution. It takes
    effect at once and is saved.
  - **Language:** English or Türkçe. The menus, window titles, buttons,
    tabs, labels and the common messages change at once; a few texts that
    are put together when a window is built (the bag's page tabs) change
    the next time the game starts. Item, skill, quest and monster names and
    their descriptions are still English only.
  - **Window places → Reset:** forgets where the windows were dragged to.
- **Controls:** rebind every key. A key that is already used is swapped.
  Reset to defaults is available.
- Everything is saved in `user://settings.cfg`.

### Windows (shared handling)
- Every game window (bag, shop, skills, character, alchemy, settings, pets,
  teleport, quest log, NPC talk, Item Mall, party, trade) gets the same
  handling from `GameWindow` (`scripts/ui/game_window.gd`), attached to the
  window it already was, so no window was rebuilt:
  - drag it by its title strip (the top 46 px); the body does not drag;
  - it remembers where it was left (`[windows]` in `settings.cfg`) and
    opens there again; the bag opens in the middle the first time;
  - it can never be lost: at least 80 px stay on screen, also after the
    game window is resized or the interface size changes;
  - a click brings it in front of the other windows (tooltips stay on top);
  - it fades in (0.14 s). There is no closing animation.
- A window that another one places (the merchant beside the bag, alchemy
  beside the bag) keeps that place for that showing.
- The character and alchemy windows keep their own title drag; `GameWindow`
  only adds the remembered place, the screen limit, the raise and the fade.
- **Text size:** nothing in the interface is smaller than 13 px at the
  1600×900 base (`UI.MIN_TEXT`; `UI.label` enforces it).
- **Translations:** `tools/pc/build_i18n.py` holds the table (about 220
  texts) and writes `assets/i18n/ui.csv`; Godot imports it. The key is the
  English text, so labels, buttons, tabs and tooltips translate by
  themselves; texts with a number in them use `UI.t("…") % value`.
  To add a language, add a column in the script, run it, then
  `godot --headless --path pc --import`, and add the language to
  `Settings.LANGUAGES`.

### Inventory
- The **Sort** button sorts the bag and merges stacks.
- Item tooltips compare against what you wear (▲ better / ▼ worse).

### Multiplayer server
The same exe is also the dedicated server:

```
Launcher.exe --headless --server                      (UDP 24600, real economy)
Launcher.exe --headless --server --port=25000
Launcher.exe --headless --server --data=D:\jc-data     (where accounts are kept)
Launcher.exe --headless --server --test-mode          (test economy for everyone)
Launcher.exe --headless --server --keep-rosters       (leave the accounts' characters as they are)
```

**Test rosters (for now).** Unless it is started with `--keep-rosters`, the
dedicated server gives every account the test character (see "Test
character"): at an account's next login its roster is replaced, once
(`roster_version` in the account file), by one `TestHero` character
(Tester, TesterA, ... since names are unique on a server). The characters
the account had are written to `<data>/backup/<id>_<time>.json` before
that and are never deleted; to put them back, copy the `characters` list
of that file into `<data>/accounts/<id>.json` and start the server with
`--keep-rosters`. Characters made afterwards stay (up to six).

The host opens / forwards **UDP 24600**. An empty server address on the
realm screen means you play alone, exactly as before (characters saved on
this PC).

**The server runs the game.** It is not a relay between clients:
- **Accounts and characters live on the server** (`--data`, default the
  user data folder → `server_data/accounts/<id>.json`, one file per
  account, written atomically). Up to 4 characters per account; character
  names are unique on the server. A client may name the kind of the first
  gear when it asks for a character (`gear`: `armor`, `protector` or
  `garment` in the `char_create` appearance): the server then puts the
  level 1 chest, legs and feet pieces of that kind on the new character
  (`Items.starter_gear`) in place of the class's plain tunic and shoes;
  without it a character starts as before. Local single-player saves are never
  touched, and server characters are never saved on the PC.
- **Sign-in without sending the password:** realm screen → server address →
  Connect → *Server account* → **Create account** or **Sign in**. When the
  account is created the server picks a random salt and the client sends
  only a salted, 20 000-times hashed verifier. At every sign-in the server
  sends a fresh one-time challenge and the client answers with an HMAC of
  it, so a recorded sign-in cannot be replayed. Wrong passwords: the same
  answer for unknown accounts, and 5 failures lock that account for 30 s.
  One session per account (a new sign-in closes the old one).
- **Monsters are simulated on the server** with the same AI and combat rules
  as single player. Everybody sees the same monsters (positions, HP, attacks,
  status effects, deaths and respawns); clients only show them.
- **Combat is server-side:** the client says "attack monster 12" or "cast
  skill X on monster 12"; the server's copy of your character walks the
  rules (range, cooldowns, MP, damage, crits, effects), and sends back your
  HP / MP / death and the damage numbers.
- **Every change to a character is checked by the server:** buying and
  selling (only next to the right shop), Item Mall, equipping, moving and
  sorting the bag, potions, pets and pet storage, skills, masteries, builds,
  STR / INT points, quests (accept / hand in at the right NPC), trades. The
  client applies the action at once for a quick response and the server
  sends back its own copy of the character, which always wins. A client
  cannot give itself gold, items, exp or levels.
- **Movement is checked:** moves faster than the character can run are
  refused and the player is put back.
- **Drops** are the server's: walking over them picks them up on the
  server. For 30 s only the killer (and their party) may take them.
- Characters are saved when leaving, on disconnect, after trades and every
  30 seconds.

**Other players:** on the same server you see each other with name tags,
movement, animation, armour and costumes. `/who` lists who is online, and
chat lines go to everyone.

**Party (P), up to 8 players:**
- Invite players from the nearby list, by name, or with `/invite <name>`.
- The leader can kick members, set the loot mode and pass the lead by
  leaving.
- Members appear under your character frame with HP / MP.
- **Shared exp:** a kill's exp is split among the members within 60 m, with
  +10 % per extra member. For example, 100 exp with 3 members gives
  ceil(120 / 3) = 40 each.
- **Loot:**
  - *Round robin:* the drops go in turn straight into the bags of the
    members in range, and the gold is split.
  - *Free for all:* the killer's drops fall on the ground.

**Trade:**
- Use the Trade button in P next to a nearby player (within 12 m), or
  `/trade <name>`.
- Click bag items to offer them (up to 8 stacks) and set an amount of gold.
- Both players **Lock**, then both **Confirm**. Changing an offer unlocks
  both sides.
- Offered goods wait in an escrow on the server, so they cannot be sold or
  used during the trade. The server swaps the two escrows; a cancelled
  trade (or a disconnect) gives them back.

**Tests:**
- `tools/pc/tests/net_test.gd`: a real server with its world and 11 clients
  over UDP: accounts (create, taken IDs, wrong password, same answer for
  unknown accounts, lock-out, re-login, the password never stored), server
  characters (unique names), cheats refused (buying away from a shop, fake
  stats, impossible moves), potions bought by the stack at the apothecary
  and paid on the server (refused away from it, beyond the gold, or for an
  item it does not sell), a client's attack killing the server's monster
  with exp shared to a party member, the party limit of 8, a trade through
  the server's escrow, and the character saved in the server's database.
  Result: 36 / 36.
- A rendered end-to-end run against a server in a separate process: sign
  in, create, enter, walk to a monster, fight it, see it die, get the exp,
  walk over the drops, a second player, party, trade: 18 / 18.

## What is NOT done yet (honest list)

- **Multiplayer limits:**
  - ENet traffic is not encrypted. The password is never sent, but the
    verifier sent once when an account is created would let someone who
    recorded that one packet sign in as that account. Create accounts on a
    trusted network.
  - One world per server (no channels / instances), up to 64 players.
  - The server checks speed, not walls: a modified client could walk
    through a wall (never faster than running).
  - Other players' pets are not shown (each player sees only their own).
- **Missing game systems:** guilds and storage (planned in
  [docs/ROADMAP.md](docs/ROADMAP.md), server side first).
- **Interface:** the windows share their handling (drag, place, raise,
  fade) but each still draws its own frame, and none can be resized. The
  Türkçe translation covers the interface texts (about 220), not the item,
  skill, quest and monster names or descriptions, and not every message.
  There is no gamepad support.
- **Monster AI:** monsters do not keep apart from each other, so several can
  stand in the same place while they attack.
- **Missing content:** the second (Western) city, Caravanserai of Merv, and
  the zones above Lv 25. Western characters also start in Dunhuang Gate for now.
- **Monster models:** bandits and cultists use the human character model.
- **Windows testing:** the Windows build is exported from the same project
  and data as the Linux build that all tests run on. Running it under Wine
  was tried, but Wine itself cannot start in the build container (its
  wineserver fails on a socket call before any program runs, even
  `wine cmd /c echo`), so the .exe has still not been started on Windows by
  us. Please report anything that behaves differently on Windows.
- **Slow test machines:** the tests that time movement or casts count
  physics steps instead of wall-clock seconds, so they also pass on a slow
  software-rendered machine (all 61 skill checks pass there now). A whole
  `run_tests.sh` run takes about 40 minutes on such a machine.

## Controls

| Key / mouse | Action |
| --- | --- |
| Left click ground | Walk there |
| Left click monster | Target (click again or double-click to attack) |
| F | Attack the current target |
| Tab | Target the nearest monster |
| 1 – 0, Q, E | Skill bar slots (slot 5 is Attack, Q / E are HP / MP potions by default) |
| ` | Switch skill bar page |
| S | Skill window |
| C | Character window (STR / INT) |
| G | Talk to the NPC in range (quests / shop) |
| L | Quest log |
| P | Party window (members, invite, trade) |
| Enter | Open the chat / send a message (Esc cancels) |
| Right mouse drag | Rotate the camera |
| Mouse wheel | Zoom |
| I or B | Inventory |
| K | Alchemy (enhancement, magic and attribute stones) |
| M | World map |
| F10 | Item Mall |
| Esc | Clear target, or open the menu |

Demo account: `demo`. Ask the project owner for the password; it is not
written in the game, the console or the logs.

## Building

1. Install Godot 4.7 and its export templates.
2. Open `pc/project.godot`.
3. Export with *Project → Export* (presets for Windows Desktop and Linux are
   included), or run:

```
godot --headless --path pc --export-release "Windows Desktop" build/windows/JadeCaravan/Launcher.exe
godot --headless --path pc --export-release "Linux" build/linux/JadeCaravan.x86_64
```

The Windows build is the folder `JadeCaravan/`: **`Launcher.exe`** opens
the launcher and, from its START, the game; `Launcher.pck` (the game data)
must stay next to it. A GPU with Vulkan (Forward+) support is required.

**Installer** (one `.exe` to hand out): with NSIS 3 installed, after the
Windows export run

```
makensis -DBUILD=$PWD/pc/build/windows/JadeCaravan -DOUT=JadeCaravan-Setup.exe tools/pc/installer.nsi
```

It installs for the current user without an administrator prompt into
`%LOCALAPPDATA%\Programs\Jade Caravan Online`, with Start menu and desktop
shortcuts and an uninstaller (Settings → Apps). Neither touches the saved
characters and settings in `%APPDATA%\Godot\app_userdata\Jade Caravan Online`.

### Rebuilding the assets (optional)

The processed assets in `pc/assets` are committed. To regenerate them:

```
tools/pc/fetch_assets.sh                 # Quaternius packs -> tools/pc/.cache (not committed)
python3 tools/pc/fetch_polyhaven.py      # Poly Haven PBR textures + HDRI
blender -b --factory-startup --python tools/pc/build_characters.py
blender -b --factory-startup --python tools/pc/build_architecture.py
blender -b --factory-startup --python tools/pc/build_outskirts.py
blender -b --factory-startup --python tools/pc/build_wilds.py
blender -b --factory-startup --python tools/pc/build_ottoman.py   # Constantinople and the ravine
python3 tools/pc/build_sounds.py         # sounds, music and ambience
blender -b --factory-startup --python tools/pc/rig_mounts.py   # the ten mounts (Mint CC0 bodies)
blender -b --factory-startup --python tools/pc/build_props.py
blender -b --factory-startup --python tools/pc/build_creatures.py
node tools/pc/export_logic.mjs           # game data from src/logic -> pc/data
```

The three model builders (architecture, outskirts, wilds) share one face
fix-up, `orient()` in `build_architecture.py`: it welds the loose faces into
shells, makes each shell consistent by its topology and then turns it to the
side most of its area was built facing. Running Blender's normal recalculation
on the unwelded faces instead flipped about a third of them, which left walls
and plinth tops of the city buildings see-through from one side.

### Automated test hook

`scripts/dev/autotest.gd` only runs when the `JC_TEST` environment variable
is set. Credentials come from `JC_TEST_USER` and `JC_TEST_PASS`. Example:

```
JC_TEST="login,server:0,select:0,enter,shot:w1,quit" JC_SHOTS=/tmp/shots \
JC_TEST_USER=demo JC_TEST_PASS=... godot --path pc
```

### Running all tests

```
tools/pc/run_tests.sh                 # every test
tools/pc/run_tests.sh ai_test net_test # some of them
TEST_OUT=/tmp/runs tools/pc/run_tests.sh
```

The runner backs up the `hudtest` account, runs each test (with a virtual
screen where it needs one), restores the account after every test and
removes the test settings. A test fails on a non-zero exit, a timeout or any
`SCRIPT ERROR` in its log. It prints one table; the exit code is the number
of failed tests. Tests: `skill_test`, `char_test`, `ranger_test`,
`quest_test`, `inv_test`, `alchemy_test`, `bowfx_test`, `ai_test` (monster
perception, line of sight, reaction delay, stuck guard), `outskirts_test`
(every site built and dry, each boss in its arena, the rim open round every
monster ground and closed at the edge, the edge wall and the server's walk
limit, the distant ranges, the brooks holding water, the 5-8 bridges with
decks above it, the green land and its grass carpet, the region plants,
arches and bones, the herds and birds moving, and the ambience following
the player), `net_test`
(headless, server and client), `testhero_test` (headless), `jewelry_test`
(headless: the jeweller's shop rules and the earrings and necklace on every
body and outfit) and `loot_test` (headless: field gear of the monster's level
range, ground drops that expire, 10-second weapon infusions) and
`mobanim_test` (headless: three attacks per creature, hit timing) and
`pets_test` (headless: the ten new pets, their models and clips, their
different abilities, bite damage, summoning, growth from level 1 up to
the owner's level). `net_test` checks that an attack pet gains EXP from a
kill on the server, stays at or below its owner's level, reaches the client
and is saved with the character. `ai_test` also checks that
monsters far from every player sleep and wake up again.
`teleport_test` (headless) and `teleport_ui_test` cover the city teleport
(rules, fee, the server's checks, the window). `window_test` (16 checks)
covers the shared window handling, the two languages and the 13 px text
minimum.

The development plan and the definition of done are in
[docs/ROADMAP.md](docs/ROADMAP.md).

### Skill system tests

The skill system has two automated tests:

- `tools/pc/tests/skill_test.gd`: 61 checks covering the 27 acceptance
  points. It covers rules, the window, the tooltip, the hotbar, meteor,
  burn, slow, freeze, stun, chain lightning, buffs and saving.
- `tools/pc/tests/ranger_test.gd`: 12 checks for the archer build.

Both tests use the `hudtest` account and overwrite its character. Back up
that save first and restore it afterwards. Example:

```
ARCH=western NOSHOTS=1 godot --headless --path pc -s tools/pc/tests/skill_test.gd
```

`tools/pc/tests/char_test.gd` checks the Character window and STR / INT
against the 13 acceptance points. It covers all three builds in the rules and
one class (set with `ARCH`) in the world. It uses the same `hudtest`
backup / restore.

`ARCH` sets the class for `skill_test.gd` and `char_test.gd` (44 checks); `ranger_test.gd` always uses the
archer. `NOSHOTS=1` skips screenshots. To save screenshots, run with a
renderer instead and set `JC_SHOTS=<folder>`.

## Licences

See [CREDITS.md](CREDITS.md).
