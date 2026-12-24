# Sources

Docs root (5.4.7 when written): https://arongranberg.com/astar/docs/

| Page | Answers |
|---|---|
| [getstarted](https://arongranberg.com/astar/docs/getstarted.html) | Setup of AstarPath, graph, movement script |
| [upgrading](https://arongranberg.com/astar/docs/upgrading.html) | 4.x to 5.x and 5.4 API renames |
| [movementscripts](https://arongranberg.com/astar/docs/movementscripts.html) | Comparison of movement scripts |
| [pathfinding2d](https://arongranberg.com/astar/docs/pathfinding2d.html) | 2D support per graph type |
| [callingpathfinding](https://arongranberg.com/astar/docs/callingpathfinding.html) | `SetPath`, `Seeker.StartPath`, pooling |
| [graphupdates](https://arongranberg.com/astar/docs/graphupdates.html) | Work items, `GraphUpdateObject`, connections |
| [errormessages](https://arongranberg.com/astar/docs/errormessages.html) | Path and graph errors with causes |
| [traversal_provider](https://arongranberg.com/astar/docs/traversal_provider.html) | Per-agent rules, `ITraversalProvider` |

Linked from those pages, not read while writing this skill: `tags.html`, `saveloadgraphs.html`,
`accessingdata.html`, `followerentity.html`, `localavoidance.html`, `gridrules.html`,
`ailerp.html`, `aipath.html`.

The installed package is the authority: `CHANGELOG.md` and the XML comments in the source.

5.4 renames that break old snippets: `NNConstraint` → `NearestNodeConstraint` (struct);
`path.enabledTags` → `path.traversalConstraint.tags`; `path.tagPenalties` →
`path.traversalCosts.tagEntryCosts`; `ITraversalProvider` has new signatures with default methods, so
an implementation with the old signatures can compile and be silently ignored.
