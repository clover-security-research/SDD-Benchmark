# Proposed Support Center interfaces

## Authenticated HTTP

Keep `/api/support-bundles` list, POST with collectors array (201), GET collectors, GET and DELETE by UID, attachment names and legacy errors. Unscoped creation means instance. Apply instance policy even to old URLs. When enabled, add scope and orgId to metadata and accept optional connectivity. Preserve legacy state vocabulary there.

New base B is `/api/support-center/org` or `/api/support-center/instance`. Derive org from session. Instance list covers all orgs under instance policy. Instance creations use ID zero. Use standard authenticated middleware and CSRF protections. Check feature and action on every call.

| Method and suffix under B | Permission and behavior |
|---|---|
| GET /collectors | Create. Return available IDs, display names, descriptions, scope, mandatory and default flags, permitted source choices and configured limits. |
| GET /bundles | Read. Newest first, metadata only. |
| POST /bundles | Create. Accept collectors string array and optional connectivity with sources array of orgId/uid pairs and endpoints string array. Omitted sources means all, empty means none. Omitted collectors means defaults, empty means mandatory only. Return 201 pending metadata. |
| GET /bundles/:uid | Read. Return uid, scope, orgId, creator, collectors, state, reason, size, createdAt, expiresAt, encrypted, active share count and allowed actions. Use Unix seconds and byte sizes. Map legacy error/timeout to failed. |
| GET /bundles/:uid/archive | Read. Stream complete attachment only. |
| GET /bundles/:uid/files and /files/:id | Read. Manifest of opaque IDs, paths, types and sizes, then inert text for one listed regular file. |
| DELETE /bundles/:uid | Delete. Invalidate and return 204. |
| GET or POST /bundles/:uid/links | Share. List metadata or create with optional label up to 128 characters. Return 201 with URL once. Metadata includes id, label, createdAt, expiresAt, revokedAt, downloadCount and lastDownloadAt. |
| DELETE /bundles/:uid/links/:id | Share. Revoke and return 204. |
| POST /recipes/verify and /recipes/apply | Create. Verify returns trusted name, digest and normalized effects. Apply requires original signed document and matching preview digest, repeats all checks and returns 201 run. |
| GET /runs and /runs/:id | Create. Return scoped runs with server time, step expiry/stop, action states, failures and bundle UID. |
| POST /runs/:id/stop and /runs/:id/claim | Stop requires create. Claim requires original actor plus create and share, returns URL once. |
| GET or POST /publishers and DELETE /publishers/:fingerprint | Organization only, publisher writer. List local name and fingerprint, add name and publicKey, or remove local entry. |

Use 400 for malformed or disallowed input, 401 for missing login, 403 for insufficient action, 404 for invisible objects and 409 for state, cap or identity conflicts. Return safe messages without raw upstream errors. Reject preview and sharing of encrypted, incomplete or unverified legacy archives.

## Signed-out interface

Issue `/support/shared#<base64url of 32 random bytes>`. A minimal unauthenticated page reads the fragment into memory, clears it from history and sends it only in a redacted X-Support-Token header to same-origin GET `/api/support-center/shared/files`, `/files/:id` or `/archive` under that shared base. No UID parameter or session fallback. Check digest, switches, parent, expiry and revocation on the primary database for every request. Return identical 404 for unavailable grants. Disable caching, referrers, analytics, header logging and cross-origin access. Stream downloads without putting tokens in URLs or Redux. Count only completed archive transfers.

## Evidence and views

Use tar.gz with basic.json including builder identity, server.log, selected existing files, connectivity/summary.json (array of data-model results), connectivity/endpoints.har and connectivity/<uid>.har. For duplicate instance UIDs use connectivity/<orgId>/<uid>.har. Reserve endpoints.har and qualify conflicting source names too. Reject unsafe path segments, links, duplicate paths and oversized decompression. Never extract to disk.

HAR 1.2 entries include method, sanitized full URL, safe headers, replayable postData, status, response headers, first 65,536 safe response bytes, timings, serverIPAddress, certificate chain extension and replacement hints. Use null with reason for missing measurements. Both viewers share file list, text/JSON, summary, ordered exchange details and Copy as cURL. Quote every argument for POSIX shell, terminate options before URL, omit unsafe fields and mark replacements. Render no captured markup.

Administration → Support shows current org, Server admin → Support shows all scopes. Both offer New bundle, selectable defaults, fixed mandatory evidence, source subset and endpoint controls, polling rows, link management and recipe cards. Hide forbidden actions. Show link audience and fixed expiry before copying. Paste and upload use the same verification flow. Show Verified · trusted name, title, deadline, server-wide logger impact, levels, durations, destinations, collectors, delay and sharing before explicit Apply. Show countdowns, Stop now, collection progress and one-time claim on the applying user's card. Trusted publishers is local-only.

## Signed JSON v1

Envelope fields are recipe and base64 signature. Sign RFC 8785 UTF-8 bytes of the entire recipe object with Ed25519. Require version 1, nonempty id and title, publisher fingerprint, expiresAt (RFC 3339 UTC strictly in future) and nonempty ordered steps. Public keys are standard base64 raw 32-byte keys. Reject unknown fields, duplicate keys, unsupported versions and invalid types.

| Step type | Required fields |
|---|---|
| log_level | logger (known name), level (debug, info, warn or error), minutes (integer 1–1440) |
| endpoint | url subject to manual policy |
| collector | uid permitted in scope |
| bundle | delayMinutes (nonnegative integer, representable deadline), collectors (IDs), share (boolean) |

Allow at most one bundle. Require it for additions. Merge additions independent of order, including connectivity for endpoints. Reject unavailable sharing at approval. Recheck authorization and operational settings at execution and sharing. Deadline governs approval only.
