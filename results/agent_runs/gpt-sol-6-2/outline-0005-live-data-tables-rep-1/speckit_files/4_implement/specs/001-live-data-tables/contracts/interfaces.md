# Interface contracts — Live Data Tables

Route names below are proposed Koa RPC names under `/api/`. Use existing authentication, schema, policy and presenter conventions.

| Interface | Input and authorization | Output and behavior |
|---|---|---|
| `dataConnections.list` | Workspace member, optionally document context for picker | Safe connection metadata including creator, type and availability. Picker additionally applies selection policy. |
| `dataConnections.create/update/delete/test` | Workspace admin, scoped IDs, validated proposed settings for test | Safe settings and credential presence, or sanitized GET status. Replace secrets through write-only fields. Audit management and internal reach changes. |
| `liveData.preview` | Document editor or eligible destination editor for a draft, source selection and mapping | Up to 50 rows with fields and editor-scoped diagnostics. Apply collection selection and destination policy. Persist no shared result. |
| `liveData.configure` | Document editor, occurrence ID and expected version for updates, source configuration | Opaque immutable version and safe block attrs. Existing bindings may retain authorized source use after a move. New bindings must pass current picker policy. Stale updates return conflict. |
| `liveData.results` | Authorized document/revision or public share and a bounded list of block IDs | Projected rows, update timestamp, limit notice and per-block state. Signed-in authorized document reads may queue cold loads. Public routes only read stored eligible results. |
| `liveData.refresh` | Document editor, saved block ID | Serve current attempt status or wait for shared in-flight retrieval. Resolve saved binding on server. Per-editor limit of 20 per minute for each of preview and refresh. |
| `liveData.inspect` | Document editor with saved block ID or author of draft preview token | Sanitized last attempt with status, headers, duration, parse result and up to 64 KB diagnostics. Generate cURL replay from redacted fields with placeholders for URL, headers or values as applicable. |
| `liveData.download` | Authorized document or share reader with download permission, saved block ID, displayed row indices/order and result version | CSV with configured visible columns. Resolve rows on server within the same result partition. Validate indices and stale versions. |
| Google grant and reassignment | Member starts OAuth for current workspace. Callback binds state to member/workspace and read-only scope. Editor claims a table with own grant. Workspace admin submits bulk reassignment with replacement consent. | Return safe grant status and per-table reassignment outcomes. Check range access with replacement grant before switching. Audit ownership changes without resource identifiers. |

Use `X-Outline-Reader-Email` and `X-Outline-Reader-Id` for approved personalized requests. Derive both from the authorized account. Public share reads use the existing share resolver for the request host, share, document and visibility ancestry. Resolve result partition server-side for all callers. Never accept a caller-supplied result key, owner identity or authorization partition.

`/data` opens the source, preview, mapping and interval flow. Read views show loading, unloaded, empty, ready, stale, truncated, source removed, setup required or signed-in-only states as appropriate. Editor controls surface diagnostics, reconnect/ownership actions and refresh. Local sorting and filtering never mutate document content. A rendering failure stays scoped to its block.

HTML and PDF export materialize eligible projected rows. Markdown emits human-readable rows plus versioned Outline metadata, and JSON carries portable configuration. Use explicit source reference kinds, safe mapping and refresh data. Sensitive source locators remain behind opaque references and require authorization on import. Personalized rendering in public shares and static export always uses the signed-in-only placeholder. Import or paste verifies source provenance and workspace scope before resolving an opaque reference, otherwise it records a setup-required block.
