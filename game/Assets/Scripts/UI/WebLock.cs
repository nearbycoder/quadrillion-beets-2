namespace Beets
{
    /// <summary>Lane V: the browser's own pointer lock (Plugins/WebGL/WebLock.jslib). Elsewhere, always held.</summary>
    public static class WebLock
    {
#if UNITY_WEBGL && !UNITY_EDITOR
        [System.Runtime.InteropServices.DllImport("__Internal")] static extern int BeetsWeb_Locked();
        public static bool Held => BeetsWeb_Locked() != 0;
#else
        public static bool Held => true;
#endif
    }
}
