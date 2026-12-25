# Research: Git-Backed Collections

All Technical Context unknowns are resolved below. No `NEEDS CLARIFICATION` remains. The project constitution (`.specify/memory/constitution.md`) is an unfilled template, so the repository's `AGENTS.md` is used as the governing rule set.

## R1. Where the code lives

- **Decision**: A new plugin `plugins/git-sync` (server, client, shared) registers the API router, background tasks and processors through `PluginManager`. Persistent models (`GitLink`, `GitSyncRun`, `GitFileMapping`) and their migrations live in `server/models` and `server/migrations`, because policies, presenters, events and the document pipeline are core and cannot depend on a plugin.
- **Rationale**: Existing Git integrations (`plugins/github`, `plugins/gitlab`, `plugins/gitea`) are plugins using `Hook.API`, `Hook.Task`, `Hook.Processor` and `Hook.IntegrationSettings`. Provider-specific HTTP code and UI belong with them. The existing unfurl plugins are not modified (spec: out of scope).
- **Alternatives**: Extending the three existing plugins (rejected: they are OAuth/unfurl oriented, and "Other Git server" has no plugin). Putting everything in core (rejected: breaks the plugin convention).

## R2. Storing the link and its secrets

- **Decision**: A dedicated `git_links` table (one row per collection, unique `collectionId`) rather than `Integration` rows. Secrets (`token`, `webhookSecret`) are columns with the existing `@Encrypted` decorator and are excluded from every presenter.
- **Rationale**: `Integration` has no unique-per-collection guarantee and its `settings` JSONB is presented in places. A dedicated model gives a DB-enforced one-link rule (FR-002), owner/state/last-sync columns, and explicit write-only secrets.
- **Alternatives**: `Integration` + `IntegrationAuthentication` (rejected for the reasons above). Env-level secrets (rejected: per-link).

## R3. Outbound network safety

- **Decision**: All provider calls and image downloads use `server/utils/fetch.ts`, which already validates DNS results and every redirect hop against `ALLOWED_PRIVATE_IP_ADDRESSES` and supports a proxy. Never pass `allowPrivateIPAddress`. Add a pre-check at save/test time that turns the rejection into the explanatory message required by User Story 7. Only `https:` URLs are accepted.
- **Rationale**: Satisfies FR-009 with the operator-level mechanism the spec mandates, with no per-link bypass.
- **Alternatives**: A per-link allow flag (rejected by spec). A separate allowlist variable (rejected: spec says reuse existing).

## R4. Provider abstraction and API choice

- **Decision**: A `GitProvider` interface with adapters `GitHubProvider`, `GitLabProvider`, `GiteaProvider`; "Other Git server" uses the Gitea adapter (Gitea-compatible contents API, per spec assumption). Operations: `getBranchHead`, `isCommitOnBranch`, `compare(before, after)`, `listFiles(commit, folder)`, `readFile(commit, path)`, `readBlob` for images, `writeFile` / `moveFile` / `deleteFile` as a single commit with author and committer, and `getCommitAuthorVerification`.
- **Rationale**: REST contents/commit APIs exist for all three, support commit author and committer overrides, and optimistic concurrency (GitHub/Gitea `sha`, GitLab `last_commit_id`), which gives conflict detection without cloning. No git binary or clone is needed on the server.
- **Alternatives**: `git clone` via child process (rejected: disk use, SSRF filtering harder, credentials on disk). `isomorphic-git` (rejected: new dependency and bypasses `fetch.ts` filtering).

## R5. Webhook receiving and verification

- **Decision**: One unauthenticated route `POST /api/gitSync.webhook/:id` (router `auth: false`-style as in `github.webhooks`). It reads the raw body with a size cap, rate limits by IP and link id, and always answers `202` with an identical body for unknown ids, disabled workspaces and failed verification. Verification is chosen by the link's stored provider, not by headers: GitHub `X-Hub-Signature-256` HMAC, GitLab `X-Gitlab-Token`, Gitea `X-Gitea-Signature` HMAC, using `crypto.timingSafeEqual`. A request missing the provider's header on a provider link fails verification. Generic hooks (Other) require a per-link shared secret in `Authorization: Bearer` or `?secret=` free header, compared in constant time.
- **Rationale**: Selecting the verifier from stored provider state is what prevents the "omit the header" bypass (FR-011). The existing `validateWebhook` middleware takes a single global secret and is not reusable as-is, so a small `GitWebhookVerifier` is added.
- **Alternatives**: Trust headers to pick the verifier (rejected: bypass). Per-provider endpoints (rejected: spec requires one address).

## R6. Ordering, idempotency and debounce

- **Decision**: Inbound pushes are recorded as `git_sync_runs` rows (`status=pending`, unique on `linkId + direction + commitSha`) and a `GitSyncInboundTask` drains the oldest pending run per link while holding a `MutexLock` keyed on the link. Receiving a push enqueues the task; the task re-enqueues itself while pending runs remain. Outbound changes are debounced per document with the same delayed-event pattern as `DebounceProcessor` (a delayed event that aborts if the document changed since), using a 60-second delay, and are executed under the same link lock.
- **Rationale**: Reuses proven primitives (`MutexLock`, delayed global event queue). The unique key gives per-commit idempotency (FR-014); the DB row gives visible history (FR-021) and survives restarts.
- **Alternatives**: BullMQ per-link queue groups (rejected: not used in this repo). In-memory ordering (rejected: multi-process).

## R7. Trusting push payloads

- **Decision**: After signature verification, the task confirms with the provider that `after` is reachable from the linked branch head (`isCommitOnBranch`). If not, the run is marked `ignored` or reconciled against the branch head. Removals are derived from `compare(before, after)` from the provider, not from the payload, whenever the payload is truncated, the `before` commit is unknown, or the generic hook is used. Full reconciliation (`listFiles` at head versus mappings) is the fallback for force-pushes, take over and first import.
- **Rationale**: Meets FR-013 and the edge cases without trusting forged payload content.

## R8. Reading and writing OKF

- **Decision**: Extend `OKFHelper` with a parser (`js-yaml`, already used there) for front matter and add a shared `OKFFile` read/write path used by both the new sync code and, where convenient, the existing export. Import reuses the existing Markdown to ProseMirror conversion used by `OKFAPIImportTask`. Folder layout: folder `index.md` is the parent; folders without it get a placeholder parent document. `*.outline-conflict.md` files are ignored on read.
- **Rationale**: Keeps one definition of the on-disk format. `resource` is only honoured when it parses to a document ID/slug present in the linked collection and team (FR-017).

## R9. Applying changes to live documents

- **Decision**: Create new documents with the existing document creation command. Update existing ones by normalizing with `withTrailingNode` and calling `DocumentHelper.applyToState` inside a transaction holding a row lock on the document, so connected editors receive the change through the collaboration server (FR-018). Moves use the existing `documentMover` command. Archive uses the existing archive path. Authorization is always evaluated against the **owner** (and the collection), while the recorded author is the matched member or the owner. This guarantees attribution never widens permissions (FR-020).
- **Rationale**: Follows the AGENTS.md rules for server-side content replacement.

## R10. Authorship and "via Git"

- **Decision**: A commit author is attributed to a workspace member only if (a) email equals a member email case-insensitively within the team and (b) the email is *verified*: GitHub commits whose author is linked to a GitHub account in the commits API, or any provider where the authenticated webhook's pusher account email (GitHub `pusher.email`, GitLab `user_email`, Gitea `pusher.email`) equals the commit author email. Generic hooks are never verified. Otherwise attribute to the owner and store `{ name }` as a `viaGit` marker on the revision and event data.
- **Rationale**: Push payloads do not carry per-email verification, so this uses only signals a provider vouches for. It is conservative: failing closed gives *via Git*, never impersonation (SC-007).
- **Alternatives**: Trust any matching email (rejected: impersonation). Require signed commits (rejected: too restrictive).

## R11. Owner lifecycle

- **Decision**: Every run first calls `GitLink.assertOwnerActive()`: owner not suspended, not deleted, and `can(owner, "update", collection)`. If it fails, the link moves to `paused` with a reason, nothing is applied, and the inbound run stays `pending`. Existing processors (`UserSuspendedProcessor`, `UserDeletedProcessor`, `UserDemotedProcessor`) additionally flip links to `paused` immediately (SC-007). Take over sets a new owner, clears the stored token, requires a new token, and enqueues a reconcile run to the branch head, which supersedes missed pushes. Tokens are never tied to API keys or OAuth apps.

## R12. Conflict detection and echo suppression

- **Decision**: `git_file_mappings` stores `path`, `blobSha` and `lastSyncedCommit` per document. Outbound writes send the stored `blobSha` (or `last_commit_id`) as the concurrency token; a provider conflict (409/422) or a differing blob means the Git side changed, so Outline writes `<name>.outline-conflict.md` instead and sets `conflictPath` on the mapping. Commits Outline makes are recorded by SHA in `git_sync_runs`; an incoming push whose `after` is a known outbound commit is marked `ignored` (no loop). Committer name is "Outline" with a fixed no-reply address.

## R13. Read-only documents on From Git only links

- **Decision**: In `server/policies/document.ts`, deny `update`, `delete`, `move` and `publish`-style edits for documents in a collection whose link direction is `inbound`, evaluated for everyone except the sync system actor. The client shows a banner linking to Git.

## R14. Status visibility and public shares

- **Decision**: The collection presenter embeds a `gitSync` summary object for readers (`provider`, `branch`, `lastSyncedCommit`, `lastSyncedAt`, `state`, `ownerActive`). Repository URL and "Open in Git" are included for authenticated readers; for `shares.info`, they are included only when `isPublicRepository` is true. Manager-only data (webhook address, owner, request/response detail, run errors) comes from `gitSync.info` and `gitSync.runs`, gated by the `manage` policy; readers get a run list with a short error summary only. Live updates use the existing WebSocket events (`gitSync.runs.updated` to the collection channel).

## R15. Redaction

- **Decision**: One `redactGitSecrets` utility strips tokens, basic-auth URL credentials, `Authorization`/`Private-Token` headers and the known secrets of the link from any request/response text, and truncates bodies (default 8 KB). It is applied before persisting sync run errors, logging and presenting. Log sanitization follows the repository's existing `Logger` sanitizer rules.

## R16. Release flag and workspace toggle

- **Decision**: Workspace toggle is a new `TeamPreference.GitSync` (default `true`). The beta release flag is an optional env var `GIT_SYNC_BETA_TEAM_IDS` (comma list); when unset, the feature is available to all teams, when set only to listed teams. Both are checked by one `GitSyncPolicy.isAvailable(team)` helper.

## R17. Rate limits, pacing and scale

- **Decision**: Fetch files with bounded concurrency (4) and honour `Retry-After` / rate-limit headers with exponential back-off via the task retry mechanism. Per-run limits: file size 1 MB, 5,000 files per run chunk (larger pushes continue as follow-up chunks of the same run). Zip limits are not needed as no archives are downloaded. Image downloads use the existing attachment download code with existing size limits, and `../` paths are rejected via a normalized-path check that must stay under the linked folder and repository.

## R18. Metrics

- **Decision**: Use the repository's existing metrics/Logger facility for `git_sync.linked_collections`, `git_sync.commits_total{direction}`, `git_sync.push_latency_ms` and `git_sync.conflicts_total`. Derivable from `git_sync_runs` as well, so the success criteria can be computed from the database if no metrics sink is configured.
