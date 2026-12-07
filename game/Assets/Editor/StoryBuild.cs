using System.Diagnostics;
using System.IO;
using UnityEditor;
using Debug = UnityEngine.Debug;

namespace Beets.EditorTools
{
    /// <summary>
    /// Keeps the game's copy of the dialogue (Resources/Story/dialogue.json) in step with design/dialogue.json. The copy
    /// carries each line's voice key, and the keys are made by blender/voice.py, so this runs its --sync step.
    /// </summary>
    public static class StoryBuild
    {
        const string Design = "../design/dialogue.json", Copy = "Assets/Resources/Story/dialogue.json";
        [MenuItem("Beets/Sync dialogue")]
        public static void Sync()
        {
            if (!File.Exists(Design)) return;
            if (File.Exists(Copy) && File.GetLastWriteTimeUtc(Copy) >= File.GetLastWriteTimeUtc(Design)) return;
            try
            {
                var p = Process.Start(new ProcessStartInfo("python3", "../blender/voice.py --sync")
                                      { UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true, CreateNoWindow = true });
                string err = p.StandardError.ReadToEnd();
                p.WaitForExit(30000);
                if (p.ExitCode != 0) Debug.LogWarning("BEETS dialogue sync failed: " + err);
            }
            catch (System.Exception e)
            {
                Debug.LogWarning("BEETS dialogue sync needs python3 (run python3 blender/voice.py --sync): " + e.Message);
            }
            AssetDatabase.ImportAsset(Copy);
        }
    }
}
