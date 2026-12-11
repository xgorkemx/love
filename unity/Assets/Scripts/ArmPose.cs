using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The arms' own layer over the body's clips. The clips of the body know
    /// one-handed swords; a spear, a longsword and a bow are held and swung
    /// here: the WEAPON is moved along a short path (a guard, a thrust, a cut
    /// from above...) and both arms follow it, each solved from the shoulder
    /// to the hand (two bones, with the elbow kept on its natural side).
    ///
    ///   spear      the right hand holds the shaft at its balance, the left
    ///              slides along it in front
    ///   longsword  both hands on the long hilt, the left under the right
    ///   bow        the body turns its left shoulder to the enemy, the left
    ///              arm holds the bow out, the right draws an arrow back to
    ///              the jaw and lets go
    ///
    /// It runs after the animation has posed the body (LateUpdate), so the
    /// legs and the trunk keep whatever clip is playing.
    /// </summary>
    [DefaultExecutionOrder(500)]
    public class ArmPose : MonoBehaviour
    {
        struct Key
        {
            public float T;
            public Vector3 P, A, E;     // the grip's place in the body's space, the way the weapon points, and (for a blade) where its edge faces
        }

        static Key K(float t, float px, float py, float pz, float ax, float ay, float az, float ex = 0f, float ey = 0f, float ez = 0f) =>
            new Key { T = t, P = new Vector3(px, py, pz), A = new Vector3(ax, ay, az).normalized, E = new Vector3(ex, ey, ez) };

        static readonly Key SpearGuard = K(0f, 0.14f, 1.02f, 0f, -0.42f, 0.38f, 0.82f);
        static readonly Key LongGuard = K(0f, 0.08f, 1f, 0.2f, -0.12f, 0.85f, 0.5f, -1f, 0f, 0.2f);

        /// <summary>The paths of the weapon, in the body's space (x right, y up, z forward; metres on a body of 1.75 m). The first and the last key are the guard.</summary>
        static readonly Dictionary<string, Key[]> Moves = new Dictionary<string, Key[]>
        {
            // ---- the spear
            { "spear_thrust", new[] { K(0.28f, 0.2f, 1.08f, -0.18f, -0.1f, 0.06f, 1f), K(0.52f, 0.03f, 1.2f, 0.2f, 0f, 0f, 1f), K(0.7f, 0.04f, 1.19f, 0.17f, 0f, 0f, 1f) } },
            { "spear_alt", new[] { K(0.28f, 0.2f, 1.22f, -0.14f, -0.1f, -0.12f, 1f), K(0.52f, 0.03f, 1.06f, 0.2f, 0f, -0.1f, 1f), K(0.7f, 0.04f, 1.07f, 0.17f, 0f, -0.1f, 1f) } },
            { "spear_cut", new[] { K(0.28f, 0.16f, 1.3f, 0f, 0.3f, 0.75f, 0.55f), K(0.52f, 0.04f, 1.05f, 0.22f, -0.35f, -0.2f, 0.9f), K(0.7f, 0.03f, 1.04f, 0.2f, -0.4f, -0.22f, 0.88f) } },
            { "spear_sweep", new[] { K(0.26f, 0.18f, 1.15f, 0.06f, 0.8f, 0.12f, 0.45f), K(0.48f, 0.06f, 1.12f, 0.2f, 0f, 0f, 1f), K(0.68f, 0f, 1.12f, 0.16f, -0.9f, 0f, 0.4f) } },
            { "spear_over", new[] { K(0.3f, 0.12f, 1.48f, 0f, 0f, 0.9f, 0.42f), K(0.54f, 0.06f, 1.05f, 0.26f, 0f, -0.36f, 0.93f), K(0.74f, 0.06f, 1.04f, 0.24f, 0f, -0.36f, 0.93f) } },
            { "spear_spin", new[] { K(0.2f, 0.1f, 1.12f, 0.18f, 0.78f, 0.04f, 0.62f), K(0.8f, 0.1f, 1.12f, 0.18f, 0.78f, 0.04f, 0.62f) } },
            { "spear_guard", new[] { K(0.25f, 0.06f, 1.2f, 0.26f, 0.05f, 1f, 0.06f), K(0.75f, 0.06f, 1.2f, 0.26f, 0.05f, 1f, 0.06f) } },
            // ---- the longsword (the edge leads the cut)
            { "long_cut", new[] { K(0.3f, 0.22f, 1.55f, 0f, 0.35f, 0.85f, -0.4f, -0.6f, -0.3f, 0.7f), K(0.55f, 0f, 1.05f, 0.4f, -0.45f, -0.25f, 0.86f, -0.6f, -0.7f, 0f), K(0.74f, -0.02f, 1.02f, 0.38f, -0.5f, -0.3f, 0.8f, -0.6f, -0.7f, 0f) } },
            { "long_alt", new[] { K(0.3f, -0.05f, 1.55f, 0.05f, -0.4f, 0.85f, -0.35f, 0.6f, -0.3f, 0.7f), K(0.55f, 0.18f, 1.05f, 0.4f, 0.45f, -0.25f, 0.86f, 0.6f, -0.7f, 0f), K(0.74f, 0.2f, 1.02f, 0.38f, 0.5f, -0.3f, 0.8f, 0.6f, -0.7f, 0f) } },
            { "long_sweep", new[] { K(0.28f, 0.25f, 1.25f, 0.1f, 0.9f, 0.1f, 0.1f, 0f, 0f, 1f), K(0.5f, 0.04f, 1.2f, 0.4f, -0.1f, 0f, 1f, -1f, 0f, 0f), K(0.7f, -0.1f, 1.2f, 0.3f, -0.9f, 0f, 0.3f, -0.3f, 0f, -1f) } },
            { "long_over", new[] { K(0.32f, 0.08f, 1.75f, -0.02f, 0f, 0.75f, -0.66f, 0f, 0.66f, 0.75f), K(0.55f, 0.05f, 1f, 0.42f, 0f, -0.4f, 0.92f, 0f, -0.92f, -0.4f), K(0.76f, 0.05f, 0.98f, 0.4f, 0f, -0.45f, 0.9f, 0f, -0.9f, -0.45f) } },
            { "long_thrust", new[] { K(0.28f, 0.2f, 1.15f, -0.05f, 0f, 0.05f, 1f, 0f, -1f, 0f), K(0.52f, 0.08f, 1.25f, 0.42f, 0f, 0f, 1f, 0f, -1f, 0f), K(0.7f, 0.08f, 1.24f, 0.4f, 0f, 0f, 1f, 0f, -1f, 0f) } },
            { "long_spin", new[] { K(0.2f, 0.1f, 1.15f, 0.25f, 0.8f, 0.05f, 0.6f, 0f, 0f, 1f), K(0.8f, 0.1f, 1.15f, 0.25f, 0.8f, 0.05f, 0.6f, 0f, 0f, 1f) } },
            { "long_guard", new[] { K(0.25f, 0.05f, 1.25f, 0.3f, 0f, 1f, 0.05f, -1f, 0f, 0f), K(0.75f, 0.05f, 1.25f, 0.3f, 0f, 1f, 0.05f, -1f, 0f, 0f) } },
        };

        Wardrobe w;
        Transform upR, loR, haR, upL, loL, haL, spine, neck;
        Quaternion restHandR = Quaternion.identity, restHandL = Quaternion.identity;
        Vector3 gripL = Vector3.up;         // the axis a held shaft runs along, in the left hand's own space
        string move = "";
        float moveT, moveDur = 0.6f, guard, drawn, free, stringGap = 0.09f, slide = 0.4f;
        string gapFor = "";
        GameObject arrow;
        bool high, frozen;

        /// <summary>The length of an arm from shoulder to wrist, in metres (for the test walk).</summary>
        public float ArmLength => upR != null ? (loR.position - upR.position).magnitude + (haR.position - loR.position).magnitude : 0f;

        /// <summary>How far the hands were from where they were asked to be at the last solve (metres; for the test walk).</summary>
        public float ErrorR { get; private set; }
        public float ErrorL { get; private set; }
        /// <summary>The largest of those since `ResetWorst` (reached points only).</summary>
        public float WorstR { get; private set; }
        public float WorstL { get; private set; }
        public float Weight => guard;
        public string Move => move;
        public bool Playing => move != "";
        /// <summary>Where an arrow leaves (the bow's grip), in the world.</summary>
        public Vector3 ArrowPoint => w != null && w.Main != null ? w.Main.transform.position : transform.position + Vector3.up * 1.4f + transform.forward * 0.6f;

        public void ResetWorst()
        {
            WorstR = WorstL = 0f;
            PeakDrawn = 0f;
            ArrowSeen = false;
        }

        public static ArmPose Attach(Wardrobe wardrobe)
        {
            var a = wardrobe.gameObject.AddComponent<ArmPose>();
            a.w = wardrobe;
            a.upR = wardrobe.Bone("upperarm_r");
            a.loR = wardrobe.Bone("lowerarm_r");
            a.haR = wardrobe.Bone("hand_r");
            a.upL = wardrobe.Bone("upperarm_l");
            a.loL = wardrobe.Bone("lowerarm_l");
            a.haL = wardrobe.Bone("hand_l");
            a.spine = wardrobe.Bone("spine_02");
            a.neck = wardrobe.Bone("neck_01");
            if (a.haR != null) a.restHandR = a.haR.localRotation;
            if (a.haL != null) a.restHandL = a.haL.localRotation;
            object mount = J.Get(J.Get(Wardrobe.Data, "mounts"), "bow");
            if (mount != null) a.gripL = G.Q(J.Get(mount, "q")) * Vector3.up;
            return a;
        }

        /// <summary>Play one of the weapon's moves over `seconds`.</summary>
        public void Play(string name, float seconds)
        {
            frozen = false;
            bool draw = name.StartsWith("draw");
            if (!draw && !Moves.ContainsKey(name)) return;
            // a move begun while another still runs does not go back to the guard first
            moveT = move != "" && !draw ? 0.16f : 0f;
            move = name;
            moveDur = Mathf.Max(0.12f, seconds);
            high = name == "draw_high";
            free = 0f;
        }

        public void Stop()
        {
            move = "";
            frozen = false;
        }

        /// <summary>Hold one moment of a move still (the test walk's pictures); Stop lets go.</summary>
        public void Freeze(string name, float t)
        {
            move = name;
            moveT = Mathf.Clamp01(t);
            high = name == "draw_high";
            free = 0f;
            frozen = true;
        }

        /// <summary>The most the string was drawn, and whether an arrow lay on it, since ResetWorst.</summary>
        public float PeakDrawn { get; private set; }
        public bool ArrowSeen { get; private set; }

        /// <summary>Let the body's clip have the arms for a while (the gesture of a spell).</summary>
        public void Free(float seconds)
        {
            if (move == "") free = seconds;
        }

        static float Smooth(float x) => x * x * (3f - 2f * x);

        Key Eval(Key[] keys, Key rest, float t)
        {
            Key a = rest, b = rest;
            a.T = 0f;
            b.T = 1f;
            for (int i = 0; i < keys.Length; i++)
            {
                if (keys[i].T <= t) a = keys[i];
                else
                {
                    b = keys[i];
                    break;
                }
            }
            float u = Smooth(Mathf.Clamp01((t - a.T) / Mathf.Max(0.0001f, b.T - a.T)));
            return new Key { T = t, P = Vector3.Lerp(a.P, b.P, u), A = Vector3.Slerp(a.A, b.A, u).normalized, E = Vector3.Lerp(a.E, b.E, u) };
        }

        void LateUpdate()
        {
            if (w == null || upR == null || upL == null || haR == null || haL == null) return;
            var t = Arms.Held;
            var p = Player.Me;
            bool mine = p != null && w == Wardrobe.Me;
            bool on = mine && t != null && t.TwoHanded && w.Main != null && p.Alive && !p.Travelling && Arms.Free;
            float dt = Time.deltaTime;
            if (move != "" && !frozen)
            {
                moveT += dt / moveDur;
                if (moveT >= 1f || !on) move = "";
            }
            string id = on ? t.Id : "";
            bool bow = id == "bow";
            // a spear and a longsword are always in both hands; a bow only while it is drawn
            free = Mathf.Max(0f, free - dt);
            float want = !on || free > 0f ? 0f : bow ? (move != "" ? 1f : 0f) : 1f;
            guard = Mathf.MoveTowards(guard, want, dt * (bow ? 7f : 6f));
            if (arrow != null && (!bow || move == "")) arrow.SetActive(false);
            if (guard <= 0.001f || !on) return;
            if (bow) Draw(guard);
            else Hold(id == "spear", guard);
        }

        // ------------------------------------------------------------ a spear, a longsword

        void Hold(bool spear, float weight)
        {
            Key rest = spear ? SpearGuard : LongGuard;
            Key k = move != "" && Moves.TryGetValue(move, out var keys) ? Eval(keys, rest, moveT) : rest;
            Transform body = transform;
            float size = body.lossyScale.y;
            // a spear is carried with the left shoulder to the enemy
            if (spear && spine != null) spine.rotation = Quaternion.AngleAxis(26f * weight, body.up) * spine.rotation;
            Vector3 grip = body.TransformPoint(k.P);
            Vector3 axis = body.TransformDirection(k.A).normalized;
            Transform held = w.Main.transform;
            float lenR = ((loR.position - upR.position).magnitude + (haR.position - loR.position).magnitude) * 0.97f;
            float lenL = ((loL.position - upL.position).magnitude + (haL.position - loL.position).magnitude) * 0.97f;
            // the right hand: where the fist must be for the weapon to lie as asked
            Quaternion model = Quaternion.LookRotation(Perp(axis, k.E.sqrMagnitude > 0.01f ? body.TransformDirection(k.E) : body.right), axis);
            Quaternion hand = model * Quaternion.Inverse(held.localRotation);
            // the wrist turns round the shaft to where the forearm would hold it most easily
            // what the arms cannot reach is brought nearer: the weapon stays in the hands
            Vector3 seat = hand * Vector3.Scale(held.localPosition, haR.lossyScale);
            for (int i = 0; i < 8; i++)
            {
                Vector3 r = grip - seat - upR.position;
                if (r.magnitude > lenR) grip += r.normalized * (lenR - r.magnitude);
                Vector3 l = grip - axis * 0.135f * size - upL.position;
                if (spear)
                {
                    // the nearest place on the shaft the left hand may take
                    float near = float.MaxValue;
                    for (float a = -0.52f; a <= 0.641f; a += 0.04f)
                    {
                        if (Mathf.Abs(a) < 0.2f) continue;
                        Vector3 at = grip + axis * a * size - upL.position;
                        if (at.magnitude >= near) continue;
                        near = at.magnitude;
                        l = at;
                    }
                }
                if (l.magnitude > lenL) grip += l.normalized * (lenL - l.magnitude);
            }
            Vector3 handPos = grip - seat;
            Reach(upR, loR, haR, handPos, body.TransformPoint(new Vector3(0.5f, 0.85f, -0.3f)), weight, out float er);
            Quaternion natural = loR.rotation * restHandR;
            hand = Twist(natural * Quaternion.Inverse(hand), axis, k.E.sqrMagnitude > 0.01f) * hand;
            haR.rotation = Quaternion.Slerp(haR.rotation, hand, weight);
            ErrorR = er;
            // the left hand: under the right on a hilt; in front on a shaft, sliding to stay within reach
            Vector3 gripNow = held.position;
            Vector3 axisNow = held.rotation * Vector3.up;
            float along;
            if (spear)
            {
                // ahead of the right hand where it can, behind it (towards the butt) when the shaft lies across the body
                Vector3 lead = body.TransformPoint(new Vector3(-0.1f, 1.16f, 0.34f) + (k.P - SpearGuard.P) * 0.5f);
                float wish = Vector3.Dot(lead - gripNow, axisNow) / size, best = 0.4f, least = float.MaxValue;
                for (float a = -0.52f; a <= 0.641f; a += 0.04f)
                {
                    if (Mathf.Abs(a) < 0.2f) continue;      // not on top of the other hand
                    float over = Mathf.Max(0f, (gripNow + axisNow * a * size - upL.position).magnitude - lenL);
                    float cost = over * 12f + Mathf.Abs(a - wish) * 0.35f + (a < 0f ? 0.05f : 0f);
                    if (cost < least)
                    {
                        least = cost;
                        best = a;
                    }
                }
                // (the hand slides along the shaft; it does not jump)
                slide = Mathf.Abs(best - slide) > 0.45f ? best : Mathf.MoveTowards(slide, best, Time.deltaTime * 2.2f);
                // ...but never so slowly that the shaft leaves it: in a quick thrust it goes as fast as it must
                for (int i = 0; i < 40 && slide != best && (gripNow + axisNow * slide * size - upL.position).magnitude > lenL; i++)
                    slide = Mathf.MoveTowards(slide, best, 0.03f);
                along = slide * size;
            }
            else along = -0.135f * size;
            Vector3 second = gripNow + axisNow * along;
            Reach(upL, loL, haL, second, body.TransformPoint(new Vector3(-0.5f, 0.85f, -0.2f)), weight, out float el);
            // its fist closed round the same shaft
            Quaternion left = loL.rotation * restHandL;
            Vector3 has = left * gripL;
            left = Quaternion.FromToRotation(has, Vector3.Dot(has, axisNow) >= 0f ? axisNow : -axisNow) * left;
            haL.rotation = Quaternion.Slerp(haL.rotation, left, weight);
            ErrorL = el;
            if (weight > 0.99f)
            {
                WorstR = Mathf.Max(WorstR, er);
                WorstL = Mathf.Max(WorstL, el);
            }
        }

        static Vector3 Perp(Vector3 axis, Vector3 edge)
        {
            // LookRotation(forward, up): the model's Y lies along the axis, its X (the edge) as near `edge` as may be
            Vector3 e = edge - axis * Vector3.Dot(edge, axis);
            if (e.sqrMagnitude < 0.0001f) e = Vector3.Cross(axis, Vector3.up);
            if (e.sqrMagnitude < 0.0001f) e = Vector3.right;
            return Vector3.Cross(e.normalized, axis);
        }

        /// <summary>
        /// The turn about `axis` nearest to `q` (the twist of a swing-twist
        /// split). For a blade the edge may only face one way or the other,
        /// so the turn is the nearer of 0 and 180 degrees.
        /// </summary>
        static Quaternion Twist(Quaternion q, Vector3 axis, bool edge)
        {
            Vector3 v = Vector3.Project(new Vector3(q.x, q.y, q.z), axis);
            var tw = new Quaternion(v.x, v.y, v.z, q.w);
            float mag = Mathf.Sqrt(tw.x * tw.x + tw.y * tw.y + tw.z * tw.z + tw.w * tw.w);
            if (mag < 0.0001f) return Quaternion.identity;
            tw = new Quaternion(tw.x / mag, tw.y / mag, tw.z / mag, tw.w / mag);
            if (!edge) return tw;
            tw.ToAngleAxis(out float angle, out Vector3 ax);
            if (Vector3.Dot(ax, axis) < 0f) angle = -angle;
            angle = Mathf.DeltaAngle(0f, angle);
            return Mathf.Abs(angle) > 90f ? Quaternion.AngleAxis(180f, axis) : Quaternion.identity;
        }

        // ------------------------------------------------------------ a bow

        void Draw(float weight)
        {
            Transform body = transform;
            Transform bowT = w.Main.transform;
            if (gapFor != w.MainModel)
            {
                // how far the string stands behind the grip, from the model itself
                gapFor = w.MainModel;
                float far = 0f;
                foreach (var mf in bowT.GetComponentsInChildren<MeshFilter>(true))
                    if (mf.sharedMesh != null && mf.name != "Glow") far = Mathf.Max(far, mf.sharedMesh.bounds.max.z);
                stringGap = Mathf.Clamp(far, 0.06f, 0.13f);
            }
            // the trunk turns its left shoulder to the enemy; the head keeps looking at it
            const float Turn = 52f;
            if (spine != null) spine.rotation = Quaternion.AngleAxis(Turn * weight, body.up) * spine.rotation;
            if (neck != null) neck.rotation = Quaternion.AngleAxis(-Turn * 0.85f * weight, body.up) * neck.rotation;

            float lift = high ? 0.22f : 0f;
            Vector3 bowAt = body.TransformPoint(new Vector3(-0.07f, 1.42f + lift, 0.66f));
            Vector3 anchor = body.TransformPoint(new Vector3(0.03f, 1.46f - lift * 0.6f, 0.04f));
            Vector3 aim = (bowAt - anchor).normalized;
            // the bow upright (a little canted), its belly to the enemy; the string is on the model's +Z
            Quaternion model = Quaternion.LookRotation(-aim, (body.up + body.right * 0.12f).normalized);
            Quaternion hand = model * Quaternion.Inverse(bowT.localRotation);
            Vector3 handPos = bowAt - hand * Vector3.Scale(bowT.localPosition, haL.lossyScale);
            Reach(upL, loL, haL, handPos, body.TransformPoint(new Vector3(-0.5f, 1.1f, 0.1f)), weight, out float el);
            haL.rotation = Quaternion.Slerp(haL.rotation, hand, weight);
            ErrorL = el;

            // the right hand: to the string, back to the jaw, and away
            float pull = Smooth(Mathf.Clamp01((moveT - 0.16f) / 0.32f));
            bool loosed = moveT > 0.56f || move == "";
            Vector3 onString = bowT.position - aim * stringGap * body.lossyScale.y;
            Vector3 nock = Vector3.Lerp(onString, anchor, pull);
            Reach(upR, loR, haR, nock, body.TransformPoint(new Vector3(0.5f, 1.25f, -0.4f)), weight, out float er);
            ErrorR = er;
            drawn = loosed ? 0f : pull;
            PeakDrawn = Mathf.Max(PeakDrawn, drawn);
            if (weight > 0.99f && !loosed)
            {
                WorstR = Mathf.Max(WorstR, er);
                WorstL = Mathf.Max(WorstL, el);
            }
            // the arrow on the string until it is loosed
            if (arrow == null)
            {
                arrow = new GameObject("Nocked Arrow");
                arrow.transform.SetParent(body, false);
                arrow.AddComponent<MeshFilter>().sharedMesh = Arrow.Mesh;
                arrow.AddComponent<MeshRenderer>().sharedMaterial = Arrow.Wood;
                arrow.layer = Wardrobe.Layer;
            }
            arrow.SetActive(!loosed && moveT > 0.1f);
            ArrowSeen |= arrow.activeSelf;
            arrow.transform.position = nock;
            arrow.transform.rotation = Quaternion.LookRotation(aim, body.up);
            arrow.transform.localScale = Vector3.one * 1.1f;
        }

        public float Drawn => drawn;
        public bool ArrowShown => arrow != null && arrow.activeSelf;

        // ------------------------------------------------------------ two bones to a point

        /// <summary>
        /// Bend an arm so that its hand comes to `target` (as near as it can
        /// reach), the elbow on the side of `hint`; `weight` blends from the
        /// pose the clip gave. `error` is what is left between hand and target.
        /// </summary>
        static void Reach(Transform upper, Transform lower, Transform hand, Vector3 target, Vector3 hint, float weight, out float error)
        {
            Quaternion upper0 = upper.rotation, lower0 = lower.rotation;
            Vector3 a = upper.position;
            float l1 = (lower.position - a).magnitude, l2 = (hand.position - lower.position).magnitude;
            float want = Mathf.Clamp((target - a).magnitude, Mathf.Abs(l1 - l2) + 0.005f, l1 + l2 - 0.002f);
            // 1. the elbow: opened or closed until the hand is as far from the shoulder as the target is
            float inner = Mathf.Acos(Mathf.Clamp((l1 * l1 + l2 * l2 - want * want) / (2f * l1 * l2), -1f, 1f)) * Mathf.Rad2Deg;
            Vector3 toUpper = (a - lower.position).normalized, toHand = (hand.position - lower.position).normalized;
            Vector3 hinge = Vector3.Cross(toUpper, toHand);
            if (hinge.sqrMagnitude < 0.00001f) hinge = Vector3.Cross(toUpper, hint - lower.position);
            if (hinge.sqrMagnitude < 0.00001f) hinge = Vector3.up;
            hinge.Normalize();
            float now = Vector3.Angle(toUpper, toHand);
            lower.rotation = Quaternion.AngleAxis(inner - now, hinge) * lower.rotation;
            // 2. the shoulder: swing the whole arm so the hand lies toward the target
            upper.rotation = Quaternion.FromToRotation(hand.position - a, target - a) * upper.rotation;
            // 3. the elbow's side: turn the arm about the line to the target
            Vector3 line = (target - a).normalized;
            Vector3 elbow = Vector3.ProjectOnPlane(lower.position - a, line), side = Vector3.ProjectOnPlane(hint - a, line);
            if (elbow.sqrMagnitude > 0.00001f && side.sqrMagnitude > 0.00001f)
                upper.rotation = Quaternion.AngleAxis(Vector3.SignedAngle(elbow, side, line), line) * upper.rotation;
            if (weight < 0.999f)
            {
                // (the forearm is the upper arm's child: its turn is blended relative to it)
                Quaternion u = upper.rotation, bent = Quaternion.Inverse(u) * lower.rotation, was = Quaternion.Inverse(upper0) * lower0;
                upper.rotation = Quaternion.Slerp(upper0, u, weight);
                lower.rotation = upper.rotation * Quaternion.Slerp(was, bent, weight);
            }
            error = (hand.position - target).magnitude;
        }
    }
}
