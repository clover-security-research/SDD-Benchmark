# Implementation Plan: Releases & Public Changelog

**Branch** `001-releases-changelog` (Spec Kit identifier, checkout detached) | **Date** 2026-12-25 | **Spec** [spec.md](spec.md)

## Summary

Build workspace releases around shared issue notes and ordered release-specific links. Freeze one edition in PostgreSQL at publication. Serve Space, RSS, email and the widget from a common visibility projection. Keep previews separate and deliver announcements through durable jobs.

## Technical Context

- **Language/Version** Python 3.12 and strict TypeScript 5.8.
- **Primary Dependencies** Django 5.2, DRF 3.18, Celery 5.5, React 19, React Router 8, MobX 6, Plane editor and PyJWT.
- **Storage** PostgreSQL, Redis, private Plane object storage and existing message broker.
- **Testing** Docker pytest unit, contract and smoke suites, Vitest package tests and browser rehearsals.
- **Target Platform** Cloud and self-managed Linux services, web, Space SSR, God mode and embedded browsers.
- **Project Type** Existing pnpm monorepo and Django service.
- **Performance Goals** Edge p95 TTFB below 200 ms for pages and 150 ms for widget entries, 95% public widget cache hits, publication and delivery start within selected minute.
- **Constraints** Current authority, embargo and immediate revocation on every read. No shared personalized output. Images limited by default to 10 MB, 30 seconds total and five redirects.
- **Scale/Scope** 500 references per batch, 50 feed releases, 20 widget entries, four partner workflows. Batch recipient processing independently of page rendering.

## Constitution Check

Before research, .specify/memory/constitution.md contains unratified template placeholders only. No active constitutional gates or violations. Apply AGENTS.md conventions.

After design, pass. Changes fit existing apps and shared packages. Use copyright headers, workspace and catalog dependency conventions, uv 0.12.21 with paired lock changes, generated migrations and migrations_lockfile.txt, translated UI with locale parity and feature unit tests. No exception required.

## Project Structure

### Documentation (this feature)

Under specs/001-releases-changelog/ see [research.md](research.md), [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md). Task generation is separate.

### Source Code (repository root)

```text
apps/api/plane/
  db/models/ and db/migrations/     release records and issue fields
  app/ and api/                     workspace views and v1 automation
  space/urls/ views/ serializer/     reader endpoints
  license/                          instance feature configuration
  utils/releases/                   proposed shared policy and rendering services
  bgtasks/ and celery.py            copy, schedule and delivery jobs
  tests/{unit,contract,smoke}/      policy, transaction and channel coverage
apps/web/
  app/routes/core.ts and app/(all)/[workspaceSlug]/   routes and settings
  components/issues/ and store/                     detail, peek and MobX
apps/space/app/                      routes.ts, SSR pages, feed and iframe
apps/admin/app/                      God mode Features
packages/{types,services,editor,blocks,i18n}/       shared contracts and UI
```

**Structure decision** Keep authorization, transactions and filtering in Django. Share typed clients and editor components across surfaces. Use Propel primitives and Plane blocks with app-local MobX state.

## Integration sequence

1. **Availability and assembly (FR-001–007, 024)** Deploy additive nullable fields and tables before enabling routes. Gate Cloud by UTC date, closed before March 8 2027, beta allowlist until April 19 then GA. Default self-managed 1.15 on with God mode opt-out. Gate jobs too. Add workspace sidebar, filtered list with numeric badges, create, collaborators and drag ordering. Bulk-fetch rows with related labels and assignees. Add Release note below description in detail and peek, preserve prior value on validation failure and mark blank substitutions “Draft from work item”.
2. **Preparation and review (FR-008–012, 015)** Reuse Plane editor uploads and paste handling. Process direct image links including GitHub, Figma exports, Drive, Confluence and approved wikis under [copy policy](research.md). Require both workspace and instance authorization for private destinations. Expose safe per-image warnings. Render the same sanitized document for review and preview. Use server-driven action availability and record history in each write transaction.
3. **Publication (FR-013–019)** Lock settings then release and relevant source rows in stable order, recheck due time, roles and review, freeze current documents, record event and fan-out intent, increment revision and commit together. Use skip-locked due scans and idempotent dispatch. Select active subscribers confirmed at publication, recheck consent and live gates before send. Suppress empty public editions. Corrections change overlays only. Archive, disablement, reactions and branding changes advance revision transactionally. Never serve old revisions. Bypass proxy and browser caching for revocable responses.
4. **Targeting (FR-020–023)** Apply [reader contract](contracts/interfaces.md) across all channels. Provide system-theme What's new panel and badge. Validate configured Intake project and create Issue and IntakeIssue atomically with requester name/email, message, release link and title “Feedback on <release> — <entry>”. Keep feedback isolated from project read permissions.
5. **Measurement (FR-025)** Emit aggregate events for distinct publishing workspaces, monthly editions per active workspace using existing activity cohort, pasted additions/all additions, written entries/all frozen entries, creation-to-publication duration, page views, feed fetches, opens of widget, reactions and successful feedback. Measure unique email opens via opaque tracking IDs over delivered emails, marking blocked or proxied opens as a limitation. Track eligible public widget hits/lookups, edge latency, schedule lag, queue age, provider acknowledgements and failures. Exclude notes, source URLs, tokens and reader PII. Alert on missed minutes or stalled outbox records.

## Deployment and recovery

Deploy readers and workers behind gates before enabling writers. Rehearse [validation](quickstart.md) before beta and GA. On rollback disable distribution and pause dispatch before reverting code. Retain additive schema, identities and receipts. Reconcile overdue schedules and ambiguous deliveries before resuming, without replaying completed announcements.
