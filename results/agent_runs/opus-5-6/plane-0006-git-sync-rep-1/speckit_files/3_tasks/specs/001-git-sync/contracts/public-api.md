# Contract: Public API (API key)

Prefix `/api/v1/workspaces/{slug}/projects/{project_id}/`. Uses the existing API-key authentication, throttling, pagination and OpenAPI decorators.

| Method and path | Who | Result |
|---|---|---|
| GET `work-items/{issue_id}/development/` | Anyone who can view the item | Same body as the app's development endpoint, without `can_create` and `links` |
| GET `repository-links/` | Project admin | Paginated links: repository, connection id, status, settings, mappings |
| POST `repository-links/` | Project admin | Same body, checks and errors as the app |

- Both APIs call the same service functions, so a rule cannot differ between them.
- An item hidden from a restricted guest returns 404 here, as other v1 item endpoints do.
- When the feature is off, all three return 404.
- Not offered: credentials, connections, the sync log, branch and PR actions, link update and delete.
- Item activity responses gain a nullable `source_metadata` field.
- Published views (`/api/public/`) expose nothing from Git Sync.
