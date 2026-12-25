# Implementation Plan — Git-Backed Collections

**Branch** `001-git-backed-collections` (Spec Kit identifier, detached checkout) · **Date** 2026-12-23 · [Specification](spec.md)

## Summary

Add one collection-scoped Git link with a durable ordered worker. Read verified Git trees into existing Outline documents and publish eligible local revisions through conditional branch updates. Keep sync authority separate from the displayed author. Expose freshness on collection shares and management in collection settings.

## Technical Context

- Strict TypeScript 7 on repository-supported Node 22, 24 or 26. React 19, MobX, styled-components, Koa RPC, Sequelize 6, PostgreSQL, Redis, Bull queues, Y.js, js-yaml and Git CLI.
- Cloud and self-hosted web application, responsive desktop/mobile and public shares. One branch and folder per linked collection, four provider profiles. Parallelize across links. Stream tree listings, paginate runs, batch database lookups and bound blob concurrency, disk, bytes and time per attempt. Fail visibly on limits.
- Vitest with collocated suites, PostgreSQL/Redis integration and disposable HTTPS repositories. Healthy incremental maximum 60 seconds in either direction, inbound median below 15 seconds. Target fewer than two conflict copies per 1,000 runs. Track initial loads and outages separately.

## Constitution Check

Before research, pass. The constitution contains only unratified template placeholders. Apply AGENTS.md and the feature requirements. After design, pass. The design uses existing layers, scoped policies, locked transactions, after-commit delivery, encrypted storage and focused tests. The user authorized Spec Kit Markdown. No additional governance exceptions.

## Project Structure

### Documentation (this feature)

Under `specs/001-git-backed-collections/` this plan links to [research](research.md), [data model](data-model.md), [contracts](contracts/git-sync.md) and [validation](quickstart.md).

### Source code (repository root)

| Area | Planned responsibility |
|---|---|
| shared/types, shared/schema.ts | TeamPreference, provider, direction, status and safe response types |
| server/models, server/migrations, server/policies, server/presenters | Link, work, mapping, run and conflict storage, authorization and audience projections |
| server/routes/api/gitSync, server/routes/index.ts | Authenticated validated RPC and separate raw webhook handler |
| server/commands, server/models/helpers, server/utils/git | Scope-aware document mutations, OKF and isolated Git transport |
| server/queues/tasks, server/queues/processors, server/collaboration | Ordered imports and exports, recovery sweep, live state and editing gates |
| app/stores, app/scenes/Collection, app/scenes/Settings, app/components | MobX link store, shared badge, Git form, Features switch, import progress and editor notice |
| Dockerfile | Git runtime dependency |

## Delivery sequence

1. **Control plane (FR-001–006, 018–019).** Migrate additive tables and register preferences. Restrict beta to selected teams, then treat absent preference as enabled at GA on both distributions. Preserve explicit opt-outs. Check availability and collection update ability before network access and again on save. Record delegation, warn about disclosure and atomically schedule initial work. Use the same grant checks on retries. Verify user suspension and removal invalidate sessions, API keys, OAuth access and live sockets on every node independently of link ownership.
2. **Inbound (FR-007–012).** Serialize accepted prompts by link. Fetch the actual branch, process reachable tips in ancestry order and fill gaps from the cursor. Collapse each push to its final tree difference. Skip ancestors already applied. On missing history or force push reconcile a complete current snapshot against mappings. Confirm branch and tree reads before inferring absence. Ignore unrelated paths and generated siblings. Resolve all identities before removals. Reject duplicate claims, malformed YAML, traversal, symlinks and ambiguous destinations. Parse bounded scalar metadata with safe schema, reject aliases and duplicate keys. Fall back to a humanized file stem. Build parents top down, promoting a synthetic folder page when its index arrives. Preserve children when an index disappears by reparenting to a folder placeholder. Archive confirmed unmatched mapped removals only.
3. Stage relative images at the same tree revision within scope and download eligible public images without credentials. Validate size while streaming, type and destination at every hop. Store durable attachment redirects, track image dependencies for image-only changes and clean failed staging. Under NO_KEY_UPDATE on the document, recheck local version, normalize with withTrailingNode and merge with DocumentHelper.applyToState through save. Reuse documentUpdater, documentMover, normal revision and event paths and APIUpdateExtension. Resolve last touching commit per path by exact case-insensitive unique active team email. Carry the same credit snapshot to revision, last editor, activity and notifications. Mark Git writes so processors suppress echoes.
4. **Outbound and protection (FR-013–015).** Capture eligible publish, edit and within-collection move intent transactionally including collaborative saves. Expand parent moves to descendants. For new files use sanitized title slugs with stable ID suffixes on collision, promoting parents to index.md atomically. Preserve mapped names on ordinary edits. Write canonical OKF with stable resource from first publish, preserve safe extra metadata and relative image references, copy new local images as sibling assets. Use latest contributing editor as author and Outline as committer. Compare both source and destination against stored blobs. Build one tree update on fetched head, push fast-forward only against expected head and recompare on rejection. Persist proposed commit before sending and check reachability after uncertain delivery. Suppress own commits by recorded ID while processing intervening external changes.
5. On divergence from either direction, save local content to an unused conflict sibling before applying Git, including when Git deleted the source. Reserve the conflict suffix family and number subsequent copies. If push fails retain local content and pending work. In From Git only enforce policy and command guards on content, parent and subtree operations including API, connected apps and collaboration admission/persistence. Invalidate active editing sessions on mode change. Keep comments and unmapped documents under ordinary permissions. Never publish drafts, unrelated existing pages on setup, local deletions or cross-collection moves.
6. **Visibility and rollout (FR-016–021).** Reuse the badge on authenticated and shared collection headers. Refresh via existing events and bounded polling while pending. Record management events and run summaries. Count active links by team, distinct applied commit IDs per link/direction/day, median webhook push timestamp to visible update where trusted (label receipt latency separately), and 1,000 × copies / completed syncs. Validate [acceptance scenarios](quickstart.md) on beta before GA. Roll back by pausing dispatch and ingress while retaining baselines and pending edits.

## Complexity tracking

No gate violations.
