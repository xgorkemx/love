using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The game's sound: one-shot effects by name (a name with numbered takes,
    /// "hit", "hit_2", "hit_3", plays one of them at random), the music, and an
    /// ambience that follows the ground the player stands on. The sound key (F6)
    /// turns all of it off and on; the Options window sets how loud the
    /// music, the effects and the ambience each are.
    /// </summary>
    public class Sfx : MonoBehaviour
    {
        public static Sfx I;
        readonly Dictionary<string, AudioClip[]> takes = new Dictionary<string, AudioClip[]>();
        readonly List<AudioSource> voices = new List<AudioSource>();
        AudioSource flat, music;
        readonly AudioSource[] amb = new AudioSource[2];
        int ambNow;
        string ambName = "";
        float ambCheck;
        public bool Muted { get; private set; }
        /// <summary>How loud the music, the effects and the ambience are, 0 to 1 (the Options window sets them).</summary>
        public static float MusicGain = 1f, EffectGain = 1f, AmbienceGain = 1f;
        const float MusicLevel = 0.22f, AmbienceLevel = 0.5f;

        /// <summary>Follow the three levels now.</summary>
        public void Levels()
        {
            music.volume = MusicLevel * MusicGain;
            flat.volume = EffectGain;
        }

        public string Info => "music " + (music.clip != null ? music.clip.name + (music.isPlaying ? " playing" : " stopped") : "missing")
            + ", ambience '" + ambName + "', effects found: " + Clips("hit").Length + " hit, " + Clips("swing").Length + " swing, "
            + Clips("coin").Length + " coin, " + Clips("levelup").Length + " levelup, " + Clips("cast").Length + " cast";

        public static void Create(Transform parent)
        {
            var go = new GameObject("Sound");
            go.transform.SetParent(parent, false);
            I = go.AddComponent<Sfx>();
            I.flat = I.Source("flat", false);
            I.music = I.Source("music", true);
            I.amb[0] = I.Source("ambience_a", true);
            I.amb[1] = I.Source("ambience_b", true);
            for (int i = 0; i < 8; i++)
            {
                var v = I.Source("voice" + i, false);
                v.spatialBlend = 1f;
                v.rolloffMode = AudioRolloffMode.Linear;
                v.minDistance = 4f;
                v.maxDistance = 45f;
                I.voices.Add(v);
            }
            var song = I.Clips("music_caravan");
            if (song.Length > 0)
            {
                I.music.clip = song[0];
                I.music.Play();
            }
            I.Levels();
        }

        AudioSource Source(string n, bool loop)
        {
            var go = new GameObject(n);
            go.transform.SetParent(transform, false);
            var s = go.AddComponent<AudioSource>();
            s.playOnAwake = false;
            s.loop = loop;
            s.spatialBlend = 0f;
            return s;
        }

        AudioClip[] Clips(string name)
        {
            if (takes.TryGetValue(name, out var list)) return list;
            var found = new List<AudioClip>();
            var first = Resources.Load<AudioClip>("G/audio/" + name);
            if (first != null) found.Add(first);
            for (int i = 2; i <= 4; i++)
            {
                var c = Resources.Load<AudioClip>("G/audio/" + name + "_" + i);
                if (c != null) found.Add(c);
            }
            list = found.ToArray();
            takes[name] = list;
            return list;
        }

        /// <summary>A sound that is not in the world (interface, rewards).</summary>
        public static void Play(string name, float volume = 1f)
        {
            if (I == null) return;
            var c = I.Clips(name);
            if (c.Length > 0) I.flat.PlayOneShot(c[Random.Range(0, c.Length)], volume);
        }

        /// <summary>A sound at a place in the world, a little different in pitch each time.</summary>
        public static void At(string name, Vector3 pos, float volume = 1f)
        {
            if (I == null) return;
            var c = I.Clips(name);
            if (c.Length == 0) return;
            AudioSource free = I.voices[0];
            foreach (var v in I.voices)
                if (!v.isPlaying) { free = v; break; }
            free.transform.position = pos;
            free.pitch = Random.Range(0.94f, 1.06f);
            free.clip = c[Random.Range(0, c.Length)];
            free.volume = volume * EffectGain;
            free.Play();
        }

        void Update()
        {
            if (KeyboardInputManager.Action("sound") && !(Hud.I != null && Hud.I.Typing) && !LoginUi.Open && !OptionsUi.Open)
            {
                Muted = !Muted;
                AudioListener.volume = Muted ? 0f : 1f;
                Hud.Log(Muted ? "Sound off." : "Sound on.");
            }
            float dt = Time.unscaledDeltaTime;
            ambCheck -= dt;
            if (ambCheck <= 0f && Player.Me != null)
            {
                ambCheck = 0.7f;
                string want = Ambience(Player.Me.transform.position);
                if (want != ambName)
                {
                    ambName = want;
                    ambNow = 1 - ambNow;
                    var c = want == "" ? new AudioClip[0] : Clips(want);
                    amb[ambNow].clip = c.Length > 0 ? c[0] : null;
                    amb[ambNow].volume = 0f;
                    if (c.Length > 0) amb[ambNow].Play();
                }
            }
            // the ambience in use fades in, the other one out
            for (int i = 0; i < 2; i++)
            {
                float target = i == ambNow && amb[i].clip != null ? AmbienceLevel * AmbienceGain : 0f;
                amb[i].volume = Mathf.MoveTowards(amb[i].volume, target, dt * 0.35f);
                if (amb[i].volume > target && i == ambNow) amb[i].volume = Mathf.MoveTowards(amb[i].volume, target, dt * 2f);     // a slider pulled down is heard at once
                if (i != ambNow && amb[i].volume <= 0f && amb[i].isPlaying) amb[i].Stop();
            }
        }

        /// <summary>Which ambience belongs to a place: by its ground, or the river when water is near.</summary>
        static string Ambience(Vector3 at)
        {
            if (G.Layers == null) return "";
            for (int k = 0; k < 8; k++)
            {
                float a = k * Mathf.PI / 4f;
                if (G.TerrainAt(at.x + Mathf.Cos(a) * 14f, at.z + Mathf.Sin(a) * 14f) < G.WaterY - 0.15f) return "ambient_river";
            }
            switch (G.LayerName(at.x, at.z))
            {
                case "grass": return "ambient_meadow";
                case "forest": return "ambient_forest";
                case "sand": return "ambient_desert";
                case "paving": return "";            // in town the music carries
                default: return "ambient_wind";
            }
        }
    }
}
