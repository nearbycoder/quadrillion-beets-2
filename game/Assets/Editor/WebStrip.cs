using System.Collections.Generic;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Rendering;
using UnityEngine;
using UnityEngine.Rendering;

namespace Beets.EditorTools
{
    /// <summary>
    /// Lane R: the web and phone builds leave out shader variants they can never switch on: the props' distance dissolve
    /// (desktop Ultra only, Settings) and the harness's still-plants switch. Less to download, load and compile.
    /// </summary>
    class WebStrip : IPreprocessShaders
    {
        public int callbackOrder => 10;
        static readonly ShaderKeyword fade = new ShaderKeyword("_BEETS_PROPFADE"), still = new ShaderKeyword("_BEETS_MVSTILL");
        public void OnProcessShader(Shader shader, ShaderSnippetData snippet, IList<ShaderCompilerData> data)
        {
            var t = EditorUserBuildSettings.activeBuildTarget;
            if (t != BuildTarget.WebGL && t != BuildTarget.iOS && t != BuildTarget.Android) return;
            for (int i = data.Count - 1; i >= 0; i--)
                if (data[i].shaderKeywordSet.IsEnabled(fade) || data[i].shaderKeywordSet.IsEnabled(still)) data.RemoveAt(i);
        }
    }
}
