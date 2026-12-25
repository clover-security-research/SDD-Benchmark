# Koa RPC contract

POST JSON under /api with Outline authentication, CSRF, validation middleware, policy checks, presenters and standard error envelopes. Success returns data. IDs are UUIDs after document slug resolution. Reject unknown fields. Never cache responses publicly. Check the feature gate first.

| Method | Input → data | Authority |
|---|---|---|
| dataConnections.list | pagination → name, id, sign-in kind, creator, availability | member, optionally restrict picker by editable document |
| dataConnections.info/create/update/delete | id as applicable, settings per model for writes → safe settings or deletion acknowledgment | admin only, omit unchanged secrets on update, require replacement on auth change |
| dataConnections.test | draft or saved id with overrides → GET base status, elapsed time or safe error | admin only |
| dataConnections.setInternalAccess | enabled → effective setting | admin only |
| dataTables.preview | documentId, draft settings, optional existing blockId → array paths, headings, first 50 rows, masked attempt | editor, never publish preview |
| dataTables.bind | documentId, blockId, settings, expected generation, optional useMyAccount → approved node and generation | editor, check selection or existing binding, verify takeover before commit |
| dataTables.results | documentId, blockIds, optional shareId → entries per current block | document read or covering share, saved only in share context |
| dataTables.refresh / inspect | documentId, blockId → forced result or latest masked attempt respectively | editor, own audience only |
| dataTables.csv | documentId, blockId, visible keys, filter, sort → UTF-8 CSV attachment | read and download policy, saved only |
| dataTables.needsOwner / proposeTransfer | pagination or binding IDs and successorId → affected list or pending batch ID | admin |
| dataTables.acceptTransfer | batchId, accepted IDs → individual success or safe failure | named active successor with connected account |
| dataTables.googleStatus / disconnect | empty → connected state | current member only |

Start Google consent at /auth/google-sheets and finish at /auth/google-sheets.callback with session-bound single-use state, team and member validation and read-only scope. Disconnect disables local access before provider cleanup.

Bind stages approval until matching document content commits. Reject concurrent changes with conflict and reload. Populate once on activation. Reject removed blocks, revoked shares and inaccessible documents before result lookup. Enforce separate rolling 20/minute/user counters on preview and refresh with 429 and Retry-After. Never accept caller-specified reader, destination overrides on reads or result keys.

Each result carries blockId, state, ordered configured columns, projected rows, lastSuccessAt, partial reason and safe warning where applicable. States include fresh, refreshing, stale, unavailable, unloaded, sign-in required, source removed and reconnect. Never return raw upstream errors to readers. CSV repeats the client’s case-insensitive substring filter and stable column sort over authorized rows, rejects hidden keys, quotes cells and neutralizes spreadsheet formulas.

Inspect includes method, URL with query, request/response headers, status, elapsed milliseconds, first 64 KB of body and parse outcome when available. Redact before storage, including query keys, authentication, cookies, identity and echoed secrets in body or errors. Omit unsafe fragments when masking is uncertain. Generate shell-quoted cURL from sanitized fields with explicit placeholders. No raw request logging.
