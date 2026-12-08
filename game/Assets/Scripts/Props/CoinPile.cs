using UnityEngine;

namespace Beets
{
    /// <summary>Loose change. Walk over it.</summary>
    public class CoinPile : Interactable
    {
        public float coins;
        Vector3 pos;
        static int posFrame = -1;
        static Vector3 me;
        void Awake() => pos = transform.position;
        public override string Prompt => null;
        public override void Use() {}
        public override void Refresh() => gameObject.SetActive(!Flag);
        void Update()
        {
            if (G == null || G.InMenu) return;
            if (posFrame != Time.frameCount)
            {
                posFrame = Time.frameCount;
                me = G.Player.transform.position;
            }
            if ((me - pos).sqrMagnitude > 2.2f) return;
            Flag = true;
            G.Earn(coins);
            Sfx.Play("coin");
            Fx.Coins(pos, 8);
            gameObject.SetActive(false);
        }
    }
}
