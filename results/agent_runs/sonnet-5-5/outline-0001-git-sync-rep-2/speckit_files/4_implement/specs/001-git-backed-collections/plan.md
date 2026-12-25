# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` (working copy is on a detached HEAD; no branch was created) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-backed-collections/spec.md`

## Summary

Link one Outline collection to one folder of a Git repository and keep both sides in sync using the Open Knowledge Format (Markdown with YAML front matter). The approach, detailed in [research.md](./research.md):

- **Inbound (Git to Outline)**: a per-link webhook endpoint verifies the request, then only enqueues a reconcile job. Every job reconciles the linked folder at the branch head against a stored per-file ledger. Notifications are hints, never the source of truth, which gives idempotency and recovery from missed, reordered or force-pushed events for free. Jobs are serialized per link with a Redis lock. Changes are applied through the existing document commands, with the link owner as the acting user, and then pushed to open editors by the existing collaboration path.
- **Outbound (Outline to Git)**: a processor reacts to publish, update and move events on documents of two-way linked collections, and enqueues a delayed per-document task (60 s quiet window). The task commits through the provider API with the editor as author and "Outline" as committer. It compares the remote blob against the ledger and writes `<name>.outline-conflict.md` instead of overwriting.
- **Provider access**: GitHub, GitLab and Gitea through their REST APIs. "Other Git server" uses the Git smart-HTTP protocol through `isomorphic-git` over the existing filtering `fetch`. All outbound requests go through `server/utils/fetch.ts`.
- **Private networks**: a workspace-level approved-host table supplies a per-request `allowIPAddressList`, applied only to Git requests. Image fetching keeps the default filtering.
- **Safety**: tokens and webhook secrets use the `@Encrypted` decorator. Error detail is redacted at write time. Owner eligibility is checked on every run, and a user-suspended or demoted processor pauses links immediately.
- **UI**: a "Synced with Git" badge in the collection header (also on public shares), a sync panel, a collection Git settings dialog, and a workspace admin section for the on/off toggle and approved hosts.

## Technical Context

**Language/Version**: TypeScript (strict) on Node.js, as used by the repository

**Primary Dependencies**: Koa, Sequelize, `sequelize-typescript`, Bull queues (the repository's own task and processor framework), MobX and React, styled-components, `js-yaml` (already used by `OKFHelper`), Prosemirror and Y.js (through `DocumentHelper`). One new dependency: `isomorphic-git`, used only for the "Other Git server" provider. Its availability and license are to be confirmed at install time. If it is unsuitable, the fallback is to ship that provider as inbound-only first and record the gap (see Risks).

**Storage**: PostgreSQL via new Sequelize migrations (tables `git_links`, `git_link_files`, `git_sync_runs`, `approved_git_hosts`, plus new nullable columns on `documents` and `revisions`). Redis for the per-link lock, webhook replay keys and rate limits (`Redis.ephemeralClient`).

**Testing**: Vitest. Collocated `*.test.ts` files. Server tests that use `vi.mock` start with `// @vitest-isolate true`. Provider HTTP is faked at the `fetch` boundary. A fake in-memory Git provider test helper is shared by the provider, inbound and outbound tests.

**Target Platform**: Linux server (self-hosted or cloud), web client (responsive).

**Project Type**: web application. It is a monorepo with `app/`, `server/`, `shared/` and `plugins/`.

**Performance Goals**: median push-to-visible under 15 s and p95 under 1 min (SC-002); Outline edit to Git within 2 min at p95 (SC-003); first import of 500 documents under 10 min (SC-001).

**Constraints**:

- A run processes at most `GIT_SYNC_MAX_FILES` (default 5000) files, and files over 1 MB are skipped. Both limits are constants in `shared/` and are marked as to be tuned.
- Per-run wall-clock limit comes from the task timeout, and a run that exceeds a limit fails visibly with no silent partial apply (a run commits the ledger and `lastSyncedCommit` only after all applies succeed).
- Response excerpts are limited to 2 KB.
- Image downloads honor the existing attachment size limits.

**Scale/Scope**: one link per collection, one folder per link. Tens of links per workspace, up to a few thousand files per link.

**Unknowns resolved**: all earlier NEEDS CLARIFICATION items are decided in [research.md](./research.md). The spec's "values for planning" are fixed there (file limit, size limit, excerpt size, rate limits).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principles only), so it defines no enforceable gates. In its place the plan was checked against the repository's `AGENTS.md` rules, which act as the effective constitution:

| Rule (AGENTS.md) | Status | How the design complies |
|---|---|---|
| Use Sequelize models, migrations via CLI, indexes, transactions | Pass | Four new tables with FK indexes. Apply steps run in transactions and use `afterCommit` for queueing. |
| Row locks only for non-key updates use `NO_KEY_UPDATE` | Pass | Link row lock when updating run state uses `NO_KEY_UPDATE` with `lock.of`. |
| Replace JSON/array attributes, do not mutate in place | Pass | Ledger and run `stats` are replaced whole. |
| Schedule optional background work from `afterCommit`, non-fatal | Pass | Outbound enqueue and webhook-triggered jobs. |
| Use `Redis.ephemeralClient` for locks and rate limits | Pass | Per-link lock and webhook replay keys. |
| Thin API routes, presenters, validation schemas, policies | Pass | Routes under `server/routes/api/gitLinks`, `schema.ts`, `presenters/gitLink.ts`, `policies/gitLink.ts`. |
| After loading by slug, use the loaded model's `id` | Pass | `collectionId` is resolved to the canonical id before any write. |
| Never expose secrets, sanitize logs and error reports | Pass | `@Encrypted` fields, presenters omit them, redaction helper applied before persisting run detail and before logging (tested). |
| Use `fetch` wrapper and enforce limits while consuming data | Pass | Streaming size-limited body reader for provider and image responses. |
| Document edits cross-field validation (MCP) | Pass, no change | The feature calls existing commands. MCP tools get the from-Git-only read-only check through the shared document policy. |
| Editor plugins in `appendTransaction` | N/A | No editor plugin changes. |
| `RepairPlugin` / `isLocalDocChange` | N/A | |
| When replacing content use `withTrailingNode` and `DocumentHelper.applyToState`, under row lock | Pass | Inbound content replacement uses exactly this path. |
| Imports: only absolute URLs with hostname or base64 are downloadable | Pass | Image rewriting follows the same rule. |
| ZIP-style limits for untrusted data | Pass | Per-run file count, per-file size, aggregate bytes limits while reading. |
| Webhook verification with constant-time compare | Pass | `safeEqual` from `server/utils/crypto.ts`. |
| Do not add translation strings manually, US English UI | Pass | |
| No new markdown files other than Spec Kit docs | Pass | |

**Gate result**: pass, no unjustified violations. **Post-design re-check** (after Phase 1): still pass. The data model and contracts introduced no violations, and Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-backed-collections/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md             # RPC endpoints (gitLinks.*, gitHosts.*, team preference)
│   ├── webhook.md         # Inbound webhook verification and payload handling
│   └── file-format.md     # Git-side file format, paths, conflict copies, commit metadata
└── tasks.md               # created later by /speckit-tasks
```

### Source Code (repository root)

```text
server/
├── migrations/                      # create git_links, git_link_files, git_sync_runs,
│                                    # approved_git_hosts, documents/revisions via-git columns
├── models/
│   ├── GitLink.ts                   # @Encrypted token and webhookSecret
│   ├── GitLinkFile.ts               # ledger: path <-> document <-> blob/content hash
│   ├── GitSyncRun.ts
│   ├── ApprovedGitHost.ts
│   └── helpers/GitPathHelper.ts     # safe, unique, in-folder path generation
├── policies/gitLink.ts              # manage/read; document policy gains from-Git read-only rule
├── presenters/gitLink.ts            # badge (public), panel (reader), manager variants
├── routes/api/gitLinks/             # gitLinks.info|create|update|test|rotate|takeover|delete|sync|runs
├── routes/api/gitHosts/             # list|create|delete (admin)
├── routes/gitWebhook.ts             # unauthenticated POST /api/gitLinks.webhook/:id
├── services/git/
│   ├── GitProvider.ts               # interface: verifyWebhook, test, listTree, readBlob,
│   │                                # compare, commitFiles, commitIdentityVerified
│   ├── GitHubProvider.ts, GitLabProvider.ts, GiteaProvider.ts
│   ├── SmartHttpProvider.ts         # "Other Git server" via isomorphic-git
│   ├── gitFetch.ts                  # fetch wrapper: HTTPS only, approved-host allowlist,
│   │                                # redirect revalidation, size-limited body, redaction
│   ├── redact.ts
│   ├── GitInboundSync.ts            # reconcile branch head to collection
│   ├── GitOutboundSync.ts           # commit documents, conflict copies
│   └── GitAttribution.ts            # commit author to member resolution
├── queues/tasks/
│   ├── GitInboundSyncTask.ts        # per-link reconcile, lock, retries
│   ├── GitOutboundSyncTask.ts       # delayed per-document commit
│   └── GitLinkReconcileCronTask.ts  # safety-net periodic reconcile
├── queues/processors/
│   ├── GitOutboundProcessor.ts      # documents.* events to delayed task
│   └── GitLinkEligibilityProcessor.ts  # user suspend/delete/demote, membership change, team
│                                    # preference, collection delete
└── (existing) types.ts              # new event names

shared/
├── types/team.ts                    # TeamPreference.GitSync
├── types/gitSync.ts                 # enums/interfaces shared by client and server
└── utils/gitSync.ts                 # limits and constants

app/
├── models/GitLink.ts, GitSyncRun.ts, ApprovedGitHost.ts
├── stores/GitLinksStore.ts, GitHostsStore.ts
├── scenes/Collection/components/GitSyncBadge.tsx
├── scenes/Collection/components/GitSyncPanel.tsx
├── scenes/GitLinkSettings/            # form, test connection, ack dialog, take over, unlink
├── scenes/Settings/GitSync.tsx        # admin toggle and approved hosts
└── (existing) document scene          # read-only notice, conflict notice
```

**Structure Decision**: core placement, not a plugin. The feature needs core model changes (document policy, revisions, collection deletion, user lifecycle processors), which plugins cannot hook into cleanly, and it does not depend on the per-provider OAuth/env enablement that existing plugins use. Provider classes sit behind one interface so a provider can later move into its own plugin.

## Phase Summary

| Phase | Output |
|---|---|
| 0 Research | [research.md](./research.md) with all decisions |
| 1 Design | [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md) |
| 2 Tasks | `/speckit-tasks` (not part of this step) |

## Risks and Open Items

- `isomorphic-git` for the generic provider: packfile push and tree reading must be bounded in memory. If not viable, ship "Other Git server" as inbound-only with outbound reported as unsupported in the Test connection result, and record a follow-up.
- The webhook route needs the raw request body for HMAC verification. Confirm how the GitHub plugin obtains it and reuse that mechanism.
- GitHub, GitLab and Gitea differ on per-commit identity verification, and the Gitea check is the weakest. Where a provider cannot report verification, attribution falls back to the link owner, which is the safe direction (FR-028).

## Complexity Tracking

No constitution or AGENTS.md violations to justify.
