using UnityEditor;
using UnityEngine;

namespace Beets.EditorTools
{
    /// <summary>Music and ambience are streamed from disk as Vorbis. Short sounds stay ready in memory.</summary>
    public class AudioImport : AssetPostprocessor
    {
        // lane R: bump when the settings below change, so existing clips are imported again with them
        public override uint GetVersion() => 2;
        void OnPreprocessAudio()
        {
            var importer = (AudioImporter)assetImporter;
            string name = System.IO.Path.GetFileNameWithoutExtension(assetPath);
            if (assetPath.Contains("/Resources/Voice/"))
            {
                // spoken lines: hundreds of them, each loaded only while it plays
                importer.forceToMono = true;
                var v = importer.defaultSampleSettings;
                v.loadType = AudioClipLoadType.CompressedInMemory;
                v.compressionFormat = AudioCompressionFormat.Vorbis;
                v.quality = .45f;
                importer.defaultSampleSettings = v;
                v.compressionFormat = AudioCompressionFormat.AAC; // browsers have no Vorbis decoder
                // lane R: the web build re-encodes these 40 kbps lines as AAC at ~120 kbps (a fifth of the download); 0.2 is
                // its next step down (~70-95 kbps mono), still clean for speech. Lower settings give the same.
                v.quality = .2f;
                importer.SetOverrideSampleSettings("WebGL", v);
                return;
            }
            bool longTrack = name.StartsWith("music") || name.StartsWith("amb") || assetPath.Contains("/Score/");
            var settings = importer.defaultSampleSettings;
            settings.loadType = longTrack ? AudioClipLoadType.Streaming : AudioClipLoadType.DecompressOnLoad;
            settings.compressionFormat = longTrack ? AudioCompressionFormat.Vorbis : AudioCompressionFormat.ADPCM;
            settings.quality = .6f;
            importer.defaultSampleSettings = settings;
            if (!longTrack) return;
            settings.loadType = AudioClipLoadType.CompressedInMemory; // browsers cannot stream
            settings.compressionFormat = AudioCompressionFormat.AAC;
            importer.SetOverrideSampleSettings("WebGL", settings);
        }
    }
}
