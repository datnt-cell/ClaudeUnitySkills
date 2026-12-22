---
name: unity-draw-calls
description: "Use when the task is to reduce or explain draw calls, batches or SetPass calls in a Unity 6 game, especially URP on mobile and 2D: SRP Batcher, GPU Resident Drawer, static or dynamic batching, GPU instancing, sprite atlases, material sharing, Frame Debugger batch breaks, 'why are these not batching'. For an unexplained low frame rate, start with unity-performance."
license: MIT
---

# Unity draw calls

Reduce CPU rendering cost, and prove it. A lower draw call count is not the goal; a shorter frame
on the target device is.

## Understand

1. **Check the bound first.** If the frame is GPU bound (fill rate, overdraw, shader cost) or
   script bound, fewer draw calls will not help. Hand off to `unity-performance`.
2. **Three counters, three meanings.** Draw calls, batches and SetPass calls move independently.
   Record all three. Under the SRP Batcher, SetPass and CPU time matter more than the draw count.
3. **The advice depends on the pipeline.** Identify Built-in, URP or HDRP, and 2D or 3D renderer,
   before changing a setting. Much older advice applies to Built-in only.

### URP 3D, Unity 6.3 (from the Manual's "choose a method" page)

| Method | Setting | Note |
|---|---|---|
| SRP Batcher | On | URP Asset > Rendering; show advanced properties if hidden |
| GPU Resident Drawer | On (Instanced Drawing) | Needs Forward+ (or Deferred+), SRP Batcher, BatchRendererGroup Variants = Keep All |
| Material "Enable GPU Instancing" | Off | Avoids extra shader variants |
| Static batching | Off | Not compatible with the BRG API or GPU Resident Drawer |
| MaterialPropertyBlock | Avoid | Makes that renderer incompatible with the SRP Batcher |

Built-in is different: static batching on, GPU instancing for repeated meshes, no SRP Batcher.

GPU instancing and the SRP Batcher are alternatives for the same renderer. To instance on purpose
in URP, call `Graphics.RenderMeshInstanced`, or make the shader SRP Batcher incompatible and enable
instancing on the material. Do this only with a measured gain.

A custom shader is SRP Batcher compatible when built-in properties are in `UnityPerDraw`, material
properties are in `UnityPerMaterial`, and every variant has the same layout.

### 2D and UI

- **A sprite atlas is not a guaranteed batch reduction.** Measured in `unity-2d` (20 sprites,
  Sprite-Lit-Default, SRP Batcher): 21 batches with and without the atlas; bound textures 20 to 1.
  Claim an atlas win only from a before/after on this project.
- Sorting layer, order in layer, material and texture all affect what can be drawn together. Read
  the break reason in the Frame Debugger instead of guessing.
- On uGUI, a change inside a Canvas rebuilds that Canvas. Splitting static and animated elements
  lowers rebuild cost, and can add draw calls. Measure both.

## Do

1. **Baseline.** Fixed scene, camera position and device. Record batches, SetPass, draw calls, CPU
   and GPU frame time. Sources: Game view > Stats; Window > Analysis > Profiler > Rendering; with
   the UnitySkills REST server, `profiler_get_rendering_stats` (see `unity-performance/actions/`).
2. **Find the reason.** Window > Analysis > Frame Debugger > Enable. List the largest groups of
   separate draws and why each broke. "Hybrid Batch Group" means GPU Resident Drawer draws.
3. **Fix one cause, then measure again.** In this order:
   - Pipeline settings from the table above.
   - Incompatible shaders.
   - Material clones: reading `renderer.material` creates a copy. Use `sharedMaterial` to read.
     Writing to `sharedMaterial` changes every user and, in the Editor, the asset on disk. For
     per-object variation use Material Variants, or `unity_RendererUserValue` with the GPU
     Resident Drawer.
   - Too many distinct materials: share them; atlas textures where the measurement supports it.
   - Too many renderers: occlusion culling, LOD Groups, fewer cameras. Keep each only if it
     measures better; culling has its own CPU cost.
4. **Combine meshes last**, for non-moving geometry that nothing above handles. Combine per spatial
   chunk so frustum culling still works, set `IndexFormat.UInt32` above 65,535 vertices, keep
   colliders separate, and count the added memory.

For GPU Resident Drawer audit and enable steps, use `unity-performance/references/procedures.md`
(P2 and P12).

## Verify

- [ ] Before and after use the same scene, camera, resolution and build type.
- [ ] Batches, SetPass, draw calls and CPU frame time are all reported, including ones that did not
      change.
- [ ] The verdict comes from a development build on the lowest target device. Editor numbers are
      labelled "Editor".
- [ ] A screenshot before and after shows the same image (sorting order is the usual regression).
- [ ] A change with no measured gain is reverted, or kept with a stated other reason.

Do not set a universal draw call budget. Derive it from the project's frame time on its target
device.

## Sources

- Workflow outline: M. Dogherby, "Reduce draw calls in Unity 6 mobile", game-developers.org
  (2026-08-18). Rewritten; its MaterialPropertyBlock and static batching advice was replaced.
- Settings and compatibility: Unity 6000.3 Manual, optimizing draw calls and SRP Batcher pages
  (read 2026-12-22).
- Measurements and Keep All / Deferred+ notes: `unity-2d` and `unity-performance` in this plugin.
- Mesh combining, Canvas and sorting notes: general Unity practice, not re-verified here.
