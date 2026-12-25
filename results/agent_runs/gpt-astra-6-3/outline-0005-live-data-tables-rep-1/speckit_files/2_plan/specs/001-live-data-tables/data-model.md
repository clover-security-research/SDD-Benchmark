# Phase 1 data model

## Portable document state

LiveDataTable is a selectable block atom. Version 1 attributes are blockId (UUID), version, source (discriminated below), arrayPath (JSON Pointer, empty for root), columns (ordered unique nonempty key and display label pairs) and intervalMinutes (5, 15, 60 default, 360, 1440 or null for manual). Store no rows, tokens, approval proofs or attempts. Reject unknown versions for execution and preserve them inertly.

- connection — connectionId and relative path with optional query.
- link — absolute credential-free HTTP(S) URL and CSV or JSON format.
- sheets — spreadsheetId, canonical sheet identifier, A1 range and authorId. Derive display link from validated spreadsheet identity.

Validate through shared discriminated schemas and again server-side. Repair missing IDs and later duplicates via RepairPlugin. Give pasted instances fresh IDs and scope every lookup by canonical document UUID. Preserve attributes in revisions, templates, duplication and restoration. Restore only still-valid matching authority. Never assign authority by ID repair.

## PostgreSQL records

Use UUID primary keys, timestamps, team scoping and foreign keys where lifecycle permits. Replace JSON values atomically. Keep tombstones through retention and cascade result deletion on binding removal.

| Record | Fields, relationships and constraints |
| --- | --- |
| Team preference | reachInternalServices defaults to self-hosted true and cloud false, policy generation increments on change |
| DataConnection | teamId, creatorId, name, baseUrl, authKind, keyName, encrypted credential bundle, sendReaderIdentity default false, allCollections, generation, deletedAt. Index teamId and name. Unique connectionId/collectionId join for selected same-team collections |
| SheetsAccount | unique teamId/memberId, provider subject, encrypted access and refresh tokens, expiry, scopes, revokedAt, generation |
| SourceApproval | teamId, documentId, blockId, approving member, source kind, connectionId or accountId and spreadsheetId/sheetId plus approved rectangle, consent generation, revokedAt. Index accountId and connectionId. Keep historical scope evidence separate from portable content |
| TableBinding | unique documentId/blockId, teamId, config digest, generation, approvalId, state, freezeReason, frozenAt, expiresAt. Index approvalId and expiry. New instances require verified editor intent |
| RetrievalGroup | unique teamId/requestDigest, claimed sequence, leaseUntil, lastAttemptAt, nextDueAt, latest successful bounded encrypted normalized response and success time for authorized reuse. Index nextDueAt. Discard raw reusable data when scope expires or no automatic participants remain |
| TableResult | unique bindingId/audienceKey, groupId, compatibility digest, mapped JSONB rows, truncation reason, lastSuccessAt, lastViewedAt, lastPublishedSequence, status and safe error code. Index groupId/lastViewedAt. Use explicit shared sentinel or member UUID, never nullable uniqueness |
| Inspection | unique bindingId/audienceKey for latest saved attempt, sequence, sanitized request, response sample and outcome. Preview diagnostics exist only in initiating editor response and dialog memory |

## Authorization and transitions

1. An editor stages a server-side pending intent bound to actor, team, document, block, proposed digest and prior generation with short expiry. Validate availability and approval before accepting. Consume once when persisted content matches. A move retains the binding. A fresh copy, import or template starts unbound and must pass destination validation. A forged or mismatched node stays inert. Reject unauthorized configuration commands before changing the old node. Reconcile deletions and invalidate outstanding work.
2. Resolve named tabs to stable IDs and normalize ranges to inclusive coordinates. Require same spreadsheet, tab and containment on both axes. Resolve open bounds explicitly or reject ambiguous ranges. Only the author can enlarge approval with fresh consent. Takeover requires the new owner’s consent and verified read before atomic switch. Preserve old binding on failure. Update author attributes through normal collaborative edits with generation checks.
3. Build a canonical request digest over team, source kind and identity, source and network generations, normalized request including query, format, effective authorization scope, account generation, approved and requested Sheets coordinates, and audience including identity version. Exclude display mapping, interval and document-local IDs when rights are equivalent. Never expose keys externally. Compatibility additionally covers selected array and field keys. Reorder or relabel by key without changing success time. Never display incompatible snapshots.
4. Insert populates even manual tables. Automatic authenticated reads return compatible rows immediately and enqueue missing or due work. Share views only update shared activity. Every five minutes select eligible automatic participants viewed within seven days, using the shortest active interval per group. Recompute due time on interval or participation changes. For personal groups verify the actual reader still has access. Manual results only change on insertion or their own forced refresh.
5. Coalesce with Redis.ephemeralClient and a transactional group claim under NO_KEY_UPDATE. Recheck due time and lease, increment sequence and persist attempt time before I/O. Do not hold locks over network calls. Join concurrent loads and reuse fresh group data for newly eligible mappings. Forced requests bypass freshness, previews bypass publication. Suppress duplicate scheduled retries even on failure. Queue optional work non-fatally after commit and recover pending claims on subsequent scans.
6. Before dispatch, each hop and conditional publication revalidate feature, source, audience, membership, current document node, grant and generations. Lock affected rows in stable order and fence by group sequence and binding generation. Map independently. Success replaces rows and timestamp, including zero rows. Failure updates attempt status only, leaving compatible rows stale. Notify clients by invalidation without rows.
7. Disconnect freezes dated Sheets rows indefinitely until replacement or block deletion. Suspension/removal overrides disconnect, stops renewal and reads immediately, marks needs-owner and expires values 30 days from departure. Connection deletion similarly freezes permitted rows for 30 days from deletion. Enforce cutoff at read time even if cleanup lags. Clear group material and diagnostics on revocation, purge expired rows in batches, preserve placeholders. Successful verified reassignment cancels expiry and refreshes. Never fall back between audiences.
