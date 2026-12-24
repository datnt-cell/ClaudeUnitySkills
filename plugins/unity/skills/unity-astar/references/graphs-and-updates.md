# Graphs, baking, tags and runtime updates (5.4.7)

## Grid graph in 2D and isometric

- Tick **2D** and **Use 2D Physics**. The obstacle layer goes in `collision.mask`; agents must not be
  on a layer the graph tests against.
- Isometric: use `IsometricGrid` mode. The graph grid and the art `Tilemap` can differ in origin and
  cell height, so a tile centre is not automatically a node centre. Snap with
  `AstarPath.GetNearest`, not with tilemap maths.
- `neighbours = Four` gives axis-only movement.
- `heuristic` is a setting on `AstarPath`, not on the graph; the default is `Euclidean`.
  `Manhattan` suits a 4-connected grid, `DiagonalManhattan` (octile, any plane) an 8-connected one.
- One node per obstacle tile makes a 1-node lane easy to reason about: walls on both sides, one
  opening per entry and exit.

## Scan, bake, load

Only one `AstarPath` can be active. In Play mode a second one disables itself, so when swapping maps
disable or destroy the old one before the new one is instantiated (`Destroy` is deferred).

`AstarPath.Scan()` blocks the frame. `ScanAsync()` (Pro) yields progress. For large or phone targets,
bake once and load bytes:

```csharp
// editor
astar.Scan();
var bytes = astar.data.SerializeGraphs(Pathfinding.Serialization.SerializeSettings.NodesAndSettings);

// runtime, on the same object as AstarPath
[DefaultExecutionOrder(100)]                     // after AstarPath.OnEnable, or it overwrites you
void Awake()
{
    astar.data.DeserializeGraphs(graphData.bytes);
    GraphModifier.TriggerEvent(GraphModifier.EventType.PostCacheLoad);
    GraphModifier.TriggerEvent(GraphModifier.EventType.PostScan);   // GraphUpdateScene reapplies
}
```

- Turn off both `scanOnStartup` and `data.cacheStartup`, or the graph is built twice.
- Load in `Awake` if anything requests paths in the frame the map is instantiated.
- The `.bytes` file is a zip; `graph0.json` inside it shows the settings that were really baked.
- Baking with other scenes open picks up their colliders, and only one `AstarPath` can be active.
  Disable the others and restore them. A prefab preview scene has its own physics, so a scan there
  misses the walls.
- Changing only settings from code: persist with
  `astar.data.SetData(astar.data.SerializeGraphs(SerializeSettings.Settings))` and `SetDirty`.

## Tags

32 tags (0-31) per node; `seeker.traversableTags` is a bitmask of those the agent may cross.
`PathfindingTag.ToMask()` builds the bit. Keep **one table of tag owners** in code; two systems
using the same tag silently break each other.

| Need | Pattern |
|---|---|
| Only the parked car may cross its own slot | A tag per slot index, excluded from every agent by default, added to one agent while parked |
| Zone only some agents avoid (zombies, not cars) | Tag the zone; remove that bit from that agent's `traversableTags` |
| Terrain effect (slow area) without rerouting | Tag with zero penalty; read `node.Tag` under the agent |
| Prefer some ground | `tagCostMultipliers` (all graph types) or `tagEntryCosts`; a multiplier below 1 also needs a lower `heuristicScale` |

Tags filter paths; `Walkable` is shared by everyone. A `Linecast` in your own code ignores tags
unless you pass the `TraversalConstraint`. `GetNearest` with `Walkable` ignores them too:

```csharp
var constraint = NearestNodeConstraint.Walkable;   // a struct, so this is a copy
constraint.tags = seeker.traversableTags;
```

## GraphUpdateScene from code

```csharp
var go = new GameObject("Blocker");
go.transform.SetParent(parent, false);
go.transform.localRotation = Quaternion.Euler(-90, 0, 0);   // shape plane XZ -> world XY
var update = go.AddComponent<GraphUpdateScene>();
update.points = squareInLocalXZ;
update.convex = false;              // convex hull is computed in XZ
update.modifyTag = true;
update.setTag = new PathfindingTag(2);
update.applyOnStart = false;        // we call Apply ourselves; Apply logs an error with no AstarPath
if (AstarPath.active != null) update.Apply();
```

`applyOnScan` (default true) reapplies it on PostScan; `applyOnStart` (default true) applies it once
in `Start` if that has not happened. A graph loaded after both loses the tags until PostScan is
triggered. To switch a zone off, apply tag 0.

## Other runtime changes

- `AstarPath.active.UpdateGraphs(bounds)` or a `GraphUpdateObject` (`modifyWalkability`,
  `setWalkability`, `modifyTag`, `setTag`, `updatePhysics`). A `GraphUpdateObject` cannot be reused.
- For tag, penalty or walkability edits the bounds must contain the node positions, Z included.
  Flat 2D collider bounds sometimes match and sometimes do not: expand them in Z.
- Direct node edits only inside `AstarPath.active.AddWorkItem(...)`, then
  `grid.RecalculateAllConnections()` or `RecalculateConnectionsInRegion(rect)`.
- `GraphUpdateUtilities.UpdateGraphsNoBlock(guo, a, b)` refuses a change that would cut a to b off
  by walkability. It does not consider tags, so a tag-only blocker is never refused.
- `PathUtilities.IsPathPossible(n1, n2)` is a cheap reachability test; it does not consider tags.
