# Git Sync interface contracts

Proposed JSON paths use trailing slashes. W is /api/workspaces/{slug}/, P is W plus projects/{project_uuid}/ and I is P plus work-items/{issue_uuid}/. Apply existing session, CSRF, workspace membership and item visibility checks. Public clients use Plane API token authentication at /api/v1/ with the same suffixes and role checks only for rows marked public. Use existing v1 pagination envelopes.

## Settings and actions

| Method and suffix | Authority and behavior |
|---|---|
| GET W git-sync/connections/ | Members receive id, provider, kind, account, base_url, connected_by, owner, status, last_sync and reconnect owner. |
| POST W git-sync/connections/ and PATCH or DELETE W git-sync/connections/{id}/ | Workspace admins manage workspace scope. Personal owners alone replace or revoke personal scope. Return 201, 200 or 204. |
| POST W git-sync/connections/test/ | Workspace admin or personal owner sends saved ID or authorized setup input. Return version and group/installation probes independently with status, elapsed_ms, safe excerpt and error category including unreachable, TLS, sign-in HTML or rejected credentials. |
| POST W git-sync/consent/ and GET /auth/git-sync/{provider}/callback/ | Member starts provider consent from Profile → Connections after disclosure of shared browsing, linking and linked actions. Return authorization URL then redirect to profile with status after state verification. |
| GET W git-sync/connections/{id}/repositories/ | Eligible project admin supplies project_id, search and opaque cursor. Return stable IDs, paths, visibility, default branch, URL, connection display fields and next cursor up to 5,000 results. |
| GET or PATCH W git-sync/settings/ | Workspace admin reads migration status and configures defaults and summaries. Show warning about disclosure to all repository readers including outsiders. Start import via idempotent POST W git-sync/import/ on first visit. |
| GET or PATCH P git-sync/rules/ | Project admin reads or updates five nullable state IDs. Reject foreign states. |
| GET or POST P git-sync/links/ **public** | Project admin or workspace admin belonging to project lists or creates with connection_id and repository_id. Return id, project_id, repository, connection display and status. Return 201 on creation, 409 on active duplicate. |
| PATCH or DELETE P git-sync/links/{id}/ | Same authority, change connection or unlink with history retained. |
| GET I development/ **public** | Same access as item including restricted guests. Return branches, pull_requests and commits from [projection fields](../data-model.md), excluding raw body, email, credentials and unrelated references. No public mutation. |
| POST I development/branches/ or development/drafts/ | Item editor with project membership supplies action_id, link_id and for draft branch_id. Infer single valid choices. Return 202 with scoped operation ID, poll GET I development/operations/{id}/ for pending, succeeded with URL or failed with remedy. |
| GET W git-sync/logs/ or P git-sync/logs/ | Workspace admins see workspace entries, project admins only their links. Filter by time, outcome and cursor. |
| POST W git-sync/deliveries/{id}/replay/ | Workspace admin only, return 202 with attempt ID for this workspace only. Revalidate current links and rights. Expired body returns 410. |

Return 400 for invalid fields, 401 for missing authentication, 403 for insufficient role, 404 for invisible resources and 409 for ambiguous choices, stale links or action ID conflicts. Include stable error code and localized remedy key. Never echo supplied secrets.

## Provider boundary

Instance admins configure the shared GitHub App and both personal OAuth clients through apps/admin and /api/instances/ with write-only secrets. Workspace Settings → Integrations → Git Sync accepts provider and base_url with optional CA, GitHub.com installation selection, enterprise app ID, private key, installation and optional hook secret, or GitLab group and group/personal token. Verify repository read, event coverage and relevant write permissions. Return dedicated hook URL and generated secret only in initial setup response, plus registration status and manual instructions. Attempt GitLab group registration when allowed.

POST /api/git-sync/hooks/github/ verifies GitHub signature over raw bytes before routing by installation. POST /api/git-sync/hooks/{provider}/{hook_uuid}/ verifies enterprise GitHub signature or GitLab secret token with constant-time comparison and validates sender scope. Unknown or invalid senders return 401. Extract GitHub delivery ID or stable GitLab webhook retry identity, validate event shape and persist once. Return 202 within one second including duplicates, 400 for malformed events and 503 on persistence failure. Normalize branch create/delete, pushes, PR/MR lifecycle and edits, and CI status/check/pipeline changes.

Inbound logs expose type, delivery ID, repository, result, error and sanitized payload. Outbound logs expose method, sanitized address, allowlisted request/response headers, status, duration and sanitized response excerpt. Redact before limiting to 2 KB including probes. Suppress unsafe free text, cookies, credentials, query secrets and unrelated project details. Restrict exports identically. Keep raw bodies out of monitoring and task arguments.

## User-visible behavior

Development shows linked branch names, PR title, author, draft/lifecycle and CI, and newest 20 relevant commit links. Hide management controls from guests. Editors get one click for unique targets and a picker otherwise. Build a safe lowercase identifier-title slug from the default branch head. Return an existing branch URL without overwriting. Draft from the selected item branch into default with identifier in title. Explain missing changes, lost access or required owner reconnection.

Publish one workspace comment per PR with escaped identifier, title, state, priority, assignees and Plane URL per item. Collapse above ten under expandable count. Disabled summaries suppress all writes including pending edits. Activity shows Git Sync origin, credited actor and provider link.
