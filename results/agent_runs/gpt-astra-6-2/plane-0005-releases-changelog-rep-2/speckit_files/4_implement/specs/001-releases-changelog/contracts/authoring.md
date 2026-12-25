# Workspace authoring contract

Proposed session API base `/api/workspaces/{slug}/`. Return JSON with UUIDs, ISO dates and offset-aware timestamps. Verify the workspace feature gate and active Member/Admin role before lookup. Reject cross-workspace object IDs. Members may inspect releases and preview them. Detailed cross-project rows and shared-note mutation require the explicit release delegation. Use 401 for absent credentials, 403 for insufficient role, 404 for inaccessible objects, 400 for invalid input and 409 for state/revision or slug conflicts.

| Operation under base | Input and result |
| --- | --- |
| GET / POST releases/ | Filter status, project, owner and target-date bounds, paginate in version order. POST name, version, target_date creates draft owned by caller (201). |
| GET / PATCH releases/{id}/ | Read details or update permitted metadata against revision. Owner/editor/admin edit. Owner manages editor invitations and transfers ownership to an eligible workspace user. Return updated revision and canonical URL. |
| GET releases/{id}/picker/ | Search text/cursor. Only return work items from caller's active projects. |
| POST releases/{id}/items/ | Ordered references array of identifiers or Plane work-item URLs. Validate count ≤500 before any write. Resolve links by item identity without fetching URLs. Return per-input added/already-linked/unresolved outcome and identifier where authorized. Concurrent duplicates converge. Unknown and foreign inputs have identical unresolved results. |
| DELETE releases/{id}/items/{row}/ | Remove this association while unpublished. Record identifier. Preserve the issue and any other releases. |
| PATCH releases/{id}/items/{row}/note/ | Accept only release note rich text and expected note revision. Verify row/release relationship and editor delegation. Return current note or labeled deterministic fallback and updated revision. The ordinary issue edit API independently requires project edit permission. |
| PATCH releases/{id}/layout/ | Ordered sections, intros, entry IDs, release/section/entry audience keys. Validate complete affected ordering, workspace keys and row ownership before saving. Row DTO contains identifier, title, state, assignees, labels, note and draft flag. |
| POST releases/{id}/{action}/ | submit, approve, return, schedule, unschedule, publish or archive. Follow the data-model transition table. Return reason required for return. Schedule accepts local date/time, IANA zone and an explicit offset for overlaps. Round-trip local time and candidate offset to reject gaps or invalid offsets. |
| GET releases/{id}/activity/ and images/ | Ordered audit trail and per-image state/failure code for authorized editors. Activity identifies scheduling actor and automatic publisher separately. |
| GET / PATCH changelog-settings/ | Admin manages branding, enablement, sections, approvers, audiences, approved internal sources and feedback destination. Validate target project/Intake and same-workspace references. Separate admin rotation action replaces the widget key and advances generation atomically. |

Automation exposes POST `/api/v1/workspaces/{slug}/releases/` and POST `/api/v1/workspaces/{slug}/releases/{id}/items/` with the same bodies, results and permission checks. Use existing X-Api-Key authentication and throttle/logging. Create sets owner to the key's user.

Web sidebar, settings, buttons and editor reflect these capabilities. A failed edit keeps the saved value and the user's proposed text available for correction. Paste results retain input order so the manager can fix individual unresolved references.
