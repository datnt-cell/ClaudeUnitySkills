# Known runtime bugs (4.3 line)

From the spine-runtimes issues and pull requests, checked 2026-12-24 against the commit history of
branch `4.3`. Newest then: **spine-unity 4.3.128, spine-csharp 4.3.45**.

**Use:** read the installed versions (`package.json` of *both* `spine-unity` and `spine-csharp`).
A bug below applies when the installed version is lower than "Fixed in". Before blaming project
code for a matching symptom, check here; prefer updating both packages over patching the runtime.

## Still open at 4.3.128

| Symptom | Trigger | Workaround | Ref |
|---|---|---|---|
| Destroyed `SkeletonGraphic` stays in Unity's `GraphicRegistry` (leak) | `OnDestroy` does not call `base.OnDestroy()` | Pool UI skeletons instead of destroying and recreating them | PR #3130 |
| Setup or previous pose for one frame after instantiate / enable | Threaded mesh generation | Disable threading on that component | #3229 |

## All projects (no threading needed)

| Symptom | Trigger | Fixed in | Ref |
|---|---|---|---|
| Rotation of particular bones stays after mixing to an animation that does not key it | The new animation has event or physics-reset keys (timeline ID collides with some bone indices) | csharp 4.3.40 | #3177 |
| Values stick after a mix; wrong pose with mix duration 0 | `MixDuration = 0`, or lowering it during a mix; delay and track-end edge cases | csharp 4.3.41 | #3184 |
| Clipping mask hides everything | Clipping polygon with a 180° flip | csharp 4.3.43 | #3206 |
| `IndexOutOfRangeException` in clipping | Inverse clipping | csharp 4.3.44 | #3209 |
| Old mix durations after editing them | Editing Default Mix or custom mixes (cached `AnimationStateData`) | unity 4.3.119 | #3191 |
| New `SkeletonGraphic` references a random project material | Another material whose name contains `SkeletonGraphic…` sorts first | unity 4.3.125 | #3211 |
| `SkeletonGraphic` wrong size in builds only | Canvas Reference Pixels Per Unit other than 100 | unity 4.3.126 | #3220 |
| Clipping ignored | Clipping slot alpha 0 | unity 4.3.127 | #3222 |
| Skeleton Data Asset becomes null after reopening | Split-component auto-upgrade on newly created objects | unity 4.3.112 | #3180 |
| `SkeletonGraphic` MeshSettings lost after upgrade from 4.2 | Split-component migration; recheck prefabs already migrated | unity 4.3.109 | #3174 |
| `SkeletonRenderTexture` fadeout invisible | Camera with offset viewport | unity 4.3.114 | #3183 |
| Exception on Reload | `SkeletonMecanim` | unity 4.3.120 | #3201 |
| Compile error about `entityId` | Unity 6000.6 | unity 4.3.120 | #3202 |

## Only with threading enabled

Check first: component fields `threadedMeshGeneration` / `threadedAnimation` (0 Disable, 1 Enable,
2 UseGlobalSetting) and the `RuntimeSettings` asset (both globals default to off).

| Symptom | Fixed in | Ref |
|---|---|---|
| Same task run twice on arm64: torn meshes, `IndexOutOfRangeException` in `FillVertexData`, LateUpdate timeouts | unity 4.3.111 | #3178 |
| `AssertIsWorkerThread failed` after an exception on a worker | unity 4.3.112 | #3185 |
| `IndexOutOfRangeException` on single-core devices | unity 4.3.112 | #3181 |
| WebGL fails every frame | unity 4.3.113 | #3182 |
| Component set to Disable still threads when the global setting is on | unity 4.3.121 | #3203 |
| Exception when a material is destroyed | unity 4.3.122 | #3204 |
| `SkeletonUtility` touches Transforms from a worker (SkeletonGraphic) | unity 4.3.126 | #3215 |
| Disabling a skeleton from a callback loses events or calls listeners on a worker | unity 4.3.126 | #3221 |
| Manual `Update(dt)` ignores `dt` and delays events | unity 4.3.128 | #3225 |

The manual update-rate LOD in performance.md calls `Update(dt)`: below 4.3.128 keep threaded
animation off on those skeletons (below 4.3.121 also turn the global setting off).

## Behaviour by design (not fixed by updating)

- Orthographic camera: many instances of a multi-material skeleton can draw parts in the wrong
  order. Add a `SortingGroup`, or rotate the camera Y by 0.001 (#1460).
- `SkeletonGraphic` whose asset needs several pages or blend modes, without "Multiple
  CanvasRenderers": parts are missing or mistextured and a build logs nothing (#3192). Check this
  when swapping `skeletonDataAsset` at runtime.
- `updateWhenInvisible` other than `FullUpdate` changes when events arrive (#1954).

## Refresh this list

```bash
gh search issues --repo EsotericSoftware/spine-runtimes "unity" --include-prs --sort updated --limit 50
gh api "repos/EsotericSoftware/spine-runtimes/commits?sha=4.3&path=spine-unity/Assets/Spine&per_page=40"
gh api "repos/EsotericSoftware/spine-runtimes/commits?sha=4.3&path=spine-csharp/src&per_page=40"
```

A closed issue is not proof the installed copy has the fix: compare versions.
