# Movement and path requests (5.4.7)

Contents: movement scripts · arrival · stopping and pooling · requesting paths · fixed routes ·
modifiers.

## Movement scripts

| Script | Use for | Limits |
|---|---|---|
| `AILerp` | Tile or lane movement; many cheap agents | No physics, no local avoidance, constant speed, stops abruptly |
| `AIPath` | Free movement on any graph, with smoothing and modifiers | Needs a Seeker; may cut corners off a 1-node lane |
| `FollowerEntity` | Recommended by the docs for grid and navmesh games | Needs Unity Entities; no point graphs; ignores path modifiers |
| `RichAI` | Kept for compatibility | Navmesh / recast graphs only |

All implement `IAstarAI`, but they differ. `autoRepath` is not on the interface; on `FollowerEntity`
it is a struct property, so copy it, edit the copy and assign it back. On an `AILerp` reference,
`maxSpeed` and `desiredVelocity` are explicit interface members: use `speed` and `velocity`, or hold
it as `IAstarAI`.

2D setup:

- `orientation = OrientationMode.YAxisForward`. With the default, `reachedDestination` ignores Y.
- `enableRotation = false` when sprites choose a direction; derive facing from `desiredVelocity`.
  Velocity is not a "stopped" signal.
- Lane movement with `AILerp`: `interpolatePathSwitches = false`. The default (true) blends from the
  old path to the new one and can cut a corner.

## Arrival

Setting `destination` does not search, and `reachedEndOfPath` stays true from the old path until a
search starts (with `autoRepath = Never`, none does). So set and search together:

```csharp
ai.destination = target;
ai.SearchPath();

// each frame
if (ai.pathPending) return false;        // the old path still answers until the new one lands
if (ai.reachedDestination) return true;
if (ai.reachedEndOfPath) { /* target unreachable or off-node: it will never "arrive". Decide. */ }
```

Handle the third case. An agent sent into a wall ends beside it with `reachedEndOfPath` true and
`reachedDestination` false, so a walk animation driven by the latter never stops.

- `AILerp` needs the path end within 0.05 of `destination` to count as arrived.
- `AIPath` clears its path on a path error, so there `reachedEndOfPath` stays false.
- With `StartEndModifier` `exactEndPoint = Original`, the path ends on the requested point even
  inside a wall: the agent walks in and reports arrival. The default is `ClosestOnNode`.

## Stopping and pooling

`isStopped` keeps the path. To stop a despawned agent completely, turn searching off **first** (`ai` is
an `AILerp` or `AIPath` in this and the fixed-route snippet, not `IAstarAI`):

```csharp
ai.autoRepath.mode = AutoRepathPolicy.Mode.Never;
ai.destination = Vector3.positiveInfinity;   // SearchPath and Teleport do nothing with this
ai.SetPath(null);                            // also cancels the Seeker request
ai.simulateMovement = false;
```

Without the first two lines an agent on the default `autoRepath` has a new path within seconds.

On reuse, reset everything that lives on the component: `autoRepath.mode`, `destination`,
`traversableTags`, speed, `isStopped`, `simulateMovement`. Set `destination` before re-enabling the
component, because enabling searches.

`Teleport(pos)` clears the path and immediately searches toward the **current** `destination`. Set
`destination` first: the next target, or `Vector3.positiveInfinity` for no search.

## Requesting paths

```csharp
// Async, post-processed by modifiers. Only on a Seeker that no movement script uses.
pending = seeker.StartPath(from, to, onPathComplete);   // cache the delegate to avoid allocations

void OnPathComplete(Path path)
{
    if (path != pending) return;
    pending = null;
    if (path.error) return;                             // cancelled requests arrive here
    // copy path.vectorPath if you keep it past this call
}
```

A Seeker tracks one request. Starting another drops the first: its callback is **never** called.
`CancelCurrentPathRequest` does call back, with `error` set. On an agent's own Seeker, a second
`StartPath` steals the movement script's request and leaves `pathPending` true. To path beside a
moving agent, use `AstarPath.StartPath` (your callback goes in `path.callback`) or a second Seeker.

```csharp
// Synchronous one-shot. Stalls the main thread: build a route once, not per frame.
var path = ABPath.Construct(from, to);
path.traversalConstraint.tags = seeker.traversableTags;       // 5.4; was path.enabledTags
path.traversalConstraint.graphMask = seeker.graphMask;
AstarPath.StartPath(path);
AstarPath.BlockUntilCalculated(path);
if (!path.error) seeker.PostProcess(path);                    // only if you want the modifiers
```

`AstarPath.StartPath` takes nothing from the Seeker (tags, graph mask, costs, traversal provider)
and runs no modifiers. Never call `BlockUntilCalculated` in `Awake` or inside a path callback.

`PostProcess` on an agent's Seeker also applies the agent's start-point adjustment: with
`exactStartPoint = Original` on an `AILerp`, the path starts at the agent, not at `from`.

Paths are pooled by reference count. To keep a `Path` object, `path.Claim(this)` and later
`path.Release(this)`; on release its `vectorPath` list goes back to the pool.

## Following a fixed route

Queues and shared lanes should not let each agent search on its own:

```csharp
ai.autoRepath.mode = AutoRepathPolicy.Mode.Never;     // otherwise the next repath replaces it
ai.SetPath(ABPath.FakePath(points), updateDestinationFromPath: true);
```

`FakePath` copies `points`, counts as calculated and skips modifiers. It has **no nodes**, which
only suits `AILerp`:

| Script | Node-less `FakePath` |
|---|---|
| `AILerp` | Works |
| `AIPath` | In XY 2D, an agent that never completed a real path does not move and reports arrival. Also see the respawn row in SKILL.md |
| `RichAI`, `FollowerEntity` | Need the node list: `FakePath(points, nodes)` |

Give at least two points. To stop `n` units short of the end, trim the polyline by walking backwards
along its segments, not along a straight line.

## Modifiers

A custom modifier extends `MonoModifier`, sets `Order` (StartEnd 0, Funnel 10, Raycast 40) and
rewrites `p.vectorPath`.

**4-connected grid, cars must stay on the axes:** raw paths between diagonal points are staircases,
and `FunnelModifier` / `RaycastModifier` cut diagonally across. Write a modifier that greedily joins
the farthest point reachable by one L-shaped detour:

- find the corner in graph space (`grid.transform.InverseTransform`), because an isometric row is not
  a world axis;
- check both legs with `grid.Linecast(a, b, out GraphHitInfo _, ref p.traversalConstraint)` so tags
  and blockers are respected;
- fall back to the next original point when neither corner is clear;
- claim and release the lists with `ListPool<Vector3>`.

`StartEndModifier` exactness: `SnapToNode` ends on the node centre, `ClosestOnNode` (default) on the
nearest point of the node, `Original` on the requested point. Gameplay points placed off node centres
add a short last segment and can make an agent turn twice: snap authored points to node centres.
