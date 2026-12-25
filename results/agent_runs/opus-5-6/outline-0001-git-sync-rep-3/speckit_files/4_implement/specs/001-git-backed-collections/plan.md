# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-backed-collections/spec.md`

## Summary

Link a collection to a folder in a Git repository and keep both in sync. A single serialized task per link lists the folder at the branch head, compares it with tracked file versions, applies Git changes to documents, and then commits unsent Outline changes. Webhooks, document edits, manual requests and an hourly sweep only *request* this task, so missed, repeated or reordered signals cannot corrupt the result.

Git servers are reached through their REST APIs using the existing filtered `fetch`. The sync engine is a new `plugins/gitsync` plugin. Models, policies and shared UI are in core. Reasons are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript in strict mode, Node.js 26

**Primary Dependencies**: Existing only: Koa, Sequelize, Bull, Zod, Y.js, ProseMirror, `js-yaml`, React, MobX, styled-components. No new packages.

**Storage**: PostgreSQL (five new tables, two new columns), Redis (locks, queues, rate limits), existing file storage for images

**Testing**: Vitest with collocated `.test.ts` files, `msw` for provider APIs, `verify-outline` for browser checks

**Target Platform**: Linux server, cloud and self-hosted; responsive web client

**Project Type**: Web application in the existing monorepo

**Performance Goals**: Half of pushes visible within 15 s; 95% of changes in either direction within 60 s of eligibility, for up to 100 files

**Constraints**: No `git` binary or clone. No network calls inside transactions. No credentials in any output. Private addresses only after admin approval.

**Scale/Scope**: One link per collection, up to 5,000 Markdown files per link; 57 functional requirements

No open clarifications.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The binding rules in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Existing stack, yarn, no unneeded dependencies | Pass | Pass: none added |
| Thin routes; logic in models or commands; presenters and Zod schemas | Pass | Pass |
| Policies checked before every access and mutation | Pass | Pass: rechecked in each transaction |
| Transactions, narrow locks, `afterCommit` scheduling, retries that do not overlap | Pass | Pass: R3, R4 |
| Untrusted input: limits while reading, sanitized URLs, absolute-URL check | Pass | Pass: R7, R12 |
| Secrets encrypted and filtered from logs | Pass | Pass: R14 |
| `Redis.ephemeralClient` for request-path limits | Pass | Pass: R15 |
| Server content replacement through `applyToState` and `withTrailingNode` under a row lock | Pass | Pass: apply command |
| No new Markdown files | Pass | Pass: only Spec Kit documents, which are exempt |
| Focused, collocated tests | Pass | Pass |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-backed-collections/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── webhooks.md
│   ├── git-files.md
│   └── ui.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/gitsync/
├── plugin.json
├── client/
│   ├── index.tsx                      # Registers the settings page
│   └── Settings.tsx                   # Workspace switch, approved servers
└── server/
    ├── index.ts                       # Registers API, tasks, processors
    ├── env.ts                         # GIT_SYNC_TEAMS
    ├── api/                           # gitLinks.ts, gitServers.ts, schemas
    ├── middlewares/validateGitWebhook.ts
    ├── providers/                     # GitProvider, GitHub, GitLab, Gitea clients
    ├── GitClient.ts                   # Request, redirects, limits, errors
    ├── redact.ts
    ├── engine/
    │   ├── GitSyncEngine.ts           # One reconcile run
    │   ├── ChangePlanner.ts           # Pure matching logic
    │   ├── GitFileCodec.ts            # Front matter, title, links, images
    │   ├── PathAllocator.ts           # Safe, unique paths
    │   └── OutboundCommitter.ts
    ├── commands/                      # gitLinkCreator, -Updater, -TakeOver, -Pauser, -Destroyer
    ├── processors/                    # GitDocumentChangesProcessor, GitLinkAccessProcessor
    └── tasks/                         # GitSyncTask, GitSyncSweepTask, CleanupGitSyncRunsTask

server/
├── migrations/                        # New tables and columns
├── models/                            # GitLink, GitLinkCredential, GitSyncedFile, GitSyncRun, GitServer
│                                      # Changed: Collection, Document, Revision
├── commands/documentGitUpdater.ts     # Applies one Git change with revision and attribution
├── commands/documentCollaborativeUpdater.ts   # Clears attribution
├── policies/                          # gitLink.ts, gitServer.ts; changed: utils, document, collection
├── presenters/                        # gitLink, gitSyncRun, gitServer; changed: document, revision, notification
├── emails/templates/GitLinkPausedEmail.tsx
├── queues/tasks/GitLinkPausedNotificationsTask.ts
├── queues/processors/                 # Changed: websockets, notifications, collaboration authorization
├── routes/api/index.ts                # Webhook body limit
├── routes/api/shares/shares.ts        # Public badge
├── utils/fetch.ts, utils/requestFilteringAgent/index.ts   # allowPrivateNetwork
└── types.ts                           # Events

shared/                                # Enums, GitAttribution, preference, notification type, EventHelper

app/
├── models/, stores/                   # GitLink, GitServer, GitSyncRun
├── components/GitSync/                # Badge, SyncPanel, LinkDialog, notices, attribution
├── scenes/Collection/, scenes/Shared/ # Badge
├── scenes/Document/                   # Notices, history, meta
└── menus/, actions/                   # "Link to Git"

plugins/webhooks/server/tasks/DeliverWebhookTask.ts   # Ignores the new events
```

**Structure Decision**: Follow the webhooks plugin: behavior in a plugin, models and policies in core. Shared UI is in `app/` because collection headers and public shares have no plugin extension point ([R17](./research.md#r17-where-the-code-goes)).

## Design

### Sync run

1. A trigger sets `syncRequestedAt` and schedules `GitSyncTask`.
2. Take the link lock without waiting. If it is held, exit; the holder will notice the request.
3. Check the feature, link, collection and owner. Pause the link if the owner lost access.
4. Read the head and folder tree. Plan all changes in memory before applying any.
5. Download changed files and images, then apply each document in its own transaction with `documentGitUpdater`.
6. Advance `lastSyncedCommit`.
7. For two-way links, commit pending conflict copies and eligible edits on that head. If the branch moved, repeat from step 4, up to three times, then reschedule.
8. Record the run, event and metrics. Release the lock and check for newer requests.

### Security points

- **Authority**: Always the current link owner, never the commit author ([R11](./research.md#r11-revisions-and-attribution)).
- **Scope**: `documentGitUpdater` locks the document and refuses one outside the linked collection, even if the plan says otherwise.
- **Attachment IDs in pushed files** are treated as untrusted ([R12](./research.md#r12-images)).
- **Private network access** is decided per connection, with metadata addresses always denied ([R13](./research.md#r13-network-access-to-private-servers)).
- **Pausing** happens on access events, and is checked again before each use of the token. The sweep covers lost events.

### Delivery order

| Step | Delivers | Stories |
|---|---|---|
| 1 | Flag, schema, policies, filtered client, redaction, providers | Foundation, network part of 8 |
| 2 | Linking, testing and inbound engine with basic *via Git* attribution | 1 |
| 3 | Webhook, manual sync, sweep | 2 |
| 4 | Outbound commits, **conflict handling**, read-only mode | 3, 7 |
| 5 | Attribution across the interface | 4 |
| 6 | Badge, share badge, sync panel | 5 |
| 7 | Pause notifications, takeover | 6 |
| 8 | Settings page, approvals, workspace switch | 8 |

Conflict handling (P2) ships with outbound sync (P1), because two-way sync without it could lose edits. Attribution is stored from step 2 since it cannot be added to history later. Pausing itself is in step 2, as no sync may ever run for a suspended owner. Until step 8, private servers need the existing operator setting.

### Observability

Metrics through `Metrics`: linked collections per workspace, inbound and outbound commits, push-to-visible latency, conflict copies and failures by provider and code. `git_sync_runs` can answer the same questions by query (FR-057). Logs include link, provider and redacted request.

### Rollout

Migrations only add tables, a nullable column and a boolean with a constant default. With `GIT_SYNC_TEAMS` unset nothing is registered in the interface and tasks exit early. Beta workspaces are listed from 5 January 2027. The default becomes `*` for 16 March 2027.

## Risks and Points for Review

| Item | Handling |
|---|---|
| GitLab cannot set the committer (FR-038) | Setup text recommends a project access token named "Outline"; needs product acceptance |
| First Outline edit may reformat a file | Documented; unedited files are never rewritten |
| Renaming a document keeps its file name | Deliberate, to keep links stable; confirm with design partners |
| Moving a file does not update relative links in other files until they are next written | Documented limitation in v1 |
| Large first imports may reach provider rate limits | Resumable runs that respect `Retry-After`, with progress shown |
| Gitea committer behavior and *Other* servers' compatibility | Check against live servers in step 1 |
| Public shares reveal the repository address, including internal host names | Required by the spec; mention it in the link dialog |

## Complexity Tracking

No violations to justify.
