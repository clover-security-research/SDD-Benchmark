# Research: Git-Backed Collections

**Feature**: `001-git-backed-collections` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question raised while filling the
plan's Technical Context. Nobody was available to answer questions, so each
decision below was made from the spec, the PRD deviations recorded in the
spec's Assumptions, and the existing code in this repository. Each entry gives
the decision, why it was chosen, and what else was considered.

---

## R1. Where the feature lives (core vs plugin)

**Decision**: Split the feature between core and a new `plugins/git-sync/` plugin:

- Core holds the persisted models (`server/models/GitLink.ts`,
  `GitSyncRun.ts`, `GitSyncedDocument.ts`), their migration, the policy
  (`server/policies/gitLink.ts`), shared enums and types
  (`shared/types/gitSync.ts`), the new `TeamPreference.GitSync` and the
  `collections.gitSyncDirection` column. Models in this repository are always
  registered in `server/models/index.ts`, and the webhooks plugin follows the
  same split (its `WebhookSubscription` model lives in core).
- The plugin holds the API router (`Hook.API`), tasks (`Hook.Task`),
  processors (`Hook.Processor`), provider adapters, presenters and the client
  settings UI. It is registered only when `GIT_SYNC_ENABLED` is true.

**Rationale**: This matches `plugins/webhooks` and `plugins/github`. It keeps
the beta gate in one place, and the core changes stay small: policy checks,
the denormalized collection column and the preference.

**Alternatives considered**: Everything in core under `server/routes/api/gitSync`.
This was rejected because the beta flag would need checks scattered through
core routes. Reusing the `Integration` model with a new `IntegrationService.Git`
was also rejected. `Integration` is team- or collection-scoped settings JSON,
it has no place for per-document mappings or a run history, and its
`authentication` relation is OAuth-shaped (scopes, refresh token).

---

## R2. Beta feature flag and workspace toggle (FR-001, FR-002)

**Decision**:

- **Beta flag**: The repository has no general feature-flag system. `TeamFlag`
  is a hidden numeric counter, and `PlanFeature` is plan-based. The "`gitSync`
  feature flag" is implemented as the plugin environment variable
  `GIT_SYNC_ENABLED` (boolean, default `false` during the beta), declared in
  `plugins/git-sync/server/env.ts` and marked `@Public` so the client can hide
  the UI. When it is false, the plugin registers nothing: no routes, tasks or
  processors.
- **Workspace toggle**: Add `TeamPreference.GitSync = "gitSync"` to
  `shared/types/team.ts`, defaulting to `true` in `TeamPreferenceDefaults`.
  Admins change it through the existing `teams.update` `preferences` payload.
  The toggle sits in **Settings → API & Access**, next to the MCP toggle, and
  is shown only when `env.GIT_SYNC_ENABLED`.
- **Single check**: `GitSyncHelper.isEnabled(team)` returns
  `env.GIT_SYNC_ENABLED && team.getPreference(TeamPreference.GitSync) !== false`.
  It is used by the policy, the webhook route, both tasks and the processors.
- **When disabled**: Links are kept. Webhooks with a valid signature get
  `202` but are not queued. Outbound tasks exit early. Read-only enforcement
  for *From Git only* collections stays in place (see R13).

**Rationale**: This follows the existing `TeamPreference.MCP` pattern, which
gates a whole capability with a workspace preference checked in policies.

**Alternatives considered**: Adding `TeamFlag.GitSync` for per-workspace beta
enrollment was rejected because flags are hidden counters with no admin UI or
API. A plan-based `PlanFeature` was rejected because the spec does not tie the
feature to a plan.

---

## R3. Provider access strategy

**Decision**: Define a `GitProvider` interface (`plugins/git-sync/server/providers/BaseGitProvider.ts`)
with five adapters.

| Capability | GitHub | GitLab | Gitea | Other Git server |
|---|---|---|---|---|
| Test / read repo | `GET /repos/{o}/{r}` + `GET /repos/{o}/{r}/branches/{b}` | `GET /projects/{id}` + `/repository/branches/{b}` | `GET /repos/{o}/{r}` + `/branches/{b}` | smart-HTTP `info/refs?service=git-upload-pack` |
| Branch head | branches API | branches API | branches API | `listServerRefs` |
| Compare | `GET /compare/{base}...{head}` (falls back to tree listing when there are more than 300 files or the base is missing) | `GET /repository/compare?from&to` | `GET /compare/{base}...{head}` | shallow fetch, then tree walk diff |
| Full tree | `GET /git/trees/{sha}?recursive=1` | `GET /repository/tree?recursive=true&ref=` (paginated) | `GET /git/trees/{sha}?recursive=true` | tree walk |
| Read blob | `GET /git/blobs/{sha}` | `GET /repository/blobs/{sha}/raw` | `GET /git/blobs/{sha}` | `readBlob` |
| Commit (multi-file, CAS) | Git Data API: blobs → tree → commit (`author`, `committer`) → `PATCH refs` with `force:false` | `POST /repository/commits` with `actions[]` and `last_commit_id` per file | `POST /repos/{o}/{r}/contents` (ChangeFiles) with per-file `sha`, `author`, `committer` | commit locally, then `push` (fast-forward only) |
| Webhook auth | `X-Hub-Signature-256` HMAC-SHA256 | `X-Gitlab-Token` equality | `X-Gitea-Signature` HMAC-SHA256 hex | `Authorization: Bearer <secret>` |

- The REST adapters call `server/utils/fetch.ts` directly, so SSRF filtering
  applies to every request. They reuse URL-building ideas from
  `plugins/gitea/server/gitea.ts` and `plugins/gitlab`. They do not reuse the
  unfurl integrations' OAuth tokens (the spec puts changes to those plugins out
  of scope).
- **Other Git server** uses **`isomorphic-git`** (new dependency, MIT, pure JS).
  It gets a custom `http` client that wraps `server/utils/fetch.ts`, so the
  same IP filtering, redirect rules and size limits apply. It also gets a
  per-run temporary directory under `os.tmpdir()` that is removed in `finally`.
  Fetches use `singleBranch: true`, `depth` bounded by the run, and `noTags`.

**Rationale**: FR-015 requires the provider's compare capability with the
link's own token. The REST APIs give exact changed-file lists and blob SHAs,
and the SHAs drive echo and conflict detection. Per-file compare-and-swap
(`force:false`, `last_commit_id`, `sha`) gives safe concurrent writes without
local clones for the three hosted providers.

**Alternatives considered**: Using `isomorphic-git` for every provider would
be uniform, but it needs clones for every run and ignores the spec's "provider
compare capability". Shelling out to the `git` binary was rejected because it
is not in the production image, and it bypasses `requestFilteringAgent`, which
breaks FR-009. Octokit (`@octokit/rest`) was rejected because only
`@octokit/auth-app` is present, and plain fetch keeps the four adapters
symmetric.

**Provider limitation recorded**: GitLab's commits API always sets the
*committer* to the token's account. The link form recommends a project or
group access token named "Outline", so the committer shows as "Outline". The
author is always set from the Outline editor (FR-029).

---

## R4. Outbound request safety (FR-009, edge cases "Private addresses" and "Redirects")

**Decision**:

- All provider and image requests go through `server/utils/fetch.ts` with the
  default `allowIPAddressList` (`ALLOWED_PRIVATE_IP_ADDRESSES`). Never pass
  `allowPrivateIPAddress: true`.
- Provider requests set `redirect: "manual"`. `GitHttpClient` follows at most
  3 redirects, and only when the redirect target has the **same scheme, host
  and port** as the link's repository URL. Otherwise it fails with a
  `GitSyncRedirectError` without sending the token. Every hop is re-validated
  by the filtering agent.
- Absolute image URLs reuse `TextHelper.replaceImagesWithAttachments` (without
  `base64Only`), which already downloads through the filtered fetch with
  attachment size limits.
- Blocked-address errors are mapped to a user-facing message: "The address
  of this Git server is not allowed. Self-hosted operators can allow it with
  `ALLOWED_PRIVATE_IP_ADDRESSES`."
- Response bodies are read with a byte limit while streaming (per AGENTS.md
  security rules): 5 MB for blobs, 2 MB for JSON API responses, and 500
  characters kept for error excerpts.

**Rationale**: This reuses the operator-controlled allow-list (spec deviation
from PRD §6.1) and prevents a manager from using *Test connection* to probe
internal services.

**Alternatives considered**: A separate Git-only allow-list would duplicate
configuration with no gain. Following cross-host redirects after stripping
`Authorization` was rejected because GitLab and Gitea can carry tokens in
custom headers, and a stripped request would fail anyway.

---

## R5. Credentials in URLs and secret storage (FR-005, FR-006, FR-007)

**Decision**:

- `GitUrlHelper.parse(input)` uses WHATWG `URL`. It requires `https:`, rejects
  empty hosts, strips `username:password`, removes a trailing `/`, keeps
  `.git`, and returns `{ url, host, path, credentials? }`. When credentials are
  present and no token is supplied, the password is used as the token. For
  GitLab deploy tokens it is stored together with the username, as HTTP Basic,
  in `accessToken` as `basic:<user>:<token>`.
- `GitLink.accessToken` and `GitLink.webhookSecret` are `BLOB` columns with
  `@Encrypted` (the same pattern as `WebhookSubscription.secret` and
  `IntegrationAuthentication.token`). The model's `toJSON` omits them, and
  presenters never read them.
- The webhook secret is 32 random bytes (`crypto.randomBytes`), hex-encoded.
  It is returned only in the `gitSync.create` and `gitSync.rotateSecret`
  responses.
- `gitSync.update` and `gitSync.test` compare the normalized `provider`,
  `host` and `path` with the stored values. If any of them changed and the
  request has no `accessToken` and no URL credentials, the request fails with
  `ValidationError("A new access token is required when the repository changes")`.
  When they change, the stored token is replaced and the webhook secret is
  regenerated (returned once).
- `GitRedactor.redact(text, secrets[])` removes URL userinfo, `Authorization`,
  `PRIVATE-TOKEN` and `X-Gitlab-Token` values, and every literal occurrence of
  the link's token and secret (plain and Base64 Basic forms). It is applied to
  error excerpts, `GitSyncRun.error`, `GitLink.lastError` and `Logger` extras
  before they are stored or logged.

**Rationale**: This reuses the existing encryption decorator and the
show-once pattern, and closes the token-redirection risk (spec safeguard
FR-007).

**Alternatives considered**: A separate `git_link_secrets` table was
considered. The secrets are already encrypted at rest and never presented, so
a second table only adds a join. The spec's "Git Link Secret" entity is the
pair of encrypted columns.

---

## R6. Webhook endpoint (FR-011 to FR-014)

**Decision**: `POST /api/gitSync.webhook?id=<linkId>`, mounted by the plugin
router. It is not authenticated as a user, it uses `rawBody`, and it does no
CSRF check, the same as `github.webhooks`.

1. A per-link rate limit runs first: a `RateLimiterRedis` on
   `Redis.ephemeralClient` with key `gitSync:webhook:<id>`, allowing 60
   requests per minute. The default per-IP limiter still applies.
2. The provider is detected from headers in this order, because Gitea also
   sends `X-GitHub-Event` and `X-Gogs-Event` for compatibility:
   `x-gitea-event` → Gitea, `x-gitlab-event` → GitLab, `x-github-event` →
   GitHub, none → Generic.
3. The link and its team and collection are loaded. A missing link, a missing
   or deleted collection, an archived collection, or a **detected provider
   that differs from `link.provider`** all return the same
   `401 Invalid signature` response as a bad signature. This reveals nothing
   about whether the link exists.
4. Signature verification uses `validateWebhook`-style logic with
   `secretKey: async (ctx) => link.webhookSecret`. GitHub and Gitea use HMAC
   over `rawBody` (GitHub strips the `sha256=` prefix). GitLab and Generic use
   `safeEqual` token comparison (`hmacSign: false`).
5. After authentication, `ping` events return `200`. Non-push events return
   `202 ignored`. The ref must equal `refs/heads/<link.branch>` (FR-014),
   otherwise `202 ignored`. Generic requests carry no ref and always queue a
   run, because the run re-reads the branch head.
6. If the workspace is disabled, the link is paused, or the owner is invalid,
   the response is `202` with nothing queued.
7. Otherwise a `GitSyncRun` is inserted (`trigger: webhook`, `status: queued`,
   `headCommitHint` taken from the payload but never trusted) and
   `GitSyncRunTask` is scheduled. The response is `202`.

**Rationale**: This satisfies FR-012 (no unsigned requests for hosted
providers) and FR-013, and keeps the body as a hint only (FR-015).

**Alternatives considered**: A secret in the query string for generic hooks
was rejected because query strings end up in access logs. A separate endpoint
per provider was rejected because the spec fixes a single URL shape.

---

## R7. Serialized, ordered runs per link (FR-016, FR-026, "Large changes")

**Decision**:

- `GitSyncRun` rows are the queue of record. `GitSyncRunTask.perform({ gitLinkId })`:
  1. Takes `MutexLock.acquire("gitSync:link:<id>", 10 min, { retryCount: 0 })`.
     If the lock is held, it reschedules itself with a 5 s delay and returns.
  2. Loads the oldest `queued` or `running` run for the link, ordered by
     `createdAt`. Consecutive queued inbound webhook runs are **coalesced**:
     the oldest is processed against the current branch head, and later queued
     webhook runs are marked `superseded`. Each run reads the real head, so the
     collection always ends at the latest head (Story 2, scenario 9).
  3. Processes up to `GIT_SYNC_BATCH_SIZE` (default 500) files per task
     invocation. Remaining work is stored on the run (`pendingPaths` JSONB),
     and the task reschedules itself while still holding ordering, because the
     run stays at the head of the queue.
  4. Only when the run's pending list is empty does it set
     `GitLink.lastSyncedCommit` to the run's `headCommit` (FR-026). It then
     marks the run `succeeded`, `partial` (some files warned or errored) or
     `failed`, and schedules itself again if more queued runs exist.
- The lock is extended while a batch runs (`MutexLock` extension on
  `Redis.ephemeralClient`, per AGENTS.md) and released in `finally`.
- Provider `429` and `5xx` responses throw a retryable error. Bull's
  exponential backoff (`attempts: 5`) applies, and `GitLink.lastError` is
  updated on each attempt. Runs for other links are unaffected because the
  locks are per link.
- Outbound document commits (R10) take the **same per-link lock**, so inbound
  and outbound never interleave.

**Rationale**: Bull has no per-key concurrency. A DB-backed queue plus a Redis
mutex gives ordering, survives restarts, and makes progress visible in the
panel (`processedCount` / `totalCount`).

**Alternatives considered**: A Bull queue per link was rejected because the
number of queues is unbounded. Postgres advisory locks were rejected because
they would hold a connection for the whole run, which can take minutes.

---

## R8. Inbound diff and file application (FR-015, FR-017 to FR-025)

**Decision**:

- **Diff**: `base = link.lastSyncedCommit`. If it is null (first import), or
  the provider says it is not an ancestor of the head (compare status
  `diverged` or `404`, or GitLab `compare_same_ref`/error), do a **full
  comparison**: list the head tree under `folder`, and diff it against all
  `GitSyncedDocument` rows by path and `blobSha`. Mapped paths that are
  missing from the tree become deletions.
- **Filtering** (`GitPathHelper`): normalize to POSIX. Reject any path that is
  not under `folder/`, contains `..` or empty segments, or is absolute. Reject
  tree entries with mode `120000` (symlink) or `160000` (submodule). Keep
  `*.md` / `*.markdown`. Image extensions are processed only when they are
  referenced. Skip other files with a warning. Skip blobs over
  `GIT_SYNC_MAX_FILE_SIZE` (default 5 MB) and Git LFS pointers (a body that
  starts with `version https://git-lfs.github.com/spec/v1`) with a warning.
- **Parsing**: reuse `DocumentConverter` / `BaseConverter.parseFrontmatter`.
  `title` comes from front matter, then falls back to the file name without
  extension (index files use the folder name). The Markdown body goes through
  `DocumentHelper.applyMarkdownToDocument` for updates, or `documentCreator`
  with `text` for new documents. Invalid YAML or a parse failure records a
  per-file error and the run continues (FR-026).
- **Nesting**: process paths sorted by depth, so parents exist first. The
  parent of `a/b/c.md` is the document mapped to `a/b/index.md`, or else the
  placeholder mapped to folder `a/b/`, which is created on demand with
  `isPlaceholder: true` and titled after the folder. `a/b/index.md` maps to
  the folder's parent document. If a placeholder exists when its `index.md`
  arrives, the placeholder is converted in place, so its identity is kept.
- **Matching order** (FR-018 to FR-020):
  1. Front matter `resource`: parse the URL. Accept it only if its origin
     equals `team.url`, and resolve the document by `urlId` (the last path
     segment), with `Document.findOne({ where: { urlId, teamId: link.teamId,
     collectionId: link.collectionId } })`. Anything else (another origin,
     another workspace, a document outside the collection, or not found) adds
     a warning and falls through to step 2. The other document is never loaded
     beyond this scoped query.
  2. An existing `GitSyncedDocument` for the same path.
  3. Create a new document.
- **Moves**: if the matched document's parent or path differs, call
  `documentMover` within the collection. Collection membership is never
  changed, because `resource` matches are restricted to the collection.
- **Deletes**: `document.archive(ctx)` for mapped documents whose file was
  removed. The query is restricted to `collectionId = link.collectionId`
  (FR-023). The mapping is kept with `deletedAt`, so a restored file can match
  it again.
- **Images**: relative references are resolved against the file's directory
  with `path.posix`. Results outside the repository root are ignored. The blob
  is read at the run's `headCommit` and stored with `attachmentCreator`
  (`AttachmentPreset.DocumentAttachment`, existing size limits). Absolute URLs
  use the existing URL-to-attachment pipeline. URLs that are already this
  instance's attachment redirects are left unchanged.
- **Transactions**: each file is applied in its own `sequelize.transaction`,
  so one failure does not roll back others. Document row locks follow the
  existing `documentUpdater` pattern (`LOCK.NO_KEY_UPDATE`).

**Rationale**: This implements the spec's security deviations (R8 step 1) and
partial-failure semantics while reusing the import, conversion and update
commands.

**Alternatives considered**: Running inbound changes through
`OKFAPIImportTask` / `ImportTask` was rejected. That pipeline creates
`Import` records shown in Settings → Import, and the spec's Open question 4
decided against that. It also only creates documents and cannot update in
place, move or archive.

---

## R9. Live updates and collaborative state (FR-022)

**Decision**: Apply inbound content through
`DocumentHelper.applyMarkdownToDocument(document, text, TextEditMode.Replace)`.
It already normalizes with `withTrailingNode` and calls
`DocumentHelper.applyToState`. Save inside a transaction that first takes the
document row lock (`LOCK.NO_KEY_UPDATE`) and rechecks `stateGeneration`. This
is the same flow as `documentUpdater`, which is called directly with the
owner's context. `Document`'s `afterSave` hook already calls
`APIUpdateExtension.notifyUpdate`, so open editors reload the state without a
page refresh.

**Rationale**: This follows the AGENTS.md rule for server-side content
replacement, and the existing API update path already handles
first-editor-initialization races.

**Alternatives considered**: Writing `content` without updating state was
rejected because open editors would overwrite it on their next save.

---

## R10. Outbound commits and debounce (FR-027 to FR-030)

**Decision**:

- **Trigger**: `GitSyncDocumentProcessor` (`Hook.Processor`) listens to
  `documents.publish`, `documents.update.debounced`, `documents.title_change`,
  `documents.move`, `documents.archive`, `documents.unarchive`,
  `documents.delete` and `documents.restore`. It ignores events whose
  `data.source === "git"` (echo guard 1). It looks up the link by
  `event.collectionId`. If the link is two-way, enabled and active, and the
  document is published, it calls
  `GitSyncOutboundTask.schedule({ gitLinkId, documentId, actorId }, { delay: 60_000, jobId: "gitSync:out:<link>:<doc>" })`.
  The deterministic `jobId` dedupes while the job is waiting, which gives at
  most one commit per document per 60 s. The task sets
  `removeOnComplete: true` and `removeOnFail: true` so later edits can enqueue
  again.
  - `documents.update.debounced` fires about 5 minutes after the last edit in
    production, which is too slow for SC-002. The processor therefore also
    listens to `documents.update` (fired on collaborative saves) and relies on
    the 60 s `jobId` debounce.
- **Task**: under the per-link lock, reload the link, the owner check (R12)
  and the document (`paranoid: false`). Build the file with
  `GitSyncSerializer.toFile(document)`: OKF front matter from
  `OKFHelper.frontmatter` (which already writes `resource`, FR-028) plus
  `DocumentHelper.toMarkdown(document, { commonMark: true })`.
- **Paths**: `GitPathHelper.pathFor(document)` builds a slugified title
  (reusing the export naming in `ExportDocumentTreeTask` /
  `serializeFilename`). A document with published children gets
  `<parentDir>/<name>/index.md`, and a leaf gets `<parentDir>/<name>.md`, under
  `folder`. Collisions get `-<urlId>`. When a leaf gains children, its file
  moves to `index.md` in the same commit.
- **Echo guard 2**: if `sha256(fileContent) === mapping.contentHash` and the
  path is unchanged, skip.
- **Conflict check**: read the head tree entry at the mapping's path. If it
  exists and its blob SHA differs from `mapping.blobSha` (the file changed on
  the branch since the last sync), do not touch it. Commit Outline's version
  to `<dir>/<name>.outline-conflict.md`, set `mapping.conflictPath` and
  `conflictAt`, and emit a `gitSync.conflict` websocket event to the
  document's editors. A later inbound sync that applies the file, or a later
  outbound commit after inbound catches up, clears the conflict.
- **Commit**: one commit per document. It contains the new file, a deletion
  of the old path on a move, and for archive or delete only the deletion.
  Author: `{ name: actor.name, email: actor.email }` (FR-029). Committer:
  `{ name: "Outline", email: GIT_SYNC_COMMITTER_EMAIL }`, defaulting to
  `noreply@<URL host>`. Message: `Update "<title>" from Outline` (or Move,
  Archive). The provider's per-file compare-and-swap rejects races. On a CAS
  failure, re-read the head and retry the conflict check once.
- **After commit**: update the mapping `path`, `blobSha` (from the provider
  response), `contentHash` and `lastSyncedCommit`. Do **not** update
  `GitLink.lastSyncedCommit`, because inbound owns that cursor. The push
  webhook for the new commit will arrive, and the inbound run skips the file
  because `blobSha` matches.
- If `document.updatedAt` advanced after the content was read, reschedule
  (same `jobId`, delay 60 s).
- **Drafts and other collections**: the processor exits when
  `!document.publishedAt`, the document is a template, or
  `document.collectionId !== link.collectionId`. A move *out* of the linked
  collection is treated as an archive (the file is removed). A move *in* is
  treated as a publish.

**Rationale**: This reuses the event bus and BaseTask's `jobId` dedupe, gives
two independent echo guards, and keeps the conflict model to "never overwrite
a changed file" as the spec requires.

**Alternatives considered**: Batching all documents into one commit per link
was rejected because the spec requires per-document debounce and authorship.
`documents.update.debounced` alone was rejected because it is too slow for
SC-002.

---

## R11. Inbound vs unsynced Outline edits (data-loss guard)

**Decision**: Before applying an inbound file to a document on a **two-way**
link, check for unsynced Outline edits. If the document's current serialized
hash differs from `mapping.contentHash` and an outbound job is pending or the
edit is newer than `mapping.updatedAt`, commit Outline's version as
`<name>.outline-conflict.md` in the same run, set the conflict notice, and
then apply Git's version. The Outline version also stays in revision history.

**Rationale**: The spec covers conflicts only for outbound commits, but "Git
wins silently" would lose edits. This keeps "never overwrite without a copy"
symmetrical.

**Alternatives considered**: Skipping the inbound file was rejected because
Outline would diverge from the branch and break G1.

---

## R12. Owner model, pausing and takeover (FR-021, FR-037, FR-039)

**Decision**:

- `GitSyncHelper.assertOwnerCanSync(link)` checks that `owner` exists, is not
  deleted or suspended, belongs to `link.teamId`, and passes
  `can(owner, "update", collection)`. For two-way links it also checks
  `can(owner, "export", collection)`. It runs at the start of every run and
  every outbound task. On failure it sets `status = paused` and
  `pausedReason = owner_access` (`gitLinks.pause` event), and nothing is
  applied.
- `GitSyncOwnerProcessor` re-evaluates every link the user owns or that
  belongs to the affected collection, so the panel shows *Paused* promptly
  even without pushes. It listens to `users.suspend`, `users.delete`,
  `users.demote`, `collections.remove_user`, `collections.remove_group`,
  `groups.remove_user`, `userMemberships.update` and `collections.archive`.
- `gitSync.takeOver({ id, accessToken? })` requires `can(user, "update", link)`
  and, for two-way links, `export`. It sets `ownerId`, optionally replaces the
  token, sets `status = active`, clears `pausedReason`, emits
  `gitLinks.take_over` and `gitLinks.resume`, and queues a manual run.
- Inbound commands run with
  `createContext({ user: owner, authType: AuthenticationType.APP, ip: null })`
  plus `ctx.state.gitSync = { commitSha, authorName }`, so events and revisions
  are marked (R14).

**Rationale**: This follows FR-039 (one-step offboarding) and does not depend
on processors alone, because the per-run check is authoritative.

---

## R13. *From Git only* read-only enforcement (FR-031)

**Decision**: Add a nullable `collections.gitSyncDirection` column (enum
`two_way` | `from_git`), kept in sync by `GitLink` lifecycle hooks in the same
transaction. Extend `isCollectionWritable(actor, collection)` in
`server/policies/utils.ts` to return `false` when
`collection.gitSyncDirection === GitSyncDirection.FromGit`. That one function
already gates `updateDocument` and `createDocument` on collections and
`update` on documents. Inbound sync is not blocked because it writes through
commands, not policies, after the owner check in R12. The collection
presenter exposes `gitSyncDirection`, so the client can show the notice
("This collection is synced from Git. Changes must be made in the
repository.") with an *Open in Git* link from `gitSync.info`.

Read-only stays in force while the link exists, even when paused or when the
workspace disables Git sync. Managers can unlink to make documents editable
(FR-031).

**Rationale**: Policies are synchronous and receive the collection already
loaded. A denormalized column avoids a join on every policy evaluation.

**Alternatives considered**: Including `GitLink` in collection scopes was
rejected because it adds a join to every collection query. Checking the link
in route handlers was rejected because it misses the collaboration server and
MCP edits.

---

## R14. Authorship of inbound revisions and events (FR-032, FR-033)

**Decision**:

- Extend `SourceMetadata` (`shared/types/attachments.ts`) with optional
  `gitCommitSha?: string` and `gitAuthorName?: string`. Existing fields are
  reused where they fit: `externalUrl` holds the commit URL.
- After each inbound content change, create a `Revision` immediately with
  `userId = owner.id` and `sourceMetadata = { gitCommitSha, gitAuthorName, externalUrl }`.
  The commit author's email is never used to look up users.
- Document events from a sync carry `data: { source: "git", commitSha, authorName }`.
  The activity feed and revision history UI (`app/components/RevisionListItem`
  / history) render "*{authorName}* via Git · `abc1234`" when the field is
  present.
- `RevisionCreatedNotificationsTask` and document update notifications skip
  events with `data.source === "git"`. Members get no notifications attributed
  to a commit author, and the owner is not spammed. Subscriptions still show
  the change in the activity feed.
- Audit events: `gitLinks.create`, `gitLinks.update`, `gitLinks.test`,
  `gitLinks.take_over`, `gitLinks.pause`, `gitLinks.resume`, `gitLinks.delete`,
  `gitLinks.rotate_secret`, `gitLinks.rotate_token`, with
  `modelId = link.id`, `collectionId` and `changes` listing field names only
  (never values for secrets). They are added to `server/types.ts` as
  `GitLinkEvent` and to the audit-log event list.

**Rationale**: This implements the spec deviation "authorship by email" while
reusing existing revision and event structures.

---

## R15. Visibility: badge vs panel (FR-034 to FR-036)

**Decision**: `gitSync.info({ collectionId } | { shareId, collectionId })`:

- It authorizes with `can(user, "read", collection)`, or for anonymous users
  with the existing share loader (`shareLoader`) that `shares.info` uses.
- It always returns `presentGitLinkBadge`: `repositoryUrl` (clean),
  `provider`, `branch`, `folder`, `webUrl` (*Open in Git*, built per provider
  as `<repo>/tree/<branch>/<folder>` or GitLab's `/-/tree/`), `lastSyncedCommit`,
  `lastSyncedAt`, and `status` (`up_to_date` | `syncing` | `failed` | `paused`)
  with `statusAt`.
- When `can(user, "update", link)` it also returns `presentGitLink`: owner,
  direction, `webhookUrl`, `lastError` (already redacted), and `policies`.
- `gitSync.runs` (manager only) returns paginated `GitSyncRun` records.

**Rationale**: Readers and share visitors only ever get the badge serializer,
so leaks by accident are impossible. The full presenter is a separate
function.

---

## R16. Limits and configuration

**Decision**: New plugin env (`plugins/git-sync/server/env.ts`):

| Variable | Default | Purpose |
|---|---|---|
| `GIT_SYNC_ENABLED` | `false` | Beta gate (R2), `@Public` |
| `GIT_SYNC_MAX_FILE_SIZE` | `5242880` | Per-Markdown-file limit (bytes) |
| `GIT_SYNC_BATCH_SIZE` | `500` | Files per batch (R7) |
| `GIT_SYNC_COMMITTER_EMAIL` | `noreply@<URL host>` | Committer email |

The debounce (60 s), the error excerpt length (500 characters), the webhook
rate limit (60 per minute per link) and the run-history retention (90 days,
via a new `CleanupGitSyncRunsTask` cron) are constants in
`shared/validations.ts` (`GitSyncValidation`) or the plugin.

---

## R17. Client architecture

**Decision**:

- `app/models/GitLink.ts` and `app/stores/GitLinksStore.ts` (registered in
  `RootStore`), and `app/models/GitSyncRun.ts` loaded on demand by the panel.
  Fetches use `KeyedCoalescedFetch` keyed by `collectionId` (AGENTS.md MobX
  rule).
- **Badge**: `app/scenes/Collection/components/GitSyncBadge.tsx`, rendered in
  `Header.tsx` and in the shared collection view. It uses
  `useComputed(() => gitLinks.forCollection(id))` with a keyed lookup (an
  `observable.map` by collectionId, so no scan of `orderedData`).
- **Panel**: `plugins/git-sync/client/GitSyncPanel.tsx`, a modal opened from
  the badge for managers. It shows recent runs, the owner, the webhook URL,
  rotate secret, take over and unlink. Errors are shown in a styled `<pre>`.
- **Link form**: `plugins/git-sync/client/GitLinkForm.tsx`, reachable from a
  new "Git sync" tab or item in the collection settings
  (`app/components/Collection/CollectionEdit.tsx` area / collection menu). It
  has a provider select, URL, token (password input), branch, folder,
  direction, the email-visibility warning, an inline *Test connection* result,
  and a one-time secret reveal with copy.
- **Notices**: *From Git only* and conflict notices go in
  `app/scenes/Document/components/Notices.tsx`. The conflict notice fetches
  `gitSync.conflict({ documentId })` only when
  `collection.gitSyncDirection === "two_way"` and the user can update the
  document. It updates live through the `gitSync.conflict` websocket event.
- All UI strings are wrapped with `t()` and extracted automatically.

---

## R18. Testing approach

**Decision**:

- Vitest, with collocated `*.test.ts` files. Server tests that mock modules
  start with `// @vitest-isolate true`.
- Provider HTTP is mocked at the fetch layer (the existing
  `server/utils/__mocks__` / `fetch-mock` style already used by `fetch.test.ts`
  and the gitea and gitlab plugin tests).
- `isomorphic-git` is tested against a local bare repository created in a tmp
  dir with `isomorphic-git` itself (the `http` client is stubbed to a
  file-backed transport).
- Security tests (SC-006): token, secret and URL credentials absent from every
  presenter output, `Logger` call, `Event.changes` and error excerpt; unsigned
  and wrongly signed webhooks rejected per provider; provider-header mismatch
  rejected; a forged `resource` pointing outside the collection does not touch
  the other document; private IPs blocked for test, sync and redirect.
- Concurrency tests: two runs on one link serialize (`MutexLock`), and an
  outbound commit during inbound waits.
- End-to-end check through the `verify-outline` skill against a Gitea
  container (see quickstart).
