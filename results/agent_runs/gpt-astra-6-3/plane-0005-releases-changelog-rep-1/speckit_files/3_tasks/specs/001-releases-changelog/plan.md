# Implementation Plan: Releases & Public Changelog

**Branch** `001-releases-changelog` (detached checkout) | **Date** 2026-12-24 | [Specification](spec.md)

## Summary

Build workspace release management in Web and publish an immutable, audience-filtered edition through Space, RSS, email and an embedded widget. Django owns permissions, transitions and rendering. Prepare media ahead of launch and commit publication and delivery intents together. See [research](research.md) for decisions and alternatives.

## Technical Context

- **Languages** Python 3.12 and strict TypeScript 5.8.3
- **Dependencies** Django 5.2.17, DRF, Celery 5.5.3, React 19.2.8, React Router, MobX, Plane editor, Propel and Blocks
- **Storage** PostgreSQL for authoritative state, Redis for public fragments, RabbitMQ for workers and private Plane object storage for media
- **Testing** Docker pytest with PostgreSQL concurrency tests, Vitest in shared packages and browser walkthroughs
- **Platform and type** Plane cloud and self-managed Linux services, browser apps and cross-origin embed
- **Performance** Edge p95 TTFB under 200 ms for Space and widget retrieval under 150 ms, 95% widget cache hit target, publication within the selected minute under normal operation
- **Scope** One language and changelog per workspace, 500 paste inputs, 2,000 visible characters per note, latest 50 public feed releases and 20 eligible widget items. Preserve embargo and immediate revocation across every channel.

## Constitution Check

Before research — Pass. The constitution contains unratified placeholders only. Apply AGENTS.md for repository conventions, unit tests, dependencies, migrations and translations.

After design — Pass. The design uses existing applications and shared packages. Generate db migrations with uv run python manage.py makemigrations db -n releases_changelog and commit the generated migrations_lockfile.txt. Pin any new Python dependency in pyproject.toml and uv.lock using the required uv version. Use workspace:* and catalog: for JS dependencies, copyright headers on new source files, the translate workflow and synchronized locale keys for UI strings. User-authored content remains single-language.

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-changelog/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/management.md
  contracts/delivery.md
  quickstart.md
```

### Source code (repository root, planned integration points)

```text
apps/api/plane/
  db/models/  db/migrations/  releases/ (new shared domain services)
  app/  api/  space/  license/api/ (HTTP boundaries)
  celery.py  bgtasks/  utils/  tests/
apps/web/
  app/routes/core.ts  components/workspace/sidebar/  components/issues/
  components/releases/  store/
apps/admin/app/routes.ts
apps/space/
  app/routes.ts  components/  store/  public/
packages/
  types/  services/  editor/  i18n/src/locales/
```

**Structure decision** — Keep serializers thin and call the same services from workers and HTTP. Put typed API clients and editor normalization in shared packages with Vitest coverage. Keep observable state per app. Use Propel primitives and Blocks subpath imports.

## Design sequence

1. **Access and assembly (FR-001–007)**. Ship additive schema and server gates first. Connect God mode Features, Web sidebar, filters, participant controls, paste results and ordered editor. Mount the same note editor beneath DescriptionInput in issue-detail/main-content and peek-overview/issue-detail. Use revision checks to surface concurrent edits without discarding local text.
2. **Launch (FR-008–015)**. Introduce private media preparation, activity and transition services, then the due scanner and outbox described in [data model](data-model.md). Index due rows and batch workers with skip-locked claims. Recheck every due row under lock. Refresh Web stores after mutations and invalidate reader projections on commit.
3. **Delivery (FR-016–023)**. Implement [management](contracts/management.md) and [delivery](contracts/delivery.md) contracts. Route Space changelog before the generic project route. Reuse one visibility query and renderer across channels. Precompute ordered public entry IDs and public fragments, batch load counts, and use indexed audience joins for identified readers.
4. **Measurement and release (FR-024)**. Record workspace publication events, monthly release counts divided by distinct active workspaces (workspace activity in month), paste additions/all additions, handwritten entries/all published entries and creation-to-actual duration. Count page views, feed requests, opens of widget, reactions and successful Intake requests per widget open. Measure unique mail opens via opaque pixel IDs over delivered messages, report blocking/proxy bias. Exclude previews, addresses, notes and tokens from analytics. Capture edge latency histograms and public fragment hits/lookups. Validate [quickstart](quickstart.md) before each rollout cohort.

Cloud gates open to beta on 2027-03-08 and all on 2027-04-19. Default self-managed 1.15 on. Deploy migration before workers and routes. Keep public delivery opt-in. Roll back by disabling gates, pausing workers for affected workspaces and retaining data and pending intents. Reconcile delivery status before explicit resume.
