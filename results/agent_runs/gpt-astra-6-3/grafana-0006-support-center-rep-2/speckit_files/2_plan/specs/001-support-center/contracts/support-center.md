# HTTP and viewer contract

Preserve GET/POST /api/support-bundles/ (201 for creation with collectors), GET /collectors and GET/DELETE /:uid relative to that root, including filenames, existing fields and legacy error/timeout states. These are server operations. Add scope and orgId to creation responses. Map error and timeout to failed in new views.

## Authenticated operations

Use /api/support-center/org and /api/support-center/server as prefixes. Org always resolves to current membership. Server lists all, creates instance bundles and applies server policy to every operation. Use existing read, create and delete actions, writer-only sharing and recipe actions, and separate publisher management. Require normal Grafana session and mutation protections.

| Method and suffix | Request and result |
|---|---|
| GET /collectors | Allowed registry descriptors and applicable source UID/name choices for creators |
| POST /bundles | JSON with optional collectors array and connectivity object containing datasourceUids and endpoints arrays. Omitted sources means all, empty means none. Reject connectivity input if explicitly deselected. Return 201 pending row. |
| GET /bundles and /bundles/:uid | Newest first list or one row with UID, scope, orgId, creator, createdAt, collectors, state, reason, size, expiresAt, encryption, allowed operations and link metadata from the data model |
| GET /bundles/:uid/files and /files/:id under that bundle | Manifest of opaque IDs, names, sizes and kinds, or exact sanitized member as inert text. Resolve IDs only through that archive's validated manifest. |
| GET /bundles/:uid/download | Stream attachment. Encrypted bundles permit this content operation alone for authenticated readers. |
| DELETE /bundles/:uid | Invalidate immediately, return 204 |
| POST /bundles/:uid/links | Optional label. Return 201 with metadata and HTTPS URL once. Generate 32 random bytes server-side and encode base64url without padding. |
| DELETE /bundles/:uid/links/:id | Revoke matching grant, return 204 |
| GET/POST /publishers and DELETE /publishers/:keyId | Org management only. List global read-only and local identities, add displayName and base64 publicKey, remove local only. Server recipes use global trust. |
| POST /recipes/preview | Signed envelope. Return previewId, verified publisher, normalized actions, target scope, logging impact, schedule and share intent. No operational effects. |
| POST /recipes/apply | Same envelope, previewId and optional scheduled share digest per research. Validate again and return 202 run ID. |
| GET /runs and /runs/:id, POST /runs/:id/stop | Scoped status cards with server time, deadlines, outcomes and authorized result references. Stop is idempotent. Only applying tab assembles scheduled URL once. |

Use 400 for invalid fields with safe actionable messages, 401 for missing session, 403 for denied actions, 404 for inaccessible objects or disabled surfaces and 409 for lifecycle or capacity conflicts. Never echo secrets.

## Signed JSON proposal

Envelope fields are keyId, signature (base64 Ed25519) and recipe. Sign only RFC 8785 bytes of recipe containing id, title, expiresAt (UTC RFC 3339) and nonempty steps. Reject duplicate keys, unknown fields, invalid encodings, noninteger minutes and deadline overflow. Step type determines fields.

- log_level requires logger, supported level and durationMinutes (1–1440). Reject duplicate or active logger names.
- endpoint requires url. collector requires uid. Both require a bundle.
- bundle occurs at most once with collectors, delayMinutes (at least zero), share boolean and optional label when sharing. Union collector additions, force connectivity for endpoints and add mandatory evidence. Validate aggregate limits before Apply.

## Signed-out access and evidence

GET /support/shared/:token serves a minimal viewer. GET /api/support-center/shared/:token/files, /files/:id and /download use only that token. Verify digest, flags, parent eligibility and deadlines on every request. Return identical generic 404 for invalid grants. Disable caching, referrers, third-party assets, analytics and raw path logging throughout ingress and Grafana. Count only finished full archive transfers with an atomic increment and timestamp.

Show basic.json with replica identity, server-logs.txt, existing collector files, connectivity/summary.json and connectivity/{sourceUID}.har or connectivity/endpoints.har as applicable. Summary rows include target, pass/fail, explanation, status, DNS outcome, resolved address, latencyMs and certificate expiry. HAR 1.2 entries carry method, full sanitized URL, headers, replay body, status, timings, textual response prefix (64 KiB), certificate chain extension, target ID, truncation and replacement markers. Show request list and details. Copy shell-quoted cURL from sanitized request fields only, flag missing values and render bodies as text without HTML interpretation.
