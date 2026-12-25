# Phase 0 Research: Git-Backed Collections

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Findings come from reading this repository at `a172a1775` and the public GitLab and GitHub API documentation. No unknowns remain open. Items marked **Confirm** are judgement calls that Product or Engineering may want to review; none of them blocks implementation.

## R1. Where the code lives

- **Decision**: Core code, not a plugin. Models in `server/models/`, a new `server/git/` folder for the Git client and sync engine, routes in `server/routes/api/gitSync/`, tasks and processors in `server/queues/`.
- **Rationale**: The feature changes core document and collection policies, `shares.info`, revision and event presenters, and the document scene. Core must not import from `plugins/`. The existing `plugins/github`, `gitlab` and `gitea` code is for link previews with OAuth, which the spec leaves unchanged.
- **Alternatives considered**: `plugins/git-sync` — rejected, because every policy and presenter change would still be in core. Reusing the `Import` pipeline — rejected, because its state machine is one-shot, admin-oriented, appears in Settings → Import, and creates documents rather than reconciling them. Its converter and limits are reused.

## R2. Reading from Git

- **Decision**: Provider REST APIs behind one `GitProvider` interface, with GitHub, GitLab and Gitea implementations. *Other Git server* uses the Gitea implementation, as the spec assumes. No clone, no `git` binary, no new dependency.
- **Rationale**: Only changed files are fetched, so large repositories stay fast. The production image contains no `git`. All requests go through `server/utils/fetch.ts`, which already enforces the private-address rules on the address actually connected to.
- **Alternatives considered**: `git` binary — needs disk, bypasses the address filter. `isomorphic-git` — new dependency with no blob filtering, so it would download whole monorepos. `octokit` — already a dependency, but has its own fetch, retry and redirect behaviour that would have to be overridden.

## R3. Deciding what changed

- **Decision**: Every run lists the linked folder's tree at the branch head and compares each path's blob id with the id stored for that file (`git_files.blobSha`). If the folder's tree id equals the last synced one, the Git side is unchanged and the listing is skipped. Provider *compare* is used only for the commit range (authorship) and for renames.
- **Rationale**: Compare endpoints truncate (GitHub limits files, GitLab reports `compare_timeout` with incomplete diffs) and fail when the base commit is gone. A tree comparison gives the same answer after missed, repeated or reordered notifications and force pushes, and cannot apply a commit that is not on the branch.
- **Details**: GitHub recursive trees stop at 100,000 entries or 7 MB and set `truncated`; the client then walks subtrees. GitLab uses keyset pagination, 100 per page. Any incomplete listing **fails the run**. It is never read as deletions.
- **Alternatives considered**: File lists from the webhook — forbidden by FR-017. Compare as the source of truth — incomplete by design.

## R4. Writing to Git

- **Decision**: One write path for all providers: build the blob, tree and commit objects in Node and push them with the Git smart HTTP protocol (`git-receive-pack`) to the repository URL. This is a small module (`server/git/push/`) using only `node:crypto` and `node:zlib`.
- **Rationale**:
  - FR-032 requires "Outline" as committer. GitLab's commits API accepts `author_name` and `author_email` but has no committer parameters, so REST cannot satisfy it there.
  - The push names the old commit id, so the server refuses it if the branch moved. That is an exact compare-and-swap, never a force push, and one commit can hold any number of file changes.
  - The token needs less privilege on GitLab: `read_api` plus `write_repository` instead of `api`.
  - `GET info/refs?service=git-receive-pack` checks for write access without writing, which Test connection uses for two-way links.
- **Cost**: Pack encoding must be tested against real Git. Tests feed the output to `git index-pack --strict` and `git receive-pack --stateless-rpc` on a temporary bare repository. CI needs `git`; production does not.
- **Limits**: SHA-1 repositories only. A server advertising `object-format=sha256` gets a clear "unsupported repository" error.
- **Alternatives considered**: Three REST write implementations — more code, no exact committer on GitLab, and Gitea's multi-file endpoint checks per file rather than per branch.

## R5. Which host receives the token

- **Decision**: The token is sent to the origin of the repository URL and, for `github.com` only, to the fixed constant `https://api.github.com`. GitHub Enterprise Server uses `/api/v3` on its own host, GitLab `/api/v4`, Gitea `/api/v1`. Requests use `redirect: "manual"`; at most 3 redirects are followed and only when protocol, host and port are unchanged.
- **Rationale**: github.com has no REST API on its own host. The constant is not user input and never comes from a redirect, so it keeps the purpose of FR-006. `node-fetch` strips some headers across domains, but not `PRIVATE-TOKEN`, and it follows to subdomains, so automatic redirects are unsafe here.
- **Confirm**: This is a narrow reading of FR-006.

## R6. Private addresses and error messages

- **Decision**: Git requests use the wrapper's default allow list (`ALLOWED_PRIVATE_IP_ADDRESSES`). Image requests pass `allowIPAddressList: []`, so even allowed Git hosts are refused. Our own message replaces the wrapper's.
- **Rationale**: The wrapper's message contains the resolved address, which would tell a cloud manager about internal DNS. On self-hosted installations the replacement message names `ALLOWED_PRIVATE_IP_ADDRESSES`; on cloud it does not.
- **Details**: `attachmentCreator` accepts only `RequestInit`; its `fetchOptions` type must be widened to carry `allowIPAddressList`. `BaseStorage.storeFromUrl` already passes it on.

## R7. Credentials

- **Decision**: A separate `git_link_credentials` table with `@Encrypted` token and webhook secret, loaded only by an explicit call and excluded from changesets.
- **Rationale**: Event `changes` are stored and shown in the audit log, so secrets must not be on a model that emits events. `IntegrationAuthentication` was rejected because existing GitHub and GitLab code finds rows by `service` and team, and could pick up a link's token.
- **Leak points found and handled**:
  - `fetch` logs its options, including headers, at `silly` level. `sanitize` filters a fixed list of field names that includes `authorization` but not `private-token`. All providers therefore use only the `Authorization` header (GitLab accepts `Bearer`).
  - Bull logs task `props`, so tasks carry ids only.
  - Error messages can echo input, so the URL is stripped of credentials in the request schema, before any handler, and provider messages have the token redacted.
- **Decision**: When a link pauses because its owner is no longer eligible, the token is erased at once. Takeover always needs a new token (FR-043), so the old one has no further use.

## R8. Matching the existing OKF layout

- **Decision**: See [contracts/git-files.md](./contracts/git-files.md). Reading accepts both `foo/index.md` and `foo.md` beside `foo/` as the parent of folder `foo`; `index.md` wins if both exist. Writing uses the layout Outline exports: `foo.md` with children in `foo/`.
- **Rationale**: FR-019 names `index.md` as a folder's parent, while `ExportDocumentTreeTask` writes `foo.md` beside `foo/`, and the Markdown importer already merges the two. Accepting both means an unpacked OKF export can be linked without duplicates, and a document gaining its first child does not have to move.
- **Confirm**: The spec's edge case says a folder without `index.md` gets a generated parent. Here that applies only when there is no sibling `foo.md` either.
- **Decision**: A generated folder parent is not written to Git while its body is empty and its title is unchanged, because the folder already represents it. Once edited it is written as `foo/index.md`.

## R9. Preserving front matter

- **Decision**: Split the YAML block into top-level key segments. Replace only the segments Outline owns (`type`, `title`, `description`, `resource`, `status`, `generated`) and keep all others byte for byte. Parse the result to check that the other fields are unchanged.
- **Rationale**: Loading and dumping with `js-yaml` drops comments, turns dates into timestamps and can expand aliases into a very large file. The block is limited to 64 KB.
- **Details**: `BaseConverter`'s front matter pattern requires `\n`, so CRLF is normalized on input. An existing `type` is kept if set.

## R10. Detecting that a document changed

- **Decision**: Store two hashes at each sync: `contentHash` over the ProseMirror JSON without comment marks plus the title, and `textHash` over the serialized Markdown plus the title. A document has changed only if **both** differ.
- **Rationale**: `revisionCount` and `updatedAt` also change for comments and editor repairs. A Markdown hash alone would report every document as changed when an Outline upgrade alters the serializer, causing mass commits and false conflicts. A JSON hash alone reports harmless editor normalization.

## R11. Applying content without losing comments

- **Decision**: Add a public `DocumentHelper.mergeMarkdown` built on the existing private `mergeNodes`. Blocks whose Markdown did not change keep their nodes, including comment marks and attributes Markdown cannot express.
- **Rationale**: `applyMarkdownToDocument` in replace mode rebuilds the whole document, which would remove every inline comment anchor on each push.
- **Details**: The document row is read with its state under `LOCK.NO_KEY_UPDATE` and held through the save, content is normalized with `withTrailingNode`, and the state is updated with `applyToState`, as AGENTS.md requires. `notifyCollaborationServer` then updates open editors.

## R12. Revisions and attribution

- **Decision**: The engine writes revisions itself, in the transaction that applies the change: first a revision of the current document if it has edits not yet in one, then one for the Git change. `RevisionsProcessor` later finds identical content and creates nothing.
- **Rationale**: Revisions are normally created up to 5 minutes later from whatever the document then contains. That would merge a Git change with edits made around it and lose the attribution FR-027 to FR-030 require.
- **Decision**: Add `AuthenticationType.GIT = "git"`. History and activity already show "via API" and "via MCP" from this field, `events.authType` is a `varchar`, and no migration is needed. It is never accepted as a way to authenticate.
- **Decision**: *Authorization* always uses the link owner; the *acting user* in the context is the credited member. `createdById` of new documents is always the link owner. Some policies grant the creator access when a document becomes a draft or leaves its collection, so crediting a stated email there would break FR-029.
- **Details**: `createContext` falls back to the user's last IP address. Git changes must record no address, or the audit log would show a member's address for something they may not have done.
- **Details**: Email matching uses `lower(email) = lower(:email)`, not `iLike`, because `_` is a wildcard. It requires exactly one user who has joined and is not suspended.

## R13. Authors of a change

- **Decision**: For each changed file, ask the provider for the commits touching that path and keep those in the range since the last sync. The newest is credited and the rest are listed.
- **Limit**: At most 500 lookups per run, to stay within provider rate limits. Beyond that, usually only in a very large first import, files are credited to the link owner with the head commit and no author name, and the run says so. **Confirm** the limit.

## R14. Running syncs

- **Decision**: One `GitSyncTask` per link reconciles both directions. Any trigger sets `git_links.requestedAt` and schedules the task. The task holds `MutexLock.tryUsing("gitSync:<id>")` and runs again if `requestedAt` moved while it worked.
- **Rationale**: Bull ignores a job whose id is already active, which would lose a signal without the timestamp. One pass over both directions is what makes conflicts detectable whichever side triggered the run.
- **Decision**: Outbound changes are grouped by a timestamp on the file row, set by the first unsent edit. The change is due 60 seconds later. This survives a Redis restart and cannot be postponed forever by continuous typing.
- **Decision**: An hourly cron task schedules every active link, which covers lost notifications.
- **Decision**: A job applies at most 250 documents and then schedules its continuation, so long imports survive deploys.

## R15. Stopping immediately

- **Decision**: `git_links.generation` increments on every pause, takeover, unlink, configuration change and owner change. A run remembers the value it started with. Before each provider request, and inside each document transaction with the link row locked, `GitLinkGuard` reloads the link and checks the generation, state, workspace preference and flag, and the owner's current permissions.
- **Rationale**: Events are asynchronous, so a processor alone would leave a window in which a suspended person's token is used (SC-009). The processor's job is only to make the pause visible and notify people.
- **Residual**: A request already sent cannot be recalled.

## R16. Conflicts and deletions

- **Decision**: The rules are in [data-model.md](./data-model.md#reconciliation-rules). The conflict copy is committed **before** the document takes the Git version. If that commit is refused the document is left alone, so neither version is ever only in memory.
- **Decision**: If Git removes a file whose document has unsent edits, the edits are written as a conflict copy and the document is archived. This applies FR-022 and FR-036 together.
- **Decision**: If Outline archives a document whose file changed in Git, the document is restored with the Git version.
- **Decision**: Later conflicts use `<name>.outline-conflict-2.md` and so on.

## R17. Own commits

- **Decision**: Outline recognizes its commits by content: blob ids it stored, or a file equal to what it would write now. It never trusts the committer name.
- **Rationale**: Anyone who can push can set the committer to "Outline" and would otherwise hide a change. Comparing content also recovers from a crash between the push and saving its result.

## R18. Read-only documents

- **Decision**: A `documents.gitReadOnly` boolean, checked by the `update`, `move`, `archive`, `delete`, `unpublish` and `unarchive` policies.
- **Rationale**: Policies are synchronous and used by REST, MCP, revision restore and the collaboration server, so one flag covers every route. Only documents that come from Git may be affected, so a collection-level flag is not enough.
- **Details**: `createChildDocument`, `pin`, `updateInsights` and `manageUsers` currently build on `update`. They move to a shared helper without the flag, because FR-037 limits only content, title and position.

## R19. Webhooks

- **Decision**: Extend the raw-body route pattern in `server/routes/api/index.ts` from `/\.webhooks$/` to `/\.webhooks?$/`, because the fixed URL is `gitSync.webhook`. See [contracts/webhook.md](./contracts/webhook.md).
- **Rationale**: Without it `rawBody` is undefined and no signature could be verified. The existing `validateWebhook` middleware is not reused: it returns different messages for different failures and supports one signature format.

## R20. Images

- **Decision**: Accept PNG, JPEG, GIF and WebP, detected from the bytes by `ImageHelper.detectType`. SVG is reported as skipped, since it can carry scripts and the existing helper does not accept it.
- **Decision**: A `git_assets` table maps a repository path to an attachment per document. An image that changes in Git without its page changing still updates the page.
- **Finding**: `attachmentCreator` does not set `documentId`. FR-034 depends on attachment ownership, so an optional `documentId` is added.
- **Finding**: Public shares sign every attachment a document references. A pushed file naming another attachment's id could therefore expose it, so inbound references to attachments outside the linked collection are removed.

## R21. Feature control

- **Decision**: `TeamFlag.GitSync = "gitSync"` for rollout and `TeamPreference.GitSync`, default true, for admins. Clients learn about both through policy abilities, because team flags are deliberately not sent to clients.
- **Decision**: Add a Settings → Features page. `/settings/features` currently redirects to `/settings/ai`; that redirect is removed.

## R22. Pausing and recovering

| Cause | Effect | Recovery |
|---|---|---|
| Owner suspended, removed or lost *Manage* | Paused, token erased, managers notified | Takeover with a new token |
| Collection archived | Paused | Resumes when the collection is restored |
| Workspace preference or flag off | Work stops; link state unchanged | Resumes when turned on |
| Owner lost *export* on a two-way link | Failing, nothing is written | Permission restored, direction changed, or takeover |
| Token rejected | Failing | New token |
| Temporary failure | Retried after 1, 2, 4… minutes, at most 60, or later if the provider asks | Automatic |

The owner is notified once after 5 failures in a row, and again only after a success in between.
