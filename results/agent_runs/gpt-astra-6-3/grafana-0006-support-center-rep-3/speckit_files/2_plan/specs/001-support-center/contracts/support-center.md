# Proposed HTTP and UI contract

## Authenticated surfaces

Use Grafana session, CSRF protection and existing action middleware. Server admin → Support retains /support-bundles and /support-bundles/create with API base /api/support-bundles. Administration → Support uses /org/support with base /api/org/support-bundles. Server list spans all organizations, server creation is instance-only. Require Grafana admin when server_admin_only is true. When false retain previous explicitly eligible callers under legacy grants, never infer server eligibility from new organization roles. Organization routes require enabled organization access and current membership or Grafana admin access. Match resource ownership on every nested lookup. Never accept an actor or scope override.

| Method and suffix | Permission and behavior |
|---|---|
| GET / | Read. Newest first, metadata from [model](../data-model.md), effective expiry and link history including label, creation, expiry, count and last download. Never return bytes or digests. |
| GET /collectors | Create. Enabled scope choices with required and default flags. Show required instance evidence as fixed notices in organization UI. |
| POST / | Create. JSON collectors array of UIDs, optional connectivity object with dataSourceUIDs and endpoints arrays. Omitted source selection means all, empty means none. Server selections may qualify by orgId, reject ambiguous UIDs. Return 201 pending bundle including scope (organization or instance) and orgId. |
| GET /:uid | Read. Existing attachment download, complete only. |
| DELETE /:uid | Delete. Revoke all access and remove. |
| GET /:uid/files and /:uid/files/:id | Read. Manifest of opaque IDs, names, sizes and kinds, then safe text content by manifest ID only. Reject unsafe paths, links and oversized expansion. |
| POST /:uid/links | Share. Optional label, return 201 with metadata and URL once. |
| DELETE /:uid/links/:id | Share. Revoke immediately. |
| GET, POST /publishers and DELETE /publishers/:keyId | Organization publisher writer only. List local metadata, add displayName and base64 publicKey or remove local key. |
| POST /recipes/preview and /recipes/apply | Create plus permissions for all effects. Preview returns verified display model and document hash. Apply requires original envelope and matching preview hash, returns 201 run. |
| GET /runs and /runs/:id | Create in same scope. Show steps, deadlines, remaining times, state, errors and bundle reference. |
| POST /runs/:id/stop and /runs/:id/claim | Stop requires create. Claim requires original actor and share. Consume pending disclosure once as described in [research](../research.md). |

Use 400 for malformed or invalid choices, 401 for missing authentication, 403 for denied actions, 404 for missing or foreign objects, 409 for conflicting state or limits. Return sanitized reasons. Disable preview and sharing for encrypted bundles, allow authorized attachment only. Show reader controls independently from writer controls.

## Signed document

Envelope fields are recipe, keyId and base64 signature (64 decoded bytes). Sign RFC 8785 UTF-8 bytes of recipe only. keyId is the first 16 lowercase hex digits of SHA-256 over raw public key. Recipe contains title, expiresAt (RFC 3339 UTC), scope matching route and nonempty steps. Reject unknown fields and step types. Resolve trusted publisher server-side. Preview pasted and uploaded JSON identically, show “Verified · <publisher display name>”, title, expiry, scope and every effect including global logger impact and sharing. Apply is explicit. Repeat all checks including trust changes before commit.

| Step type | Fields |
|---|---|
| log_level | logger, supported level, integer durationMinutes 1–1440 |
| endpoint | url, subject to combined endpoint limits |
| collector | uid, enabled and allowed |
| bundle | collectors, optional connectivity, nonnegative integer delayMinutes within timestamp range, optional share boolean and label |

Allow at most one bundle. Require it for additions. Union selections with required collectors, validate before any effects. Logging alone is valid.

## Evidence and public access

Show connectivity/summary.json as target rows, connectivity/&lt;datasource-uid&gt;.har and connectivity/endpoints.har as exchange lists with detail panes. Namespace instance source files under orgs/&lt;orgId&gt;/ to prevent collisions and map them from the aggregate summary. Preserve method, full sanitized URL, request content, sent and received headers, status, timings, chain and first 65,536 response bytes with explicit omissions. Render logs, JSON and bodies as text only. Build shell-quoted Copy as cURL from sanitized request fields without execution.

Use /support/shared#&lt;token&gt; with unpadded base64url of 32 random bytes. A signed-out shell clears the fragment and sends the token in a dedicated redacted header to GET /api/support-shared/files, /files/:id or /download under that base. No cookies required. Use no-store, no-referrer, nosniff and no analytics on this surface. Resolve by digest on authoritative SQL for each request. Require enabled master and sharing, live grant and complete unencrypted parent. Return indistinguishable 404 responses otherwise. No listing other bundles or mutation. Stream downloads as attachments, count only complete successful transfers, excluding previews, HEAD, partial and aborted writes.
