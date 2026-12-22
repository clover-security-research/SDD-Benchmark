# Live Co-edit interface contracts

All new interfaces are gated by `FEATURE_COEDIT` and the deployed rollout stage. Reuse the API's workspace/project/page path conventions. Routes below are relative to the existing API or live prefix. Each handler resolves current access independently and returns existing scoped denial responses without document data.

## WebSocket and durable update submission

The existing `/collaboration/` WebSocket authenticates the session and resolves the canonical page and read/write capabilities. A flagged protocol handshake selects the durable flow. The server returns confirmed baseline or catch-up data and a revision. Submit messages include a stable submission ID and binary Yjs update. The server rejects client identity overrides, malformed or oversized messages and forbidden writes. The server validates Yjs changes before committing and rejects unauthorized shared fields.

A successful submission returns the ID and committed revision. Replaying the same ID and payload under current write access returns its original receipt. Reusing an ID with different bytes returns a conflict. Failed persistence yields a retryable error and no confirmation. Broadcasts carry committed revision and update bytes. Clients merge idempotently, reconcile gaps and keep pending data until commit receipts arrive. Read revocation, deletion or session expiry stops protected fanout and closes the session. Write revocation rejects further submissions and permits a read-only session if current read access remains.

## Presence and published view

Authenticated readers receive active participants and eligible recent join, leave and section events at entry, followed by scoped changes. Cursor and selection are ephemeral. Clients submit location only. Published viewers get an aggregate active participant count on the published read surface. They do not join the authenticated awareness channel.

## Embed resolution

A page renderer resolves references in the page or selected version through an authorized server read using its existing page context. Each block response contains permitted current content and an opaque freshness marker, or the shared neutral placeholder. Active readers refetch conditionally and reauthorize on refresh. Resolve every nested target under the same audience context, including in history and PDF.

## Versions

Keep existing `GET .../versions/` and `GET .../versions/{versionId}/` for readers. Add `POST .../versions/{versionId}/restore/` for writers. Each restore action carries a stable request ID and returns the committed revision and preserved pre-restore version ID. Dedupe retries under current access. Reject a foreign version through the existing scoped lookup.

## PDF

Extend `POST /pdf-export/` with page identity and optional layout identity for co-edit page exports. Load the latest confirmed cut server-side. Return a PDF or actionable validation error. Default export remains available after layout failure. Portal uses verified published context. Vault uses an authenticated archive principal scoped to its job and targets. Caller-supplied scope is never sufficient. Evaluate layouts with a one-second deadline, no external I/O and an allowlist of fields and styles. Use approved asset identifiers and enforce host, redirects, byte, decode and time limits server-side. Unavailable assets render placeholders.

## Stateless mobile catch-up

Add `GET workspaces/{slug}/pages/{pageId}/changes/?resume={token}`. A successful response specifies `mode` (`updates` or `baseline`), replay bytes or baseline bytes, a signed resume token, and whether more retained updates remain. HTTP encodes binary as base64. Authorize before returning data. A current token returns an empty update set. A missing token or valid but expired token returns a current baseline. An invalid or foreign token yields a recoverable 400 with no unrelated page data. The returned token covers exactly the returned state. A client with local edits merges the baseline into its existing lineage before replaying its pending queue.
