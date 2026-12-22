# Implementation Plan — Releases & Public Changelog

**Feature** — `001-releases-public-changelog`  
**Date** — 2026-12-08  
**Input** — [Feature specification](spec.md)

## Summary

Extend Plane with workspace releases that assemble work across projects, let contributors write shared release notes, and support review and embargoed publication. Django owns release permissions, lifecycle, immutable publication content, audience filtering, and dispatch. Web hosts authoring and settings. Space hosts the public changelog, previews, feed, and embedded widget.

## Technical Context

| Topic | Approach |
|---|---|
| Language | Python 3.12 and strict TypeScript on repository-pinned Node and pnpm |
| Dependencies | Django REST Framework, Celery and Celery Beat, React Router, MobX, Plane editor and Propel primitives |
| Storage | PostgreSQL for releases and durable dispatch, Redis for public response caching, existing object storage for private image assets |
| Testing | Django/pytest unit and integration tests in the Docker test stack, frontend unit tests using existing Vitest conventions, and browser validation against Web and Space |
| Platform | Plane Cloud and self-managed Linux deployments, desktop and mobile browsers, embedded cross-origin widget |
| Performance | 46-item assembly below five minutes, publication within the selected minute, p95 edge page TTFB below 200 ms, p95 widget response below 150 ms, public widget cache hit ratio at least 95% |
| Bounds | 500 inputs per paste, 2,000 visible characters per work-item note, 50 RSS releases, 20 visible widget entries, 10 MB and 30 seconds per image by default, up to five authorized redirects |
| Scope | Workspace releases and one changelog per workspace, release-scoped work-item projection, internal activity, public and identified delivery, subscription, feedback, automation and reporting |

## Constitution Check

The constitution is an unfilled template and defines no concrete gates. Before research, repository conventions require existing app boundaries, shared types and primitives, unit tests, generated Django migrations with the migration lockfile, and translation parity. After design, each workstream uses existing applications and follows those conventions. The outbox and access checks belong in Django. No new application or constitution exception is required.

## Project Structure

| Path | Planned ownership |
|---|---|
| `apps/api/plane/db/models`, `apps/api/plane/db/migrations` | Release, settings, publication, widget interaction and dispatch records. Generate migrations and lockfile with Django. |
| `apps/api/plane/app`, `apps/api/plane/api`, `apps/api/plane/space` | Session-based release API, token-based automation, and Space delivery endpoints. Share domain logic across entry points. |
| `apps/api/plane/bgtasks`, `apps/api/plane/analytics` | Image preparation, due publication, notification dispatch and reporting |
| `apps/web/app/routes/core.ts`, `apps/web/components`, `apps/web/services`, `apps/web/store` | Workspace navigation, release editor, work-item detail/peek field and settings |
| `apps/space/app/routes.ts`, `apps/space/components`, `apps/space/store` | Changelog list and detail, preview surfaces, embedded widget |
| `apps/admin`, `apps/api/plane/license` | Self-managed instance switch and authorized internal source settings |
| `packages/types`, `packages/editor`, `packages/blocks`, `packages/i18n` | Shared types, rich-text field reuse, existing interaction patterns and localized UI labels |
| `apps/api/plane/tests` | Access, lifecycle, visibility, delivery and integration regression coverage |

## Implementation Design

1. **Authoring and automation (FR-001–011, FR-031–032).** Add workspace list and filters, shared editor permission checks, role and ownership actions, bulk resolver and deterministic placement. Use the release-specific projection for attached rows, with issue-write access narrowly scoped to the Release note and both activity streams. Apply the same domain service to automation.
2. **Review and publication (FR-012–018, FR-032, FR-034).** Add approval settings, review actions, audited edits, named-zone scheduling and image preparation. Serialize schedule changes and publication per release. Commit snapshot, public generation, audit and outbox as one operation. Use existing workers and measure due-queue lag.
3. **Space and delivery (FR-006–007, FR-018–023).** Implement public projections, stable feed IDs and version aliases. Gate preview through existing Plane authentication, apply entitlement checks to assets and validate cross-reader isolation. Use confirmation and unsubscribe links and enqueue subscriber delivery only for public content.
4. **Widget and feedback (FR-024–030).** Add embed and assertion verification, generation-based invalidation, audience projection, per-reader status and reactions. Wire identified feedback to existing Intake creation with validated workspace project selection.
5. **Rollout and measurement (FR-033–035).** Test Cloud beta and GA boundaries and self-managed defaults. Instrument all specified metrics and validate delivery edge targets with representative public traffic. Use the design-partner pilot to measure workflow completion.

## Design Artifacts

- [Research decisions](research.md)
- [Data model and lifecycle](data-model.md)
- [Interface contracts](contracts/interfaces.md)
- [Validation quickstart](quickstart.md)
