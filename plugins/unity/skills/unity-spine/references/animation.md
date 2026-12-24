# Animation

```csharp
var state = skeletonAnimation.AnimationState;   // the getter initializes if needed
var skeleton = skeletonAnimation.Skeleton;

if (skeleton.Data.FindAnimation(attack) == null) return;

var entry = state.SetAnimation(0, attack, false);   // replaces track 0 and its queue
state.AddAnimation(0, idle, true, entry.Animation.Duration);   // queued after it
```

`[SpineAnimation] [SerializeField] private string attack;` gives an Inspector dropdown.

## Tracks and mixing

- A higher track overrides lower tracks only for the properties its animation keys. Use one track
  per independent part (body, wheels, shake).
- Mix times come from the SkeletonDataAsset (default + pairs); `entry.MixDuration` overrides one
  entry. Set it right after `SetAnimation`.
- `AddAnimation(track, name, loop, delay)`: `delay > 0` starts that many seconds after the previous
  entry started; `delay <= 0` means "previous duration minus mix (+ delay)", computed at queue time.
  If you change the mix afterwards use `entry.SetMixDuration(mix, delay)`.
- A non-looping entry with nothing queued holds its last frame.
- `SetEmptyAnimation(track, mix)` / `AddEmptyAnimation(track, mix, delay)` fade a track out to
  what lower tracks key, else the setup pose; `SetEmptyAnimations(mix)` does all tracks. `ClearTrack(s)` stops without restoring
  the pose.
- `entry.Alpha` blends a layer; `entry.Additive` adds instead of replacing (set before the first
  apply).

## Speed and time

- Effective speed = `skeletonAnimation.timeScale * state.TimeScale * entry.TimeScale`.
- Fit a clip to a gameplay duration: `entry.TimeScale = entry.Animation.Duration / seconds`.
- Freeze at time `t`: `entry.TrackTime = t; entry.TimeScale = 0;`. Jump to the end of a
  **non-looping** entry: `entry.MixDuration = 0; entry.TrackTime = entry.AnimationEnd;` (a looping
  entry wraps back to frame 0).
- Desync a crowd: `entry.TrackTime = Random.Range(0f, entry.Animation.Duration);` and set
  `entry.AnimationLast` to the same value, or every earlier event fires on the first apply.
- Current entry: `state.GetTrack(0)`; `entry.MixingFrom != null` while crossfading; `IsComplete`.

## Clean restart (pooled objects, popups reopening)

```csharp
state.ClearTracks();          // no mix from the old clip
skeleton.SetupPose();         // bones, slots, draw order back to setup
state.SetAnimation(0, idle, true);
skeletonAnimation.Update(0f); // apply frame 0 before the first draw
```

`Update(0f)` does nothing to the pose while `UpdateMode` is `Nothing`. With physics constraints,
position the object first, call `ResetLastPositionAndRotation()` on the renderer component
(`SkeletonRenderer` / `SkeletonGraphic`; the `Renderer` interface does not expose it), and after
`Update(0f)` call `skeleton.UpdateWorldTransform(Spine.Physics.Reset)`, or the teleport is
simulated as movement.

## Events

`Start`, `Interrupt`, `End`, `Dispose`, `Complete`, `Event` exist on `AnimationState` (all entries)
and on each `TrackEntry`.

```csharp
private void OnEnable()
{
    subscribed = skeletonAnimation.AnimationState;
    subscribed.Event += OnSpineEvent;
}

private void OnDisable()
{
    if (subscribed != null)
        subscribed.Event -= OnSpineEvent;
}

private void OnSpineEvent(TrackEntry entry, Spine.Event e)
{
    if (e.Data.Name == hitEvent) Hit();
}
```

- Keep the state you subscribed to. `Initialize(true)` creates a new `AnimationState`: player builds
  lose state-level subscriptions, the Editor copies them over. When re-subscribing, `-=` on both the
  old and new state before `+=`, or events fire twice in the Editor.
- `Complete` fires every loop. An interrupted entry gets `Interrupt` and later `End`, and **can still
  fire `Complete`** if it reaches its end while mixing out. Do not let both paths run the same logic
  (check `state.GetTrack(i) == entry`). With mixing, the new `Start` can fire before the old `End`.
- `SetAnimation` has already fired `Start` when it returns: subscribe to `state.Start`, not the
  returned entry's `Start`.
- Do not keep a `TrackEntry` after `Dispose`: entries are pooled and reused.
- Events fire during the animation update. A hidden or `UpdateMode.Nothing` skeleton, or a skipped
  update, delays or suppresses them, so do not let core game rules depend on them alone.
- Coroutines: `WaitForSpineAnimationComplete`, `WaitForSpineAnimationEnd`, `WaitForSpineEvent`.

## Update control

- `UpdateTiming`: `InUpdate`, `InFixedUpdate`, `InLateUpdate`, `ManualUpdate`.
- Manual: `skeletonAnimation.Update(deltaTime)`.
- Flipping and switching clips in the same frame can show one stale mirrored frame. Apply the new
  clip at once: `entry.MixDuration = 0; skeletonAnimation.Update(0f);`, plus
  `skeletonAnimation.Renderer.UpdateMesh()` if the renderer's `LateUpdate` has already run.
  `UpdateMesh` alone builds the current pose and does not apply the clip.
- Clamp long frames: `skeletonAnimation.DeltaTimeOverride` with
  `(SkeletonAnimationBase a, ref float dt) => dt = Mathf.Min(dt, 1f / 30f)`.
- Callback order: `BeforeApply` → apply → `UpdateLocal` → world transform → `UpdateWorld` →
  `UpdateComplete`.

`SkeletonMecanim` takes transition times from the Animator, not from AnimationState mix data; events
call a method with the event's name on the same GameObject.
