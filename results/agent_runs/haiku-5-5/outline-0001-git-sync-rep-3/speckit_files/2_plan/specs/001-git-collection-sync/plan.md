# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-collection-sync` (no git branch was created; no `before_specify` or `before_plan` hook is registered) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-collection-sync/spec.md`

**Note**: This plan was filled in by the `/speckit-plan` command. Phase 0 decisions are in [research.md](./research.md). Phase 1 artifacts are [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Summary

Link an Outline collection to one folder of one branch in a Git repository (GitHub, GitLab, Gitea or any Git server) and keep the two in sync in both directions. Inbound pushes are received by a per-link webhook, verified by provider signature when present, and applied in order to OKF documents. Outbound edits are debounced per document (60 seconds) and committed back to the branch with the Outline editor as author. Conflicts are preserved as `<name>.outline-conflict.md`, not overwritten.

Technical approach, from Phase 0:

- Git transport in process with **isomorphic-git** (pure JavaScript), with all HTTP routed through the existing SSRF-filtered `server/utils/fetch.ts`. No `git` binary is needed in the `node:26-slim` runtime image (R1).
- Persistence in four new tables: `git_links`, `git_sync_runs`, `git_document_mappings`, `git_conflict_copies`. Secrets are stored with `@Encrypted` (R2).
- Work runs in a `GitSyncRunTask` that drains queued runs per link in sequence order under a Redis `MutexLock` (R5). Outbound edits run in a `GitOutboundCommitTask` delayed 60 seconds with a `jobId` dedupe (R6).
- Git-originated writes reuse `documentUpdater` and the existing `applyToState` path, so revisions, collaboration and notifications behave as for manual edits (R11, R12).
- The first import reuses the OKF import pipeline through an `Import` record (R9).
- Workspace control is a `TeamPreference` that defaults to on (R13).

## Technical Context

**Language/Version**: TypeScript in strict mode. Server on Node.js (runtime image `node:26.13.1-slim`). Client React with MobX, as in `app/`.

**Primary Dependencies**: Koa with `@koa/router`, Sequelize with `sequelize-typescript`, the Bull queue layer in `server/queues/`, `js-yaml` (already present, used by `OKFHelper`), styled-components on the client. New: `isomorphic-git` (MIT, 1.45.x), `diff3` (MIT, 0.0.4, direct dependency for the three-way merge, R8). Both are pinned in `package.json` and installed with `yarn install`.

**Storage**: PostgreSQL for four new tables (see [data-model.md](./data-model.md)). Redis for locks (`MutexLock`), rate limits and queue state (`Redis.ephemeralClient` for request-path counters). A disposable local cache directory for bare clones, `GIT_SYNC_CACHE_DIR` (R10). The first import zip is stored through the existing file storage.

**Testing**: Vitest, with tests colocated with the code. Git behaviour is tested against local repositories created in a temporary directory by isomorphic-git and served by an in-process HTTP test server, so no network is needed. External providers are mocked in the repository's `__mocks__` folders. Server tests that use `vi.mock` start with `// @vitest-isolate true` (AGENTS rule).

**Target Platform**: Linux server (API, worker and collaboration services) and the responsive web client, including mobile browsers.

**Project Type**: Web application, monorepo with `server/`, `app/` and `shared/`. Not a separate plugin, because the feature is default-on and provider-agnostic, unlike the GitHub, GitLab and Gitea plugins under `plugins/`, which provide unfurl and issue integrations.

**Performance Goals**: Inbound change visible within 15 seconds for at least 50% of pushes and within 60 seconds for at least 95% (SC-001). Outbound edit committed within 90 seconds of the last edit for at least 95% (SC-002). The webhook responds 202 in under one second, without waiting for the repository.

**Constraints**:
- No credential appears in any output, log, event or error (SC-008).
- Outbound requests follow the SSRF rules in R3: HTTPS only unless configured, the link's host only, no cross-host redirects.
- Runs for one link are strictly sequential (FR-015).
- Folder reads are bounded by file count and aggregate bytes (`GIT_SYNC_MAX_FILES`, `GIT_SYNC_MAX_BYTES`). Each file is bounded by the document size limit. Bounded reads stop as soon as a limit is reached, following the ZIP rules in AGENTS.md.
- Git LFS pointers, submodules and non-Markdown, non-image files are ignored (FR-023).

**Scale/Scope**: Assumed for planning, not measured: tens to hundreds of links per deployment, each folder up to a few thousand files. Larger folders are out of scope for v1 and are rejected by the limits above with a recorded error.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, with placeholder principles and no ratified rules. There are therefore no constitutional gates to evaluate. The check below uses the repository's own rules in `AGENTS.md` instead.

| Repository rule (AGENTS.md) | How this plan complies |
|---|---|
| Sequelize models in `server/models/`, migrations via Sequelize CLI, transactions for multi-table work | Four models, one generated migration, transactions around run sequencing and mapping updates |
| Routes thin; logic in models or commands | Route handlers call `server/commands/gitLink*` and model methods; no logic in routes |
| Policies in `server/policies/` with cancan | New `manageGitLink` ability in `server/policies/gitLink.ts` |
| Presenters for API responses | `server/presenters/gitLink.ts` with reader and manager shapes |
| Redis `Redis.ephemeralClient` for request-path caches, rate limits, locks | Generic-notification rate limit and webhook throttling use `ephemeralClient`; per-link serialization uses `MutexLock` |
| Use `afterCommit` for optional work that depends on a transaction | Outbound scheduling and run enqueue happen in `afterCommit` with non-fatal scheduling |
| Row locks for non-key updates: `LOCK.NO_KEY_UPDATE` with `lock.of` | Run sequence assignment locks the `git_links` row with `NO_KEY_UPDATE` and `lock.of` set |
| Import task completion and failure handlers reload under row lock | First-import completion follows the existing import handlers, so the rule applies unchanged |
| Parallel requests in retryable import tasks use `Promise.allSettled` | Folder reads and blob reads are awaited with `allSettled` before a failure propagates |
| Use `sanitizeUrl()` in ProseMirror `toDOM` for user-controlled `href` or `src` | Attachment URLs from Git are stored through attachment creation, not raw; any `toDOM` path uses `sanitizeUrl()` |
| Editor plugins that repair the document use `RepairPlugin` | No new editor plugin is required; repair of imported Markdown uses the existing converter |
| Markdown serializer changes preserve block structure | Not applicable unless the Markdown exporter changes, which this plan does not do |
| Webhook-like receivers verify signatures and log with context | `validateWebhook` with provider-specific settings; redacted logs with link and provider |
| Subscription and email rules | Not applicable: no emails are sent by this feature |
| Slug-accepting parameters resolve to canonical UUID | Webhook path uses the random `webhookToken`; document and collection lookups use the loaded model's `id` for writes |
| API import attachments: require absolute URL with hostname or supported base64 before creating attachment or queuing download | External image URLs from Git are checked this way before `UploadAttachmentFromUrlTask` is queued; relative paths are resolved only against the repository at the same commit (FR-022) |
| Archive and untrusted-input limits enforced while reading | Folder reads stop at `GIT_SYNC_MAX_FILES` and `GIT_SYNC_MAX_BYTES`, not after buffering |
| Text in UI uses US English, no smart-quote changes, no manual translation strings | UI strings are added in code; the extraction step handles translations |
| JSDoc on exported functions and classes, `@param` and `@return` lowercase and ending with a period | Required for all new exports in the implementation |
| No `any`, avoid type assertions, prefer interfaces, early returns, curly braces | Enforced in review and by `yarn lint` and `yarn tsc` |
| Class member order and named exports for new components and classes | Enforced in review |
| Frontend: `KeyedCoalescedFetch` for store fetches, `useLocationSelector` in mounted layout, stable props, `useComputed` for narrow values | Applied to `GitLinksStore` and the badge in the collection header |

**Gate result**: No violations are known. The implementation must confirm the unverified items in research (isomorphic-git behaviour, `ImportTask` output shape) before tasks are finalized. Failing either would change the design, so it is noted in the Complexity Tracking section.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-collection-sync/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions R1 to R16
├── data-model.md        # Phase 1 output: four tables, shared type changes, migration
├── quickstart.md        # Phase 1 output: validation guide
├── contracts/
│   ├── git-links-api.md # RPC endpoints under /api/gitLinks.*
│   ├── git-webhook.md   # Unauthenticated webhook receiver
│   └── events.md        # gitSync.* and document events
├── checklists/
│   └── requirements.md  # Existing specification checklist
└── tasks.md             # Phase 2 output (/speckit-tasks), NOT created by /speckit-plan
```

### Source Code (repository root)

The feature is core, not a plugin. The layout follows the existing server, app and shared structure in `docs/ARCHITECTURE.md`.

```text
server/
├── models/
│   ├── GitLink.ts                       # new: link, encrypted token and secret, paranoid
│   ├── GitLink.test.ts
│   ├── GitSyncRun.ts                    # new
│   ├── GitDocumentMapping.ts            # new
│   ├── GitConflictCopy.ts               # new
│   └── index.ts                         # register the new models
├── migrations/
│   └── <timestamp>-add-git-links.js     # new, generated with yarn db:create-migration
├── policies/
│   ├── gitLink.ts                       # new: manageGitLink, read via collection
│   └── gitLink.test.ts
├── presenters/
│   ├── gitLink.ts                       # new: reader, manager, public badge shapes
│   └── gitLink.test.ts
├── commands/
│   ├── gitLinkCreator.ts                # new: validate, split credentials, create, enqueue import
│   ├── gitLinkUpdater.ts                # new: branch, folder, direction, token, owner
│   └── gitLinkDeleter.ts                # new: unlink, cancel runs, delete mappings
├── routes/api/gitLinks/
│   ├── index.ts                         # new: mount router
│   ├── gitLinks.ts                      # new: info, create, update, test, takeover, delete, runs
│   ├── gitLinks.webhook.ts              # new: unauthenticated receiver
│   ├── schema.ts                        # new: Zod request schemas
│   └── gitLinks.test.ts
├── queues/tasks/
│   ├── GitSyncRunTask.ts                # new: drains queued runs per link under MutexLock
│   ├── GitSyncRunTask.test.ts
│   ├── GitOutboundCommitTask.ts         # new: delayed 60s per document, jobId dedupe
│   ├── GitOutboundCommitTask.test.ts
│   ├── GitFirstImportTask.ts            # new: zip folder at head, create Import(OKF), record mappings
│   └── GitCacheCleanupTask.ts           # new: remove cache dirs of deleted links
├── queues/processors/
│   └── GitLinkEventsProcessor.ts        # new: documents.update / documents.move / documents.archive → outbound scheduling
├── utils/gitSync/
│   ├── client.ts                        # isomorphic-git wrapper: clone, fetch, read trees, commit, push
│   ├── http.ts                          # HTTP client adapter over server/utils/fetch.ts, host pinning
│   ├── redact.ts                        # credential redaction for all outward strings
│   ├── okf.ts                           # front-matter parse and write (title, resource, index.md)
│   ├── mapping.ts                       # resource URL → document identity
│   ├── merge.ts                         # three-way merge with diff3
│   ├── authorship.ts                    # commit author email → active workspace member
│   ├── limits.ts                        # GIT_SYNC_MAX_FILES, GIT_SYNC_MAX_BYTES reads
│   └── *.test.ts                        # colocated tests for each module
├── env.ts                               # add GIT_SYNC_* variables
├── types.ts                             # add GitSyncEvent union member
└── test/                                # fixture helpers for local git repositories and fake HTTP

shared/
├── types/team.ts                        # TeamPreference.GitSync
├── types/attachments.ts                 # SourceMetadata.git
└── constants.ts                         # TeamPreferenceDefaults: GitSync true

app/
├── models/GitLink.ts                    # new
├── stores/GitLinksStore.ts              # new: KeyedCoalescedFetch keyed by collectionId
├── scenes/Collection/components/GitSync/
│   ├── GitSyncBadge.tsx                 # new: badge in collection header and public share
│   ├── GitSyncPanel.tsx                 # new: runs, webhook URL, owner, last error, actions
│   ├── GitSyncForm.tsx                  # new: create and edit form, test connection
│   └── *.test.tsx                       # colocated tests
├── scenes/Settings/Security.tsx         # add the workspace Git sync switch
└── scenes/Shared/Collection.tsx         # render badge for public share visitors

Dockerfile                               # unchanged: no git binary required (R1)
package.json                             # add isomorphic-git and diff3
```

**Structure Decision**: Core feature under `server/` and `app/`, following the existing integration pattern of `server/queues/tasks/` plus `server/routes/api/` and the stores in `app/stores/`. A plugin was rejected because the feature must be on by default for every workspace and is not optional per provider. Provider-specific behaviour is confined to `server/utils/gitSync/` (signature rules, URL parsing for GitHub, GitLab and Gitea) so that a new provider is one module. `plugins/github`, `plugins/gitlab` and `plugins/gitea` are not changed.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No rule in `AGENTS.md` is violated. The items below are added complexity that the spec requires. Each one is justified against a simpler alternative.

| Violation or addition | Why needed | Simpler alternative rejected because |
|---|---|---|
| New dependency `isomorphic-git` | Git clone, fetch, push and tree reads must work in the slim runtime image with no `git` binary and must route HTTP through the SSRF-filtered fetch (R1) | Installing `git` in the image bypasses the filtering agent, and running git through a shell risks token exposure in process listings. Provider REST APIs cannot cover "Other Git server" |
| New dependency `diff3` | A three-way merge is needed to satisfy "no text typed in Outline is lost" when an inbound change meets an unsynced edit (R8) | Last-writer-wins loses Outline text. Storing a base copy of every document doubles storage |
| Local clone cache directory, disposable | Keeps 15-second latency without re-downloading history per push, and lets the three-way merge read the base blob (R10) | Clone per run meets neither latency nor the base-blob requirement for large folders. The cache can be deleted at any time; a run then falls back to a full folder import |
| Four new tables | Identity across renames (FR-018), per-link sequence, redacted run history and conflict notices each need persisted, queryable state. | Storing mappings on `Document.sourceMetadata` makes identity lookups scan JSONB across a workspace and cannot enforce uniqueness per link |
| Per-link serialization with a Redis mutex and sequence numbers | FR-015 requires strict per-link order across instances | Concurrent processing per push would violate order and corrupt mappings |

## Known Unknowns Carried Into Implementation

These do not block this plan, but each can change a design decision. Each is covered by a spike before `tasks.md` is finalized.

1. isomorphic-git behaviour against GitHub, GitLab, Gitea and a self-hosted server: push, depth-limited fetch with `exclude`, and tree walk. Also memory use on a large repository (research R1, R10). If push or depth-limited fetch fails for a provider, the fallback is provider REST APIs for that provider, which changes `server/utils/gitSync/client.ts` only.
2. The shape of `ImportTask` output, to confirm it can map each created document back to its file path (R9). If not, mapping is built from the front matter of each file.
3. Live delivery of Git-originated changes to open editors through the existing API update path (R12), verified in the browser using `verify-outline`.

## Security Review Requests

Per the specification's flagged concerns, the security review must confirm:

1. The private-address exception is limited to the link's recorded host, is HTTPS-only by default, and does not follow cross-host redirects (R3, FR-008).
2. Unsigned generic notifications can only cause a repository read and never a content write from the payload (R4, FR-012).
3. Whether writes should pause for an inactive owner until someone takes over (FR-041). This plan keeps the PRD behaviour and makes the state visible in the panel.
