# Assets and rendering

## Export (Spine editor)

- Binary `.skel.bytes` for builds (smaller, faster); `.json` is fine for reading names. Plain
  `.skel` and `.atlas` do not import: use `.skel.bytes` and `.atlas.txt`.
- Editor and runtime `major.minor` must match.
- Turn animation clean-up off (it removes setup-pose keys that Mecanim needs).
- Padding 2; one atlas page per skeleton where possible.

## PMA or straight alpha: all four must agree

| | Straight alpha (4.3 import default) | Premultiplied |
|---|---|---|
| Packer "Premultiply alpha" | off, Bleed on | on |
| Texture sRGB | on | off |
| Alpha Is Transparency | on | off |
| Material "Straight Alpha Texture" | on | off |

- `pma:true` in `.atlas.txt` tells you how it was packed.
- PMA needs Gamma colour space; Linear projects use straight alpha.
- Edit > Preferences > Spine chooses the import preset. Changing it does not fix assets already
  imported.

## SkeletonDataAsset

- `scale` maps pixels to units (0.01 = 100 px per unit). Check it before adding a second skeleton
  next to existing ones; differing import scales are a common size bug. Fix on a view transform if
  changing the asset would move existing prefabs.
- Default mix and per-pair mix durations live here and are shared by all instances.

## SkeletonGraphic (uGUI)

- Materials must use `Spine/SkeletonGraphic*` shaders (shipped under
  `Runtime/spine-unity/Materials/UI-PMATexture` and `UI-StraightAlphaTex`). A world material looks
  black or breaks on device.
- Under a fading `CanvasGroup` use the `CanvasGroup` material variants, enable
  `MeshSettings.canvasGroupCompatible`, and turn PMA Vertex Colors off (unless using Tint Black).
- Create from code (editor tools):
  `SkeletonGraphic.NewSkeletonGraphicGameObject(dataAsset, parent, material)`, or
  `AddSkeletonGraphicAnimationComponents(go, dataAsset, material)` on an existing object.
- Swap data at runtime: `graphic.skeletonDataAsset = asset; graphic.Initialize(true);` then
  re-subscribe events and re-cache bones. A serialized initial skin name missing from the new asset
  makes `Initialize` throw: clear or set `graphic.initialSkinName` first, and check the material
  matches the new atlas (PMA or straight).
- One texture by default. Several pages or blend modes need "Multiple CanvasRenderers" (slower);
  prefer a single page.
- Make the RectTransform cover the mesh (`MatchRectTransformWithBounds()`), or `RectMask2D` culls
  it early.
- Tint Black needs TexCoord1 and TexCoord2 in the Canvas additional shader channels.

## Draw calls and sorting

- Each change of material along the slot draw order is a new submesh / draw call. Several atlas
  pages or additive / multiply slots interleaved in the order multiply draw calls.
- Skeletons batch only when they share material and sit next to each other in sorting order.
- Order with Sorting Layer / Order in Layer; use a `SortingGroup` when a multi-material skeleton or
  its followers must sort as one.
- Do not edit `MeshRenderer.materials`: Spine rewrites them. Use `CustomMaterialOverride`
  (`Material→Material` on SkeletonRenderer, `Texture→Material` on SkeletonGraphic) or
  `CustomSlotMaterials`.
- To draw something between slots: `SkeletonRenderSeparator` (world), separator slots on
  SkeletonGraphic.
- Keep Z spacing 0 unless the shader writes depth.
- URP shaders are a separate package (spine-unity URP Shaders). `RepackAttachmentsSettings`
  (`Spine.Unity.AttachmentTools`) can repack a mixed skin into one texture; source textures need
  Read/Write and no compression.
