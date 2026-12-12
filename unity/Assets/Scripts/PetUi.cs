using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The companions window (P): the pets that collect, the pets that fight
    /// and the mounts, each with a picture of the animal. Bought with gold;
    /// one of each kind can be out.
    /// </summary>
    public static class PetUi
    {
        public const int IconLayer = 11;
        public static bool Open;
        public static int Tab;                    // 0 collectors, 1 fighters, 2 mounts
        public static string Note = "";
        static readonly Dictionary<string, RenderTexture> icons = new Dictionary<string, RenderTexture>();
        static GUIStyle wrap;
        static readonly Color Panel = new Color(0.07f, 0.08f, 0.1f, 0.95f), Bar = new Color(0.1f, 0.14f, 0.12f, 0.96f);
        static readonly Color Gold = new Color(1f, 0.85f, 0.4f), Dim = new Color(0.72f, 0.72f, 0.7f), Paper = new Color(0.95f, 0.93f, 0.85f);

        public static Rect WinRect(float w) => new Rect(w * 0.5f - 390f, 96f, 780f, 668f);
        public static bool Contains(Vector2 m, float w) => Open && WinRect(w).Contains(m);
        public static int IconCount => icons.Count;

        public static void Show(bool open)
        {
            if (open == Open) return;
            if (open)
            {
                MMORPGWindowManager.Opening("pets");
            }
            Open = open;
            Note = "";
            Sfx.Play("ui_click", 0.5f);
        }

        public static void Tick(Player p)
        {
            if (Open && (p.Travelling || AlchemyUi.Open || SkillUi.Open || LookUi.Open || QuestUi.DialogOpen || CharacterWindowController.Open)) Open = false;
            if (!Open) return;
            // the pictures of this tab, one a frame
            foreach (var d in Pets.Of(Pets.Kinds[Tab]))
                if (!icons.ContainsKey(d.Id))
                {
                    icons[d.Id] = Picture(d);
                    break;
                }
        }

        /// <summary>A picture of the animal as it stands, taken once.</summary>
        public static RenderTexture Picture(PetDef d, int size = 176)
        {
            var prefab = G.Prefab(d.Model);
            if (prefab == null) return null;
            var holder = new GameObject("PetPicture");
            holder.transform.position = new Vector3(0f, -900f, 0f);
            var model = Object.Instantiate(prefab, holder.transform, false);
            model.transform.localScale = prefab.transform.localScale * d.Scale;
            foreach (var t in model.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = IconLayer;
            bool any = false;
            var box = new Bounds(holder.transform.position, Vector3.zero);
            foreach (var r in model.GetComponentsInChildren<Renderer>(true))
            {
                if (r is SkinnedMeshRenderer s) s.updateWhenOffscreen = true;
                if (any) box.Encapsulate(r.bounds); else box = r.bounds;
                any = true;
            }
            var go = new GameObject("PetPictureCamera");
            var cam = go.AddComponent<Camera>();
            cam.enabled = false;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.13f, 0.15f, 0.17f, 1f);
            cam.cullingMask = 1 << IconLayer;
            cam.orthographic = true;
            cam.orthographicSize = Mathf.Max(0.2f, box.extents.magnitude * 0.72f);
            cam.nearClipPlane = 0.05f;
            cam.farClipPlane = 60f;
            cam.allowHDR = false;
            Vector3 from = new Vector3(-0.75f, 0.32f, 1f).normalized;
            go.transform.position = box.center + from * 20f;
            go.transform.rotation = Quaternion.LookRotation(-from);
            var rt = new RenderTexture(size, size, 16) { name = "Pet_" + d.Id, antiAliasing = size > 176 ? 4 : 1 };
            cam.targetTexture = rt;
            bool fog = RenderSettings.fog;
            RenderSettings.fog = false;
            cam.Render();
            RenderSettings.fog = fog;
            cam.targetTexture = null;
            holder.SetActive(false);
            Object.Destroy(holder);
            Object.Destroy(go);
            return rt;
        }

        /// <summary>The line of numbers under an animal's name.</summary>
        public static string Facts(PetDef d, Player p)
        {
            if (d.Kind == "pickup") return "Searches " + d.Range.ToString("0") + " m   ·   runs " + d.Speed.ToString("0.#") + " m/s";
            if (d.Kind == "mount") return "+" + Mathf.RoundToInt(d.MountSpeed * 100f) + " % movement speed";
            int lv = Pets.Level(d.Id), cap = p.MaxLevel;
            return "Lv " + lv + "   ·   bites " + Mathf.RoundToInt(Pets.BiteMult(d, lv, cap, 1f) * 100f) + " % of your attack every " + Pets.Cooldown(d.Cd, lv, cap).ToString("0.0") + " s";
        }

        /// <summary>Buy it, or call it out, or send it away: what the button of an animal does. Returns "" or why not.</summary>
        public static string Press(PetDef d, Player p)
        {
            bool owned = Pets.Owned.Contains(d.Id);
            Note = owned ? Pets.Toggle(p, d.Id) : Pets.Buy(p, d.Id);
            if (Note != "")
            {
                Sfx.Play("ui_click", 0.3f);
                return Note;
            }
            if (!owned)
            {
                Sfx.Play("coin", 0.7f);
                Hud.Log("Bought " + d.Name + " for " + Economy.Fmt(d.Price) + " gold.");
            }
            else
            {
                Sfx.Play("ui_click", 0.7f);
                Hud.Log(Pets.IsOut(d.Id) ? (d.Kind == "mount" ? "You mount " + d.Name + "." : d.Name + " comes to your side.") : (d.Kind == "mount" ? "You dismount." : d.Name + " goes to rest."));
            }
            Pets.Tick(p);
            return "";
        }

        public static string ButtonText(PetDef d)
        {
            if (!Pets.Owned.Contains(d.Id)) return "Buy   " + Economy.Fmt(d.Price);
            if (d.Kind == "mount") return Pets.IsOut(d.Id) ? "Dismount" : "Ride";
            return Pets.IsOut(d.Id) ? "Send away" : "Call";
        }

        // ------------------------------------------------ the animals that are out, beside the minimap

        const float BarPic = 64f, BarStep = 80f;
        static GUIStyle barText;
        static readonly List<PetDef> barPets = new List<PetDef>();

        /// <summary>The animals that are out, in the order they stand in the bar: collector, fighter, mount.</summary>
        public static List<PetDef> BarPets()
        {
            barPets.Clear();
            foreach (string kind in Pets.Kinds)
            {
                var d = Pets.Get(Pets.OutOf(kind));
                if (d != null) barPets.Add(d);
            }
            return barPets;
        }

        /// <summary>The place of portrait `i` of `n`, left of the minimap (canvas units).</summary>
        public static Rect BarSlot(float w, int i, int n) => new Rect(w - 204f - 14f - (n - i) * BarStep + 8f, 14f, BarPic + 8f, BarPic + 48f);

        public static bool BarContains(Vector2 m, float w)
        {
            int n = BarPets().Count;
            for (int i = 0; i < n; i++)
                if (BarSlot(w, i, n).Contains(m)) return true;
            return false;
        }

        static Color BarEdge(string kind) => kind == "pickup" ? Gold : kind == "attack" ? new Color(0.75f, 0.35f, 0.28f) : new Color(0.45f, 0.62f, 0.85f);

        /// <summary>
        /// Portraits of the animals that are out, at the top right beside the
        /// minimap: the picture in a frame, a fighter's level and the bar of
        /// its EXP, the name.  A click opens the Companions window at its kind.
        /// </summary>
        public static void Portraits(Hud h, Player p)
        {
            var list = BarPets();
            if (list.Count == 0) return;
            if (barText == null) barText = new GUIStyle(h.Small2) { fontSize = 11, alignment = TextAnchor.MiddleCenter, clipping = TextClipping.Clip, wordWrap = false };
            Vector2 m = Event.current.mousePosition;
            for (int i = 0; i < list.Count; i++)
            {
                var d = list[i];
                Rect s = BarSlot(h.W, i, list.Count);
                var fr = new Rect(s.x + 1f, s.y, BarPic + 6f, BarPic + 6f);
                bool over = s.Contains(m);
                h.Box(new Rect(fr.x - 2f, fr.y - 2f, fr.width + 4f, fr.height + 4f), over ? Color.Lerp(BarEdge(d.Kind), Color.white, 0.35f) : BarEdge(d.Kind), 5f);
                h.Box(fr, new Color(0.06f, 0.05f, 0.04f, 1f), 4f);
                var pic = Pets.ItemPicture(Pets.ItemOf(d.Id));
                if (pic != null) GUI.DrawTexture(new Rect(fr.x + 3f, fr.y + 3f, BarPic, BarPic), pic, ScaleMode.ScaleToFit, false);
                float y = fr.yMax + 5f;
                if (d.Kind == "attack")
                {
                    int lv = Pets.Level(d.Id);
                    float part = lv >= Pets.MaxLevel(p.Level, p.MaxLevel) ? 1f : Mathf.Clamp01(Pets.ExpOf(d.Id) / (float)Mathf.Max(1, Pets.ExpToNext(lv)));
                    var br = new Rect(s.x, y, s.width, 7f);
                    h.Box(br, new Color(0.3f, 0.24f, 0.16f, 1f));
                    h.Box(new Rect(br.x + 1f, br.y + 1f, br.width - 2f, br.height - 2f), new Color(0.05f, 0.04f, 0.03f, 1f));
                    if (part > 0.01f) h.Box(new Rect(br.x + 1f, br.y + 1f, (br.width - 2f) * part, br.height - 2f), new Color(0.4f, 0.75f, 0.45f));
                    y += 9f;
                    h.Text(new Rect(s.x - 4f, y, s.width + 8f, 14f), "Lv " + lv, barText, Gold);
                    y += 13f;
                }
                h.Text(new Rect(s.x - 4f, y, s.width + 8f, 14f), d.Name, barText, Pets.Green);
                if (!MMORPGWindowManager.MenuOpen && !OptionsUi.Open && !OptionsUi.HelpOpen && GUI.Button(s, GUIContent.none, GUIStyle.none))
                {
                    int tab = System.Array.IndexOf(Pets.Kinds, d.Kind);
                    if (Open && Tab == tab) Show(false);
                    else
                    {
                        Tab = Mathf.Max(0, tab);
                        Show(true);
                    }
                }
            }
        }

        public static void Draw(Hud h, Player p)
        {
            if (!Open) return;
            if (wrap == null) wrap = new GUIStyle(h.Small2) { wordWrap = true, fontSize = 13, alignment = TextAnchor.UpperLeft };
            Rect r = WinRect(h.W);
            h.Box(r, Panel, 10f);
            h.Box(new Rect(r.x, r.y, r.width, 40f), Bar, 10f);
            h.Text(new Rect(r.x, r.y + 4f, r.width, 32f), "Companions", h.Head, Gold);
            h.Text(new Rect(r.xMax - 250f, r.y + 10f, 236f, 22f), "Gold: " + Economy.Fmt(p.Gold), h.Right, Gold);
            for (int i = 0; i < Pets.Kinds.Length; i++)
            {
                var tr = new Rect(r.x + 14f + i * 172f, r.y + 50f, 164f, 34f);
                if (Tab == i) h.Box(new Rect(tr.x - 2f, tr.y - 2f, tr.width + 4f, tr.height + 4f), new Color(0.55f, 0.95f, 0.7f, 0.5f), 6f);
                if (GUI.Button(tr, Pets.KindLabel(Pets.Kinds[i]), h.Button) && Tab != i)
                {
                    Tab = i;
                    Note = "";
                    Sfx.Play("ui_click", 0.5f);
                }
            }
            string about = Tab == 0 ? "Brings what falls near you to your bag." : Tab == 1 ? "Bites the monster you fight; grows with you, never above your level." : "Ride to travel faster; attacking or casting dismounts you.";
            h.Text(new Rect(r.x + 16f, r.y + 90f, r.width - 32f, 20f), about, h.Small2, Dim);
            var list = Pets.Of(Pets.Kinds[Tab]);
            const float cw = 370f, ch = 92f;
            for (int i = 0; i < list.Count; i++)
            {
                var d = list[i];
                var c = new Rect(r.x + 14f + (i % 2) * (cw + 12f), r.y + 116f + (i / 2) * (ch + 4f), cw, ch);
                bool owned = Pets.Owned.Contains(d.Id), isOut = Pets.IsOut(d.Id);
                h.Box(c, isOut ? new Color(0.14f, 0.24f, 0.17f, 0.95f) : new Color(0.12f, 0.13f, 0.16f, 0.95f), 7f);
                var ir = new Rect(c.x + 6f, c.y + 6f, 80f, 80f);
                if (icons.TryGetValue(d.Id, out var pic) && pic != null) GUI.DrawTexture(ir, pic, ScaleMode.ScaleToFit, false);
                else h.Box(ir, new Color(0.13f, 0.15f, 0.17f, 1f), 5f);
                h.Text(new Rect(c.x + 94f, c.y + 3f, cw - 100f, 22f), d.Name, h.Label, isOut ? Pets.Green : owned ? Paper : Gold);
                h.Text(new Rect(c.x + 94f, c.y + 24f, cw - 100f, 18f), Facts(d, p), wrap, Dim);
                if (owned && d.Kind == "attack")
                {
                    // how far it is to its next level
                    int lv = Pets.Level(d.Id), need = Pets.ExpToNext(lv);
                    var br = new Rect(c.x + 94f, c.y + 46f, 120f, 10f);
                    h.Box(br, new Color(0f, 0f, 0f, 0.6f), 3f);
                    float part = Mathf.Clamp01(Pets.ExpOf(d.Id) / (float)need);
                    if (part > 0.01f) h.Box(new Rect(br.x + 1f, br.y + 1f, (br.width - 2f) * part, br.height - 2f), Pets.Green, 2f);
                    h.Text(new Rect(br.xMax + 8f, br.y - 5f, 130f, 18f), lv >= Pets.MaxLevel(p.Level, p.MaxLevel) ? "waits for you" : "", wrap, Dim);
                    h.Text(new Rect(c.x + 94f, c.y + 58f, 150f, 32f), d.StatusType != "" ? "Can " + d.StatusType + " its prey." : d.Finisher > 0f ? "Bites harder on weak prey." : "Many critical bites.", wrap, Paper);
                }
                else h.Text(new Rect(c.x + 94f, c.y + 42f, cw - 228f, 48f), d.Desc, wrap, Paper);
                if (GUI.Button(new Rect(c.xMax - 128f, c.yMax - 36f, 120f, 30f), ButtonText(d), h.Button)) Press(d, p);
            }
            if (Note != "") h.Text(new Rect(r.x + 16f, r.yMax - 44f, r.width - 220f, 22f), Note, h.Small2, new Color(1f, 0.6f, 0.5f));
            if (GUI.Button(new Rect(r.xMax - 186f, r.yMax - 48f, 170f, 36f), "Close", h.Button)) Show(false);
        }
    }
}
