# Implementation Plan: Git-Backed Collections

**Feature** `001-git-backed-collections` · **Checkout** detached HEAD · **Date** 2026-12-23 · [Specification](spec.md)

## Summary

Link one collection to one HTTPS branch and folder. PostgreSQL owns identity, ordering and recovery. Workers translate immutable Git trees into ordinary Outline document operations and publish eligible Outline edits as Git commits. Git authors receive credit through document activity, while the link supplies tightly scoped authority.

## Technical context

Use this checkout’s strict TypeScript, package.json Node engines and Yarn 4.18.0. The responsive client uses React 19, MobX, styled-components and Vite. Koa 3 serves RPC, Sequelize 6 persists state, Bull 4 and Redis dispatch work, and ProseMirror/Yjs carry live document changes. Attachment bytes use the configured Outline storage backend. Add native Git and trusted CA roots to the worker runtime. Keep GitHub, GitLab, Gitea and Other on the same transport. Deploy to cloud and self-hosted instances.

Target delivery within 60 seconds in healthy steady state and median push-to-visible latency below 15 seconds. Measure full imports separately. Stream and bound reads and temporary disk use. Limit concurrent links per worker and serialize mutations within a link. Collocate Vitest tests with the affected modules.

## Constitution check

Before research, the checked-in constitution contains template placeholders and no ratified gates. Apply the supplied repository instructions and feature acceptance criteria. After design, the proposed contracts enforce collection policies at every entry point, preserve collaborative state and canonical IDs, isolate secrets, and use transactional scheduling and recoverable work. Both reviews pass without exceptions.

## Project structure

| Area | Implementation boundary |
| --- | --- |
| server/models, server/migrations | Link, mapping, run, pending edits and conflicts with tenant constraints, supported by additive Sequelize migrations |
| server/routes/api, server/policies, server/presenters | Validated RPC, provider ingress, secret projection and collection-scoped abilities |
| server/commands, server/models/helpers | Git transport, OKF conversion, attachment copying and transactional document changes |
| server/queues/tasks, server/queues/processors | Import, delivery ordering, outbound coalescing, audit and restart recovery |
| server/collaboration | Recheck mapped-document write policy on active sessions and broadcast changes using existing collaboration integration |
| shared/types, app/stores, app/scenes/{Collection,Document,Shared,Settings} | Feature preference, typed responses, management, badge, conflict notice, public view and import progress |
| Dockerfile | Make Git available in the runtime image |

Phase 0 decisions are in [research.md](research.md). Phase 1 defines the [data model](data-model.md), [product contract](contracts/product.md), [transport contract](contracts/transport.md) and [validation guide](quickstart.md).

## Implementation sequence

1. Introduce additive schema, preference and scoped delegation. Bind setup to canonical collection IDs and test the exact target branch/direction before enabling the link. Save and enqueue the import transactionally. Expose its progress in Settings → Import as well as the panel.
2. Enumerate Markdown at the immutable head and prepare a complete resource/path identity table before modifying pages. Validate claims across changed and unchanged files. Materialize folder parents top-down, reuse a synthetic parent when its index arrives, and process renames before archiving obsolete mappings. Leave unrelated pages alone. Stage same-revision relative images and copy absolute images through the existing attachment pipeline with separate unauthenticated egress. Commit stable attachment redirects with the content.
3. Apply provider and generic deliveries through the same reconciler. Resolve each file’s final touching commit including deletions. Match the author by exact case-insensitive workspace email. Persist provenance alongside the ordinary actor for revision, activity and notification rendering. Use documentCreator, documentUpdater and documentMover semantics. Lock the document through read/apply/save, normalize trailing nodes, apply to existing Yjs state and publish the existing API update after commit. Archive mapped removals with context and preserve history.
4. Capture eligible publish, content and hierarchy events durably. Compute destination paths from current ancestry and move descendant mappings when a parent moves. Serialize OKF using the canonical resource URL. Compare source and destination blobs against recorded bases, preserve both sides on divergence, and advance remote refs conditionally. Recover prepared writes before retrying. Suppress feedback by run and commit identity.
5. Deliver manager controls, reader and share projections, offboarding behavior, audit and aggregate metrics. Exercise all stories with the validation guide. Roll out internally on GitHub, enable the January 5 design-partner beta via gitSync, then target March 16, 2027 for Outline 1.14 cloud and self-hosted GA. At GA default existing and new teams on while honoring explicit opt-outs.
