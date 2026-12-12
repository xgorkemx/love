using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>A townsperson, guard, shopkeeper or teleporter standing in the world.</summary>
    public class Person : MonoBehaviour
    {
        public static readonly List<Person> All = new List<Person>();
        public string Title = "";       // "Armorer Gao Jin\n[Armor Shop]"
        public string Shop = "";
        public string TeleportCity = "";
        public string Caravan = "";     // the city whose caravan master this is
        public float Height = 1.9f;
        public int Index;
        public Folk Design;
        public int Surfaces;
        public string NpcId = "";
        AnimPlayer anim;
        string idle = "";
        bool built;
        object data;

        public bool Interactive => Shop != "" || TeleportCity != "" || Caravan != "" || (NpcId != "" && Quests.NpcNames.ContainsKey(NpcId));

        public static Person Create(object d, Transform parent)
        {
            var go = new GameObject(J.S(d, "name", "Person"));
            go.layer = G.ActorLayer;
            go.transform.SetParent(parent, false);
            go.transform.position = G.OnGroundMin(G.P(J.Get(d, "p")));
            go.transform.rotation = G.Yaw(J.F(d, "yaw"));
            var p = go.AddComponent<Person>();
            p.data = d;
            p.Title = J.S(d, "label", go.name);
            p.Shop = J.S(d, "shop");
            p.TeleportCity = J.S(d, "teleport");
            p.Caravan = J.S(d, "caravan");
            p.NpcId = J.S(d, "npc_id");
            p.Index = All.Count;
            var col = go.AddComponent<CapsuleCollider>();
            col.center = new Vector3(0f, 0.95f, 0f);
            col.height = 1.9f;
            col.radius = 0.4f;
            All.Add(p);
            return p;
        }

        /// <summary>The model is made the first time the player comes near, so the start is quick.</summary>
        void Build()
        {
            built = true;
            // everyone on the body model is dressed in the Unity client's own designs
            Design = Folk.For(data, Index);
            if (G.Prefab("characters/body_" + Looks.Genders[Design.Gender] + ".gltf") != null && Wardrobe.Data != null)
            {
                Folk.Build(Design, data, transform, out anim, out int surfaces);
                Surfaces = surfaces;
                if (anim != null) idle = AvatarView.Clip(anim, J.S(data, "anim", "Idle") != "" ? J.S(data, "anim", "Idle") : "Idle");
            }
            else if (J.Has(data, "m"))
            {
                var prefab = G.Prefab(J.S(data, "m"));
                if (prefab == null) return;
                var body = Instantiate(prefab, transform, false);
                body.transform.localScale = prefab.transform.localScale * J.F(data, "s", 1f);
                anim = body.AddComponent<AnimPlayer>();
                anim.Setup(G.Clips(J.S(data, "m")));
                idle = anim.Pick("Idle", "Idle_Loop");
            }
            else
            {
                AvatarView.Build(J.I(data, "look", -1), transform, out anim);
                if (anim != null) idle = AvatarView.Clip(anim, J.S(data, "anim", "Idle"));
            }
            foreach (var t in GetComponentsInChildren<Transform>(true)) t.gameObject.layer = G.ActorLayer;
            if (anim != null && idle != "") anim.Play(idle);
        }

        void Update()
        {
            if (built || Player.Me == null) return;
            if ((Player.Me.transform.position - transform.position).sqrMagnitude < 170f * 170f) Build();
        }

        void OnDestroy() => All.Remove(this);
    }
}
