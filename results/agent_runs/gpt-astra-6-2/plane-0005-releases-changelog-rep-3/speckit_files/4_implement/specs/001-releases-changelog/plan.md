# Implementation Plan: Releases & Public Changelog

**Feature** `001-releases-changelog` · **Date** 2026-12-26 · **Input** [Feature specification](spec.md) · **Checkout** detached HEAD

## Summary

Release managers assemble known work across projects in a workspace draft. Contributors and invited editors maintain one note per work item until publication. A single transactional publish operation captures the final content, ordering, images and targeting. Space, RSS, the widget and subscriber mail render authorized projections of that snapshot.

## Technical context

| Area | Design baseline |
| --- | --- |
| Runtime and frameworks | Python 3.12, Django 5.2.17, DRF 3.18.3, Celery 5.5.3; strict TypeScript, React Router, React, MobX, pnpm 11.10.0 and Node 22.22+. Linux Cloud and self-managed installations, modern browsers and customer embeds. |
| Persistence and integration | PostgreSQL as authority; Valkey/Redis for derived payloads; existing workers/beat, private S3-compatible FileAsset storage, instance mail and workspace webhooks. Use shared Plane types, services, editor, Propel primitives and Blocks composites. |
| Tests and tooling | Django pytest unit, contract and smoke tests in Docker; frontend typegen, type checks, lint, formatting and browser validation. Add unit coverage for permissions, rendering, transitions, claims, ordering and delivery invariants. Use uv 0.12.21 for Python dependency pins and generated migrations/lockfile. |
| Limits | 500 paste inputs, 2,000 visible note characters, 40-character version, 10 MB default image, 30 seconds total and five redirects, 50 RSS releases, 20 widget entries, 48-hour consent links, assertions up to 24 hours. |
| Service objectives | Within-minute publication under healthy worker load, p95 edge TTFB below 200 ms for pages and widget entries below 150 ms; ≥95% eligible widget entry cache hits with zero unauthorized bytes. Time the 46-item, five-project assembly against five minutes. |

## Constitution check

**Before research — pass.** The checked-in constitution contains unratified template placeholders. It supplies no project-specific gates. The repository development guide governs stack, tests, migration generation, localization parity and copyright.

**After design — pass.** The design extends existing apps, credential types and storage. Plan feature unit tests alongside each domain change, generate migrations with `uv run python manage.py makemigrations db -n releases_changelog` and commit the generated migrations lockfile. Use workspace/catalog dependencies, copyright headers, existing translation workflow and locale parity checks for UI strings. No constitutional exception is required.

## Project structure

| Repository path | Planned responsibility |
| --- | --- |
| apps/api/plane/db/ | Issue note, releases, review, snapshot, reader and delivery models; schema migrations and database constraints. |
| apps/api/plane/app/, apps/api/plane/api/, apps/api/plane/space/ | Session editorial views, API-key automation and public/reader APIs. Share permission, mutation and projection code across thin adapters in a release domain module under apps/api/plane/. |
| apps/api/plane/bgtasks/, apps/api/plane/celery.py | Due scan, image processing, fan-out, mail and workspace webhook dispatch. |
| apps/web/app/, apps/web/components/, apps/web/store/ | Workspace sidebar and list, editor, review/history, workspace settings, shared work-item note in detail and peek. |
| apps/space/app/, apps/space/components/, apps/space/store/, apps/proxy/ | Branded SSR list/detail, feed resource route, widget iframe and loader, subscription actions, both proxy variants. |
| apps/admin/, apps/api/plane/license/ | Instance Features control and configuration; expose effective rollout state. |
| packages/types/, packages/services/, packages/editor/, packages/i18n/ | Shared request/response types and clients, editor integration and translated UI keys. |
| apps/api/plane/tests/ | Unit invariants, DRF contract matrix, worker concurrency, isolated end-to-end smoke scenarios. |

Planning artifacts in this feature directory are [research.md](research.md), [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md).

## Delivery sequence and integration boundaries

1. **Workspace assembly and authoring (FR-001–012, FR-031–032).** Land additive schema, capability checks and shared command handlers first. Fetch exact paste matches in sets, insert unique placements in one transaction and keep unresolved inputs editable. Bind row writes to release and placement. Use one note editor in both issue surfaces. Derive default grouping by first configured label match until an editor moves the item. Render suggestions without writing them back. Add workspace filters, manual ordering, settings and activity views before connecting automation.
2. **Safe image copies (FR-012).** Upload, clipboard and provider link flows converge on one private ingestion job. Support GitHub, Figma exports, Drive, Confluence and approved wikis; normalize supported share/export formats, validate each hop including normalized destinations, enforce an instance-authorized host/range intersection, strip upstream credentials on redirects and cap total elapsed time and bytes. Decode, bound pixel dimensions, strip metadata and re-encode safe raster files. Store only placeholders until ready. Configure proxy, upload and worker limits consistently: shipped env/Compose defaults currently set 5 MiB. Introduce an explicit release-image default and migration/configuration precedence preserving administrator overrides. Serve authorized copies through a visibility-checking gateway backed by private storage.
3. **Review and timed publication (FR-013–018).** Present the rendered revision for review. Validate time zone round trips and ambiguous offsets server-side. Use row locks, a schedule generation, and database time to prevent early or canceled publication. Worker and immediate requests share one idempotent command. Claim due rows in bounded batches with skip-locked semantics, check authorizer and approval policy, publish and enqueue durable intents. Recover undispatched intents after worker restart; monitor overdue rows. Corrections rebuild from the previous snapshot, retain entry IDs and links and invalidate all serving generations.
4. **Space delivery and consent (FR-019–023).** Make one workspace enablement decision on each reader request, asset access and delivery. A disabled changelog cannot publish externally. Project visibility on the server before deriving headings, counts, snippets, social metadata, attachments or feed HTML. Keep preview/live editors separate from durable publication data. Serve public content from revision-keyed cached payloads only after checking authoritative availability/current generation; bypass stale CDN/browser caching for governed URLs. Set no-store on personalized HTML, widget responses and previews. Apply generation changes in the publish/correct/archive/disable transaction. Subscription fan-out uses captured public content with per-subscriber unsubscribe links.
5. **Widget and targeted feedback (FR-024–030).** Deliver workspace-specific embed snippet, backend identity examples, key regeneration, read/reaction state and Intake handoff. Validate the current widget key even for anonymous or conditional requests. Compose eligible public payload fragments with private overlays only after authorization. Include a generation for visible reaction aggregates. Customer identity and workspace editorial preview are separate authorization paths.
6. **Measurement and availability (FR-033–034).** Emit publication counts grouped by workspace/month, distinct publishing workspaces, paste usage and resolution counts, written-note share at snapshot, and draft-to-publication duration. Count page views, feed fetches, widget opens, reactions and linked Intake feedback. Measure email opens via a per-delivery opaque pixel and report unique observed opens over accepted deliveries. Record edge latency and entry-cache lookups/hits by surface and reader class, with a separate overall hit ratio including misses. Keep raw emails, assertions, note content and audience keys out of metrics. Stage Cloud beta eligibility for selected workspaces on 2027-03-08 and all Cloud on 2027-04-19. Enable self-managed by default with release 1.15 and expose the instance-admin switch. Gate navigation, app and v1 writes, readers, assets and background work consistently. Disablement stops serving and delivery while retaining data; cancel pending schedules with an audit record to avoid surprise announcements on re-enable.

## Validation gates

Use [the validation guide](quickstart.md) to exercise Stories 1–5, replay and cancellation, cache isolation, rollout controls and edge budgets. Verify both CE and all-in-one proxy configurations preserve the public paths. Validate ambiguous email handoff with the configured relay before claiming exactly-once delivery. Rollout requires the SC-001 through SC-007 outcomes under representative load.
