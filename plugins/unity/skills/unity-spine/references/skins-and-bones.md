# Skins, attachments, bones, colour

## One skin

```csharp
var skin = skeleton.Data.FindSkin(skinName);
if (skin == null) return;

skeleton.SetSkin(skin);
skeleton.SetupPoseSlots();
skeletonAnimation.AnimationState.Apply(skeleton);   // re-apply attachment keys
```

`SetSkin` only swaps attachments that were already shown by the previous skin, hence the slot
reset. `AnimationState.Apply` outside the normal update re-issues that frame's events and
`Complete`: change skins before the animation update, or make the handlers safe to repeat. Index 0 of `Data.Skins` is usually `default`; skip it when picking a random look.

## Mix and match

```csharp
var mix = new Skin("mix");
mix.AddSkin(data.FindSkin("body/a"));
mix.AddSkin(data.FindSkin("hat/b"));   // later entries win on the same slot
skeleton.SetSkin(mix);
skeleton.SetupPoseSlots();
```

To add an item on top of the current look, start the new skin with
`skeleton.Skin ?? data.DefaultSkin`, then `AddSkin(item)`. Always a new `Skin` object.
`AddSkin(null)` throws: check `DefaultSkin` and every `FindSkin` result.

Folder-style names (`gun/…`, `hat/…`) are a good way to pick one item per group. Unknown names from
save data or a server should be skipped, not passed to `SetSkin(string)`.

## Attachments

- `skeleton.SetAttachment(slotName, attachmentName)` (returns `void`, throws on unknown
  names; `null` clears the slot). An animation that keys the slot overwrites it on the next apply.
- `[SpineSlot]`, `[SpineAttachment]`, `[SpineSkin]`, `[SpineBone]`, `[SpineEvent]` give dropdowns.
  Use `dataField = nameof(skeletonAnimation)` when the skeleton is on another object.

## Bones

`FindBone` / `FindSlot` return null when missing and search linearly: cache them, and drop the cache
when the skeleton is re-initialized (`OnRebuild`).

- `bone.Pose` = local values you may write. `bone.AppliedPose` = what is shown after constraints
  (`WorldX`, `WorldY`). `bone.Data.GetSetupPose()` = setup values.
- World position: `bone.GetWorldPosition(skeletonTransform)` (`using Spine.Unity;`). On
  `SkeletonGraphic` also pass `graphic.MeshScale` and `graphic.MeshOffset`.
- To convert a world point into bone space: `transform.InverseTransformPoint`, then
  `bone.Parent.AppliedPose.WorldToLocal(...)`. On `SkeletonGraphic` first convert to skeleton space:
  `(local - graphic.MeshOffset) / graphic.MeshScale`.

### Procedural aim or look-at

Put an IK or transform constraint in the Spine project on a target bone, then drive the target:

```csharp
skeletonAnimation.UpdateLocal += OnUpdateLocal;   // after animation, before world transform

private void OnUpdateLocal(ISkeletonRenderer _)
{
    var pose = aimBone.Pose;
    pose.X = local.x;   // in the parent bone's space
    pose.Y = local.y;
}
```

Stop writing when a clip that keys the target (death) takes over. Read the resulting bone in
`LateUpdate` or `UpdateComplete`, never before the skeleton has updated.

### Followers

- `BoneFollower` (world) / `BoneFollowerGraphic` (UI) keep a Transform on a bone; they honour
  skeleton flip. `PointFollower` follows a point attachment, `BoundingBoxFollower` builds a 2D
  collider from a bounding box.
- A follower on an object enabled late has not run yet: position it once by hand if something spawns
  there in the same frame.

## Flip

`skeleton.ScaleX = -1` or a negative Transform scale both mirror. Pick one per project; code that
reads bone positions must go through the same transform.

## Tint, fade, hit flash

- Whole skeleton: `var c = skeleton.GetColor(); c.a = alpha; skeleton.SetColor(c);` (keeps
  batching; needs PMA vertex colours on, except under the CanvasGroup-compatible setup). One slot: `slot.SetColor(color)` after animation.
- Tint multiplies, so it cannot flash white. Use shader `Spine/Skeleton Fill` and a cached
  `MaterialPropertyBlock` for `_FillColor` / `_FillPhase`. Property blocks break batching and
  survive pooling: reset `_FillPhase` to 0 on reuse. Property blocks do not work on
  `SkeletonGraphic`; swap to a `SkeletonGraphicFill` material there.
- Fading a whole skeleton with alpha shows overlapping parts through each other. If that matters,
  use `SkeletonRenderTexture` + fadeout (from the Spine Examples sample; expensive).
