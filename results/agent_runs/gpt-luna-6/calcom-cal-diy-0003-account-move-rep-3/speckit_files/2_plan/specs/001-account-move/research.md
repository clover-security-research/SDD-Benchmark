# Account Move Research

## Decisions

### Feature architecture

- **Decision**: Add a dedicated `packages/features/account-move` module with versioned Zod bundle schemas, services, repositories, and Trigger.dev tasks. Expose authenticated controls through `packages/trpc/server/routers/viewer/accountMove`; use Next.js route handlers for raw archive upload and download.
- **Rationale**: This matches the repository's feature/service/repository separation and tRPC conventions while avoiding JSON transport for 200 MB files. Existing routes are under `apps/web/app/api`; signed-in and admin procedures are available in `packages/trpc/server/procedures/authedProcedure.ts`.
- **Alternatives considered**: Putting all logic in a tRPC router was rejected because large binary transport and long-running work do not fit request/response handling. A standalone service was rejected because the application is an integrated web monorepo.

### Archive and temporary storage

- **Decision**: Use a configured S3-compatible object store for archive objects; keep only object keys, checksums, sizes, expirations, statuses, and reports in PostgreSQL. Stream upload, export, and download; encrypt objects at rest through the storage provider and use opaque, high-entropy download tokens stored only as hashes.
- **Rationale**: Repository search found no generic durable large-file storage adapter. Avatar storage persists image data and is not suitable for multi-hundred-megabyte archives. Import sources need to survive worker restarts for retry windows.
- **Alternatives considered**: PostgreSQL `Bytes` is expensive for large binary data; local disk is not durable or shared across workers; browser memory and request JSON cannot support the size limit. The implementation must select/configure the S3-compatible provider and its SDK; that dependency/configuration is intentionally not introduced during planning.

### Async work, reports, and retention

- **Decision**: Run export generation, confirmed imports, and cleanup as Trigger.dev tasks. Persist an export state machine and one import row per source; add an import-batch parent for admin submissions. Keep import source objects and reports for 30 days; expire export objects and public links after seven days. Use category checkpoints and idempotent writes so retry resumes safely.
- **Rationale**: Exports notify users when ready, admin batches include 31 or more independent accounts, and retries must survive partial failures. Trigger.dev is already used by the feature package for background tasks.
- **Alternatives considered**: Synchronous requests risk timeouts for large bundles; retaining only in process memory cannot support retries. A database cron scan can perform cleanup dispatch, with the existing task/cron mechanism chosen during implementation.

### Account data selection and ownership

- **Decision**: Build explicit `select` projections rooted at the source `User`, filtering owned event types, hosted bookings, related attendees/answers/references, schedules/availability, credentials/calendars, translations, and personal webhooks. Exclude IDs that are instance-local, organization/team memberships, password hashes, two-factor secrets, backup codes, sessions, API keys, and unrelated users' data. Preserve source email verification state only for permitted account creation flows.
- **Rationale**: Account data lives primarily in `User`, `Profile`, `Schedule`, `Availability`, `EventType`, `EventTypeTranslation`, `Booking`, `Credential`, `SelectedCalendar`, `DestinationCalendar`, and `Webhook` in `packages/prisma/schema.prisma`. Explicit projections enforce ownership and avoid accidental over-fetching.
- **Alternatives considered**: `include` over the User graph was rejected because it risks exporting unrelated or sensitive records and conflicts with repository rules.

### Credential portability

- **Decision**: Handle credentials only in a private archive serializer/loader, never return credential material through tRPC/API JSON. Export the app-specific credential payload needed by the target integration, not a source-instance ciphertext; on import, validate through an app credential adapter and encrypt with the destination `CredentialDataService`/keyring. Recreate selected and destination calendars only when the relevant app supports portable identifiers, otherwise report the reconnect requirement.
- **Rationale**: `Credential.key` is sensitive and source `encryptedKey` is bound to the source instance's encryption configuration. The spec requires apps to keep working, but providers may revoke or bind tokens to an origin; the target can only safely preserve portable credentials. Existing credential encryption logic is in `packages/features/credentials/services/CredentialDataService.ts` and `packages/lib/crypto/keyring.ts`.
- **Alternatives considered**: Copying `encryptedKey` across instances was rejected because the destination cannot reliably decrypt it. Returning `Credential.key` in an API response was rejected by repository policy. Treat unsupported/revoked integrations as explicit report warnings rather than silently claiming success.

### Import identity, repeatability, and side effects

- **Decision**: Match event types by source slug within the destination account and allocate a unique slug on conflicts; map source-to-target event type IDs within the import. Upsert bookings by globally unique UID, force the target owner and mapped event type, and persist attendee answers/references directly in transactions with per-category checkpoints. Preserve historical calendar references but do not call calendar providers, notification services, booking webhooks, or scheduled-trigger producers.
- **Rationale**: `Booking.uid` is unique. Normal booking services (for example `packages/features/bookings/lib/service/RegularBookingService.ts`) coordinate email/SMS, webhooks, and calendar work, all explicitly forbidden for imports.
- **Alternatives considered**: Calling normal booking creation was rejected because it emits side effects and can generate new calendar events. Generating new UIDs was rejected because attendee manage links and reruns depend on source identity.

### Remote bundle retrieval

- **Decision**: Implement one outbound fetch service used by preview/import and image materialization. Permit HTTP(S) only; reject URL userinfo; resolve and pin destination addresses; revalidate every redirect (maximum five); cap response bytes and elapsed time; block loopback, link-local, multicast, and cloud metadata targets while permitting explicitly requested RFC1918 hosts required by the spec; do not forward cookies or credentials. Store response status and a bounded sanitized text excerpt in the import report.
- **Rationale**: No reusable SSRF-aware fetch helper was found, and the feature explicitly needs private self-hosted sources and canonical redirects. Generic `fetch(url)` would permit access to unrelated local services or credential leakage.
- **Alternatives considered**: Public HTTPS-only sources cannot satisfy private-network support. Blind redirect-following was rejected because each hop can change the destination and bypass validation.

### Cal.com source adapter

- **Decision**: Use the Cal.com API v2 with a user-supplied service origin (default `https://api.cal.com`), a short-lived bearer API key, and an adapter that maps available profile, schedule, event type, and booking data into the same preview bundle DTO. Fetch and normalize during preview; do not persist the API key or pass it to background tasks. Mark apps as reconnect-required in the report.
- **Rationale**: The official API v2 documentation specifies bearer API-key authorization and versioned endpoints. Official Cal.com material states API v1 support ended February 28, 2026, so new integration work should target v2. See [API v2 introduction](https://cal.com/docs/api-reference/v2/introduction), [schedule creation](https://cal.com/docs/api-reference/v2/schedules/create-a-schedule), and [event type creation](https://cal.com/docs/api-reference/v2/event-types/create-an-event-type).
- **Alternatives considered**: API v1 was rejected because it is deprecated. Persisting the API key or sending it to an async task was rejected because the spec says it must not be retained.

### Feature availability and authorization

- **Decision**: Register an `account-move` global feature flag in `packages/features/flags/config.ts` and gate user/admin UI plus procedures. Use `authedProcedure` for personal operations and `authedAdminProcedure` for batch onboarding and all-import review. Enforce ownership again in services/repositories. Sign-up import is additionally gated by the existing signup setting.
- **Rationale**: The repository has typed global flags and established tRPC auth/admin middleware. The feature needs administrator control and admin-only bulk operations.
- **Alternatives considered**: UI-only gating was rejected because it does not protect APIs. Adding a bespoke settings table was rejected because existing feature flag configuration is the established mechanism.

## Repository Findings

- Core models and sensitive fields are in `packages/prisma/schema.prisma`; `UserPassword` is separate, while `twoFactorSecret` and `backupCodes` are on `User`.
- `Credential.key` contains sensitive provider data. `CredentialDataService` encrypts credentials with the deployment key; it is not portable as ciphertext between instances.
- `User.locked` and `User.role` represent account lock and instance admin status.
- Existing UI translations live in `packages/i18n/locales/en/common.json`.
- No current Account Move implementation or generic large archive storage abstraction was found.

