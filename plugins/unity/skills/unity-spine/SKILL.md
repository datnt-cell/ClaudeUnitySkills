---
name: unity-spine
description: "Use for any work with Spine (Esoteric Software, spine-unity / spine-csharp, `using Spine.Unity`): SkeletonAnimation, SkeletonGraphic, SkeletonMecanim, AnimationState tracks, mixing and events, skins and attachments, bones and BoneFollower, SkeletonDataAsset / atlas import, PMA, Spine shaders, Spine performance, upgrading to 4.3. Also when a skeleton is invisible, black, dark-edged, frozen, shows the previous pose after pooling, keeps old skin parts, an animation restarts or gets cut, or events do not fire. Triggers: 'Spine', 'skeleton', 'skel', 'anim spine không chạy', 'đổi skin', 'ghép skin', 'spine trên UI', 'spine bị viền đen', 'tối ưu spine'. Unity Animator and Timeline are unity-animation."
license: MIT
---

# Spine (spine-unity)

API names and behaviour here were checked against the **spine-unity 4.3.107 / spine-csharp 4.3**
source. Workflow and editor settings come from the official docs. Online code is mostly 4.2 or
older and often no longer compiles.

## Understand

1. **Find the installed version first**: `package.json` of spine-unity *and* spine-csharp (under
   `Assets/Spine/Runtime` or `Library/PackageCache/`). Exports must match the runtime's
   `major.minor`. On 4.2 or older, the names below differ: read
   [references/upgrading-4.3.md](references/upgrading-4.3.md). For a bug that looks like the
   runtime's fault, compare the patch version with [references/known-issues.md](references/known-issues.md).
2. **Inspect the prefab.** In 4.3 animation and rendering are two components on one GameObject:

   | Use | Animation | Renderer |
   |---|---|---|
   | World | `SkeletonAnimation` | `SkeletonRenderer` (MeshRenderer) |
   | uGUI | `SkeletonAnimation` | `SkeletonGraphic` (CanvasRenderer) |
   | Mecanim | `SkeletonMecanim` | either renderer |

   `SkeletonGraphic` has no `AnimationState`. Get it from the sibling:
   `graphic.GetComponent<IAnimationStateComponent>().AnimationState`.
3. **Read the real names** of animations, skins, bones and events from the exported `.json` /
   `.atlas.txt` or the SkeletonDataAsset inspector. Do not guess them.
4. **Follow the project's wrappers.** Search for an existing updater, skin or view class before
   adding a second way to drive Spine.

### The mistakes that cost the most

| Symptom | Cause | Fix |
|---|---|---|
| Animation stuck on first frame | `SetAnimation` called every frame | Call only when the wanted animation changes |
| `ArgumentException` mid-game | `SetAnimation(string)`, `SetSkin(string)`, `SetAttachment` throw on unknown names | Look up first: `Data.FindAnimation` / `FindSkin`; log and skip |
| Old skin parts stay visible | Skin changed without resetting slots | `SetSkin` → `SetupPoseSlots()` → `AnimationState.Apply(skeleton)` |
| Changed a combined skin, nothing happens | `SetSkin` returns early for the same object | Build a new `Skin` and set that |
| Pooled object shows the last death pose, or blends from it | Disabling keeps tracks and pose (`clearStateOnDisable` is off by default) | `ClearTracks()` → `Skeleton.SetupPose()` → `SetAnimation` → `Update(0)` |
| Short attack clip barely visible | Default mix is as long as the clip | Lower that entry's `MixDuration` |
| Queued clip starts at the wrong moment | `delay <= 0` subtracts the mix, computed when queued | `SetMixDuration(mix, delay)`, or a positive delay |
| Lower update FPS saves no CPU | The renderer's `LateUpdate` still applies and rebuilds | Also set `UpdateMode.Nothing` on skipped frames |
| Black or missing skeleton on UI | World material on `SkeletonGraphic` | Use a `SkeletonGraphic*` material / shader |
| Dark borders, white seams, washed colours | PMA settings disagree | [references/assets-and-rendering.md](references/assets-and-rendering.md) |
| Menu or loading animation frozen | `Time.timeScale = 0` | `skeletonAnimation.unscaledTime = true` |
| Edits to bones are overwritten | Written before animation applied | Write `bone.Pose` in the `UpdateLocal` callback |

## Do

| Task | Read |
|---|---|
| Play, queue, mix, layer tracks, events, restart cleanly | [references/animation.md](references/animation.md) |
| Skins, mix-and-match, attachments, bones, aiming, followers, tint and flash | [references/skins-and-bones.md](references/skins-and-bones.md) |
| Export, import, PMA, materials, SkeletonGraphic, sorting, draw calls | [references/assets-and-rendering.md](references/assets-and-rendering.md) |
| Many skeletons: update LOD, shared mesh, pooling, threading | [references/performance.md](references/performance.md) |
| Odd behaviour, crash, or deciding whether to update Spine | [references/known-issues.md](references/known-issues.md) |
| Upgrade from 4.2 or translate old code | [references/upgrading-4.3.md](references/upgrading-4.3.md) |
| Anything not covered | [references/sources.md](references/sources.md) |

Before writing C#, load the project's code style skill if it has one.

Do not edit the runtime under `Assets/Spine`: upgrades delete and replace it.

## Verify

- It compiles with no new `Obsolete` warnings from Spine.
- Every animation, skin, bone and event name used exists in **every** skeleton that can reach the
  code (skins and clips differ between variants of one prefab).
- Check in Play mode: first frame after spawn, the second spawn from a pool, a skin change while
  animating, and flipped facing. State plainly if it was only checked by reading.
- For performance claims, measure in the Profiler before and after on the same scene.
