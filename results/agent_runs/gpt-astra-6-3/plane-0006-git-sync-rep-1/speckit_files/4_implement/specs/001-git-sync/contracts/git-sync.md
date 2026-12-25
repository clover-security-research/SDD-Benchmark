# Git Sync interfaces

## Session and public API

Mount the following under both `/api/` (session) and `/api/v1/` (existing API token authentication), relative to `workspaces/{slug}/projects/{project_id}/`. Use UUIDs, JSON, ISO UTC timestamps and existing cursor pagination for lists.

| Method and path | Input and result |
|---|---|
| GET work-items/{issue_id}/development/ | Enforce item visibility including guest restrictions. Return 200 with branches, pull_requests and newest 20 commits. Each has external ID, URL, author and time. Include branch name, commit SHA/message, PR title, draft, lifecycle and head CI results. |
| GET git-sync/links/ | Project admins or workspace admins belonging to project. Return active link IDs, repository metadata, safe connection identity and mappings. |
| POST git-sync/links/ | Same admins. Require connection_id and external_repository_id, optional mappings by event to project state UUID or null. Fetch repository through that connection. Return 201 with link, 200 for identical existing link, 409 for conflicting connection. |

Use 401 for missing authentication, 403 for denied operations, 404 for invisible resources, 400 for invalid fields and 409 for stale configuration. Errors carry safe code and detail. Never return provider material in resource serializers.

## Session-only controls

Under `/api/workspaces/{slug}/git-sync/` expose the following operations.

- GET connections/ lists provider, base URL, account, connected-by, owner, status and last sync for members. POST creates workspace access. PATCH and DELETE connections/{id}/ replace fields or remove. Workspace admins manage workspace access. Personal mutations require owner. Guests have no settings access.
- POST oauth/start/ from Profile → Connections after workspace sharing disclosure. Consume single-use state on callback. POST connections/test/ accepts unsaved workspace configuration from admins. POST connections/{id}/test/ allows owner or workspace admin. Return independent check name, status or null, elapsed_ms, safe excerpt or transport error. Creation returns hook URL and generated secret once with no-store caching. Supplied enterprise secrets remain write-only.
- GET connections/{id}/repositories/?q=…&project_id=… requires target project administration. PATCH or DELETE projects' git-sync/links/{id}/ under the project prefix configures or freezes a link. PATCH project git-sync/policy/ sets project mappings. GET/PATCH workspace policy/ controls defaults, beta and summary disclosure for workspace admins.
- POST work-items/{issue_id}/development/branches/ or drafts/ under project prefix requires item edit access and active item-project link. Accept link_id and source branch when needed. Auto-select unique targets. Return 201 with URL, 409 with existing branch URL or missing source/no changes guidance, 403 for denied writes. Never overwrite. Use default branch tip, lowercase identifier plus hyphenated title, draft title beginning with identifier and default base.
- GET logs/ and logs/{id}/ return [attempt fields](../data-model.md) including sanitized inbound payload and outbound method, URL, request/response headers, status, duration and first 2048 safe response bytes. Workspace admins see all. Project admins see only their linked attempts with unrelated details omitted. POST logs/{id}/replay/ requires workspace admin and retained delivery, returns 202 with attempt ID or 410 when expired.
- Instance administrators configure shared app and OAuth credentials via existing instance settings under /api/instances/. Show configured flags only.

## Inbound and outbound providers

POST `/api/git-sync/hooks/github/` verifies raw-body GitHub SHA-256 signature and known installation. POST `/api/git-sync/hooks/{hook_id}/` verifies connection-specific GitHub signature or GitLab X-Gitlab-Token in constant time. Bind receiver to host and authorized repository scope. Unknown or invalid returns 401. Malformed authenticated body returns 400. Commit inbox before 202 within one second, including duplicate acknowledgement. Return 503 if persistence fails.

Normalize create/push, pull_request/merge request, check/status and pipeline events to delivery ID, occurrence/revision, target repository, action, actor, ref, commits, PR and head SHA. Use GitHub delivery ID or GitLab stable event UUID with canonical event fingerprint fallback. Resolve forks against base. Reconcile missing/truncated commits and current PR/check state through originating credentials. Map draft-to-ready once, distinguish merged from closed.

Use GitHub refs, pulls and issue comments or GitLab branches, draft merge requests and notes. Render escaped identifier, title, state, priority, assignees and Plane link once per current item. Collapse above ten. Clear to marker-only notice at zero. Disable all writes including queued edits when comments are off. Never silently replace originating credentials.
