# Implementation Plan — Account Move

**Spec Kit feature branch** — `001-account-move` (detached checkout)  
**Date** — 2026-12-09  
**Specification** — [Account Move](spec.md)

## Summary

Add a feature-flagged web flow for exporting a portable account and importing it through settings, signup, admin batch or Cal.com. Route all inputs through a common validation, preview, apply and report pipeline. Preserve destination identity boundaries, booking links and recoverability with durable jobs and atomic section writes.

## Technical Context

- **Language and runtime** — TypeScript 5.9, Node.js 22 and the existing Yarn/Turbo workspace.
- **Dependencies** — Next.js App Router, React, NextAuth, tRPC, Zod, Prisma, Tasker and the existing email/i18n infrastructure. Use Node cryptography and a bounded ZIP codec.
- **Storage** — PostgreSQL for job state, import mappings and encrypted artifact chunks. Use existing destination stores for restored records and image storage. Tasker carries opaque job IDs.
- **Testing** — Vitest for schemas, security policies and adapter behavior. PostgreSQL integration coverage for ownership and concurrency. Targeted Playwright scenarios for web flows and attendee links.
- **Target and scope** — Self-hosted Cal.diy web app, including a 31-bundle admin batch. Web-only v1 with token-gated downloads and private transport routes.
- **Performance** — Measure representative exports against median readiness of one minute. Measure at least 90% of representative beta self-service moves under ten minutes. Stream payloads with a configurable 200 MB default and bound concurrent work.
- **Constraints** — Seven-day export lifetime from creation, 30-day retry-input lifetime from import creation, at most five redirects and 60 seconds per request. Keep payloads and secrets outside task messages, reports, telemetry and logs.

## Constitution Check

| Gate | Before research | After design |
| --- | --- | --- |
| Project constitution | The checked-in file is an unfilled template and declares no project gates. Apply the Cal.diy Development Guide. | The template remains unmodified. |
| Repository architecture | Use existing web, tRPC, feature and persistence layers. | Feature services own validation and business rules. Repositories use narrow Prisma selects. Page and server action/procedure authorization use the destination session. UI strings use English locale keys. |
| Review and verification | Keep the planning change documentation-only. | Later implementation needs schema, cross-package and any dependency approval under the repository guide. Sequence reviewable persistence, backend and UI changes. Use targeted tests, Biome and type-check. |
| Data and security | Protect ownership, authentication state and secrets. | Contracts define capability checks, private staging, trusted signup proof, approved admin overrides, safe egress and transaction boundaries. |

## Project Structure

| Location | Responsibility |
| --- | --- |
| `apps/web/app/` and `apps/web/modules/` | Settings, signup and admin pages, client interactions and binary route handlers |
| `packages/trpc/server/routers/` | Flagged, permissioned control-plane procedures |
| `packages/features/account-move/` | New module for schemas, transport policy, source adapters, matching, restore services and repositories |
| `packages/features/tasker/` | Existing worker dispatch and scheduled cleanup integration |
| `packages/prisma/` | Durable job, artifact, mapping and delivery state |
| `packages/i18n/locales/en/common.json` | Localized settings, previews, reports and email strings |
| `apps/web/playwright/` | Targeted browser validation after implementation |

## Phase 0 — Research

[Research decisions](research.md) cover the transport, persistence, proof of identity, provider portability and matching choices. The release configuration uses explicit beta and GA defaults.

## Phase 1 — Design

1. Define the bundle schemas, storage and job transitions. Implement common source staging and validation before exposing import confirmation. Use export projections by owner and serialize portable settings through a reviewed field policy that requires a portability decision for newly added preferences. Publish only the current export.
2. Compute a preview against the authorized target and freeze input digest, decisions and target on a short-lived preview. Recheck authorization, relevant state and allocations at confirmation and apply. Material changes require a refreshed preview. Report section outcomes from committed work.
3. Apply profile and schedule primitives, app connections and calendar selections, event types, bookings and disabled webhooks in dependency order. Preserve successful sections and retry failed or blocked sections. Resolve omitted dependencies against eligible destination records, including a nullable event-type association for unmatched bookings. Use existing image handling with checked remote reads and failure warnings.
4. Reuse the result and retry flows in settings, signup and admin batch. Use existing signup identity rules and password handling. Deliver existing set-password email through durable deduplicated delivery. Normalize Cal.com data through a versioned adapter and report reconnect requirements.
5. Verify same-domain links and replay behavior. Wire report, expiry and release metrics and configure the beta default off for February 22, 2027, then the GA default on for v6.5 on April 5, 2027. Preserve explicit instance overrides.

### Design artifacts

- [Data model and state transitions](data-model.md)
- [Web and operation contract](contracts/web.md)
- [Version 1 archive contract](contracts/bundle-v1.md)
- [Validation quickstart](quickstart.md)

## Complexity Tracking

No constitution exception is required.

## Implementation decisions

The implementation request delegates approval decisions. The schema, migrations and cross-package changes are approved for this feature. The codec uses Node zlib for bounded backpressure during inflation, so no direct dependency is needed. Implement persistence first, followed by backend and UI integration as separate review units.

The beta seed defaults to off and participating instances enable the flag in instance settings. Ship the following migration with v6.5 GA on April 5, 2027. Keep it out of the beta migration chain so early database deployment leaves the beta disabled.

```sql
UPDATE "Feature"
SET "enabled" = true, "updatedAt" = CURRENT_TIMESTAMP
WHERE "slug" = 'account-move'
  AND "updatedBy" IS NULL
  AND "updatedAt" = "createdAt";
```

Set `CALCOM_KEYRING_CREDENTIALS_CURRENT` and its matching `CALCOM_KEYRING_CREDENTIALS_<KID>` before enabling Account Move. The key material is a base64url-encoded 32-byte key. Keep retired keys available until artifacts and retained credentials have been rotated or expired.

Configure private sources with `ACCOUNT_MOVE_PRIVATE_SOURCES`. Each semicolon-separated rule contains an exact origin followed by comma-separated CIDR blocks, such as `https://old.local,10.0.5.0/24`. For trusted signup, configure the source Ed25519 PEM private key with `ACCOUNT_MOVE_SIGNUP_PRIVATE_KEY` and the destination JSON map of issuer URLs to public PEM keys with `ACCOUNT_MOVE_SIGNUP_TRUSTED_ISSUERS`. Suppress request paths matching `/api/account-move/download/*` in deployment access logs because the path contains a reusable capability.

The settings layout renders the admin sidebar, including when invoked from the admin layout. Account Move navigation uses that shared sidebar.
