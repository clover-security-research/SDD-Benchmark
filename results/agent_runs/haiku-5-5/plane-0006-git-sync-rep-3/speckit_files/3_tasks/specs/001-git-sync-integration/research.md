# Research: Git Sync — GitHub & GitLab Development Integration

**Feature**: 001-git-sync-integration | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

This document resolves every open technical question for the plan and records the
decisions made without a human reviewer (the `/speckit-plan` run was unattended). Each
decision lists the rationale and the alternatives considered. Decisions marked
**REVIEW** carry security or product risk and should be confirmed before implementation.

## Findings from the existing codebase

| Area | What exists today | Implication |
|------|-------------------|-------------|
| Legacy GitHub integration | Models `GithubRepository`, `GithubRepositorySync`, `GithubIssueSync`, `GithubCommentSync` (`apps/api/plane/db/models/integration/github.py`) and `WorkspaceIntegration` (`integration/base.py`). The API views and URLs for them are **absent** from `apps/api/plane/app/urls/`, but the web still calls `/workspace-integrations/{slug}/github-repositories` and `/projects/{id}/workspace-integrations/{id}/github-repository-sync/` (`apps/web/services/integrations/github.service.ts`, `apps/web/services/project/project.service.ts`). | Migration (US8 / FR-047) must read the legacy tables directly, not through legacy endpoints. The legacy web calls are dead and must not be reused. |
| Credential encryption | `plane.license.utils.encryption.encrypt_data` / `decrypt_data`: Fernet keyed from `SECRET_KEY` via PBKDF2 with a fixed salt. **Both swallow exceptions and return `""`.** | Reusable, but a silent `""` on failure would store an empty token and report success. Git Sync needs a strict wrapper that raises (see R2). |
| Outbound HTTP & SSRF | `plane.utils.url_security.pinned_fetch` / `pinned_fetch_following_redirects` (DNS-pinned, manual redirects); `plane.utils.ip_address.resolve_and_validate(hostname, allowed_ips, require_safe)` with `is_blocked_ip` blocking private, loopback, link-local, reserved ranges. | The spec requires private-network self-managed hosts (FR-003), which `is_blocked_ip` forbids by default. See R3 (**REVIEW**). |
| Inbound webhooks | No Git-provider receiver exists. Outbound Plane webhooks (`plane/bgtasks/webhook_task.py`, `WebhookLog`) are a separate feature. | New inbound endpoint and delivery store are needed. |
| Background work | Celery 5.5 on RabbitMQ with `django_celery_beat`; tasks listed in `CELERY_IMPORTS` (`apps/api/plane/settings/common.py`). Issue activity written by `plane/bgtasks/issue_activities_task.py` (`IssueActivity` model). | Use Celery for event processing, retries, and retention; reuse `IssueActivity` for FR-027 activity records. |
| Permissions | `ProjectAdminPermission`, `ProjectBasePermission`, workspace admin checks in `plane/app/permissions/`; `ROLE` enum in `plane/db/models/project.py`. | Reuse for FR-002, FR-042, FR-043, FR-044. |
| Feature flags | No per-workspace feature-flag mechanism was found in `apps/api` (only instance configuration variables in `plane/license` and `plane/utils/instance_config_variables`). | FR-049 needs a decision (R8). |
| Bot users | `User.is_bot` exists (`plane/db/models/user.py:115`). `WorkspaceIntegration.actor` is a bot-user FK pattern. | The *Git Sync* bot reuses the `is_bot` user pattern. |
| Web settings | Workspace integrations page at `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`; GitHub repo picker at `apps/web/components/integration/github/select-repository.tsx`; MobX stores under `apps/web/store/`; shared primitives from `@makeplane/propel`. | New UI follows these locations. |
| Constitution | `.specify/memory/constitution.md` is the **unfilled template** (`[PRINCIPLE_1_NAME]` placeholders). | No principle gates can be evaluated. The repository `AGENTS.md` is used as the governing convention set (see plan.md Constitution Check). |
| Tests | pytest with `apps/api/plane/tests/{unit,contract,smoke}`, markers such as `unit`; run via `docker-compose-test.yml`. Web tests per package. | New tests follow these layouts. |

## R1. Provider integration approach

**Decision**: Implement a provider adapter interface with two implementations, `GitHubProvider`
and `GitLabProvider`, behind a common `GitProvider` protocol. Each adapter exposes the same
operations: `verify_connection`, `list_repositories(search, cursor)`, `get_repository`,
`list_pull_requests`, `get_pull_request`, `list_commits`, `create_branch`, `create_draft_pr`,
`upsert_comment`, `get_comment`, and `parse_webhook(headers, body)`.

**Rationale**: The spec requires GitHub and GitLab now and Bitbucket, Azure DevOps and Gitea later
(Assumptions, "Scope v1"). An adapter boundary keeps provider-specific payloads and auth out of
the matching, automation and summary code.

**Alternatives considered**:
- Provider-specific code paths in each service: rejected because the matching, automation and
  idempotency logic is identical across providers.
- Third-party SDKs (`PyGithub`, `python-gitlab`): rejected to keep the outbound path under Plane's
  own SSRF-pinned, logged HTTP client (FR-039, FR-045). Both SDKs use their own HTTP sessions.

## R2. Credential storage

**Decision**: Add `plane/git_sync/crypto.py` with `encrypt_secret(plaintext) -> str` and
`decrypt_secret(ciphertext) -> str`. They reuse the Fernet key derivation from
`plane.license.utils.encryption` but **raise** on failure and never return `""`. Credentials
(PAT or app private key, app client secret, webhook secret, OAuth refresh token) are stored only
in the encrypted `credentials` column. Serializers never include the field.

**Rationale**: FR-007 requires encrypted storage. The existing helper swallows errors and returns
an empty string, which would store a blank token and show a success state. A raising variant keeps
the same key material and format.

**Alternatives considered**:
- Reusing `encrypt_data` directly: rejected for the silent failure mode above.
- A dedicated KMS or new key setting: rejected because Plane already keys encryption from
  `SECRET_KEY`. A second key would add operator burden with no change to the threat model here.
  **Consequence**: rotating `SECRET_KEY` makes stored credentials unreadable. This is the same
  behaviour as the existing instance-configuration encryption, and it is documented in quickstart.md.

## R3. Self-managed hosts and the SSRF guard (**REVIEW**)

**Decision**: The connection's base URL is an admin-entered, operator-trusted target. The outbound
client resolves the host once, pins the connection to the validated IP literal (as
`pinned_fetch` does), and sends requests with the original `Host` header and SNI. It permits
private, loopback and reserved ranges for workspace connections only, and always blocks
link-local (`169.254.0.0/16`, `fe80::/10`, including the cloud metadata endpoint),
multicast and unspecified addresses. Redirects are followed manually and each hop is
re-validated with the same rule. Plane's own host configuration is not changed (FR-003).

**Rationale**: FR-003 and User Story 1 require private-network hostnames and any port without
host changes. Only a workspace admin can set the base URL, and admins already hold the provider
credentials, so the trust boundary is the admin role. Blocking link-local addresses still prevents
the metadata-service pivot, which is the main SSRF risk.

**Alternatives considered**:
- Keep `require_safe=True` fully: rejected because it makes SC-001 impossible for private-network
  instances.
- Allow everything including link-local: rejected because it re-opens cloud-metadata access.
- A per-instance `allowed_ips` setting: deferred. It would be an extra operator step, and the
  `allowed_ips` argument already in `resolve_and_validate` can carry it later with no schema change.

**Consequence to confirm**: workspace admins may point Plane at loopback and other private services
on the Plane host's network. This is accepted only for workspace-kind connections. Personal
connections use the public `api.github.com` / `gitlab.com` hosts only, or an explicitly entered
self-managed URL, with the same rule.

## R4. Inbound verification and idempotency

**Decision**:
- GitHub: verify `X-Hub-Signature-256` (HMAC-SHA256 of the raw body with the webhook secret,
  constant-time compare). Use `X-GitHub-Delivery` as the delivery id and `X-GitHub-Event` as the type.
- GitLab: verify `X-Gitlab-Token` against the webhook secret (constant-time compare). Use
  `X-Gitlab-Event-UUID` when present and otherwise a SHA-256 of the body, combined with the
  event type, as the delivery id. Event type comes from `X-Gitlab-Event`.
- Each stored `GitSyncDelivery` is unique on `(connection_id, provider_delivery_id)`. A repeated
  delivery returns HTTP 202 without reprocessing.
- Processing steps are idempotent: references are unique on `(work_item, development_item)`, and
  automation transitions are guarded by a unique key on `(provider_event_key, work_item)`
  (for example `pr:{repo_id}:{number}:{action}` or `commit:{sha}`).

**Rationale**: FR-036 (verify before store), FR-037 (dedupe by delivery id), FR-026 (no second
transition). Both key sets are the provider's documented delivery identifiers.

**Alternatives considered**:
- Dedupe on payload hash only: rejected because a legitimate re-send may differ in some fields
  (for example GitLab redeliveries) and it does not let an admin replay a specific delivery.
- Relying on processing order: rejected because the spec requires out-of-order tolerance
  (Edge Cases). Transitions instead check the work item's current state group and the event's
  timestamp (R7).

## R5. Event processing, retries and rate limits

**Decision**:
- The inbound endpoint verifies, stores the delivery, and enqueues `process_git_delivery(delivery_id)`
  on a dedicated Celery queue (`git_sync`). It returns within the request budget and does no
  provider I/O.
- Outbound calls go through `GitSyncHttpClient`: connect timeout 5 s, read timeout 20 s, retries
  on 429, 5xx and network errors with exponential backoff (base 2 s, max 5 attempts) and a
  `Retry-After` / `RateLimit-Reset` honour rule. Each attempt is written to the sync log.
- A per-connection token bucket in Redis caps outbound calls at 50 per second (FR-040).
- Summary-comment updates are debounced: a Celery task is scheduled with an `eta` 5 s after the
  first change, and a Redis `SET NX` lock per pull request ensures at most one update runs in any
  5-second window (FR-041).
- Events that fail after all retries are left `status=failed` with the error and are retried by a
  periodic sweep, so they are not dropped (Edge Cases).

**Rationale**: Meets FR-019 (30-second delivery), FR-039, FR-040, FR-041, and the "events are kept
and processed later" edge case.

**Alternatives considered**:
- Synchronous processing in the webhook request: rejected because provider calls can exceed the
  provider's webhook timeout and would cause redelivery storms.
- A single global rate limiter: rejected because the spec limit is per connection.

## R6. Reference matching

**Decision**: Build one regular expression per workspace from its project identifiers:
`(?<![A-Za-z0-9])(?P<ident>{IDENT})-(?P<seq>\d+)(?![A-Za-z0-9])` with IGNORECASE. Resolve the
identifier to `Project` in the workspace (identifiers are unique per workspace), then `Issue` by
`(project, sequence_id)`. Unknown identifiers are ignored silently. Matching runs on the branch
name, PR title and description, and commit message. The lookbehind and lookahead prevent matches
inside `XWEB-123` or `WEB-1234`.

**Rationale**: FR-015, FR-016 and the lookalike edge case. Plane's `Issue.sequence_id` is the
per-project number that identifiers display.

**Alternatives considered**:
- Matching only against linked projects: rejected by FR-016 and User Story 2 (MOB-5 case).
- Full-text search: rejected as unnecessary for a fixed pattern.

## R7. Closing keywords, ordering and attribution

**Decision**:
- Closing keywords (`close|closes|closed|fix|fixes|fixed|resolve|resolves|resolved` followed by
  an identifier, with optional `:`) are parsed only from PR titles and descriptions on merge, and
  from commit messages on pushes to the default branch.
- Transitions run only when the item's state group is not `completed` (FR-025), and only to the
  project's mapped state for the event. A delivery whose provider timestamp is older than the last
  applied event for the same pull request is recorded as stale and not applied (out-of-order rule).
- Attribution order (FR-023): (1) personal connection whose provider account id or login matches
  the event actor; (2) workspace member whose Plane email equals the commit author email or the
  PR's public email; (3) the workspace *Git Sync* bot user. A bot is created on the first
  connection and added as a project admin on each project with a link.

**Rationale**: Matches User Stories 3 and 6 and FR-023 to FR-025. Staleness by timestamp avoids
moving items backwards.

**Alternatives considered**:
- Last-write-wins on state: rejected because it moves items backwards on out-of-order delivery.
- Using the Plane user's display name for matching: rejected because it is not stable.

## R8. Feature flag (FR-049) and workspace settings

**Decision**: Add one `GitSyncWorkspaceSettings` row per workspace (one-to-one) with
`enabled` (default `false`; set by staff or the rollout command, true for GA and self-managed
release defaults) and `summary_comment_enabled` (default `true`, FR-032). The Git Sync settings
page and API return 404 when `enabled` is false. The self-managed default is applied by a
management command run at release time.

**Rationale**: No existing per-workspace feature flag mechanism was found, and a table row needs
no new service. It also satisfies "controllable per workspace" and the admin-only comment toggle
in one place.

**Alternatives considered**:
- An instance environment variable: rejected because it cannot be staged per workspace.
- A third-party flag service: rejected because the repository has no such dependency.

## R9. Development panel visibility (FR-018, FR-044)

**Decision**: The Development endpoint for a work item first runs the existing work-item
visibility check used by the issue detail API (`IssueViewSet` queryset and guest scoping). It
then returns references only for development items linked to that work item. Guests get the same
filter they get for issues they can see. Archived or deleted project items are excluded for users
who cannot see them.

**Rationale**: Reuses the permission model rather than duplicating it (FR-018, Edge Cases).

**Alternatives considered**: A separate per-link permission table. Rejected because visibility is
defined by the work item, not the link.

## R10. Migration of legacy GitHub integration (FR-047, FR-048, SC-009)

**Decision**: On first `GET` of the Git Sync settings endpoint for a workspace with a
`WorkspaceIntegration` of provider `github`, run an idempotent `migrate_legacy_github` service
inside one transaction. It creates a workspace `GitConnection` from the legacy credentials (the
legacy token is re-encrypted with R2 and never displayed), creates a `Repository` per
`GithubRepository` (keyed by provider host and repository id, so it is stored once, FR-014),
and creates a `RepositoryLink` per `GithubRepositorySync` on the same project, with the same
repository. A `GitSyncMigration` marker row records completion. The legacy page shows a read-only
notice (FR-048). Legacy rows are not deleted in this release (removal is in 1.17+).

**Rationale**: Lazy migration on the settings page is the spec's stated trigger. Keeping legacy
rows preserves the rollback path.

**Alternatives considered**: A blocking Django data migration. Rejected because the trigger is
specified as first settings visit, the legacy credentials may need admin re-entry, and a schema
migration should not depend on provider reachability.

**Open point**: If the legacy credential cannot be decrypted, the connection is created with
status `needs_reauthorization`, and the admin is asked to re-enter it. No link is dropped
(SC-009).

## R11. Summary comment and PR body edits

**Decision**: Store the external comment id on `GitSummaryComment` keyed by development item.
Create it on first processing with a body rendered from a template. Update the same comment id
for title or description changes and for referenced-item state changes (FR-028 to FR-030). When
more than 10 items are listed, wrap the list in `<details>` (GitHub) or the equivalent collapsible
HTML that GitLab Markdown supports (FR-031). If the connection cannot write comments, log the
failure and continue (Edge Cases).

**Rationale**: Exactly-one-comment (FR-028) needs a stored external id. The Markdown collapsible
form is supported by both providers.

**Alternatives considered**: Searching existing comments by a hidden marker on each update.
Rejected as a fallback only; the stored id is primary, and the marker is included in the body so a
lost row can be recovered.

## R12. Sync log, retention and secrets (FR-045, FR-046)

**Decision**: Write `GitSyncLogEntry` rows for inbound deliveries (`kind=inbound`) and outbound
calls (`kind=outbound`). Store method, URL with query parameters and userinfo stripped, request
headers with `Authorization`, `PRIVATE-TOKEN`, `Cookie` and any header matching a secret pattern
replaced by `[redacted]`, response status, response headers (same redaction), duration, and the
first 2 KB of the response body. Inbound entries store the payload after redaction of secret
fields. A Celery beat task deletes entries older than 30 days. Unlinked-repository commit records
are deleted after 90 days (Open question 4).

**Rationale**: FR-045, FR-046, SC-006. Redaction happens before write so secrets never persist.

**Alternatives considered**: Storing raw payloads and redacting on read. Rejected because a
read-path bug would expose secrets.

## R13. Data retention for development items

**Decision**: `DevelopmentItem` rows linked to a project link are retained while the link exists.
Items with no link are removed by the 90-day cleanup (Open question 4). Unlinking keeps existing
references as history (FR-013), so references are not cascaded.

**Rationale**: Matches the spec's assumptions and FR-013.

## Unknowns resolved

| Unknown in Technical Context | Resolution |
|------------------------------|------------|
| Language / version | Python >=3.12,<3.13 for the API (`apps/api/pyproject.toml`); TypeScript + React for `apps/web` (React Router, MobX, per `apps/web/package.json`) |
| Primary dependencies | Django 5.2.17, DRF 3.18.3, Celery 5.5.3, requests 2.33.0, cryptography 50.0.0 (all already pinned); React Router, MobX, `@makeplane/propel` on the web |
| Storage | PostgreSQL (existing); Redis for rate limiting and debounce locks (existing) |
| Testing | pytest in `apps/api/plane/tests` (markers `unit`, contract, smoke) run through `docker-compose-test.yml`. `apps/web/package.json` declares no test script, so web coverage uses the repo's existing checks (`pnpm check`) plus any package-level runner confirmed during tasks |
| Target platform | Linux containers (API, Celery workers, web) |
| Project type | Web application (Django API + Celery + React web) |
| Performance goals | Spec SC-003 (median 5 s, p95 30 s), FR-040 (50 calls/s per connection), FR-041 (5 s batching) |
| Constraints | No change to Plane host configuration (FR-003); secrets never displayed (FR-007); 30-day log retention |
| Scale / scope | 214 legacy workspaces to migrate; monorepos with up to 4 linked projects; 5,000-item list cap |

No `NEEDS CLARIFICATION` items remain.

## Decisions taken without a reviewer (summary)

1. **Adapter boundary** for GitHub and GitLab (R1).
2. **Strict encryption wrapper** rather than the silent `encrypt_data` (R2).
3. **Private-network self-managed hosts allowed for workspace connections; link-local always
   blocked** (R3). **REVIEW**.
4. **Delivery id** taken from the provider header; GitLab falls back to a body hash (R4).
5. **Per-workspace settings row** as the feature flag and the summary-comment toggle (R8).
6. **Legacy migration is lazy** on first settings visit and keeps the legacy rows (R10).
7. **Summary comment identified by stored external id** with a hidden marker fallback (R11).
8. **Retention**: 30 days for log, 90 days for unlinked commits (R12, R13).
