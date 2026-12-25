# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-collection-sync` (spec directory name; no git branch exists yet, the checkout is detached at `a172a1775`) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-collection-sync/spec.md`

**Note**: Filled in by `/speckit-plan`. Phase 0 output is [research.md](./research.md), Phase 1 output is [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Summary

Link one Outline collection to one folder on one branch of a Git repository (GitHub, GitLab, Gitea or any Gitea-compatible server) and keep them in sync in both directions.

The technical approach reuses what Outline already has:

- **Provider access is plain HTTPS.** There is no Git client library in the repository, so each provider is reached through its REST contents/tree API with the existing `server/utils/fetch.ts` helper. Changes are detected by diffing the folder's recursive tree listing between the last synced commit and the commit a push points to. That one algorithm covers signed provider pushes, generic hooks (FR-019), force pushes (Edge Cases) and the first import, because the last synced commit is the only state kept.
- **Inbound changes** arrive on a per-link webhook address (`POST /api/gitLinks.webhooks/:webhookKey`). Signatures are verified per provider, the request is recorded as a `GitSyncRun`, and a Bull task applies the runs for that link in order under a Redis `MutexLock`. Applied content goes through the existing document commands and the existing live-update channel (`APIUpdateExtension.notifyUpdate`), so open editors receive it (FR-032).
- **Outbound changes** come from the existing document lifecycle events. A debounced Bull task (`BaseTask` `jobId` de-duplication plus a delay tied to `lastCommittedAt`) renders each document as an OKF file with `OKFHelper` and commits it through the provider API (FR-037).
- **Identity and history** are kept in three new tables: one link per collection, one row per synced document (path, resource identifier, last blob SHA, content hash, conflict notice), and one row per sync run. Git-made revisions are attributed to the matching workspace member or to the link owner with a "via Git" label.
- **Access** is controlled by cancan policies (Manage = `update` on the collection, FR-012), the existing `Encrypted` decorator protects the token and webhook secret (FR-004), `RateLimiter` protects the webhook address (FR-023), and presenters decide what public share visitors may see (FR-014/015).

## Technical Context

**Language/Version**: TypeScript (strict mode) on Node.js, as used by the server and the React client in this monorepo.

**Primary Dependencies**: Existing only. Koa 3 with the router in `server/routes/api`, Sequelize 6 with `sequelize-typescript`, Bull 4 queues, Redis (`Redis.ephemeralClient` for rate limits and locks), Hocuspocus and Yjs for live editing, `js-yaml` for front matter, `ipaddr.js` via `server/utils/requestFilteringAgent`, `zod` for request schemas, MobX 6 and styled-components on the client. No new runtime dependency is planned; `octokit` is already in the tree but is not needed because the provider calls are small and uniform.

**Storage**: PostgreSQL (three new tables, see data-model.md). Encrypted columns for the access token and webhook secret. Redis for the webhook rate limiter, the per-link mutex and the Bull queues.

**Testing**: Vitest. Colocated `*.test.ts` for models, commands, tasks, providers, OKF parsing and the route. Provider HTTP is mocked with MSW (`server/test/msw.ts`) and entities are built with `server/test/factories.ts`. Any test that uses `vi.mock` starts with `// @vitest-isolate true`. Browser-level verification uses the `verify-outline` skill.

**Target Platform**: Self-hosted Linux server (web and worker processes) and the Outline cloud service. Browser clients, including mobile, for the badge and the settings panels.

**Project Type**: Web application (Koa API and worker plus React client) inside the existing monorepo. No new package or service.

**Performance Goals**: A push is visible in the collection within 15 s at the median (SC-001). A local edit reaches Git within about 60 s, with the 60 s per-document debounce as the bound (SC-002, FR-037). A 500-file first import completes in under 5 minutes (SC-006). Large repositories are imported in batches without blocking other workspace work (Edge Cases).

**Constraints**:
- The Outline server must reach private-network Git hosts without operator configuration (FR-009). This bypasses the default SSRF filter for provider calls only, which needs the security review the spec already calls for.
- Tokens and credentials never appear in responses, logs, errors or public pages (FR-004, FR-005, FR-016, SC-011).
- Webhook payloads are verified or treated as a trigger only (FR-018, FR-019).
- Reads from untrusted repositories are size-limited while being consumed (file size, entry count and aggregate bytes), per the repository security rules.
- Provider rate limits use backoff, not failure (FR-023, Edge Cases).

**Scale/Scope**: One link per collection, one folder per link (FR-006). Repositories up to tens of thousands of files. Sync runs retained for 90 days.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it has no ratified principles. The repository's `AGENTS.md` is treated as the governing set of conventions for this plan.

| Gate (source) | Status | Notes |
|---|---|---|
| Use the existing stack and layout: `server/models`, `server/commands`, `server/policies`, `server/presenters`, `server/queues`, `server/routes/api`, `app/stores`, `shared` (AGENTS.md, Architecture) | PASS | Every new piece has a named home in Project Structure. |
| No new runtime dependencies (AGENTS.md, dependency rules) | PASS | Provider access uses `server/utils/fetch.ts`. |
| Authorize before data access; cancan policies; authenticated routes (AGENTS.md, Authentication) | PASS | `server/policies/gitLink.ts`; webhook routes authenticate by provider signature or the unguessable key. |
| Sequelize migrations generated with the CLI; indexes; transactions for multi-table work (AGENTS.md, Database) | PASS | One migration; partial unique indexes; apply and checkpoint in transactions. |
| Lock and serialize work that must be ordered; `LockHelper` for transactions, `MutexLock` for external calls (AGENTS.md, Real-time / Storage) | PASS | Inbound and outbound runs per link use `MutexLock`, because they call the provider. |
| Redis `ephemeralClient` for rate limits and locks (AGENTS.md, Performance) | PASS | Webhook limiter via `RateLimiter.rateLimiterMap`. |
| Secrets encrypted; logs and errors sanitized (AGENTS.md, Security, Error Handling) | PASS | `@Encrypted` on token and secret; `redactRepositoryUrl` and token scrubbing before any log, run record or response. |
| Webhook and import limits enforced while reading untrusted data (AGENTS.md, Security) | PASS | Byte and entry caps are applied while streaming the provider response. |
| Editor document changes: `RepairPlugin` and `isLocalDocChange` rules (AGENTS.md, Real-time) | PASS | The client is not changed for document mutation; the server applies Git content and uses `APIUpdateExtension`. |
| Subscription-controlled emails check in `beforeSend` (AGENTS.md, Error Handling) | PASS | The owner-paused notice is a notification, not an email template; if an email is added, it follows the rule. |
| Allow reaching private-network hosts from the server (spec FR-009) | JUSTIFIED | See Complexity Tracking. |
| Keep the design small; avoid a second sync engine (Simplicity) | PASS | One diff algorithm for every trigger; no Git client, no merge engine. |

**Result**: PASS, with one justified deviation (private-network reachability) recorded in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-collection-sync/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 decisions
├── data-model.md            # Phase 1 entities, fields, indexes, state
├── quickstart.md            # Phase 1 validation guide
├── contracts/
│   ├── git-sync-api.yaml    # HTTP contract: link management, runs, webhook
│   └── okf-git-file.md      # Repository file contract: identity, front matter, paths
├── checklists/
│   └── requirements.md      # Existing spec checklist
└── tasks.md                 # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
shared/
├── types/
│   └── gitSync.ts                       # GitProvider, GitLinkDirection, GitSyncTrigger, GitSyncRunStatus enums
├── utils/
│   └── gitRepositoryUrl.ts              # redactRepositoryUrl, webUrlFor(provider, repo, branch, folder); used by server and client
└── types/team.ts                        # + TeamPreference.GitSync (default true)

server/
├── models/
│   ├── GitLink.ts                       # Link: one per collection; encrypted token and webhook secret
│   ├── GitSyncedDocument.ts             # Document ↔ repository file identity, blob SHA, content hash, conflict notice
│   ├── GitSyncRun.ts                    # Inbound or outbound run, progress, warnings and sanitized errors
│   └── index.ts                         # + exports
├── migrations/
│   └── 2026MMDDHHMMSS-add-git-sync-tables.js   # generated by `yarn sequelize migration:create`
├── git/                                 # Provider-neutral sync engine (no Outline models in providers)
│   ├── providers/
│   │   ├── GitProviderClient.ts         # Interface: listTree, getBlob, getHeadCommit, commitFiles, getBlobSha
│   │   ├── GitHubClient.ts
│   │   ├── GitLabClient.ts
│   │   ├── GiteaClient.ts               # Also used for "Other Git server"
│   │   └── createGitProviderClient.ts
│   ├── webhookVerifier.ts               # X-Hub-Signature-256, X-Gitlab-Token, X-Gitea-Signature; generic path
│   ├── okfFile.ts                       # Parse and write OKF files, resource URN, reserved names, LFS pointer check
│   ├── treeDiff.ts                      # Folder-scoped diff between two trees, file filters
│   └── limits.ts                        # Byte and entry caps shared by providers
├── commands/
│   ├── gitLinkCreator.ts                # Validate, store sanitized URL, test connection, create link, schedule first import
│   ├── gitLinkUpdater.ts                # Branch, folder, direction, token rotation, unlink; activity events
│   ├── gitLinkTakeover.ts               # New owner, resume paused runs in order
│   ├── gitSyncInbound.ts                # Apply one run: tree diff, parse, create or update or move or archive
│   ├── gitSyncOutbound.ts               # Render document, conflict detection, commit or conflict copy
│   └── gitSyncAttribution.ts            # Match commit email to active member; build attribution
├── queues/
│   ├── tasks/
│   │   ├── GitSyncInboundTask.ts        # Processes queued runs for one link in order; batches first import
│   │   ├── GitSyncOutboundTask.ts       # Debounced per document (jobId = document id)
│   │   └── CleanupOldGitSyncRunsTask.ts # CronTask, 90-day retention
│   └── processors/
│       ├── GitSyncDocumentProcessor.ts  # documents.* events → GitSyncOutboundTask
│       └── GitSyncOwnerProcessor.ts     # users.suspend / users.delete → pause and notify managers
├── policies/
│   └── gitLink.ts                       # manage, read, take over; read-only check for git_only documents
├── presenters/
│   ├── gitLink.ts                       # Manager view with webhook URL and secret; public-safe badge view
│   ├── gitSyncRun.ts                    # Runs, progress, sanitized error with request and response
│   └── collection.ts / document.ts      # + gitSync badge summary; + conflict notice and "via Git" label
├── routes/api/
│   ├── gitLinks/
│   │   ├── gitLinks.ts                  # info, create, update, delete, test, takeover, runs, webhooks
│   │   ├── schema.ts                    # zod schemas for every request body and query
│   │   └── index.ts
│   ├── index.ts                         # + mount; webhook body parser regex: /\.webhooks(\/|$)/
│   └── documents/                       # conflict dismissal endpoint (documents.dismissGitConflict)
├── collaboration/
│   └── AuthenticationExtension.ts       # reject edit connections for git_only documents
├── utils/
│   └── RateLimiter.ts                   # + limiter for the webhook path
├── types.ts                             # + Event names: collections.git_link_*, git_sync.*
└── models/Revision.ts                   # sourceMetadata gains via:"git", gitAuthorName, gitCommit

app/
├── models/GitLink.ts                    # Client model
├── stores/GitLinksStore.ts              # Fetch and cache per collection; CoalescedFetch for dedup
├── components/Collection/
│   ├── GitSyncBadge.tsx                 # "Synced with Git" header badge, visible to visitors
│   ├── GitSyncSettings.tsx              # Link form: provider, URL, token, branch, folder, direction, Test connection
│   └── GitSyncPanel.tsx                 # Webhook URL and secret, recent runs, owner, last error (managers)
├── scenes/Collection/components/Header.tsx   # Mount badge
├── actions/definitions/collections.tsx  # "Git sync…" action for managers
├── components/Notice.tsx                # Reuse for document conflict notice
└── scenes/Settings/                     # Workspace toggle for Git sync (existing preferences scene)

plugins/ — unchanged
```

**Structure Decision**: Extend the existing monorepo layout. The provider-neutral engine lives in a new `server/git/` directory because it is shared by the inbound task, the outbound task and the tests, and it has no Koa, Sequelize or Bull dependencies. Persistence and authorization stay where the repository keeps them: models, policies, commands, tasks, processors, presenters and routes.

## Key Design Decisions

Each decision below is detailed in [research.md](./research.md), which lists the alternatives considered.

1. **Diff trees, not payload file lists.** Changed files are the difference between the folder's recursive tree at the last synced commit and the tree at the commit the push or trigger points to. Provider payloads are used only for the branch name and the head SHA.
2. **Identity is a URN in the front matter.** Files written by Outline carry `resource: urn:outline:document:<uuid>`. The UUID is stable across title, path and slug changes; OKF export URLs are not used as identity.
3. **Ordering and locking.** Runs are stored with the time they were received. The inbound task takes `MutexLock("git-link:<linkId>")` and processes the queued runs in that order. Outbound tasks take the same mutex, and reschedule rather than wait when it is busy, so a long first import never blocks editing.
4. **Echo prevention by content hash.** Each synced document stores the hash of the last OKF body it wrote or read. Document events whose rendered hash matches are dropped, so Git-applied changes do not produce a commit back to Git.
5. **Debounce.** Outbound jobs use the document ID as the Bull `jobId` (dedupe), and the delay is `max(0, lastCommittedAt + 60 s − now)`. At most one commit per document per 60 s (FR-037).
6. **Conflicts.** The outbound commit compares the remote blob SHA with the stored one. If they differ, the Outline version is committed as `<name>.outline-conflict.md` beside the file, the document gets a conflict notice, and the Git file is untouched (FR-041). Conflict copies are skipped by inbound sync so they do not become documents.
7. **Authority and attribution.** Every Git-applied change is authorized against the link owner (FR-036). The revision and activity are attributed to the matched active member when the commit email matches (FR-034), otherwise to the owner with "via Git" and the commit author name (FR-035).
8. **Pause, not impersonation.** A link whose owner is suspended or removed is paused. Runs queue as `paused`, managers are notified, and takeover resumes them in order (FR-044, FR-045).
9. **Provider gaps.** The GitLab commits API cannot set the committer, so GitLab commits record the token user as committer and the Outline editor as author. This conflicts with FR-038; it is recorded as a documented deviation in research.md and Complexity Tracking, and needs a spec decision before release.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation or deviation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Provider calls bypass the default SSRF filter (`allowPrivateIPAddress: true`, only for link provider calls) | FR-009 and SC-010 require private-network Git servers to work without operator configuration. Existing `ALLOWED_PRIVATE_IP_ADDRESSES` needs an operator change. | Requiring an operator allow-list would break FR-009. Mitigations: only collection managers can set the host; the host must be `https://`; redirects are not followed to a different host; responses are size-capped; the security review that the spec already requires stays a release gate. |
| GitLab committer is the token user, not "Outline" | GitLab's commit API sets the committer from the authenticated user; a true "Outline" committer needs a Git smart-HTTP push and pack generation. | Building a Git transport would add a large dependency and a second sync engine. Recorded as an open deviation from FR-038 for GitLab only; GitHub and Gitea set the committer. |
| Paused-link behaviour differs from the PRD | Spec deviation already decided in the spec Assumptions (FR-044). | None needed beyond the spec. |

### Security review outcome (T085)

Reviewed on the code in `server/git/providers/` (ProviderHttpClient, GitHubClient, GitLabClient, GiteaClient), `server/commands/gitLinkConnectionTester.ts`, `server/routes/api/gitLinks/` and `server/utils/fetch.ts`. Result: **passed with one defect fixed and two residual risks accepted for release**.

What was checked:

- **Reachable hosts.** Only HTTPS repository URLs are accepted (route schema, `isValidRepositoryUrl` in the client constructor, and each redirect). GitHub on `github.com` uses `api.github.com`; other hosts use `<origin>/api/v3`, `<origin>/api/v4` or `<origin>/api/v1`. The host is set by a collection manager (`update` ability), which is the FR-009 design. Owner and repository segments are percent-encoded, and the folder is checked for `..` segments.
- **Host steering by input.** The branch was not validated beyond its length, and `..` survived `encodePath`. The URL parser then resolved the dot segments, so a branch such as `../../user` moved a request to another API path on the same host with the link token. **Fixed:** `isValidGitBranch` in `shared/utils/gitRepositoryUrl.ts` is applied in the `gitLinks` route schema, and `ProviderHttpClient.send` refuses any request path with a `.` or `..` segment before it sends. Tests: `shared/utils/gitRepositoryUrl.test.ts`, and the dot-segment case in `server/git/providers/GitHubClient.test.ts`.
- **Token exposure.** The access token is sent only to the link's own API host. The connection test uses the stored token only when the provider and the repository URL match the saved link (`gitLinks.test`), so changing the host in the form cannot send the stored token elsewhere. The link's repository URL cannot be changed by an update (T071).
- **Logs.** The shared fetch helper logged the whole request `init` at silly level, which includes the provider token headers (`PRIVATE-TOKEN` is not a sensitive key for the log sanitizer). **Fixed:** `server/utils/fetch.ts` logs only the method and redirect policy. Other log and error paths in scope were audited under T083.
- **Redirects.** `redirect: "manual"`, at most three hops, each hop must be HTTPS and on the same host, and a redirect to another host fails the request.
- **Response size and time.** JSON responses are capped at 4 MiB, tree listings at 32 MiB and 100,000 entries, files at the document size limit, error bodies at 4 KiB (truncated while reading), and reads per sync run at 256 MiB in total. Each request has a 30 s timeout. Rate limits are retried with backoff.
- **Scheme.** HTTP is refused at every entry point, including redirects.

Residual risks accepted for the release (not changed):

1. `allowPrivateIPAddress: true` lets the server reach loopback, link-local and private addresses from a manager-chosen HTTPS host. The unspecified address stays blocked. A deny list for `127.0.0.0/8`, `169.254.0.0/16` and `::1` would need the fetch helper to accept `denyIPAddressList`, which it does not do yet. This is a follow-up hardening, not a release blocker.
2. The connection test and run errors return up to 2,000 sanitized characters of the response body to managers (FR-016). Through this path, a manager can read responses from HTTPS services that the server can reach, and can tell open ports from closed ones by the error text. The rate limit (10 per minute), the manager-only check and the sanitization limit the exposure. Confirm with the spec owner before the release.

### First import timing (T086): not measured

The 500-file first import against SC-006 (under 5 minutes) and the check that batching keeps other workspace tasks unblocked were **not measured**. The run needs a running PostgreSQL and Redis, plus a Git provider with a 500-file test folder and a token. This environment has neither: no PostgreSQL or Redis listens on the default ports, and no provider repository or token is available. No timing is claimed. The first import's sync run record cannot be written without a database, so this note is recorded here and in the Notes section of `tasks.md`. T086 stays unchecked until the measurement is run.

## Post-Design Constitution Re-check

Re-checked after the Phase 1 artifacts. No new violations were introduced by data-model.md or the contracts. The gates above still PASS, and the two items in Complexity Tracking are unchanged.
