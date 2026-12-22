# Contract: Access-change events (API → live servers)

- **Transport**: Redis pub/sub on channel `plane:live:access`. The Redis instance is the one both apps already use, through `plane.settings.redis.redis_instance()` and the live server's `redisManager`.
- **Publisher**: `apps/api/plane/utils/live_events.py::publish_access_event(...)`, always called inside `transaction.on_commit` so that subscribers re-validate against committed data.
- **Subscribers**: every `apps/live` node, through the `AccessGuard` extension.
- **Delivery**: at most once. Loss is tolerated because of the ≤ 30 s periodic re-validation (research R2).

## Message

The message is a UTF-8 JSON object of at most 1 KiB:

```json
{
  "v": 1,
  "event": "page_access_changed",
  "workspace_id": "uuid",
  "project_id": "uuid | null",
  "page_id": "uuid | null",
  "user_id": "uuid | null",
  "ts": "2026-11-27T10:00:00Z"
}
```

| `event` | Emitted from | Scope fields set | Live server re-validates |
|---|---|---|---|
| `page_access_changed` | `PageViewSet.access` (public ↔ private) | workspace, project, page | all connections on `page_id` |
| `page_locked` / `page_unlocked` | `PageViewSet.lock` / `unlock` | workspace, project, page | all connections on `page_id` |
| `page_archived` / `page_unarchived` | `PageViewSet.archive` / `unarchive` (+ descendants) | workspace, project, page (one per page) | all connections on `page_id` |
| `page_deleted` | `PageViewSet.destroy`, page move between projects | workspace, project, page | all connections on `page_id` |
| `project_member_changed` | project member role update, deactivate, remove, leave | workspace, project, user | connections of `user_id` whose `context.projectId == project_id` |
| `workspace_member_removed` | workspace member remove/leave/deactivate | workspace, user | connections of `user_id` in that workspace |
| `user_deactivated` | user deactivate | user | all connections of `user_id` |
| `session_revoked` | sign-out, password change, session invalidation | user | all connections of `user_id` |
| `project_guest_view_changed` | project `guest_view_all_features` update | workspace, project | all connections with `context.projectId == project_id` |
| `deploy_board_changed` | publish/unpublish a page | workspace, page | guest connections on `page_id` |

## Rules

1. Subscribers **never** grant or downgrade access from the event itself. They only schedule an immediate `live-access` call (with the connection's own cookie), or for guests an `anchor` check, for the matched connections.
2. Unknown `event` or `v` values are ignored with a warning log line.
3. Re-validation is coalesced: one in-flight check per `(userId, pageId)` per node.
4. Publishing failures are logged (`plane.security`) and never fail the originating request.
