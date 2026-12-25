# Phase 0 research

Decisions below resolve integration questions against this checkout. Product defaults follow [the assumptions](spec.md#assumptions).

## Authority and discovery

**Decision** Use one Django service for app and v1 commands. Resolve the authenticated user from session or API credential and recheck active WorkspaceMember and action role on every call. Apply project permissions to search, including indexed note text. Resolve explicit references in bulk by workspace and return only the placement projection.

**Rationale** The separate mounts in apps/api/plane/urls.py should share enforcement. A release collaborator can edit a specific note without receiving ordinary Issue update rights.

**Alternatives considered** Project-only resolution fails the five-project paste. Expanding Issue serializers would expose unrelated fields.

## Editing and ordering

**Decision** Store one sanitized note on Issue, derive plain text server-side with nh3 and Beautiful Soup, and compute fallback at read and freeze time. Reconcile automatic placements on label/map changes and before launch. Use an ordered workspace map and per-release manual overrides. Parse anchored decimal triples with arbitrary precision and store sortable decimal components.

**Rationale** This avoids copying contributor edits between drafts and handles versions beyond machine integer range.

**Alternatives considered** Per-release copies diverge. General SemVer parsing admits unsupported suffixes.

## Launch and dispatch

**Decision** Use plane/celery.py beat aligned to minute boundaries, a due index, transactional row locks and durable unique event records. Preprocess media on edit. Recheck eligibility under lock and freeze from current rows. Wake workers after commit and sweep missed work.

**Rationale** Beat and immediate actions can overlap. Persisted decisions survive restarts. Existing bgtasks/webhook_task.py and email infrastructure handle transport but cannot establish exactly-once remote receipt.

**Alternatives considered** Long-lived ETA tasks retain canceled schedules. Blind transport retries duplicate ambiguous sends. Require receiver event deduplication for retries, and quarantine uncertain non-idempotent sends for reconciliation.

## Media

**Decision** Reuse pinned connections and capped reads from plane/utils/url_security.py with a release-specific per-hop policy and total deadline. Add Pillow via uv for bounded raster decoding and re-encoding, as no direct decoder is declared. Keep copies private.

**Rationale** A generic filename or content type cannot establish image validity. Early processing avoids holding publication locks during network transfers.

**Alternatives considered** Browser hotlinks disclose readers. Changing global URL allowances would affect unrelated integrations.

## Space and identity

**Decision** Use Space SSR and explicit React Router routes, a Space iframe and customer-server RS256 proofs verified by PyJWT with an admin-configured public key. Separate authorized overlays from reusable public responses. Use same-site Plane sessions where available, with a top-level Plane sign-in handoff issuing a short-lived, single-use session exchange code when embedded cookies are unavailable.

**Rationale** The visible embed key selects a workspace. Only the customer's server can attest to audience claims. Session preview and customer eligibility are independent.

**Alternatives considered** Client-supplied groups are untrusted. Varying shared HTML by cookie risks stale private content. A client-only feed cannot serve RSS clients.

## Delivery and measurement

**Decision** Use workspace-scoped subscriber records, opaque consent tokens, and Intake plus IntakeIssue creation in the same transaction as feedback. Count opens through opaque first-open receipts when permitted.

**Rationale** Consent can change after launch. Mail clients may block or proxy images, so opens are estimates.

**Alternatives considered** Sending to all signups ignores consent. Forwarding mail to Intake cannot confirm creation synchronously.
