using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The living picture of the character in the Character window: a second
    /// camera looking at the player's own body (not a copy of it), so what is
    /// worn, drawn or taken off shows there the moment it changes in the
    /// world. Dragging on the picture turns it; the wheel brings it closer.
    /// </summary>
    public static class CharacterModelPreview
    {
        public static float Turn = 200f;        // degrees round the character
        public static float Zoom;               // 0: head to foot, 1: head and shoulders
        public static float Back = 1f;          // how far back the camera stands (the mall's square picture: further)
        static Camera cam;
        static Light key;
        static RenderTexture picture;
        static bool dragging;
        static float lastX;

        public static RenderTexture Picture => picture;
        public static bool Shown => cam != null && cam.enabled;

        /// <summary>Aim the camera (or put it away when the window is shut).</summary>
        public static void Tick(Player p, bool show)
        {
            if (!show)
            {
                if (cam != null) cam.enabled = false;
                if (key != null) key.enabled = false;
                dragging = false;
                return;
            }
            if (cam == null)
            {
                var go = new GameObject("CharacterPreviewCamera");
                cam = go.AddComponent<Camera>();
                cam.clearFlags = CameraClearFlags.SolidColor;
                cam.backgroundColor = new Color(0.075f, 0.085f, 0.105f, 1f);
                cam.cullingMask = 1 << Wardrobe.Layer;
                cam.nearClipPlane = 0.1f;
                cam.farClipPlane = 12f;
                cam.depth = -6f;
                cam.allowHDR = false;
                cam.allowMSAA = false;
                picture = new RenderTexture(520, 940, 24) { name = "CharacterPreview" };
                cam.targetTexture = picture;
                var lg = new GameObject("CharacterPreviewLight");
                lg.transform.SetParent(go.transform, false);
                lg.transform.localRotation = Quaternion.Euler(18f, -24f, 0f);
                key = lg.AddComponent<Light>();
                key.type = LightType.Directional;
                key.color = new Color(0.92f, 0.96f, 1f);
                key.intensity = 0.28f;
                key.shadows = LightShadows.None;
                key.cullingMask = 1 << Wardrobe.Layer;
            }
            cam.enabled = key.enabled = true;
            float z = Mathf.SmoothStep(0f, 1f, Zoom);
            float height = Mathf.Lerp(0.98f, 1.56f, z), dist = Mathf.Lerp(3.35f, 1.1f, z);
            cam.fieldOfView = Mathf.Lerp(36f, 24f, z);
            Vector3 at = p.transform.position + Vector3.up * height;
            Vector3 dir = Quaternion.Euler(0f, p.transform.eulerAngles.y + Turn, 0f) * Vector3.forward;
            cam.transform.position = at - dir * dist * Back + Vector3.up * Mathf.Lerp(0.12f, 0.04f, z);
            cam.transform.rotation = Quaternion.LookRotation(at - cam.transform.position);
        }

        /// <summary>Turn the picture by hand (as a drag does).</summary>
        public static void Rotate(float degrees) => Turn = Mathf.Repeat(Turn + degrees, 360f);

        /// <summary>Draw the picture into a rectangle and let the mouse turn it.</summary>
        public static void Draw(Rect r, bool fit = false)
        {
            var e = Event.current;
            UiKit.Box(r, new Color(0.05f, 0.06f, 0.08f, 1f), 8f);
            if (picture != null && e.type == EventType.Repaint)
                GUI.DrawTexture(new Rect(r.x + 2f, r.y + 2f, r.width - 4f, r.height - 4f), picture, fit ? ScaleMode.ScaleToFit : ScaleMode.ScaleAndCrop, false, 0f, UiKit.A(Color.white), 0f, fit ? 0f : 7f);
            UiKit.Frame(r, new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.5f), 1.2f, 8f);
            if (e.type == EventType.MouseDown && e.button == 0 && UiKit.Over(r) && BagUi.DragBag < 0)
            {
                dragging = true;
                lastX = e.mousePosition.x;
                e.Use();
            }
            else if (dragging && e.type == EventType.MouseDrag)
            {
                Rotate((e.mousePosition.x - lastX) * 0.9f);
                lastX = e.mousePosition.x;
                e.Use();
            }
            else if (e.rawType == EventType.MouseUp) dragging = false;
            if (e.type == EventType.ScrollWheel && UiKit.Over(r))
            {
                Zoom = Mathf.Clamp01(Zoom - e.delta.y * 0.08f);
                e.Use();
            }
        }

        /// <summary>The picture's pixels as they are now (rendered afresh): for the test walk.</summary>
        public static Color32[] Pixels()
        {
            if (picture == null || cam == null) return new Color32[0];
            cam.Render();
            var old = RenderTexture.active;
            RenderTexture.active = picture;
            var t = new Texture2D(picture.width, picture.height, TextureFormat.RGB24, false);
            t.ReadPixels(new Rect(0f, 0f, picture.width, picture.height), 0, 0);
            t.Apply();
            RenderTexture.active = old;
            var px = t.GetPixels32();
            Object.Destroy(t);
            return px;
        }

        /// <summary>How many pixels differ clearly between two readings of the picture.</summary>
        public static int Differ(Color32[] a, Color32[] b)
        {
            if (a == null || b == null || a.Length != b.Length) return -1;
            int n = 0;
            for (int i = 0; i < a.Length; i++)
                if (Mathf.Abs(a[i].r - b[i].r) + Mathf.Abs(a[i].g - b[i].g) + Mathf.Abs(a[i].b - b[i].b) > 30) n++;
            return n;
        }

        /// <summary>How many pixels of the picture are not its empty background (how much of it the body fills).</summary>
        public static int Filled()
        {
            var px = Pixels();
            if (px.Length == 0) return 0;
            Color32 bg = cam.backgroundColor;
            int n = 0;
            for (int i = 0; i < px.Length; i++)
                if (Mathf.Abs(px[i].r - bg.r) + Mathf.Abs(px[i].g - bg.g) + Mathf.Abs(px[i].b - bg.b) > 12) n++;
            return n;
        }
    }
}
