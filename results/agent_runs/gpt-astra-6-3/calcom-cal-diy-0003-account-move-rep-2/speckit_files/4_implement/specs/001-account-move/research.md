# Account Move research

## Background processing and storage

**Decision** — Use packages/features/tasker/tasks/index.ts with ID-only jobs, InternalTasker cron or the configured Redis worker. Store encrypted, ordered binary chunks in PostgreSQL behind an artifact repository. Stream a consistent repeatable-read projection to private staging. Use a reviewed streaming ZIP dependency (propose fflate after approval), Node crypto and Zod for records.

**Rationale** — packages/features/tasker/README.md describes retry and scheduling. A durable application checkpoint survives job redelivery. Shared chunks support separate workers and web nodes without assuming a bucket. Limit concurrency and benchmark database growth before beta.

**Alternatives considered** — Request-bound processing risks timeouts. Local disk fails across replicas. No direct ZIP dependency was found in workspace manifests. Avoid a custom ZIP parser.

## Trust across instances

**Decision** — Generate a high-entropy transfer code at export creation, show once separately from the reusable link and request it for protected connections. Wrap a random archive data key with the code using HKDF and authenticated encryption. Bind each encrypted connection to version, source, owner, provider and record ID. Preserve editable ordinary JSON. For immediate signup verification require a fresh signed assertion from an operator-trusted issuer binding verified email, subject, destination and single-use preview challenge, with source session approval. Otherwise run destination verification.

**Rationale** — Instance keyrings differ. packages/features/credentials/services/CredentialDataService.ts supports encryptedKey with provider-bound protection. Use a server-only adapter for encryptedKey and destination keyring writes, never select credential.key. Missing protection, incompatible clients or unusable codes require explicit reconnect warnings. The challenge proves present control even when someone copies a bundle.

**Alternatives considered** — Sharing instance keys, trusting a manifest flag or treating a download link as proof would expand access. A signature over all JSON would prevent supported edits. Offline signup can still use normal verification.

## Retrieval and conversion

**Decision** — Extend packages/lib/ssrfProtection.ts with an explicit operator origin and network allowlist for private services. Use one bounded transport for all remote reads. Map the local apps/api/v2/src/platform controllers for me, schedules (2024-06-11), event-types (2024-06-14) and bookings (2024-08-13). Pin supported version headers per controller, follow pagination per resource, cover every status and filter hosted records by authenticated identity. Fail conversion on missing required pages or ambiguous ownership.

**Rationale** — URL validation alone cannot enforce the connected address. An in-process conversion request can discard its bearer immediately and stage only normalized data.

**Alternatives considered** — Browser fetch bypasses destination policy. A queued key would survive active use. Avoid automatic version downgrade and guessed app credentials.

## Matching and recovery

**Decision** — Combine durable source mappings with account-scoped slug reconciliation and global Booking.uid checks. Preserve link fields. Publish staged rows and checkpoints together under a target lock. Use transactional outbox delivery for account mail.

**Rationale** — packages/prisma/schema.prisma makes Booking.userId and eventTypeId nullable, uid unique and Webhook.active true by default. Explicit null associations and inactive writes matter. The existing booking page resolves by uid.

**Alternatives considered** — Normal booking commands trigger external effects. One transaction across network calls and all stages would lose recoverable work. Email or slug alone cannot identify every repeated source record.
