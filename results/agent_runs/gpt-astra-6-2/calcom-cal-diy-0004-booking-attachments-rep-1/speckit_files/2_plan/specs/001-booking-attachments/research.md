# Phase 0 research — Booking Attachments

These decisions apply to the web booking flow on this checkout. Paths below are relative to the repository root.

## Storage and byte limits

**Decision.** Use immutable private blobs. Keep bytes in PostgreSQL by default and provide an operator-selected S3-compatible adapter. Persist the backend and object identifier on each blob so changing the write default preserves existing reads. Use a random key independent of user filenames. For S3, use the maintained client SDK with server-only configuration for bucket, region, endpoint and credentials. Request approval for its direct workspace dependency during implementation. Interpret the default 25 MB as 25,000,000 bytes, with an exact positive integer byte override. Document the unit in operator settings.

**Rationale.** PostgreSQL is already required by `packages/prisma/schema.prisma`. Shared immutable bytes allow independent resource snapshots, recurring occurrences and cross-host reuse. Count bytes while streaming and publish the blob only after validation. Enforce request size limits at ingress and in the adapter. Paginate inventory and select metadata separately from contents. The 40-seat acceptance scenario can reach 200 full-size files.

**Alternatives considered.** A public bucket prevents prompt revocation. Duplicating bytes for each resource copy increases storage and makes aggregate usage misleading. A filesystem default adds a persistent volume requirement. Base64 in booking responses would push documents into ordinary booking reads and communications.

## Imports and remote destinations

**Decision.** Start provider-specific resolution for recognized Google Drive, Dropbox, OneDrive and Box share URLs. Use direct HTTP(S) for ordinary URLs, including Nextcloud downloads. Use absolute network URLs, explicit redirect handling, a finite hop limit, and one 60-second budget across resolution, redirects and streaming. Use the async webhook destination policy in `packages/lib/ssrfProtection.ts` for the original URL, every provider-generated request and each redirect. Connect to a policy-checked resolved address while preserving host verification. Fail closed if no approved destination can be resolved. Preserve self-hosted support for internal HTTP file hosts under the same operator policy. Send no application cookies or credentials.

**Rationale.** The shared helper distinguishes hosted and self-hosted settings. Its general-purpose image and avatar allowances are outside the network import contract. Detect login/permission HTML even on successful status, check the sanitized response filename (then final path segment) against the extension list, retain the supplied media type, and bound actual bytes independently of Content-Length. Store safe error category and remote status if available. Keep raw links in restricted transient job input only, scrub them at terminal state, and log domain, status and duration.

**Alternatives considered.** Automatic redirects skip per-hop decisions. Keeping the remote URL as the delivered file would lose the document if its owner withdraws the source. Retrying failed replacements by discarding the original would break existing links.

## Commit boundaries and scheduling

**Decision.** Persist claims, resource copies, pending imports and durable notification intent in the same transaction as the booking or seat. Keep network and S3 operations outside it. Give each import a generation so stale completions cannot publish after removal, retry or replacement. Dispatch immediately after commit with durable retry and recovery using the database-backed tasker pattern in `packages/features/tasker/internal-tasker.ts` and `packages/features/tasker/api/cron.ts`. Jobs carry row IDs. First-message delivery becomes eligible when all initial imports settle or the booking reaches 90 seconds from creation. Wake delivery on completion and schedule a deadline wake-up. Skip the wait for bookings without imports. Use the same idempotency key for both wake-ups.

**Rationale.** The local tasker works without a hosted queue. Immediate dispatch serves live bookings while persistence covers process restarts. A bounded, authenticated daily cleanup follows `apps/web/app/api/cron/` conventions. Read-time expiry closes access between runs. Lock the candidate blob and recheck live references when queuing physical removal. Use retryable, idempotent backend deletion and reconcile orphaned temporary writes.

**Alternatives considered.** Waiting on downloads inside a booking transaction holds locks across external network I/O. Cron-only startup delays ordinary imports. Untracked fire-and-forget work can disappear after a successful booking response.

## Authority and presentation

**Decision.** Resolve every file request from a booking or seat capability, an assigned-host session, or an organizer session. For reuse, require proof bound to the source attendee plus matching email. A seat capability can establish that seat's identity. A shared booking capability alone cannot distinguish multiple attendees. Use verified mailbox proof where the original credential lacks that binding. Admin cleanup receives its own metadata projection. Serve inline originals with a sandboxed opaque origin, restrictive Content Security Policy, no sniffing, no referrer and private no-store caching. Force a named download when safe native inline rendering cannot be guaranteed. Never put a storage locator in a booking projection.

**Rationale.** Numbering is intentionally predictable. Booking scope, active membership and lifetime must be rechecked at each read, including previously issued email and webhook links. Active content such as SVG must remain byte-identical without gaining access to the application. Recording actor email from verified identity where available, or explicitly attributed booking context otherwise, distinguishes provenance from authorization.

**Alternatives considered.** Possession of a number or a matching typed email provides no proof. Giving broad admin access to the participant DTO exposes more than the clinic permits. Sanitizing an uploaded file changes its bytes.
