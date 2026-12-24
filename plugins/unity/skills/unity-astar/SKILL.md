---
name: unity-astar
description: "Use for any work with the A* Pathfinding Project (com.arongranberg.astar, `using Pathfinding`, 5.x): AstarPath, Seeker, AILerp, AIPath, FollowerEntity, ABPath, grid / isometric 2D graphs, tags, GraphUpdateScene, baking and loading graph caches, path modifiers, wrapping A* behind interfaces. Also when an agent does not move, takes a wrong route, cuts through a blocker, never reports arrival, or a path is null. Triggers: 'A*', 'astar', 'pathfinding', 'tìm đường', 'xe / nhân vật không đi', 'đi xuyên vật cản', 'bake graph', 'quét graph', 'tag chặn đường'. Unity NavMesh is unity-gameplay."
license: MIT
---

# A* Pathfinding Project

For Aron Granberg's package, not Unity NavMesh. API facts here were checked against **5.4.7**.

## Understand

1. **Read the installed source before trusting memory.** Much online advice is 4.x. Find the
   version in `Packages/com.arongranberg.astar/package.json` (or `Library/PackageCache/`), and grep
   the package for any API you are about to call.
2. **Follow the project's boundary.** Search for an existing wrapper (`INavAgent`, `NavFactory`, a
   `Navigation/` folder) before adding `using Pathfinding` to gameplay code. See
   [references/wrapper-pattern.md](references/wrapper-pattern.md).
3. **Inspect the real setup.** The movement script on the prefab, its `autoRepath.mode`, the Seeker
   modifiers, the graph type and `neighbours`, and who loads or scans the graph decide the behaviour.

### The mistakes that cost the most

| Symptom | Cause | Fix |
|---|---|---|
| "Nearest walkable" point is inside a wall | `GetNearest(position)` means `NearestNodeConstraint.None`, unwalkable nodes included | Pass `NearestNodeConstraint.Walkable` |
| Synchronous path is jagged, ignores modifiers | `AstarPath.StartPath` does not run Seeker modifiers | `seeker.PostProcess(path)` after it completes, or `seeker.StartPath` |
| Agent overwrites the path you gave it | `autoRepath` is on | `autoRepath.mode = Never` before `SetPath` |
| Pooled agent paths from its old position | `transform.position` was set directly | `ai.Teleport(position)` |
| Stale path or a wasted request after respawn | `Teleport` calls `SearchPath` toward the **old** `destination` | Set `destination = position` before `Teleport`, or clear the path after |
| Arrival never fires | `reachedDestination` needs the path to end within 0.05 (AILerp) of `destination`; an unwalkable target never does | Check `pathPending`, then `reachedEndOfPath`, and decide what to do |
| Second request on a Seeker kills the first | One request per Seeker | Cancel on purpose, or use `AstarPath.StartPath` |
| Tag or obstacle change has no effect yet | Graph updates are queued | `AstarPath.active.FlushGraphUpdates()` when the next line depends on it |
| Tags disappear after loading a cached graph | Loading replaced the nodes; `GraphUpdateScene` reapplies on PostScan only | Trigger PostScan after loading, see [graphs](references/graphs-and-updates.md) |
| 2D collider update changes nothing | 2D bounds have no depth | `bounds.Expand(Vector3.forward * 1000)` |
| `AstarPath.active` is null in the editor or Prefab Mode | Nothing has enabled it | Find the `AstarPath` in the hierarchy; pass an explicit `maxDistance` to queries |

## Do

| Task | Read |
|---|---|
| Move agents, request paths, follow a fixed route, arrival, pooling | [references/movement-and-paths.md](references/movement-and-paths.md) |
| Grid / isometric 2D, scan, bake and load, tags, runtime blockers | [references/graphs-and-updates.md](references/graphs-and-updates.md) |
| Keep A* behind interfaces (new project or new game mode) | [references/wrapper-pattern.md](references/wrapper-pattern.md) |
| Look up something not covered here | [references/sources.md](references/sources.md) |

Before writing C#, load the project's code style skill if it has one.

## Verify

- It compiles with no new `Obsolete` warnings from `Pathfinding` (5.4 keeps old APIs as obsolete).
- Test the graph itself, not only the movement: for each start and goal pair, calculate an `ABPath`
  with the agent's tags and check `!path.error` and that `vectorPath` ends at the goal. An error-free
  path can still stop at the closest reachable node.
- After changing walls, tilemaps or colliders in a project that ships cached graphs, **bake again**.
  The old `.bytes` file is what runs.
- State whether it was checked in Play mode or only in the editor.
