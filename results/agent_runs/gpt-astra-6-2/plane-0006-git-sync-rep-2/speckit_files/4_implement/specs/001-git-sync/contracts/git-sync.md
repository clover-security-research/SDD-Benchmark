# Git Sync interface contracts

All routes below are proposed. Session routes use Plane's DRF session authentication. Public v1 routes authenticate with `X-API-Key` and authorize its principal against the same objects. UUIDs identify Plane records. Provider repository IDs are opaque strings. Every lookup anchors the workspace, project and item from the route before resolving a supplied connection or link. Return 400 for invalid data, 403 for an authenticated caller without the required role, and 404 for objects outside the caller's visibility.

## Settings and repository links

In this table, `W` is `/api/workspaces/{slug}` and `P` is `W/projects/{project_id}`. All collection and detail routes have trailing slashes.

| Method and route | Inputs and result | Authorization |
| --- | --- | --- |
| GET W/git-sync/settings/ | First visit initializes legacy conversion idempotently. Return migration status, workspace defaults, summary enablement and rollout status. | Workspace settings scope |
| PATCH W/git-sync/settings/ | Update defaults and/or `summaries_enabled` (initially true). Defaults copied when a link is created. Resolve any generic state defaults to states belonging to the target project. | Workspace admin |
| GET W/git-sync/connections/ | List safe metadata: ID, provider, login, base URL, owner/connecting member, ownership kind, health, last sync. | Active non-guest member |
| POST W/git-sync/connections/test/ | Probe an unsaved workspace configuration. Return the two independent probe results described below. | Workspace admin |
| POST W/git-sync/connections/ | Provision a tested connection using hosted installation ID, GHES App ID/key/secret, or GitLab token. Accept self-managed base URL and optional CA. Return 201, metadata, webhook instructions, registration status, and a generated secret once when applicable. | Workspace admin |
| PATCH, DELETE W/git-sync/connections/{id}/ | Update configuration or disconnect. Credential inputs write-only. Return metadata or 204 respectively. | Workspace admin for workspace connections, owner for personal connections |
| POST W/git-sync/connections/{id}/test/ | Test saved credentials server-side. | Workspace admin for workspace connections, personal owner for their own |
| POST W/git-sync/personal-authorizations/ | Begin provider consent for the signed-in user and selected workspace. Browser follows returned authorization URL. Callback consumes expiring, single-use state bound to user, workspace and host, stores identity and encrypted credentials, then redirects to Profile → Connections. | Active non-guest member |
| GET P/git-sync/repositories/ | Require `connection_id`, optional search and opaque cursor. Return external ID, host, full path, visibility, default branch and provider URL for accessible repositories. | Project link manager |
| GET, POST P/git-sync/repository-links/ | List links or create from `connection_id`, `external_repository_id`, optional event mappings. Server verifies repository access via the selected connection. Return 201 on create, 409 with existing link ID on duplicate. Example create body: `{"connection_id": "<connection UUID>", "external_repository_id": "12345"}`. | Project link manager |
| PATCH, DELETE P/git-sync/repository-links/{id}/ | Change mapping or authorized writing connection, or unlink and retain historical records. Mappings key branch creation, open, ready for review, merge and unmerged closure to a target project state UUID or null. | Project link manager |

A project link manager is a project admin, or a workspace admin with active membership in that project. Guests have no settings access. Personal credentials stay private even when another member selects that connection. Instance administrators configure hosted App credentials and personal OAuth applications through instance settings. Mark revoked grants as requiring reauthorization.

## Development and actions

Session item prefix is `P/issues/{item_id}`. `GET {prefix}/development/?include_drafts=false` returns 200 with `branches`, `pull_requests` and `commits` arrays, including historical entries after unlink. Branches include name and URL. PRs/MRs include provider, number, title, author, draft flag, lifecycle state, CI status (unknown when absent) and URL. Commit entries include SHA, subject, author, timestamp and URL. Return distinct artifacts, commits ordered newest first with a stable tie-breaker, capped at 20. Drafts are hidden by default. Resolve using the same item visibility checks as item detail, including restricted guests. The public read-only Development interface is the authenticated v1 item endpoint below.

Public v1 exposes exactly these operations with the same validation and response semantics:

- `GET /api/v1/workspaces/{slug}/projects/{project_id}/work-items/{item_id}/development/`
- `GET|POST /api/v1/workspaces/{slug}/projects/{project_id}/git-sync/repository-links/`

`POST {prefix}/development/branches/` and `POST {prefix}/development/draft-pull-requests/` require item edit permission and a selected active project `link_id`. Load the current remote default branch. Branch creation uses its tip and the lowercase identifier plus a hyphen and slugified title. Draft creation targets the default branch from the associated item branch and includes the identifier in its title. Return 201 with provider ID/name and URL only on confirmed creation. Return 409 for branch collision, missing source branch or a provider's no-changes conflict. Never overwrite an existing ref. Report revoked or insufficient provider grants as actionable errors with the connection ID. A failed or ambiguous remote write must be reconciled before retry.

## Provider ingress and egress

| POST route | Source and authentication |
| --- | --- |
| `/api/git-sync/webhooks/github/` | Verify the GitHub App signature over the original body with the instance-configured secret. Resolve the verified installation to its uniquely enrolled receiving workspace and eligible links. |
| `/api/git-sync/webhooks/connections/{connection_id}/` | Resolve the connection's provider and verify the GHES signature over the raw body or GitLab webhook token using the connection's own secret. Verify installation identity where applicable. |

Unknown source or invalid authentication returns 401 without retaining or processing a delivery. For a verified event, durably insert source, provider delivery ID, event type, repository identity, replay-safe payload and dispatch intent atomically, then acknowledge 202 within one second. Already-retained identities acknowledge successfully without duplicate work. Do not acknowledge a failed durable write. A worker normalizes push/create, PR/MR opened/edited/ready/closed/merged and CI events. Use the target/base repository for fork PRs. Preserve event actor, branch, default ref, commit authors, external IDs and event times. Unsupported events are retained as skipped. A metadata refresh for CI must respect link and unlink scope.

For private GitLab use its API under the supplied installation root, for GHES its enterprise REST root, and for hosted GitHub the configured App installation. Preserve self-hosted URL prefixes, schemes and ports. Test version and group/installation access separately. Each outcome contains probe name, HTTP status (null on transport failure), elapsed milliseconds, redacted excerpt of the first 2 KB, outcome and actionable error. Distinguish 401/403, version/API mismatch including HTML login pages, and connection/TLS failures. Render excerpts as text. Honor valid provider redirects and pagination, preserve credentials only for explicitly trusted origins and verify TLS with system roots or the supplied CA. Cap listings at 5,000 results, enforce 50 requests/s across all workers per connection, 15-second connect and 30-second read deadlines. Honor provider retry delays on rate limits, and retry transient 5xx responses with bounded backoff.

PR summary writes use the selected link connection against the target PR conversation. One provider comment per workspace and PR lists each resolved item's identifier, title, state, priority, assignees and Plane link. Collapse lists above ten with a visible count. On title/description edits or item state changes coalesce updates per PR in a five-second window. Update the same comment when references disappear (clear item details) or return. Workspace disablement suppresses both creates and edits, including queued writes. Keep a stable workspace/PR marker so an interrupted create can be reconciled by discovering the existing comment before a retry.

## Diagnostics and presentation

`GET W/git-sync/logs/` and `GET P/git-sync/logs/` return paged retained entries for workspace admins and project admins respectively. Scope project results to the links applicable to that entry at event time. Filter by connection, repository, outcome and time. For inbound entries return event type, delivery ID, repository, outcome, redacted error and payload. For outbound entries return method, sanitized URL and headers in each direction, status, duration and redacted first 2 KB of the response. Sanitize project views of shared deliveries before display to avoid disclosing unrelated project details. Never expose credentials in payloads, echoes, excerpts, exception messages or breadcrumbs. Monitoring includes connection ID and outcome, omitting payloads.

`POST {log-collection}/{entry_id}/replay/` on either scoped route accepts only an inbound delivery still within 30 days. Return 202 with its existing identifier, 404 for absent/out-of-scope/expired entries. Recheck authorization and current links, constrain project-admin replay to effects for that admin's authorized links and reuse original delivery/effect identities. Keep previously successful effects and retry remaining permitted work.

Workspace settings expose connection tests, hook setup, summaries, defaults and diagnostics. Project settings expose connection labels, search, mappings, unlink and scoped logs. Profile → Connections manages personal grants. The Development panel offers a draft toggle, provider links and editor-only branch/draft actions, prompting for a repository when several are linked. The legacy integration page shows read-only migration guidance until 1.17. Use existing integration services, typed DTOs and item detail widgets. The UI must display separate probe outcomes, partial webhook-registration success and remote action failures as returned by the API.
