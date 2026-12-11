using System.IO;
using UnityEngine;
using UnityEngine.Video;

namespace Jade
{
    /// <summary>
    /// The film behind the login screen: StreamingAssets/video/story.webm
    /// (VP8, no sound), shot in the game's own world by the film walk
    /// (Film.cs), played in a loop into a texture. Its captions are drawn by
    /// the screen at the film's own time, so they stay sharp at any size.
    /// When the file is missing or cannot be played the screen shows the
    /// living city instead.
    /// </summary>
    public static class StoryFilm
    {
        public static bool Failed { get; private set; }
        public static string Why { get; private set; } = "";
        public static bool Showing => player != null && texture != null && player.isPrepared && frames > 1;
        public static double Time => player != null ? player.time : 0.0;
        public static double Length => player != null ? player.length : 0.0;
        public static long Frames => frames;
        public static Texture Picture => texture;
        static VideoPlayer player;
        static RenderTexture texture;
        static long frames;

        /// <summary>Each line of the story with the second of the film it comes up and goes at.</summary>
        public static readonly (float From, float To, string Text)[] Captions =
        {
            (1.0f, 7.0f, "Dunhuang Gate, the last city before the sands."),
            (9.0f, 15.0f, "Here jade, silk and salt change hands, and caravans are made up."),
            (17.0f, 23.0f, "At first light they leave by the eastern gate."),
            (25.0f, 31.0f, "The road is long, and it is not empty."),
            (33.0f, 39.0f, "At its far end stand the walls of Constantinople."),
        };

        public static string CaptionAt(double t, out float alpha)
        {
            alpha = 0f;
            foreach (var c in Captions)
            {
                if (t < c.From || t > c.To) continue;
                alpha = Mathf.Clamp01(Mathf.Min((float)t - c.From, c.To - (float)t) / 0.8f);
                return c.Text;
            }
            return "";
        }

        public static string FilePath => Path.Combine(Application.streamingAssetsPath, "video", "story.webm");

        public static void Play(Transform host)
        {
            if (Failed) return;
            if (player == null)
            {
                if (!File.Exists(FilePath))
                {
                    Failed = true;
                    Why = "no film file";
                    return;
                }
                var go = new GameObject("StoryFilm");
                go.transform.SetParent(host, false);
                texture = new RenderTexture(1280, 544, 0) { name = "StoryFilm" };
                player = go.AddComponent<VideoPlayer>();
                player.playOnAwake = false;
                player.source = VideoSource.Url;
                player.url = FilePath;
                player.renderMode = VideoRenderMode.RenderTexture;
                player.targetTexture = texture;
                player.aspectRatio = VideoAspectRatio.Stretch;
                player.audioOutputMode = VideoAudioOutputMode.None;
                player.isLooping = true;
                player.skipOnDrop = true;
                player.waitForFirstFrame = true;
                player.errorReceived += (vp, message) =>
                {
                    Failed = true;
                    Why = message;
                    Debug.LogWarning("[Jade] the film cannot be played: " + message);
                };
                player.frameReady += (vp, frame) => frames++;
                player.sendFrameReadyEvents = true;
                player.Prepare();
            }
            if (!player.isPlaying) player.Play();
        }

        public static void Pause()
        {
            if (player != null && player.isPlaying) player.Pause();
        }
    }
}
