using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Fallback for finding the area at a point, used until world.bytes carries a zone map. An instance method
    /// WorldData.ZoneAt takes precedence over this extension once it exists.
    /// </summary>
    public static class WorldZones
    {
        public static int ZoneAt(this WorldData w, float x, float z)
        {
            float r = new Vector2(x, z).magnitude, a = (Mathf.Atan2(z, x) * Mathf.Rad2Deg + 360) % 360;
            if (r < 50) return -1;
            if (x > 300) return 9;
            if (w.Height(x, z) < -20) return 8;
            bool outer = r > 188;
            if (a < 40 || a > 340) return outer && a > 285 ? 7 : 1;
            if (a < 95) return outer && a > 50 ? 4 : 2;
            if (a < 130) return outer ? 4 : 3;
            if (a < 185) return outer ? 6 : 3;
            if (a < 225) return outer ? 6 : 0;
            if (a < 285) return 5;
            return outer ? 7 : 5;
        }
    }
}
