# Git Sync interfaces

## Interactive and public HTTP

Proposed resource names below use trailing slashes. W is `/api/workspaces/{slug}`, P is `W/projects/{project_id}`, I is `P/issues/{issue_id}`. UUIDs designate Plane objects. Existing session and CSRF controls apply to browser writes. Gate every operation by effective workspace capability.

| Route under scope | Request and response | Authority |
|---|---|---|
| W/git-sync/connections/ GET, POST | List metadata or create with provider, base URL, registration type, optional CA, write-only auth. Return ID, scope, provider, base URL, account/org, connecting member, status and last sync. | Workspace members list; workspace admins create workspace credentials. |
| W/git-sync/connections/{id}/ PATCH, DELETE; POST test/ | Replace supplied fields or retire connection. Allow unsaved configuration at collection test/. Test returns independent version and group/installation results with status, elapsed_ms and escaped, redacted preview capped at 2048 bytes. Return webhook URL, events and manual instructions at setup; disclose generated secret once. | Workspace admin or personal owner for their connection. |
| W/git-sync/personal/authorize/ POST and callback | Start scoped OAuth, verify state, save provider identity and encrypted grant, return to Profile → Connections. Support refresh, revoke and reconnect. | Active member managing own grant. |
| P/git-sync/repositories/ GET | Require connection_id, optional query/cursor; paged external ID, name, web URL, default branch, visibility and next cursor. Cap provider traversal at 5,000. | Project admin with workspace membership. |
| P/git-sync/links/ GET, POST; detail DELETE | POST {connection_id, external_repository_id}; resolve through credential and validate host ownership. Return link ID, repository metadata, connection ID and status. Repeated identical create returns existing link. Different active credential returns conflict. | Project admin. |
| W/git-sync/settings/ and P/git-sync/automation/ GET, PATCH | Workspace summary toggle and new-link defaults; project mapping of branch_created, opened, ready, merged, closed to state ID or explicit null. Reject foreign-project state. | Respective admins. |
| I/development/ GET | Branches, requests and newest 20 commits with safe provider links. Include request title, author, lifecycle, draft flag and CI (unknown/pending/passed/failed/cancelled). Support include_drafts, default false. | Existing item read policy including eligible guests. |
| I/development/branches/ and drafts/ POST | Selected link ID (implicit when unique), item branch for draft. Return confirmed artifact identity and URL; report branch collision or failed provider operation. | Existing item edit policy and active project link. |
| W/git-sync/deliveries/ GET, detail GET, detail/replay/ POST; P/git-sync/log/ GET | Cursor by time/ID, filter connection, outcome and repository. Return scoped entries per data model; replay returns delivery ID and queued status. | Workspace admin inspects and replays; project admin inspects link-specific log only. |

Public v1 adds GET `/api/v1/workspaces/{slug}/projects/{project_id}/work-items/{issue_id}/development/` and GET/POST `/api/v1/workspaces/{slug}/projects/{project_id}/git-sync/links/`. Use existing X-API-Key authentication, pagination and throttling; delegate to the same read and link policies. Document DRF serializers and examples in the generated v1 schema. Return 201 on creation, 200 on read or identical link, 204 on removal, 400 on invalid input, 401 for absent/invalid authentication, 403 for insufficient role, 404 for inaccessible objects, 409 on conflict. Surface provider refusal, rate-limit retry time and unavailable/reauthorization status with sanitized details.

## Inbound and outbound provider interface

Accept POST at a shared hosted GitHub path and opaque per-connection GHES/GitLab paths. Verify raw GitHub bytes with the registered webhook secret and X-Hub-Signature-256, or compare GitLab's connection token in constant time. Bind authenticated source, installation/group and target repository to authorized subscriptions before creating receipts. Reject unknown source or invalid credentials with 401. Ignore verified irrelevant events. Require stable provider delivery identifiers (GitHub X-GitHub-Delivery, GitLab webhook-id or Idempotency-Key on supported hosts); flag missing identity as unsupported at setup. Return 202 after durable acceptance within one second, including duplicates, and retryable 503 on storage failure.

Adapters expose version and account/group/installation tests, paginated repository search, hook setup, normalized ref/push, PR/MR lifecycle and check/pipeline updates, branch creation, draft creation and summary lookup/create/edit. Normalize fork requests against the target. Use GitHub refs/pulls/issue comments and GitLab branches/merge requests/notes. Create branches from a resolved default head and drafts targeting its default branch. Reconcile an uncertain write against provider state before displaying success or sending another write.

## Browser surfaces

Instance admin configures provider apps. Workspace settings expose connection status, summary audience, defaults, migration status and replay. Profile manages personal authorizations. Project settings provide connection-filtered search, links, mappings and scoped diagnostics. Hide settings from guests. The Development panel supports Show drafts and opens provider URLs. Editors get one-click actions when one link qualifies and a link chooser otherwise. Render remote text as escaped text, including the diagnostic preview. Display a read-only migration banner on the legacy surface through 1.16.
