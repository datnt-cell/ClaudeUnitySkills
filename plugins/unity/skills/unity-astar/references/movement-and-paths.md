# Movement and path requests (5.4.7)

## Movement scripts

| Script | Use for | Limits |
|---|---|---|
| `AILerp` | Tile or lane movement that must stay exactly on the path; many cheap agents | No physics, no local avoidance, constant speed, stops abruptly |
| `AIPath` | Free movement on any graph, with smoothing and modifiers | Needs a Seeker; may cut corners off a 1-node lane |
| `FollowerEntity` | Recommended by the docs for grid and navmesh games | Needs Unity Entities; no point graphs; ignores path modifiers |
| `RichAI` | Kept for compatibility | Navmesh / recast, XZ only, not for 2D |

All implement `IAstarAI`, so gameplay can hold that interface (or your own on top of it).

2D: `orientation = OrientationMode.YAxisForward` makes +Y forward. Set `enableRotation = false` when
sprites pick a direction themselves, and derive facing from `desiredVelocity`. Do not use
`desiredVelocity` to mean "stopped": use `isStopped || reachedDestination`.

## Arrival

```csharp
if (ai.pathPending) return false;        // the old path still answers until the new one lands
if (ai.reachedDestination) return true;
if (ai.reachedEndOfPath) { /* goal unreachable or off-node: retry, snap, or finish straight */ }
```

`destination = target` does not repath at once; call `SearchPath()` for an immediate request.
Speed eases are your job with AILerp: tween `maxSpeed`.

## Stopping and pooling

`isStopped` keeps the path. To stop a despawned agent completely:

```csharp
ai.isStopped = true;
ai.destination = transform.position;
ai.SetPath(null);                 // also cancels the Seeker request
ai.simulateMovement = false;      // stop writing the transform; set true again on spawn
```

On reuse, reset everything that lives on the component: destination, path, `traversableTags`,
`maxSpeed`, `isStopped`, `simulateMovement`.

## Requesting paths

```csharp
// Async, post-processed by modifiers. Cache the delegate to avoid an allocation per request.
pending = seeker.StartPath(from, to, onPathComplete);

void OnPathComplete(Path path)
{
    if (path != pending) return;          // a cancelled or replaced request can still call back
    pending = null;
    if (path.error) return;
    // copy path.vectorPath if you keep it past this call
}
```

```csharp
// Synchronous one-shot. Stalls the main thread: use for building a route once, not per frame.
var path = ABPath.Construct(from, to);
path.traversalConstraint.tags = seeker.traversableTags;       // 5.4; was path.enabledTags
path.traversalConstraint.graphMask = seeker.graphMask;
AstarPath.StartPath(path);
AstarPath.BlockUntilCalculated(path);
seeker.PostProcess(path);                                     // only if you want the modifiers
```

`AstarPath.StartPath` copies nothing from the Seeker (tags, graph mask, costs, traversal provider)
and runs no modifiers. Never call `BlockUntilCalculated` in `Awake` or inside a path callback.

Paths are pooled by reference count. To keep a `Path` object, `path.Claim(this)` and later
`path.Release(this)`; on release its `vectorPath` list goes back to the pool.

## Following a fixed route

Queues and shared lanes should not let each agent search on its own:

```csharp
ai.SetPath(ABPath.FakePath(points), updateDestinationFromPath: true);
```

`FakePath` copies `points`, is already calculated, and skips modifiers. It needs at least two points.
With `autoRepath` on, the next repath replaces it. To stop `n` units short of the end, trim the
polyline by walking backwards along its segments, not along a straight line.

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

`StartEndModifier` exactness: `SnapToNode` ends on the node centre, `Original` on the requested
point. Gameplay points placed off node centres add a short last segment and can make an agent turn
twice: snap authored points to node centres.
