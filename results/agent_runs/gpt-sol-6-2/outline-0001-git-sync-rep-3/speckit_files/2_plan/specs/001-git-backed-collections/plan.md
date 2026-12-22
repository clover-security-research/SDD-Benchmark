# Implementation Plan: Git-Backed Collections

**Branch**: `001-git-backed-collections` (Spec Kit feature, detached checkout) | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-git-backed-collections/spec.md`

## Summary

Link one Outline collection to an HTTPS Git repository, branch, and folder. Import OKF documents with stable identity and live collaboration, publish two-way edits with compare-and-swap conflict handling, and expose safe status to readers and recovery controls to managers.

## Technical Context

| Area | Design |
|---|---|
| Language and runtime | Strict TypeScript on repository-supported Node versions (22/24/26 per `package.json`) |
| Dependencies | Koa RPC, Zod validation, Sequelize, PostgreSQL, Redis queues, ProseMirror/Y.js, React, MobX and styled-components |
| Storage | PostgreSQL for links, durable work, mappings and audit. Existing attachment storage for images. Redis for wakeups and worker coordination. |
| Testing | Targeted Vitest server, shared and app tests plus provider contract fixtures and manual acceptance |
| Target | Outline cloud and self-hosted web deployments |
| Performance | Median verified push to visible edit under 15 seconds. Normal incremental convergence under 60 seconds. Stream and paginate imports with progress and bounded concurrency. |
| Constraints | One folder per collection, Markdown and images only, no Git commands in the deployment runtime. All remote work is subject to destination and current owner authority. |
| Scope | GitHub, GitLab, Gitea, and a compatible service for Other Git server. Design-partner gate before general availability default-on. |

## Constitution Check

**Before research** — `.specify/memory/constitution.md` is an unratified template. Use repository instructions as project gates for authorization, input validation, credentials, transactional changes, collaboration, testing and code placement.

**After design** — Pass. Component placement follows existing Outline boundaries. The design requires policy checks on both route and worker paths, safe presenters, encrypted credentials, transactional collaboration and durable delivery. Targeted regression and end-to-end checks cover the new boundaries. No constitution exception identified.

## Project Structure

```text
specs/001-git-backed-collections/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── outline.md
    └── provider.md
```

| Area | Repository placement |
|---|---|
| Persistence | `server/models/`, `server/migrations/`, existing encrypted field decorator |
| API and policy | `server/routes/api/`, `server/policies/`, `server/presenters/`, dedicated inbound webhook handler using `server/middlewares/validateWebhook.ts` conventions |
| Sync | Git helpers/adapters under `server/`, cross-model operations in `server/commands/`, durable wakeups and worker handlers in `server/queues/` |
| Content | `server/models/helpers/OKFHelper.ts`, `server/commands/documentMover.ts`, `documentUpdater.ts` and `documentCollaborativeUpdater.ts` in the same directory, plus existing collaboration and attachments |
| UI | `app/components/Collection/CollectionEdit.tsx`, `app/scenes/Collection/components/Header.tsx`, `app/scenes/Shared/Collection.tsx`, workspace settings and MobX stores |
| Verification | Collocated Vitest tests and a controlled repository fixture |

## Implementation design

1. **Enable and link (FR-001–005, FR-012).** Add the workspace feature setting and phased rollout, link policy and manager settings, connection test, encrypted credentials and rotation, and manager-only webhook setup. Save and enqueue an initial scan through durable work. Return reader-safe status through authorized collection and share projections.
2. **Receive and apply (FR-006–009).** Verify deliveries before accepting work. Read only repository-verified ranges and immutable trees. Build a bounded reconciliation plan, reserve document identities before deletions, then apply in resumable units with atomic effects and progress. Reuse document commands, update Y.js state and publish ordinary activity after commit. Report image failures as warnings without blocking text. Advance the inbound checkpoint only after document work completes.
3. **Publish and preserve both versions (FR-010–011).** Enforce From Git only at server content mutation entry points, including collaboration. Record intents in the same transaction as eligible REST, publish, move and collaborative writes, including collaboration writes that bypass model hooks and coalesce them per document with an early flush and a 60-second spacing floor between successful commits. Export current OKF and, on move, update both paths atomically. Condition the write on the observed branch ref. On a race, re-read and classify the changed paths again. Preserve a changed Git file and commit a uniquely named conflict copy with an editor notice.
4. **Operate and recover (FR-012–014).** Fence queued work on unlink, feature disablement, ownership loss and configuration changes. Schedule run recovery and explicit retry from verified head. Integrate activity/audit and report counts, timing and conflict rate. Validate beta and general availability behavior in cloud and self-hosted configurations.

## Verification

Use [quickstart.md](quickstart.md) for integration and manual acceptance. Exercise authorization and redaction across private and public presenters, repository adapter consistency, crash/retry outcomes, document identity and collaborative state, concurrent branch changes, and owner revocation. Collect beta setup completion, push-to-visible latency and conflict rate against the spec's success criteria.
