# Contract: Public API v1

API-key authenticated, prefix `/api/v1/workspaces/<slug>/projects/<project_id>/`. Views in `apps/api/plane/api/views/git.py`, documented with the existing `drf-spectacular` decorators. Uses the same service functions as the app API, so validation and redaction cannot differ.

| Method and path | Role | Notes |
|---|---|---|
| `GET work-items/<issue_id>/development/` | anyone who can view the item | Same body as the app panel, without `can_create`. Restricted guests: `guest_cannot_view_issue` |
| `GET issues/<issue_id>/development/` | same | Alias, as other v1 item routes have |
| `GET git/links/` | project Admin, Member | |
| `POST git/links/` | project Admin | Same body, checks and errors as the app |

Not offered in v1: connections, credentials, repository browsing, branch and PR creation, sync log, mappings. A caller of `POST git/links/` must already know `connection_id` and `external_id`; anything not available for linking gives the same `REPOSITORY_NOT_AVAILABLE`, whether or not it exists.

Work-item activity in v1 gains `origin` and `origin_data`.
