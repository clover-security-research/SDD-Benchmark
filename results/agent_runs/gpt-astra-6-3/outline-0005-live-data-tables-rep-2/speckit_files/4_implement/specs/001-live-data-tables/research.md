# Phase 0 decisions

## Document authority

**Decision** — Store a versioned ProseMirror atom and reconcile its source binding on the server. Resolve the current document as in server/routes/api/documents/documents.ts, including loadPublicShare and host team context.

**Rationale** — A document revision can restore settings. A share can cover descendants. Neither a pasted UUID nor an old result proves current access.

**Alternatives considered** — Embedding rows in Y.js leaks personalized data and creates revisions on refresh. A mutable settings pointer loses historical configuration.

## Retrieval and reuse

**Decision** — Build a table-specific GET adapter beside server/utils/fetch.ts, use @fast-csv/parse and bounded JSON decoding, and persist equivalent results in PostgreSQL. Use Redis.ephemeralClient for short coordination leases and database generations to reject late writes.

**Rationale** — The internal network exception belongs only to tables. One durable result serves different projections through cache eviction. A five-minute worker can scan indexed due records independently of browser sessions.

**Alternatives considered** — Browser fetch exposes credentials. A per-block job duplicates requests. Redis alone loses dated results. Treat the selected array as part of the request because it determines pagination cutoffs.

## Identity and handover

**Decision** — Use a dedicated Google Sheets service on IntegrationAuthentication with encrypted tokens and spreadsheets.readonly consent. Track immutable account identity separately from renewable tokens. Require successor acceptance for each proposed batch.

**Rationale** — Existing server/models/IntegrationAuthentication.ts supports expiry and token refresh. Workspace login does not imply user consent to publish Sheets. Termination freezes published data immediately.

**Alternatives considered** — A shared Google credential or automatic takeover on edit changes whose access is used. Continuing reads during grace conflicts with offboarding.

## Product defaults and rollout

**Decision** — Use /data, 5,000 rows for every source, relative share times and visible filtered CSV. Treat public URLs and block paths as publishable input. Require secrets in admin credential fields. Gate by UTC dates and a server-managed design partner team allowlist, with the operator switch taking precedence.

**Rationale** — These choices implement the specification assumptions without granting early access by client clock. Keep a disconnected snapshot until replacement or removal. Apply the 30-day deadline to deletion and offboarding even after disconnect.

**Alternatives considered** — Separate Sheets limits complicate predictable exports. Client-only flags leave workers running. Anonymous personalization lacks an authenticated identity.
