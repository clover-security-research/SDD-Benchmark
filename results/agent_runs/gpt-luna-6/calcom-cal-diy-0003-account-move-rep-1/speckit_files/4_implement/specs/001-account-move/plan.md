# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

## Summary

Build a versioned, portable account bundle and a dedicated import/export feature package. The package owns bundle validation, source adapters, durable artifact lifecycle, import planning, idempotent writes, and per-item reporting. Next.js routes handle multipart uploads and downloads; authenticated tRPC procedures provide previews, status, retry, and admin operations; existing signup guards and `UserCreationService` handle new-account creation. Persist operation metadata in Prisma and bundle artifacts in private durable storage. Import bookings through an explicit side-effect-free persistence path so normal booking notifications, webhooks, and calendar creation do not run.

## Technical Context

**Language/Version**: TypeScript (strict mode), Node.js runtime, repository Yarn 4.12.0

**Primary Dependencies**: Next.js App Router, tRPC, Prisma, PostgreSQL, Zod, Trigger.dev task patterns already used by the repository. No archive package is currently present; implementation requires a reviewed streaming ZIP writer/reader dependency before adding it.

**Storage**: PostgreSQL for export/import metadata, durable step outcomes, and source-to-destination mappings. Bundle bytes use a private artifact-store adapter backed initially by a durable, access-controlled mounted volume; deployments with multiple app replicas must mount shared storage. Do not place 200 MB bundle bytes in JSON or base64 Prisma fields. Encrypt retained artifacts with a dedicated application key and remove them through expiration cleanup.

**Testing**: Vitest unit and integration tests, existing Prisma test setup, and focused Playwright coverage for user flows. Run the repository type-check and Biome checks before implementation is considered ready.

**Target Platform**: Cal.diy self-hosted and hosted web instances running the existing Next.js application with PostgreSQL and configured persistent private storage.

**Project Type**: Yarn/Turbo monorepo web application with shared feature packages, tRPC APIs, Next.js UI/routes, and Prisma persistence.

**Performance Goals**: Accept configured bundle sizes up to 200 MB; avoid buffering the full bundle in application memory; handle 31 admin submissions in one workflow with independently visible outcomes; meet the spec's under-10-minute move target for supported account sizes.

**Constraints**: Bundle generation/import and image copying must be bounded by configured byte, archive-entry, expanded-size, and time limits. Remote URL retrieval must resist SSRF and revalidate redirects. Import writes are resumable and idempotent by stable source keys. Credentials and API keys never appear in API responses, previews, reports, or logs. Do not use ordinary booking creation handlers for imported bookings. New schema changes require a migration and generated Prisma client; adding the ZIP dependency follows repository dependency approval rules.

**Scale/Scope**: One account per bundle; one active seven-day export per user; import sources retained for 30 days; bulk admin workflow covers at least 31 accounts. Supported data is limited to the sections in the specification; this is a one-time move, not synchronization.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` is the untouched Spec Kit placeholder, so it defines no usable project principles or gates. The following repository guide gates apply instead:

| Gate | Result | Basis |
|---|---|---|
| Type-safe TypeScript and direct source imports | PASS | Feature package and tRPC/UI adapters follow current repository conventions. |
| Prisma `select` and secret-field protection | PASS | Export uses an explicit field allow-list; never return `Credential.key` or credential ciphertext through API reads. |
| Business logic in services; persistence in repositories | PASS | Import/export orchestration belongs in `packages/features/account-move/services`; Prisma access belongs in repositories. |
| Authorization in route/page or protected procedure | PASS | Enforce feature availability and ownership/admin role in server entry points; UI visibility is supplemental. |
| Schema migration and generated-client workflow | REQUIRED | Durable export/import lifecycles require new persistence models and a migration. |
| Dependency approval | REQUIRED | A streaming ZIP implementation is needed; no ZIP library is currently in the dependency tree. |
| UI translations and focused changes | REQUIRED | Add English translation keys and split implementation into reviewable slices under repository PR limits. |

No design-level constitution violation is identified. Re-check gates after Phase 1; do not treat the placeholder constitution as approval to invent governance principles.

## Project Structure

### Documentation (this feature)

```text
specs/001-account-move/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── bundle-format.md
│   └── account-move-api.md
└── tasks.md              # Phase 2 output; not created in this step
```

### Source Code (repository root)

```text
packages/features/account-move/
├── adapters/              # Cal.com API v2 and Cal.diy bundle input
├── format/                # Versioned manifest, section schemas, ZIP validation
├── repositories/          # Artifact metadata, import state, step/item outcomes
├── services/              # Export, preview, apply, retry, cleanup orchestration
└── tasker/                # Durable export/import work using existing task patterns

packages/prisma/
├── schema.prisma          # AccountMoveExport, AccountMoveImport, batch/item records
└── migrations/            # Lifecycle and idempotency tables/indexes

packages/trpc/server/routers/viewer/
├── accountMove/           # Owner-scoped preview/status/retry/export procedures
└── admin/accountMove/     # Admin-only bulk submission and instance-wide reporting

apps/web/app/api/account-move/
├── exports/               # Authenticated bundle download and public token retrieval
└── imports/               # Multipart upload and bounded remote-source preparation

apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/account-move/
apps/web/app/(use-page-wrapper)/admin/account-move/
apps/web/app/(use-page-wrapper)/signup/import/
apps/web/modules/account-move/
packages/i18n/locales/en/common.json
```

Focused unit/integration tests should sit beside the feature service/repository files; browser-flow coverage belongs in the existing Playwright tree.

**Structure Decision**: Extend the existing monorepo with a focused `packages/features/account-move` domain package. Keep binary transfer in Next route handlers because large multipart bodies and file streams do not belong in JSON tRPC payloads. Use tRPC for typed application operations and existing Next signup mechanisms for account creation. Admin authorization must use the established admin procedure. Keep the Cal.com source adapter separate from the native bundle importer so both normalize into the same internal bundle model.

## Design Decisions

1. **Versioned ZIP bundle**: use a manifest plus allow-listed JSON sections and media entries. Reject unsupported versions, unsafe paths, duplicate entry names, excessive expanded bytes, or excessive entry counts before applying any data.
2. **Durable artifact lifecycle**: keep database metadata and private encrypted files separate. Rotate/hash unguessable public export tokens; expiry, replacement, and deletion revoke access immediately. Store uploaded or retrieved import sources for 30 days.
3. **Resumable import executor**: persist a batch, one import record per account, and item/step outcomes. Apply independently retryable sections in dependency order (profile/media, schedules/availability, event types/translations, credentials/calendars, bookings/references, disabled webhooks). Use unique source keys to update prior imported rows on retry.
4. **Safe booking preservation**: write whitelisted booking fields and dependent attendees, answers, and saved references using the import repository/transaction path. Preserve `uid` when no conflicting destination record exists. Never call standard booking creation, notification, webhook, or calendar-event creation workflows. If a `uid` belongs to an unrelated destination booking, preserve the existing record and report a conflict rather than overwriting it.
5. **Credentials and external sources**: decrypt source credentials only inside trusted server processing, validate compatible app identifiers, and encrypt accepted secrets with destination-instance keys through the credential service. Exclude unsupported or incompatible apps with actionable reconnect warnings. Keep Cal.com API keys request-scoped and discard them as soon as conversion ends.
6. **Email verification evidence**: a self-editable manifest flag is insufficient. Native source exports carry a server-signed verification claim; the destination verifies it against the source instance's HTTPS-published public signing key and otherwise uses normal email confirmation. Never import source role/locked state into an existing self-service account. Admin-created accounts may receive supported role/locked claims only from a valid signed source bundle.
7. **Feature access**: add an `account-move` global feature flag, disabled by default, and check it server-side for all transfer operations. Sign-up by import also uses the existing `disable-signup` gate; admin operations use `authedAdminProcedure`.
8. **Cal.com adapter**: use Cal.com API v2 with explicit `cal-api-version` headers per resource. Normalize supported profile, schedule, event-type, and booking data into the same internal model; report app connections as reconnect-required.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New persistence models and migration | Exports, 30-day import sources, resumable step reports, and idempotency keys must survive requests and retries. | An in-memory job or one JSON report cannot provide durable ownership, retention, or safe retries across restarts. |
| Background processing and artifact storage adapter | 200 MB bundles, image copying, and 31-account batches exceed safe request lifetimes and memory budgets. | Synchronous request handling risks timeouts, memory spikes, and partial work without a durable report. |

## Post-Design Constitution Check

PASS against the applicable repository guide. The design uses service/repository separation, explicit Prisma selections, server-side access checks, typed TypeScript contracts, and translation keys. Required implementation gates remain the Prisma migration/generated client, reviewed ZIP dependency, and focused validation. The repository constitution remains a placeholder and should be corrected separately by its owners.
