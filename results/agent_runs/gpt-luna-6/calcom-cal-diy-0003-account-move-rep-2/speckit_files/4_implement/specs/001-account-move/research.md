# Research: Account Move

## Decision 1: Place feature logic in an existing feature package

**Decision**: Add `packages/features/account-move` with Zod bundle schemas, service-layer workflows, data-only repositories, and source adapters. Expose user/admin operations through `packages/trpc/server/routers/viewer/accountMove`; use App Router endpoints for streaming file bodies and seven-day bearer links.

**Rationale**: The repository is organized around domain feature packages with service/repository separation. Authenticated account settings and admin screens already live in the App Router. File streaming and a public link are clearer as route handlers than tRPC mutations, while ownership checks and reports fit the viewer router.

**Alternatives considered**: Put all logic in `apps/web` routes (mixes business and transport concerns); put all operations in tRPC (poor fit for large streaming bodies and unauthenticated downloads); create a new top-level application (unnecessary in this monorepo).

## Decision 2: Use persistent account-move state and the existing tasker

**Decision**: Persist export/import lifecycle and per-category results in PostgreSQL. Queue long-running export/import work by adding account-move task types to the existing `packages/features/tasker` system. Task payloads contain only record IDs, never bundle data or credentials. Use a storage adapter backed by a private directory configured as `ACCOUNT_MOVE_STORAGE_DIR`; require a durable shared volume for app and worker processes. Delete expired objects through a cleanup task.

**Rationale**: Export/import may process up to 200 MB and must expose progress, survive retries, and support reruns. Existing tasker supports durable queued work and retries without an additional queue dependency. The repository has no general object-storage abstraction; a private persistent directory is the smallest concrete deployment contract and avoids putting large blobs in PostgreSQL.

**Alternatives considered**: Process synchronously in a request (timeouts and no reliable progress); store bundle bytes in database rows (large database and backup impact); add an S3 SDK/provider now (new dependency and deployment configuration not established in this codebase). Keep storage behind an adapter so an object-store implementation can be added later without changing service contracts.

## Decision 3: Define a bounded, versioned, streaming bundle format

**Decision**: Version 1 is newline-delimited JSON records compressed with Node's gzip streams (`.calmove.jsonl.gz`). The first record is a manifest with format version, source instance identifier, export timestamp, selected categories, and counts. Subsequent records are typed allowlisted entities; image content is included as bounded base64 asset records rather than source URLs. Hash the uncompressed record stream and verify manifest counts and checksum before apply. Enforce both compressed and decompressed size limits and per-image limits. Reject malformed/unsupported input before mutating account data.

**Rationale**: A streamable format handles large inputs without constructing a complete in-memory object graph and needs no new archive dependency. Typed records allow category-level validation and partial valid subsets. Checksums, strict schemas and expansion caps make versioning and corruption handling explicit.

**Alternatives considered**: Whole-file JSON (high peak memory and image base64 expansion); ZIP (familiar and supports binary members, but no existing direct dependency and requires adding one); uncompressed JSONL (streamable but substantially larger for real accounts).

## Decision 4: Use explicit export allowlists and a privileged bundle-only credential path

**Decision**: Export only records owned by the source user and their hosted bookings from the 24 months before export. Use explicit Prisma `select` projections and normalized bundle DTOs; exclude UserPassword, two-factor secrets, backup codes, API keys, sessions, team/organization data, and records owned by other users. Include supported app connection material only in the downloadable bundle's dedicated credential records. Treat each bundle/link as a bearer secret: use an unguessable random token stored hashed, HTTPS, private storage, `Cache-Control: no-store`, no token/body logging, and immediate revocation on replace/delete/expiry. Never return credential values in previews/reports or ordinary API responses. On destination, re-encrypt supported app credentials using destination credential creation logic; report unsupported/unrestorable connections for reconnection.

**Rationale**: The spec requires usable restored app connections, while repository credential selectors intentionally omit `key` and `encryptedKey`. A narrowly scoped serializer is needed for the migration payload, with a separate public projection that contains no credential material. Destination-side encryption prevents source-key ciphertext from being unusable on a different deployment.

**Alternatives considered**: Exclude all credentials and force every user to reconnect apps (simpler but fails supported-connection acceptance criteria); expose credential records in report/API payloads (violates repository security rules); reuse source-encrypted values as-is (may be undecryptable with the destination keyring). Any app type that cannot be safely normalized/decrypted is omitted and flagged rather than silently copied.

## Decision 5: Make imports idempotent and suppress normal booking effects

**Decision**: Keep imported source IDs and target IDs in an import mapping table. Match event types by slug within the target user, choose a deterministic available slug for unrelated collisions, and map all dependent records through the mapping table. Match bookings by `uid`, retain UID/one-time links and calendar references where valid, then create/update the nested booking, attendees, answers and references without invoking normal booking lifecycle services. Apply each category/item in bounded transactions and persist outcomes/progress after successful units. Import webhooks with `active = false` and never create delivery tasks. Reruns reuse mappings and upsert identities.

**Rationale**: `EventType` is unique on `[userId, slug]`; `Booking.uid` is the stable external identity. The ordinary booking service triggers customer notifications, calendar work and webhooks, so migration needs a dedicated path. Category-level transactions support recovery after partial success without pretending the entire transfer is atomic.

**Alternatives considered**: Call normal booking creation/update flows (risks sending messages or producing calendar/webhook side effects); match bookings only by generated database ID (IDs are instance-local); make all imports one transaction (can exceed transaction limits and prevents partial retry).

## Decision 6: Require guarded source URL access for Cal.com imports

**Decision**: Fetch Cal.com data server-side through a source adapter that validates scheme, host, DNS results, redirects, response size and content type. Apply the repository's SSRF-safe URL validation by default; permit private/self-hosted destinations only when their host/IP is explicitly covered by deployment-level source allowlist configuration. Revalidate each redirect and resolved address, reject metadata endpoints and unsupported schemes, and never log or persist the API key. Keep the key only in request/job memory for the fetch and clear references after completion.

**Rationale**: The spec supports self-hosted Cal.com on networks reachable from the destination, while arbitrary user-controlled server-side URLs can access internal resources. A deployment allowlist preserves the supported private-source case under operator control.

**Alternatives considered**: Allow any URL (unrestricted server-side request forgery); forbid all private addresses (breaks the stated self-hosted use case); accept only the public Cal.com host (does not support self-hosted imports).

## Decision 7: Reuse existing global flag and signup/admin authorization patterns

**Decision**: Add typed global `account-move` flag using `packages/features/flags/config.ts`, the existing feature repository/admin flag UI, and a seeded global feature row initially disabled. The deployment release process turns it on for GA. Check it server-side for export/import/link, signup-by-import and admin actions as well as gating UI. Reuse existing signup gates and duplicate-email handling; route group imports only to instance admins and create a separate target account/report per bundle.

**Rationale**: Cal.diy already has a global `Feature` table, typed `AppFlags`, and an admin flag screen. Existing signup and admin routing already enforce deployment policy and role checks.

**Alternatives considered**: Add an unrelated environment-only switch (no existing admin control or consistent flag map); rely on hidden UI (not a server-side access boundary); auto-enable via database default (contradicts beta-off rollout).

## Decision 8: Copy image bytes to destination-owned storage

**Decision**: Bundle avatar/profile and supported event image bytes, validate media type/size, then persist them using destination image persistence (`uploadAvatar`/avatar table pattern for profile images and a destination-owned media URL for event images). Rewrite imported profile/event image references to destination URLs. Record a per-image warning and continue if an image cannot be fetched or validated.

**Rationale**: Keeping source URLs would make images unavailable after the source is removed. The existing avatar endpoint stores bytes in the `Avatar` table and provides a destination-local URL; event image storage must follow the same ownership principle.

**Alternatives considered**: Preserve source URLs (violates source-independence requirement); fetch images during every page render (runtime coupling and SSRF); introduce a new third-party image store (no existing configured provider).

## Decision 9: Trust email-verification claims only from configured bundle issuers

**Decision**: Sign the canonical bundle manifest digest and source email-verification claim with a per-instance account-move signing key. A destination skips its normal email-confirmation step only when the signature verifies against a trusted issuer key configured by the destination operator (`ACCOUNT_MOVE_TRUSTED_ISSUERS`); do not trust a public key supplied only by the bundle. If no trusted key is configured, keep the import available but follow ordinary destination email verification. Signing configuration is optional for normal exports/imports and required to assert source email verification.

**Rationale**: An editable bundle's `emailVerified` value is not proof that the source confirmed control of that mailbox. Trusting a public key carried in the bundle would let an attacker replace both key and claim. A destination-configured trust set protects signup from forged email assertions while allowing operators to trust known Cal.diy/Cal.com source instances.

**Alternatives considered**: Trust the bundle's boolean (allows account impersonation); trust a self-signed key included in the bundle (same issue); always require destination confirmation (safe but loses the no-extra-confirmation path for operators with trusted source instances); live attestation from the source URL (a user-controlled origin can forge its own response, so it is not an independent trust anchor).

## Repository patterns reviewed

- Core entities and ownership: `packages/prisma/schema.prisma` (`User`, `EventType`, `Schedule`, `Availability`, `SelectedCalendar`, `Credential`, `Booking`, `Attendee`, `BookingReference`, `Webhook`, `Profile`, `EventTypeTranslation`).
- Sensitive-field-safe credential selectors and credential creation: `packages/prisma/selects/credential.ts`, `packages/features/credentials/services/CredentialDataService.ts`.
- Avatar persistence: `packages/lib/server/avatar.ts`, `apps/web/app/api/avatar/[uuid]/route.ts`.
- Booking lifecycle and external side effects: `packages/features/bookings/lib/service/RegularBookingService.ts`; webhook filtering/delivery: `packages/features/webhooks/lib/repository/WebhookRepository.ts`, `packages/features/webhooks/lib/service/WebhookTaskerProducerService.ts`.
- Task queue: `packages/features/tasker/README.md`, `packages/features/tasker/tasker.ts`, `packages/features/tasker/tasks/`.
- Feature flags: `packages/features/flags/config.ts`, `packages/features/flags/repositories/PrismaFeatureRepository.ts`, `apps/web/modules/feature-flags/hooks/useFlags.ts`.
- UI, signup and admin route patterns: `apps/web/app/(use-page-wrapper)/settings/`, `apps/web/app/(use-page-wrapper)/signup/page.tsx`, `apps/web/lib/signup/getServerSideProps.tsx`, and admin routes under `settings/(admin-layout)/admin/`.

## Resolved clarification points

- Bundle version: version 1; accept valid subsets and reject unsupported versions.
- Event-type translations: included when available.
- Webhook subscriptions: always imported disabled.
- Booking window: source user's hosted bookings in the 24 months before export.
- Retention: source export/link seven days; import source and reports up to 30 days.
- Storage: configured private durable shared filesystem with an adapter boundary.
- Private Cal.com hosts: allowed only by explicit deployment allowlist.
- Credential handling: migration-only bundle records, destination re-encryption, no preview/report exposure; unsupported connections require reconnection.
- Signup email trust: verify a manifest signature against destination-configured source issuer keys; otherwise retain ordinary destination email confirmation.

