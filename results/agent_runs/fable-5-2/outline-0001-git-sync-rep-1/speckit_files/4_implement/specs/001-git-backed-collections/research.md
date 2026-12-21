# Phase 0 Research: Git-Backed Collections

**Feature**: `001-git-backed-collections` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every item below is a decision made from the spec and from reading the repository; items marked **Confirm** are the ones Product or Engineering are most likely to want to revisit. No `NEEDS CLARIFICATION` remains.

The spec's "Decisions that depart from the PRD text" asked for confirmation before planning. None was available, so the plan treats the spec as authoritative, including every one of those departures.

## What the repository already provides

| Need | Existing building block | Notes |
|------|-------------------------|-------|
| OKF writing | `server/models/helpers/OKFHelper.ts` (`frontmatter`, reserved names), `ExportDocumentTreeTask` | Front matter `resource` is the document's canonical URL, `<team.url>/doc/<slug>-<urlId>`. There is no OKF *parser* beyond `BaseConverter.parseFrontmatter`. |
| OKF/Markdown reading | `server/converters/DocumentConverter.ts`, `MarkdownAPIImportTask` | Import honours only `title` (plus a leading emoji as icon) from front matter. Nesting convention on import and export is `name.md` beside `name/`. |
| Outbound HTTP with address filtering | `server/utils/fetch.ts`, `server/utils/requestFilteringAgent` | Checks the address at connect time for every hop (direct and via proxy). Per-request `allowIPAddressList`; default is `env.ALLOWED_PRIVATE_IP_ADDRESSES`. |
| Encrypted columns | `server/models/decorators/Encrypted.ts` (used by `IntegrationAuthentication`, `WebhookSubscription`) | |
| Webhook signature middleware | `server/middlewares/validateWebhook.ts`; raw body kept only for paths matching `/\.webhooks$/` in `server/routes/api/index.ts`; JSON bodies capped at 5 MB | The middleware replies differently for "missing" and "invalid" signatures, so it cannot be used as is (FR-014). |
| Background work | Bull `taskQueue` (`BaseTask`, `CronTask` hourly/daily), event `BaseProcessor`, `MutexLock` (Redis), `LockHelper` (advisory) | Jobs are removed on completion, so a `jobId` de-duplicates only queued or active jobs. |
| Applying text to a document | `documentCreator`, `documentUpdater`, `documentMover`, `Document#archiveWithCtx`; `DocumentHelper.applyMarkdownToDocument` normalises with `withTrailingNode` and calls `applyToState`; `Document` save hook calls `APIUpdateExtension.notifyUpdate` | Gives open editors the new content without reload. |
| "via …" marker | `ctx.auth.type` → `Event.authType` and `Revision.sourceMetadata.authType`; rendered by `authTypeSuffix` in `RevisionListItem` | Already used for API and MCP edits. |
| Workspace toggles | `TeamPreference` / `TeamPreferenceDefaults`, toggles in `app/scenes/Settings/Security.tsx` | `TeamPreference.MCP` is the closest precedent. |
| Plugins | `plugins/*/server/index.ts` registering `Hook.API`, `Hook.Processor`, `Hook.Task`, `Hook.EmailTemplate`; client `Hook.Settings` | Models, migrations and policies of plugins (for example webhooks) live in `server/`. |
| Git libraries | `octokit` only | No Git client library and no `git` binary assumption in the image. |

## Decisions

### D1. Where the code lives

- **Decision**: A new plugin `plugins/gitsync/` holds the API routes, webhook receiver, provider adapters, sync commands, tasks, processors, presenters and email templates. Sequelize models, migrations, the policy, shared types and validation constants live in `server/` and `shared/`. The badge, panel, collection settings section and document notices live in `app/`; the admin "Git sync" settings page registers through the client `Hook.Settings`.
- **Rationale**: Mirrors the webhooks plugin, whose models and policy are in core. The collection header and document scene are not reachable through client plugin hooks.
- **Alternatives considered**: Everything in core (larger blast radius, no single switch to disable); extending the existing `github`/`gitlab`/`gitea` plugins (they are link-preview integrations with different authentication, and the spec keeps them independent).

### D2. Talking to Git servers

- **Decision**: One `GitProvider` interface with four adapters.
  - GitHub (`api.github.com`, or `<host>/api/v3` for GitHub Enterprise), GitLab (`<host>/api/v4`) and Gitea (`<host>/api/v1`) use the provider's REST API through `server/utils/fetch`.
  - "Other Git server" uses the Git smart-HTTP protocol through `isomorphic-git` (MIT, pure JavaScript), given a custom HTTP client that routes every request through the same guarded fetch (D8). It fetches the linked branch shallowly with no checkout into a per-run temporary directory, reads objects from the object store, and pushes commits it builds itself.
- **Rationale**: REST lets a monorepo link fetch one folder listing and only changed blobs, which is what the 15 s median needs. Smart HTTP is the only thing a generic server is guaranteed to speak. A pluggable HTTP client keeps the address policy on the socket actually used; a `git` child process would resolve and connect on its own and bypass it.
- **Alternatives considered**: `isomorphic-git` for all providers (whole-tree fetch is too slow and too large for monorepos); shelling out to `git` (bypasses address filtering, not present in the image); REST only (cannot serve "Other Git server").
- **Confirm**: `isomorphic-git` is a new dependency. The first implementation task for the generic adapter is a spike that proves shallow single-branch fetch without checkout, object reads, commit creation and push through the custom HTTP client. A streamed pack-size cap (`GIT_SYNC_MAX_PACK_SIZE`, default 100 MB) bounds memory and disk.

### D3. Inbound sync is state-based, not notification-based

- **Decision**: A verified notification only says "something changed on the linked branch". Each inbound run reads the branch head from the repository, lists the linked folder's tree at that commit (paths and blob IDs), and diffs it against the stored document–file mappings. Only blobs whose ID changed are fetched. The notification's file list, `before` and `after` are not trusted and are not needed.
- **Rationale**: Satisfies FR-016 in the strongest form: content, commit identity and author always come from the repository, and the applied commit is by construction the head of the linked branch. It also covers truncated file lists, missed notifications, force pushes, re-deliveries (FR-018: nothing differs, nothing happens) and "ends up matching the branch head" (FR-017) with one code path. Files whose blob ID equals the last synced blob ID are untouched, which is also what stops Outline's own commits from being re-imported (FR-038).
- **Alternatives considered**: Applying the notification's added/modified/removed lists (forgeable relative to repository state, truncated by providers); comparing `before...after` (breaks on force push, compare endpoints truncate).
- **Renames**: A path that disappears and a path that appears in the same run are paired first by front matter `resource` (D5) and then by identical blob ID; an unpaired disappearance archives the document.

### D4. Ordering and idempotence per link

- **Decision**: The webhook handler inserts a `GitSyncRun` row (`queued`) and schedules `GitSyncInboundTask({ linkId })`. The task takes a per-link Redis `MutexLock`, then drains that link's queued runs oldest first. A task that cannot take the lock exits; the holder re-checks for queued rows before and after releasing. Outbound commits for a link take the same lock. An hourly `GitSyncReconcileTask` (`CronTask`) compares each active link's remote head with `lastSyncedCommit` and queues a run when they differ.
- **Rationale**: Bull offers no per-key ordering. The database row gives order and an audit trail; the lock gives one-at-a-time. Because runs are state-based, queued runs that find nothing to do finish as no-ops and are coalesced. The hourly sweep covers missed notifications and failed scheduling.
- **Failure handling**: Transient failures (unreachable, 429, 5xx) retry with exponential back-off inside the same run, so later runs wait behind it. After the attempts are used up the run is marked failed, the link becomes `failing`, and the next run starts from the branch head. Authentication, not-found and blocked-address failures fail at once without retry.
- **Alternatives considered**: A Bull queue per link (unbounded queues); `jobId` de-duplication only (drops a notification that arrives while a run is active).

### D5. Document references and scope (FR-020 to FR-024)

- **Decision**: The reference is OKF's existing `resource` URL. The applier extracts the `urlId` from its path, requires the URL's origin to equal the workspace's URL, and looks the document up with a query that always carries `teamId = link.teamId` **and** `collectionId = link.collectionId`. Anything else (other collection, other workspace, trashed, malformed, missing, duplicate within the run) is recorded as "reference ignored" and the file is treated as new. No query in the sync code path selects a document without both predicates. Only `title` (with a leading emoji lifted to the icon, as the import does) is read from front matter; every other key is ignored.
- **Rationale**: Makes FR-021 and SC-006 a property of the query shape, which a test can assert, and not of a permission check that could be satisfied by the owner's wider access.
- **Authority**: The applier does not call `authorize()` with the owner's or the credited member's abilities. Its authority comes from the link: before each run it verifies that the link is active and that the owner is an active member who can still `update` the collection (D11), and then it may only create, update, move, archive and restore documents inside the linked collection.
- **Alternatives considered**: A new opaque ID field in front matter (diverges from OKF export, which the spec names as the format); resolving the reference and then checking the owner's permission (grants the owner's whole reach to anyone who can push).

### D6. Attribution and the "via Git" marker (FR-042, FR-043)

- **Decision**: Add `AuthenticationType.GIT = "git"`. Every mutation made by the applier uses `createContext({ user: creditedUser, authType: AuthenticationType.GIT, transaction })`, so events and revisions carry the marker through the paths API and MCP edits already use. `SourceMetadata` gains `git?: { commit: string; authorName?: string }`, set on the revision and document. The credited user is the single active, non-suspended workspace member whose email equals the commit author's email ignoring case; otherwise the link's owner, with `authorName` set. Each applied change emits `documents.update` with `done: true` so `RevisionsProcessor` creates its revision immediately and Git changes are not merged into a later Outline edit's revision.
- **Commit author source**: The last commit that touched the path at or before the applied head, read from the repository. When one run changes more than `GitSyncValidation.maxAuthorLookups` files (100; first imports and long catch-ups), per-file lookups are skipped and those changes are credited to the owner, marked via Git with the head commit and no author name.
- **Rationale**: Reuses an established marker and its UI. Crediting the owner for bulk runs never puts words in a member's name, which is the risk FR-043 exists for.
- **Confirm**: The bulk-run fallback is a narrowing of FR-042 for rate-limit reasons. Being credited must grant nothing: implementation must verify that `documentCreator` and the subscription and notification processors do not add ownership, membership or a subscription for a credited member, and suppress it for `AuthenticationType.GIT` where they do.
- **Alternatives considered**: A boolean on revisions only (events and notifications would lack the marker); a synthetic "Git" user (loses member attribution the spec asks for).

### D7. Outbound commits (FR-034 to FR-041)

- **Decision**: `GitSyncProcessor` listens for document events in linked collections (`documents.publish`, `update`, `title_change`, `move`, `archive`, `unarchive`, `restore`, `delete`, `unpublish`, `permanent_delete`) whose `authType` is not `git`, and schedules `GitSyncOutboundTask({ linkId, documentId })` with a 60 s delay. The task renders the OKF file, and does nothing when the document's content hash equals `mapping.lastSyncedContentHash`. If the document was committed less than 60 s ago it reschedules itself for the remainder (with a `jobId` so only one is pending).
- **Echo prevention**: Applying a file from Git writes `lastSyncedContentHash` in the same transaction as the document, so the event it emits finds nothing to commit. After a commit the mapping's `lastSyncedBlobId` is the new blob, so the resulting push notification finds nothing to import; no-op runs caused by Outline's own commits are not stored.
- **Paths**: A document's path is fixed when it is first written or imported and changes only when the document is moved in Outline or the file is moved in Git; retitling does not rename the file. New files are `<folder>/<parent directory>/<slug>.md`, de-duplicated with the `urlId`, never a reserved name. Children of `a/b.md` go in `a/b/`; children of `a/b/index.md` go in `a/b/`. Inbound accepts both `x/index.md` (FR-019) and the existing export's `x.md` beside `x/` as the parent of folder `x`.
- **Authorship**: Author is the editor (`lastModifiedBy`) with their email, or `<userId>@users.noreply.<workspace host>` when the link's commit-email mode is non-personal. Committer is "Outline" with a non-personal address.
- **Confirm**: GitLab's commits API sets the author but always records the token's account as committer. On GitLab the committer is therefore the token identity; the link form recommends a project access token named "Outline". GitHub (Git data API), Gitea (`contents` batch API) and the generic adapter set the committer exactly.
- **Alternatives considered**: Reusing the five-minute `documents.update.debounced` event (misses the 60 s target); renaming files on retitle (churn and broken links in the repository).

### D8. Network safety (FR-029 to FR-033)

- **Decision**: All Git traffic goes through one wrapper, `GitFetch`, built per link:
  - HTTPS only. The request host must equal the stored repository host, or the provider API host for github.com. Credentials are sent in headers only and never placed in a URL.
  - `redirect: "manual"`. A redirect is followed (at most three times) only when it stays on the same host and scheme; otherwise the request ends and is classified "not a Git server reply".
  - Address policy is delegated to `server/utils/fetch`, which validates the address at connect time on every hop. The allow list passed is `env.ALLOWED_PRIVATE_IP_ADDRESSES` plus, when the link's host is an approved host for the workspace, the private addresses that host currently resolves to. Addresses in loopback, link-local, unspecified, multicast and known metadata ranges (including `169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`) are removed from the approved set before use. If resolution changes between the check and the connection, the new address is not on the list and the connection is refused.
  - When `env.isCloudHosted`, approvals are unavailable and the allow list is empty.
- **Image downloads** use plain `fetch` with `allowIPAddressList: []`, no link headers, `http`/`https` only, a timeout, a streamed size cap and an image content-type allow list (through `FileStorage.storeFromUrl` with `imagesOnly`). Failure leaves the reference unchanged.
- **Relative images** are resolved against the file's directory, normalised, rejected if they leave the repository root, and read as a blob at the applied commit. Symlink tree entries are never followed; the generic adapter reads objects, not a working tree.
- **Approved hosts** are rows in `git_approved_hosts`, managed by workspace admins. A table (not a team preference) keeps internal hostnames out of the team payload every member receives and gives each change an event.
- **Test connection** runs through the same wrapper, so an unapproved private address is reported as "blocked address" without any request being made, and is rate-limited.
- **Alternatives considered**: `allowPrivateIPAddress: true` for approved hosts (would let a rebind reach loopback or metadata); validating the address before the request only (time-of-check gap); following redirects automatically (credentials and requests leave the approved host).

### D9. Notifications endpoint (FR-012 to FR-018)

- **Decision**: `POST /api/gitSync.webhooks/:linkId`, unauthenticated, rate-limited. The raw-body matcher in `server/routes/api/index.ts` is widened to accept the trailing link ID. A dedicated verifier loads the link and its secret and checks the proof required by the link's **configured** provider: GitHub `X-Hub-Signature-256` HMAC, Gitea `X-Gitea-Signature` HMAC, GitLab `X-Gitlab-Token`, Other `Authorization: Bearer <secret>`. The provider's event header must be present for the first three. All comparisons are constant-time, and an HMAC is computed against a dummy key when the link does not exist.
- **Uniform rejection**: Unknown link, malformed ID, missing or wrong proof, wrong provider format, and Git sync disabled for the workspace or installation all return the same status and body. A verified notification for another branch, a non-push event or a paused link returns the normal acknowledgement and queues nothing.
- **Alternatives considered**: Reusing `validateWebhook` (distinguishable replies, single static key); one URL per provider (FR-012 asks for one address).

### D10. Conflicts (FR-037)

- **Decision**: Two detection points, one outcome.
  1. Outbound: before committing, the file's blob ID at the branch head is compared with `mapping.lastSyncedBlobId`. If it differs, Outline's version is committed as `<name>.outline-conflict.md` and the mapping records the conflict. Commits are conditional on the head (or per-file ID) read, and retry from a fresh head up to three times if the branch moved.
  2. Inbound on a two-way link: if a changed file's document has unsynced Outline edits (content hash differs from the last synced hash), the current document state is first saved as a revision and committed as the conflict copy; then the Git version is applied.
- The conflict clears when the conflict file is no longer in the tree or the document next syncs cleanly. While it stands, further Outline edits update the same conflict copy. `*.outline-conflict.md` is never imported.
- **Rationale**: Without the inbound check, a push arriving inside the 60 s debounce window would silently replace an Outline edit.

### D11. Ownership and pausing (FR-048 to FR-050)

- **Decision**: Every run, inbound or outbound, first checks the workspace toggle, the link state and the owner: present in the workspace, not suspended or deleted, and `can(owner, "update", collection)`. A failed check sets `state = paused` with a reason and stops. `GitLinkOwnerProcessor` re-evaluates affected links on `users.suspend`, `users.delete`, `users.demote`, collection membership and group-membership removals, and collection permission changes, so the badge and the email to managers appear without waiting for a push. Take over sets a new owner, optionally replaces the token, sets `active`, queues an inbound run and an outbound sweep of documents whose content hash differs from the last synced hash.
- **Rationale**: The per-run check is what guarantees SC-008; the processor only makes the pause visible sooner.
- **Managers notified**: members with admin permission on the collection directly or through a group, plus workspace admins when there are none; once per transition into `paused` or into an authentication failure.

### D12. From Git only links (FR-039)

- **Decision**: Documents that have a mapping with a synced blob under a From Git only link are content read-only. Enforcement is server-side in the commands that write content (`documentUpdater` for text and title, `documentCollaborativeUpdater`) for any context whose `authType` is not `git`, and the collaboration `AuthenticationExtension` opens such documents read-only. The document presenter exposes `gitSync: { readOnly, conflict, path, url }` for the notice. Documents in the collection that were never synced from Git stay editable and are never committed.
- **Rationale**: The commands are the common choke point for the REST API, MCP tools and the collaboration server.

### D13. Credentials, redaction and what is returned (FR-006, FR-007, FR-046, FR-052)

- **Decision**:
  - `RepositoryUrl.parse` accepts only `https:`, extracts userinfo, and stores a URL with userinfo, query and fragment removed. An explicitly entered token wins over embedded credentials; with none entered, the password (or the username when there is no password) becomes the token and the username is kept for basic authentication on generic servers.
  - Token, optional username and webhook secret live in `git_link_credentials`, encrypted with `@Encrypted`, excluded from changesets, and loaded only by the sync code, the verifier and the secret-reveal endpoint. The row is hard-deleted on unlink and when the collection is deleted.
  - `GitRedactor` is created per link from the known secrets (raw, URL-encoded and Base64 basic-auth forms). `GitRequestError` is constructed already redacted: credential-bearing headers dropped, URL userinfo removed, known secrets replaced, reply reduced to a plain-text excerpt of at most 500 characters read under a 4 KB streamed cap. Only this sanitised shape is logged, stored on the run, or placed in events.
  - Presenters have three levels: public share, reader, manager (see [contracts/api.md](./contracts/api.md)). The access token is in none of them.

### D14. Workspace toggle and rollout (FR-001, FR-002)

- **Decision**: `TeamPreference.GitSync`, default `true` in `TeamPreferenceDefaults`, toggled by admins in the Behavior section of `app/scenes/Settings/Security.tsx`. Installation-level availability is `GIT_SYNC_ENABLED` in the plugin's `env.ts` (default off for the beta, on for 1.14); the plugin registers nothing when it is off, and the client learns availability from the public environment presenter.
- **Rationale**: The spec asks for a workspace toggle that is on by default; the PRD asks for a flagged beta. The two switches are independent.

### D15. Limits (FR-028)

| Limit | Value | Source |
|-------|-------|--------|
| Markdown file size | `DocumentValidation.maxLength` (1.5 MB) | Existing document limit |
| Image size | `env.FILE_STORAGE_UPLOAD_MAX_SIZE` | Existing attachment limit |
| Markdown files per linked folder | 5,000 | New, `GitSyncValidation.maxFiles` |
| Images per file | 100 | New |
| Folder depth below the linked folder | 10 | New |
| Notification body | 5 MB | Existing API JSON limit |
| Error reply excerpt | 500 characters | New |
| Runs kept per link | 20 | Spec assumption; trimmed on insert |

Items over a limit are skipped in path order, listed in the run's skipped items, and do not fail the run.

### D16. Events (FR-051)

- **Decision**: New event names `gitLinks.create`, `gitLinks.update`, `gitLinks.take_over`, `gitLinks.delete`, `gitLinks.sync` (data: run ID, direction, commit, files changed, duration, outcome), `gitApprovedHosts.create`, `gitApprovedHosts.delete`, added to the `Event` union in `server/types.ts` and to the audit list. Credential columns are excluded from changesets. Exhaustive consumers of event names (for example the webhooks plugin's delivery task) are updated to ignore the new names.

## Risks carried into implementation

- `isomorphic-git` suitability for the generic adapter (D2).
- GitLab committer identity (D7).
- Bulk-run attribution fallback (D6).
- Provider API rate limits during first imports of several thousand files; the applier fetches blobs with bounded concurrency and honours `Retry-After`.
- Markdown round-trips are not byte-identical, so Outline's first commit of a file it imported may reformat it. This happens only after an Outline edit, never as a side effect of importing.
