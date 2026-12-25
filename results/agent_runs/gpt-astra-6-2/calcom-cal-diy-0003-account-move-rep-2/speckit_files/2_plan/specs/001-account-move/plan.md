# Implementation Plan: Account Move

**Feature** `001-account-move` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Build one importer for Settings, sign-up, admin batches and Cal.com. Each entry point produces the same reviewed snapshot. Confirmation binds that snapshot to one destination account and queues the ordered writes. A separate exporter reads only the mover's data and publishes a revocable seven-day download. Preserve booking UIDs so existing same-domain links resolve through the ordinary attendee pages.

## Technical Context

| Area | Design |
| --- | --- |
| Language and platform | TypeScript 5.9, Node 22, Yarn 4.12/Turbo. Use the existing Next.js 16 web application, tRPC routers, Zod 3, Prisma 6 and PostgreSQL. |
| Persistence | PostgreSQL for jobs, mappings and reports. Private persistent volume shared between web and Tasker for expiring bytes. Use the destination's existing image-serving conventions for published assets. |
| Tests | Vitest for codecs, services and database integration; targeted Playwright flows for signup, permissions, file transfer and existing attendee routes. |
| Scale and latency | Stream 200 MB inputs, page database reads and bound worker concurrency across a 31-person batch. Schedule the Tasker drain frequently enough to leave processing time within the one-minute export target. Benchmark queue wait separately from service time. Target under ten minutes for each representative beta practice. |
| Operational limits | Seven-day export grants, 30-day import retention, hosted history up to 24 months, 60-second remote requests and at most five redirects. Keep the source operational. |

## Constitution Check

Before research, the checked-in constitution contained template placeholders and no ratified principles. The applicable gates come from the repository development guide. This planning step changes feature documents only.

After design, the proposed boundaries support explicit Prisma selects, direct imports, typed DTOs, service-level ErrorWithCode, router-level TRPCError, localized UI and page-level authorization. Schema changes, a direct ZIP dependency and cross-package edits require the repository's normal approval during implementation. Split delivery into the review units below and subdivide any code PR exceeding the repository size limits. No constitutional exception is required.

## Project Structure

| Location | Responsibility |
| --- | --- |
| specs/001-account-move/ | [Research decisions](research.md), [logical data model](data-model.md), [archive and interface contracts](contracts/account-move.md), [validation guide](quickstart.md). |
| packages/prisma/schema.prisma and packages/prisma/migrations/ | Move state, provenance, expiry indexes and transactional constraints. |
| packages/features/account-move/ (new) | Archive codecs, staged storage, preview, reconciliation and conversion services. Repositories hold scoped reads/writes. |
| packages/features/tasker/ and packages/features/flags/ | Register job handlers and typed global release flag. Cleanup runs even while moves are disabled. |
| packages/features/credentials/ and packages/app-store/ | Owner-scoped protected grant handling and provider compatibility. Reuse the key ring and destination credential conventions. |
| packages/trpc/server/routers/viewer/ and viewer/admin/ beneath it | Owner controls, reports and admin batch operations. Register thin routes using existing authorization middleware. |
| apps/web/app/ and packages/features/settings/ | Streaming upload/download routes, settings and admin pages, signup entry, shared preview and report views. Reuse existing auth/signup and set-password flows. |
| packages/i18n/locales/en/common.json and apps/web/playwright/ | User-visible messages and end-to-end acceptance coverage. Place unit and integration tests beside the owning service. |

## Delivery sequence

1. **Persistence and staging.** Add the durable move model, private storage contract, strict v1 codecs and bounded downloader. Validate an archive before any domain write. Mirror the global flag's explicit override separately from the release default. Beta ships disabled on 2027-02-22; v6.5 targets 2027-04-05 with an enabled default.
2. **Owner export.** Build projections by source user ID within one consistent database snapshot. Paginate by stable keys. Assemble the seven files, atomically publish the current generation and dispatch readiness email once. Use opaque bearer tokens with stored lookup digests and encrypted owner-only retrieval material. Run expiry and orphan cleanup independently of access checks.
3. **Preview and reconciliation.** Stage either input, calculate create/update/skip decisions and show account and slug choices. Use the common service and mapping keys in the data model for profile → schedules → event types → apps → bookings → images → webhooks. Split domain writers into reviewable changes. Confirm and dispatch jobs transactionally (durable pending jobs with a sweeper for missed dispatch). Recheck critical permissions before each attempt. Reject writes from superseded leases.
4. **Settings, signup and admin.** Ship export management and import/report views first. Reuse the same preview for sign-up and admin submissions. Apply existing registration restrictions and normal verification unless trust and claimant checks pass. Complete onboarding and land successful signups on Bookings. For admin bulk, commit reviewed decisions and results independently per member; enqueue set-password mail once. Restrict the instance-wide report page and procedures to admins.
5. **Cal.com conversion.** Read versioned endpoints under the user-supplied origin into the common v1 representation during the authorized conversion. Display the failed page/step safely. Never persist the API key. Review converted data before applying it to the signed-in user.
6. **Measurement and release.** Emit counts for export creation and successful downloads, import acceptance by entry point, terminal duration and step timings, with retry lineage to compute share rerun. Correlate restored app types with reconnect events in the following 14 days. Count attendee lookup misses for imported identifiers over 30 days using a restricted move mapping lookup and aggregate counters. Exclude raw booking identifiers, private URLs, credentials and bundle contents from telemetry. Exercise the six success criteria in the validation guide before changing release defaults.

## Retry and retention

Apply only the bytes approved in preview. For a later user-requested rerun of a link import, fetch the protected original URL again, require a valid response and compare the digest. Changed input goes through a fresh preview. A worker resuming a partially applied attempt continues its immutable snapshot. Uploads and staged Cal.com conversions can be replayed within retention. A new Cal.com read requires a fresh key. Keep access decisions and physical cleanup independent so expiry takes effect even if the sweeper is late.
