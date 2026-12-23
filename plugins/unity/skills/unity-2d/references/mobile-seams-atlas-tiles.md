# Seams, UI blur, atlas variants and late binding, palettes and 47-tile rules

Unity 6 mobile 2D. "(unverified)" = not confirmed in official docs or by running it here.

## 1. Seams and gaps between tiles (check in this order, Game view at 1x, camera moving)

- Geometry: `Grid.cellSize` = tile px / PPU exactly, `cellGap` 0, pivots on whole pixels, tilemap
  transforms on multiples of 1/PPU.
- One atlas for all tiles of a tilemap: Padding >= 2 (default 4), Allow Rotation off, Tight Packing
  off; Alpha Dilation for soft transparent edges. A raw sheet with touching cells bleeds under
  Bilinear: extrude edge pixels in the source, or atlas it.
- Filter: Point for pixel art. HD Bilinear needs extruded or dilated edges.
- Mipmaps off (sprite and atlas) when zoom is fixed. If zoom-out needs them, each level halves the
  effective padding: raise padding and test the farthest zoom.
- Compression: ASTC/ETC2 encode blocks, so colors mix across a sprite boundary inside a block. Pixel
  art: None. HD: padding >= block width, or a smaller block (rule of thumb, unverified).
- Camera: whole screen pixels per art pixel (Pixel Perfect Camera, or ortho size = screen height /
  (2 x PPU x integer zoom)). A fractional zoom gives hairlines that come and go.
- Pipeline asset: MSAA off and Render Scale 1 while diagnosing; both can produce edge artifacts.
- Shimmer (pixels changing width in motion) is not a seam: measure it (procedures P6b).

## 2. Blurry TMP/UI, and physics jitter

- Upscale Render Texture renders the scene at about the reference resolution. A Screen Space -
  Camera or World Space canvas drawn by that camera is upscaled with it, so small text breaks up.
- Fix: HUD on **Screen Space - Overlay** (native resolution). World labels and damage numbers: place
  them on the overlay with `Camera.WorldToScreenPoint` (check alignment with Crop Frame bars,
  unverified).
- Pixel-style UI: Canvas Scaler Constant Pixel Size with an integer scale (for example
  `PixelPerfectCamera.pixelRatio`); pixel fonts as a raster TMP font asset with Point atlas, not SDF.
- Keep `Rigidbody2D.interpolation = Interpolate`; turning it off trades sub-pixel wobble for physics
  steps (50 Hz judder at 60/120 Hz). Jitter usually means the camera and target round differently:
  - follow `transform.position` in LateUpdate (or Cinemachine), not `rb.position` in FixedUpdate;
  - never write `transform.position` on an interpolated body (use `linearVelocity`, `MovePosition`);
  - keep art on a child so any snapping moves the visual, not the body.

## 3. Sprite Atlas variants and late binding

**Variant**: Type = Variant, Master Atlas, Scale (0.5 for low tier). It has no packables of its own.
V2 script: `SpriteAtlasAsset.SetIsVariant(true)`, `SetMasterAtlas(masterSpriteAtlas)`, then
`SpriteAtlasImporter.variantScale`. If master and variant are both in the build and not selected by
code, Unity picks one at random: turn the master's Include in Build off (or load by tier). Both off
with no loader = invisible sprites.

**Late binding**: Include in Build off, then answer `SpriteAtlasManager.atlasRequested`. Editor Play
mode also shows sprites missing without a loader. Register before the first such sprite loads.

```csharp
using System;
using UnityEngine;
using UnityEngine.AddressableAssets;
using UnityEngine.ResourceManagement.AsyncOperations;
using UnityEngine.U2D;

public static class LateAtlas
{
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Hook() => SpriteAtlasManager.atlasRequested += Load;

    // Assumes the atlas address equals the atlas name (the tag Unity passes).
    static void Load(string tag, Action<SpriteAtlas> bind) =>
        Addressables.LoadAssetAsync<SpriteAtlas>(tag).Completed += handle =>
        {
            if (handle.Status == AsyncOperationStatus.Succeeded) bind(handle.Result);
            else Debug.LogError($"Atlas '{tag}' failed to load");
        };
}
```

- Keep the handle and `Addressables.Release` it when the level unloads (omitted above). Sprites are
  blank until the load completes: preload behind the loading screen.
- Manual documents Resources and AssetBundle loading; the Addressables form, whether to keep Include
  in Build off for addressable atlases, and duplicate textures are unverified: check the Addressables
  build report for the atlas texture appearing twice.

**Verify packing by reading back** (editor, after `SpriteAtlasUtility.PackAtlases`):

- `atlas.spriteCount` = expected count, and `atlas.CanBindTo(sprite)` for each expected source sprite
  (false = not in this atlas).
- One page: distinct `UnityEditor.Sprites.SpriteUtility.GetSpriteTexture(sprite, true)` (P3).
- At runtime `atlas.GetSprite(name)` returns a clone: cache it, `Destroy` it when done.
  `GetSprites(array)` also clones; size the array with `spriteCount`.

## 4. Tile Palette from code, hex and isometric

Editor script (package `com.unity.2d.tilemap`). The palette is a prefab; paint into its child
Tilemap and save it (the paint-and-save round trip is unverified: reopen it in Tile Palette).

```csharp
using UnityEditor;
using UnityEditor.Tilemaps;
using UnityEngine;
using UnityEngine.Tilemaps;

public static class PaletteBuilder
{
    public static void Create(string folder, string name, TileBase[] tiles, int columns)
    {
        GameObject palette = GridPaletteUtility.CreateNewPalette(folder, name,
            GridLayout.CellLayout.Rectangle, GridPalette.CellSizing.Automatic,
            Vector3.one, GridLayout.CellSwizzle.XYZ);
        string path = AssetDatabase.GetAssetPath(palette);
        GameObject root = PrefabUtility.LoadPrefabContents(path);
        var map = root.GetComponentInChildren<Tilemap>();
        for (int i = 0; i < tiles.Length; i++)
            map.SetTile(new Vector3Int(i % columns, -(i / columns), 0), tiles[i]);
        PrefabUtility.SaveAsPrefabAsset(root, path);
        PrefabUtility.UnloadPrefabContents(root);
    }
}
```

| Grid             | cellLayout / swizzle                   | cellSize (x, y)                     | Sorting                                                             |
| ---------------- | -------------------------------------- | ----------------------------------- | ------------------------------------------------------------------- |
| Isometric 2:1    | Isometric / XYZ                        | (1, 0.5)                            | Custom Axis (0, 1, 0); renderer Individual if actors walk between   |
| Isometric Z as Y | IsometricZAsY / XYZ                    | (1, 0.5)                            | Custom Axis z = cellSize.y x -0.5 - 0.01 = -0.26; Individual        |
| Hex point top    | Hexagon / XYZ                          | (0.8659766, 1) regular hexagon      | default unless tiles overlap upward, then Custom Axis (0, 1, 0)     |
| Hex flat top     | Hexagon / YXZ (x and y axes swapped)   | (0.8659766, 1), same values swapped | same                                                                |

- Cell sizes are for art of that exact ratio; otherwise x = px width / PPU, y = px height / PPU
  (flat top: swap). The 0.8659766 preset and hex sorting rows are unverified.
- URP 2D: Custom Axis lives on the Renderer 2D asset (P10). Chunk mode needs one atlas for all tiles
  and cannot interleave other renderers between tiles.
- Pass the same layout, cell size and swizzle to `CreateNewPalette` (its 8-argument overload also
  takes sort mode and axis). Rules: `HexagonalRuleTile`, `IsometricRuleTile`.

## 5. 47-tile (blob) Rule Tile from sprites

A diagonal counts only when both adjacent cardinals are filled, which leaves 47 of 256 masks. Bits:
N 1, E 2, S 4, W 8, NE 16, SE 32, SW 64, NW 128. Name each sprite `<anything>_<mask>`; the mapping
comes from the name because sheet layouts differ. Rules are mutually exclusive, so order is free.
Rectangular grids only. For 16-tile cardinal sets use `TilemapJobs.CreateRuleTile` (P4).

```csharp
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Tilemaps;

public static class BlobRuleTileBuilder
{
    static readonly Vector3Int[] Dirs =
    {
        new(0, 1, 0), new(1, 0, 0), new(0, -1, 0), new(-1, 0, 0),
        new(1, 1, 0), new(1, -1, 0), new(-1, -1, 0), new(-1, 1, 0)
    };

    public static void Create(Sprite[] sprites, string assetPath)
    {
        var byMask = new Dictionary<int, Sprite>();
        foreach (Sprite s in sprites)
            byMask.Add(int.Parse(s.name.Substring(s.name.LastIndexOf('_') + 1)), s);

        var tile = ScriptableObject.CreateInstance<RuleTile>();
        for (int mask = 0; mask < 256; mask++)
        {
            if (!IsBlob(mask)) continue;
            var rule = new RuleTile.TilingRule
            {
                m_Sprites = new[] { byMask[mask] },   // throws on a missing piece
                m_ColliderType = Tile.ColliderType.Grid,
                m_Neighbors = new List<int>(),
                m_NeighborPositions = new List<Vector3Int>()
            };
            for (int i = 0; i < 8; i++)
            {
                if (i >= 4 && !CardinalsFilled(mask, i - 4)) continue;   // diagonal: don't care
                rule.m_NeighborPositions.Add(Dirs[i]);
                rule.m_Neighbors.Add((mask & (1 << i)) != 0
                    ? RuleTile.TilingRuleOutput.Neighbor.This
                    : RuleTile.TilingRuleOutput.Neighbor.NotThis);
            }
            tile.m_TilingRules.Add(rule);
        }
        tile.m_DefaultSprite = byMask[255];
        AssetDatabase.CreateAsset(tile, assetPath);
    }

    // corner 0..3 = NE, SE, SW, NW; its cardinals are bits corner and (corner + 1) % 4.
    static bool CardinalsFilled(int mask, int corner) =>
        (mask & (1 << corner)) != 0 && (mask & (1 << ((corner + 1) % 4))) != 0;

    static bool IsBlob(int mask)
    {
        for (int c = 0; c < 4; c++)
            if ((mask & (16 << c)) != 0 && !CardinalsFilled(mask, c)) return false;
        return true;
    }
}
```

Verify: `m_TilingRules.Count == 47`, then paint test shapes and compare `Tilemap.GetSprite(cell)` with
the expected mask (as P4).

## Sources (docs.unity.com / docs.unity3d.com)

- Manual 6000.3: URP Pixel Perfect Camera reference; Sprite Atlas reference; Master and variant
  sprite atlases; Load sprite atlases manually at runtime; Isometric Tilemap Renderer modes;
  Hexagonal Tilemap.
- Scripting: `SpriteAtlas`, `SpriteAtlas.GetSprites`, `SpriteAtlasManager`, `SpriteAtlasAsset`,
  `SpriteAtlasImporter`, `Rigidbody2D.interpolation`.
- Packages: 2D Tilemap `GridPaletteUtility`; Tilemap Extras 6.0 `RuleTile.TilingRule`,
  `TilingRuleOutput`.
