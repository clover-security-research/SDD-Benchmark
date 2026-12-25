# Management contract

Use trailing-slash JSON endpoints under `/api/workspaces/{slug}/`. Require Plane authentication, session CSRF for writes and active Member/Admin status. Mirror creation and paste under `/api/v1/workspaces/{slug}/` for scoped automation bound to a current actor. Ignore client-supplied actor fields. Return 401 unauthenticated, 403 insufficient rights, 404 unavailable or outside workspace, 400 field errors, 409 stale revision, slug collision or invalid transition. Return current revision on successful writes, require expected revision on edits.

| Method and relative resource | Input and response |
|---|---|
| GET, POST releases/ | Filter by status, project, owner and target date range. Cursor results in model order with numeric badge. Create with name, version and target_date, return 201 owner draft. |
| GET, PATCH releases/{id}/ | Detail includes participants, review, schedule, actual time, ordered sections/items and revision. Edit name/version always, target and audience IDs only before publication. |
| PUT releases/{id}/participants/ | Owner alone replaces eligible editor IDs or transfers owner_id. |
| GET releases/search/ | q and cursor return joined-project matches only. |
| POST releases/{id}/items/ | Submit inputs array of identifiers or Plane links and method search/paste. Reject over 500 before mutation. Return matched rows once, duplicate indices and unresolved index/input with malformed or unresolved reason. Foreign and missing identical. |
| DELETE releases/{id}/items/{membership}/ | Remove only this unpublished membership, return 204. |
| PUT releases/{id}/layout/ | Ordered sections with heading, intro, audience_ids and ordered membership IDs, targeting and explicit manual moves. Reject missing, repeated or foreign memberships. |
| PUT releases/{id}/items/{membership}/note/ | HTML and note revision. Return normalized note and revision. Same validation on ordinary project Issue note endpoint under projects/{project}/issues/{issue}/release-note/ with Issue edit permission. |
| POST releases/{id}/media/ | Multipart upload/paste or direct URL and parent reference. Return 202 copy ID. GET media/{copy}/ beneath release returns safe status. |
| POST releases/{id}/{action}/ | submit, approve, return (comment), schedule (local_date, local_time, zone, occurrence), unschedule, publish, archive. Return resulting state and timestamps. Reject nonexistent times and require first/second for ambiguous ones. Repeated successful publication returns existing publication to authorized caller. |
| GET releases/{id}/activity/ | Cursor timeline including reviewer, actor, time, scheduler and safe copy results. |
| GET, PATCH changelog/ | Admin branding, delivery switch, policy, approvers, ordered mappings, allowed hosts/ranges and feedback project. POST resume/ under changelog to resume paused jobs. |
| POST changelog/audiences/ and PATCH, DELETE changelog/audiences/{id}/ | Admin creates key/display name, renames display or retires. POST releases/{id}/retarget/ explicitly replaces affected restrictions by level and ID. |
| POST changelog/widget/rotate/ | Admin replaces public key and receives new snippet. Provide separate protected admin provisioning for customer signing secret. |

Apply [transition guards](../data-model.md) server-side. General edits require owner, editor or workspace admin. Only attached-item fields identifier, title, state, assignees, labels, note or marked fallback are exposed across project boundaries. No general Issue patch via releases. God mode Features uses instance-admin configuration under `/api/instances/` for Releases and polling interval. Disabling either delivery gate pauses scheduled announcements until explicit resume. Instance disable also hides management.
