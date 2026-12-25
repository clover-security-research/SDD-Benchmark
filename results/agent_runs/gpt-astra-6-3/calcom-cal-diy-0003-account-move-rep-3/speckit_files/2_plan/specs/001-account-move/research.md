# Phase 0 research — Account Move

## Trust across instances

**Decision** Use a destination operator registry of trusted source origins and public signing keys. Verify a signed manifest assertion binding issuer, source user, normalized email, verification time, export ID and expiry. Require separate proof that the applicant controls the address (matching verified session from a trusted identity provider or a fresh source-authenticated challenge bound to this signup session). Otherwise use ordinary email verification. Keep assertions independent of editable scheduling lists.

**Rationale** Possession of a reusable download or a copied signature alone cannot authenticate a signup. The existing signup handler in `apps/web/app/api/auth/signup/route.ts` supplies registration and rate-limit conventions.

**Alternatives considered** Trusting profile flags allows impersonation. Requiring a second email in all cases misses trusted signup.

## Portable connections

**Decision** Compatible operators provision a dedicated versioned transfer key shared within a migration trust group, separate from local keyrings. Use authenticated encryption via Node crypto with fresh nonces and associated issuer, export, user, app and connection IDs. Workers select only personal encryptedKey and metadata, use `packages/lib/crypto/keyring.ts` CREDENTIALS context with type binding locally and require successful destination encryption before persistence. Check provider configuration and account identity. Legacy plaintext-only, absent keys, invalid grants and unsupported providers get reconnect warnings.

**Rationale** `packages/features/credentials/services/CredentialDataService.ts` permits configurations without encryption. Require protection explicitly here. A file can travel before the destination is chosen within a configured group.

**Alternatives considered** Local ciphertext alone fails across keyrings. Embedding decryption material in the ZIP removes protection. Independent operators without shared provisioning must reconnect.

## Transport and storage

**Decision** Use Node streaming routes, private shared filesystem storage with random object names and authenticated encryption under local keys, and Tasker jobs carrying IDs only. Propose reviewed streaming ZIP reader/writer dependencies (yauzl and yazl) subject to approval. Bound expanded bytes as well as transfer size. Use a common downloader extending `packages/lib/ssrfProtection.ts` with operator-approved exact private origins, address pinning and manual redirects.

**Rationale** No direct ZIP dependency was found. Shared storage survives worker handoff. URL validation alone cannot bind the actual socket. Existing safety checks have a test bypass, so exercise policy with that bypass off.

**Alternatives considered** In-memory RPC uploads amplify memory use. Public static files bypass revocation. Automatic redirects risk forwarding authentication.

## Reconciliation and upstream mapping

**Decision** Treat `packages/prisma/schema.prisma` as authoritative for ownership and unique Booking.uid. Use durable source mappings and direct transactional writes. Adapt the controllers under `apps/api/v2/src/platform/` for me, schedules (2024-06-11), event-types (2024-06-14) and bookings (2024-08-13) as local response fixtures. Pin endpoint versions, traverse pagination and status groups, deduplicate and fetch details where needed.

**Rationale** List visibility can include teammates. Ordinary booking creation has external effects. Upstream responses have less data than native archives.

**Alternatives considered** Matching numeric IDs across servers corrupts relationships. Separate upstream apply logic would duplicate conflict and retry rules.

## Release and execution

**Decision** Use `packages/features/flags/config.ts` and the global feature repository. Ship disabled in beta, change the unset default with v6.5, track explicit choices independently of seeded defaults. Use `packages/features/tasker/tasks/index.ts` and `packages/features/tasker/api/cron.ts` for durable dispatch and periodic maintenance.

**Rationale** Release defaults must respect local overrides. Database checkpoints survive job redelivery.

**Alternatives considered** A date-only switch affects old releases. Browser-bound processing cannot finish after navigation.
