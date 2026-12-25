# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-backed-collections/spec.md`

## Summary

Link a collection to one folder on one branch of a Git repository and keep both in sync. A single task per link reconciles the two sides: it lists the folder at the branch head, compares it and the collection's documents with the state stored at the last sync, applies Git changes to documents, and commits Outline changes. Webhooks, edits and an hourly schedule only signal that a run is needed.

Files are read through the provider's REST API and written by one Git push implementation. Every request and write first checks that the link is still allowed to act for its owner.

## Technical Context

**Language/Version**: TypeScript 7, Node.js 22, 24 or 26

**Primary Dependencies**: Koa 3, Sequelize 6, Bull 4, zod 4, node-fetch 2.7, js-yaml 4, ProseMirror and Y.js; React 19, MobX 6, styled-components. No new dependencies

**Storage**: PostgreSQL (five new tables, one new column on `documents`), Redis for queues, locks and rate limits, existing file storage for images

**Testing**: Vitest with collocated `.test.ts` files; `msw` for provider responses; `git` in CI to check generated packs

**Target Platform**: Linux server, cloud and self-hosted; modern browsers including mobile

**Project Type**: Web application in the existing monorepo

**Performance Goals**: Half of pushes visible within 15 seconds and 95% within 60 seconds for up to 50 files; 95% of edits committed within 60 seconds of the grouping window closing

**Constraints**: No credential in any response, log, event or error; no token use after the owner is suspended; no force push; private addresses only through the operator's allow list

**Scale/Scope**: Up to 10,000 Markdown files per link; one link per collection; four design partners in the beta

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The checked-in `AGENTS.md` is used instead.

| Gate | Before research | After design |
|---|---|---|
| No new Markdown files outside `specs/` | Pass | Pass |
| Strict types, no `any`, JSDoc on exports | Pass | Pass |
| Policies checked on every request; thin routes, logic in commands | Pass | Pass: `manageGitSync` and `readGitSync` |
| Row locks with `NO_KEY_UPDATE`; state read under the lock; `withTrailingNode` and `applyToState` | Pass | Pass: research R11 |
| Optional work scheduled from `afterCommit` with `scheduleOptional` | Pass | Pass |
| Limits enforced while reading untrusted content | Pass | Pass: provider contract |
| Encrypted secrets, nothing sensitive in logs or errors | Pass | Pass: research R7 |
| Slugs resolved to canonical ids | Pass | Pass: API contract |
| Attachments, `sanitizeUrl`, email matching and `beforeSend` rules | Pass | Pass |
| Collocated tests; isolated tests marked `@vitest-isolate` | Pass | Pass |

No violations.

## Design Overview

### Sync run

1. **Guard**: load the link and owner; check the state, flag, preference and permissions; remember `generation`.
2. **Read**: get the head and list the folder. An unreadable branch or folder, or an incomplete listing, ends the run here.
3. **Plan**: a pure function takes the tree, file rows and documents and returns an ordered list of changes using the [reconciliation rules](./data-model.md#reconciliation-rules).
4. **Conflicts**: commit conflict copies.
5. **Inbound**: apply each document in its own transaction, parents first. Lock the link and document, check the guard, save an earlier revision if needed, apply, save the Git revision, update the file row.
6. **Outbound**: render due documents and push. If the branch moved, start again, up to 3 times.
7. **Finish**: store the commit, tree and run; emit `gitSync.run` and metrics; run again if `requestedAt` moved.

Repeating any step is safe: finished files match their stored baseline, and a push whose result was lost is recognized by content.

### Triggers

| Trigger | Delay |
|---|---|
| Valid webhook | None |
| Document published, updated, moved, archived, restored, unpublished or deleted in a linked collection | 60 seconds from the first unsent change |
| Create, location change, takeover, new token, manual retry, collection restored, feature turned on | None |
| Hourly schedule | Spread over 10 minutes |

Document events made by the sync itself carry `authType: git` and do not trigger a run.

### Security boundaries

| Boundary | Enforced by |
|---|---|
| A contributor affects only the linked collection | `resource` rule, plan input limited to the collection, a collection check in each transaction |
| A stated email grants nothing | Owner used for authorization and as creator; member used only for credit |
| A token goes only to its repository's host | Provider client; no automatic redirects |
| Outline writes only inside the folder and branch | Path check in `GitPusher`; single reference with expected old id |
| Audiences see only their fields | Three allow-list presenters |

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
│   ├── webhook.md
│   ├── git-files.md
│   └── git-provider.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
server/
├── git/                                  # NEW
│   ├── GitSyncEngine.ts                  # Runs the steps above
│   ├── GitSyncPlanner.ts                 # Pure three-way comparison
│   ├── GitLinkGuard.ts
│   ├── GitInboundApplier.ts
│   ├── GitOutboundWriter.ts
│   ├── GitFileCodec.ts                   # Front matter, links, images, hashes
│   ├── GitPathMapper.ts                  # Nesting, names, path safety
│   ├── GitAttribution.ts                 # Author lookup and member match
│   ├── GitSyncError.ts
│   ├── repositoryUrl.ts                  # Parse, strip credentials
│   ├── providers/                        # GitProvider, GitHub, GitLab, Gitea, request
│   └── push/                             # GitPusher, objects, pack, pktLine
├── models/                               # NEW GitLink, GitLinkCredential, GitFile, GitAsset, GitSyncRun
│   ├── Document.ts, Team.ts              # gitReadOnly; TeamFlag.GitSync
│   └── helpers/                          # OKFHelper (owned fields), DocumentHelper.mergeMarkdown
├── migrations/                           # NEW tables; documents.gitReadOnly
├── commands/                             # NEW gitLinkCreator, gitLinkUpdater, gitLinkTakeover, gitLinkDeleter
│   └── attachmentCreator.ts              # documentId, wider fetchOptions
├── policies/                             # collection.ts, document.ts, team.ts
├── presenters/                           # NEW gitLink.ts, gitSyncRun.ts; event.ts, revision.ts, document.ts
├── routes/api/
│   ├── gitSync/                          # NEW gitSync.ts, schema.ts, index.ts
│   ├── index.ts                          # Mount; raw body for *.webhook
│   └── shares/shares.ts                  # Public badge
├── queues/
│   ├── tasks/                            # NEW GitSyncTask, GitSyncScheduleTask, GitSyncNotificationsTask
│   └── processors/                       # NEW GitSyncDocumentsProcessor, GitSyncAccessProcessor; WebsocketsProcessor
├── emails/templates/                     # NEW GitSyncPausedEmail, GitSyncFailingEmail
├── logging/Metrics.ts                    # timing()
└── context.ts, types.ts                  # Event data on the context; new events

plugins/webhooks/server/tasks/DeliverWebhookTask.ts   # Ignore gitSync events (exhaustive switch)

shared/
├── types/                                # auth, attachments, notifications, team, NEW gitSync.ts
├── constants.ts, validations.ts
└── utils/EventHelper.ts

app/
├── models/GitLink.ts, GitSyncRun.ts      # NEW
├── stores/GitLinksStore.ts               # NEW, uses KeyedCoalescedFetch
├── components/
│   ├── Collection/CollectionSettings.tsx # NEW General and Git tabs around CollectionEdit
│   ├── GitSync/                          # NEW GitLinkForm, GitSyncBadge, GitSyncPanel, TakeoverDialog
│   ├── DocumentMeta.tsx, WebsocketProvider.tsx
├── scenes/
│   ├── Collection/, Shared/Collection.tsx                       # Badge
│   ├── Document/components/Notices.tsx, History/                # Read-only, conflict, via Git
│   └── Settings/Features.tsx                                    # NEW
├── actions/definitions/collections.tsx
├── hooks/useSettingsConfig.ts, routes/settings.tsx              # Features page; remove redirect
└── models/Notification.ts
```

**Structure Decision**: Existing monorepo layout. The only new top-level server folder is `server/git/`, which separates the planner, codecs and protocol code from Koa and Sequelize so they can be tested alone.

## Implementation Notes

**Event data.** `HookContextFields` gains an optional `eventData`, merged into `data` by `Model.insertEvent`. This lets `documentUpdater`, `documentMover`, `publish` and `archiveWithCtx` record Git details without new parameters. The context for Git changes sets no IP address.

**Permission changes.** `GitSyncAccessProcessor` handles `users.suspend`, `users.delete`, `users.demote`, `collections.remove_user`, `collections.add_user`, `collections.remove_group`, `collections.add_group`, `collections.permission_changed`, `groups.remove_user`, `groups.delete`, `collections.archive` and `collections.restore`. It re-evaluates the owner of each affected link and pauses the link if needed. The hourly task does the same as a backstop. Links and credentials are deleted in the collection's `BeforeDestroy` hook, so deletion takes effect in the same transaction.

**Notifications.** Recipients of a pause are the remaining people with *Manage* through direct or group membership, or workspace admins if there are none. Email templates check the subscription in `beforeSend`.

**Read-only change.** When `gitReadOnly` changes, `AuthenticationExtension.invalidate({ collectionId })` closes editing sessions so they reconnect with the new permission.

**Metrics.** `git_sync.links` per workspace, `git_sync.commits` by direction, `git_sync.push_latency`, `git_sync.runs` by outcome and `git_sync.conflicts`.

**Accessibility and text.** The badge is a labelled button, status is never shown by color alone, and run progress uses a polite live region. Strings go through `t()`; translation files are not edited.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001–FR-010 | API contract; `gitLink*` commands; `GitLinkForm` |
| FR-011–FR-013 | Provider contract; research R5, R6 |
| FR-014–FR-018 | Webhook contract; research R3, R14 |
| FR-019–FR-025 | File contract; data model; research R8, R9, R11, R20 |
| FR-026–FR-030 | Research R12, R13, R15 |
| FR-031–FR-036 | File contract; data model; research R4, R10, R16, R17 |
| FR-037 | Research R18 |
| FR-038–FR-041 | API contract audience table; badge and panel |
| FR-042–FR-045 | Research R15, R21, R22; takeover, delete, Features page |
| FR-046–FR-049 | Research R21, R22; events and metrics above |

## Delivery Order

1. **Foundation**: types, migrations, models, flag, policies, URL parsing, provider reads, guard.
2. **US1 and US2 (P1)**: create, test, planner, inbound, attribution, webhook, basic progress. Until step 3 ships, only *From Git only* can be selected.
3. **US3 and US5 (P2)**: push, outbound, conflicts, read-only documents. These ship together, because writing without conflict handling could lose work.
4. **US4 (P2)**: panel, badge, share, diagnosis.
5. **US6 and US7 (P3)**: notifications, takeover, Features page, schedule. The guard and the pause itself are in step 1, so the security rules hold from the first release.

## Risks

| Risk | Mitigation |
|---|---|
| Errors in our pack or protocol code | Small scope, tested with real Git; the server also verifies objects; the push cannot overwrite a moved branch |
| Editing a page reformats Markdown the serializer writes differently | Documented; only edited files are rewritten; conversion tests on partner samples before the beta |
| A bad listing archives many documents | Incomplete or failed listings end the run; archiving is reversible |
| Policy change for `gitReadOnly` affects other abilities | Policy tests for every document ability, with the flag on and off |
| Nine spec decisions differ from the PRD and await confirmation | They are isolated in the guard, webhook proof, `resource` rule, presenters and attribution |

## Complexity Tracking

No gate violations to justify.
