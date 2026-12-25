# Implementation Plan — Git-Backed Collections

**Branch** `001-git-backed-collections` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-23 · [Specification](spec.md)

## Summary

Bind one collection to one HTTPS repository folder. Persist file identity and both shared versions in PostgreSQL. Serialize authenticated branch reconciliation and grouped Outline publication through the same per-link worker. Keep document permissions and collaboration in Outline’s existing command paths.

## Technical Context

- **Language and platform** — Strict TypeScript 7, supported Node 22.23.5+ within 22.x or supported 24/26 ranges in package.json, cloud and self-hosted web application, responsive React 19 client.
- **Dependencies** — Koa RPC, Sequelize, PostgreSQL, Redis/Bull, Yjs, ProseMirror, js-yaml, MobX 6 and styled-components. Qualify injectable Git transport as described in [research](research.md). Yarn manages versions and lockfile.
- **Testing** — Collocated Vitest suites, independent database transactions, provider fixtures, live private-host and browser checks in [quickstart](quickstart.md).
- **Scale and constraints** — Four providers, one link per collection. Page full imports, stream bounded blobs, process incremental changes and dependent images only. Target every healthy single-page delivery within 60 seconds, median inbound below 15 seconds, fewer than two ordinary conflicts per 1,000 runs. Exclude initial imports from latency. No initial bulk export, outbound delete, cross-collection Git move, LFS, submodules or permission synchronization.

## Constitution Check

Before research, the constitution is an unratified template with no enforceable project principles. Pass against repository instructions using existing language, policy, model, queue and test conventions. After design, pass with no exceptions. The design keeps untrusted I/O bounded, preserves authorization and collaboration, isolates secrets and defines retry, concurrency and access tests. These checks assess design only.

## Project Structure

### Documentation

- Phase 0 [research.md](research.md)
- Phase 1 [data-model.md](data-model.md), [contracts/git.md](contracts/git.md), [quickstart.md](quickstart.md)

### Source code

| Location | Responsibility |
| --- | --- |
| shared/types, shared/schema | Team preference, import service, safe DTOs and validation |
| server/models, server/migrations, server/policies | Link, mapping, run, pending work and conflict persistence, eligibility |
| server/routes/api, server/presenters, server/commands | Management, raw webhook ingress, share projection and transactional changes |
| server/utils/git (new), server/models/helpers | Provider adapters, OKF conversion and attachment handling |
| server/queues/processors, server/queues/tasks, server/collaboration | Event capture, recovery, serialized execution and live edit enforcement |
| app/stores, app/models, app/scenes/Settings, app/scenes/Collection, app/components | Observable status, feature and import settings, collection setup, reader badge and editor notices |

Keep the feature in core so generic hosts and public shares work without provider preview plugins. Leave existing previews unchanged.

## Delivery design

### Control and visibility (FR-001–006, 016–020)

Add Settings → Features for admins and Collection → Settings → Git for managers. Explain repository audience, branch writers’ influence and editor email disclosure before save. Show inline probe results, hook setup and initial progress in both panel and Settings → Import. Register Git in import schemas and use a dedicated processor. Publish reader status through collection and share presenters. Refresh on scoped events or bounded polling for public readers. Render “Synced with Git”, pre-success empty state, pending, paused and failure details per contract.

Observe team, membership, group, user and collection permission changes. Invalidate leases and disconnect stale writers on policy changes. Recompute effective access on reads and every worker attempt even if events lag. Use generation checks and cancellation from the [data model](data-model.md). Persist intent in the changing transaction, schedule non-fatally after commit and recover missed wakeups from indexed scans.

### Inbound reconciliation (FR-007–012)

1. Verify target against current remote history. Skip already applied ancestors. For contiguous verified pushes union paths across commits and read final state at target. For gaps, generic prompts or incomplete lists compare checkpoint to verified head. On divergence or inaccessible base reconcile a complete current tree. Missing ref, partial results and failed reads never imply deletion.
2. Preflight normalized paths, resources, mappings and destinations across the batch before mutations. Reject duplicates, foreign or inaccessible identities and collisions. Match resource first, otherwise path. Process parents before children, including root index as a top-level page. Create named synthetic parents for missing indexes. Derive readable titles from filenames when absent. Resolve moves before verified deepest-first removals.
3. Parse bounded Markdown and YAML. Resolve relative images against the same revision inside scope. Stream into Outline attachments with existing size limits and independent network filtering for absolute web images. Preserve original reference and queue retry on image failure. Track reverse dependencies for image-only changes. Drain concurrent operations before retry. Block malformed pages without advancing the checkpoint.
4. Recheck active owner Manage and document permissions, including destinations. Use documentCreator, documentMover, documentUpdater and normal archive behavior with request context. Lock current document through save, normalize with withTrailingNode and apply DocumentHelper.applyToState. Broadcast via APIUpdateExtension. Save mapping and work outcome transactionally. Resolve last relevant commit per path. Carry verified active team match by exact case-insensitive email or owner “via Git” with sanitized name through revisions, last editor, activity and notifications. Keep policy actor separate.
5. Resume incomplete work and advance checkpoint only after all required outcomes, including durable conflict preservation. Never repeat completed mutations. Keep failed paths manager-only.

### Outbound and collisions (FR-013–015)

Capture publish, saved collaborative edits and in-scope moves with latest human editor and first dirty time. Include descendants affected by folder moves. Ignore Git-origin writes and unchanged normalized content. Recheck current publication, restrictions, scope and owner before sending. Exclude drafts and individually restricted pages. Never export unrelated pages merely because linking occurred.

Before either direction writes, compare current blob and local digest with both baselines. Equal versions converge without a commit. Remote-only changes import, local-only changes publish in Two-way. For divergent edits preserve Git and append a numbered conflict copy without replacing the page. Treat concurrent removal as divergence too. Suspend replacements and show a notice until agreement. On stale head recompute before retry. After uncertain success check proposed commit ancestry and resulting paths before resending. Do not advance inbound position past unseen unrelated changes.

For From Git only, block mapped edits and moves in policy, commands including API/MCP, collaboration AuthenticationExtension and documentCollaborativeUpdater. Refresh already connected sessions. Permit comments and reactions. Explain read-only state and offer Open in Git. Protect unsent differences on direction change by retaining and flagging them locally without publishing.

### Rollout and measurement

Record creation, modification, takeover, unlink and run events with link, provider, SHA, direction, changed count, duration, result and safe failing operation. Retain normal document events. Aggregate linked collections per team, distinct daily commits by direction, latency and conflict frequency. Avoid path and email metric labels. Gate 5 January 2027 beta by entitlement. Require acceptance evidence before 16 March 2027 GA. Default on for all workspaces at GA while preserving explicit opt-outs. Roll back by disabling execution and ingress before removing workers, retaining pages and checkpoints.
