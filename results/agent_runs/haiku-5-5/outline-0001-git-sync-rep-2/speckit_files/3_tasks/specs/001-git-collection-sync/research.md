# Phase 0 Research: Git-Backed Collections

Every NEEDS CLARIFICATION item from the plan's Technical Context is resolved below. Each decision was taken without a stakeholder, as `/speckit-plan` requires, and each can be revisited by editing this file and the matching spec requirement.

## 1. How the server talks to Git

**Decision**: Use each provider's HTTP API (GitHub REST, GitLab REST, Gitea-compatible REST) through `server/utils/fetch.ts`. No Git client library and no `git` binary.

**Rationale**: The repository has no Git library. The operations needed are small: read a recursive tree, read a blob, read the head commit of a branch, and commit a set of file changes. Gitea's contents API covers the "Other Git server" case (FR-002). GitHub and Gitea expose a multi-file commit or per-file contents endpoints; GitLab exposes a commit endpoint with actions.

**Alternatives considered**:
- `isomorphic-git` or a `git` subprocess. Would need a clone or pack transfer per push, large temp disks for big repositories, and credentials in process arguments. Rejected.
- `octokit` for GitHub only. Would not help GitLab or Gitea and adds a second HTTP style. Rejected.

## 2. How changes are detected (inbound)

**Decision**: For every trigger, the sync diffs the folder's recursive tree at the last synced commit (`lastSyncedCommit`, null on first import) against the tree at the target commit (the push's `after`, or the head of the branch for a generic trigger). Blob SHAs decide changed files; a path present only in the old tree is a removal, and it is confirmed absent at the target before archiving.

**Rationale**:
- It satisfies FR-019: a generic trigger with no file lists still determines changes at the provider.
- It handles force pushes (Edge Cases): the target commit is the one the push names, and the algorithm never needs the old commit to exist, only the stored tree SHA or the last synced commit. If `lastSyncedCommit` is gone, the sync falls back to a full folder diff against the database state (`GitSyncedDocument.lastBlobSha`), which is a superset.
- It satisfies FR-024: an unknown commit (404) records an error and changes nothing.
- The "generic hook lists a file as removed that still exists" edge case is handled because removals are confirmed against the target tree.

**Alternatives considered**:
- Trust file lists in the provider payload. Faster, but generic payloads are unsigned (FR-019), and the GitHub/GitLab payload truncates commit lists for large pushes. Rejected for correctness; the provider compare endpoint may be used later as an optimization.
- Provider compare endpoint only (`before...after`). Fails when `before` no longer exists after a force push. Rejected as the primary path.

**Limits**: The tree listing is requested recursively. GitHub truncates very large trees, so truncated responses fall back to listing the folder path non-recursively, level by level. Providers' per-request page sizes and rate limits are handled by backoff (see section 9).

## 3. Webhook verification and provider recognition

**Decision**: One endpoint per link: `POST /api/gitLinks.webhooks/:webhookKey`.
- GitHub: header `X-GitHub-Event`, signature `X-Hub-Signature-256` (`sha256=` HMAC of the raw body with the link secret), compared with `safeEqual`.
- GitLab: header `X-Gitlab-Event`, secret `X-Gitlab-Token` compared with `safeEqual`.
- Gitea (and Gitea-compatible): header `X-Gitea-Event`, signature `X-Gitea-Signature` (HMAC-SHA256 hex). `X-Gogs-Signature` is accepted for the same scheme.
- Generic: no provider header. Accepted only as a trigger; the payload's `before` and `after` are read for logging only.

A request with a provider header but a failing signature or token is rejected with 401 and changes nothing (FR-018). The raw body is kept for the webhook path (the router change in section 10 makes `.webhooks/:key` use the raw-body parser).

**Rationale**: Matches the schemes each provider documents. `safeEqual` from `server/utils/crypto.ts` is already the repository's constant-time comparison.

**Alternatives considered**: One endpoint per provider. Rejected: the spec requires one address per link (FR-017).

## 4. Serialization of pushes

**Decision**: Each accepted push is stored as a `GitSyncRun` in status `queued` (or `paused` if the owner is inactive, or `ignored` for another branch). A `GitSyncInboundTask` is scheduled for the link with `jobId = link id` so duplicates collapse. The task takes `MutexLock("git-link:<linkId>")`, loads queued runs ordered by `(createdAt, id)` and processes them one by one, marking each `succeeded` or `failed` before the next.

**Rationale**: FR-022 needs strict order per link. Storing runs first makes ordering explicit and survives restarts; a pause keeps pushes in the same queue for takeover (FR-045). The mutex is used because the work calls the provider, which the repository rules say must use `MutexLock`, not a transaction-scoped lock.

**Alternatives considered**: One Bull job per push with concurrency 1 globally. Rejected: it serializes every link in the instance. Bull `group` support is not available in Bull 4.

## 5. Applying files from Git

**Decision**: For each changed file, `gitSyncInbound` parses the OKF file (`okfFile.ts`), then:
1. If the front matter has a `resource` URN for a document in this collection that has a `GitSyncedDocument` row, update that document and move it to the file's location (FR-027).
2. Else if a `GitSyncedDocument` row or an existing document sits at the same path, update it (FR-028, Story 5.3).
3. Else create a document (FR-028).

Duplicate URNs: the second file is treated as new and a warning is recorded (Edge Cases). Parent: the document for `<folder>/index.md` (or `<dir>/<slug>/index.md`) is the parent of documents in that directory; if there is no index, the parent is the collection root (FR-026). Title: front matter `title`, else the first heading, else the file name (FR-025). Writes go through the existing `documentCreator`, `documentUpdater` and `documentMover` commands with a context built from the link owner (authority, FR-036), followed by attribution (section 7). Each file is applied in its own transaction and its result is checkpointed on `GitSyncedDocument.lastBlobSha`, so a retried run does not repeat finished files.

After each applied document is committed, `APIUpdateExtension.notifyUpdate(documentId, actorId)` is called so open editors update live (FR-032). The content hash is stored so the resulting document events do not produce an outbound commit (section 6).

Size limits: the file size cap is `DocumentValidation.maxStateLength`-derived; the tree entry count and aggregate bytes are capped in `limits.ts` while the response is read (repository security rules). Over-limit files are skipped with a warning.

**Alternatives considered**: Reuse `MarkdownAPIImportTask` for the whole folder. Rejected: it cannot update existing documents by identity, move them, or record per-file blob SHAs; it is kept for one-off imports only.

## 6. Applying edits to Git (outbound)

**Decision**: Document lifecycle events (`documents.publish`, `documents.update`, `documents.move`, `documents.archive`, `documents.unarchive`, `documents.restore`, `documents.delete`) for documents in a two-way linked collection are handled by `GitSyncDocumentProcessor`, which schedules `GitSyncOutboundTask` with `jobId = documentId`. The task renders the document with `DocumentHelper.toMarkdown` and `OKFHelper`-style front matter, computes the path from `documentStructure`, and commits:
- A new document receives its URN in front matter on first commit (FR-039).
- A move writes the new path and deletes the old one in the same commit (FR-040, Story 3.3).
- Archive, delete or unarchive removes or re-adds the file (Story 3.4).
- If the rendered content hash equals the stored hash, nothing is committed (echo prevention).

Debounce: the delay is `max(0, lastCommittedAt + 60 s − now)` and `jobId` deduplicates pending work, so at most one commit per document per 60 s (FR-037).

Paths: a leaf document is `<folder>/<slug>.md`; a document with children is `<folder>/<slug>/index.md`; reserved names (`index.md`, `log.md`) get a `-document` suffix. See `contracts/okf-git-file.md`.

**Alternatives considered**: Commit per event without debounce. Rejected (FR-037). Commit on leaving the document. Rejected by the spec's Assumptions (Q3).

## 7. Authorship and attribution

**Decision**: Commit author is the Outline editor (name and email) for outbound commits (FR-038). For inbound changes, the commit author email is matched case-insensitively against the emails of active workspace members (`User.email`; suspended members never match, Edge Cases). A match records the change as that member's revision, "last edited by" and activity (FR-034). No match records the owner as the actor and stores `gitAuthorName` in `Revision.sourceMetadata` with `via: "git"`, so the UI can show "via Git <name>" (FR-035).

Authorization for every inbound write is still the owner's (FR-036); attribution is only metadata. The write passes an explicit attribution object to the command, so the revision's `createdById` and the document's last editor are set accordingly.

**Rationale**: The spec's Assumptions already say matching uses the email only and that matched changes still apply with the owner's authority.

## 8. Ownership, pause and offboarding

**Decision**: `GitLink.ownerId` is the link owner. The link is paused when the owner is suspended or deleted, or is no longer an active member of the team. Pause is computed when a run is processed, not stored, so it cannot go stale. `GitSyncOwnerProcessor` listens to `users.suspend` and `users.delete` and notifies managers of the linked collections. Takeover (`gitLinks.takeover`) sets the owner to the caller (who must be a manager) and schedules the inbound task, which processes the queued and paused runs in order (FR-044, FR-045).

Outbound commits from a paused link are also refused, with a run record of `paused`, so no change is made under the suspended owner's identity (SC-009).

## 9. Provider rate limits and failures

**Decision**: On HTTP 429, or 403 with a rate-limit header, the task reads `Retry-After` or `X-RateLimit-Reset` when present and otherwise uses exponential backoff (starting at 30 s, capped at 30 min). The run is set to `waiting`, and the sync panel shows it (Edge Cases). Other failures record the sanitized request (method, URL without credentials, provider) and the response status and text (truncated, with the token scrubbed), with the run set to `failed` and `GitLink.lastError` set (FR-008, FR-016, SC-007).

**Rationale**: The spec requires backoff rather than failing the run.

## 10. Routes, rate limits and request bodies

**Decision**:
- Management API under `/api/gitLinks.*` (`info`, `create`, `update`, `delete`, `test`, `takeover`, `runs`), in the RPC style used across `server/routes/api`, validated with zod schemas in `schema.ts`, with `authenticate()` and policy checks.
- The webhook route `POST /api/gitLinks.webhooks/:webhookKey` is public, with its own verification. The body parser for `.webhooks` in `server/routes/api/index.ts` currently matches only paths ending in `.webhooks`; the regex changes to `/\.webhooks(\/|$)/` so the raw body is kept for the key path.
- CSRF is not an issue: `verifyCSRFToken` checks only requests that authenticate with cookies (`shouldProtectRequest`), and provider calls carry no cookie.
- Rate limiting: `rateLimiter(RateLimiterStrategy.…)` on the webhook and the test-connection endpoint, registered in `RateLimiter` (FR-023). Test connection is also limited because it makes outbound requests.

**Alternatives considered**: Put the key in a query string. Rejected: query strings are logged more often than path segments.

## 11. Storage of URL and secrets

**Decision**: The repository URL is parsed; `user:password@` credentials are removed and, when no separate token was entered, the embedded password or token becomes the access token. Both the token and the webhook secret use the `@Encrypted` decorator (as `IntegrationAuthentication` does). The stored and displayed URL is `redactRepositoryUrl(url)` from `shared/utils/gitRepositoryUrl.ts`. The token is never returned; `GitLink` presents `hasAccessToken: boolean` only (FR-003 to FR-005, SC-011).

**Alternatives considered**: Store the URL as entered (the PRD). Rejected by the spec (FR-005).

## 12. Private-network hosts

**Decision**: Provider requests from a link are made with `fetch(…, { allowPrivateIPAddress: true })`, which the existing helper supports and which `server/utils/oauth.ts` already uses for self-hosted OIDC. Only `https://` hosts are accepted. Redirects are followed only to the same host. Responses are size-limited. The security review required by the spec's Assumptions is a release gate.

**Rationale**: FR-009 and SC-010 require it without operator configuration.

## 13. Public share visibility

**Decision**: The badge summary (`repositoryUrl` without credentials, `branch`, `lastSyncedCommit`, `lastSyncedAt`, `openInGitUrl`) is added to the public collection presentation. The webhook URL, the sync panel data and error details are presented only when the request is signed-in and the actor can read the collection (FR-014, FR-015). This is enforced in presenters, not in the client.

## 14. Live editing for Git-applied changes and read-only links

**Decision**: Git-applied content is written as new revisions (FR-033) and pushed to open editors via `APIUpdateExtension.notifyUpdate`, the same path the API uses today. For `git_only` collections, `policies/document.ts` denies `updateDocument`, and `AuthenticationExtension` rejects collaboration edit connections, so the document is read-only in Outline (FR-042). No commit is made from Outline for these documents.

## 15. Activity, retention and background work

**Decision**: Link create, update, delete and takeover write `Event`s (FR-048). Each run records link, commit, files changed, skipped files, warnings, errors, duration and outcome. First import is a run with `trigger: first_import` and is batched by `GitSyncInboundTask`, which reschedules itself with a cursor stored in run progress, so it never blocks other work. A `CronTask` (`CleanupOldGitSyncRunsTask`) removes runs older than 90 days.

## 16. Workspace control and beta flag

**Decision**: `TeamPreference.GitSync` (default `true`, via `TeamPreferenceDefaults`) is the workspace switch (FR-047). When it is off, inbound runs are rejected at the webhook with no change, and outbound and inbound tasks no-op with a run record of `disabled`. An environment flag `GIT_SYNC_ENABLED` (default `true`) lets operators disable the feature for a deployment during the design-partner beta (PRD §9).

## 17. Known gaps carried into tasks

- GitLab committer name (section Complexity Tracking in plan.md). Needs a spec decision.
- Outbound images. Attachment links in exported Markdown are written as the instance's stable attachment redirect URLs; images are not committed to the repository in v1. This is a decision for the spec's out-of-scope list to confirm.
- Conflict copies are skipped by inbound sync, so they are not imported as documents.
