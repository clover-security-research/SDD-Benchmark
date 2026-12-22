# Research: Git-Backed Collections

**Feature**: `001-git-backed-collections` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open technical point below was decided from the spec, the existing code in this repository and the rules in `AGENTS.md`. Each entry lists the decision, why it was chosen, and what else was considered.

## R1. Where the code lives

- **Decision**: A new plugin `plugins/git-sync/` holds the API router, provider clients, tasks, processors, env settings and the admin settings page. The Sequelize models, migration, policy and the badge fields in the collection presenter live in core (`server/models/`, `server/migrations/`, `server/policies/`, `server/presenters/`), the same split used by `plugins/webhooks` and `server/models/WebhookSubscription.ts`. Collection-scoped UI (badge, sync dialog, document notices) lives in `app/`, because client plugins can only add settings pages, importers, icons and mention providers (`app/utils/PluginManager.ts`).
- **Rationale**: Matches how existing integrations are packaged, keeps the feature removable, and lets the plugin register only when enabled.
- **Alternatives considered**: (a) Reusing `Integration` + `IntegrationAuthentication` with a new `IntegrationService.GitSync`. Rejected: integration settings are a loosely typed JSON blob, the integrations list is visible to more people than collection managers, and per-link state (cursor, pause, runs, file mappings) does not fit. (b) Putting everything in core. Rejected: no reason to load the code when the feature is off.

## R2. Feature flag and workspace toggle

- **Decision**: Two layers. (1) Operator flag `GIT_SYNC_ENABLED` in `plugins/git-sync/server/env.ts` (boolean, default `false` for the design-partner beta from 5 January 2027, changed to default `true` in 1.14). When false, the plugin registers nothing and the collection presenter omits `gitSync`. (2) Workspace toggle `TeamPreference.GitSync = "gitSync"` in `shared/types/team.ts`, default `true` in `TeamPreferenceDefaults`, saved through the existing `teams.update` preferences path.
- **Where the toggle is shown**: The spec says "Settings → Features", which does not exist in this codebase. The toggle is placed on a new admin settings page **Settings → Git sync** registered by the plugin's client (`Hook.Settings`, group "Workspace"), which also lists the workspace's linked collections with owner and paused state so admins can find links to reassign during offboarding.
- **Rationale**: There is no per-workspace feature flag system in the repository (`server/middlewares/feature.ts` checks team preferences only), and env-gated plugin registration is the established pattern (`plugins/github/server/index.ts`).
- **Alternatives considered**: A new generic feature flag service. Rejected as out of scope.

## R3. Talking to Git providers

- **Decision**: Use the providers' REST APIs only (no `git` binary, no clones). One small client per provider behind a common interface in `plugins/git-sync/server/providers/`:

  | Operation | GitHub (`/repos/{o}/{r}`) | GitLab (`/api/v4/projects/{id}`) | Gitea / Other (`/api/v1/repos/{o}/{r}`) |
  |---|---|---|---|
  | Test connection / repo info | `GET /repos/{o}/{r}` | `GET /projects/{path}` | `GET /repos/{o}/{r}` |
  | Branch head | `GET /branches/{b}` | `GET /repository/branches/{b}` | `GET /branches/{b}` |
  | Compare / ancestry | `GET /compare/{base}...{head}` | `GET /repository/compare?from&to` + `merge_base` | `GET /compare/{base}...{head}` |
  | List folder tree | `GET /git/trees/{sha}?recursive=1` | `GET /repository/tree?recursive&path&ref` (paginated) | `GET /git/trees/{sha}?recursive=1` |
  | Read file at commit | `GET /contents/{path}?ref` (raw media type) | `GET /repository/files/{path}/raw?ref` | `GET /raw/{path}?ref` |
  | Blob SHA of path | `GET /contents/{path}?ref` | `GET /repository/files/{path}?ref` (`blob_id`) | `GET /contents/{path}?ref` |
  | Commit changes | Git Data API: blobs → tree → commit → `PATCH refs/heads/{b}` (fast-forward only) | `POST /repository/commits` with `actions[]` and `last_commit_id` | `POST /contents` (ChangeFiles, Gitea ≥ 1.20) with per-file `sha` |

  API base: GitHub `https://api.github.com` for `github.com`, otherwise `https://{host}/api/v3` (GitHub Enterprise Server). GitLab `https://{host}/api/v4`. Gitea and *Other Git server* `https://{host}/api/v1`. Repositories are assumed to be at the server root (no sub-path installs) in v1.
- **Rationale**: REST APIs work through Outline's filtered `fetch`, need no disk or process sandboxing, and expose exactly the checks the spec requires (branch membership, ancestry, blob SHAs for conflict detection). The spec already defines *Other Git server* as Gitea-compatible.
- **Alternatives considered**: `isomorphic-git` or shelling out to `git`. Rejected: cloning large monorepos to read one folder, disk usage on workers, and no way to route Git smart-HTTP through the request-filtering agent with per-redirect checks. `@octokit/rest` for GitHub. Rejected: adds a dependency for a handful of calls and would bypass `server/utils/fetch.ts`.

## R4. Outbound request safety (FR-008, FR-009, FR-010, FR-023)

- **Decision**: Every provider and image request goes through `server/utils/fetch.ts`, which applies the request-filtering agent (private, loopback, link-local and reserved ranges blocked; `ALLOWED_PRIVATE_IP_ADDRESSES` honored) to the resolved address of every connection. Authenticated provider calls use `redirect: "manual"` and treat any 3xx as an error, so a token is never forwarded to a redirect target. Each request has a 15 s timeout. Response bodies are read as a stream with a byte cap (per-file cap and a remaining-run budget) and the stream is destroyed as soon as the cap is crossed; nothing is buffered then truncated. A link's token is bound to the origin (scheme + host + port) of its repository URL; any update that changes the origin clears the stored token and requires a new one before the link can be saved.
- **Error reporting**: A `GitSyncError` carries `operation` (e.g. `getBranch`, `compare`, `readFile`, `commit`), HTTP `status`, and a `summary` chosen from a fixed classification (`unauthorized`, `forbidden`, `not_found`, `rate_limited`, `not_a_git_api` when the response is HTML or not JSON, `server_error`, `network`, `address_not_allowed`, `limit_exceeded`, `conflict`). The raw remote body is never stored or returned (FR-008, FR-014). Messages pass through the existing log sanitization, and URLs are logged without credentials or query strings.
- **Alternatives considered**: Showing a truncated raw response body. Rejected by the spec (redacted summary only).

## R5. Webhook endpoint and verification (FR-016 – FR-018, FR-022)

- **Decision**: `POST /api/gitSync.webhook?id=<linkId>`, unauthenticated, no CSRF (no cookie transport). The `webhookPath` matcher in `server/routes/api/index.ts` is extended to `/\.webhooks?$/` so the route receives `ctx.request.rawBody`; the git-sync route adds its own byte limit (`GIT_SYNC_WEBHOOK_MAX_BODY_BYTES`, default 2 MiB, 413 when exceeded). Steps, in order:
  1. Per-link rate limit using `RateLimiter` on `Redis.ephemeralClient` with key `gitSync:webhook:<id>` (default 60 requests/minute, 429 when exceeded).
  2. Load link, collection and team. Unknown link, deleted or archived collection, workspace toggle off or plugin disabled → `401` with the same body as a bad signature, so link existence is not revealed.
  3. Verify by the **link's configured provider**, never by request headers: GitHub `X-Hub-Signature-256` HMAC-SHA256 of raw body; Gitea `X-Gitea-Signature` HMAC-SHA256 hex of raw body; GitLab `X-Gitlab-Token` equal to the secret; *Other Git server* `Authorization: Bearer <secret>` (Forgejo, Gitea and Gogs can set an Authorization header on webhooks). All comparisons use `safeEqual`. Missing header → reject.
  4. Event filter: GitHub `X-GitHub-Event: push`, Gitea `X-Gitea-Event: push`, GitLab `X-Gitlab-Event: Push Hook`; generic payloads must have `ref`, `before`, `after`. Non-push → `202` and nothing queued. `ref` must equal `refs/heads/<link branch>`, else `202` and nothing queued.
  5. Validate `after` (and `before`) as 40- or 64-hex SHAs, then schedule `GitSyncInboundTask` with `jobId = gitSync:inbound:<linkId>:<after>` (dedupes provider redeliveries) and respond `202`.
- **Rationale**: Implements the clarification that the configured provider decides the check, rejects unauthenticated generic hooks, and enforces size limits before parsing.
- **Alternatives considered**: Header-based provider detection from the PRD. Rejected by the spec.

## R6. What a push applies (FR-019 – FR-021, FR-036)

- **Decision**: The payload is a trigger, not a source of truth. File lists in the payload are ignored for every provider. A run:
  1. Asks the provider whether `after` is on the linked branch: `compare(after, branchHead)` must be `identical` or `behind` (i.e. `after` is reachable from the head). For generic hooks it also checks that `before` is an ancestor of `after` (zero SHA allowed only for branch creation). Failure → run recorded as `failed` with reason `commit_not_on_branch`, nothing applied.
  2. If `after` is already an ancestor of, or equal to, `lastSyncedSha`, the run is `skipped` (an older push arriving late, or a redelivery).
  3. Computes changes with `compare(lastSyncedSha, after)` restricted to the linked folder (added, modified, renamed, removed). If `lastSyncedSha` is not an ancestor of `after` (force push), or there is no cursor, it does a full reconcile from the folder tree at `after`, archiving mapped documents whose files no longer exist.
  4. Applies changes, then sets `lastSyncedSha = after`. On failure the cursor is not moved, so the next push re-applies everything since the last success (spec edge case).
- **Ordering**: All work for one link, inbound and outbound, runs under a Redis `MutexLock` keyed `gitSync:link:<id>` on `Redis.ephemeralClient`, extended while the run is active. A task that cannot get the lock throws a retryable error and Bull retries it with backoff. Because each run moves the cursor forward to a verified commit and skips commits at or behind the cursor, processing order cannot leave older content on top of newer content (FR-021, story 2 scenario 8).
- **Own commits (FR-036)**: Every successful outbound commit stores the new blob SHA in the file mapping. Inbound skips any changed file whose blob SHA equals the mapping's `blobSha`, so Outline's own commits never create revisions. Commit message trailers are not trusted because anyone can write them.
- **Retries**: Provider errors that are `rate_limited`, `server_error` or `network` are retried 5 times with exponential backoff starting at 30 s (Bull `attempts`/`backoff` via the task's `options`). After the final attempt the run is `failed` and `lastError` is set.
- **Alternatives considered**: Trusting `commits[].added/modified/removed` from the payload (PRD). Rejected: forged or fork-sourced payloads could name arbitrary files and SHAs, GitHub truncates the commit list, and payload-only diffs cannot recover missed pushes.

## R7. Applying a file to Outline (FR-024 – FR-032)

- **Decision**:
  - **Scope**: Only paths under the linked folder. Files read: `*.md` / `*.markdown` and image types in `AttachmentValidation.imageContentTypes`. Ignored: `*.outline-conflict.md` (Outline's own conflict copies), the folder-root `index.md` that OKF exports write as a bundle listing when it only has `okf_version` front matter, hidden files and anything else.
  - **Parsing**: Front matter parsed with `js-yaml` `load` using `JSON_SCHEMA` (no custom tags) and only `title` (string) and `resource` (string) are read; all other keys are ignored (edge case). Invalid YAML or invalid UTF-8 (`TextDecoder` with `fatal: true`) → file skipped and listed in run errors, rest of the run continues.
  - **Tree**: `dir/index.md` is the parent document for `dir/`. For compatibility with existing OKF exports, a `name.md` next to a `name/` folder is also treated as that folder's parent (the rule `MarkdownAPIImportTask` already uses). A folder with neither gets a generated parent titled with the folder name. Siblings are ordered by file name.
  - **Matching** (in order): (1) `resource` URL whose origin is the workspace URL and whose path resolves (via `/doc/<slug-or-urlId>`) to a document whose `collectionId` is the linked collection — the loaded document's `id` is used from then on; (2) existing file mapping by path (or previous path for renames); (3) create a new document. Duplicate `resource` within a run: first by path order wins, the rest are treated as having no `resource` and reported.
  - **Conversion and sanitization**: `DocumentConverter.convert(markdown, fileName, "text/markdown")`, the same converter as Markdown and OKF imports, so the parser schema drops unsupported nodes and links are sanitized on render as for other imports.
  - **Writes**: New documents through `documentCreator` (published into the linked collection, `parentDocumentId` from the tree). Existing documents through `documentUpdater` with `text` in `replace` mode, which normalizes with `withTrailingNode`, applies to collaborative state with `DocumentHelper.applyToState` under a `NO_KEY_UPDATE` row lock, and reaches open editors (FR-028). Moves through `documentMover`. Removals through `document.archiveWithCtx`. Each file is its own transaction so one bad file does not roll back the run.
  - **Authorship (FR-029)**: The context user is the link owner with `authType` unchanged (`APP`). Immediately after a content change the task creates a `Revision` with `sourceMetadata.git = { linkId, sha, authorName, authorEmail }`. `RevisionsProcessor` later sees identical content and does not add a second revision. Events emitted for the change carry `data.source = "git"` so the outbound processor ignores them. No other member is set as actor, collaborator or mention author.
  - **Images (FR-030, FR-031)**: Relative references are resolved with `path.posix.normalize(path.posix.join(dirOfFile, ref))`; if the result leaves the linked folder or is not a supported image type it is left unchanged. Otherwise the blob is read at the same commit (counts against run byte budget, capped at `FILE_STORAGE_UPLOAD_MAX_SIZE`) and stored through `attachmentCreator` as the owner. Absolute references are copied only if `new URL(ref)` succeeds with protocol `http:`/`https:` and a hostname, through `Attachment` + `UploadAttachmentFromUrlTask` / `FileStorage.storeFromUrl` with `imagesOnly` and `maxUploadSize`, which already use filtered `fetch`. URLs that already point at this workspace's attachments (`signedUrlToAttachmentUrl` / `attachments.redirect`) are kept as stable attachment redirects and not re-downloaded. `isExternalUrl` is not used as proof that a URL is downloadable.
- **Alternatives considered**: Running the existing import pipeline (`ImportTask` waves) for the first import. Rejected: it is built for uploaded ZIPs, creates `Import` rows shown in Settings → Import (spec says the first import is a sync run), and cannot do in-place updates.

## R8. Outbound commits (FR-033 – FR-035)

- **Decision**:
  - **Trigger**: `GitSyncDocumentProcessor` handles `documents.publish`, `documents.update`, `documents.title_change` and `documents.move` for published, non-template documents whose collection has a *Two-way* link, ignoring events with `data.source = "git"`. It schedules `GitSyncOutboundTask` with a 60 s delay and the event's `createdAt`. On run, the task exits if `document.updatedAt` is later than that `createdAt` (same distributed debounce as `DebounceProcessor`), giving one commit per document 60 s after the last change.
  - **Content**: `DocumentHelper.toMarkdown` body, prefixed by `OKFHelper.frontmatter` with a new option controlling `generated.by`: `human:<display name>` by default, `human:<email>` only when the link's `includeEditorEmails` is on, because the current helper writes the editor's email into a file that may be public. `resource` is always the document's canonical URL. Attachment images remain absolute Outline attachment redirect URLs; binary files are not committed in v1.
  - **Path**: A document keeps the path in its mapping (title changes do not rename files, title lives in front matter). New documents: `<parentDir>/<serializeFilename(title)>.md`, where `parentDir` is the folder of the parent's `index.md`, or `<parent file name without .md>/` for a parent stored as a plain file (export-compatible layout, so the parent is not renamed). Collisions and reserved OKF names get ` (n)` suffixes, as in `ExportDocumentTreeTask`. Moves in Outline keep the base name and change the directory to the new parent's.
  - **Conflicts**: Before committing, the task reads the current blob SHA at the branch head. If it differs from the mapping's `blobSha` (the file changed in Git since the last sync), the Outline version is committed as `<name>.outline-conflict.md` next to it, the mapping records `conflictPath` and `conflictAt`, and the original file is not touched. The provider's compare-and-swap (`sha` on GitHub/Gitea, `last_commit_id` on GitLab, fast-forward-only ref update on GitHub) closes the race between the check and the write; a CAS failure is retried once from the top, then treated as a conflict.
  - **Identity (FR-034)**: author name = editor's name; author email = `<userId>@users.noreply.<workspace host>` unless `includeEditorEmails`; committer `Outline <noreply@<workspace host>>`. Message: `Update <path> from Outline` plus `Outline-Document: <document URL>` trailer.
  - **Not propagated in v1**: archiving, deleting or unpublishing a document in Outline does not delete its file in Git. If the file later changes in Git, the mapping to a deleted document is dropped and the file creates a new document. Existing unmapped documents in a newly linked collection are committed the first time they are published, edited or moved.
- **Conflict notice lifetime**: Cleared when an inbound run applies a newer version of the original file, or when a collection manager dismisses it (`gitSync.dismissConflict`).
- **Alternatives considered**: Batching all edits into one commit per link. Rejected: spec asks for one commit per document. Committing images into the repository. Deferred, as it doubles storage and needs LFS policies.

## R9. Ownership, pausing and take over (FR-027, FR-037, FR-038)

- **Decision**: `GitLink.ownerId` is the creator. Eligibility (`GitSyncOwnerHelper.isOwnerEligible`) = owner exists, not suspended, not deleted, same team, and `can(owner, "update", collection)`. It is checked at the start of every run in both directions (authoritative). `GitSyncOwnerProcessor` also re-evaluates affected links on `users.suspend`, `users.delete`, `users.demote`, `collections.remove_user`, `collections.add_user` (permission change), `collections.remove_group`, `groups.remove_user` and `groups.delete`, and sets `pausedAt` / `pausedReason` so the badge shows the paused state within seconds (SC-007). Paused links reject nothing at the webhook (so pushes are not lost), but runs exit early as `skipped (paused)` without moving the cursor. `gitSync.takeOver` sets `ownerId` to the caller, clears the pause and schedules a catch-up inbound run from `lastSyncedSha` to the branch head.
- **Alternatives considered**: Continuing under the suspended owner (PRD). Rejected by the spec.

## R10. Unlink and collection deletion (FR-039, FR-040)

- **Decision**: `gitSync.delete` hard-deletes the link (credentials gone with the row; runs and mappings cascade). Queued tasks reload the link first and exit if it is missing, and the webhook returns 401 for a missing link. `collections.delete` (collections are paranoid, so DB cascade does not fire) is handled by `GitSyncCollectionProcessor`, which deletes the link. Archived collections keep their link, but webhooks and runs are ignored while archived.

## R11. Visibility and presenters (FR-013 – FR-015)

- **Decision**: `presentCollection` adds `gitSync` with only `{ provider, repositoryUrl, branch, lastSyncedSha, lastSyncedAt, commitUrl, openUrl, paused, direction }` for anyone who can read the collection and for public shares (`isPublic`). Manager-only data comes from `gitSync.info` / `gitSync.runs`, guarded by the `GitLink` policy. `presentGitLink` never includes `token` or `webhookSecret`; `gitSync.create` and `gitSync.rotateSecret` responses add `webhookSecret` once. A presenter test asserts that encrypted fields never appear in any presenter output. When a run finishes, `WebsocketsProcessor` handles `gitLinks.sync` by sending the public badge (same fields) to the collection's channel, so open collection pages update without reload; manager-only fields are never sent over that channel.

## R12. Limits (spec assumption "Limits")

| Setting (plugin env) | Default | Applies to |
|---|---|---|
| `GIT_SYNC_ENABLED` | `false` (beta), `true` from 1.14 | Plugin registration |
| `GIT_SYNC_WEBHOOK_MAX_BODY_BYTES` | 2 MiB | Webhook request body |
| `GIT_SYNC_WEBHOOK_RATE_LIMIT` | 60 / minute / link | Webhook |
| `GIT_SYNC_MAX_FILES_PER_RUN` | 1,000 | Changed files (or tree entries on full reconcile) |
| `GIT_SYNC_MAX_FILE_BYTES` | 1 MiB | Each Markdown file |
| `GIT_SYNC_MAX_RUN_BYTES` | 100 MiB | Total bytes read per run, Markdown + images |
| `GIT_SYNC_REQUEST_TIMEOUT_MS` | 15,000 | Each provider request |
| Test / create / update | `RateLimiterStrategy.TenPerMinute` per user | FR-012 |

When the changed-file count or byte budget would be exceeded, the run stops reading, records `failed` with `limit_exceeded`, applies nothing, and keeps the cursor (spec edge case). To make "applies nothing" hold, a run reads and validates every file before the first write.

## R13. Webhook secret, token storage and URL credentials (FR-005, FR-006)

- **Decision**: `token` and `webhookSecret` are `DataType.BLOB` columns with the existing `@Encrypted` decorator (AES-256-CBC with `SECRET_KEY`). The webhook secret is 32 random bytes, hex encoded. The repository URL is parsed with `new URL()`, must be `https:` with a hostname, no query or fragment; `username`/`password` are moved out (password, or username when no password, becomes the token if no token was given) and the stored URL is rebuilt without them. Event `changes` list field names only.

## R14. Testing approach

- **Decision**: Vitest, collocated `*.test.ts`. Provider clients are tested with the existing `msw` server in `server/test/msw.ts`, which intercepts the real `server/utils/fetch` path, so no `vi.mock` is needed. Any test that does use `vi.mock` or `vi.resetModules` starts with `// @vitest-isolate true`. Route tests use the existing server test helpers (`getTestServer`, `buildCollection`, `buildUser`, and a new `buildGitLink` in `server/test/factories.ts`). Inbound and outbound tasks are tested with a fake provider implementing the provider interface. Concurrency tests cover two inbound runs for one link and an Outline edit racing an inbound run.

## Resolved unknowns

All Technical Context items are resolved; no `NEEDS CLARIFICATION` remains.
