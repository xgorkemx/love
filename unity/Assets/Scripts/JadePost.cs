using System;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The main camera's finishing passes: ambient occlusion from the depth
    /// buffer (soft contact shadows under eaves, in doorways, where walls meet
    /// the street), bloom on what is brighter than white (lamps, lit windows,
    /// gilding in the sun), a tone curve with a soft shoulder instead of a hard
    /// clip, a light grade, a vignette and edge smoothing.  "-nopost" on the command line
    /// leaves the picture as the camera drew it.
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public class JadePost : MonoBehaviour
    {
        public static bool Off => Array.IndexOf(Environment.GetCommandLineArgs(), "-nopost") >= 0;

        // tuned on Constantinople at noon and checked on Dunhuang and the plains
        public float aoRadius = 1.1f, aoStrength = 0.8f, aoFadeStart = 70f, aoFadeEnd = 150f;
        public float bloomThreshold = 1.05f, bloomKnee = 0.35f, bloomStrength = 0.55f;
        public float exposure = 1.1f, contrast = 1.05f, saturation = 1.07f, vignette = 0.2f;
        public float shoulder = 0.6f, white = 5f;

        /// <summary>The Options window's switches: glow, contact shadows, edge smoothing, and how bright the picture is.</summary>
        public static bool Bloom = true, SoftShade = true, Smooth = true;
        public static float Brightness = 1f;

        const int Levels = 5;
        Material mat;
        Camera cam;
        RenderTextureFormat aoFormat;
        readonly RenderTexture[] down = new RenderTexture[Levels];

        public static void Attach(Camera cam)
        {
            if (Off || cam == null || cam.GetComponent<JadePost>() != null) return;
            var s = G.Shader("JadePost");
            if (s == null || !s.isSupported) return;
            cam.allowHDR = true;
            cam.depthTextureMode |= DepthTextureMode.Depth;
            cam.gameObject.AddComponent<JadePost>();
        }

        void Awake()
        {
            cam = GetComponent<Camera>();
            mat = new Material(G.Shader("JadePost")) { hideFlags = HideFlags.HideAndDontSave };
            aoFormat = SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.R8) ? RenderTextureFormat.R8 : RenderTextureFormat.ARGB32;
        }

        void OnDestroy()
        {
            if (mat != null) Destroy(mat);
        }

        void OnRenderImage(RenderTexture src, RenderTexture dst)
        {
            if (mat == null)
            {
                Graphics.Blit(src, dst);
                return;
            }
            int w = src.width, h = src.height;
            var p = cam.projectionMatrix;
            mat.SetVector("_Proj", new Vector4(1f / p.m00, 1f / p.m11, p.m11, 0f));
            mat.SetVector("_Texel", new Vector4(1f / w, 1f / h, 0f, 0f));
            mat.SetVector("_Ao", new Vector4(aoRadius, aoStrength, aoFadeStart, aoFadeEnd));
            mat.SetVector("_Bloom", new Vector4(bloomThreshold, bloomKnee, Bloom ? bloomStrength : 0f, 0f));
            mat.SetVector("_Grade", new Vector4(exposure * Brightness, contrast, saturation, vignette));
            mat.SetVector("_Tone", new Vector4(shoulder, white, 0f, 0f));

            // occlusion: half size, blurred across and down, then onto the picture
            int aw = Mathf.Max(1, w / 2), ah = Mathf.Max(1, h / 2);
            RenderTexture ao = null, ao2 = null;
            if (SoftShade)
            {
                ao = RenderTexture.GetTemporary(aw, ah, 0, aoFormat, RenderTextureReadWrite.Linear);
                ao2 = RenderTexture.GetTemporary(aw, ah, 0, aoFormat, RenderTextureReadWrite.Linear);
                ao.filterMode = ao2.filterMode = FilterMode.Bilinear;
                Graphics.Blit(src, ao, mat, 0);
                mat.SetVector("_Dir", new Vector4(1f / aw, 0f, 0f, 0f));
                Graphics.Blit(ao, ao2, mat, 1);
                mat.SetVector("_Dir", new Vector4(0f, 1f / ah, 0f, 0f));
                Graphics.Blit(ao2, ao, mat, 1);
                mat.SetTexture("_AoMap", ao);
            }
            else mat.SetTexture("_AoMap", Texture2D.whiteTexture);       // switched off: nothing is darkened
            var lit = RenderTexture.GetTemporary(w, h, 0, src.format);
            lit.filterMode = FilterMode.Bilinear;
            Graphics.Blit(src, lit, mat, 2);

            // bloom: the bright part, halved five times and added back up
            int bw = aw, bh = ah;
            for (int i = 0; Bloom && i < Levels; i++)
            {
                down[i] = RenderTexture.GetTemporary(bw, bh, 0, src.format);
                down[i].filterMode = FilterMode.Bilinear;
                Graphics.Blit(i == 0 ? lit : down[i - 1], down[i], mat, i == 0 ? 3 : 4);
                bw = Mathf.Max(1, bw / 2);
                bh = Mathf.Max(1, bh / 2);
            }
            var glow = down[Levels - 1];
            for (int i = Levels - 2; Bloom && i >= 0; i--)
            {
                var up = RenderTexture.GetTemporary(down[i].width, down[i].height, 0, src.format);
                up.filterMode = FilterMode.Bilinear;
                mat.SetTexture("_BloomMap", down[i]);
                Graphics.Blit(glow, up, mat, 5);
                if (glow != down[Levels - 1]) RenderTexture.ReleaseTemporary(glow);
                glow = up;
            }
            mat.SetTexture("_BloomMap", Bloom ? (Texture)glow : Texture2D.blackTexture);
            // the graded picture, then its edges smoothed on the way to the screen
            if (Smooth)
            {
                var graded = RenderTexture.GetTemporary(w, h, 0, RenderTextureFormat.ARGB32);
                graded.filterMode = FilterMode.Bilinear;
                Graphics.Blit(lit, graded, mat, 6);
                Graphics.Blit(graded, dst, mat, 7);
                RenderTexture.ReleaseTemporary(graded);
            }
            else Graphics.Blit(lit, dst, mat, 6);

            if (Bloom)
            {
                if (glow != down[Levels - 1]) RenderTexture.ReleaseTemporary(glow);
                for (int i = 0; i < Levels; i++) RenderTexture.ReleaseTemporary(down[i]);
            }
            RenderTexture.ReleaseTemporary(lit);
            if (ao != null) RenderTexture.ReleaseTemporary(ao);
            if (ao2 != null) RenderTexture.ReleaseTemporary(ao2);
        }
    }
}
