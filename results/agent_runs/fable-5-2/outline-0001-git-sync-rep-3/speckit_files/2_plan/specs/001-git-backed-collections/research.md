# Phase 0 Research: Git-Backed Collections

**Feature**: `001-git-backed-collections` | **Date**: 2026-12-21

Nobody was available to answer questions during planning. Every choice below was made from the specification and from what the repository already does, and is recorded here so it can be challenged. Items that still need a human decision are listed under [Open items](#open-items); none of them blocks task generation.

## R1. How Outline talks to the Git server

- **Decision**: Speak the Git smart HTTP protocol with `isomorphic-git` (new dependency, pure JavaScript), using a custom HTTP client that sends every request through `server/utils/fetch.ts`. Each sync run works in a temporary directory that is removed when the run ends. Fetches are shallow (`singleBranch`, `depth` 50).
- **Rationale**: One transport covers GitHub, GitLab, Gitea and "Other Git server" (FR-005, G6). It gives the commit author and committer control required by FR-032, a tree to compare against (FR-018), and a non-fast-forward rejection that is the basis of conflict detection (FR-033). Because the HTTP client is ours, every request, including redirects, goes through the existing request-filtering agent and `ALLOWED_PRIVATE_IP_ADDRESSES` (FR-009).
- **Alternatives considered**:
  - *Provider REST APIs* (the repository already depends on `octokit`): three implementations plus nothing for "Other Git server"; different limits and truncation rules per provider.
  - *Shelling out to the `git` binary*: `git` resolves DNS and follows redirects itself, so the outbound-request protection would not apply; it also needs the binary in every deployment image and puts the token in process arguments or config.
- **To verify during implementation**: pin the current `isomorphic-git` 1.x release with `yarn add`, and confirm its `http` plugin contract (streamed request and response bodies) against the installed version's documentation.

## R2. Keeping the access token on the server it was saved for

- **Decision**: The transport's HTTP client adds the `Authorization` header itself, and only when the request's origin equals the origin of the link's stored repository URL and the request path starts with the repository path. Requests use `redirect: "manual"`; a redirect to the same origin is followed (and filtered again), a redirect to any other origin fails the run with `redirect_not_permitted`. The credentials row also stores the repository URL it was saved for, and the transport refuses to run when that differs from the link's URL.
- **Rationale**: FR-012 and User Story 6 scenario 5. Checking at the point of use means a later bug in the update route cannot send a token to a new host.
- **Basic-auth user name**: `x-access-token` for GitHub, `oauth2` for GitLab, the token itself for Gitea, and for Other Git server the user name taken from an embedded-credential URL or entered in the form (default `git`).
- **Alternatives considered**: letting `node-fetch` follow redirects (it forwards headers set by the caller on same-host redirects only, but the rule is not ours to control and differs between versions).

## R3. Deciding what a push changed

- **Decision**: A push notification is an authenticated trigger, not a description of changes. For each run the worker fetches the branch, picks the target commit, lists the Markdown files under the linked folder in that commit's tree, and compares paths and blob identifiers with the link's stored manifest (`git_synced_documents`). Differences are the changes to apply.
  - The target commit is the notification's `after` commit when it is in the fetched history and is a descendant of the link's last synced commit. If it is the last synced commit or an ancestor of it, the run ends as a no-op. If it cannot be found (force push, branch re-creation, generic hook without a payload), the target is the branch head.
- **Rationale**:
  - Satisfies FR-018 in all three of its cases with one code path; the payload's file list is never needed, so truncated or omitted lists cannot cause missed files.
  - Applying a push twice has no effect (FR-020), and a replayed old notification cannot roll documents back, because its commit is not new.
  - Outline's own commits come back as a notification for a commit that is already the last synced commit (FR-034).
  - File paths come from the Git tree, not from the request body, so crafted paths in a payload are never used. Paths are still normalized and checked against the folder (FR-019).
- **Alternatives considered**: applying the `added`/`modified`/`removed` lists from the payload (provider-specific, truncated on large pushes, absent for generic hooks, and replayable).

## R4. Ordering and serialization per link

- **Decision**: The webhook route inserts a `git_sync_runs` row with status `pending` and schedules `GitSyncTask` for the link. The task takes a Redis `MutexLock` keyed by link, then processes that link's pending runs oldest first until none remain. A task that cannot take the lock exits; the holder re-checks for pending runs before releasing. Outbound work uses the same lock and the same run table.
- **Rationale**: FR-020. The database row is the ordered queue, so order does not depend on Bull job timing or worker count. `MutexLock` is the documented choice when the protected routine makes network calls.
- **Retries**: a failed run is retried with exponential back-off (Bull `attempts: 5`). After the fifth consecutive failure the link's state becomes `failing` and managers are notified; the next successful run sets it back to `active`.

## R5. Detecting changes and conflicts without churn

- **Decision**: For each synced document the manifest stores the Git blob identifier of its file (`blobSha`) and a hash of the Markdown that Outline produced for the document at the last sync (`contentHash`).
  - *Git changed* means the blob at the path differs from `blobSha`.
  - *Outline changed* means the document's current serialized Markdown hashes differently from `contentHash`.
  - Inbound applies a file when Git changed. Outbound commits a document when Outline changed.
  - When both changed on a two-way link: the file in Git is left as it is, the Outline version is committed beside it as `<name>.outline-conflict.md`, a revision of the Outline version is kept, the document is then updated to the Git version, and the document carries a conflict notice until the conflict file no longer exists on the branch.
- **Rationale**: Markdown to ProseMirror to Markdown is not byte-identical. Comparing Outline's output with the Git file directly would make Outline re-commit every file it imports. Two independent fingerprints avoid that and give an exact definition of "changed since the last sync" for FR-033.
- **Why the document takes the Git version in a conflict**: the specification says the Git file is not overwritten and nothing is lost, but not what the document shows. Taking the Git version keeps both sides converging (G1, SC-004); the Outline version survives as the conflict file and as a revision.
- **Push races**: if the push is rejected because the branch moved, the run fetches again, re-evaluates and retries, at most three times.

## R6. Confining changes to the linked collection

- **Decision**: All reads and writes in the apply pipeline go through one helper that adds `teamId` and `collectionId` of the link to every document query. A `resource` value is used only if its origin equals the workspace URL, its identifier resolves through that scoped query, and the document is not permanently deleted. Parent documents are taken only from the link's manifest. Anything else creates a new document in the linked collection and records a warning.
- **Rationale**: FR-022, FR-023, SC-008. The commands the pipeline calls (`documentCreator`, `documentUpdater`, `documentMover`, `archiveWithCtx`) do not authorize by themselves, so the scope has to be enforced by the caller. A document outside the collection is never loaded, so it cannot be read, moved or revealed, whatever the owner may access.
- **Authority**: before each run, and again before each document's write transaction, the worker checks that Git sync is on for the workspace, the collection is active, and the owner is an active member for whom `can(owner, "update", collection)` holds (the existing Manage rule). If not, the run stops and the link is paused (FR-024, FR-037, SC-010).

## R7. Authorship

- **Decision**:
  - The commit that last touched a file within the fetched history supplies the author name and email. Beyond the fetched depth the target commit's author is used.
  - A member is matched by exact, case-insensitive email equality within the workspace, and must not be suspended or deleted.
  - `Revision.userId` and `Document.lastModifiedById` are the matched member, or the link owner when there is no match. `Revision.sourceMetadata.git` holds `{ commit, authorName, linkId }`. The commit email is not stored on revisions.
  - Events are written with the link owner as `actorId` and with `data.git = { commit, authorName, userId }`. History and activity render the attributed user with a *via Git* label.
  - The attributed member is not added to `collaboratorIds` and is not subscribed to the document.
- **Rationale**: FR-028, FR-029, deviation D6. Keeping the owner as the event actor means every downstream processor that acts on behalf of an actor sees the identity that actually holds the authority; the named member is display information only.
- **Outbound**: author is the document's last editor (name and email), committer is `Outline <noreply@{workspace host}>`. An editor without an email is written as `{userId}@users.noreply.{workspace host}`.

## R8. Webhook authentication

- **Decision**: One route, `POST /api/gitSync.webhooks?linkId={uuid}`. The link is loaded by ID, and its configured provider selects the single accepted proof:

  | Link provider | Required header | Check |
  |---|---|---|
  | GitHub | `X-Hub-Signature-256` and `X-GitHub-Event` | HMAC-SHA256 of the raw body with the webhook secret |
  | Gitea | `X-Gitea-Signature` and `X-Gitea-Event` | HMAC-SHA256 of the raw body |
  | GitLab | `X-Gitlab-Token` and `X-Gitlab-Event` | constant-time equality with the webhook secret |
  | Other Git server | `X-Outline-Token` or `Authorization: Bearer` | constant-time equality with the webhook secret |

  Any failure, including an unknown link ID, a missing provider header or a header belonging to another provider, returns the same `401` body. For an unknown link the route still computes an HMAC with a fixed key so timing does not differ. Authenticated notifications for a paused or disabled link return `200` and queue nothing.
- **Rationale**: FR-014 to FR-016, deviation D4. The path ends in `.webhooks` because `server/routes/api/index.ts` keeps the raw body only for such paths, which the HMAC needs; the link is identified in the query string so that core routing does not change. `safeEqual` from `server/utils/crypto.ts` and the pattern in `server/middlewares/validateWebhook.ts` are reused.
- **Limits**: `rateLimiter(RateLimiterStrategy.OneHundredPerMinute)` per link and address, and a 1 MB body limit checked before parsing.

## R9. Where credentials live and what leaves the server

- **Decision**: Secrets are in their own table, `git_link_credentials`, with `@Encrypted` columns marked `@SkipChangeset`, following `IntegrationAuthentication`. `GitLink` never includes them by default. Unlinking and collection deletion hard-delete the row. Three presenters build responses for public visitors, signed-in readers and managers; the access token has no presenter field at all. Embedded URL credentials are split off in the request schema's transform, before validation errors, logging or persistence can see the original string.
- **Error records** are sanitized when they are written, not when they are read: the request address has user info and query removed, the excerpt is converted to plain text, cut to 500 characters, and has the token, its Basic-auth encoding and the webhook secret replaced. A refused address is stored as `address_not_permitted` with no status and no excerpt.
- **Rationale**: FR-006 to FR-008, FR-044, FR-045, FR-047, SC-009, deviations D1 and D3.

## R10. Read-only collections for *From Git only*

- **Decision**: Add a nullable `collections.gitSyncDirection` column, written in the same transaction as link create, update and delete. The `update` ability for `Document` in `server/policies/document.ts` is denied when the collection's value is `from_git`. Comment and reaction abilities are untouched. The sync pipeline does not use abilities, so it is unaffected.
- **Rationale**: FR-035. Policies are synchronous and work on already loaded models; `document.collection` is loaded wherever the policy runs, including the collaboration server's authentication, which makes the editor connection read-only without further work.
- **Alternatives considered**: adding the link to `Collection`'s default scope (a join on every collection query).

## R11. Workspace switch and beta gating

- **Decision**: `TeamPreference.GitSync`, default `true`, changed by admins through the existing `teams.update` path (FR-001). The installation-level switch is the plugin environment variable `GIT_SYNC_ENABLED`, default `false` until 1.14 and `true` from then on.
- **Rationale**: the repository has no feature-flag framework to hang a `gitSync` flag on; plugin environment variables are the existing mechanism for installation-level gating.

## R12. Outbound debounce

- **Decision**: A processor listens for document events in linked two-way collections. For each event it sets a Redis key per document with `SET NX EX 60` on `Redis.ephemeralClient`; when the key was set it schedules `GitSyncOutboundTask` with a 60 second delay. The task reads the latest document when it runs.
- **Rationale**: FR-031 and SC-003. The existing `DebounceProcessor` waits five minutes and restarts on every edit, which would never commit during continuous editing.

## R13. File layout and OKF details

- **Decision**:
  - A document without children is `{slug}.md`; a document with children is `{slug}/index.md`. Inbound also accepts `{slug}.md` beside `{slug}/`, and creates an empty parent named after the folder when neither exists.
  - `index.md` at the root of the linked folder (the OKF bundle index) and any `log.md` are reserved, as in `OKFHelper.reservedFileNames`, and are not documents. Outline does not write them in v1.
  - Files ending in `.outline-conflict.md` are never imported as documents.
  - A file's path is chosen when Outline first writes it. Renaming the title changes only the front matter; moving the document in the tree moves the file.
  - When Outline rewrites a file that exists in Git, front matter keys it does not own are kept.
  - Symbolic links and submodule entries in the tree are skipped with a warning.
- **Rationale**: FR-021, FR-032, the edge cases, and `OKFHelper` as it exists. Stable paths keep commits small and conflicts rare (SC-005).

## R14. Images

- **Decision**: A relative reference is resolved against the file's directory and normalized; it is used only if it stays inside the repository, the tree entry is a regular file, the extension and detected type are an image, and the size is within `FILE_STORAGE_UPLOAD_MAX_SIZE`. The blob is read from the already fetched commit and stored with `attachmentCreator`. Absolute URLs go through `TextHelper.replaceImagesWithAttachments`, the existing URL-upload path. The manifest remembers `{ path, blobSha, attachmentId }` per image so unchanged images are not uploaded again and so outbound can write the relative path back.
- **Limitation**: images added in Outline are not committed to Git in v1; the file refers to them by their Outline attachment URL.

## R15. Limits

| Limit | Value | Behaviour when exceeded |
|---|---|---|
| Markdown file size | 1 MB | file skipped, warning |
| Files changed in one push | 1,000 | run fails with a clear message |
| Files in a first import | 5,000 | run fails with a clear message |
| Bytes read per fetch | 250 MB, counted while streaming | run fails |
| Webhook body | 1 MB | `413` |
| Warnings stored per run | 100 | further warnings counted only |
| Runs kept per link | 50 | older runs deleted after each run |
| Error excerpt | 500 characters | truncated |

Values live in `GitSyncValidation` in `shared/validations.ts`.

## R16. Notifying managers

- **Decision**: When a link becomes paused or failing, email the collection's managers other than the owner (members with the Admin permission directly or through a group; workspace admins if there are none), using plugin email templates registered with `Hook.EmailTemplate`. The badge and panel show the state to everyone who can read the collection.
- **Rationale**: FR-038 and the "Repository unreachable" edge case, without adding a new notification preference in v1.

## R17. Which authentication types may manage links

- **Decision**: Routes that create, change, take over or delete a link, test a connection, or reveal or rotate the webhook secret require `AuthenticationType.APP`. Read routes also accept API keys and OAuth tokens.
- **Rationale**: these routes handle repository credentials and decide who can write to a collection; the repository applies the same restriction to other credential-management routes.

## Open items

These do not block the next step. They are recorded for Product (Hana Okafor) and the engineering lead (Mateusz Rivera).

1. The specification's deviations D1 to D7 from PRD v0.6 are still unconfirmed. The plan implements the specification.
2. In a conflict the document takes the Git version (R5). Confirm, or choose to keep the Outline version in the document.
3. Per-workspace allow-listing for the design-partner beta is not possible with what the repository has (R11); the beta would be gated per installation.
4. Images added in Outline are not written to Git in v1 (R14).
5. The limit values in R15 are proposals.
