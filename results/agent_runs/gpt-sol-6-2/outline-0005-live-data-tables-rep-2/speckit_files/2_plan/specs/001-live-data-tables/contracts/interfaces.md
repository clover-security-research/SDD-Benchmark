# Live Data Tables interfaces

## Koa RPC

Use existing JSON RPC envelopes, validation middleware, canonical document IDs, policies and presenters. Session authentication applies to credential operations. Check the instance and workspace rollout gates before work.

| Proposed operation | Request and response | Access |
| --- | --- | --- |
| dataConnections.list | Optional collection and pagination. Return name, ID, type, creator and availability. | Workspace member. Picker uses current collection availability. |
| dataConnections.info/create/update/delete/test | ID or candidate config. Test issues bounded GET to base URL and returns sanitized outcome. Present auth mode and secret presence, with write-only replacement inputs. | Workspace admin. |
| dataConnections.updateSettings | Internal-service access preference. Return effective setting. | Workspace admin. Audit change. |
| liveTables.preview | Document ID and candidate config, with optional existing block ID. Return column candidates, up to 50 projected rows, outcome and preview attempt handle. | Document editor. Enforce source selection policy for new bindings and the actor's preview limit. |
| liveTables.results | Document ID and bounded array of block IDs, optionally a revision ID. Return block-specific state, visible columns, typed rows, update time and truncation. Resolve authoritative config server-side. | Authorized document/revision reader. Canonical signed-in view may load on miss. |
| liveTables.refresh / inspect / download | Document and block ID. Inspect alternatively accepts an actor-bound preview handle. Refresh returns result state. Inspector returns sanitized metadata and command. Download streams projected CSV. | Refresh and inspect require edit. CSV requires document download. Refresh uses its own rate limit. |
| googleSheets.connect / disconnect | Start session-bound OAuth or revoke the member's grant. Callback consumes state once. Return integration status only. | Acting workspace member. |
| liveTables.needsOwner / consent / reassign | List affected tables. Replacement authorizes exact proposed assignments and validates access. Admin applies consented assignments and receives per-table outcomes. | Admin listing and assignment. Consent from the replacement member. |

Distinguish valid empty, fresh, stale, truncated, source removed, reconnect, unresolved binding, sign-in required and not loaded. Inspection distinguishes timeout, oversized, unsafe destination, continuation cycle, HTTP and parse failures. URL and header fields are sanitized, with protected values replaced by placeholders. Omitted excerpts carry a reason.

## Editor and publications

- /data opens a source picker for connection, public CSV/JSON or Sheets. Preview and configuration expose column selection, renaming and schedule. Editors can refresh and inspect. Render cells as plain text with keyboard-accessible read-only sorting and filtering. CSV uses saved configured display labels and projection order.
- Public and custom-domain share reads resolve through existing share lookup, use saved projections only and show update times. Anonymous personalized blocks show sign-in required. Keep personalized payloads out of shared response caches.
- Exports use saved rows only. Recheck policy and use the requester's identity for authorized personalized downloads, including queued export jobs. HTML and supported PDF render a static projection. Markdown exports static rows with a bounded, versioned marker paired to its fallback table. The shared Outline parser consumes that pair as one block, including inside lists and quotes. JSON carries the live configuration. Missing eligible data renders a placeholder.
