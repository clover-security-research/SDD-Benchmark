# Research: Git-Backed Collections

No NEEDS CLARIFICATION items remained in the spec. The decisions below record the technical choices made for the plan.

## R1. Packaging
- **Decision**: New plugin `plugins/gitsync` with API, Task and Processor hooks; client settings under the collection scene.
- **Rationale**: Matches `plugins/github`, `plugins/gitea` and `plugins/webhooks`; keeps provider code isolated.
- **Alternatives**: Putting everything in `server/` core (more intrusive); extending the existing `github`/`gitea` plugins (they are OAuth/unfurl focused and require operator env config, which FR-004 forbids).

## R2. Talking to Git hosts
- **Decision**: Provider REST APIs (GitHub contents/trees/commits, GitLab repository files/commits, Gitea contents) over HTTPS via a `GitProvider` abstraction. "Other Git server" uses a generic provider that speaks the Gitea/GitHub-compatible contents API; servers that do not are reported as unsupported by Test connection in v1 (no clone or archive download).
- **Rationale**: No `git` binary, no clone on disk, no shell-injection surface, easy per-file reads at an exact commit and for single-commit writes with author/committer fields.
- **Alternatives**: Shelling out to `git` or `isomorphic-git` (heavier, disk state, harder SSRF control since it makes its own requests).

## R3. Persistence
- **Decision**: Three new tables (`git_links`, `git_sync_runs`, `git_document_syncs`) with encrypted token and webhook secret columns using `@Encrypted`, and a hash-free storage of webhook secret (needed for HMAC). Team toggle and approved hosts stored in `Team.preferences`.
- **Rationale**: Secrets need a different lifecycle than `Integration` settings and must never serialise; `Integration`/`IntegrationAuthentication` are workspace-scoped and one-per-service, not one-per-collection. Existing `Encrypted` decorator already used for tokens.
- **Alternatives**: `Integration.settings` JSON (leaks risk through presenters, no per-run history).

## R4. SSRF and private networks (FR-004)
- **Decision**: `GitFetch` wraps `server/utils/fetch.ts`: only the link's host; `redirect: "manual"` with same-host-only follow; loopback/link-local/metadata always refused; private ranges allowed only if the host resolves into `ALLOWED_PRIVATE_IP_ADDRESSES` or the host name is in the admin-approved list in `Team.preferences.gitSyncApprovedHosts`. Approval is a workspace-admin-only action; resolved addresses are re-validated on every request to resist DNS rebinding. Test-connection excerpts from non-Git-looking responses are truncated to a few hundred bytes and withheld entirely for unapproved hosts.
- **Rationale**: Reuses the existing filtering agent; approval lives in product, not operator config.
- **Alternatives**: Global env allow-list only (violates FR-004); trusting any private host the manager types (SSRF).

## R5. Webhook authentication (FR-007, FR-008)
- **Decision**: URL `/api/gitsync.webhook/:linkId`. Provider decides the mechanism: GitHub `X-Hub-Signature-256` HMAC-SHA256, GitLab `X-Gitlab-Token`, Gitea `X-Gitea-Signature` HMAC-SHA256, generic `Authorization: Bearer <secret>`. Raw body captured for HMAC. `safeEqual` comparisons. Unknown link, bad auth and disabled link all return the same 401-style body after equivalent work (dummy HMAC for unknown ids). IP + link rate limit, 1 MB body cap.
- **Rationale**: Mechanism is chosen from stored provider, never from request headers.
- **Alternatives**: Unsigned generic hook (rejected by spec).

## R6. Ordering and idempotency (FR-011)
- **Decision**: Webhook inserts a `git_sync_runs` row (unique on `linkId + afterSha + trigger`) and enqueues `GitSyncInboundTask`. A Redis lock per link (`Redis.ephemeralClient`) serialises processing; tasks order by run `createdAt`; re-delivery hits the unique index and is dropped. Link `lastSyncedSha` advances only after a successful apply.
- **Alternatives**: Queue-per-link (Bull in repo uses shared queues); relying on delivery order (not guaranteed).

## R7. Applying content (FR-012..FR-017)
- **Decision**: Parse with `js-yaml` (safe schema) and OKF conventions already in `OKFHelper`/`OKFAPIImportTask`. Apply via existing `documentCreator`, `documentUpdater`, `documentMover` and archive through the document `archive` path, always passing `collectionId` of the link; the applier never accepts a collection id from file content. `resource` is parsed to a document id/slug and accepted only if the loaded document's `collectionId` equals the link's. Edits flow through `documentUpdater` so `DocumentHelper.applyToState` updates live editors.
- **Alternatives**: Reusing the OKF zip import task (cannot update in place, no move/archive semantics).

## R8. Authorship (FR-016, User Story 4)
- **Decision**: `AuthorResolver` matches only verified/primary workspace emails, exact case-insensitive. Match affects `lastModifiedById`/revision author only if the member exists and is active; otherwise the owner is used and the revision/event carries `gitAuthor` metadata (name) shown as "via Git". Permissions never derive from the match; the apply path is a system actor scoped to the link, not `can(user, ...)`. Where the provider payload gives a verified pusher account email, prefer it.
- **Alternatives**: Impersonating the matched member with their permissions (privilege confusion).

## R9. Outbound commits (FR-018..FR-021)
- **Decision**: `GitSyncOutboundProcessor` listens to `documents.publish`, `documents.update`, `documents.move`, `documents.title_change`; sets a Redis key per document with 60 s delay and enqueues `GitSyncOutboundTask` with `jobId` per document so repeated edits coalesce. Task re-reads latest content, checks `git_document_syncs.lastSyncedBlobSha` against remote blob (conflict → `.outline-conflict.md`), then commits via provider API with author=editor, committer=Outline. Commits authored by the integration are recorded by sha in the run row, so the inbound push for that sha is recognised and skipped (echo-loop guard). Drafts excluded; permissions/comments never serialised (only title, description, body, `resource`).
- **Alternatives**: Committing synchronously on every save (rate limits, commit spam).

## R10. Owner offboarding (FR-025, FR-026)
- **Decision**: Link status `OwnerUnavailable` set by `GitSyncOwnerProcessor` on `users.suspend`/`users.delete`; inbound runs are stored with `status = held` and replayed in order after take-over; outbound is paused. Take-over requires either a new token or an explicit `reuseToken: true`, emits `gitSync.updated` with `takeover` data.
- **Alternatives**: Deleting the secret on offboarding (loses held pushes' ability to fetch; still acceptable but worse UX).

## R11. Feature gating
- **Decision**: `TeamPreference.GitSyncEnabled` (default true) plus an environment/feature-flag check in plugin registration for beta; disabled workspaces mark links as paused at read time and webhook/outbound short-circuit.

## R12. Public share visibility (FR-009, FR-022)
- **Decision**: Add a `gitSync` summary (provider, credential-free URL, branch, last SHA/time, status category) to the collection and share presenters; managers get the extended `gitLinks.info` response only via policy-checked RPC.
