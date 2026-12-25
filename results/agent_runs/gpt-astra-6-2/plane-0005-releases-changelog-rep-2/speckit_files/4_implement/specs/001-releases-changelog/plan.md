# Implementation Plan: Releases & Public Changelog

**Feature** `001-releases-changelog` · **Date** 2026-12-25 · **Input** [Feature specification](spec.md). The checkout is detached.

## Summary

Build the release in the workspace, keep its editable notes on the work items, and publish one immutable edition. Space pages, RSS, subscriber mail and the widget derive their content from the same edition and visibility policy. A stable entry ID connects reactions, read receipts and feedback to the announcement through version corrections.

## Technical Context

| Area | Implementation |
| --- | --- |
| Runtime | Python 3.12, Django 5.2, DRF, Celery 5.5 and beat. Node 22.22+, pnpm 11, strict TypeScript, React Router and MobX in the existing monorepo. |
| Persistence | PostgreSQL owns authorization, state, edition identity and deliveries. Plane object storage holds private image bytes. Redis/Valkey caches derived projections. |
| Platform | Web for authors, Space SSR for hosted readers and a Space-hosted JavaScript loader for third-party sites. Instance controls belong in Admin. |
| Scale and performance | One single-language changelog per workspace. Batch up to 500 references. Select the latest 50 eligible RSS releases or 20 eligible widget entries after filtering. Target edge p95 below 200 ms for page TTFB and 150 ms for entries, with at least 95% widget-entry cache hits. |
| Tests | Django pytest unit, contract and smoke suites with PostgreSQL, storage, broker and cache in Docker. Verify UI entry points, SSR, embeds and successive identities in browser rehearsals. |

## Constitution Check

Before research, the checked-in constitution contains template placeholders and has no ratified gates. The repository guide applies. After design, the planned Django migrations, unit tests, workspace packages, locale parity, published Propel primitives and app-local MobX stores fit those rules. Generate migrations with the pinned uv environment and commit the generated migration lockfile. Include copyright headers in new Python and TypeScript files. No exceptions required.

## Project Structure

| Repository path | Responsibility |
| --- | --- |
| `apps/api/plane/db/models`, `db/migrations` under the same Plane package | Issue note, workspace releases, editions, reader data, activity and delivery records. |
| `apps/api/plane/app`, `apps/api/plane/api`, `apps/api/plane/space` | Session editing, v1 automation and public reader adapters. Introduce shared release services within `apps/api/plane` for mutations, snapshot creation, projection and permission checks. |
| `apps/api/plane/bgtasks`, `apps/api/plane/celery.py` | Image staging, due scan, delivery and recovery. |
| `apps/web/app/routes`, `apps/web/components/issues`, `apps/web/store` | Workspace navigation, list and editor, shared detail/peek note control, settings and review activity. |
| `apps/space/app/routes.ts`, `apps/space/public`, `apps/space/store` | SSR changelog and permalink, RSS resource route, embed loader and panel state. Respect the configured Space basename. |
| `apps/admin`, `apps/api/plane/license` | Self-managed instance switch and configuration API. |
| `packages/types`, `packages/services`, `packages/i18n` | Typed DTOs, API clients and locale keys. Use existing editor and blocks packages for composition. |
| `apps/api/plane/tests` | Permission matrix, domain units, API contracts, concurrent publication and channel smoke coverage. |

### Implementation sequence

1. **Assembly and authoring (FR-001–012, FR-031–032).** Add workspace-scoped schema, permission services and v1 adapters. Build list filters and numeric sorting, picker and paste, ownership controls, editorial layout and issue detail/peek. Stage images on authoring changes and expose per-image results.
2. **Review and launch (FR-013–018).** Implement the locked state machine and attribution. A due scan every minute claims scheduled rows with skip-locked semantics. Compare the content revision before committing staged output. Resolve unfinished images as omitted with editor diagnostics at cutoff. Serialize shared note edits with publication using a consistent lock order or revision check with retry. Write publication activity, edition and outbox in one commit. Dispatch after commit and sweep undelivered rows on restart.
3. **Distribution (FR-019–030, FR-033–034).** Implement the common projector and guarded asset route before exposing the Space surfaces. Add branded routes, opt-in mail, embed/identity, read receipts, reactions and Intake feedback. Ship customer Node and Python examples with the admin embed instructions. Exercise corrections, withdrawal of distribution, key rotation and archive against warm caches.
4. **Rollout and measurement (FR-035–036).** Gate all write/read adapters and background launches by deployment mode. Cloud allows selected workspaces from 2027-03-08 and all from 2027-04-19. Self-managed 1.15 defaults on with an instance-admin override. Separately require distribution enablement for customer surfaces and announcements. Turning distribution off withdraws reader access and suppresses outstanding external announcements. Instrument distinct publishing workspaces, monthly releases per active workspace, paste batches, handwritten share at freeze and creation-to-launch duration. Count page views, RSS fetches, widget opens, observable email opens, reaction changes and feedback at their respective entry points. Record timings and hits at the delivery edge. Keep notes, reader emails, tokens and private URLs out of telemetry.

### Design artifacts

[Research decisions](research.md) · [Data model and state machine](data-model.md) · [Authoring API](contracts/authoring.md) · [Reader and delivery contracts](contracts/distribution.md) · [Quickstart and acceptance rehearsal](quickstart.md)
