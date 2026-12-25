# Workspace release contract

Proposed DRF JSON paths relative to /api/workspaces/{slug}/. Require an active Member or Admin for every operation, session CSRF for writes. Automation exposes the same POST releases/ and POST releases/{id}/items/ under /api/v1/workspaces/{slug}/ with the authenticated credential owner as actor. Ignore no permission checks and reject actor overrides.

Return UUIDs, ISO dates and UTC timestamps. Use 201 for creates, 200 for reads and edits, 204 for deletes. Errors carry code and field errors. Use 400 for invalid values, 401 unauthenticated, 403 forbidden action, 404 disabled or outside scope, 409 stale revision or invalid transition. Include current revision in responses and require it for edits. Refresh on conflict while retaining unsaved input.

| Method and path | Request and result |
| --- | --- |
| GET releases/ | status, project, owner, target_from, target_to, cursor → ordered summaries with numeric badge, owner and dates |
| POST releases/ | name, version, target_date → creator-owned draft |
| GET releases/{id}/ | metadata, collaborators, allowed actions, ordered sections and rows, schedule, review and revision |
| PATCH releases/{id}/ | owner/editor/admin changes details or audience keys. After launch only name/version |
| POST releases/{id}/editors/ or transfer/ | owner supplies active user_id. Transfer replaces owner and reevaluates review. Former owner needs explicit invitation for editor rights |
| GET releases/{id}/picker/ | editor search q and cursor restricted to joined projects |
| POST releases/{id}/items/ | editor supplies ordered references (project identifier and sequence, canonical Plane link or selected UUID). Reject >500 before writes. Bulk resolve scoped IDs, deduplicate by Issue and return added rows, duplicate indices and unresolved indices with original input. Foreign and missing are indistinguishable |
| DELETE releases/{id}/items/{row}/ | editor unlinks this placement only |
| PATCH releases/{id}/items/{row}/note/ | editor sends html and note_revision, returns sanitized shared note. No other Issue fields accepted |
| PUT releases/{id}/layout/ | editor supplies ordered section IDs, introductions, entry IDs and audience keys. Validate complete permutation and mark explicitly moved rows manual |
| POST releases/{id}/media/ | editor submits upload or URL, returns staged ID and processing status. Provide same staging for authorized item editors under item route |
| GET releases/{id}/activity/ or publish-log/ | paginated audit or safe media results |
| POST releases/{id}/{action}/ | submit, approve, return (comment), schedule, unschedule, publish or archive. Apply [transition matrix](../data-model.md) and return updated state |
| GET or PATCH release-settings/ | admin manages presentation, map, review, audiences, media boundaries, feedback project, verification key and enablement |
| POST release-settings/regenerate-key/ | admin receives new key and snippet. Invalidate previous generation immediately |

Editor here includes owner, invited editor and workspace admin for content only. Submission, scheduling, cancellation and launch require owner or invitation even for admins. Rows expose only placement ID, identifier, title, state, assignees, labels, note, note revision and generated flag. Show “Draft from work item” only internally. Extend existing authorized Issue detail, peek and update with release_note_html. Count decoded visible Unicode characters after sanitization and normalized block breaks. Reject >2,000 atomically. Strip scripts, tracking markup and remote resource attributes from all rich text.

Schedule accepts local_date, local_time (HH:mm), time_zone and offset when ambiguous. Round-trip zoneinfo candidates through UTC. Return nonexistent_time, ambiguous_time with offsets, or past_time with publish-now action. Never round backward.

Media policy allows approved GitHub, Figma export, Drive and Confluence origins plus workspace wiki destinations within instance boundaries. Validate scheme, port, credentials, host and resolved addresses on every hop, pin validated connections, forward no credentials and follow at most five redirects. Enforce 30 seconds total and streamed byte cap (default 10 MB), including decoded content. Validate uploads and downloads by bounded raster decode regardless of label, strip metadata and re-encode. Reject active formats. Warn on failed or pending copies and omit at freeze. Never log URL secrets or raw responses.

Workspace webhooks add release.published with stable event_id, workspace_id, release_id, published_at and canonical URL using existing signed transport. Exclude draft and targeted text. Repeated delivery attempts retain event_id.
