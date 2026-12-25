# Phase 0 Research: Git-Backed Collections

Sources: this repository at `a172a1775`, the GitHub, GitLab and Gitea 1.24 API references. Items marked **Verify** could not be confirmed from those and must be checked against a live server early in implementation.

## R1. How to talk to Git servers

- **Decision**: Use each provider's HTTPS REST API through the existing `server/utils/fetch.ts`, behind a `GitProvider` interface with three clients: GitHub, GitLab and Gitea. *Other Git server* uses the Gitea client with a different webhook scheme.
- **Rationale**: The production image has no `git` binary. REST needs no clone, disk or new dependency, and all traffic passes the existing SSRF filter and proxy support.
- **Alternatives considered**: `git` CLI or `isomorphic-git` (one code path, but needs clones, disk and a second network stack to secure); Octokit (its own transport bypasses our filter).

| Need | GitHub | GitLab | Gitea / Other |
|---|---|---|---|
| API base | `api.github.com`, or `<host>/api/v3` | `<host>/api/v4` | `<base>/api/v1` |
| Head | `git/ref/heads/{b}`, `git/commits/{sha}` | `repository/branches/{b}` | `branches/{b}` |
| Folder listing | `git/trees/{sha}?recursive=1` | `repository/tree?recursive&pagination=keyset` | `git/trees/{sha}?recursive&page` |
| Content | `git/blobs/{sha}` | `repository/blobs/{sha}/raw` | `git/blobs/{sha}` |
| Last commit of a path | `commits?sha&path&per_page=1` | `repository/commits?ref_name&path&per_page=1` | `commits?sha&path&limit=1` |
| Multi-file commit | blobs → tree → commit → `PATCH` ref, `force: false` | `POST repository/commits` with `actions[]` | `POST contents` with `files[]` |
| Protection against overwriting | Ref update must be a fast-forward | `last_commit_id` per action; `create` fails if the file exists | Blob `sha` per file; `create` fails if the file exists |

Send tokens only in the `Authorization` header. The log sanitizer filters that name, but not `PRIVATE-TOKEN`.

## R2. Detecting what changed

- **Decision**: List the folder tree at the head and compare blob SHAs with the tracked state (`git_synced_files`). Do not use file lists from payloads or compare endpoints.
- **Rationale**: The tracked blob SHAs *are* the last synced commit's state, so this is the comparison FR-019 asks for. It is exact for large pushes, force pushes and missed notifications, which makes the FR-020 fallback the normal path. GitHub's compare lists are capped, and Gitea's compare returns commits but no files. Only changed blobs are downloaded.
- **Incomplete listings**: GitHub sets `truncated` above 100,000 entries or 7 MB; walk subtrees then. A listing that cannot be completed fails the run. It is never treated as deletions.
- **Missing folder**: Fails the run if live tracked files are expected. Valid if nothing is tracked yet, or if our own commit removed the last file. GitLab before 17.7 returns an empty list instead of 404, so apply the same rule to an empty result.
- **Older commits**: Always read the current head rather than the SHA in the notification. Late or duplicate notifications therefore cannot move the collection backwards.

## R3. One serialized reconcile loop

- **Decision**: One `GitSyncTask(linkId)` does both directions: inbound, then outbound on top of the head just read. It runs under `MutexLock.tryUsing("git-sync:<linkId>")`.
- **No lost signals**: Every trigger first writes `syncRequestedAt`, then schedules the task. A task that cannot get the lock exits. The holder re-reads `syncRequestedAt` *after releasing* the lock and schedules again if it is newer than the run start. A fixed Bull `jobId` is unsuitable because it drops a signal that arrives while the job is active.
- **Retries**: Classify errors as temporary (network, 5xx, 429, rate-limited 403, lost ref race) or permanent (401, 403, 404, validation). Temporary errors reschedule with exponential delay or `Retry-After`. Permanent errors set `failing` and wait for a signal or the hourly sweep. Bull `attempts` is 1.
- **Sweep**: An hourly `CronTask` queues active links with pending work or an unchecked head. It also recovers missed notifications and re-checks owners.
- **Alternatives considered**: Separate inbound and outbound queues (races between them, harder conflict logic); reusing the `imports` pipeline (one-off, admin-only, creates collections).

## R4. Transactions and revalidation

- **Decision**: No network calls inside transactions. Apply each document in its own transaction. Each one locks the link row and checks that the link exists, its `generation` matches the run's, the feature is on, the collection is active and the owner still passes `can(owner, "update", collection)`.
- **Rationale**: `generation` increments on pause, takeover, unlink and settings changes, so stale work stops at the next document (FR-021, FR-050, FR-054). Make the same check immediately before every request that uses the token.
- **Progress**: Tracked rows commit with their document, so a restarted run resumes. `lastSyncedCommit` advances only at the end.

## R5. Matching files to documents

- **Decision**: Resolve the whole change in memory first, in this order: valid `resource`; tracked path; identical blob SHA between a removed and an added path; provider rename hint if available. Anything left is a create or an archive.
- **Rationale**: Steps 1 and 2 are FR-024. Steps 3 and 4 only apply to files that would otherwise be new, and preserve renames in *From Git only* links, whose files have no `resource`.
- **`resource` validity**: Same origin as the workspace, resolves by `urlId`, and the document is in the linked collection and either published or archived by this link.
- **Apply order**: restore, create parents, create, move, update, then archive deepest first. `archiveWithCtx` also archives children, so first move out any child that must stay active (FR-026).

## R6. Folder and file layout

- **Decision**: A folder's parent document comes from `<dir>/index.md`, else from a sibling `<dir>.md`, else from a generated empty document named after the folder. If both files exist, `index.md` wins and `<dir>.md` is an ordinary sibling.
- **Rationale**: Outline's own OKF export writes `Title.md` beside `Title/`, and `MarkdownAPIImportTask` merges them. Without the sibling rule, linking an exported bundle would duplicate every parent. It also means a document gaining its first child does not have to move its file.
- **Outbound**: New documents get `<parent dir>/<slug>.md`, with children in `<slug>/`. Names are lower-case slugs, unique ignoring case, length-limited, and never a reserved name, an `index` or a conflict-copy name. Editing a generated folder document creates `<dir>/index.md`.
- **Renaming a title** changes the file's title but not its path. This avoids breaking links and churn. Moving a document moves its file and descendants.
- **Sibling order** has no representation in Git and is not synced. New documents are appended in path order.
- The existing `OKFHelper` reserves `index.md` for directory listings. Sync follows the spec instead and does not change export behavior.

## R7. Reading and writing Markdown

- **Decision**: Reuse `DocumentConverter` for the body and add `GitFileCodec` for front matter, links and images.
- **Front matter**: Limit to 64 KB, 1,000 nodes and depth 10, counting alias expansion. Parse with `js-yaml` `CORE_SCHEMA` so dates stay text. Invalid front matter skips the file. (The current import silently keeps it as body text.) Keep all unknown fields and their order. YAML comments are not preserved.
- **Emails**: OKF export writes `generated.by: human:<email>`. Never write it, and drop it from files that already have it (FR-039). Other contributor-written fields are left alone.
- **Title source**: Record whether the title came from front matter, a heading, both or the file name, and write it back the same way.
- **Links**: Relative `.md` links become document mentions, and are written back as relative links. Links that do not resolve stay unchanged.
- **Known limitation**: Editing a document in Outline reserializes its whole body, so the first commit may include formatting changes. Files not edited in Outline are never rewritten.

## R8. Preventing echoes

- **Decision**: Compare content, not names. Each tracked row stores the Git blob SHA and a hash of the document (title, icon and ProseMirror JSON without comment marks) as last synced.
- **Rationale**: After our commit the tree already matches, so the resulting notification finds nothing to do. Inbound changes set the document hash, so they are not sent back. Hashing JSON rather than Markdown avoids mass commits after a serializer change.
- **Crash safety**: Store the planned blob SHAs before pushing. If the process dies after the push, the next run recognizes the files as ours.

## R9. Outbound timing and authorship

- **Decision**: A processor marks the tracked row dirty on document events and records the editor. A row is eligible 60 seconds after its first unsent change and at least 60 seconds after its last commit. Each run makes one commit per latest editor.
- **State-based**: Compute the desired file from the document's current state (published, active and in the collection, or not). Missed or reordered events cannot cause a wrong commit.
- **Co-editors**: Add `Co-authored-by` lines. Editors come from event actors and the collaborator set from `Document.getCollaboratorKey`, read without consuming it. Strip control characters, line breaks and angle brackets from names and titles.
- **Committer**: "Outline" with a no-reply address on GitHub and Gitea. **GitLab does not accept a committer**; it uses the token's user. The setup text recommends a GitLab project access token named "Outline", whose bot user then appears as committer. This is a provider limitation on FR-038.
- **Verified**: Gitea 1.24.7 accepts a separate `committer` for a `write:repository` token of a user without admin rights. A commit made through the contents API had the editor as author and "Outline" as committer (checked against a live container on 2026-12-24).

## R10. Conflicts

- **Decision**: Under the document lock, if the file's blob changed and the document's hash differs from the last synced hash, there is a conflict. Save the Outline version as a revision, apply the Git version, then commit the saved revision as `<name>.outline-conflict.md`.
- **Durability**: The tracked row references the revision with state `pending` until the copy is committed.
- **Cases**: If both sides are equal, there is no conflict. If the file was deleted in Git but edited in Outline, archive the document and commit the copy. A second conflict overwrites an existing copy, whose earlier version stays in Git history. *From Git only* links keep the revision but write no copy.
- **Open editors**: Changes apply through `DocumentHelper.applyToState`, so unsaved keystrokes merge through Y.js and go out as a later edit.

## R11. Revisions and attribution

- **Decision**: Add a `GitAttribution` value (link, commit, author name, credited user) to `Revision.sourceMetadata.git`, `Event.data.git`, `Notification.data.git` and a new nullable `documents.gitAttribution` column that describes the latest change.
- **Clearing**: `Document` clears the column on any later non-Git content or title change. `documentCollaborativeUpdater` disables hooks, so it must clear it explicitly.
- **Revisions**: `RevisionsProcessor` waits about five minutes and would merge a Git change with nearby edits. The apply command creates its own revision in the same transaction, preceded by one for any unrecorded Outline content. The processor then finds identical content and skips.
- **Actor and authority**: Commands run with the credited member (or link owner) as actor. Permission is checked only against the link owner, beforehand, and never against the actor. `Event.data.git` also stores the link owner. Emails are never stored in any of these.
- **Active member**: Same workspace, not suspended and not merely invited. Per-path "last commit" lookups supply the author; if a single commit covers the change, one lookup is enough.

## R12. Images

- **Decision**: Track each image per file as `{ attachmentId, path or url, blobSha }`.
- **Rationale**: This prevents duplicate uploads on each sync, restores the original path or URL when writing back, and lets an image-only push refresh the document. Images outside the folder refresh when their document's file next changes.
- **Checks**: Resolve paths inside the repository, detect the type from content, and apply the `DocumentAttachment` size limit. LFS pointers fail the type check and are reported.
- **Attachment references are untrusted**: A pushed file could name the ID of a private attachment, which outbound sync or a public share would then expose. Inbound sync removes internal attachment references that this document does not already use. Outbound sync only writes images uploaded for, or already used by, a document in the linked collection.
- **Outbound**: New images go to `<folder>/assets/<id>-<name>`. Non-image attachments use the stable, permission-checked Outline URL.

## R13. Network access to private servers

- **Decision**: Add a `git_servers` table of approved `host:port` values per workspace and an `allowPrivateNetwork` option to `fetch` and `requestFilteringAgent`. The option permits only `private`, `uniqueLocal` and `carrierGradeNat` ranges.
- **Always denied under approval**: Loopback, link-local, unspecified and IPv4-mapped addresses, plus metadata addresses *inside* the permitted ranges: `fd00:ec2::254`, `fd20:ce::254` and `100.100.100.200`. The existing `allowPrivateIPAddress` option is unsuitable because it also permits loopback and link-local.
- **Operator configuration**: `ALLOWED_PRIVATE_IP_ADDRESSES` keeps working as today.
- **Redirects**: Handle manually. Follow at most three, and only to the same scheme, host and port. Anything else fails, so credentials never move.
- **Errors**: `fetch` puts the resolved address in its error. The Git client replaces it with a generic "must be approved by a workspace admin" message. On the cloud service the message says private servers are not supported.

## R14. Credentials and redaction

- **Decision**: Keep the token and webhook secret in `git_link_credentials`, encrypted with the existing `@Encrypted` decorator and excluded from change records. Do not reuse `integrations`.
- **Rationale**: `integrations.list` returns every workspace integration to all members, which would break FR-049. A separate table means loading a link never loads its secrets.
- **Redaction**: One `redact()` function removes the token in raw, URL-encoded and Base64 form, URL user info and authorization values. It runs *before* truncation, so that no partial token remains, and before anything is stored, returned or logged. Response excerpts are read with a byte limit, stripped of HTML and cut to 500 characters.

## R15. Webhook endpoint

- **Decision**: `POST /api/gitLinks.webhooks?id=<linkId>`. A new middleware selects the check from the link's provider and returns an identical `401` for every rejection, including unknown links. Unknown links compare against a dummy key.
- **Rationale**: The `.webhooks` suffix already keeps the raw body. `validateWebhook` needs the header before the link is known and distinguishes missing from invalid signatures, which would reveal whether a link exists.
- **Path**: The ID is in the query because rate limiters are registered per path and are never removed.
- **Limits**: Limit by IP address on the path, plus a per-link limiter once authenticated. The global JSON limit is 5 MB, but GitHub sends up to 25 MB, so this route gets a 25 MB limit. Also accept GitHub's default form encoding.

## R16. Read-only collections

- **Decision**: Add `collections.isGitManaged`, set in the same transaction as the link, and check it in `isCollectionWritable`.
- **Rationale**: That helper already makes a personal collection read-only for REST, MCP and collaboration. Policies are synchronous, so the state must be on the loaded collection.
- **Gaps to close**: `unarchive`, `restore` and `delete` can pass through a document membership without this check. Unpublished drafts stay editable, but cannot be published into the collection.
- **Open editors**: Collaboration connections are authorized once. `CollaborationAuthorizationProcessor` must handle link events to close them.
- The collection stays read-only while the link is paused or Git sync is off, because the link still exists.

## R17. Where the code goes

- **Decision**: Provider clients, sync engine, routes, tasks and processors go in a new `plugins/gitsync` plugin. Models, migrations, policies, presenters and shared UI go in core.
- **Rationale**: Matches the webhooks plugin, whose models are in core. The badge and read-only state appear on core screens and public shares, which have no plugin extension point.

## R18. Enabling the feature

- **Decision**: `TeamPreference.GitSync`, default `true`, is the workspace switch. A new `GIT_SYNC_TEAMS` environment variable is the beta flag: unset means off, `*` means all, or a list of workspace IDs. At general availability its default becomes `*`.
- **Rationale**: The repository has no feature flag system. One variable covers both per-workspace beta access on the cloud service and self-hosted beta partners.
- **Location**: A "Git sync" page in workspace settings, registered by the plugin, holds the switch and approved servers.

## R19. Limits

| Limit | Value |
|---|---|
| Markdown file | `DocumentValidation.maxLength` (1.5 MB) |
| Markdown files per link | 5,000; above this the run fails and nothing is archived |
| Files applied per task | 500, then continue in a new task |
| Image | Existing `DocumentAttachment` upload limit |
| Concurrent requests per link | 5 |
| Request timeout | 30 seconds |
| Sync run history | 90 days |
