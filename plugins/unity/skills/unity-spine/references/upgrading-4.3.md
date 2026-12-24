# 4.2 → 4.3

Skeleton files must be re-exported with Spine 4.3; 4.3 does not read older exports. Commit first.
Official two-step path and component guide: `Assets/Spine/Documentation/4.3-split-component-upgrade-guide.md`.

| 4.2 and older | 4.3 |
|---|---|
| `SetToSetupPose()` | `SetupPose()` |
| `SetBonesToSetupPose()` / `SetSlotsToSetupPose()` | `SetupPoseBones()` / `SetupPoseSlots()` |
| `skeleton.R/G/B/A` | `skeleton.GetColor()` / `SetColor(...)` |
| `bone.X = …`, `bone.WorldX` | `bone.Pose.X = …`, `bone.AppliedPose.WorldX` |
| `bone.Data.X` | `bone.Data.GetSetupPose().X` |
| `animationState.GetCurrent(i)` | `GetTrack(i)` |
| `UpdateWorldTransform()` (4.1), `(Skeleton.Physics.Update)` (4.2) | `UpdateWorldTransform(Spine.Physics.Update)` |
| `entry.MixBlend` | `entry.Additive` |
| `skeletonAnimation.state`, `.valid` | `.AnimationState`, `.IsValid` |
| `skeletonGraphic.AnimationState` | sibling `SkeletonAnimation.AnimationState` |
| `skeletonAnimation.zSpacing` etc. | `skeletonAnimation.Renderer.MeshSettings.zSpacing` |
| `LateUpdateMesh()` | `UpdateMesh()` |
| `skeletonAnimation.Update()` | `UpdateOncePerFrame(dt)` or `Update(dt)` |

Component split pitfalls:

- `SkeletonAnimation` no longer derives from `SkeletonRenderer`. A serialized field typed
  `SkeletonRenderer` that pointed at the animation component comes back null.
- Auto-upgrade converts each scene or prefab as it opens. Run "Upgrade All" (Preferences > Spine),
  save everything, and review the diff before building.
- Code that enables or disables "the Spine component" must now consider both.
