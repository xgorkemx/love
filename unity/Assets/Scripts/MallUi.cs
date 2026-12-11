using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The Item Mall window (F10). F10 asks first; the world does not stop
    /// while it is open. On the left the categories (Main page; Avatar: Hat,
    /// Dress, Attachment; Pet: Growth Pet, Ability Pet, Vehicle) and the
    /// Silk; in the middle a search line and the cards, each with a picture
    /// taken of the thing itself; on the right the character wearing what is
    /// chosen (or the animal), the button that buys, wears or calls, the
    /// lists of what was bought and what is owned. A click chooses, a
    /// double click buys. Mall holds the catalogue and the rules.
    /// </summary>
    public static class MallUi
    {
        public const int FigureLayer = 13;        // the two figures the pictures of the costume pieces are taken of
        public static bool Open, Asking;
        public static int Cat = -1, Sub;          // -1: the main page
        public static string Query = "", Searched = "";
        public static MallItem Chosen;
        public static int ListTab;                // 0 the buying list, 1 the obtained list
        public static string Note = "";
        public static bool NoteGood = true;

        const float CardW = 150f, CardH = 226f, Gap = 8f;
        const int PicW = 240, PicH = 276;
        static float scroll, total;
        static GUIStyle field, hint;
        static Texture2D fieldBack;
        static bool focusSearch;

        class Row
        {
            public string Head;
            public MallItem Item;
            public Rect At;
        }
        static readonly List<Row> rows = new List<Row>();
        static string rowsOf = "?";

        public static bool Busy => Open || Asking;
        /// <summary>The character's own figure is shown (the Character window's camera is used for it).</summary>
        public static bool ShowsFigure => Open || UIAnimationController.Shown("mall") > 0.01f;

        public static Rect WinRect(float w)
        {
            float wide = Mathf.Min(1180f, w - 20f);
            return new Rect(w * 0.5f - wide * 0.5f, 66f, wide, 738f);     // clear of the skill bar below
        }
        public static Rect AskRect(float w) => new Rect(w * 0.5f - 250f, 300f, 500f, 236f);
        public static bool Contains(Vector2 m, float w) => Busy || UIAnimationController.Shown("mall") > 0.01f;

        // ------------------------------------------------------------ opening and closing

        /// <summary>F10: ask before going in; a second press goes back out.</summary>
        public static void Ask()
        {
            if (Open) { Show(false); return; }
            if (Asking) { Asking = false; Sfx.Play("ui_click", 0.5f); return; }
            var p = Player.Me;
            if (p == null || !p.Alive || p.Travelling) return;
            MMORPGWindowManager.Opening("mall");
            Asking = true;
            Sfx.Play("ui_click", 0.5f);
        }

        /// <summary>The answer to the question F10 asks.</summary>
        public static void Answer(bool yes)
        {
            if (!Asking) return;
            Asking = false;
            if (yes) Show(true);
            else Sfx.Play("ui_click", 0.5f);
        }

        public static void Show(bool open)
        {
            Asking = false;
            if (open == Open) return;
            if (open)
            {
                MMORPGWindowManager.Opening("mall");
                if (Mall.Items.Count == 0) Mall.Load();
                Note = "";
                scroll = 0f;
                rowsOf = "?";
                CharacterModelPreview.Zoom = 0f;
                CharacterModelPreview.Back = 2.05f;
            }
            else
            {
                CharacterModelPreview.Back = 1f;
                Looks.ClearTry();
                GUI.FocusControl(null);
            }
            Open = open;
            Sfx.Play("ui_click", 0.5f);
        }

        public static void Tick(Player p)
        {
            if (Busy && (!p.Alive || p.Travelling)) Show(false);
            if (!Open)
            {
                if (studio != null && studio.activeSelf && !shooting) studio.SetActive(false);
                return;
            }
            if (Chosen != null && Chosen.Cat == "avatar" && !Mall.Fits(Chosen) && Looks.TryingAny) Looks.ClearTry();
            // the pictures of what the page shows: an animal a frame here, a costume piece a frame in the studio
            foreach (var r in rows)
            {
                if (r.Item == null || r.Item.Pet == null || pics.ContainsKey(r.Item.Id)) continue;
                pics[r.Item.Id] = PetUi.Picture(r.Item.Pet);
                break;
            }
            if (Chosen != null && Chosen.Pet != null && !pics.ContainsKey(Chosen.Id + "#big")) pics[Chosen.Id + "#big"] = PetUi.Picture(Chosen.Pet, 400);
            if (!shooting && Hud.I != null && Pending() != null) Hud.I.StartCoroutine(Shoot());
        }

        // ------------------------------------------------------------ what the page shows

        /// <summary>Go to a page: -1 the main page, else a category and one of its three kinds.</summary>
        public static void Go(int cat, int sub = 0)
        {
            Cat = Mathf.Clamp(cat, -1, Mall.Cats.Length - 1);
            Sub = Mathf.Clamp(sub, 0, 2);
            Searched = "";
            scroll = 0f;
            Note = "";
        }

        /// <summary>Show everything whose name holds the words typed.</summary>
        public static int Search(string text)
        {
            Query = text ?? "";
            Searched = Query.Trim();
            scroll = 0f;
            Lay();
            int n = 0;
            foreach (var r in rows) if (r.Item != null) n++;
            Note = Searched == "" ? "" : n == 0 ? "Nothing in the mall is called that." : n + (n == 1 ? " item found." : " items found.");
            NoteGood = n > 0;
            return n;
        }

        /// <summary>The things on the page now, in their order.</summary>
        public static List<MallItem> Shown()
        {
            Lay();
            var a = new List<MallItem>();
            foreach (var r in rows) if (r.Item != null) a.Add(r.Item);
            return a;
        }

        public static string PageName => Searched != "" ? "Search: " + Searched : Cat < 0 ? "Main page" : Mall.CatNames[Cat] + " · " + Mall.SubNames[Cat][Sub];

        /// <summary>The rows of the page (headings and cards), made again when the page or what is owned changes.</summary>
        static void Lay()
        {
            string sig = Searched + "|" + Cat + "|" + Sub + "|" + Looks.Gender + "|" + Mall.Items.Count;
            if (sig == rowsOf) return;
            rowsOf = sig;
            rows.Clear();
            if (Searched != "")
            {
                rows.Add(new Row { Head = "Found for \"" + Searched + "\"" });
                foreach (var it in Mall.Search(Searched)) rows.Add(new Row { Item = it });
            }
            else if (Cat < 0)
            {
                // the main page: the new pieces for each body, then the animals
                for (int g = 0; g < 2; g++)
                {
                    rows.Add(new Row { Head = "New Item  ·  " + (g == 0 ? "Male" : "Female") });
                    int n = 0;
                    foreach (var it in Mall.Items)
                        if (it.Cat == "avatar" && it.Gender == g && it.Tag == 'N' && it.Sub == "dress" && n < 4) { rows.Add(new Row { Item = it }); n++; }
                }
                rows.Add(new Row { Head = "Pet" });
                int k = 0;
                foreach (string sub in Mall.Subs[1])
                    foreach (var it in Mall.Of("pet", sub))
                        if (k < 8 && (it.Tag == 'H' || it.Sub != "vehicle" || k < 6)) { rows.Add(new Row { Item = it }); k++; }
            }
            else
            {
                string cat = Mall.Cats[Cat], sub = Mall.Subs[Cat][Sub];
                var list = Mall.Of(cat, sub);
                if (cat == "avatar")
                {
                    // the pieces for this body first
                    for (int pass = 0; pass < 2; pass++)
                    {
                        int g = pass == 0 ? Looks.Gender : 1 - Looks.Gender;
                        rows.Add(new Row { Head = (g == 0 ? "Male" : "Female") + (pass == 0 ? "" : "  ·  for the other body") });
                        foreach (var it in list) if (it.Gender == g) rows.Add(new Row { Item = it });
                    }
                }
                else foreach (var it in list) rows.Add(new Row { Item = it });
            }
        }

        /// <summary>Where each row stands in the list (its own coordinates), `wide` across.</summary>
        static void Place(float wide)
        {
            int cols = Mathf.Max(1, Mathf.FloorToInt((wide + Gap) / (CardW + Gap)));
            float y = 0f;
            int col = 0;
            foreach (var r in rows)
            {
                if (r.Head != null)
                {
                    if (col > 0) { y += CardH + Gap; col = 0; }
                    r.At = new Rect(0f, y, wide, 26f);
                    y += 32f;
                    continue;
                }
                r.At = new Rect(col * (CardW + Gap), y, CardW, CardH);
                if (++col >= cols) { col = 0; y += CardH + Gap; }
            }
            total = y + (col > 0 ? CardH : 0f);
        }

        // ------------------------------------------------------------ choosing and buying

        /// <summary>Choose a thing: the figure tries a costume piece on, the picture shows an animal.</summary>
        public static void Select(MallItem it)
        {
            Chosen = it;
            Note = "";
            if (it == null) return;
            if (it.Cat == "avatar" && Mall.Fits(it))
            {
                // what is worn already is simply shown; anything else is tried on
                Looks.TryOn(it.Slot, Looks.WornIn(it.Slot) == it.Theme ? null : it.Theme);
                CharacterModelPreview.Zoom = it.Slot == 1 ? 0.72f : 0f;
            }
            else if (it.Cat == "avatar")
            {
                Note = it.Name + " is cut for the " + (it.Gender == 0 ? "male" : "female") + " body.";
                NoteGood = false;
            }
        }

        /// <summary>The button under the picture (and a double click on a card): buy, wear, take off, call, send back.</summary>
        public static bool Press(Player p)
        {
            Note = Mall.Press(p, Chosen, out bool ok);
            NoteGood = ok;
            if (ok && Chosen != null && Chosen.Cat == "avatar") Looks.TryOn(Chosen.Slot, null);
            Sfx.Play(ok ? (Note.StartsWith("Bought") ? "coin" : "ui_click") : "ui_click", ok ? 0.7f : 0.3f);
            if (ok) rowsOf = "?";
            return ok;
        }

        /// <summary>"Original": nothing tried on any more, the character as it really is.</summary>
        public static void Original()
        {
            Looks.ClearTry();
            CharacterModelPreview.Zoom = 0f;
            Note = "The character as it is.";
            NoteGood = true;
        }

        // ------------------------------------------------------------ the pictures

        static readonly Dictionary<string, RenderTexture> pics = new Dictionary<string, RenderTexture>();
        static GameObject studio;
        static Camera cam;
        static readonly GameObject[] bodies = new GameObject[2];
        static readonly Folk[] folks = new Folk[2];
        static readonly AnimPlayer[] anims = new AnimPlayer[2];
        static bool shooting;
        static readonly HashSet<string> fromBehind = new HashSet<string> { "m_att_ninja", "m_att_vampire", "m_att_royal", "m_att_winter", "f_att_wedding", "f_att_vampire", "f_att_winter", "f_att_pharaoh" };

        public static int PicCount => pics.Count;
        public static RenderTexture PicOf(string id) => pics.TryGetValue(id, out var t) ? t : null;
        public static bool Shooting => shooting;

        /// <summary>The next costume piece of the page (or the chosen one) that has no picture yet.</summary>
        static MallItem Pending()
        {
            if (Chosen != null && Chosen.Cat == "avatar" && !pics.ContainsKey(Chosen.Id)) return Chosen;
            foreach (var r in rows)
                if (r.Item != null && r.Item.Cat == "avatar" && !pics.ContainsKey(r.Item.Id)) return r.Item;
            return null;
        }

        /// <summary>The two figures (a man and a woman in plain clothes), their camera and its light, far under the world.</summary>
        static void Studio()
        {
            if (studio != null)
            {
                if (!studio.activeSelf)
                {
                    studio.SetActive(true);
                    for (int g = 0; g < 2; g++) if (anims[g] != null) anims[g].Play(AvatarView.Clip(anims[g], "Idle"), true, 0f, 1f, true);
                }
                return;
            }
            studio = new GameObject("MallStudio");
            studio.transform.position = new Vector3(0f, -950f, 0f);
            // the figures stand with the sun on their front, a little from the side
            Vector3 sun = RenderSettings.sun != null ? RenderSettings.sun.transform.forward : new Vector3(-0.4f, -0.7f, 0.5f);
            sun.y = 0f;
            if (sun.sqrMagnitude < 0.01f) sun = Vector3.forward;
            studio.transform.rotation = Quaternion.LookRotation(-sun.normalized) * Quaternion.Euler(0f, 28f, 0f);
            for (int g = 0; g < 2; g++)
            {
                folks[g] = new Folk { Gender = g, Skin = 1, Hair = 0, HairColour = g == 0 ? 0 : 1, Outfit = 0, Role = "figure" };
                var holder = new GameObject("Figure " + Looks.Genders[g]);
                holder.transform.SetParent(studio.transform, false);
                holder.transform.localPosition = new Vector3(g == 0 ? -3f : 3f, 0f, 0f);
                bodies[g] = Folk.Build(folks[g], null, holder.transform, out anims[g], out _);
                if (bodies[g] == null) continue;
                foreach (var t in holder.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = FigureLayer;
                var animator = bodies[g].GetComponent<Animator>();
                if (animator != null) animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                if (anims[g] != null) anims[g].Play(AvatarView.Clip(anims[g], "Idle"));
            }
            var go = new GameObject("MallStudioCamera");
            go.transform.SetParent(studio.transform, false);
            cam = go.AddComponent<Camera>();
            cam.enabled = false;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.085f, 0.095f, 0.115f, 1f);
            cam.cullingMask = 1 << FigureLayer;
            cam.nearClipPlane = 0.1f;
            cam.farClipPlane = 20f;
            cam.allowHDR = false;
            var lg = new GameObject("MallStudioLight");
            lg.transform.SetParent(go.transform, false);
            lg.transform.localRotation = Quaternion.Euler(14f, -20f, 0f);
            var key = lg.AddComponent<Light>();
            key.type = LightType.Directional;
            key.color = new Color(0.92f, 0.96f, 1f);
            key.intensity = 0.3f;
            key.shadows = LightShadows.None;
            key.cullingMask = 1 << FigureLayer;
        }

        /// <summary>Dress a figure in one piece and stand the camera before it.</summary>
        static void Pose(MallItem it)
        {
            int g = Mathf.Clamp(it.Gender, 0, 1);
            if (bodies[g] == null) return;
            folks[g].Costume = it.Theme;
            folks[g].Pieces = Looks.Slots[it.Slot];
            Folk.Dress(bodies[g], folks[g]);
            foreach (var t in bodies[g].GetComponentsInChildren<Renderer>(true)) t.gameObject.layer = FigureLayer;
            Transform body = bodies[g].transform;
            float yaw = fromBehind.Contains(it.Id) ? 158f : it.Slot == 1 ? 22f : 16f;
            float height = it.Slot == 1 ? 1.66f : 0.93f, dist = it.Slot == 1 ? 1.75f : 4.35f;
            cam.fieldOfView = it.Slot == 1 ? 22f : 26f;
            Vector3 at = body.position + Vector3.up * height;
            Vector3 dir = body.rotation * Quaternion.Euler(0f, yaw, 0f) * Vector3.forward;
            cam.transform.position = at + dir * dist + Vector3.up * (it.Slot == 1 ? 0.05f : 0.12f);
            cam.transform.rotation = Quaternion.LookRotation(at - cam.transform.position);
        }

        /// <summary>One picture a frame, taken at the frame's end when the figure stands in its new piece.</summary>
        static IEnumerator Shoot()
        {
            shooting = true;
            Studio();
            var end = new WaitForEndOfFrame();
            yield return null;                    // the figures take their stance
            while (Open)
            {
                MallItem it = Pending();
                if (it == null) break;
                Pose(it);
                yield return end;
                Take(it);
            }
            shooting = false;
        }

        static void Take(MallItem it)
        {
            if (cam == null) return;
            var rt = new RenderTexture(PicW, PicH, 24) { name = "Mall_" + it.Id, antiAliasing = 4 };
            cam.targetTexture = rt;
            bool fog = RenderSettings.fog;
            RenderSettings.fog = false;
            cam.Render();
            RenderSettings.fog = fog;
            cam.targetTexture = null;
            pics[it.Id] = rt;
        }

        /// <summary>
        /// A picture of a costume piece on its figure, taken now (the test walk's
        /// portraits: larger, from the front or from behind).
        /// </summary>
        public static Texture2D Portrait(MallItem it, int w, int h, float yaw)
        {
            if (it == null || it.Cat != "avatar") return null;
            Studio();
            Pose(it);
            Transform body = bodies[Mathf.Clamp(it.Gender, 0, 1)].transform;
            Vector3 at = body.position + Vector3.up * 0.93f;
            Vector3 dir = body.rotation * Quaternion.Euler(0f, yaw, 0f) * Vector3.forward;
            cam.fieldOfView = 26f;
            cam.transform.position = at + dir * 4.35f + Vector3.up * 0.12f;
            cam.transform.rotation = Quaternion.LookRotation(at - cam.transform.position);
            var rt = RenderTexture.GetTemporary(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Default, 4);
            cam.targetTexture = rt;
            bool fog = RenderSettings.fog;
            RenderSettings.fog = false;
            cam.Render();
            RenderSettings.fog = fog;
            cam.targetTexture = null;
            var old = RenderTexture.active;
            RenderTexture.active = rt;
            var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0f, 0f, w, h), 0, 0);
            tex.Apply();
            RenderTexture.active = old;
            RenderTexture.ReleaseTemporary(rt);
            return tex;
        }

        // ------------------------------------------------------------ drawing

        static void Styles()
        {
            if (field != null) return;
            fieldBack = new Texture2D(1, 1) { name = "mall_field" };
            fieldBack.SetPixel(0, 0, new Color(0.03f, 0.035f, 0.05f, 0.95f));
            fieldBack.Apply();
            field = new GUIStyle(GUI.skin.textField) { fontSize = 15, alignment = TextAnchor.MiddleLeft, padding = new RectOffset(10, 10, 4, 4) };
            field.normal.background = field.focused.background = field.hover.background = field.active.background = fieldBack;
            field.normal.textColor = field.focused.textColor = field.hover.textColor = Color.white;
            hint = new GUIStyle(UiKit.Small) { fontStyle = FontStyle.Italic };
        }

        public static void Draw(Hud h, Player p)
        {
            UiKit.Ready(h);
            DrawAsk(h);
            Rect win = WinRect(h.W);
            if (!UIAnimationController.Begin("mall", Open, win)) return;
            Styles();
            UiKit.Box(new Rect(0f, 0f, h.W, Hud.RefH), new Color(0f, 0f, 0f, 0.5f));
            UiKit.Window(win, "Item Mall");
            if (UiKit.CloseButton(win, "mall")) Show(false);
            Lay();

            // ---- the categories and the Silk
            float x0 = win.x + 14f, y = win.y + 54f, lw = 176f;
            if (UiKit.Tab(new Rect(x0, y, lw, 36f), "MAIN PAGE", Cat < 0 && Searched == "", "mall.main", UiKit.Gold)) Go(-1);
            y += 46f;
            for (int c = 0; c < Mall.Cats.Length; c++)
            {
                UiKit.Section(new Rect(x0, y, lw, 26f), Mall.CatNames[c], c == 0 ? UiKit.Blue : UiKit.Orange);
                y += 30f;
                for (int s = 0; s < 3; s++)
                {
                    if (UiKit.Tab(new Rect(x0 + 12f, y, lw - 12f, 32f), Mall.SubNames[c][s], Cat == c && Sub == s && Searched == "", "mall.c" + c + s, c == 0 ? UiKit.Blue : UiKit.Orange)) Go(c, s);
                    y += 36f;
                }
                y += 10f;
            }
            var silk = new Rect(x0, win.yMax - 152f, lw, 138f);
            UiKit.Inset(silk);
            UiKit.Text(new Rect(silk.x, silk.y + 6f, silk.width, 20f), "SILK", UiKit.Caps, UiKit.Gold);
            UiKit.Text(new Rect(silk.x, silk.y + 28f, silk.width, 26f), "◉ " + Economy.Fmt(Mall.Silk), UiKit.Centre, UiKit.GoldHi);
            if (Mall.TestMode) UiKit.Text(new Rect(silk.x, silk.y + 52f, silk.width, 18f), "test mode: free", UiKit.CentreSmall, UiKit.Good);
            UiKit.Text(new Rect(silk.x + 8f, silk.y + 74f, silk.width - 16f, 60f), "There is no way to buy Silk in this build.", UiKit.WrapSmall, UiKit.Dim);

            // ---- the search line and the cards
            float x1 = x0 + lw + 12f, rw = 316f, x2 = win.xMax - 14f - rw, mw = x2 - 12f - x1;
            SearchLine(new Rect(x1, win.y + 54f, mw, 32f));
            int count = 0;
            foreach (var r in rows) if (r.Item != null) count++;
            UiKit.Text(new Rect(x1 + 2f, win.y + 90f, mw, 20f), PageName + "   ·   " + count + (count == 1 ? " item" : " items") + "   ·   click: choose, double click: buy", UiKit.Small, UiKit.Dim);
            var view = new Rect(x1, win.y + 114f, mw, win.yMax - 14f - (win.y + 114f));
            Cards(view, p);

            // ---- the chosen thing
            Side(new Rect(x2, win.y + 54f, rw, win.height - 68f), p);
            UIAnimationController.End();
        }

        static void SearchLine(Rect r)
        {
            var e = Event.current;
            var fr = new Rect(r.x, r.y, r.width - 138f, r.height);
            bool enter = e.type == EventType.KeyDown && (e.keyCode == KeyCode.Return || e.keyCode == KeyCode.KeypadEnter) && GUI.GetNameOfFocusedControl() == "mall.search";
            if (enter) e.Use();
            UiKit.Frame(new Rect(fr.x - 1f, fr.y - 1f, fr.width + 2f, fr.height + 2f), new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.5f), 1f, 5f);
            var old = GUI.color;
            GUI.color = new Color(1f, 1f, 1f, UIAnimationController.Alpha);
            GUI.SetNextControlName("mall.search");
            Query = GUI.TextField(fr, Query, 28, field);
            GUI.color = old;
            if (focusSearch) { GUI.FocusControl("mall.search"); focusSearch = false; }
            if (Query == "" && GUI.GetNameOfFocusedControl() != "mall.search") UiKit.Text(new Rect(fr.x + 10f, fr.y, fr.width, fr.height), "Write item name", hint, UiKit.Dim);
            if (UiKit.Button(new Rect(fr.xMax + 8f, r.y, 92f, r.height), "Search", "mall.search", true, UiKit.Blue) || enter) Search(Query);
            if (UiKit.Button(new Rect(r.xMax - 30f, r.y, 30f, r.height), "×", "mall.clear", Query != "" || Searched != ""))
            {
                Query = Searched = "";
                Note = "";
                scroll = 0f;
                GUI.FocusControl(null);
            }
        }

        static void Cards(Rect view, Player p)
        {
            var e = Event.current;
            UiKit.Inset(new Rect(view.x - 4f, view.y - 4f, view.width + 8f, view.height + 8f));
            Place(view.width - 10f);
            float most = Mathf.Max(0f, total - view.height);
            if (e.type == EventType.ScrollWheel && UiKit.Over(view))
            {
                scroll += e.delta.y * 36f;
                e.Use();
            }
            scroll = Mathf.Clamp(scroll, 0f, most);
            if (most > 0f)
            {
                float part = view.height / total, bar = Mathf.Max(30f, view.height * part);
                UiKit.Box(new Rect(view.xMax - 5f, view.y, 5f, view.height), new Color(0f, 0f, 0f, 0.4f), 2f);
                UiKit.Box(new Rect(view.xMax - 5f, view.y + (view.height - bar) * (scroll / most), 5f, bar), new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.7f), 2f);
            }
            bool inside = UiKit.Over(view);
            GUI.BeginClip(view);
            foreach (var r in rows)
            {
                var at = new Rect(r.At.x, r.At.y - scroll, r.At.width, r.At.height);
                if (at.yMax < 0f || at.y > view.height) continue;
                if (r.Head != null) UiKit.Section(at, r.Head, UiKit.Gold);
                else Card(at, r.Item, p, inside);
            }
            GUI.EndClip();
        }

        static void Card(Rect c, MallItem it, Player p, bool inside)
        {
            var e = Event.current;
            bool chosen = Chosen == it, over = inside && UiKit.Over(c), fits = Mall.Fits(it);
            float hov = UIAnimationController.Hover("mall." + it.Id, over);
            UiKit.Box(c, chosen ? new Color(0.2f, 0.16f, 0.07f, 0.96f) : new Color(0.085f + 0.04f * hov, 0.09f + 0.04f * hov, 0.11f + 0.04f * hov, 0.96f), 7f);
            UiKit.Frame(c, chosen ? UiKit.GoldHi : new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.2f + 0.45f * hov), chosen ? 1.8f : 1f, 7f);
            var pr = new Rect(c.x + 6f, c.y + 6f, c.width - 12f, 158f);
            UiKit.Box(pr, new Color(0.085f, 0.095f, 0.115f, 1f), 5f);
            if (pics.TryGetValue(it.Id, out var pic) && pic != null && e.type == EventType.Repaint)
                GUI.DrawTexture(pr, pic, it.Pet != null ? ScaleMode.ScaleToFit : ScaleMode.ScaleAndCrop, false, 0f, UiKit.A(fits ? Color.white : new Color(0.62f, 0.62f, 0.66f)), 0f, 5f);
            else if (pic == null) UiKit.Text(pr, "…", UiKit.Centre, UiKit.Dim);
            if (it.Tag == 'N' || it.Tag == 'H')
            {
                var br = new Rect(c.x + 9f, c.y + 9f, 40f, 18f);
                UiKit.Box(br, it.Tag == 'N' ? new Color(0.16f, 0.5f, 0.3f, 0.95f) : new Color(0.75f, 0.34f, 0.1f, 0.95f), 4f);
                UiKit.Text(br, it.Tag == 'N' ? "NEW" : "HOT", UiKit.CentreSmall, Color.white);
            }
            UiKit.Text(new Rect(c.x + 4f, c.y + 166f, c.width - 8f, 20f), it.Name, UiKit.CentreSmall, chosen ? UiKit.GoldHi : UiKit.Paper);
            UiKit.Text(new Rect(c.x + 4f, c.y + 185f, c.width - 8f, 20f), "◉ " + Economy.Fmt(it.Price) + " Silk", UiKit.CentreSmall, UiKit.Gold);
            string state = Mall.State(it);
            UiKit.Text(new Rect(c.x + 4f, c.y + 204f, c.width - 8f, 18f), state, UiKit.CentreSmall,
                state == "Worn" || state == "Out" ? UiKit.Good : state == "Owned" ? UiKit.Blue : state == "1 Unit" ? UiKit.Dim : UiKit.Bad);
            if (over && e.type == EventType.MouseDown && e.button == 0)
            {
                bool twice = e.clickCount >= 2;
                e.Use();
                Click(it, twice, p);
            }
        }

        /// <summary>A click on a card chooses; a double click also presses the button.</summary>
        public static void Click(MallItem it, bool twice, Player p)
        {
            if (Chosen != it) Sfx.Play("ui_click", 0.5f);
            Select(it);
            if (twice) Press(p);
        }

        static void Side(Rect r, Player p)
        {
            var it = Chosen;
            var pr = new Rect(r.x, r.y, r.width, 316f);
            bool figure = it == null || (it.Cat == "avatar" && Mall.Fits(it));
            if (figure) CharacterModelPreview.Draw(pr);
            else
            {
                UiKit.Box(pr, new Color(0.05f, 0.06f, 0.08f, 1f), 8f);
                string id = it.Pet != null ? it.Id + "#big" : it.Id;
                if (pics.TryGetValue(id, out var pic) && pic != null && Event.current.type == EventType.Repaint)
                    GUI.DrawTexture(new Rect(pr.x + 2f, pr.y + 2f, pr.width - 4f, pr.height - 4f), pic, ScaleMode.ScaleToFit, false, 0f, UiKit.A(Color.white), 0f, 7f);
                UiKit.Frame(pr, new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.5f), 1.2f, 8f);
            }
            if (figure && Looks.TryingAny) UiKit.Text(new Rect(pr.x, pr.y + 6f, pr.width, 20f), "trying on", UiKit.CentreSmall, UiKit.Gold);
            float y = pr.yMax + 6f;
            if (UiKit.Button(new Rect(r.x, y, 40f, 30f), "◄", "mall.l", figure)) CharacterModelPreview.Rotate(-30f);
            if (UiKit.Button(new Rect(r.x + 46f, y, r.width - 92f, 30f), "Original", "mall.orig", figure && (Looks.TryingAny || CharacterModelPreview.Zoom > 0.01f), UiKit.Blue, UiKit.CentreSmall)) Original();
            if (UiKit.Button(new Rect(r.xMax - 40f, y, 40f, 30f), "►", "mall.r", figure)) CharacterModelPreview.Rotate(30f);
            y += 36f;
            if (it != null)
            {
                UiKit.Text(new Rect(r.x, y, r.width, 24f), it.Name, UiKit.Head, UiKit.GoldHi);
                UiKit.Text(new Rect(r.x, y + 24f, r.width, 20f), "◉ " + Economy.Fmt(it.Price) + " Silk" + (Mall.TestMode && !Mall.Owned(it) ? "   (test mode: free)" : "") + "   ·   " + Mall.State(it), UiKit.Small, UiKit.Gold);
                UiKit.Text(new Rect(r.x, y + 46f, r.width, 56f), it.Pet != null ? PetUi.Facts(it.Pet, p) + ". " + it.Desc : it.Desc, UiKit.WrapSmall, UiKit.Paper);
            }
            else UiKit.Text(new Rect(r.x, y + 8f, r.width, 60f), "Click a card to see it on your character. Double click, or the button below, buys it.", UiKit.WrapSmall, UiKit.Dim);
            y += 104f;
            bool any = Looks.Dress != "" || Looks.Hat != "" || Looks.Extra != "";
            float bw = any ? r.width - 124f : r.width;
            if (UiKit.Button(new Rect(r.x, y, bw, 40f), Mall.ButtonText(it), "mall.buy", it != null && Mall.Fits(it), UiKit.Orange)) Press(p);
            if (any && UiKit.Button(new Rect(r.xMax - 118f, y, 118f, 40f), "Take off all", "mall.off", true, UiKit.Gold, UiKit.CentreSmall))
            {
                int n = Mall.TakeOffAll();
                Looks.ClearTry();
                Note = n + (n == 1 ? " piece taken off." : " pieces taken off.");
                NoteGood = true;
                rowsOf = "?";
            }
            y += 48f;
            float tw = (r.width - 6f) * 0.5f;
            if (UiKit.Tab(new Rect(r.x, y, tw, 28f), "Buying list", ListTab == 0, "mall.t0", UiKit.Gold)) ListTab = 0;
            if (UiKit.Tab(new Rect(r.x + tw + 6f, y, tw, 28f), "Obtained list", ListTab == 1, "mall.t1", UiKit.Gold)) ListTab = 1;
            y += 32f;
            var lr = new Rect(r.x, y, r.width, r.yMax - 46f - y);
            UiKit.Inset(lr);
            int lines = Mathf.FloorToInt((lr.height - 8f) / 20f);
            if (ListTab == 0)
            {
                if (Mall.Log.Count == 0) UiKit.Text(lr, "Nothing bought yet.", UiKit.CentreSmall, UiKit.Dim);
                for (int i = 0; i < Mall.Log.Count && i < lines; i++)
                {
                    var le = Mall.Log[i];
                    UiKit.Text(new Rect(lr.x + 8f, lr.y + 4f + i * 20f, lr.width - 90f, 20f), le.Name, UiKit.Small, UiKit.Paper);
                    UiKit.Text(new Rect(lr.xMax - 88f, lr.y + 4f + i * 20f, 80f, 20f), "◉ " + Economy.Fmt(le.Price), UiKit.RightSmall, UiKit.Gold);
                }
            }
            else
            {
                var got = Mall.Obtained();
                if (got.Count == 0) UiKit.Text(lr, "Nothing of the mall is yours yet.", UiKit.CentreSmall, UiKit.Dim);
                for (int i = 0; i < got.Count && i < lines; i++)
                {
                    var row = new Rect(lr.x + 4f, lr.y + 4f + i * 20f, lr.width - 8f, 20f);
                    if (UiKit.Over(row)) UiKit.Box(row, new Color(1f, 1f, 1f, 0.06f), 3f);
                    string st = Mall.State(got[i]);
                    UiKit.Text(new Rect(row.x + 4f, row.y, row.width - 90f, 20f), got[i].Name, UiKit.Small, UiKit.Paper);
                    UiKit.Text(new Rect(row.xMax - 86f, row.y, 82f, 20f), st, UiKit.RightSmall, st == "Worn" || st == "Out" ? UiKit.Good : st == "Owned" ? UiKit.Blue : UiKit.Dim);
                    if (UiKit.Click(row)) Select(got[i]);
                }
                if (got.Count > lines) UiKit.Text(new Rect(lr.x, lr.yMax - 18f, lr.width - 6f, 16f), "+" + (got.Count - lines) + " more", UiKit.RightSmall, UiKit.Dim);
            }
            UiKit.Text(new Rect(r.x, r.yMax - 42f, r.width, 20f), p.Title + "   ·   Lv " + p.Level, UiKit.Small, UiKit.Dim);
            UiKit.Text(new Rect(r.x, r.yMax - 22f, r.width, 20f), Note, UiKit.Small, NoteGood ? UiKit.Good : UiKit.Bad);
        }

        static void DrawAsk(Hud h)
        {
            Rect win = AskRect(h.W);
            if (!UIAnimationController.Begin("mall.ask", Asking, win)) return;
            UiKit.Box(new Rect(0f, 0f, h.W, Hud.RefH), new Color(0f, 0f, 0f, 0.4f));
            UiKit.Window(win, "Enter Item Mall");
            UiKit.Text(new Rect(win.x + 30f, win.y + 56f, win.width - 60f, 96f),
                "Enter the Item Mall?\n\nThe world does not stop while the Item Mall is open. It is safest to use it inside a city.", UiKit.Wrap, UiKit.Paper);
            var e = Event.current;
            bool enter = Asking && e.type == EventType.KeyDown && (e.keyCode == KeyCode.Return || e.keyCode == KeyCode.KeypadEnter);
            if (enter) e.Use();
            if (UiKit.Button(new Rect(win.x + 60f, win.yMax - 62f, 170f, 40f), "Yes", "mall.yes", Asking, UiKit.Orange) || enter) Answer(true);
            if (UiKit.Button(new Rect(win.xMax - 230f, win.yMax - 62f, 170f, 40f), "No", "mall.no", Asking)) Answer(false);
            UIAnimationController.End();
        }
    }
}
