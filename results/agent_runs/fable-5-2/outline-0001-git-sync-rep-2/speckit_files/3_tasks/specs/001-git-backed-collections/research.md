# Research: Git-Backed Collections

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-21

All Technical Context unknowns are resolved below. Findings about the existing code were read from this checkout. Statements about provider APIs come from general knowledge of those APIs and were not checked against live servers during planning; each provider client must be verified against the provider's current documentation when it is implemented.

## R1. Where the feature lives and how it is switched on

- **Decision**: Server behaviour in a new plugin `plugins/gitsync`. Models, migration, policies and shared types in core. Client UI in `app/`. Installation switch `GIT_SYNC_ENABLED` (plugin `env.ts`), workspace switch `TeamPreference.GitSync` with default `true`.
- **Rationale**: `plugins/webhooks` already follows this split (its models `WebhookSubscription` and `WebhookDelivery` are in `server/models/`). The server `PluginManager` offers `Hook.API`, `Hook.Task`, `Hook.Processor` and `Hook.EmailTemplate`, which is everything the server side needs. The client `PluginManager` only offers `Settings`, `Imports`, `Icon`, `MentionProvider` and `InstanceUrl`, none of which reach the collection header, document notices or history, so the client cannot be a plugin. The repository has no feature-flag system (no `FeatureFlags` module exists), so the spec's "`gitSync` feature flag" becomes an environment variable for the beta and a team preference for FR-001. When the plugin is not registered the client hides all Git sync UI because `gitSync.info` is absent.
- **Alternatives considered**: Everything in core (rejected: the existing Git integrations and webhooks are plugins, and a plugin can be disabled as a unit). Extending the `github`, `gitlab` and `gitea` plugins (rejected: the spec puts changes to them out of scope, and "Other Git server" belongs to none of them). A new `PlanFeature` entitlement (rejected: the spec does not make this a paid feature).

## R2. Outbound request protection

- **Decision**: One `GitHttpClient` wraps `server/utils/fetch.ts` for every request a link causes. It uses the default `allowIPAddressList` (`ALLOWED_PRIVATE_IP_ADDRESSES`), never sets `allowPrivateIPAddress`, sets `redirect: "manual"`, and follows at most three redirects only when the target has the same origin as the repository. A cross-origin redirect ends the request with the category *unexpected response*. It applies a 10 second timeout and counts bytes while streaming the body, aborting at the caller's limit.
- **Rationale**: `fetch.ts` already validates every resolved address, including through proxies and on each redirect hop, and reports blocked destinations with a recognisable `DNS lookup` message that maps to the category *destination not permitted*. Automatic redirect following cannot be used: `node-fetch` drops `Authorization` on cross-origin redirects but not custom headers such as GitLab's `PRIVATE-TOKEN`, so FR-008's "redirects must not carry the token to a different host" needs manual handling. Absolute image URLs go through `FileStorage.storeFromUrl` with `imagesOnly: true` and `maxUploadSize`, which already filters addresses, limits size while reading and sniffs the image type; no token is sent on those requests.
- **Alternatives considered**: Octokit and other SDKs with their own HTTP stack (rejected: they would need their fetch replaced to keep the filtering, and three SDKs would behave differently on redirects and limits). The `git` binary (rejected: bypasses request filtering and is not guaranteed in the runtime image).

## R3. Talking to four kinds of Git server

- **Decision**: A `GitProvider` interface with five operations: `test`, `head(branch)`, `compare(base, head)`, `readFile(path, commit)` and `commit(changes, expected)`. REST implementations for GitHub, GitLab and Gitea. A smart-HTTP implementation for *Other Git server* using `isomorphic-git` with its HTTP client replaced by `GitHttpClient`, a temporary directory per run, and shallow single-branch fetches.
- **Rationale**: REST reads only the files that changed, which is what SC-001 needs when the linked folder sits inside a large code repository; a clone per push would not meet 15 seconds. The three providers each offer an atomic multi-file commit with a precondition on the previous state (GitHub Git Data trees, commits and a non-forced ref update; GitLab commit actions with `last_commit_id`; Gitea contents with `sha`). A plain Git server has no REST API, so the smart HTTP protocol is the only common interface; `isomorphic-git` is pure JavaScript and accepts a custom HTTP client, so the request filtering and byte limits still apply. For self-hosted servers the API address is derived from the repository URL's origin (`/api/v3` for GitHub Enterprise, `/api/v4` for GitLab, `/api/v1` for Gitea), satisfying FR-004.
- **Alternatives considered**: Smart HTTP for all four (rejected: clone cost on large repositories). REST only (rejected: FR-002 requires *Other Git server*). SSH remotes (rejected: FR-004 requires HTTPS).
- **Risk**: The generic provider fetches the whole tree at depth 1. The per-run byte limit (R10) stops oversized repositories with a clear run error. This is recorded in the link form's help text for *Other Git server*.

## R4. Storing credentials and the repository URL

- **Decision**: `git_sync_credentials` holds `accessToken` and `webhookSecret` as `BLOB` columns with the existing `@Encrypted` decorator (AES-256-CBC with `SECRET_KEY`). It is a separate model with no association included by default, and no presenter accepts it. `RepositoryUrlHelper.parse` requires `https:`, moves any userinfo out of the URL (password if present, otherwise username) to be used as the token when the token field is empty, strips query and fragment, and returns the clean URL that is stored. Changing provider or repository URL without a new token is rejected in the schema. Unlinking hard-deletes both rows.
- **Rationale**: FR-005, FR-006, FR-035 and FR-038. A separate table means a link can be serialised, logged or attached to an event without any chance of carrying a secret. Hard deletion is the only way to "destroy" a token; the audit trail keeps the `gitSync.deleted` event.
- **Alternatives considered**: `IntegrationAuthentication` (rejected: it is team-wide and tied to `Integration` and user OAuth, not to a collection). Encrypted columns on `git_syncs` (rejected: every query of a link would load them).

## R5. Webhook endpoint, verification and replay

- **Decision**: `POST /api/gitSync.webhooks/:webhookId`. `webhookId` is 32 random bytes, URL-safe, stored on the link and unrelated to its primary key. The raw-body matcher in `server/routes/api/index.ts` is widened from `/\.webhooks$/` to also match one trailing path segment. Verification is chosen from the link's stored provider and nothing else:

  | Provider | Header | Check |
  |---|---|---|
  | GitHub | `X-Hub-Signature-256` | `sha256=` + HMAC-SHA256 of the raw body |
  | GitLab | `X-Gitlab-Token` | constant-time equality with the secret |
  | Gitea | `X-Gitea-Signature` | hex HMAC-SHA256 of the raw body |
  | Other | `X-Outline-Signature-256` | `sha256=` + HMAC-SHA256 of the raw body |

  Unknown `webhookId`, workspace switch off, plugin disabled, missing header and wrong signature all return the same `401` body. When the link is unknown an HMAC is still computed against a fixed dummy key so timing does not reveal existence. Comparison uses `safeEqual` from `server/utils/crypto`.
- **Replay and duplicates**: Each accepted delivery inserts a `git_sync_runs` row with `deliveryKey = sha256(ref, before, after)` under a unique index `(gitSyncId, deliveryKey)`. A duplicate insert is answered `200` and queues nothing. Applying a run whose `after` equals the link's `lastSyncedCommit` is also a no-op.
- **Limits**: Body limited by the existing 5 MB `jsonLimit`. A dedicated `RateLimiterRedis` on `Redis.ephemeralClient` allows 60 deliveries per minute per link, consumed only after the link is found, and 30 failed attempts per minute per IP address. The route-level `rateLimiter()` middleware is not used here because it keeps one limiter per request path in memory, and this path contains a caller-chosen segment.
- **Rationale**: FR-011 to FR-014, SC-006. The existing `validateWebhook` middleware takes a single header extractor, so it is reused as the HMAC primitive but wrapped by a verifier that is selected by provider. CSRF middleware already skips requests without cookie authentication.
- **Alternatives considered**: Detecting the provider from request headers (rejected: this is the PRD behaviour the spec removed, because a caller could pick the weakest method). Provider delivery-id headers for de-duplication (rejected: not present for *Other*, and content-derived keys are independent of headers).

## R6. Working out what a push changed

- **Decision**: The notification is a trigger. Only `ref`, `before`, `after` and the per-commit path lists are taken from it. For each run: (1) ignore unless `ref` is the linked branch; (2) confirm `after` is reachable from the branch head with one `compare(after, branch)` call, otherwise fail the run with *commit not on branch*; (3) if `before` equals the link's `lastSyncedCommit` and the payload carries path lists, use them, otherwise `compare(lastSyncedCommit, after)`; (4) normalise and confine every path, then read each added or modified file from the repository at `after`. Paths that cannot be read are skipped and recorded.
- **Rationale**: FR-015 and FR-016. Falling back to a comparison from the last synced commit repairs missed or truncated deliveries and handles notifications that carry only two commits. The reachability check closes a gap the spec did not name: on some hosts a commit id from a fork or another branch can be read through the parent repository, so "read at the stated commit" alone would let the holder of the webhook secret import content that was never on the linked branch. First import, take-over and manual retry use the same path with `before` empty, listing the folder at the branch head.
- **Alternatives considered**: Trusting payload paths without reading (rejected by FR-016). Always comparing and ignoring payload lists (rejected: FR-015 names the listed files, and comparison costs an extra request on the common path).

## R7. Ordering, locking and failure handling

- **Decision**: The webhook inserts a `pending` run and, after commit, schedules `GitSyncInboundTask({ gitSyncId })`. The task acquires `MutexLock` `gitSync:<id>` on `Redis.ephemeralClient` with periodic extension, then loops: take the oldest pending run for the link, apply it, record the outcome, repeat until none remain, release, and check once more for a run inserted during release. A task that cannot get the lock exits. `GitSyncSweepTask` (cron, every minute) schedules links that have pending runs and no lock. Outbound tasks take the same lock, so inbound and outbound never interleave on one link.
- **Rationale**: FR-017 ("one at a time in the order received"). The Bull task queue runs jobs concurrently and retries with backoff, so ordering has to come from the database rows, not from job order. The lock is in Redis, not a row lock, because a run makes network calls and `MutexLock`'s own documentation directs network-bound routines to it. A run that fails (host unreachable, token expired) is marked `failed`, sets the link's state to `failing` with a redacted `lastError`, and does not block later runs; the next push or a manual retry starts a fresh attempt from `lastSyncedCommit`.
- **Alternatives considered**: A Bull queue per link (rejected: unbounded queue count). `SELECT … FOR UPDATE` held for the run (rejected: holds a connection and a transaction across network calls).

## R8. Mapping files to documents

- **Decision**:
  - **Parsing**: `DocumentConverter` (already used by the Markdown and OKF imports, handles front matter titles and sanitisation). Front matter is parsed with `js-yaml` using the safe default schema. Only `title` (and the identity reference) are read; every other key is ignored, so no front matter value can change permissions, ownership, sharing or membership (FR-019).
  - **Identity**: Outline writes the existing OKF `resource` field (the document's canonical URL), as `OKFHelper.frontmatter` already does. On the way in, the trailing `urlId` is parsed from `resource` and looked up with `where: { urlId, collectionId: link.collectionId, teamId: link.teamId, archivedAt: null }` (non-deleted by the paranoid default). Any miss falls through to path matching, then to "create new". A document already claimed by another file in the same run is not claimed again (FR-020, FR-021, edge cases).
  - **Pairing**: `git_sync_files` stores `path`, `documentId`, `blobSha` and `contentHash` per link, unique on both `(gitSyncId, path)` and `(gitSyncId, documentId)`.
  - **Nesting**: `dir/index.md` is the document for `dir`; `dir/name.md` is a child of it. A directory without `index.md` gets a placeholder document titled from the directory name, paired with the path `dir/`. `log.md` (reserved by OKF) and `*.outline-conflict.md` are never documents.
  - **Outbound paths**: New documents get `<parent path>/<slug>.md`, de-duplicated with the `urlId` on collision. A document that gains its first child moves to `<slug>/index.md`. Re-parenting moves the file (and its subtree). Retitling does not rename the file.
  - **Root index**: `index.md` directly in the linked folder is an ordinary root document unless its front matter has `okf_version`, which marks the bundle index written by the OKF export; that file is ignored.
  - **Confinement**: `GitSyncPathHelper.confine` normalises with POSIX rules, rejects absolute paths, backslashes, NUL, and any result that does not start with the linked folder (documents) or that leaves the repository root (relative images).
- **Rationale**: Scoping the identity lookup by `collectionId` in the query itself is what makes SC-007 hold whatever a file contains. Reusing `resource` avoids inventing a front matter key and keeps files identical to OKF exports. Keeping file names stable on retitle avoids rename churn in Git history and broken relative links.
- **Alternatives considered**: A new `outline_id` key holding the UUID (rejected: not part of the format the exporter already writes; `urlId` is equally stable). Rename detection by content similarity (rejected: unreliable; files Outline wrote carry the reference, which is what SC-005 requires).

## R9. Applying inbound changes and attribution

- **Decision**: Runs act through `createContext({ user: owner, authType: AuthenticationType.GIT, transaction })` and call `documentCreator`, `documentUpdater` (replace mode), `documentMover` and `Document.archiveWithCtx`. Before every run and before every outbound commit `gitSyncPauser.ensureActive` reloads the owner and checks: not suspended, not deleted, same team, `can(owner, "update", collection)`, workspace switch on, collection active. Each inbound change creates a revision immediately with `sourceMetadata = { authType: "git", createdByName: <commit author name>, externalId: <commit id>, externalUrl: <commit URL> }`. If the document has edits newer than its latest revision, a revision for those is created first so human and Git changes are not merged into one entry. Commit author names are trimmed, stripped of control characters and limited to 255 characters. Commit author email is never read.
- **Rationale**: `documentUpdater` already applies Markdown through `DocumentHelper.applyMarkdownToDocument`, which normalises with `withTrailingNode`, updates collaborative state with `applyToState`, and the `Document` save hook publishes `APIUpdateExtension.notifyUpdate`, so open editors update without a reload (FR-023). The history UI already renders a suffix from `sourceMetadata.authType` (`authTypeSuffix` in `app/scenes/Document/components/History/utils.ts`), so *via Git* is one more entry plus the stated author name. `Revision.createFromDocument` currently sets only `authType`; it gains an optional metadata argument. Events carry the owner as `actorId` and `authType: "git"`, so the activity feed labels them *via Git* and the processors that send "X edited" notifications can exclude that auth type from being presented as a member's own edit (FR-025).
- **Alternatives considered**: A system user per link (rejected: Outline has no service-account concept, and FR-022 requires acting with the owner's authority). Matching commit email to members (rejected by the spec).
- **Risk**: `AuthenticationType` is also used to restrict which credentials a route accepts. `GIT` is never produced by the authentication middleware; the implementation must confirm no route lists "all types" in a way that would accept it.

## R10. Limits

| Limit | Value | Enforced in |
|---|---|---|
| Markdown files applied per run | 500 | run loop; run marked `truncated` |
| Markdown file size | 1 MB | `GitHttpClient` while reading |
| Image size | `AttachmentHelper.presetToMaxUploadSize(DocumentAttachment)` | provider read and `storeFromUrl` |
| Total bytes read per run | 100 MB | `GitHttpClient` per-run counter |
| Request timeout | 10 s | `GitHttpClient` |
| Webhook body | 5 MB | existing body parser |
| Webhook rate | 60 per minute per link; 30 failures per minute per IP | dedicated limiter |
| Error and test excerpt | 500 characters, plain text | `RedactionHelper.excerpt` |
| Runs returned per page | 25 | `pagination()` middleware |
| Run retention | 30 days | `CleanupGitSyncRunsTask` |
| Outbound debounce | 60 s per document | Redis key with `SET NX EX` |

- **Rationale**: FR-013 and FR-018 require limits; the spec left values to planning "in line with existing import limits". The first four can be overridden in the plugin's `env.ts`.

## R11. Outbound commits, echo prevention and conflicts

- **Decision**: `GitSyncDocumentProcessor` listens to `documents.publish`, `documents.update`, `documents.title_change`, `documents.move`, `documents.archive`, `documents.unarchive`, `documents.delete`, `documents.restore` and `documents.unpublish`. It ignores events with `authType: "git"`, finds a two-way active link for the document's current or previous collection, sets `gitSync:out:<documentId>` with `SET NX EX 60`, and when the key was new schedules `GitSyncOutboundTask` with a 60 second delay. The task reads the document's state at run time, renders OKF with `GitSyncFileHelper` (front matter from `OKFHelper`, body from `DocumentHelper.toMarkdown`), and:
  - skips when the rendered `contentHash` and path equal the stored pairing (this also stops inbound changes echoing back);
  - otherwise commits with a precondition on the stored `blobSha`. When the precondition fails or the blob at the head differs, it commits `<name>.outline-conflict.md` beside the untouched file and sets `conflictPath` on the pairing;
  - removes the file when the document is archived, deleted, unpublished or no longer in the collection;
  - records the new commit id and blob ids. Inbound skips any file whose blob id at `after` equals the stored `blobSha`, so Outline's own commits are not re-applied (FR-030).
  - Before an inbound change is applied to a document on a two-way link whose current rendered hash differs from the stored one (an Outline edit not yet committed), the Outline version is committed as the conflict copy first, then the Git version is applied.
  - The conflict notice clears when a later push removes the conflict file.
- **File content**: `OKFHelper.frontmatter` currently writes `generated.by` as `human:<email>`. The helper gains an option to write the member's id instead, used when the link's `authorEmailMode` is `anonymous`, so that the non-personal option is not defeated by the front matter. Images stay as Outline attachment URLs; binaries are not committed in v1 (keeps commits small and avoids a second write path; the spec does not require images to be written to Git).
- **Commit format**: author name = the document's last editor, author email = their email or, when the link's `authorEmailMode` is `anonymous`, `<userId>@users.noreply.<workspace host>`; committer = `Outline <noreply@<workspace host>>`; message `Update <path>` (or `Add`, `Move`, `Remove`).
- **Rationale**: FR-026 to FR-030. Blob-id comparison is independent of commit messages or trailers, which anyone can forge. Drafts never match the processor's publish or update-on-published conditions.
- **Alternatives considered**: A marker trailer in commit messages to detect Outline's commits (rejected: forgeable and fragile under squash merges). Three-way merge (rejected: out of scope in the spec).

## R12. Read-only content for *From Git only*

- **Decision**: A nullable `collections.gitSyncDirection` column is written in the same transaction as link creation, direction change and unlink. `isCollectionContentEditable(collection)` in `server/policies/utils.ts` returns false when it is `from_git`. The collection abilities `createDocument`, `updateDocument`, `deleteDocument` and the document abilities `update`, `move`, `archive`, `unarchive`, `delete`, `restore`, `publish`, `unpublish`, `createChildDocument` and `duplicate` (into the collection) include it. Commenting and reading are unchanged. When direction changes, `CollaborationAuthorizationProcessor`'s existing mechanism is used to re-authorise open editor connections.
- **Rationale**: FR-031. Policies are synchronous and evaluated on loaded models; the collection is already loaded wherever document policies run, so a column on it reaches the REST API, the collaboration server and MCP tools without each needing to query the link. The sync itself calls commands directly as the owner and is not subject to these route-level checks.
- **Alternatives considered**: Checking the link in each route (rejected: many write paths, easy to miss one). A client-only read-only state (rejected: not enforcement).

## R13. Ownership, pausing and notifications

- **Decision**: `GitSyncOwnershipProcessor` listens to `users.suspend`, `users.delete`, `users.demote`, `collections.remove_user`, `collections.remove_group`, `collections.add_user`, `collections.add_group`, `collections.permission_changed`, `groups.remove_user`, `groups.delete` and `teams.update`, and schedules `GitSyncOwnerCheckTask` for affected links. Which of these events a lowered membership permission emits was not traced during planning and must be confirmed when the processor is written; the run-time check does not depend on it. The task and every run call `gitSyncPauser.ensureActive`. On the first failure the link's state becomes `paused` with a `pausedReason`, a `gitSync.updated` event is written, and `GitSyncPausedNotificationsTask` emails the collection's managers with `GitSyncPausedEmail` (its `beforeSend` reloads the recipient and confirms they still manage the collection). Pending runs stay pending. `gitSync.takeOver` sets the caller as owner, clears the pause and inserts a `takeover` run that compares from `lastSyncedCommit` to the branch head, which also covers everything pushed while paused. The workspace switch being off pauses processing without changing link state, so links resume when it is turned on again.
- **Rationale**: FR-036, FR-037, SC-009. Checking at run time is the authoritative guard; the processor only makes the pause and the notification prompt.
- **Alternatives considered**: Reassigning to another manager automatically (rejected: the spec requires an explicit take-over).

## R14. Audit events, logging and redaction

- **Decision**: `GitSync.createWithCtx`, `updateWithCtx` and `destroyWithCtx` emit `gitSync.created`, `gitSync.updated` and `gitSync.deleted` through the existing `Event` model hooks, with `changes` listing changed setting names (and `tokenReplaced`, `secretRotated`, `takenOverFrom` booleans or ids, never values). Each finished run emits `gitSync.run` with link id, commit, files changed, duration and outcome. `RedactionHelper.redact(text, link secrets)` replaces the token, the secret, their base64 and URL-encoded forms, and any URL userinfo; it is applied to every error message, excerpt and logged URL. `Logger` calls pass link id, provider, method and redacted URL only.
- **Rationale**: FR-039, FR-040, SC-008. Excerpts are converted to plain text (tags and control characters removed) before truncation so server HTML is never rendered.

## R15. Presentation to readers, managers and anonymous visitors

- **Decision**: `presentGitSync(link, { isManager })` returns the reader fields always and adds `webhookUrl`, `lastError` detail, `showOnPublicShares` and `authorEmailMode` only for managers. `presentGitSyncRun(run, { isManager })` omits `error` detail and `skipped` paths for readers. The webhook secret is returned only by `gitSync.create`, `gitSync.rotateSecret` and `gitSync.revealSecret`. `shares.info` adds `gitSync: { repositoryUrl, branch, url }` to the public collection payload only when the link has `showOnPublicShares`. No Git sync route accepts share authentication.
- **Rationale**: FR-032 to FR-034. A single presenter with an explicit flag keeps the reader and manager views from drifting.
