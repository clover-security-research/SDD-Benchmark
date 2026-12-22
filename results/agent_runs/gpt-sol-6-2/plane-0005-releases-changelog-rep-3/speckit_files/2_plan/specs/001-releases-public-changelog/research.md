# Research — Releases & Public Changelog

## Workspace domain and authorization

**Decision** — Add a workspace release domain to Django with shared authorization and write services for session and API-token callers. Workspace owners of a release, assigned editors and workspace admins manage content as specified. Submission and publication check release assignment independently of workspace admin status. Paste resolves only through workspace-filtered queries, while picker queries also require project membership.

**Rationale** — Plane separates session endpoints in `plane/app`, external integrations in `plane/api`, and public endpoints in `plane/space`. A scoped attachment mutation can update the shared work-item note and both activity histories atomically.

**Alternatives considered** — Project cycles would require cross-project membership workarounds and cannot express workspace editorial ownership or publication.

## Publication and delivery

**Decision** — Sweep due rows with Celery beat every 10 seconds and dispatch immediate requests through the same worker path. Parse IANA local times to UTC, require an offset for ambiguous times and reject gaps and past times. Stage rendering and image imports before the final transaction. Use a revision fence to retry if source content changes, and lock the release during final eligibility, snapshot and outbox commit. Freeze the subscriber cohort at publication and recheck subscription state before delivery.

**Rationale** — PostgreSQL provides a durable transition and Celery supports repeated dispatch and recovery. Persisting per-recipient and per-event delivery keys makes concurrent attempts converge. Pre-stage images for scheduled releases, leaving time for edits and finalization. Instrument the publication deadline separately from downstream email latency.

**Alternatives considered** — Long-lived broker ETA messages make cancellation and recovery harder. Sending email inside the release transaction creates ambiguous outcomes. Existing SMTP alone cannot guarantee exactly-once delivery after an ambiguous handoff. Require a transport that honors a stable idempotency key or provides authoritative lookup before retrying ambiguous sends. Use Plane's email templates and delivery configuration, extending the announcement transport where needed. Validate this capability for each rollout environment before enabling subscriber delivery. Webhook retries carry the same event ID for consumer deduplication.

## Rendering, audience and caches

**Decision** — Store sanitized snapshot content and host images on Plane. Use one server-side projection rule for Space, RSS, email and widget. Match any audience at a single level and every restricted ancestor level. Preserve restricted references to retired audiences. For anonymous reads key shared cache entries by workspace, surface, route and public revision, with widget key validation ahead of cache hits. Route authenticated previews, identified reads and reader-local state through private responses.

**Rationale** — Shared projection removes divergent filtering paths and protects parent restrictions, aggregates, media and metadata. Revision changes at publication, correction or archive allow fresh responses without waiting for cache expiration.

**Alternatives considered** — Live joins would let work-item edits alter announcements. Client-side filtering or sharing caches across identity modes could expose restricted data.

## Rich text and image imports

**Decision** — Reuse Plane's rich-text editor representation and storage integration, with a release-specific media authorization path and server-side sanitized publishing projection. Import from supported direct image links and provider export URLs that the configured policy permits. Instance policy sets allowed destinations and authorized intranet exceptions; workspace settings may narrow it. Use bounded, isolated fetches and validate content before hosting, with safe diagnostics and placeholders for failures.

**Rationale** — Work-item authors retain existing editing behavior and all external requests stay within instance policy. Storage access follows the visibility of the published entry or workspace preview session.

**Alternatives considered** — Linking source images directly compromises availability and embargo. Workspace-only destination configuration cannot enforce the instance trust boundary.

## Widget identity and rollout

**Decision** — Serve a small loader and isolated Space-hosted frame. Use a rotatable public embed key and separate per-workspace secret for signed HS256 identity assertions with explicit issuer, audience, workspace and expiry validation. Use customer user ID as the stable identified reader key. Use a random browser-local token for anonymous state and batch reader state separately from cached entries. Use existing instance configuration plus workspace entitlements, with Cloud dates as rollout milestones and an instance switch on self-managed 1.15.

**Rationale** — The frame isolates styling, preserves host color-scheme preference and avoids distributing identity credentials to browsers. Entitlements allow pilot and GA rollout using the same implementation.

**Alternatives considered** — A public key shared with signing grants identity forgery. Bundling the editor application into customer pages expands payload and styling conflicts.

## Defaults resolved for implementation

- Release names and versions are required. Target date is nullable. Stable URL keys are allocated from the original version, scoped to the workspace, and retained after corrections.
- Count visible rich text in Unicode code points including meaningful paragraph breaks, excluding markup. A shared server validator is authoritative.
- Equal version and date sort keys break ties by release ID. Use inclusive target-date range filters.
- Use release rows as widget entries, with section and item visibility projected within each entry. Track reactions against the release or its visible entry IDs and mark only the opened widget entry read.
- Corrections preserve approval history. An approval remains valid after a name change but a different version requires approval for that version or a current bypass. If a scheduled release becomes ineligible, return it to draft with activity. Apply current workspace policy and validate the scheduling actor's current publication permission.
- Suppress empty containers whose only content was filtered out. A release may remain public if its own public body or at least one public section intro or item remains.
- Capture reporting via existing operational instrumentation and aggregate product events. Measure email opens only where delivery tracking is enabled and measurable.
