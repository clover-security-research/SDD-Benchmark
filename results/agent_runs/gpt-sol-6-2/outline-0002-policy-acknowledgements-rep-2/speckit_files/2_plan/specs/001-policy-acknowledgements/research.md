# Research findings

## Coverage and sharing

**Decision.** Freeze the eligible root and descendant UUIDs at creation. Claim each covered UUID in PostgreSQL inside the activation transaction. Resolve explicit users, selected groups and Everyone independently, deduplicate, and run existing document policies against recipient-scoped memberships. Reuse the ordinary direct read grant flow in `server/routes/api/documents/documents.ts` with current owner permissions. Write missing grants only where authorized, preserve stronger memberships, and retain grants after campaign changes.

**Rationale.** The database claim arbitrates overlapping packs during concurrent sends. Ordinary sharing keeps grants visible and respects workspace access rules. Membership and access can change after activation, so the synchronous review, submit and delivery paths recheck both. Use membership and document events as in `CollaborationAuthorizationProcessor`, with bounded reconciliation to repair missed events. A blocked new addition waits for an authorized grant or access restoration. A revoked existing grant requires restoration through ordinary sharing.

**Alternatives considered.** Preview-only overlap checks race. Capability-only access bypasses ordinary sharing. Regranting on every reconciliation would undo intentional revocation.

## Review and immutable text

**Decision.** Snapshot the title and canonical published ProseMirror content plus document update time. Identify materialized versions by a stable content fingerprint within a document. Read the current published state using the document collaboration persistence path and serialize review validation against document writes. Use the round starting snapshot when no responses represent the document in exports. Managers explicitly select a retained version per document.

**Rationale.** `server/models/Revision.ts` represents historical content, but `RevisionsProcessor` creates revisions asynchronously and live document retention can differ from evidence retention. Store independent snapshots with durable attachment dependencies when needed to reproduce the policy. Compare the version on first submit and return a fresh review when the text changed. For an authorized retry within the active round, return the original receipt before checking for newer text.

**Alternatives considered.** Linking only to revisions can miss the version actually reviewed. Exporting current content would break evidence reconciliation.

## Signed-out access and concurrency

**Decision.** Sign purpose-bound recipient and round credentials with a dedicated signing context and a durable revocation generation. Exchange the link for a short-lived, request-scoped review session, then use an explicit CSRF-protected POST. Scope the credential to the frozen pack, with per-document authorization on each read or submit. Use generic invalid-link responses, rate limits, private no-store responses and a no-referrer policy. Redact credentials and avoid third-party resources on review pages.

**Rationale.** A link open is read-only for acknowledgements. A new round or recipient removal invalidates old credentials, including after re-admission. Disablement blocks reads and writes while in effect. Lock request state for response and lifecycle transitions and enforce a unique response key so concurrent first writes have one winner.

**Alternatives considered.** One-click mutation on GET is unsafe with mail scanners. Session-only confirmation excludes signed-out recipients.

## Delivery, reports and rollout

**Decision.** Use Bull tasks, the existing cron registration, after-commit dispatch and durable delivery intents. Use workspace-local calendar slots with UTC fallback. Keep recipient data behind dedicated presenters and emit permission-filtered aggregate invalidations for clients to refetch. Reuse `FileOperation`, the storage layer and `ZipHelper` for exports with a protected download path. Add a Unicode-capable Node PDF renderer with embedded fonts and test wrapping, glyphs and extraction.

**Rationale.** Jobs can retry independently of committed responses. Stable intent keys and final eligibility checks suppress duplicate and obsolete sends. Existing browser printing requires a client, and the server PDF converter handles import. Keep generated artifacts on normal export expiry, with repeatable exports from long-lived evidence. Add a Team preference backed by deployment entitlement and cohort configuration so self-hosted use works without a cloud service. Wire assistant tools through the scoped registration in `server/mcp/index.ts`.

**Alternatives considered.** Per-recipient delayed jobs are harder to reschedule and reconcile. Browser rendering adds a worker runtime requirement. Embedding recipient details in the websocket event would expose report data.

## Choices carried into design

Use the workspace-local date for reminder deduplication across rounds, while initial invitations are keyed by round. Interpret each deadline as a calendar date and close at the start of the date 30 calendar days later. Preserve current audience participation across temporary access loss and show the blocker to owners. A recipient who is removed and later returns in the same round keeps prior responses. Reject oversized automatic expansion as a batch and surface the blocker to the owner. Keep evidence through workspace deletion in a restricted retention store within the same PostgreSQL schema, with normal report access available only while the workspace exists.

Use an explicit group manager assignment for the briefing surface, including when Everyone is targeted. Add a validated IANA workspace time zone preference with UTC fallback. Replace the existing Features redirect in `app/routes/settings.tsx` and preserve the canonical AI route. Use server-side entitlement and cohort configuration for cloud availability.
