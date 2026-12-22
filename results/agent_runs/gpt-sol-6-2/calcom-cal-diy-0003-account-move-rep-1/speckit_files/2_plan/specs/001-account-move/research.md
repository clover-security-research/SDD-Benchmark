# Account Move research

## Archive and storage

**Decision** — Use a gzip-compressed tar archive with fixed JSON section names and explicitly referenced image entries. Add the already locked `tar` package as a direct dependency subject to implementation approval. Stream to private encrypted PostgreSQL chunks behind a storage interface so web and worker replicas can share files without a new service. Cap incoming bytes (200 MB by default), expanded bytes, entry count and per-entry size. Validate before any target writes and read entries as streams without filesystem extraction.

**Rationale** — The repo has PostgreSQL and no general-purpose private bundle store. A conventional archive lets users edit JSON, retains images offline, and avoids requiring the entire object in memory. Transactional metadata can publish or revoke access independently of blob garbage collection.

**Alternatives considered** — Local disk breaks across replicas. An object-store backend adds deployment configuration. Handwritten ZIP or tar parsing increases parser maintenance.

## Workers, retries and preview

**Decision** — Use `packages/features/tasker` and the existing task cron. Persist run state, reports, input expiry and mapping separately from queue tasks. Use a fenced per-target lease, durable dispatch or reconciliation for queued runs, and atomic checkpoints. Preview is bound to an immutable validated input and planned matches. Recheck ownership and conflicts when applying. If a displayed slug or identity decision has changed, stop at that decision and request a new preview.

**Rationale** — Tasker is already deployed, deduplicates reference UID/type, logs payloads, and can redeliver or clean up task rows. Opaque run IDs and sanitized task errors avoid leaking data. Durable state handles interruption and duplicate submissions.

**Alternatives considered** — Request-time import exceeds the web request lifetime. Task payloads and transient status cannot support reports or retained retries.

## Identity and portable secrets

**Decision** — Reuse signup eligibility, abuse controls, password validation and hashing. Restore verified email only with a signed, time-bounded claim from an administrator-configured trusted source, bound to source account, normalized email and export ID, with possession of a separate owner-only move code. Fall back to destination verification for all other claims. Encrypt supported connection records with authenticated encryption under the high-entropy move code, delivered separately from the archive and bearer link. Wrap the code with destination-managed encryption when needed for authorized background retries and purge it with the retained input. Permit non-credential import without the code and report reconnects. Require explicit per-item admin role and lock approval and reuse the existing password setup path.

**Rationale** — Editable profile JSON and a shareable download link cannot establish email ownership. Provider compatibility depends on the destination connector and, for OAuth, compatible client configuration. Destination user creation and retry need separate identity checks.

**Alternatives considered** — Raw provider secrets expose access when a link is shared. Encrypting with the source server key prevents cross-instance restore. Pre-pairing a destination prevents generic file exports. Blind restoration of role, lock and verification crosses the destination trust boundary.

## Ownership and fidelity

**Decision** — Serialize allowlisted DTOs by personal ownership. Import bookings with direct, owner-guarded Prisma writes, including eligible seat identifiers and external calendar references. Match event types by stable mapping first, then personal slug, with deterministic suffixes for unavailable slugs. Copy allowed images into the bundle when exporting and serve owned copies from destination storage. Use `packages/lib/server/avatar.ts` for existing avatar/banner support and extend local serving for event images as needed. Stage images with deterministic keys and attach only after validation.

**Rationale** — Booking creation services notify attendees and write calendar events. Existing booking pages resolve by UID and have conditional handling for a missing event type. Local image bytes keep the account usable after source shutdown.

**Alternatives considered** — Replaying create/reschedule handlers would cause side effects. Mapping source database IDs directly could associate other users' data. Referencing source asset URLs alone loses images at shutdown.

## Outbound requests and Cal.com

**Decision** — Centralize outbound migration fetches around the address classification in `packages/lib/ssrfProtection.ts`. Resolve and validate each destination and connect only to an approved resolved address while preserving TLS hostname verification. Honor administrator-approved private endpoints, prohibit metadata and other prohibited destinations, disable automatic redirect handling, and enforce a five-hop limit and a 60-second deadline per request including its response body. Keep Cal.com bearer authentication on its approved HTTPS origin only. Paginate profile/schedules/personal event types/hosted bookings using API v2 capabilities, validate returned ownership and available fields, and normalize into the same DTOs. Keep the key in memory during conversion and discard it when conversion ends. [Cal.com API v2 documentation](https://cal.com/docs/api-reference/v2)

**Rationale** — Approved self-hosted sources need controlled private connectivity. Conversion varies by API capability and cannot restore app keys. Constrained destinations and scrubbed diagnostics keep private URLs and secrets out of reports.

**Alternatives considered** — Default redirect following cannot enforce per-hop policy. Blocking every private address prevents supported self-hosted moves. A separate importer would diverge from shared conflict and retry behavior.

## Rollout and instrumentation

**Decision** — Register and seed the global `account-move` flag off for beta, and switch the shipped default for v6.5 GA while preserving explicit operator settings. Instrument counts and durations with low-cardinality outcomes, and use privacy-safe deployment cohorts or synthetic old-link probes to investigate cutover regressions.

**Rationale** — `packages/features/flags/config.ts` plus Prisma seed migrations already govern rollout. Release-controlled defaults keep dates out of runtime authorization logic. Source origins, account emails, booking UIDs and tokens are unnecessary in metrics.

**Alternatives considered** — Wall-clock enablement changes older installations without an upgrade. Raw URLs and booking UIDs make telemetry sensitive.
