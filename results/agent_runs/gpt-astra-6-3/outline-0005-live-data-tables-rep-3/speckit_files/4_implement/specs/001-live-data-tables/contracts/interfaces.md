# RPC and document contracts

Use Koa POST /api/ routes, authentication, Zod schemas, cancan policies and explicit presenters. Return Outline data envelopes, canonical UUIDs and standard validation, authentication, forbidden, missing and rate-limit errors. Reject extra settings on reads. Treat inaccessible targets uniformly as missing. Gate every operation on effective rollout.

| Method | Input and authority | Output |
|---|---|---|
| dataConnections.list | member, optional collectionId for eligible picker | id, name, type, creator summary, availability |
| dataConnections.info/create/update/delete | admin, id as applicable, configuration per model, expected generation for edits | safe details and hasSecret or deletion acknowledgment |
| dataConnections.test | admin, draft or saved id with optional replacement | base GET status or safe failure |
| dataConnections.setReach | admin, enabled | effective reach |
| googleSheets.connect/disconnect | signed-in member, own account only | consent URL or revocation acknowledgment |
| liveTables.preview | editor, documentId, proposed node, optional current blockId | previewId, field keys, first 50 rows, warnings or setting error |
| liveTables.bind | editor, documentId, blockId, expected revision | validated current binding state and initial load status |
| liveTables.results | documentId, blockIds, optional shareId | map of authorized current blocks to result |
| liveTables.refresh | editor, documentId, blockId | forced result for current audience |
| liveTables.inspect | editor, documentId and blockId or own previewId | latest permitted diagnostic and masked cURL |
| liveTables.csv | download-authorized reader, documentId, blockId, snapshotId, filter and sort, optional shareId | UTF-8 CSV attachment |
| liveTables.requestApproval/approve | editor proposes spreadsheet/range, existing author confirms exact pending ID | pending or approved selection |
| liveTables.takeOwnership/consent | editor switches self or active candidate consents to specified tables | verified switch or scoped consent ID |
| liveTables.needsOwner/transfer | admin, cursor or list of document/block pairs and candidate consent | paginated unresolved list or per-table outcome |

Use independent 20/minute/user preview and force limits with Retry-After and explanatory UI. Protect admin tests with rateLimiter. Missing secret on update preserves compatible stored value. Reject userinfo, reserved auth/identity header conflicts and secret-bearing public links. OAuth callback verifies single-use state bound to session/team and exact redirect URI. Verify grant scope and member status before refresh or renewal. A teammate may narrow an approved rectangle on the same tab. Expansion or spreadsheet change requires author consent before preview or fetch.

## Delivery

Document info carries configuration only. Strip private node attrs recursively in public presenters and share HTML, retaining block ID, version and safe display labels. Resolve document slug to canonical ID, verify read or active share coverage including custom domain and descendants, then locate each current node and binding server-side. Repeat checks before delivery. Public requests read saved shared values only and record activity. No share token authorizes mutations. Anonymous personalized requests return signIn.

Result contains state (ready, stale, unavailable, removed, reconnect, needsOwner, unloaded or signIn), ordered labels, projected scalar rows, lastSuccessAt, opaque snapshotId and optional incomplete reason. Restrict remediation details to editors. CSV rechecks permission and current snapshot, applies the same local filter and stable sort algorithm, escapes quotes/newlines and neutralizes formula prefixes. Reject stale snapshot IDs and unselected sort keys.

Inspection includes GET, address with query, request/response headers, status, elapsed time, first 64 KiB of response and parse outcome where available. Redact credentials, cookies, identity, sensitive keys and echoed or encoded values before storage and shell quoting. Omit unsafe fragments when redaction is uncertain. Mark substitutions explicitly. Never return inspection in results.

## Portable forms

Authorized JSON retains v1 node attrs. Markdown pairs a liveDataTable:v1 comment containing base64url JSON attrs with an escaped static table or placeholder. Parse the pair as one block, validate size/schema and reauthorize references. Preserve static fallback on unsupported metadata. HTML and supported PDF flatten to escaped tables. Public output omits private metadata. Personalized reusable exports always substitute a sign-in placeholder for rows.
