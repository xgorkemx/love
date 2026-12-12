using UnityEngine;

namespace Jade
{
    /// <summary>The MMO camera: it follows the player; the right button turns it, the wheel zooms.</summary>
    public class CameraRig : MonoBehaviour
    {
        public static CameraRig I;
        /// <summary>The start screens hold the camera: the rig stands still.</summary>
        public static bool Free;
        float yaw = 180f, pitch = 32f, dist = 14f, wantDist = 14f;
        Vector3 focus;
        Camera cam;

        public static CameraRig Create()
        {
            var cam = Camera.main;
            if (cam == null)
            {
                var go = new GameObject("Main Camera") { tag = "MainCamera" };
                cam = go.AddComponent<Camera>();
                go.AddComponent<AudioListener>();
            }
            cam.nearClipPlane = 0.3f;
            cam.farClipPlane = 1100f;
            cam.fieldOfView = 55f;
            var far = new float[32];
            far[G.ScatterLayer] = 320f;
            far[G.ActorLayer] = 170f;
            cam.layerCullDistances = far;
            cam.layerCullSpherical = true;
            I = cam.gameObject.AddComponent<CameraRig>();
            I.cam = cam;
            cam.depthTextureMode |= DepthTextureMode.Depth;      // the water reads how deep it is from it
            JadePost.Attach(cam);
            return I;
        }

        /// <summary>Jump to the player at once (after a teleport), looking the way the character looks.</summary>
        public void Snap()
        {
            if (Player.Me == null) return;
            focus = Player.Me.transform.position + Vector3.up * 1.5f;
            yaw = Player.Me.transform.eulerAngles.y;
            Apply();
        }

        public void SetView(float newYaw, float newPitch, float newDist)
        {
            yaw = newYaw;
            pitch = newPitch;
            dist = wantDist = newDist;
            if (Player.Me != null) focus = Player.Me.transform.position + Vector3.up * 1.5f;
            Apply();
        }

        bool turning;
        float shake, shakeLeft, shakeTime = 1f;

        /// <summary>A short tremble of the view (heavy blows, thunder).</summary>
        public void Shake(float metres, float seconds)
        {
            if (!Options.Now.Shake || (shakeLeft > 0f && shake > metres)) return;
            shake = metres;
            shakeLeft = shakeTime = Mathf.Max(0.05f, seconds);
        }

        void LateUpdate()
        {
            if (Player.Me == null || Free) return;
            if (Input.GetMouseButtonDown(1)) turning = !Hud.I.MouseOverUi;     // a right click in a window is not a turn
            if (Input.GetMouseButton(1) && turning)
            {
                yaw += Input.GetAxis("Mouse X") * 4f * Options.Turn;
                pitch = Mathf.Clamp(pitch - Input.GetAxis("Mouse Y") * 3f * Options.Turn * (Options.Now.InvertY ? -1f : 1f), 6f, 78f);
            }
            float wheel = Input.GetAxis("Mouse ScrollWheel");
            if (Mathf.Abs(wheel) > 0.0001f && !Hud.I.MouseOverUi) wantDist = Mathf.Clamp(wantDist * (1f - wheel * 1.2f), 4f, 34f);
            dist = Mathf.Lerp(dist, wantDist, Mathf.Clamp01(Time.deltaTime * 8f));
            Vector3 want = Player.Me.transform.position + Vector3.up * 1.5f;
            focus = Vector3.Lerp(focus, want, Mathf.Clamp01(Time.deltaTime * 12f));
            Apply();
        }

        void Apply()
        {
            Quaternion rot = Quaternion.Euler(pitch, yaw, 0f);
            Vector3 pos = focus - rot * Vector3.forward * dist;
            float ground = G.HeightAt(pos.x, pos.z) + 0.5f;
            if (pos.y < ground) pos.y = ground;
            cam.transform.position = pos;
            cam.transform.LookAt(focus);
            if (shakeLeft > 0f)
            {
                shakeLeft -= Time.deltaTime;
                cam.transform.position += Random.insideUnitSphere * shake * Mathf.Clamp01(shakeLeft / shakeTime);
            }
        }
    }
}
