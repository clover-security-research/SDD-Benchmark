# Git Sync Interface Contracts

Routes below are proposed. Mount the app paths under `/api` and public paths under `/api/v1`. Use Plane's existing authentication, serializers, pagination envelope and error conventions.

## App API

| Method and route | Request and response | Authorization |
|---|---|---|
| GET `/workspaces/{slug}/git-sync/connections/` | Safe metadata including provider, scope, account, URL, connected-by and health | Workspace member |
| POST same route and PATCH/DELETE `…/connections/{id}/` | Create/update connection or revoke it. Accept credentials only in writes. Return safe metadata and one-time webhook secret on creation where applicable | Workspace admin for workspace connections. Personal owners manage their own through profile controls |
| POST `…/git-sync/connection-tests/` | New settings or authorized saved connection. Return version and group/installation results independently, with status, duration and sanitized preview up to 2 KB or diagnostic | Workspace admin for workspace settings, owner for personal settings |
| POST `…/connections/{id}/rotate-webhook-secret/` | Return replacement secret once and setup URL | Connection manager |
| GET `…/connections/{id}/repositories/?search=…` | Return accessible repositories, pagination and refinement indicator if scan limit is reached | Project admins with an eligible workspace connection and project context |
| GET/POST `…/projects/{project_id}/git-sync/repository-links/` and DELETE `…/repository-links/{link_id}/` | List links, link by connection and immutable provider repository ID, or disable link. Repeated creation returns existing link | Project admin |
| GET/PATCH `…/git-sync/settings/` and `…/projects/{project_id}/git-sync/settings/` | Workspace summary toggle and defaults or project overrides. Authorized workspace settings initialization triggers migration | Respective workspace or project admin |
| GET `…/projects/{project_id}/issues/{issue_id}/development/` | Branches, PR/MRs, latest 20 commits and permitted legacy history | Issue viewer including entitled guest |
| POST `…/issues/{issue_id}/development/branches/` and `…/development/drafts/` | Selected link ID, idempotency key and existing source branch for draft. Return provider identity and URL | Work item editor under existing issue permissions |
| GET `…/git-sync/logs/` and POST `…/logs/{delivery_id}/replay/` | Workspace or project scope, sanitized diagnostics, queued replay and subsequent outcome | Admin of requested scope |

Branch and draft actions use the link's connection and verified default branch. Generate the branch from the work item identifier and title slug. Open the draft with the identifier in the title. Return a conflict for an unrelated branch collision, a currently ineligible draft source, or an idempotency key reused with changed input. Use actionable repair outcomes when provider credentials or access fail.

Personal OAuth starts from the profile with a workspace selection and returns through a provider callback that binds the session, workspace and owner. Instance admins manage the shared GitHub App and personal OAuth credentials through instance settings. OAuth callback configuration and client secrets are instance-managed.

## Public API v1

| Method and route | Contract |
|---|---|
| GET `/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/development/` | Same issue visibility and authorized Development response as the app API |
| GET/POST `/workspaces/{slug}/projects/{project_id}/git-sync/repository-links/` | List tenant-scoped links. Create with connection ID and provider repository ID, requiring project admin access and applicable v1 token permissions |

A Development entry carries kind, provider identity and source URL, display name or title, author and timestamp. Review entries also carry draft, review state and CI state. Link responses include repository and safe connection metadata. Use opaque local IDs for selection. Apply consistent unauthorized, hidden-resource and validation responses through existing API conventions.

## Provider ingress

- POST `/api/git-sync/webhooks/github/` receives shared GitHub.com App deliveries. Verify the provider signature on the original body and resolve the installation.
- POST `/api/git-sync/webhooks/{provider}/{connection_id}/` receives GHES and GitLab deliveries using the connection's webhook secret and provider-specific authentication.
- Authenticate and check provider context before durable acceptance. Return an empty successful response for valid accepted and duplicate deliveries within one second. Reject invalid authentication before queueing. A storage failure returns a retryable server error.
- Normalize branch creation, review open/edit/draft/ready/merge/close, push and CI events into typed worker inputs with provider identities, occurrence time, actor and source links. Unrecognized authenticated events are recorded as skipped.
- Safe log projections contain delivery ID, event type, repository, outcome, sanitized errors and payload fields. Outbound rows contain method, sanitized destination and headers, status, duration and up to 2 KB of sanitized response. Replay uses retained authenticated input and the caller's scoped link eligibility.

## UI behavior

Workspace settings provide connection health, test results, webhook instructions, defaults, summaries and workspace diagnostics. Project settings expose the repository picker, explicit unlink, workflow overrides and project-scoped replay. Profile connections identify authorization ownership and offer revoke or repair. The Development panel follows issue visibility and uses provider deep links. Expose repository selection and pending, success, conflict and repair states for editor actions. Show a legacy read-only view during the transition.
