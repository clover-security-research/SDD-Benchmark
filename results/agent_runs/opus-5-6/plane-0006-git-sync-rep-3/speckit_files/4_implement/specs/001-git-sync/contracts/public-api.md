# Contract: Public API

API-key endpoints (`X-Api-Key`) in `apps/api/plane/api/views/git_sync.py`, documented with the existing `drf-spectacular` decorators. Paths start with `/api/v1/workspaces/<slug>/projects/<project_id>/`.

| Method and path | Who | Result |
|---|---|---|
| `GET work-items/<issue_id>/development/` | Anyone who can view the item | Same body as the app endpoint |
| `GET git-repository-links/` | Project members and admins | Paginated |
| `POST git-repository-links/` | Project admins | `201`; `409` if already linked |

**Shared logic**: `POST` calls the same service as the app endpoint, so validation, defaults, verification and hook registration are identical. The request body is the same, including `confirm_publish_public`.

**Visibility**
- Restricted guests get `404` for items they did not create, using `guest_cannot_view_issue`, as elsewhere in the public API.
- An unknown connection, one from another workspace and an unshared personal repository all return `404` with the same body.
- Git Sync off: `404`.

**Link response**

```json
{ "id": "uuid", "connection_id": "uuid", "provider": "gitlab",
  "repository": { "external_id": "4711", "full_name": "acme/web", "url": "https://…", "visibility": "private" },
  "status": "active", "events_status": "receiving",
  "is_automation_enabled": true, "is_comment_enabled": true, "publish_details": true,
  "state_mappings": { "pr_opened": "uuid", "pr_merged": "uuid" }, "created_at": "…" }
```

**Not offered**: connections, credentials, logs, identities, and changing or deleting links. Request bodies of this API are kept in `APIActivityLog`, so no endpoint here may ever accept a credential.

The existing activities endpoint gains the read-only `source` field.
