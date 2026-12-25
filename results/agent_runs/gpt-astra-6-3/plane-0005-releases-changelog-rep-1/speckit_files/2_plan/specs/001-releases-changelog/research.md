# Phase 0 research

The following decisions resolve the design choices left open by [the specification](spec.md).

## Workspace boundary

**Decision** — Use a shared Django service beneath plane.app and plane.api. Resolve the active workspace role of the authenticated actor on each operation. Scope searches to joined projects and exact lookups to live workspace Issues. Parse trusted Plane URL shapes locally, bulk query UUIDs and project-code/sequence pairs, then deduplicate by Issue ID.

**Rationale** — Project permissions alone exclude legitimate cross-project additions. A narrow projection and dedicated note mutation preserve project boundaries. Use the same policy for delegated credentials with their own scope checks.

**Alternatives considered** — Workspace-wide autocomplete exposes unrelated titles. Fetching pasted links adds unnecessary network dependencies.

## Rich text and media

**Decision** — Reuse Plane editor HTML, BeautifulSoup for paragraph extraction and nh3 with a minimal formatting allowlist. Count normalized rendered Unicode code points including line breaks. Prepare private copies asynchronously at edit time keyed by source revision. Extend plane/utils/url_security.py pinned fetching and capped streaming with a release-specific deployment policy intersection, cumulative deadline and address range checks. Add a pinned Pillow dependency via uv for bounded decode and safe re-encoding if absent at implementation.

**Rationale** — Early copying keeps network delays outside the launch transaction. Treat unfinished copies at launch as logged placeholders. Validate every resolved address and redirect, retain TLS hostname checks, forbid credentials, ambient cookies, local metadata and loopback, and reject active formats and oversized decoded images. Support direct downloadable provider exports without provider sessions.

**Alternatives considered** — MIME checks reject valid generic files and accept misleading labels. Live remote embeds disclose reader visits. Broadening global fetch permissions affects unrelated features.

## Publication and delivery

**Decision** — Use zoneinfo round trips for both folds, UTC comparison, minute-aligned Celery beat in plane/celery.py and PostgreSQL locking. Store one event and durable delivery intents with publication. Reconcile pending work after crashes. Add a release selector to db/models/webhook.py and dispatch through bgtasks/webhook_task.py with a stable event ID.

**Rationale** — Concurrent manual and scheduled attempts share one commit boundary. Existing SMTP cannot guarantee exactly-once receipt after an ambiguous acknowledgment. Require a sender supporting durable idempotency keys and status reconciliation for retryable launch mail. Hold ambiguous sends for reconciliation, never blindly resend. Test that capability before rollout.

**Alternatives considered** — Countdown jobs go stale after cancellation. A Celery task ID or database sent flag alone cannot deduplicate external effects.

## Reader trust and caching

**Decision** — Use Space SSR for public HTML and an XML resource route. Load session preview independently through authenticated Plane endpoints. Use a Space iframe with origin-checked messaging and short-lived PyJWT assertions signed by customer servers using a separate workspace secret. Use opaque local anonymous IDs for reactions. Cache immutable public fragments internally behind live authorization and revision checks.

**Rationale** — Space has a generic project route and configurable basename. Explicit routes and base-aware URLs avoid collisions. Cross-site cookies can be unavailable, so staging preview uses a Plane-session-authorized popup and a single-use, origin-bound exchange. Customer identity never grants preview.

**Alternatives considered** — Shared personalized SSR, URL tokens and trusting snippet attributes risk cross-reader disclosure. Public key rotation must take effect even on a cache hit.

## Integration and assumptions

**Decision** — Reuse the Issue and IntakeIssue pattern in plane/space/views/intake.py through a service using a configured workspace project and system actor with requester metadata. Use InstanceConfiguration for deployment controls, separate workspace settings from instance ChangeLog. Interpret rollout dates at UTC midnight and use an explicit cloud beta workspace allowlist. Existing paused schedules require an admin resume action. Count unread across the widget's visible twenty.

**Rationale** — The existing Intake view assumes a board and Plane user. Customers have neither. Retaining paused schedules prevents silent launches after re-enablement.

**Alternatives considered** — Creating customer Plane accounts grants unnecessary access. Automatically choosing another project violates routing intent.
