# Research: Git-Backed Collections

**Feature**: `001-git-sync-collections` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question in the plan's Technical Context. Nobody was available to answer questions during planning, so each decision below was made from the specification, the PRD deviations it records, and the existing code in this repository. Each decision lists what was chosen, why, and what else was considered.

---

## R1. Where the feature lives in the monorepo

**Decision**: A new server plugin `plugins/git-sync/` holds the API routes, webhook endpoint, provider clients, processors and tasks. The Sequelize models live in `server/models/` (`GitLink`, `GitSyncRun`, `GitSyncFile`), as `WebhookSubscription` does for the `webhooks` plugin. Client UI lives in the core app (`app/`), because the client `PluginManager` has no hook for collection settings, collection headers or document notices.

**Rationale**: `plugins/webhooks` is the closest precedent: plugin-owned routes, processors and tasks registered through `PluginManager.add` with `Hook.API`, `Hook.Processor` and `Hook.Task`, and a core model. Keeping provider code in a plugin keeps `server/` free of GitHub, GitLab and Gitea specifics. Models must be in `server/models/` (AGENTS.md) and are needed by core policies and presenters.

**Alternatives considered**:
- Extending the existing `plugins/github`, `plugins/gitlab` and `plugins/gitea` plugins. Rejected: those are OAuth app installations for unfurls, scoped to the workspace, with different credentials. Git links use per-link tokens and must work without those integrations (the spec says the unfurl integrations stay unchanged).
- Everything in core `server/`. Rejected: three provider clients and a webhook endpoint add a lot of code that is only active when the feature is enabled.

---

## R2. Feature flag and workspace toggle (FR-001, FR-002)

**Decision**: Two gates, both required:
1. **`gitSync` feature flag (instance level)**: plugin environment variable `GIT_SYNC_ENABLED` in `plugins/git-sync/server/env.ts`, following the `plugins/github/server/env.ts` pattern. When it is false, the plugin does not register its hooks, so no routes, processors or tasks exist. It defaults to `false` during beta and to `true` at GA.
2. **Workspace toggle**: a new `TeamPreference.GitSync` (`"gitSync"`) with a default in `TeamPreferenceDefaults`. During beta the default is `false`, so beta workspaces opt in. At GA the default changes to `true`, which turns it on for new and existing workspaces that never set it (FR-001). The toggle is shown to admins in **Settings → Security**, the page that already holds workspace feature toggles such as `MembersCanInvite`, and only when the server reports the plugin as enabled.

Every entry point (link API routes, webhook endpoint, sync tasks, outbound processor) checks both gates. The webhook endpoint answers a disabled workspace exactly as it answers an unknown link (FR-014).

**Rationale**: The repository has no generic feature-flag service. Plugin environment variables and team preferences are the two existing mechanisms, and `feature(TeamPreference.X)` middleware already exists in `server/middlewares/feature.ts`. "Settings → Features" in the PRD has no page in this codebase, so the nearest existing page is used.

**Alternatives considered**: A new feature-flag table, or per-team allowlist environment variables. Rejected as new infrastructure for a single temporary flag.

---

## R3. Provider API strategy: reading changes without trusting the payload (FR-016, FR-017)

**Decision**: Inbound sync uses a **tree diff against stored per-file state**, not a compare API and not the webhook payload:
1. Read the branch head commit SHA from the provider with the link token.
2. List the folder's tree at that commit recursively (path → blob SHA). GitHub: `GET /repos/{o}/{r}/git/trees/{sha}?recursive=1` (fall back to walking sub-trees when `truncated` is true). GitLab: `GET /projects/:id/repository/tree?recursive=true&ref=…&path=…` (keyset paginated). Gitea and Other: `GET /repos/{o}/{r}/git/trees/{sha}?recursive=true` (paginated).
3. Compare with `GitSyncFile` rows for the link (path, blob SHA, document). New path → create. Changed blob → update. Missing path → archive. A removed path and an added path with the same blob SHA, or an added file whose `resource` resolves to the document of a removed path, is a move.
4. Fetch only changed blobs by SHA (GitHub `git/blobs/{sha}`, GitLab `repository/blobs/:sha/raw`, Gitea `git/blobs/{sha}`), with a streaming size cap of 1 MB.

The webhook payload is used only to authenticate the request and to read the branch name for the early "ignore other branches" check (FR-015). Even that check is repeated against the link's branch when the task runs.

**Rationale**: This is the same request shape on all four providers. It makes first import, catch-up after a pause, missed webhooks, forged payloads and replays all one code path ("make the collection match the branch head"). Provider compare APIs have file-count limits (GitHub: 300 files) that would break the 1,000-file batches. One tree request per push is within provider rate limits.

**Alternatives considered**:
- GitHub/GitLab/Gitea compare endpoints. Rejected: inconsistent limits and shapes, and no help for first import.
- Applying payload `added/modified/removed`. Rejected by the spec (FR-016).
- Cloning with a Git binary or `isomorphic-git`. Rejected: needs disk and a Git dependency, does not go through the protected `fetch` path (FR-009), and pack downloads are large for monorepos.

---

## R4. Provider API strategy: writing commits (FR-025 to FR-028)

**Decision**: One commit per outbound change, with per-file optimistic concurrency:
- **GitHub**: Git Data API. Create blob(s), create a tree on the current head, create a commit with `author` = editor and `committer` = `Outline <noreply@{instance host}>`, then `PATCH /git/refs/heads/{branch}` with `force: false`. A move is one tree with the old path deleted and the new path added.
- **GitLab**: `POST /projects/:id/repository/commits` with `actions` (`create`, `update`, `move`, `delete`), `author_name`, `author_email` and `last_commit_id` for concurrency.
- **Gitea / Other**: `POST /repos/{o}/{r}/contents` (ChangeFiles, Gitea ≥ 1.20) with per-file `sha`, `from_path` for moves, `author` and `committer`.

Before writing, the task compares the file's current blob SHA on the branch with `GitSyncFile.blobSha`. If they differ, the file changed in Git since the last sync, so the task writes `<name>.outline-conflict.md` next to it instead and records a conflict on the document (FR-028). If the ref update fails because the head moved (HTTP 409 or 422), the task re-reads the head and repeats the check once, then gives up with a retry.

**Known limitation (recorded)**: GitLab sets the committer to the token's user and does not accept a custom committer. On GitLab the author is still the editor, and the committer is the token's account. For GitLab the plan recommends a project access token named "Outline", which gives the same result in practice.

**Alternatives considered**: The single-file contents APIs (`PUT /contents/{path}`) on every provider. Rejected because a move would be two commits, which violates acceptance scenario 3.3.

---

## R5. Network safety and credential redaction (FR-004, FR-006, FR-009 to FR-011, FR-040)

**Decision**:
- All provider and image requests go through `server/utils/fetch.ts` (the filtering agent re-validates addresses on every connection and redirect, also through proxies). No `allowPrivateIPAddress` override is ever passed. The operator allowlist `ALLOWED_PRIVATE_IP_ADDRESSES` is the only bypass (FR-010).
- Provider API calls use `redirect: "manual"`. A 3xx reply is reported as an error (status plus redacted `Location`) and is not followed, so the token is never sent to another host. Image downloads use the existing attachment pipeline, which follows redirects through the filtering agent.
- A `GitHttpClient` wrapper in the plugin maps filtering-agent errors (`DNS lookup … is not allowed`) to one fixed message: "This address is not allowed. An administrator must add it to ALLOWED_PRIVATE_IP_ADDRESSES." The current `fetch` error message contains the resolved address and host, which would break FR-011, so it is never passed through for Git links.
- DNS failures, connection refusals, TLS errors and timeouts against *blocked or unknown* hosts all produce the same message, so that responses do not reveal whether a host exists (FR-011). Only replies that come from an allowed address show the status code and excerpt.
- Response bodies are read with a byte limit enforced while streaming (AGENTS.md rule): 2 KB kept for error excerpts, 1 MB for Markdown blobs, 10 MB for API JSON pages and trees.
- A `GitRedactor` helper removes: the link token and webhook secret (exact match, plus URL-encoded and Base64 `user:token` forms), `user:password@` in any URL, `Authorization`, `Cookie`, `Set-Cookie`, `PRIVATE-TOKEN` and `X-*-Token` headers, and query parameters that match `SensitiveHeaderPattern`. It runs before anything is stored in `GitSyncRun.errorDetail`, `GitLink.lastError`, logged, or returned.
- URL credentials are separated with `new URL()`: `username`/`password` are removed. For GitLab and Gitea deploy tokens, the password part is the token and the username is kept in the encrypted credential as `username`. A separately entered token wins (FR-004). Only `https:` is accepted.
- Requests log only `GitLink.id`, provider, method and the credential-free URL. `Logger.silly` in `fetch.ts` logs the URL, so request URLs never carry credentials (tokens are always sent in headers).

**Rationale**: Reuses the existing protected path instead of a second network stack, and closes the two gaps found in it for this feature (verbose blocked-address message, redirects carrying `Authorization`).

---

## R6. Webhook authentication per provider (FR-012 to FR-014)

**Decision**: One endpoint, `POST /api/gitLinks.webhook?id=<linkId>`, selects the scheme from headers:

| Provider detected by | Verification |
|---|---|
| `X-GitHub-Event` | HMAC-SHA256 of the raw body with the link secret, compared with `X-Hub-Signature-256` |
| `X-Gitlab-Event` | Constant-time compare of `X-Gitlab-Token` with the link secret |
| `X-Gitea-Event` (or `X-Gogs-Event`, `X-Forgejo-Event`) | HMAC-SHA256 of the raw body, compared with `X-Gitea-Signature` (or the Gogs/Forgejo equivalent) |
| No event header (generic) | `Authorization: Bearer <secret>`, `X-Outline-Webhook-Secret: <secret>`, or `&token=<secret>` in the URL, compared in constant time |

The existing `validateWebhook` middleware (`server/middlewares/validateWebhook.ts`, which uses `ctx.request.rawBody` and `safeEqual`) is reused with a `secretKey` callback that loads the link's decrypted secret. Headers for a provider other than the link's configured provider are rejected. Unknown link, deleted link, disabled workspace, disabled plugin, bad signature and missing signature all return the same `404 {"ok":false}` body with no echo. Responses for valid requests are `202` once the sync task is queued.

Rate limiting uses the existing `rateLimiter` middleware with a custom key per `linkId` (60/min) and per IP (300/min). The `token` query parameter is already filtered from logs by `filterQueryString` (`SensitiveHeaderPattern` matches `token`).

**Rationale**: These are the only schemes each provider supports. Gitea's "Gitea webhook" signs bodies. GitLab only sends a token. Using one response for every rejection avoids revealing which links exist.

---

## R7. Ordering, deduplication and concurrency (FR-017, edge cases on large pushes)

**Decision**:
- The webhook queues `GitSyncInboundTask` with Bull `jobId: gitSync:in:<linkId>`. While a job for the link is waiting, further webhooks fold into it, which is correct because every run syncs to the current head.
- Every inbound and outbound task for a link holds a Redis lock `gitSync:link:<linkId>` through `MutexLock` (on `Redis.ephemeralClient`, AGENTS.md), extended while a batch runs. If the lock is held, the task sets a `gitSync:dirty:<linkId>` key and exits. The lock holder re-reads the head and runs again before releasing while the key is set. This gives one run at a time per link and a final state that matches the latest head (acceptance scenario 2.6), without blocking other links.
- Files are applied in path order, in batches of 1,000 per database transaction. `GitLink.lastSyncedCommit` advances only when the whole run has been applied, so an interrupted run resumes from the last fully applied commit. Per-batch progress is saved in `GitSyncFile`, so a resumed run does not reapply finished files.
- Task retries use `BaseTask` options (`attempts: 5`, exponential backoff). After the attempts are used up, `onFailed` sets `GitLink.status = error` and notifies managers (edge case "Provider unavailable").

**Alternatives considered**: A Bull queue per link. Rejected because Bull does not support per-key serial queues without one queue per key.

---

## R8. Applying content from Git (FR-018 to FR-023)

**Decision**:
- **Parsing**: `js-yaml` (already a dependency) parses front matter with `JSON_SCHEMA` (no custom tags). The body goes through `DocumentConverter.convert(..., "text/markdown")`, which already uses front matter `title` (R13 covers layout). Parse failures skip the file with a per-file warning.
- **Layout**: `<folder>/a/b.md` → document *b* under *a*. `<folder>/a/index.md` is the content of *a*. A folder without `index.md` becomes an empty document titled from the folder name via `deserializeFilename`. For compatibility with existing OKF exports from `ExportDocumentTreeTask` (sibling `a.md` plus folder `a/`), a sibling `a.md` is treated like `a/index.md` when `a/index.md` does not exist.
- **Matching** (FR-019): `resource` is parsed only if its origin is the team's own URL origin (`team.url`) and its path matches `/doc/<slug>-<urlId>`. The document must satisfy `collectionId = link.collectionId`, not be deleted, and the run must not have matched it already. Otherwise the run records a warning and imports the file as a new document. Matching never reads, changes or moves documents outside the collection.
- **Writes**: inside a transaction per batch, the sync runs as a `SyncActor` (R9). Content replacement uses `DocumentHelper.applyMarkdownToDocument` (which already calls `withTrailingNode` and `DocumentHelper.applyToState`) on a document loaded with `lock: transaction.LOCK.UPDATE`, as AGENTS.md requires for server content replacement. `APIUpdateExtension.notifyUpdate` is called after commit through the existing `Document` save hook, so open editors receive the change live (FR-022). Each applied change creates a revision immediately with `Revision.createFromDocument` (FR-022) instead of waiting for the five-minute debounce.
- **Moves** use `documentMover` with a guard that the target collection equals `link.collectionId` and that the parent is a document in that collection (FR-020).
- **Archive** uses `document.archiveWithCtx`, never `destroy` (FR-021). A run that archives everything or more than half of the linked documents still applies, and adds a `massArchive` warning.
- **Images**: relative paths are resolved with `path.posix.normalize` against the file's directory. Anything that resolves outside the repository root, or is a URL with a scheme other than `https:`/`http:`, is ignored. In-repo images are read as blobs at the same commit and stored through `attachmentCreator`, within the team's attachment size limit. Absolute URLs use the existing `UploadAttachmentFromUrlTask` path (filtering agent, size limits). Failures keep the original URL and add a warning (edge case "Absolute image URLs").
- **Skips**: Markdown over 1 MB, non-`.md` files, files whose first bytes match a Git LFS pointer, submodule entries (`commit` tree entries) and symlinks (`120000` mode).

---

## R9. Collection-scoped sync permissions (FR-020, FR-036)

**Decision**: Sync runs do **not** call `authorize(owner, …)` or use the owner's `can()` results. They construct a `SyncActor` context: `createContext({ user: attributedUserOrOwner, transaction, authType: AuthenticationType.GitSync })`, where `GitSync = "gitSync"` is a new value of `AuthenticationType` in `shared/types/auth.ts` and is recorded in `sourceMetadata.authType`. A `GitSyncScope` guard is called before every write and asserts:
- `document.teamId === link.teamId` and `document.collectionId === link.collectionId`;
- any parent document is in the same collection and not deleted;
- the operation is one of create, update content/title, move within collection, archive or unarchive.

No command that changes memberships, shares, permissions or collection settings is reachable from the sync code. The owner's account is only checked to be active (FR-034). It is used as `createdById` for new documents, following the import precedent (R10), but never as an authorization subject. When the owner loses *Manage* but is still active, syncing continues (acceptance scenario 6.3).

**Rationale**: Prevents the "admin owner gives every pusher admin power" escalation described in the spec's deviations.

---

## R10. Authorship and the "via Git" label (FR-024, User Story 4)

**Decision**:
- **Verification**: a commit is credited to a member only when the provider reports the commit's **signature as verified** and names a signer whose verified email equals (case-insensitively, exact) the email of an active, non-suspended member of the workspace. GitHub: `GET /repos/{o}/{r}/commits/{sha}` → `verification.verified === true`, matched against the commit author email, which GitHub requires to be a verified email of the signing account. GitLab: `GET /projects/:id/repository/commits/:sha/signature` → `verification_status === "verified"` and `commit_source`/`gpg_key_user_email` (or `x509_certificate.email`). Gitea: commit `verification.verified` and `verification.signer.email`. On *Other* servers, everything is labelled *via Git* (spec assumption). Unsigned commits are labelled *via Git*.
- **Which commit**: for each changed file, the most recent commit in the range that touched it (`commits?sha=<head>&path=<file>&per_page=1` or the provider equivalent), cached per run. For runs over 100 changed files, the head commit is used for the remaining files, so the API budget stays bounded.
- **Storage**:
  - `revisions.userId` becomes nullable. `Revision.sourceMetadata.git = { authorName, authorEmail, commitSha, verified }`.
  - `documents.lastModifiedById` becomes nullable. When the latest change came from Git, `Document.sourceMetadata.git` holds the same label.
  - Verified: `userId`/`lastModifiedById` = member, and the label has `verified: true` (shown as "Name via Git").
  - Unverified: `userId`/`lastModifiedById` = `null`, and the label has `verified: false` (shown as "Name via Git" with an "unverified" tooltip, with the claimed email in the tooltip for members who can read the collection).
  - New documents created from Git: `createdById` = link owner, as for imports (imported documents keep the importer as creator and the original author in `sourceMetadata.createdByName`), and `sourceMetadata.createdByName` = commit author name.
  - Events: `actorId` = member when verified, else `null`, with `data.git` set to the label.
- **Notifications**: notification tasks skip events whose `actorId` is null and whose `data.git` is set, so no notification is sent as a member who was not verified. Verified changes notify normally.

**Rationale**: Commit author emails are self-declared. Even GitHub's "commit linked to account" only shows that the *email* belongs to someone, not that they made the commit. Signature verification is the provider's proof. Making the two columns nullable lets TypeScript find every reader that assumed a user, which is safer than a hidden service user that every user query would need to exclude.

**Alternatives considered**:
- A per-workspace "Git sync" service user. Rejected: it would appear in user lists, mentions, seat counts, group pickers and exports unless every query excludes it, which is easy to miss and has security impact.
- Attributing unverified changes to the link owner with a label. Rejected: still misattributes in API responses, filters and notifications.
- Trusting GitHub's commit-to-account link without a signature. Rejected for the forgery reason above.

**Impact recorded**: Unsigned commits from members show as "Name via Git" rather than as the member, so SC-007 depends on signed commits in partner repositories. The sync panel help text explains this.

---

## R11. Outbound commits: trigger, debounce and loop prevention (FR-025 to FR-031)

**Decision**:
- `GitSyncOutboundProcessor` handles `documents.publish`, `documents.update`, `documents.title_change`, `documents.move`, `documents.archive` and `documents.restore` for documents whose collection has a `twoWay`, active link. It ignores events with `authType === GitSync` or `data.source === "gitSync"` (FR-031), drafts, documents without `publishedAt`, and templates (FR-029).
- It schedules `GitSyncOutboundTask` with `jobId: gitSync:out:<documentId>` and `delay: 60s` (FR-025). Further events in the window fold into the waiting job, so there is at most one commit per document per window. The task reads the document's state when it runs.
- Author: `user.name` and `user.email` of the document's `lastModifiedById`. If that user has hidden their email (`TeamPreference.EmailDisplay` and user preferences), or the email is null, the address is `<userId>@users.noreply.<instance host>` (FR-026). Committer: `Outline` with `noreply@<instance host>`.
- Content: `OKFHelper.frontmatter` (which already writes `resource`, FR-027) plus `DocumentHelper.toMarkdown(document, { commonMark: true })`. Relative attachment links are written as absolute `attachments.redirect` URLs, so images keep working on the Git side without committing binaries.
- After a successful commit, `GitSyncFile.blobSha` and `commitSha` are updated. When that commit comes back as a push, the tree diff sees an unchanged blob SHA, so no revision is created (edge case "Outbound loop").
- Archive in Outline deletes the file in Git. Restore re-creates it. Deleting a document permanently deletes the file.

---

## R12. Ownership, pause, take-over and offboarding (FR-032 to FR-035)

**Decision**:
- `GitLink.ownerId` (the creator). `GitSyncOwnerProcessor` handles `users.suspend`, `users.delete` and `users.demote` (demotion to guest stops access to the collection, which is treated as inactive). It sets `status = paused`, `pausedReason = ownerInactive` on the owner's links, emits `gitSync.paused`, and notifies the collection's managers. Every sync task also re-checks `owner.isSuspended || owner.deletedAt` before applying anything (belt and braces for SC-006's one-minute bound).
- **Take over**: `gitLinks.takeOver` requires *Manage* and a `token` or `confirmToken: true`. With `confirmToken`, the server runs a test connection with the stored token before accepting. It sets `ownerId` to the actor, sets `status = active`, emits `gitSync.takeOver`, and queues a catch-up run from `lastSyncedCommit` to head.
- **Unlink**: `gitLinks.delete` hard-deletes the `GitLink` row (encrypted columns go with it) together with its `GitSyncRun` and `GitSyncFile` rows (cascade), and emits `gitSync.deleted`. Documents are untouched. Collection deletion cascades the same way through `CollectionsProcessor`. Collection archive pauses (`pausedReason = collectionArchived`) instead of deleting.
- **Manager notifications**: a new `NotificationEventType.GitSyncAttention` (paused, repeated failures), sent in-app and by email to users with *Manage* on the collection. The email template checks the subscription in `beforeSend`, as AGENTS.md requires.

---

## R13. OKF file layout written by outbound commits

**Decision**: A document without children is written as `<folder>/<parent path>/<Title>.md`. A document with children is written as `<folder>/<parent path>/<Title>/index.md`. When a leaf gains its first child, the file moves from `Title.md` to `Title/index.md` in the same commit as the child. File names use `serializeFilename`, and collisions get ` (n)` suffixes, as `ExportDocumentTreeTask.addDocumentTreeToPathMap` does. Reserved names (`index.md`, `log.md`) are avoided with `OKFHelper.isReservedFileName`. An existing path from `GitSyncFile` is always kept until the document is renamed or moved in Outline, so Git-side file names that differ from the title are not rewritten.

**Rationale**: Matches FR-018's `index.md` rule in both directions, so a round trip is stable.

---

## R14. Visibility, public shares and presenters (FR-037 to FR-041)

**Decision**: Three presenter levels in `plugins/git-sync/server/presenters/gitLink.ts`:
- `presentGitLinkBadge`: provider, credential-free repository URL, branch, `lastSyncedCommit`, `lastSyncedAt`, `status`, `openInGitUrl`. Returned to anyone who can `read` the collection and, if `showOnPublicShares` is true or the repository is public, in `shares.info` for collection shares.
- `presentGitLinkRuns`: recent runs with time, commit, counts, status and `errorSummary` (a fixed, short code-based string). For readers.
- `presentGitLinkManager`: adds `owner`, `webhookUrl`, `hasToken`, `hasWebhookSecret`, `lastError` (redacted detail), `showOnPublicShares` and settings. For *Manage* only. The secret itself is returned only once, in the response to `create` and `rotateSecret`.

`gitLinks.info` loads the collection with `Collection.findByPk(id, { userId })` and `authorize(user, "read", collection)`. Missing link, missing collection and no access all throw the same `NotFoundError` (FR-041). Repository visibility (`public`/`private`/`unknown`) is read from the provider on test, save and each run. `unknown` counts as private for FR-038.

New policy abilities in `server/policies/collection.ts`: `readGitLink` (= `read`), `manageGitLink` (= `update`, which is *Manage*, and the team preference and plugin are enabled).

---

## R15. From Git only: read-only documents (FR-030)

**Decision**: Add `collections.sourceControlled` (boolean, default false), set in the same transaction as link create, update and delete (`true` when the direction is `fromGit` and the link exists). `server/policies/document.ts` denies `update`, `move`, `archive`, `delete` and `updateDocument`-type content abilities when `document.collection?.sourceControlled` is true. `comment`, `read`, `share`, `star`, `subscribe` and `download` are unchanged. The collaboration server already checks `update` for write access, so editors open read-only. The client shows a "This document is edited in Git" notice in `app/scenes/Document/components/Notices` (or the equivalent component). Sync code is not subject to these policies (R9).

**Rationale**: Policies are synchronous and run on preloaded models. A boolean on the already-loaded collection avoids adding a `GitLink` include to every collection scope.

---

## R16. Metrics and logging (FR-042 to FR-044)

**Decision**: `Metrics.increment`/`Metrics.gauge` from `server/logging/Metrics`: `gitSync.links` (gauge per run of a daily cron task), `gitSync.commits.inbound`, `gitSync.commits.outbound`, `gitSync.latency_ms` (webhook received → run complete), `gitSync.conflicts` and `gitSync.runs`. The conflict rate per 1,000 syncs is derived in the dashboard. Logs use `Logger.warn("gitSync", …, { linkId, provider, request: redacted })`. Events are created with `Event.createFromContext` and added to the `Event` union in `server/types.ts` as `GitSyncEvent`.

---

## R17. Retention of sync runs

**Decision**: Keep the latest 100 runs per link and runs from the last 30 days, whichever is more. `CleanupGitSyncRunsTask` runs daily (cron task registered by the plugin). The panel shows the latest 25.

---

## R18. Testing approach

**Decision**: Vitest, collocated `*.test.ts` files. Server tests use the existing test database and factories (`server/test/factories.ts`, extended with `buildGitLink`, `buildGitSyncRun` and `buildGitSyncFile`). Provider HTTP is mocked with the existing MSW setup (`server/test/msw.ts`), backed by an in-memory fake repository (`plugins/git-sync/server/__mocks__/FakeGitProvider.ts`) that serves the GitHub, GitLab and Gitea endpoints from R3 and R4, so tests can push commits, rename files and race heads. Network-safety tests use the real `fetch` filtering agent against loopback and metadata addresses. Tests that use `vi.mock` start with `// @vitest-isolate true`. Security-critical cases (FR-009 to FR-014, FR-019 to FR-020, FR-024, FR-034, FR-040 to FR-041) each get explicit negative tests. Client components get rendering tests only where logic exists (badge visibility).
