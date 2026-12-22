# Implementation Plan | Git-Backed Collections

**Feature** — `001-git-backed-collections`  
**Checkout** — Detached HEAD at `a172a1775`  
**Date** — 2026-12-08  
**Specification** — [Git-Backed Collections](spec.md)

## Summary

Link an Outline collection to one HTTPS Git branch and folder. Import OKF Markdown with document identity, collaboration and access controls intact. Export authorized edits from two-way links in 60-second batches. Preserve both versions on simultaneous changes and expose role-appropriate health information. Use durable Sequelize mappings and intents, existing Bull workers, a constrained Git worker transport, and existing document commands.

## Technical Context

| Area | Design |
| --- | --- |
| Language | Strict TypeScript and the Node runtime ranges in `package.json` |
| Dependencies | Koa, Sequelize 6, Bull, React 19, MobX, styled-components, ProseMirror/Yjs, existing OKF and YAML helpers, system Git on worker images |
| Storage | PostgreSQL for configuration, mappings and job intents, Redis for queueing and coordination, existing attachment storage for images, bounded temporary Git storage |
| Testing | Collocated Vitest unit and integration tests, local HTTPS Git fixtures, browser validation through existing Outline development services |
| Platform | Responsive Outline web client, cloud and self-hosted server deployments |
| Performance | Median qualifying push-to-visible under 15 seconds. Healthy conflict-free work converges within 60 seconds, measured after debounce for outbound. Bound fetch, tree processing, attachment and queue workloads. Benchmark initial and recovery runs separately. |
| Scope | One folder and link per collection. Markdown and images. GitHub, GitLab, Gitea and compatible HTTPS servers. Beta eligibility is operator controlled. |

## Constitution Check

The constitution contains template placeholders and defines no ratified gates. The initial design follows repository guidance on TypeScript, authorization, encryption, bounded I/O, transactions, and collaboration. The explicitly requested Spec Kit deliverables are the new Markdown artifacts for this step.

The post-design review passes those checks at the design level. The contracts scope management and public access separately, the model persists retry and cancellation fences, and the validation guide covers permissions, collaborative state, and partial failures. Transport behavior, performance and rollout criteria require validation after implementation.

## Project Structure

Planning artifacts live under `specs/001-git-backed-collections/`. Research records decisions, the data model defines durable state, contracts define external behavior, and the quickstart defines validation.

| Repository surface | Planned changes |
| --- | --- |
| `server/models/`, `server/migrations/` | Link, mapping, run and intent models with unique constraints and encrypted credential fields. |
| `server/routes/api/`, `server/policies/`, `server/presenters/` | Management RPCs, authenticated provider webhook, workspace settings, reader and manager views. Extend public share collection presentation. |
| `server/queues/tasks/`, `server/queues/processors/` | Durable scheduling, per-link reconciliation, export debounce and recovery sweeps, lifecycle and document event processing. |
| `server/services/`, `server/utils/fetch.ts` | Git transport, provider verification, safe destination policy and image fetching. |
| `server/commands/`, `server/models/helpers/`, `server/collaboration/` | Reuse document mutation and OKF helpers. Enforce tracked-document restrictions through applicable commands, API, MCP and collaboration paths. |
| `app/scenes/Collection/`, `app/scenes/Shared/`, `app/scenes/Settings/`, `app/stores/` | Setup, status, provenance, document notices and workspace controls using existing application conventions. |
| `shared/` and worker build configuration | Shared serialized types, OKF validation where reusable, and Git runtime availability. |

## Reconciliation design

- Authenticate and enqueue before provider I/O. Resolve the current linked head and compare to the inbound cursor. Use an incremental tree diff when ancestry permits and a current-tree scan after loss of history or ref changes. Reconcile final-tree identities before applying removals or renames. Record per-file completion and retry intents before cursor advancement. Repeat when a newer head arrives mid-run. (FR-004–006)
- Reuse OKF front matter from `server/models/helpers/OKFHelper.ts` with sync-specific index handling. Write inbound edits through existing document commands, lock the document through persisted Yjs replacement with trailing-node normalization, and invalidate stale open editor state through existing collaboration events. Preserve attribution through revisions and notifications. Maintain stable attachments and retain inaccessible image references with a scoped error. (FR-006–008)
- Record durable export intents for publishes, edits and moves, with a due time anchored to the first pending edit and a successor for edits during an active batch. Recheck editor and owner permissions. Compare the remote blob or deletion to the last common baseline. Use expected-head push and durable candidate commit tracking. Suppress inbound events and recognize recorded export commits without skipping unrelated Git changes. For competing versions, persist the Outline snapshot before importing Git and publish a distinct conflict copy. (FR-009–011)
- Check owner and workspace authority at each mutation fence. Invalidate stale work on disable, unlink, reconfiguration and takeover. Keep settings, audit events and counters aligned with committed state. Measure push-to-visible latency, completed runs, inbound and outbound commits, links and conflict frequency. Use existing document activity and exclude secrets and upstream bodies from telemetry. (FR-001–004, FR-012–015)

## Validation

Use the [quickstart](quickstart.md) to verify the five success criteria across setup, conflict, rename, authorization and measured latency. Validate all provider adapters with signed fixtures, and run integration tests for database fences, cancellation, cursor recovery and persisted collaboration state.
