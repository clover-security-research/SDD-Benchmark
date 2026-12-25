# Research: Git-Backed Collections

**Feature**: `001-git-collection-sync` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

This document resolves every open technical choice in the plan. No `NEEDS CLARIFICATION` markers remain. Each decision lists the alternatives that were rejected. The repository was inspected directly, so these findings reflect the current checkout.

## R1: Git transport and client library

- **Decision**: Add `isomorphic-git` as a server dependency and use its smart-HTTP transport (`clone`/`fetch`/`push`, tree reads, and commit creation) with a custom `http` client that delegates to `server/utils/fetch.ts`.
- **Rationale**: It is pure JavaScript, so no `git` binary has to exist in the production image. Routing its HTTP through `server/utils/fetch.ts` reuses the existing request-filtering agent, timeouts and user agent. Access tokens go into the HTTP `Authorization` header, never into argv or a URL that gets logged.
- **Alternatives considered**:
  - *Shell out to system `git`*: faster on large repositories and supports LFS. Rejected because the image may not ship `git`, tokens would have to travel through `GIT_ASKPASS` or URLs, and it bypasses the SSRF-aware HTTP path. Revisit if large-repository performance becomes a problem.
  - *Provider REST APIs (GitHub Contents, GitLab Repository, Gitea)*: simpler for single-file operations. Rejected because FR-001 and the Edge Cases require "another Git server", and a single generic git protocol path avoids three divergent code paths.

## R2: Reaching private-network Git servers (FR-005, SC-010)

- **Decision**: Git HTTP requests for a link use the existing request-filtering agent with `allowPrivateIPAddress: true`, and keep `allowMetaIPAddress: false` (cloud metadata and `0.0.0.0` stay blocked). `ALLOWED_PRIVATE_IP_ADDRESSES` is not required. The host of the link URL is the only host contacted for that link.
- **Rationale**: FR-005 requires that a self-hosted server on a private network can be linked with no operator change. The default SSRF filter blocks RFC1918 addresses, so the link path must opt in. Only collection managers can set the URL (FR-035), and the URL is recorded in the sync panel, so the opt-in is bounded to a trusted, auditable role.
- **Alternatives considered**:
  - *Require `ALLOWED_PRIVATE_IP_ADDRESSES`*: rejected because it violates FR-005 and SC-010.
  - *Allow everything including metadata addresses*: rejected as unsafe.
- **Risk**: This widens SSRF reach for managers. It needs explicit security-review sign-off and is recorded in `quickstart.md` as a check.

**Security review** (T093, 2026-12-24)

- **Metadata addresses.** The first implementation did not block link-local addresses. `allowPrivateIPAddress: true` admits every non-public range, and `allowMetaIPAddress: false` only refuses `0.0.0.0`, so `169.254.169.254` (cloud metadata) was reachable from a manager-set URL. Fixed: `BlockedGitAddressRanges` in `server/utils/git/client.ts` (`169.254.0.0/16`, `fe80::/10`, `fd00:ec2::/32`, `100.100.100.200/32`) is passed as `denyIPAddressList` through `server/utils/fetch.ts` into the request filter. Covered by unit tests of the sender arguments and of `validateIPAddress`. Not exercised end to end, because the test transport intercepts requests before the filter runs.
- **Manager-only URL.** Create, update, test connection, token rotation, take over and delete all require `manageGitLink`, and the read path never returns credentials. Verified in `server/routes/api/collectionGitLinks/collectionGitLinks.ts`.
- **Recorded host.** The sync panel and `info` show the repository URL with credentials removed, so the host that is contacted is visible to readers of the collection.
- **Residual risk.** Loopback and RFC1918 hosts stay reachable by design (FR-005), so a manager can probe internal services. A probe can learn the HTTP status and a redacted message of at most 500 characters. Git response bodies are streamed to isomorphic-git and capped at 1 GB by `MaxGitResponseBytes`, which is large for a probe and should be lowered before release. Redirects are filtered per hop through the per-URL agent. DNS results are validated by the request filter, which covers DNS rebinding.
- **Maintainer sign-off:** [pending, name and date]

## R3: Durable, ordered processing of pushes (FR-017, Story 9)

- **Decision**: Every accepted push is first written as a `GitSyncRun` row with `status = queued` and a per-link monotonically increasing `sequence`, in the same request before responding. A single per-link worker task drains queued runs in `sequence` order under a per-link lock (`Redis.ephemeralClient`, with extension and release). Queued runs remain queued while the workspace toggle is off.
- **Rationale**: Postgres storage survives restarts and satisfies "none may be dropped while the link is active". Ordering by `sequence` satisfies FR-017 and Story 2 scenario 6. The lock only serializes workers and is safe to lose, because the durable state is in Postgres.
- **Alternatives considered**:
  - *Bull job per push with concurrency 1*: Bull offers no per-key ordering across separate jobs, and the queued state would be hard to show in the sync panel. Rejected.
  - *Process inline in the HTTP request*: exceeds the 15-second median and blocks the webhook sender. Rejected.

## R4: Idempotency and self-triggered pushes

- **Decision**: Webhook deliveries are de-duplicated by `(linkId, deliveryId)` where the provider supplies one (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Gitea-Delivery`), otherwise by `(linkId, afterCommit)` for the same range. Commits that Outline itself created are recorded on the `GitSyncRun` and skipped when they come back through a webhook, so Outline's own commits do not loop.
- **Rationale**: Covers the "same webhook delivery arrives twice" edge case and prevents the outbound-to-inbound echo that would otherwise re-apply Outline's changes.
- **Alternatives considered**: relying only on content comparison. Rejected because it cannot distinguish a genuine no-op push from a replay.

## R5: Verifying provider signatures and generic requests (FR-012 to FR-014)

- **Decision**: Provider is detected from headers. GitHub: `X-Hub-Signature-256` (HMAC-SHA256 of the raw body, `sha256=` prefix). GitLab: `X-Gitlab-Token` compared in constant time with the stored secret. Gitea: `X-Gitea-Signature` (HMAC-SHA256 hex of the raw body, with `X-Gogs-Signature` accepted as an alias). A request with no provider header is treated as generic. Generic requests are accepted, and every claimed commit is verified against the linked branch with the repository before anything is applied.
- **Rationale**: Matches the providers' own schemes. Verification uses `crypto.timingSafeEqual` and needs the raw request body, so the route must read raw bytes before JSON parsing. The existing `validateWebhook` in the GitHub plugin is a reference, but its raw-body handling must be confirmed in the implementation task.
- **Alternatives considered**: one shared secret for all providers, which would not match the providers' real signing schemes. Rejected.

## R6: Front matter and resource identifiers

- **Decision**: Parse optional YAML front matter with `js-yaml` (already a dependency). The identifier key is `outline_id` and holds the document UUID. On the first commit of a new document, Outline writes `outline_id` into the front matter (FR-028).
- **Rationale**: Reuses an existing dependency and keeps the key readable in plain Git. A UUID cannot be guessed, and identity is also checked against the collection (FR-020, FR-021).
- **Alternatives considered**: a hidden sidecar file, which is harder to review in pull requests. Rejected.

## R7: Markdown conversion

- **Decision**: Git to Outline reuses the existing import path (`server/commands/documentImporter.ts` and the Markdown converters under `server/converters/`). Outline to Git uses the existing document Markdown export (`server/converters/` and the Markdown/OKF export code). New code only adds front matter handling and path mapping.
- **Rationale**: The Markdown/OKF export format is reused without user-visible changes (Assumptions). Keeps the round trip consistent with the rest of the product.
- **Alternatives considered**: a new serializer. Rejected as duplicated behavior that would drift from exports.

## R8: Applying changes live to open editors (FR-024)

- **Decision**: Changes from Git go through `server/commands/documentUpdater.ts` and `documentCollaborativeUpdater.ts`, which use `DocumentHelper.applyToState` to update Y.js state. Connected editors then receive the update over the existing collaboration server.
- **Rationale**: This is the existing persistence path that already keeps Y.js state consistent. It also gives live updates without a new channel.
- **Alternatives considered**: writing only the `text`/`content` columns. Rejected because open editors would not see the change and the state could diverge.

## R9: Authorship and attribution (FR-025, FR-026, FR-029)

- **Decision**: Match the commit author email case-insensitively against active workspace members in the workspace. When matched, call the existing update path with that user as the actor. When unmatched, call it with the link owner as the actor and store `{ via: "git", authorName }` in the revision's existing `sourceMetadata` (`Revision.sourceMetadata`). Outline commits use the editor's name and email as author and `Outline` as committer.
- **Rationale**: Revision, "last edited by" and activity already read the actor, so matched attribution needs no new UI. The "via Git" label needs one extra metadata field, and `sourceMetadata` already exists on revisions.
- **Alternatives considered**: a new column for the Git author. Rejected because `sourceMetadata` already carries source information.

## R10: Outbound debounce (FR-027, SC-002)

- **Decision**: Use the existing event bus. The processor listens for `documents.publish`, `documents.update`, `documents.move`, `documents.archive`, `documents.delete`, and `documents.restore` for linked collections, and marks each affected document dirty by setting `DocumentGitFile.pendingCommitAt` to `now + 60s` (kept, not reset, if already set). A scheduled task runs when that time has passed and commits all due documents of the link in one commit. The schedule is created in `afterCommit` with non-fatal scheduling.
- **Rationale**: Matches the existing `DebounceProcessor` pattern. The `pendingCommitAt` column gives one commit per document per 60 seconds and survives restarts. Batching due documents into one commit keeps the commit count low.
- **Alternatives considered**: resetting the timer on each edit (a trailing debounce). Rejected because a document under continuous editing would never commit, which violates SC-002.

## R11: Conflict detection (FR-031, SC-011)

- **Decision**: Each `DocumentGitFile` stores `lastSyncedCommit` and `lastSyncedBlobSha`. Before an Outline commit, the current blob SHA of the file at the branch head is compared with `lastSyncedBlobSha`. If they differ, the file changed in Git, so Outline writes its version to `<name>.outline-conflict.md` beside it, leaves the Git file unchanged, and sets `conflictPath` on the mapping. The conflict notice is cleared when the user dismisses it or the conflict copy is removed.
- **Rationale**: Blob comparison is exact and cheap, and needs no merge logic (v1 has no merge UI).
- **Alternatives considered**: three-way merge. Rejected as out of scope for v1.

## R12: Pausing on owner loss (FR-037, SC-006)

- **Decision**: Before applying any change (inbound or outbound), the worker verifies that the link owner is an active, non-suspended workspace member with manage permission on the collection (`server/policies/collection.ts`). Otherwise the run is marked `paused` and nothing is written. Take over sets `ownerId` to the acting manager and resumes the queue.
- **Rationale**: Checked at execution time, so a suspension that takes effect mid-queue stops writes immediately.
- **Alternatives considered**: checking only at link creation. Rejected because it would not satisfy SC-006.

## R13: Workspace toggle (FR-008, Story 9)

- **Decision**: Add `GitSync` to `TeamPreference` (`shared/types/team.ts`), default on, exposed in the existing workspace preferences UI for admins. When off, the link API rejects mutations, the processors leave queued runs alone, and outbound scheduling is skipped.
- **Rationale**: Follows the existing preference pattern and needs no migration for the flag itself.
- **Alternatives considered**: a plugin flag. Rejected because the feature touches core models, so it belongs in core.

## R14: Where the code lives

- **Decision**: Core feature code, not a plugin. Git helpers go under `server/utils/git/`. Models, commands, tasks, processors, routes, policies and presenters follow the existing directories listed in `docs/ARCHITECTURE.md`.
- **Rationale**: The feature modifies the collection and document lifecycle, which plugins cannot hook into cleanly. The directories match the existing conventions.
- **Alternatives considered**: `plugins/git/`. Rejected for the reason above.

## R15: Testing approach

- **Decision**: Colocated Vitest unit tests for parsers, path mapping, signature verification, attribution and the state machine. Mocks for the Git transport live under `server/test` or `__mocks__`, following the existing mock layout. End-to-end checks run through the `verify-outline` skill against a local git smart-HTTP server (see `quickstart.md`).
- **Rationale**: Git interactions are slow and networked, so they are mocked in unit tests and exercised in one real end-to-end run.
- **Alternatives considered**: running real git in unit tests. Rejected because it makes the suite slow and flaky.

## Constitution

The file `.specify/memory/constitution.md` still contains only the unfilled template placeholders, so it defines no principles or gates. The gates used in `plan.md` are the rules from the repository's `AGENTS.md`. Recorded as a follow-up for the maintainers: fill in the constitution.
