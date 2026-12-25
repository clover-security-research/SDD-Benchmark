# Phase 0 Research: Git-Backed Collections

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Decisions marked **(assumed)** were made without a stakeholder and should be confirmed. Paths are relative to the repository root.

## 1. Talking to Git servers

### R1. Transport: provider REST APIs, not the Git protocol

- **Decision**: One `GitProvider` interface with three implementations: GitHub (REST v3, Git Data API), GitLab (REST v4) and Gitea (`/api/v1`). "Other Git server" uses the Gitea implementation. No clone is kept on disk and no new dependency is added.
- **Rationale**: The specification already defines "Other" as a Gitea-compatible interface. The production image (`Dockerfile`, `node:*-slim`) has no `git` binary. HTTP through `server/utils/fetch.ts` keeps the address rules on every connection, and gives status codes and response excerpts for FR-007 and FR-051.
- **Alternatives considered**:
  - *`git` CLI*: needs a new image package and operator action outside Docker, bypasses the filtering agent, and stores working copies.
  - *`isomorphic-git`*: one implementation, and could set the committer everywhere, but it downloads and unpacks whole packs in worker memory and has no partial-clone filter.
  - *Existing `octokit`*: does its own requests. The plain client gives one place for redirect, size and redaction rules.

### R2. Provider behaviour relied on

Checked against current provider documentation on 2026-12-23, except where marked.

| Need | GitHub | GitLab | Gitea / Other |
|---|---|---|---|
| API root | `api.github.com`; `<host>/api/v3` for Enterprise Server; `api.<host>` for `*.ghe.com` (to verify) | `<host>/api/v4` | `<host>/api/v1` |
| Files at a commit | Recursive tree. Truncated at 100,000 entries or 7 MB, then walk subtrees | `repository/tree?path&recursive&pagination=keyset`. Missing path is 404 from 17.7, an empty array before | Recursive tree, paged |
| Commit many files | blobs → tree → commit → update ref with `force: false` | One commits call with `actions[]` | One "change files" call; added in 1.20 |
| Stale-write protection | Whole branch: ref update must be a fast-forward | Per file: `last_commit_id`; `create` fails if the file exists | Per file: blob `sha`; `create` fails if the file exists (to verify) |
| Author | Yes | Yes | Yes |
| Committer | Yes | **No** (see R3) | Yes |
| Write check before saving (to verify) | `permissions.push` | Access level ≥ 30 and token scope `api` | `permissions.push` |
| Webhook proof | `X-Hub-Signature-256` | `X-Gitlab-Token` | `X-Gitea-Signature` |

- GitLab's newer signing token (`webhook-signature`) is not supported in this version. Setup instructions name the *Secret token* field.
- A provider may report the person's access instead of the token's. A passing write check is therefore shown as "appears writable", and the first real commit is what proves it.

### R3. GitLab cannot set the committer (partial gap against FR-042)

- **Decision**: On GitLab the author and co-authors are exact, but GitLab sets the committer to the token's user. Instructions tell managers to use a project access token named "Outline", whose bot user then appears as the committer. Test connection warns (does not block) if the token's user has another name.
- **Rationale**: The commits endpoint accepts `author_name` and `author_email` only. Meeting FR-042 literally on GitLab needs the Git protocol, with the costs in R1.
- **Follow-up**: Product should accept this for GitLab, or ask for a Git-protocol writer later.

### R4. Contacting private-network servers

- **Decision**: A new `GitHttpClient` in the plugin wraps `server/utils/fetch.ts`.
  1. Only `https:` is allowed, and only to the link's own API origin.
  2. The private addresses allowed for a request come from the approval matching that exact host and port, plus `ALLOWED_PRIVATE_IP_ADDRESSES`. On cloud the list is always empty.
  3. An approval stores the addresses the name resolved to when the admin approved it. If the name later resolves elsewhere in private space, the request is refused until an admin approves again.
  4. Only `private`, `uniqueLocal` and `carrierGradeNat` addresses can be approved. Never approvable: loopback, unspecified, link-local, `fd00:ec2::/32`, `100.100.100.200`, any address on this host's network interfaces, and any address `env.URL` resolves to. IPv4-mapped IPv6 is unwrapped first. The same exclusions are checked again on each request.
  5. `redirect: "manual"`. Up to 3 redirects are followed for `GET`/`HEAD`, same origin only. A redirect to another origin is an error naming the target host. Writes never follow redirects.
- **Rationale**: The filtering agent validates the address actually connected to, which is what FR-015 asks. `node-fetch` does not strip `PRIVATE-TOKEN` on redirect, so automatic redirects are unsafe. The agent's allow list wins over its deny list, so exclusions must be applied before an address enters the allow list. Two cloud metadata addresses sit inside otherwise approvable ranges, hence the explicit entries.
- **Alternatives considered**: Allowing any private address for an approved hostname: rejected because DNS changes would widen the approval (US4 scenario 3).
- **Known limits**:
  - With an outbound HTTP proxy configured, the proxy resolves DNS again. This limit already exists and is documented in `fetch.ts`.
  - If Outline and the Git server share an address, the server cannot be approved in the product. The operator must use the existing environment variable.
  - **A server with a private certificate authority still needs `NODE_EXTRA_CA_CERTS`.** That is server configuration, so SC-010 fails for such partners. TLS verification will not be weakened. Ask the design partners before the beta.

### R5. Limits on untrusted data

- **Decision**: Read bodies as streams and stop at the limit: JSON 20 MB, Markdown file `DocumentValidation.maxLength` (1.5 MB), images the existing document attachment limit. Each request times out at 30 s. At most 5,000 Markdown files per link **(assumed)**. Front matter at most 64 KB, with YAML anchors and aliases rejected. Error excerpts at most 1,000 characters.
- **Rationale**: `AGENTS.md` requires limits while consuming. Aliases are the usual way to make small YAML expand.
- Exceeding the file count fails the sync with a clear message, because a partial tree would look like deletions.

### R6. Removing secrets

- **Decision**: `GitHttpClient` is the only code that holds the decrypted token. It builds a `GitRequestError` with method, address without query string or credentials, status and excerpt. Before the error leaves the client, the token, webhook secret, and their base64, URL-encoded and `user:token` basic forms are replaced with `[Filtered]`, as are authorization-like headers. Task properties contain ids only. Credential columns use `@SkipChangeset` and are excluded from the default scope.
- **Rationale**: Workers log task properties, and `fetch.ts` logs URLs and options at `silly` level. `server/logging/sanitize.ts` filters by field name and cannot find a token inside response text. `token`-like field names gain `privatetoken` and `webhooksecret`.

## 2. Synchronization

### R7. One state-based sync per link

- **Decision**: Every trigger (notification, edit, manual, hourly check, resume) runs the same `GitSyncTask({ linkId })`. It holds `MutexLock` `git-link:<id>` and does:
  1. **Guard** (R12).
  2. **Observe**: read the branch head, then the tree at that commit.
  3. **Plan**: a pure function compares tree, stored file associations and current documents.
  4. **Conflicts**: commit conflict copies first.
  5. **Inbound**: apply file changes, one short transaction each.
  6. **Outbound**: commit due documents in one commit, at most 100 files each.
  7. Advance the last synced commit, record the run. If a commit happened or the head moved, observe again (at most 5 rounds, then reschedule).
- **Rationale**: Comparing blob ids at the head with the blob ids last synced *is* the comparison FR-020 asks for. It needs no commit list, works after force pushes, missed notifications and large pushes, and repeats safely. A pure planner can be tested exhaustively.
- **Alternatives considered**: Provider compare endpoints (truncate file lists, differ by provider, fail after a force push); replaying commits (order and force-push problems).

### R8. No lost signals

- **Decision**: A trigger sets `syncRequestedAt`, then schedules the task. The task uses `MutexLock.tryUsing`. If the lock is held it exits. The holder rechecks `syncRequestedAt` after *releasing* the lock and reschedules if it moved.
- **Rationale**: A Bull `jobId` alone would drop a notification arriving while the job is active.
- An hourly `CronTask` requests a sync for every eligible link, which covers missed notifications.

### R9. Preventing echoes (FR-045)

- **Decision**: No "ignore the next event" flags.
  - *Outline commit → notification*: the blob id is computed locally and stored, so the tree already matches.
  - *Git change → document event*: the association stores a hash of the document's content (comment marks ignored) and a hash of its Markdown. A document is dirty only if **both** differ.
  - Before committing, the expected path and blob id are saved as *pending*. If the process stops after the commit but before saving, the next run recognises its own commit.
- **Rationale**: Outline's Markdown rarely equals the source byte for byte, so comparing with the file would commit every imported document back. Two hashes also prevent mass commits when a release changes the serializer, or when an open editor normalizes a document.

### R10. The 60-second wait

- **Decision**: A processor on document events sets `dirtySince = COALESCE(dirtySince, now())` on the association, appends the editor, and schedules the sync 60 s later. Outbound takes associations with `dirtySince` at least 60 s old, and reschedules for the rest. After a commit, `dirtySince` is cleared only if the document's `revisionCount` is still the one committed.
- **Rationale**: FR-038 measures per document from the first uncommitted edit. A per-link timer would commit some documents early.
- Bulk moves emit no event for child documents, so the planner also compares every association with its document's current collection, parent and status.

### R11. Crediting changes from Git

- **Decision**:
  - The author is taken from the latest commit that touched the path at the synced head, fetched from the provider. If the sync covers a single commit, one request serves all files. One inbound change makes one revision, credited to that last author **(assumed)**.
  - `Context` gains an optional `git` attribution (commit, author name, matched member, link, owner). Model hooks copy it to `event.data.git`. A new `AuthenticationType.GIT` marks the event.
  - The context's user is the credited person, but **every permission check uses the link owner**, made explicitly by the sync.
  - `createdById` on new documents and `userId` on attachments are always the link owner, because creators gain permissions on drafts.
  - `createContext` must not fall back to the user's last IP address for Git changes. Otherwise a forged commit would record the member's real address.
  - The sync creates the revision itself, in the same transaction. If Outline edits have no revision yet, those are saved as a revision first.
- **Rationale**: `RevisionsProcessor` waits five minutes and credits the latest event. A Git change followed by an edit would merge under one name, and the mark would be lost (FR-036).
- `documents.gitAttribution` holds the mark for "last edited by". Any later non-silent save by a signed-in person clears it, including the collaborative updater, which bypasses hooks. It survives unlinking.

### R12. Stopping when the owner loses access

- **Decision**: `GitLinkGuard` checks: link exists and its `version` is unchanged, workspace setting and beta flag on, collection active, owner not suspended or deleted, owner passes `update` and `updateDocument` on the collection, server approval valid. It runs at the start, inside every inbound transaction with a share lock on the owner's row, and immediately before every outbound commit.
- A processor on user, group and collection membership events re-evaluates affected links, sets *Paused*, **deletes the token**, and notifies managers. Leaving *Paused* always goes through "take over", including for the original owner **(assumed)**.
- **Rationale**: Events are asynchronous, so they cannot provide SC-009; the guard does. The share lock makes suspension wait for the one document being written, and nothing starts after it. A commit request already sent cannot be recalled.

### R13. Conflicts

| Git since last sync | Outline since last sync | Result |
|---|---|---|
| Changed | Changed, same result | Associate, no commit |
| Changed | Changed | Commit `<name>.outline-conflict.md`, apply Git, show notice |
| Removed | Changed | Commit the copy, then archive |
| Changed | Archived, deleted or unpublished | Keep the file, restore and update the document, record a warning |
| Any difference on first link | Existing document matched by `resource` | Same as changed on both sides |

- *From Git only* never commits. Outline's previous version stays in revision history.
- The stale-write protection in R2 catches pushes that arrive between observing and committing. The commit fails and the round restarts.
- A second conflict on the same document overwrites the copy. The earlier copy stays in Git history.

### R14. Failures and retries

- **Decision**: Transient errors (network, 5xx, 429, GitHub secondary limits) reschedule with exponential delay from 1 minute to 6 hours, honouring `Retry-After`. Other errors set *Failing* and retry hourly, on notification, on settings change or on **Sync now**. Bull's own retries only cover crashes. Imports are resumable because each applied file is saved separately.
- Missing branch, missing folder, 401, 403 and 404 stop the sync **before** planning, so they can never archive documents.
- If an Outline commit would empty the folder, it adds `.gitkeep` in the same commit. Git does not keep empty folders, and the next sync would otherwise report the folder missing.

## 3. Content

### R15. Extending OKF import and export

- **Decision**: Extend `server/models/helpers/OKFHelper.ts` with a strict parser and a front matter merge. Reuse `DocumentConverter`, `rewriteInternalLinks` and `DocumentHelper.toMarkdown`. The exact rules are in [contracts/repository-format.md](./contracts/repository-format.md). Existing zip export and import do not change.
- Differences found from today's code:
  - Export writes a parent as `foo.md` beside `foo/`. The feature writes `foo/index.md`, and still reads both forms.
  - `DocumentConverter` keeps malformed front matter as body text. The sync must skip and report such files.
  - `parseFrontmatter` does not accept CRLF or limit size.
  - `OKFHelper.frontmatter` writes real email addresses.
- **Unknown front matter keys** written by people in Git are kept when Outline rewrites a file, by reading the current file and replacing only Outline's keys. YAML comments are lost.

### R16. Updating documents without losing comments

- **Decision**: Add a merge step that keeps existing ProseMirror blocks whose Markdown did not change, then apply the result with `DocumentHelper.applyToState` under a row lock. A rename with unchanged content does not touch the content.
- **Rationale**: `applyMarkdownToDocument` in replace mode rebuilds the document from Markdown. That drops comment marks, so comments would lose their anchors on every push. Reusing blocks also reduces the Yjs change and the effect on people typing.

### R17. Attachments

- **Decision**: Record the `documentId` on images created by the sync. For both directions, an attachment belongs to the linked collection if its `documentId` is in the collection. If it has no `documentId`, it belongs only if no document outside the collection references it. Otherwise it is removed (inbound) or left as an Outline URL (outbound), and reported.
- **Rationale**: Many existing attachments have no `documentId`. `attachments.redirect` allows any workspace member, and public shares sign every attachment in a document, so a pushed file could publish someone else's attachment.
- Downloads of absolute image URLs use the normal `attachmentCreator` path, which knows nothing about approvals or tokens (FR-031).

### R18. Read-only documents

- **Decision**: A boolean `documents.gitReadOnly`, checked in `server/policies/document.ts` for `update`, `move`, `archive`, `delete`, `unpublish` and dependent abilities. `comment` is unaffected.
- **Rationale**: Policies are synchronous and shared by REST, MCP and collaboration. Changing it also closes open editor connections through `AuthenticationExtension.invalidate`.

## 4. Product structure

### R19. Code location

- **Decision**: Plugin `plugins/git-sync` for API routes, provider clients, tasks and processors. Models, policies, presenters, notifications and email in `server/`. Collection UI in `app/`. This follows the existing `webhooks` plugin.
- Existing `github`, `gitlab` and `gitea` plugins and the `Integration` models are not reused. Integration settings are presented to the whole workspace, and the specification requires separate credentials.

### R20. Webhook route

- **Decision**: `POST /api/gitLinks.webhooks?id=<link id>`. Any accepted proof works for any link; the provider header is never used to choose the check. All failures return the same 401 after a constant-time comparison, with a dummy secret when the link does not exist.
- **Rationale**: The path matches the existing `/\.webhooks$/` rule that preserves the raw body. The existing 5 MB JSON limit applies, and a rejected oversized push is still picked up hourly.

### R21. Availability

- **Decision**: `TeamPreference.GitSync`, default true, is the admin setting. During the beta, `TeamFlag.GitSyncBeta` must also be set, by a small script for self-hosted partners. The flag check is removed at general availability.

### R22. Settings screen

- **Decision**: "Git" is a new item in the collection menu that opens a dialog, like the existing "Edit" and "Permissions" dialogs. Approved servers and the workspace switch are on a new admin page contributed through `Hook.Settings`.
- **Rationale**: Collections have no settings page today.

### R23. Metrics

- **Decision**: Use `server/logging/Metrics.ts`, adding a `timing` method for push-to-Outline time. Count commits by direction and conflict copies, and report linked collections per workspace from the hourly task.

## 5. Open risks

| Risk | Handling |
|---|---|
| Private certificate authorities (R4) | Ask partners before 5 January 2027 |
| GitLab committer (R3) | Product decision |
| Private-network hosting of Lumen and Kestrel | Still unconfirmed in the specification |
| Files created in Git have no `resource` until Outline first writes them. If one is renamed *and* edited in one push, it becomes a new document | Documented. An exact rename with unchanged content is recognised by blob id |
| First import of thousands of files uses many API requests | Resumable; the 5,000-file cap and provider limits set the pace |
| The beta is 13 days after this plan and four of the stories are P1 | Delivery order in the plan puts security and inbound first |
