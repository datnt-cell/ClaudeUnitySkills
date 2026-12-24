# Keeping A* behind interfaces

Gameplay sees interfaces; only one `Navigation/` folder has `using Pathfinding`. Editor bake and
debug tools are the exception, since they are A* tools. Swapping the pathfinder then means rewriting
the `Astar*` classes only.

```
Navigation/
├── INavAgent.cs      move one character
├── INavGraph.cs      query the active graph
├── NavFactory.cs     public static entry: Graph, CreateAgent(GameObject)
├── AstarNavAgent.cs  internal sealed, over IAstarAI + optional Seeker
└── AstarNavGraph.cs  internal sealed, over AstarPath.active
```

```csharp
public interface INavAgent
{
    float MaxSpeed { get; set; }
    bool IsStopped { get; set; }
    bool ReachedDestination { get; }
    Vector3 Destination { get; set; }
    Vector3 DesiredVelocity { get; }
    int TraversableTags { get; set; }

    void Teleport(Vector3 position);
    void SearchPath();
    void FollowPath(List<Vector3> points, bool updateDestination = true);   // ABPath.FakePath
    void ClearPath();
    void SetAutoRepath(bool enabled);   // off before FollowPath and before a full stop
    void AllowTags(int tagMask);
    bool TryFindPath(Vector3 from, Vector3 to, out List<Vector3> points);
}

public static class NavFactory
{
    public static INavGraph Graph { get; } = new AstarNavGraph();

    public static INavAgent CreateAgent(GameObject owner)
    {
        var ai = owner.GetComponent<IAstarAI>();
        return ai == null ? null : new AstarNavAgent(ai, owner.GetComponent<Seeker>());
    }
}
```

Rules that keep it working:

- Never leave `FollowPath` or "stop" at the mercy of the prefab's `autoRepath`: either the wrapper
  sets it, or the prefab rule (`Never`) is written down next to the interface.
- Set `Destination` and call `SearchPath` together, or arrival reads the old path.
- Read `AstarPath.active` on every call. Each map prefab owns an `AstarPath`, so changing map
  changes the graph.
- Expose tags as `int` masks, never `PathfindingTag` or `GraphNode`.
- Without a Seeker, make tag members report "unsupported" instead of pretending to work.
- Create the agent once in `Awake` and keep it for the life of the pooled object.
- Add members only when a feature needs them (`SimulateMovement`, `PathPending`, `ReachedEndOfPath`).
  A game mode with its own assembly or folder gets its own small interface rather than growing the
  shared one.
- For async requests add a separate requester (`TryRequestPath`, `Cancel`, `IsPending`) wrapping
  `seeker.StartPath`, as in [movement-and-paths.md](movement-and-paths.md). Only for objects that
  have no movement script: sharing a Seeker leaves the agent stuck in `pathPending`.
- The `Navigation` folder of a game mode with its own asmdef must reference
  `AstarPathfindingProject`, `PackageTools` and `Drawing`.
