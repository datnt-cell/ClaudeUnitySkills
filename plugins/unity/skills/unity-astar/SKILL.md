---
name: unity-astar
description: "Use for any work with the A* Pathfinding Project (com.arongranberg.astar, `using Pathfinding`, 5.x): AstarPath, Seeker, AILerp, AIPath, FollowerEntity, ABPath, grid / isometric 2D graphs, tags, GraphUpdateScene, baking and loading graph caches, path modifiers, wrapping A* behind interfaces. Also when an agent does not move, takes a wrong route, cuts through a blocker, never reports arrival, or a path is null. Triggers: 'A*', 'astar', 'pathfinding', 'tìm đường', 'xe / nhân vật không đi', 'đi xuyên vật cản', 'bake graph', 'quét graph', 'tag chặn đường'. Unity NavMesh is unity-gameplay."
license: MIT
---

# A* Pathfinding Project

For Aron Granberg's package, not Unity NavMesh. Facts here were checked against the **5.4.7** source;
the behaviour that is easy to get wrong was also run in Play mode (AILerp and AIPath on a 2D grid).

## Understand

1. **Read the installed source before trusting memory.** Much online advice is 4.x. Find the
   version in `Packages/com.arongranberg.astar/package.json` (or `Library/PackageCache/`), and grep
   the package for any API you are about to call. XML comments can be stale: follow the code.
2. **Follow the project's boundary.** Search for an existing wrapper (`INavAgent`, `NavFactory`, a
   `Navigation/` folder) before adding `using Pathfinding` to gameplay code. See
   [references/wrapper-pattern.md](references/wrapper-pattern.md).
3. **Inspect the real setup.** The movement script on the prefab, its `autoRepath.mode` and
   `orientation`, the Seeker modifiers, the graph, and who loads or scans it decide the behaviour.
4. **Asmdefs** that add A* components need `AstarPathfindingProject`, `PackageTools` and `Drawing`
   in their references.

### The mistakes that cost the most

| Symptom | Cause | Fix |
|---|---|---|
| "Nearest walkable" point is inside a wall | `GetNearest(position)` means `NearestNodeConstraint.None` | Pass `NearestNodeConstraint.Walkable`; set its `tags` too if the agent is tag-limited |
| Synchronous path is jagged, ignores modifiers | `AstarPath.StartPath` does not run Seeker modifiers | `seeker.PostProcess(path)` after it completes, or `seeker.StartPath` |
| Agent overwrites the path you gave it | `autoRepath` is on | `autoRepath.mode = Never` before `SetPath` |
| AIPath erases a fixed route right after respawn | `Teleport` started a search; `SetPath` cancels it, and the cancelled result clears the route | `destination = Vector3.positiveInfinity` before `Teleport`, so it does not search |
| "Stopped" agent gets a path again seconds later | `autoRepath` keeps searching, even with `simulateMovement = false` | Full stop recipe in [movement](references/movement-and-paths.md) |
| `pathPending` stays true forever | Your own `seeker.StartPath` replaced the agent's request | Never call it on a Seeker a movement script uses |
| Callback of an earlier request never fires | A replaced Seeker request is dropped silently | Do not wait on it; one request per Seeker |
| Walks or "arrives" using the old target | `reachedEndOfPath` stays true until a new search starts | `SearchPath()` right after setting `destination` |
| Arrives while still far away in a 2D game | `orientation` is the default, so `reachedDestination` ignores Y | `OrientationMode.YAxisForward` |
| Pooled agent jumps back to its old route | `transform.position` was set directly | `ai.Teleport(position)` |
| Tag or obstacle change has no effect yet | Graph updates are queued | `AstarPath.active.FlushGraphUpdates()` when the next line depends on it |
| Tags disappear after loading a cached graph | Loading replaced the nodes | Trigger PostScan after loading, see [graphs](references/graphs-and-updates.md) |
| Tag / walkability update from a 2D collider changes nothing | Flat bounds miss nodes, unreliably | `bounds.Expand(Vector3.forward * 1000)` |
| Second map has no working graph | A second `AstarPath` disables itself in Play mode | Disable or destroy the old one first |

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
  with the agent's tags. `!path.error` is not enough: a goal in a wall or behind a blocked tag
  returns no error and ends at the closest reachable node. Check that the last node of `path.path`
  is the goal's node (raw `vectorPath` points are node centres, not your requested points).
- A runtime blocker does not reroute an agent that is on `Never` or on a fixed route; repath it.
- After changing walls, tilemaps or colliders in a project that ships cached graphs, **bake again**.
  The old `.bytes` file is what runs.
- State whether it was checked in Play mode or only in the editor. In edit mode `seeker.PostProcess`
  skips the Seeker's `StartEndModifier`, so editor tools can show different end points than the game.
