using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace Jade
{
    /// <summary>
    /// Plays a model's animation clips by name with cross-fades, without an
    /// Animator Controller: a small Playables graph for imported (Mecanim)
    /// clips, or the Animation component when the clips are legacy ones.
    /// Looping is done here, so it does not depend on the clips' import flags.
    /// </summary>
    public class AnimPlayer : MonoBehaviour
    {
        readonly Dictionary<string, AnimationClip> clips = new Dictionary<string, AnimationClip>();
        PlayableGraph graph;
        AnimationMixerPlayable mixer;
        AnimationClipPlayable[] slot = new AnimationClipPlayable[2];
        bool[] used = new bool[2];
        int cur = -1;
        float fade, fadeTime;
        bool loop;
        float length;
        Animation legacy;
        public string Current { get; private set; } = "";
        public bool Finished { get; private set; }

        public void Setup(IEnumerable<AnimationClip> list)
        {
            bool anyLegacy = false, anyModern = false;
            foreach (var c in list)
            {
                if (c == null) continue;
                clips[c.name] = c;
                if (c.legacy) anyLegacy = true; else anyModern = true;
            }
            if (anyLegacy && !anyModern)
            {
                legacy = GetComponent<Animation>();
                if (legacy == null) legacy = gameObject.AddComponent<Animation>();
                legacy.playAutomatically = false;
                foreach (var kv in clips)
                    if (legacy.GetClip(kv.Key) == null) legacy.AddClip(kv.Value, kv.Key);
                return;
            }
            var animator = GetComponent<Animator>();
            if (animator == null) animator = gameObject.AddComponent<Animator>();
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
            graph = PlayableGraph.Create("anim_" + name);
            graph.SetTimeUpdateMode(DirectorUpdateMode.GameTime);
            mixer = AnimationMixerPlayable.Create(graph, 2);
            var output = AnimationPlayableOutput.Create(graph, "out", animator);
            output.SetSourcePlayable(mixer);
            graph.Play();
        }

        public bool Has(string n) => clips.ContainsKey(n);
        public string Info => clips.Count + " clips, " + (legacy != null ? "legacy" : graph.IsValid() ? "playables" : "none") + ", playing '" + Current + "'";

        /// <summary>The first of `names` this model has, or "".</summary>
        public string Pick(params string[] names)
        {
            foreach (var n in names)
                if (clips.ContainsKey(n)) return n;
            return "";
        }

        public float Length(string n) => clips.TryGetValue(n, out var c) ? c.length : 0f;

        /// <summary>The tempo of the clip that is playing (a gait follows the ground speed).</summary>
        public void Speed(float speed)
        {
            if (Current == "") return;
            if (legacy != null)
            {
                if (legacy[Current] != null) legacy[Current].speed = speed;
                return;
            }
            if (cur >= 0 && graph.IsValid()) slot[cur].SetSpeed(speed);
        }

        public void Play(string n, bool looping = true, float blend = 0.2f, float speed = 1f, bool restart = false)
        {
            if (!clips.TryGetValue(n, out var clip)) return;
            if (Current == n && !restart && !Finished) return;
            Current = n;
            Finished = false;
            loop = looping;
            length = Mathf.Max(clip.length, 0.01f);
            if (legacy != null)
            {
                var st = legacy[n];
                st.wrapMode = looping ? WrapMode.Loop : WrapMode.ClampForever;
                st.speed = speed;
                if (restart) st.time = 0f;
                legacy.CrossFade(n, blend);
                return;
            }
            if (!graph.IsValid()) return;
            int next = cur == 0 ? 1 : 0;
            if (used[next])
            {
                graph.Disconnect(mixer, next);
                slot[next].Destroy();
            }
            slot[next] = AnimationClipPlayable.Create(graph, clip);
            slot[next].SetApplyFootIK(false);
            slot[next].SetSpeed(speed);
            graph.Connect(slot[next], 0, mixer, next);
            used[next] = true;
            fadeTime = cur < 0 ? 0f : blend;
            fade = 0f;
            cur = next;
            Apply();
        }

        void Apply()
        {
            float w = fadeTime <= 0f ? 1f : Mathf.Clamp01(fade / fadeTime);
            mixer.SetInputWeight(cur, w);
            int other = 1 - cur;
            if (used[other]) mixer.SetInputWeight(other, 1f - w);
        }

        void Update()
        {
            if (legacy != null)
            {
                if (!loop && Current != "" && legacy[Current] != null && legacy[Current].time >= length) Finished = true;
                return;
            }
            if (cur < 0 || !graph.IsValid()) return;
            if (fade < fadeTime)
            {
                fade += Time.deltaTime;
                Apply();
            }
            double t = slot[cur].GetTime();
            if (loop)
            {
                if (t >= length) slot[cur].SetTime(t % length);
            }
            else if (t >= length)
            {
                Finished = true;
            }
        }

        void OnDestroy()
        {
            if (graph.IsValid()) graph.Destroy();
        }
    }
}
