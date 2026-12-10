using UnityEngine;

namespace Jade
{
    /// <summary>Turns the pattern of a teleport circle.</summary>
    public class Spin : MonoBehaviour
    {
        public Material Mat;
        void Update()
        {
            if (Mat != null) Mat.SetFloat("_Spin", Time.time * 0.6f);
        }
    }
}
