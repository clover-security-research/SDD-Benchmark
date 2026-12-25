# Implementation Plan: Releases & Public Changelog

**Branch** `001-releases-changelog` (Spec Kit identifier, detached checkout) | **Date** 2026-12-25 | **Spec** [spec.md](spec.md)

**Input** [PRJ-2214 revision 6](spec.md)

## Summary

Build workspace release authoring in Web, with shared Issue notes and a Django publication transaction that freezes an edition once. Space serves the archive, RSS and embedded reader. Filter the edition before computing any reader-visible data. Deliver announcements from committed events.

## Technical Context

- **Language/Version** Python 3.12, strict TypeScript 5.8, React 19.
- **Primary dependencies** Django 5.2, DRF, Celery 5.5 and Beat, React Router SSR, MobX, Plane editor, Propel and Blocks. Add Pillow as described in [research](research.md).
- **Storage** PostgreSQL for records and outbox, private Plane object storage for media, Redis for reusable projections, existing broker for jobs.
- **Testing** Docker pytest with PostgreSQL transaction tests, catalog Vitest following apps/live, browser rehearsals and edge load checks.
- **Target platform** Cloud and self-managed Linux services, desktop/mobile browsers, customer sites and RSS clients.
- **Project type** Existing pnpm monorepo with Django API and three affected browser apps.
- **Performance goals** Within-minute scheduled visibility and dispatch, edge p95 TTFB below 200 ms for pages and 150 ms for widget reads, reusable public widget cache hits ≥95%.
- **Constraints** No early visibility, cross-reader reuse of private data or duplicate announcements. Preserve existing project access boundaries.
- **Scale/scope** One changelog per workspace, 500 inputs per paste, 2,000 visible characters per authored note, 50 releases per feed and 20 entries per widget.

## Constitution Check

**Before research — pass.** The constitution is an unratified placeholder with no substantive gates. Apply AGENTS.md conventions for dependencies, migrations, code style, translations and unit tests.

**After design — pass.** Existing services own the feature. Generate db migrations and lockfile together with uv, pin Pillow in pyproject.toml and uv.lock, use workspace:* internally and catalog: externally. Include copyright headers, typed errors, translated UI keys through the translate skill and locale parity checks. [Validation](quickstart.md) covers permissions, concurrency and performance. No exceptions required.

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-changelog/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── releases.md
│   └── changelog.md
└── quickstart.md
```

### Source Code (repository root)

```text
apps/api/plane/
  db/models/ and db/migrations/       workspace records, Issue fields
  app/ and api/                       workspace and v1 adapters
  releases/                           new shared policies, commands, rendering
  space/ and license/                 reader and instance adapters
  celery.py and bgtasks/              due sweep, media, dispatch
  tests/                              unit, API and transaction coverage
apps/web/
  app/routes/core.ts                  workspace routes
  components/workspace/sidebar/       Releases navigation
  components/ and store/              work item, release and settings UI
apps/admin/                           instance settings and store
apps/space/
  app/routes.ts and app/              SSR pages, feed resource, iframe
  components/ and store/              reader panel and identity lifecycle
packages/
  types/ and services/                shared DTOs and clients
  editor/ and i18n/                   rich text integration and UI strings
```

**Structure decision** Keep transitions and visibility in Django. Register models with the existing db app. Use app-local MobX stores and shared typed clients. Keep Space base-path handling in route helpers.

## Implementation sequence

1. **Foundation and assembly (FR-01–06).** Deploy additive nullable Issue fields, workspace tables and indexes first. Resolve Cloud beta membership from server-managed workspace IDs starting March 8, 2027 UTC and all Cloud from April 19 UTC. Default self-managed 1.15 on with an instance admin switch. Apply gates to navigation, all adapters, assets and jobs. Implement [workspace commands](contracts/releases.md) and filtered lists before opening access.
2. **Authoring (FR-07–12).** Connect detail and peek below description, searchable text, bulk row hydration, keyboard and drag ordering, image staging and activity. Render previews through the same sanitizer and ordering rules as publication.
3. **Launch (FR-13–18).** Implement [state and locking rules](data-model.md), audit timeline, timezone picker, review and scheduler. Deploy consumers before enabling producers. Monitor oldest due row and dispatch lag, alert before the minute expires.
4. **Distribution (FR-19–27).** Add branding, audience and Intake settings, [Space surfaces and embed](contracts/changelog.md), subscription mail, read state and interactions. Enable only after validating session isolation, alias invalidation and consent.
5. **Rollout (FR-28).** Emit scoped events for first publication, paste inputs accepted, placement source, authored/total frozen entries, creation-to-launch duration, page views, feed fetches, widget opens, dispatches, unique opens, reactions and successful feedback. Aggregate distinct publishing workspaces, monthly releases per active workspace using Plane activity cohorts, paste share of additions and unique opens per dispatched email. Record edge TTFB histograms and reusable widget hits/requests separately from private traffic. Exclude notes, addresses, tokens and audience names. Gate beta and GA on [rehearsals](quickstart.md). Roll back via disable, cancel schedules, invalidate caches and retain records. Restore compatible readers/workers before reactivation, without replaying suppressed events.
