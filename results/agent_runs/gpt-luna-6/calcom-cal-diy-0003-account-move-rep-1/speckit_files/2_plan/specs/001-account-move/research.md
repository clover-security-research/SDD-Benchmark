# Research: Account Move

## Decisions

### 1. Put account-move domain logic in a dedicated feature package

**Decision**: Add the planned domain to `packages/features/account-move`, with services owning business decisions and repositories owning Prisma access. Use domain-specific adapters for native bundle and Cal.com inputs.

**Rationale**: Existing feature domains use the `packages/features/<feature>/{services,repositories,lib}` structure. User creation, bookings, flags, credentials, schedules, and webhooks already have service/repository boundaries that Account Move can reuse without placing business rules in routers.

**Alternatives considered**: Put all logic in tRPC handlers or a Next.js route. Rejected because operations span many models, need durable retries, and should share the same orchestration between browser flows, signup, admin bulk import, and Cal.com conversion.

### 2. Persist lifecycle state in Prisma and keep bundle bytes in a private artifact store

**Decision**: Add durable export/import/batch/item records to PostgreSQL. Store binary artifacts through a small private artifact-store interface, initially backed by a configured durable mounted volume, encrypted at rest with an Account Move application key. Require a shared persistent mount when multiple web replicas can access the same records. Use explicit expiry cleanup.

**Rationale**: No general object storage or public bundle-token implementation was found. The existing Avatar model stores base64 data in PostgreSQL, but 200 MB bundles and 30-day retained sources make a database blob inappropriate. Durable records are needed for revocation, retries, ownership, and per-step reports.

**Alternatives considered**: Store bundle bytes as JSON/base64 in Prisma. Rejected for database bloat and memory overhead. Keep artifacts only on the request filesystem. Rejected because request disks are not necessarily durable or shared across replicas. Add a cloud object-storage provider now. Deferred because no provider is an existing repository dependency; the adapter allows a provider-specific implementation later without coupling the feature to one vendor.

### 3. Use ZIP with streaming read/write and strict archive validation

**Decision**: Specify ZIP for the portable bundle. Recommend `yazl` for streamed generation and `yauzl` for streamed reading, with lazy entry handling. Add the packages only after the required dependency approval. Stream large media; reject absolute/traversal paths, duplicate names, unsupported compression, too many entries, expanded size beyond configured limits, corrupt checksums, and unsupported versions.

**Rationale**: ZIP is broadly usable by end users and supports the manifest/sections/media layout. `yazl` documents streaming input/output and bounded memory, while `yauzl` exposes entry streams and lazy iteration rather than requiring extraction of the whole archive to memory. [yazl project documentation](https://github.com/thejoshwolfe/yazl), [yauzl project documentation](https://github.com/thejoshwolfe/yauzl).

**Alternatives considered**: Custom archive implementation or buffering ZIP data in memory. Rejected due correctness and resource risks. Tar/gzip is less familiar for end users and would still require an archive dependency.

### 4. Use Next route handlers for bytes and tRPC for typed operations

**Decision**: Use Next route handlers for multipart bundle upload, file download, token-based public export retrieval, and remote-source intake. Use tRPC procedures for preview, section selection, confirmation, status/report reads, retry, export lifecycle, and admin batch operations.

**Rationale**: tRPC is the existing typed application API, but JSON RPC is unsuitable for 200 MB binary payloads. The app already uses Next route handlers for file-like resources, such as avatar reads. Both route families must enforce the feature flag and caller authorization server-side.

**Alternatives considered**: Encode files as base64 in tRPC. Rejected for payload expansion and memory use. Create a new REST API framework. Rejected because the repository already has Next route handlers and tRPC.

### 5. Make imports durable, section-based, idempotent, and side-effect-free

**Decision**: Persist one batch and one import record per submitted bundle, then process dependency-ordered sections with resumable outcomes and source-to-destination item mappings. Use unique source keys for retries. Write bookings through an explicit import repository path, preserving `uid` when available and only updating a booking when it is tied to this import or is the exact stable-identity match. Never invoke ordinary booking creation hooks. If an existing `uid` belongs to an unrelated booking, report a conflict and leave that record unchanged.

**Rationale**: `Booking.uid` is globally unique, event type slug is unique per user, and records have dependent rows. Existing `RegularBookingService.createBooking` invokes post-create handlers that can trigger attendee notifications, webhook work, and calendar actions. Explicit writes and item mappings avoid those paths and make partial retries explainable.

**Alternatives considered**: Use standard user-facing update/create services for all data. Rejected because their validations and lifecycle hooks are designed for interactive mutations and could produce prohibited side effects. Use a single all-or-nothing transaction. Rejected because a multi-section 200 MB import and 31-account batch exceed safe transaction duration and obscure partial success.

### 6. Re-encrypt supported app credentials for the destination

**Decision**: Export only the supported credential data required by compatible account app connections. Keep credential payloads out of API responses, previews, reports, and logs. During import, decrypt only within server-side processing, check app compatibility, then persist using the destination credential encryption service. Unavailable or incompatible connections become reconnect-required report items. Cal.com API keys are request-scoped and discarded when source conversion finishes.

**Rationale**: `Credential.key` is sensitive and existing credential encryption uses instance-configured key material, which should not be assumed portable. `CredentialDataService.buildCredentialCreateData` is an existing credential persistence helper. The spec requires app restoration where compatible while explicitly excluding Cal.com app connections.

**Alternatives considered**: Copy encrypted ciphertext between instances. Rejected because instance encryption keys can differ. Return credentials through preview/report endpoints. Rejected because those are visible to clients and logs. Exclude every app connection. Rejected because the specification includes eligible connected apps.

### 7. Use server-signed evidence for email verification and privileged source claims

**Decision**: Native bundles include a signed manifest claim for source email verification and source role/locked state. The destination verifies the signature against a source instance public key delivered over HTTPS from a well-known Account Move key document. If verification fails or the key cannot be fetched, use normal destination email confirmation and treat privileged claims as untrusted. Existing self-service imports never change role or lock state. Admin-created accounts may preserve claims only after successful signature verification.

**Rationale**: The spec prohibits treating a user-editable verification claim as proof. A signed source-issued statement separates server-asserted verification state from editable bundle content. HTTPS key discovery enables offline bundle transport while associating the verification key with the asserted source host.

**Alternatives considered**: Trust a Boolean in the manifest. Rejected as user-editable. Reuse `CALENDSO_ENCRYPTION_KEY` as an HMAC key. Rejected because source and destination need not share a secret. Always require a new email confirmation. Rejected because the spec explicitly allows bypass when trustworthy source evidence exists.

### 8. Reuse existing signup/admin/feature-flag paths

**Decision**: Gate all Account Move entry points with a new globally controlled `account-move` feature flag defaulting off. Sign-up-by-import also observes existing `disable-signup` checks and signup protections. Use `UserCreationService` for new accounts, `authedAdminProcedure` for bulk/admin listing, and owner checks for a user's import view/retry.

**Rationale**: The repository's flag system is typed through `AppFlags` and persisted through `Feature`. Signup has duplicate-email, rate-limit, Turnstile, username, and verification behavior. Admin procedures already validate `User.role === ADMIN`.

**Alternatives considered**: Client-only hiding or a route-only gate. Rejected because API callers could bypass UI controls. Duplicate account creation/signup logic. Rejected because it risks bypassing current validation and watchlist behavior.

### 9. Import Cal.com data through a version-pinned API v2 adapter

**Decision**: Implement a separate Cal.com API v2 adapter that requests supported profile, schedule, event-type, and booking resources with explicit `cal-api-version` headers, then normalizes them into the native bundle model. Default to the standard Cal.com API host; validate custom hosts and apply outbound-fetch protections. Report app integrations as requiring reconnection.

**Rationale**: Cal.com API v2 documents bearer API-key authentication and per-resource `cal-api-version` headers, including separate versions for event types and schedules. Its docs warn that API keys carry broad privileges and must remain secret. [API v2 introduction](https://cal.com/docs/api-reference/v2/introduction), [event type API](https://cal.com/docs/api-reference/v2/event-types/create-an-event-type), [schedule API](https://cal.com/docs/api-reference/v2/schedules/create-a-schedule).

**Alternatives considered**: Use Cal.com API v1 or copy Cal.com database records. Rejected because API v1 is deprecated and direct database access is unavailable to a remote importer. Treat Cal.com as a native Cal.diy bundle. Rejected because the source API exposes different structures and no transferable app connections.

### 10. Protect all remote URL retrieval and image copying

**Decision**: Use a server-side fetch service that permits HTTP(S) only, rejects credentials and private/reserved IP destinations, validates DNS results and every redirect (or disables redirects), applies connect/read timeouts and configured byte caps, and validates image content before storing it. Use the same protections for bundle links, image URLs, and Cal.com self-hosted hosts.

**Rationale**: Imports retrieve user-supplied URLs from a server with access to internal network resources. Existing repository searches did not find a reusable general safe-fetch/archive service. Limits must be enforced while streaming, not only from untrusted `Content-Length` headers.

**Alternatives considered**: Fetch URLs with unrestricted `fetch()`. Rejected because an attacker could target private services or return oversized content. Trust only declared content length. Rejected because remote servers can omit or falsify it.

## Repository Patterns Found

- Prisma schema and database operations are under `packages/prisma`; relevant current models include `User`, `Credential`, `EventType`, `Schedule`, `Availability`, `SelectedCalendar`, `Booking`, `BookingReference`, `Attendee`, and `Webhook`.
- Feature logic commonly follows `packages/features/<domain>/services` and `repositories`; concrete examples include user creation, booking repositories, schedules, credentials, and webhook features.
- `Booking.uid` is unique, while event type slug ownership and relations require event types to be resolved before booking writes.
- The booking service's normal create path triggers handlers after persistence. A dedicated import write path is required for the no-notification/no-webhook/no-new-calendar-event rule.
- `Webhook.active` defaults to true; imported webhooks must explicitly set `active: false`.
- `UserCreationService` supports password hashing, role, verification date, creation source, username normalization, and watchlist checks. Signup routes separately enforce standard signup protections.
- `authedAdminProcedure` is the repository's existing instance-admin boundary.
- Avatar reads/writes show a DB-backed image precedent, but there is no general-purpose large-file object-store or export-link implementation.
- Trigger.dev `schemaTask` and tasker implementations provide established background-job patterns for long-running work.

## Resolved Planning Assumptions

- Use a mounted durable private artifact store as the first backend; deployment must provision a persistent/shared mount for multi-replica operation.
- Keep configurable max upload size defaulting to 200 MB and configure archive expanded-size and entry-count limits independently to prevent archive bombs.
- Failed data conflicts never cause overwrites outside the target account's ownership boundary; report them as actionable conflicts.
- A source signing-key lookup failure falls back to ordinary email confirmation, preserving safe sign-up behavior.
- New dependencies and Prisma schema/migration changes are implementation work and are not made in this planning step.
