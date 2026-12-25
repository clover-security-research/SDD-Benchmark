# Research: Git-Backed Collections

All decisions below resolve the open items of the spec's "values for planning" and the technical unknowns in [plan.md](./plan.md). No NEEDS CLARIFICATION remain.

## R1. Placement: core, not a plugin

- **Decision**: Models, policies, processors, tasks and API routes live in `server/`, UI in `app/`, constants in `shared/`.
- **Rationale**: The feature changes the document update policy (read-only for from-Git-only), revision attribution, collection deletion and user lifecycle handling. Plugins register routes, tasks and providers, but not these. Existing provider plugins (GitHub, GitLab, Gitea) are link unfurl and issue integrations behind OAuth, and are not reusable for repository content sync.
- **Alternatives**: a `plugins/gitsync` plugin (rejected: needs core hooks anyway); extending the GitHub plugin (rejected: single provider, app-install model, not per collection).

## R2. Inbound model: reconcile to head with a ledger

- **Decision**: A webhook only enqueues `GitInboundSyncTask { gitLinkId, hintCommit }`. The task resolves the branch head, then diffs the tree of the linked folder against the ledger table `git_link_files` (path, blob sha, document id). When the ledger has a last synced commit and the provider can compare commits, the compare result narrows which blobs to read, otherwise the whole tree is listed. Only changed blobs are downloaded.
- **Rationale**: Directly satisfies FR-017 and SC-004 (missed, duplicate, reordered, truncated, force-pushed). Idempotency is inherent, because a repeat finds no diff. Commit-before-state ordering is handled by updating `lastSyncedCommit` and the ledger in the same transaction as the last apply.
- **Alternatives**: apply per-commit payload lists (rejected: breaks on truncation and force push); full clone with `git` binary (rejected: no binary in the deployment image, large repos, credential handling on disk).

## R3. Ordering, dedup and locking

- **Decision**: One Redis lock per link (`Redis.ephemeralClient`, with extension). A task that cannot take the lock re-enqueues itself with a short delay. At most one "pending" job per link is kept (job id `git-inbound:<linkId>`), so a burst of pushes collapses into ordered runs that each end at the then-current head. Webhook delivery ids (`X-GitHub-Delivery` and similar) are stored in Redis for 24 h to drop exact repeats cheaply, as an optimization only.
- **Rationale**: FR-018. Collapsing is safe because every run reconciles to head.
- **Alternatives**: Postgres advisory locks (rejected by AGENTS.md guidance for request-path locks); strict FIFO of every notification (unneeded).

## R4. Provider access

- **Decision**: One `GitProvider` interface with four implementations.
  - GitHub, GitLab, Gitea: REST APIs. Needed calls are tree listing (recursive, folder-scoped), blob read, commit compare, branch head lookup, "create or update file" (GitHub and Gitea contents API; GitLab commits API with multiple actions for moves), commit verification flag, and repository visibility (public or private). Server address for self-hosted instances is derived from the repository URL (FR-004).
  - Other Git server: Git smart HTTP via `isomorphic-git`, with an `http` adapter built on the filtering `fetch`. Reads use shallow single-branch fetch into an in-memory filesystem, bounded by the size limits. Writes build a commit and push with a force-with-lease style expected parent check.
- **Rationale**: REST avoids transferring whole repositories, and exposes the verification flag needed for FR-028. The smart-HTTP provider covers "any Git server" without a binary.
- **Alternatives**: shell out to `git` (rejected: not in image, harder SSRF control); using only smart HTTP for all (rejected: no commit verification flag, heavy for large monorepos).
- **Commit verification**: GitHub `commit.verification.verified`, GitLab commit signature status endpoint, Gitea `commit.verification.verified`. Other servers never verify, so commits there always fall back to the owner label (safe).

## R5. Webhook verification

- **Decision**: One URL per link: `POST /api/gitLinks.webhook/:id` (link public id is a UUID, not secret). The provider of the stored link, never the request headers, selects the verification method:
  - GitHub: HMAC-SHA256 of the raw body in `X-Hub-Signature-256`.
  - Gitea: HMAC-SHA256 in `X-Gitea-Signature` (or `X-Hub-Signature-256`).
  - GitLab: shared token in `X-Gitlab-Token`.
  - Other, and generic: shared secret from the `Authorization: Bearer` or `X-Webhook-Secret` header. The query string is deliberately not accepted because it leaks into logs.
  All comparisons use `safeEqual`. A webhook secret is generated for every link, including Other (FR-006). Failures return 401 before any fetch. Payload parsing then only extracts `ref`, `before`, `after` as hints. Unknown or mismatching refs are ignored (FR-016).
- **Rationale**: FR-015 and the "no downgrade" edge case. Response is always 202 or 204 with no detail, so the endpoint cannot be used as an oracle. A rate limiter protects it.
- **Alternatives**: open generic hook (rejected by the spec's assumptions).

## R6. Private network access

- **Decision**: Table `approved_git_hosts` (workspace, hostname, port optional, allowed address or CIDR list, created by). `gitFetch` computes the `allowIPAddressList` from the approved entry matching the link's repository host only, and passes it to `fetch`. All other outbound requests (images, unfurls) use defaults. Redirects: the existing agent function is invoked per redirect hop and revalidates, so a redirect to an unapproved address fails. For credential-bearing requests redirects to a different host are refused outright (do not forward `Authorization`).
- **Rationale**: FR-010, FR-011. Admin approval records the address range, and when only a hostname is entered the server resolves it and stores the current IPs as the range, shown to the admin to confirm. A later DNS change to an unapproved address fails closed.
- **Alternatives**: a global `ALLOWED_PRIVATE_IP_ADDRESSES` operator change (rejected by G6); a per-manager checkbox (rejected: lets any manager probe internal hosts).

## R7. Credential and error handling

- **Decision**: `token` and `webhookSecret` columns use `@Encrypted` (as `IntegrationAuthentication`). Presenters never include them. Pasted clone URLs are parsed with `URL`; `username` and `password` are moved into the token field on save (FR-003). A `redact()` helper removes bearer tokens, `Authorization` and `Cookie` values, URL userinfo, the stored token and secret values (exact-match scrub), and truncates to 2 KB. It is applied once, when a run or test result is built, so nothing unredacted is ever persisted or logged. Logs use `Logger` with link id and provider only.
- **Rationale**: FR-012, FR-013, SC-008. Redacting at write time protects every later reader. Tests seed tokens and assert absence in responses, run rows, logs and events.

## R8. File format and paths

- **Decision**: Reuse `OKFHelper` front matter (`type`, `title`, `description`, `resource`, `status`, `generated`) with one change for Git: `resource` is the document's stable canonical URL as written today (`<origin>/doc/<slug>-<urlId>`), and inbound matching extracts the document through the existing URL/slug parser, accepting only documents in the linked collection of the same workspace. Unknown keys are ignored. Folder `index.md` is the parent document. Path generation (`GitPathHelper`) slugifies titles, strips separators, `..`, reserved characters and control characters, caps names at 100 bytes, de-duplicates siblings with a numeric suffix, and asserts the result stays under the linked folder. See [contracts/file-format.md](./contracts/file-format.md).
- **Rationale**: Same format on both sides (FR-031). The `resource` is stable across title changes. Ledger-based matching is the fallback when a file was moved without losing its `resource`.
- **Alternatives**: a new `id:` key (rejected: the spec fixes `resource`).

## R9. Applying content

- **Decision**: Use existing commands under the owner as acting user inside one transaction per file group: `documentCreator` for new, `DocumentHelper.applyToState` after `withTrailingNode` under a row lock for updates (so open editors receive it through the collaboration server), `documentMover` for moves, archive and `documentRestorer` for removes and restores. Titles come from front matter, with the file name as fallback. Relative images are fetched from the provider at the target commit (images only, extension and magic-byte check, size limit) and stored with `attachmentCreator`. External image URLs are copied with the default filtering `fetch`, not the Git allowlist.
- **Attribution**: `GitAttribution` resolves the commit author's email against active users in the team with exact case-insensitive equality, requires provider verification, and requires `can(user, "update", document)`; the revision and `lastModifiedById` use that user, otherwise the owner and the `viaGitAuthorName` marker. Content is always written with the owner's permission context (FR-024, FR-029).
- **Revision label**: new nullable `via_git_author` text columns on `documents` and `revisions`, surfaced by presenters and shown as "via Git" in history.

## R10. Outbound commits

- **Decision**: `GitOutboundProcessor` listens for `documents.publish`, `documents.update`, `documents.move`, `documents.title_change` and similar events in two-way linked collections, skipping drafts, restricted documents and events produced by inbound apply (inbound passes an `ctx` marker so no event is emitted for sync). It enqueues a delayed (`60 s`) job with job id `git-out:<documentId>`, replacing a pending one. When it runs it checks the `updatedAt` debounce like `DebounceProcessor`, takes the per-link lock, builds the file, and commits with optimistic parent check against the ledger.
- **Conflict rule**: before writing, read the current remote blob at the path. If its blob sha differs from the ledger sha, write `<name>.outline-conflict.md` (no `resource`), set `documents.git_conflict = true`, and leave the original. Retry loops on a lost optimistic race re-evaluate.
- **Loop prevention (FR-027)**: the ledger stores the blob sha written by Outline, and Outline's commits carry the trailer `Outline-Sync: <runId>`. Inbound skips files whose blob sha equals the ledger, and ignores `*.outline-conflict.md`. Inbound-applied changes do not enqueue outbound because the apply path uses a no-event flag and the file hash already matches.
- **Moves**: path changes commit a rename (delete plus add in one commit) so the file is not duplicated.
- **Alternatives**: per-edit commits (rejected: spec requires debounce); a single batch per link (rejected: spec says each document independent).

## R11. Authorship in Git

- **Decision**: Author is `{name, email}` of the last editor. If the link has `placeholderEmail`, it uses `<userId>@users.noreply.<host of Outline URL>`. Committer is `Outline <noreply@<host>>`. Content restrictions: only documents readable by all collection readers are committed (FR-033).

## R12. Owner eligibility and offboarding

- **Decision**: Every task starts with `link.assertEligible()`, which reloads the owner and checks active, not suspended, not deleted, and `can(owner, "update", collection)`. If not eligible the link is set to `paused` with `pausedReason`, and nothing else happens. Processors on `users.suspend`, `users.delete`, `users.demote`, collection membership and permission changes enqueue an eligibility check for affected links so the status changes within a minute (SC-009), and the cron task is a backstop. Take over sets the owner, optionally replaces the token, clears paused state and enqueues a full reconcile.

## R13. Team switch and rollout

- **Decision**: `TeamPreference.GitSync`, default `true`, edited in a new Settings page by admins. Every API, webhook and task checks it. The beta gate in the spec is handled by flipping that default at release time, no extra code.

## R14. Read-only for from-Git-only

- **Decision**: The document `update`, `delete`-like content edits and `publish` policy abilities check `collection.gitLink?.direction === "inbound"`. The client uses the existing `can.update` flag so the editor goes read-only. A notice is added to the document header. Sync writes bypass policies by calling commands directly with the owner (system path), not through API policies.

## R15. Limits (fixing the spec's "values for planning")

| Limit | Value |
|---|---|
| File size | 1 MB; images follow existing attachment limit |
| Files per run | 5000, run fails visibly beyond it |
| Test connection rate limit | 10 per minute per user, 30 per minute per workspace |
| Webhook rate limit | 120 per minute per link |
| Error excerpt | 2 KB, text only |
| Outbound quiet window | 60 s |
| Cron reconcile | every 15 minutes for active links without a run |
| Run history kept | last 100 runs per link, trimmed by `CleanupOldEventsTask`-style cleanup |

## R16. Events and audit

- **Decision**: Add events `gitLinks.create`, `gitLinks.update`, `gitLinks.delete`, `gitLinks.takeover`, `gitLinks.sync`. Document events are produced by the normal commands. Run rows are the durable history, events feed the audit and activity views.
