# Research — Booking Attachments

## Persistence and storage

- **Decision:** Use Prisma/PostgreSQL for metadata, transactional claims and an instance-wide sequence. Store binary objects behind a streaming interface with a built-in PostgreSQL backend using bounded chunks and an operator-configured private S3-compatible backend. Store immutable objects under opaque keys. Keep deletion jobs in PostgreSQL until physical deletion succeeds.
- **Rationale:** Database storage works across web and task workers on self-hosted deployments without shared disks. Immutable objects support atomic metadata swaps and independent copies. Chunking bounds application memory, including in the 40-seat scenario.
- **Alternatives considered:** Local filesystem needs a shared persistent mount. Inline base64 increases size and couples binary reads to booking queries. Browser-direct bucket writes complicate staging validation and introduce deployment-specific CORS.
- **Decision:** Use a narrow Node HTTP and crypto implementation for the private S3 object operations, validated against a real S3-compatible test service. A maintained SDK is an alternative if dependency approval is obtained during implementation. Use configurable endpoint, region, bucket and credentials with private path-style access. Interpret the default 25 MB as 25,000,000 bytes consistently.
- **Rationale:** Compatible installations may use custom endpoints and regions. A single explicit byte count keeps UI and server validation aligned.
- **Alternatives considered:** Treating MB as MiB and making different assumptions at ingress and import.

## Booking transaction and lifecycle

- **Decision:** Add a dedicated attachment question variant to existing event booking fields, but submit opaque staging references and link intents in a dedicated booking payload. Persist claims, booking or seat association, resource snapshots and outbox work in the booking transaction. Use each occurrence as an independent destination and consume the shared staging references once for the recurring operation. Preserve files across reschedule against the replacement booking/seat mapping.
- **Rationale:** Generic answer serialization reaches notifications and APIs. Dedicated records provide permission checks, independent retention and stable file identity. Use DB locking and operation idempotency to enforce limits and survive retries.
- **Alternatives considered:** JSON answers holding URLs or server paths, post-commit claims, and copying to new file numbers on reschedule.

## Authorization and reuse

- **Decision:** Resolve host, ordinary attendee, seat attendee, explicit subscriber or operator capability on each request. Issue scoped opaque credentials where existing booking identifiers lack the required scope. Email challenge grants for reuse bind normalized email, source, destination and actor session and expire after 15 minutes. Use generic issuance and lookup responses, bounded attempts and single-use challenges.
- **Rationale:** Seat and subscriber isolation must survive link forwarding between surfaces, and destination access does not establish control of a prior uploader address.
- **Alternatives considered:** Treating a file number, shared booking UID or typed address as an access credential. Requiring account creation would exclude guest attendees.
- **Decision:** Stream through an authorized app endpoint, inline only an explicit allowlist of safe types with independent content classification, and use a sandboxed response, private no-store caching and nosniff. Force download when classification is uncertain or the format is active.
- **Rationale:** Reported media type is informational. Access checks at the endpoint preserve revocation and consistent headers across backends.
- **Alternatives considered:** Public object URLs and redirecting straight to presigned paths with separately managed lifetimes.

## Link imports

- **Decision:** Use provider-specific shared-link resolution with direct HTTPS downloads and an operator allowlist for approved internal HTTP(S) origins. Apply the repository's outbound policy primitives in `packages/lib/ssrfProtection.ts`, extending the attachment transport as needed to validate each actual connection and redirect. Cap duration at 60 seconds across resolution, redirects and body transfer, enforce byte limits while streaming, and derive sanitized names from response disposition or final URL.
- **Rationale:** Background work preserves booking completion. Destination checks must cover provider redirects and actual connections, while approved internal services retain a narrow operator-controlled path.
- **Alternatives considered:** Synchronous imports, browser-side fetches and blanket trust for any provider or private network. Interactive provider sign-in is outside shared-link import, with inaccessible shares reported as recoverable failures.

## Delivery and retention

- **Decision:** Build one recipient-aware ready-file projection and adapt it to email, calendar and signed webhooks. Put first-email dispatch behind a durable import settlement or 90-second deadline, starting at booking commit and preserving existing payment and confirmation event semantics. Release each first email once, then use normal reschedule notifications and attachment-change events.
- **Rationale:** Central visibility rules avoid channel drift. Durable state allows worker restarts, incremental imports and sending a snapshot of what is ready at the deadline.
- **Alternatives considered:** Waiting in the booking request and creating separate visibility logic for each channel.
- **Decision:** Run daily expiry through existing cron/task infrastructure. Use end time plus 90 days for ordinary booking files and terminal transition time plus 30 days for cancelled/rejected files. Persist a terminal timestamp for applicable transitions and use the new end time on reschedule. Track logical active usage separately from pending physical deletion retries.
- **Rationale:** Status timestamps and deletion retries keep retention deterministic without exposing removed files or requiring a backfill.
- **Alternatives considered:** Using last-updated time, request-triggered cleanup and counting staged objects as organized booking usage.

## Rollout, jobs and reporting

- **Decision:** Use the existing feature flag registry and scoped operator assignments for the 9 February 2027 beta, then change the default on 16 March 2027 while retaining an operator override. Gate actions, projections and delivery server-side. Leave cleanup running.
- **Rationale:** Release operations control cohorts and can stop serving files immediately. Existing booking forms and payloads continue to work without attachment data.
- **Alternatives considered:** Calendar-date checks on requests and client-only flag checks.
- **Decision:** Use durable task records plus a continuously running deadline-aware worker with a sweep for stranded jobs. Schedule import and first-email work at commit. Give deadline dispatch priority over import work and permit independent execution under load. Provision and monitor this worker for deployments enabling the flag.
- **Rationale:** The existing minute cron and disabled regular async-email path cannot alone guarantee the 90-second release. This target bounds attachment-induced wait; delivery provider outages still use existing retry behavior.
- **Alternatives considered:** In-request waits and relying on serial minute cron ticks.
- **Decision:** Use existing booking audit conventions, privacy-safe counters and operator reporting. Keep source domain, duration and outcome for imports and track active event types, bookings with files and resource downloads. Measure support-thread and Fernwood follow-up outcomes through existing reporting and design-partner counts.
- **Rationale:** FR-017 and SC-001–003 require operational and adoption evidence across systems.
- **Alternatives considered:** Storing document metadata in analytics or interpreting a successful test run as evidence of adoption.
