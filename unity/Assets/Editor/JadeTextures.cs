using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

/// Import settings for every image copied from the Godot project, so nobody has
/// to set them by hand: compressed, at most 1024 px, normal maps marked as such.
public class JadeTextures : AssetPostprocessor
{
    static readonly Regex NormalName = new Regex(@"_[Nn]ormal(_png)?\.(png|jpg)$");

    void OnPreprocessTexture()
    {
        if (!assetPath.StartsWith("Assets/Resources/G/")) return;
        var t = (TextureImporter)assetImporter;
        bool ui = assetPath.Contains("/ui/");
        t.textureShape = TextureImporterShape.Texture2D;
        t.textureType = NormalName.IsMatch(assetPath) ? TextureImporterType.NormalMap : TextureImporterType.Default;
        t.textureCompression = TextureImporterCompression.Compressed;
        t.maxTextureSize = ui ? 2048 : 1024;
        t.mipmapEnabled = !ui;
        t.npotScale = ui ? TextureImporterNPOTScale.None : TextureImporterNPOTScale.ToNearest;
        t.wrapMode = ui ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
        t.filterMode = ui ? FilterMode.Bilinear : FilterMode.Trilinear;
        t.anisoLevel = assetPath.Contains("/materials/") ? 8 : 2;
        t.alphaSource = TextureImporterAlphaSource.FromInput;
        t.isReadable = false;
        // data, not colour: the kit's baked occlusion and the texture sets' normal and AO/roughness/metal maps
        // (the normal maps stay plain RGB; Jade/Building unpacks them itself)
        string file = System.IO.Path.GetFileName(assetPath);
        bool data = file.EndsWith("_ao.jpg") || (assetPath.Contains("/materials/") && (file == "nor.jpg" || file == "arm.jpg"));
        t.sRGBTexture = !data;
        if (file.EndsWith("_ao.jpg"))
        {
            t.wrapMode = TextureWrapMode.Clamp;
            t.anisoLevel = 4;
        }
        if (file == "nor.jpg") t.textureCompression = TextureImporterCompression.CompressedHQ;
        // the scans from nature (tools/unity/nature): normal and AO/roughness maps are data; a leaf's shape
        // is in its colour map's alpha and must not thin out in the small copies seen from afar
        if (assetPath.Contains("/nature2/"))
        {
            bool scanData = file.EndsWith("_nor.jpg") || file.EndsWith("_arm.jpg");
            t.sRGBTexture = !scanData;
            t.anisoLevel = 4;
            if (file.EndsWith("_nor.jpg")) t.textureCompression = TextureImporterCompression.CompressedHQ;
            if (file.EndsWith("_diff.png"))
            {
                t.alphaIsTransparency = false;
                t.mipMapsPreserveCoverage = true;
                t.alphaTestReferenceValue = 0.4f;
            }
        }
    }
}
