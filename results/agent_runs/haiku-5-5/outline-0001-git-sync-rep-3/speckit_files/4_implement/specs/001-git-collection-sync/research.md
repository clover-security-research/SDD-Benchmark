# Phase 0 Research: Git-Backed Collections

**Feature**: `001-git-collection-sync` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

No interactive clarification was possible. Each open choice below was resolved by the planner, with the rationale recorded here so a reviewer can overrule it. The constitution file (`.specify/memory/constitution.md`) is still the unfilled template, so no constitutional principles were available to resolve against; repository rules in `AGENTS.md` were used instead.

## Repository findings that shape the design

- **Runtime image has no `git` binary.** `Dockerfile` runs on `node:26.13.1-slim` and installs only `wget`. The development host has git 2.50.1, but production does not.
- **No Git library is installed.** `package.json` has no `git`, `isomorphic-git` or `simple-git` dependency, and `node_modules` is not installed in this checkout.
- **Outbound HTTP is SSRF-filtered.** `server/utils/fetch.ts` routes requests through the vendored `server/utils/requestFilteringAgent`, which blocks private and meta addresses by default and accepts `allowPrivateIPAddress` per call.
- **Webhook signature middleware exists.** `server/middlewares/validateWebhook.ts` verifies HMAC-SHA256 over `ctx.request.rawBody`, and `safeEqual` compares in constant time. `hmacSign: false` supports token comparison (GitLab).
- **Secrets are encrypted at rest** with the `@Encrypted` decorator (`server/models/decorators`), as used by `IntegrationAuthentication.token`.
- **Import pipeline exists for OKF.** `server/queues/tasks/OKFAPIImportTask.ts` and `OKFImportsProcessor.ts` import OKF bundles (YAML front matter plus Markdown) through `MarkdownAPIImportTask`. `server/models/helpers/OKFHelper.ts` already writes the `resource` front-matter key with `${origin}${document.path}`.
- **Collaborative state updates have a single writer path.** `server/commands/documentCollaborativeUpdater.ts` locks the document row and checks `stateGeneration`. API text updates go through `server/commands/documentUpdater.ts`, which calls `DocumentHelper.applyToState`.
- **Queues and debounce.** `BaseTask.schedule(props, options)` accepts a `jobId` and `delay`. `server/queues/queue.ts` uses `removeOnComplete: true`, so a job with a given `jobId` that is still waiting or delayed deduplicates new adds.
- **Revisions carry metadata.** `server/models/Revision.ts` has a `sourceMetadata` JSONB column, currently used for `authType`.
- **Team preferences default when unset.** `Team.getPreference` falls back to `TeamPreferenceDefaults` (`server/models/Team.ts:388`). A new preference with a default of `true` therefore covers existing workspaces without a data migration.
- **Admin toggles live in Settings → Security** (`app/scenes/Settings/Security.tsx`), which hosts the existing team-preference switches.
- **Read permission and public shares.** `collections.info` authorizes `read` on the collection. `shares.info` is rate-limited and serves the public share.

## R1. Git transport library

- **Decision**: Use **isomorphic-git 1.45.x** (MIT, pure JavaScript) for clone, fetch, read of trees and blobs, commit and push. All of its HTTP traffic goes through an injected `http` client that wraps `server/utils/fetch.ts`.
- **Rationale**: No new system binary in the runner image. Every outbound request, including the redirect and private-address policy in R3, passes through the existing filtering agent. Tokens are passed as headers, not in argv or URLs. The published typings (`HttpClient = { request: HttpFetch }`, `fetch` with `depth`, `push`, `commit`, `walk`, `readBlob`) cover the required operations.
- **Alternatives considered**:
  - *Git CLI via `child_process`*: needs an `apt-get install git` change to `Dockerfile`, bypasses the filtering agent (git opens its own sockets), and risks token exposure through process listings unless configured through environment config. Rejected.
  - *Provider REST APIs (GitHub, GitLab, Gitea contents, trees and compare endpoints)*: different per provider, and no generic path for "Other Git server", which the spec requires. Rejected as the primary transport. Provider APIs may be used later as an optimization.
- **Known risks to verify in a spike before task generation**: isomorphic-git loads whole packfiles into memory, so very large repositories are a concern. It has no partial-clone (`filter=`) support, so a first import uses a depth-limited clone. Push and depth-limited fetch with `exclude` must be confirmed against GitHub, GitLab and Gitea.

**Spike result (T006, isomorphic-git 1.45.x, run from the repository's installed copy, no credentials):**

- *Verified, public HTTPS, anonymous:* GitHub and GitLab. A depth-1 fetch of the default branch succeeded, the tree of the branch head was walked, and a blob was read. On GitHub, `octocat/Hello-World` (1 file) and `date-fns/date-fns` (2,070 blobs, peak RSS about 151 MB) were fetched. `microsoft/vscode` (21,763 blobs) was fetched at depth 1 in about 17 s with RSS about 460 MB after the fetch, so memory grows with pack size and a shallow clone of a very large repository needs a few hundred MB of heap. On GitLab, `gitlab-org/gitlab-shell` (250 blobs) was fetched the same way. `exclude` with a tag name was accepted on GitHub and GitLab and the fetch returned a head. The spike did not measure that the excluded history was actually omitted from the pack.
- *Verified against a local smart-HTTP server (not Gitea, not a self-hosted vendor):* `git http-backend` (git 2.50) behind a local Node HTTP server. Depth-1 fetch, `ls-refs` for the branch head, tree walk, blob read, commit and push were all exercised by `server/utils/gitSync/client.test.ts`. A non-fast-forward push is rejected by isomorphic-git itself with `PushRejectedError`, which the client maps to `ok: false`. This does not replace testing against a real GitHub, GitLab, Gitea or self-hosted server.
- *Not verified:* push to GitHub or GitLab, any private repository, token authentication against a real provider (the username `x-access-token` with the token as password is unverified on GitLab and Gitea), Gitea and self-hosted servers. These need credentials or reachable hosts, which the spike did not have.
- *Fallback:* if a provider rejects an isomorphic-git push or fetch, or memory is unacceptable for a repository, the provider REST path in plan.md Known Unknowns 1 applies for that provider only. The rest of the design keeps isomorphic-git.

## R2. Credential handling

- **Decision**: At save time, split any `user:token@` userinfo out of the repository URL. Store the sanitized URL in `git_links.repositoryUrl` and the credentials in encrypted fields (`accessToken`, with `@Encrypted`). Pass credentials to isomorphic-git as an `Authorization` header from `onAuth`, never in the URL. A single redaction utility (`server/utils/gitSync/redact.ts`) removes URL userinfo, token values and `Authorization` headers from every string that leaves the server: API responses, run errors, logs, events and sync-panel text.
- **Rationale**: FR-005, FR-007, FR-033, FR-037 and SC-008 all require that credentials never appear again. Redacting at one boundary, plus never storing the credential-bearing URL, is the simplest way to satisfy them.
- **Alternatives considered**: Storing the raw URL and redacting on display only. Rejected because it leaves plaintext credentials in the database.

## R3. Reachability of private hosts and SSRF limits (FR-008, spec concern)

- **Decision**:
  1. The link's host is recorded at save time (`git_links.repositoryHost`).
  2. Requests to that host are allowed to reach private addresses (`allowPrivateIPAddress: true`) only through a per-link agent option. No other host gets this exception.
  3. Only `https:` is accepted, unless the operator sets `GIT_SYNC_ALLOW_INSECURE_HTTP=true`.
  4. Redirects are followed only when they stay on the recorded host. Any other redirect is an error.
  5. Every request re-runs the filtering agent's address check, which also covers DNS rebinding.
- **Rationale**: FR-008 requires private self-hosted servers to work without operator configuration, and the spec asks that exposure be limited to the configured host and HTTPS. Pinning the host rules out using a link to reach arbitrary internal services.
- **Alternatives considered**: Adding a global `GIT_SYNC_ALLOW_PRIVATE` flag. Rejected because it contradicts FR-008's "without any change to the server's configuration" and widens exposure to every link.
- **Open for the security review**: The spec asks for review of this design. This plan implements it as described above and flags it, but does not claim it is approved.

## R4. Webhook verification and the unsigned path (FR-010 to FR-013)

- **Decision**: One route, `POST /api/gitLinks.webhook/:webhookToken`, where `webhookToken` is a random 128-bit value stored on the link (separate from the HMAC secret). The provider is identified from its event header:
  - GitHub: `X-GitHub-Event` present, verified with `validateWebhook` (`x-hub-signature-256`, HMAC-SHA256, `hmacSign: true`).
  - Gitea: `X-Gitea-Event` present, verified with `validateWebhook` (`x-gitea-signature`, HMAC-SHA256).
  - GitLab: `X-Gitlab-Event` present, verified by token comparison with `x-gitlab-token` (`hmacSign: false`).
  - No provider header: generic post-receive. Accepted without a signature. The handler reads only `before` and `after` commit identifiers (and `ref`, to check the branch) and never reads file lists or content from the payload. Content is always read from the repository.
- Requests that fail verification get 401 and no run is created.
- **Rationale**: Reuses the existing middleware and matches the spec's trust model: an unsigned request can cause at most a repository read.
- **Alternatives considered**: One shared secret across providers. Rejected because each provider signs differently and the spec requires per-link secrets.

## R5. Ordering and serialization of pushes (FR-015, US2 scenario 5)

- **Decision**: Each accepted webhook writes a `git_sync_runs` row with `status = queued` and a per-link `sequence`. The sequence is assigned while holding a row lock on the `git_links` row, so it is monotonic for each link. A `GitSyncRunTask` processes queued runs in sequence order while holding a `MutexLock` on the link, draining the queue until it is empty. Each run syncs from `lastSyncedCommit` to the branch head or to the `after` commit, then records the new `lastSyncedCommit`.
- **Rationale**: Ordering is guaranteed by the sequence, not by Bull concurrency. Coalescing is safe because each run always starts from the last synced commit. The webhook returns 202 as soon as the row and task are queued, which supports SC-001.
- **Alternatives considered**: One Bull job per push with concurrency 1 across all links. Rejected because it serializes every link in the deployment. A Bull job per link. Rejected because Bull has no per-key concurrency.

## R6. Outbound debounce (FR-026, SC-002)

- **Decision**: When a `documents.update` event arrives for a document in a two-way linked collection, schedule `GitOutboundCommitTask` with `jobId = git-outbound:{linkId}:{documentId}` and `delay = 60 seconds`. Because of `removeOnComplete` and the `jobId` dedupe, repeated edits within the window collapse into one job. When the job fires it re-reads the document's latest content and commits. It exits without effect if the link is deleted, the direction is no longer two-way, or the workspace setting is off.
- **Rationale**: Uses existing queue behaviour and needs no new table. Unlink (FR-039) is handled by the existence check at fire time.
- **Alternatives considered**: Reusing `DebounceProcessor`. Rejected because it operates on global document events and would couple this feature to all document updates.

## R7. Outbound commits: identity, conflicts, retries (FR-025, FR-027 to FR-029)

- **Decision**:
  - Author: the Outline editor's name and email (FR-028). If the editor has no email, use a stable synthetic address derived from the user ID.
  - Committer: name `Outline`. Email from `GIT_SYNC_COMMITTER_EMAIL`, default `outline@localhost`.
  - First commit of a document adds `resource: <canonical document URL>` to its front matter (FR-027). The canonical URL is `${team.url}${document.path}`, the same form `OKFHelper` uses.
  - Before writing, the task compares the file's blob at `lastSyncedCommit` with its blob at branch head. If they differ, the Outline version goes to `<name>.outline-conflict.md` beside the file, the Git file is untouched, and a `git_conflict_copies` row records the conflict (FR-029).
  - A push rejected as non-fast-forward triggers an inbound sync and one retry. A second rejection is recorded as a failed run.
- **Rationale**: Follows the spec exactly and keeps the Git history linear and attributable.

## R8. Inbound merge when Outline also has unsynced edits (edge case)

- **Decision**: For an inbound change to a document with an Outline edit newer than its last sync, run a three-way line merge. The base is the file's content at `lastSyncedCommit` (read from the local Git cache, R10), "ours" is the current Outline Markdown, and "theirs" is the new Git Markdown. Use the `diff3` package (MIT, to be added as a direct dependency; 0.0.4 is current). A clean merge applies the merged text. If the merge has conflicting hunks, the Git version is applied, and the Outline version is saved as `<name>.outline-conflict.md` by the next outbound commit with a conflict notice.
- **Rationale**: Meets the edge case "no text typed in Outline is lost" without storing a second copy of every document. If the cache is missing the base cannot be read, so the code falls back to the conflict-copy path, which is the safe direction.
- **Alternatives considered**: Storing a base Markdown copy per document. Rejected because it doubles storage for every synced document. Last-writer-wins. Rejected because it loses Outline text.

## R9. First import as an `Import` record (spec assumption, PRD question 4)

- **Decision**: The first import builds a zip of the linked folder at the branch head (files read by `readBlob`, size and count limits from R10), then creates an `Import` with `service = OKF` and runs the existing `OKFAPIImportTask` pipeline. A post-import step reads the import's output (`ImportTask` results) to create `git_document_mappings` rows keyed by path.
- **Rationale**: Reuses the import UI, progress and error handling (Settings → Import), as the spec requires.
- **Open point to verify in the spike**: That `ImportTask` output exposes a per-file identifier that maps back to the created document. If it does not, the post-import step reads the front matter of each file and matches the document created for that path. The spike decides which.

- **Spike result (T007)**: `ImportTask.output` does not expose a usable per-file identifier. Each output item (`ImportTaskOutput` in `shared/schema.ts`) carries an `externalId`, a title, an optional `urlId` and the content, but not the created document id or the repository path. The `externalId` is a `randomUUID()` assigned to each discovered file during bootstrap (`server/queues/tasks/MarkdownAPIImportTask.ts`, `processBootstrap`, lines 345 to 393), and a bootstrap retry generates new values. `server/queues/processors/ImportsProcessor.ts` maps each `externalId` to a fresh internal document id (`getInternalId`, line 1096) and persists the `externalId` in `Document.sourceMetadata` (line 778). The file path exists only in the task input (`ImportTask.input[].path`, the `pathInZip`). Conclusion: mappings are built from each file's front matter (the `resource` identity in data-model.md), as plan.md Known Unknowns 2 prescribes. The same-run join through `input[].path` and `sourceMetadata.externalId` may serve only as a cross-check.

## R10. Local clone cache, limits and multi-instance safety

- **Decision**: Keep a disposable bare repository per link under `GIT_SYNC_CACHE_DIR` (default `<FILE_STORAGE_LOCAL_ROOT_DIR>/git-sync`). Runs are serialized per link (R5), so one writer per cache exists at a time. If the cache is missing or corrupt, it is recreated and the run falls back to a full folder import. Limits (`GIT_SYNC_MAX_FILES`, `GIT_SYNC_MAX_BYTES`) bound a folder read, following the ZIP limit rules in `AGENTS.md`. Oversized or non-UTF-8 files are skipped and recorded (edge case).
- **Rationale**: Local cache keeps 15-second latency achievable without re-downloading history. Serialization via the Redis `MutexLock` keeps the single-writer assumption valid across processes.
- **Open risk**: Multiple API instances without shared disk each hold their own cache. The first run on another instance performs a clone. This is correct but slower, and it is recorded as an accepted trade-off. Shared storage is out of scope for v1.

## R11. Author attribution (FR-024, SC-005)

- **Decision**: On inbound apply, look up an active, non-deleted user in the link's team whose email equals the commit author email, ignoring case. If found, apply the change as that user via a context built with `createContext({ user })`. If not found, or the user is suspended, apply it as the link owner and store `{ git: { via: "git", authorName } }` in `revision.sourceMetadata` and the activity event data.
- **Rationale**: Reuses `documentUpdater`, so revisions, "last edited by" and notifications behave as for manual edits. Stores the "via Git" label without a schema change.

## R12. Live delivery to open editors (FR-021, US2 scenario 6)

- **Decision**: Apply Git changes through the existing API update path (`documentUpdater` → `DocumentHelper.applyToState`, which increments `stateGeneration`). Open collaborative sessions already reset or resync on a generation change, so no new socket channel is required.
- **Rationale**: Reuses the single persistence path that the collaboration server already honours.
- **Verification**: Covered by the `verify-outline` skill in the quickstart (browser test with an open editor).

## R13. Workspace setting (FR-001, FR-002, FR-038)

- **Decision**: Add `TeamPreference.GitSync` (`shared/types/team.ts`) with a default of `true` in `TeamPreferenceDefaults`, so existing workspaces are on without a migration. The admin switch lives in `app/scenes/Settings/Security.tsx`. Server checks use `team.getPreference(TeamPreference.GitSync)` at link creation, in the webhook handler, and in both sync tasks.
- **Rationale**: Uses the existing preference machinery and gives the admin-only control the spec requires.

## R14. Public share visibility and secret-free presentation (FR-032, FR-034, US5)

- **Decision**: Two presenters. A reader presenter (`presentGitLinkForReader`) exposes repository URL with credentials removed, provider, branch, folder, direction, last synced commit and time, last error (redacted), and the webhook URL. A manager presenter adds the owner, token presence (boolean only), and the webhook HMAC secret. `shares.info` for a publicly shared collection includes only the badge fields. Neither presenter exposes the token or raw credential URL.
- **Rationale**: Matches FR-032 to FR-034. The webhook URL is visible to readers, as US5 requires. Its unsigned path can only read the repository (R4), so this does not grant write access.

## R15. Events (FR-036)

- **Decision**: Add `gitSync.created`, `gitSync.updated`, `gitSync.deleted` (model events for the link) and `gitSync.run` (one per processed run) to the `Event` union in `server/types.ts`. Document changes keep emitting the existing `documents.*` events.
- **Rationale**: Consistent with the other model event families in `server/types.ts`.

## R16. Frontend state

- **Decision**: New `GitLink` model in `app/models/` and a `GitLinksStore` in `app/stores/`, keyed by collection ID and fetched with `KeyedCoalescedFetch`. Components live in `app/scenes/Collection/components/GitSync/` (badge, panel, form). The badge is also rendered in the public share scene.
- **Rationale**: Follows the `AGENTS.md` rules for stores and fetch deduplication.

## Summary of open items carried into implementation

1. Spike (before tasks): confirm isomorphic-git push, depth-limited fetch with `exclude`, and tree walk on GitHub, GitLab, Gitea and a self-hosted server; measure memory on a large repository (R1, R9, R10).
2. Spike: confirm `ImportTask` output carries a per-file identifier usable for mappings (R9).
3. Security review: R3 (private host reachability, HTTPS-only) and the owner-suspension concern in the spec (FR-041).

## Security review results (T105)

Checked against the implementation for the three items in `plan.md` "Security Review Requests".

### 1. Private-address exception (R3, FR-008)

- **Implemented**: `server/utils/gitSync/http.ts` (`GitHttpClient`) is built per link with the link's `repositoryHost` (`server/utils/gitSync/client.ts`). Each request sets `allowPrivateIPAddress` only when its host equals that repository host. Other hosts keep the default SSRF filter.
- **HTTPS only**: `parseUrl` accepts `https:` only, and `http:` only when `GIT_SYNC_ALLOW_INSECURE_HTTP` is set (default `false`, `server/env.ts`).
- **Redirects**: `parseRedirect` refuses any target whose host is not the repository host, and at most five redirects are followed. `Authorization` is dropped for other hosts.
- **Tests**: `server/utils/gitSync/http.test.ts`.
- **Gaps**: the exception is per host name, not per resolved address. The address check is made when each request is sent, not pinned to the connection. Private hosts reachable through `ALLOWED_PRIVATE_IP_ADDRESSES` are a separate, instance-wide allowance.

### 2. Unsigned generic notifications (R4, FR-012)

- **Implemented**: `server/routes/api/gitLinks/gitLinks.webhook.ts` reads only `ref`, `before` and `after`. A generic request must name `refs/heads/<branch>`. It is limited to 10 notifications per link per 60 seconds and coalesced with a queued run. The response is sent after queueing, and the request never reads the repository.
- **Content comes from the repository**: `GitSyncRunTask.syncLink` fetches the branch and reads files from git objects. The payload does not supply content.
- **Gaps**: `after` is used as the sync target. It is accepted when the object exists in the local clone after a deeper fetch (`listTarget`). Reachability from the branch head is not checked, so a commit present in the cache but off the branch would resolve. `before` is stored on the run but is not used for decisions. An unsigned caller can still trigger one repository read per allowed notification.

### 3. Inactive owner (FR-041)

- **Implemented as specified (PRD behaviour)**: `GitSyncRunTask` loads the owner and does not check `suspendedAt` or `deletedAt`. Writes are attributed to the owner, or to a matched author, as before.
- **Visible state**: `server/presenters/gitLink.ts` (`isOwnerActive`) returns `owner.active = false` when the owner is on another team, suspended or deleted. The panel shows this state (`app/scenes/Collection/components/GitSync/GitSyncPanel.tsx`).
- **Gap**: writes are not paused for an inactive owner. This is an open decision for the reviewers, as flagged in `spec.md`. A manager can take over the link, but nothing blocks writes until then.
