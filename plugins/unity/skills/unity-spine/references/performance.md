# Performance with many skeletons

Measure first. Cost is animation apply + world transform + mesh build per skeleton per frame, plus
draw calls. Work from cheapest to most complex.

## 1. Settings

- `updateWhenInvisible` (on the renderer): `Nothing` for pure visuals; `OnlyEventTimelines` if
  off-screen events still matter; `OnlyAnimationStatus` only advances time (no custom events, no
  `Complete`). The default is `FullUpdate`.
- Disable GameObjects that are not shown. Pool instead of destroy, with a clean restart
  (see animation.md).
- Few vertices, few deform keys, simple clipping polygons, no unused constraints.
- Spine 4.3 threading: "Use Threading" on renderer and animation components or globally in
  Preferences. Profile it; keep your callbacks free of assumptions about ordering between skeletons.

## 2. Update-rate LOD

Drive many skeletons from one manager and update far or small ones at 15–30 fps.

```csharp
skeletonAnimation.UpdateTiming = UpdateTiming.ManualUpdate;

// each tick
accumulated += deltaTime;
timeLeft -= deltaTime;
if (timeLeft > 0f)
{
    skeletonAnimation.UpdateMode = UpdateMode.Nothing;   // otherwise LateUpdate still rebuilds
    return;
}

skeletonAnimation.UpdateMode = meshRenderer.isVisible       // world renderer
    ? UpdateMode.FullUpdate
    : skeletonAnimation.Renderer.UpdateWhenInvisible;
skeletonAnimation.Update(accumulated);                   // total speed stays correct
accumulated = 0f;
timeLeft = interval;
```

- `ManualUpdate` alone saves nothing: `SkeletonRenderer.LateUpdate` calls `UpdateOncePerFrame(0)`,
  which applies the pose and rebuilds the mesh.
- `OnBecameVisible` / `OnBecameInvisible` also write `UpdateMode`. Restore according to current
  visibility, not a stored value.
- Spread the first update with a random phase so a wave spawned together does not spike one frame.
- Update at once after re-enable, and after a flip + clip change.

## 3. Shared mesh for identical loops

When dozens of units play the same loop with the same skeleton and skin (traffic, crowds):

- Keep one hidden source skeleton per (SkeletonDataAsset, Skin, Animation) with
  `MeshRenderer.forceRenderingOff = true`, stepped by a shared clock.
- World `SkeletonRenderer` only. Followers set `MeshFilter.sharedMesh` and
  `MeshRenderer.SetSharedMaterials` from the source.
- A follower does not stay suspended by itself: `OnBecameVisible` forces `FullUpdate` and rebuilds
  its own mesh. Set `UpdateMode.Nothing` every tick, and reassign the shared mesh in the follower's
  `OnMeshAndMaterialsUpdated`.
- The hidden source is never "visible", so give it `updateWhenInvisible = FullUpdate`, or step it
  and call its renderer's `LateUpdate` yourself.
- The runtime double-buffers meshes, so reassign after each source rebuild (track a version number).
- Copy the follower's `MeshSettings` to the source.
- A unit that crossfades or needs its own events or bones must leave the pool and run itself, with
  its `TrackTime` synced to the clock so returning does not pop.

This is custom code with real upkeep. Use it only when profiling shows Spine dominating.
