# Support Center interface contracts

## Authenticated HTTP API

The proposed additions use the existing `/api/support-bundles` base. All mutations use Grafana's authenticated request protections. Scope is `org` or `instance`; derive org ID from the acting identity. For UID operations load the resource's actual scope and check the requested action there. Keep service enforcement when a call originates in a worker or recipe.

| Method and relative path | Input and result |
| --- | --- |
| GET / | Legacy authorized instance list. New UI supplies `?scope=org` for current-org records or `?scope=instance` for the server-admin inventory including org bundles. Return newest first with UID, scope, orgId, creator, createdAt, expiresAt, state, size, encrypted flag and link summaries. |
| GET /collectors | Optional scope defaults to instance. Return enabled descriptors with uid, displayName, description, scope, includedByDefault and default. Include the two locked mandatory entries for either scope. |
| POST / | JSON with collectors, optional scope, and optional connectivity object containing dataSources and endpoints. Omitting scope retains instance creation. Omitted collectors use picker defaults for scoped requests; explicit lists always include mandatory items. Return 201 with pending bundle metadata. |
| GET /:uid | Existing download address and attachment type/name for completed archives, with .age suffix for encrypted bytes. Preserve existing instance-client behavior for incomplete downloads. |
| GET /:uid/status, GET /:uid/files, GET /:uid/files/:fileId | Return metadata, sanitized manifest, or one inert text/structured evidence response. Use opaque manifest IDs without filesystem resolution. The UI polls status through terminal state. |
| DELETE /:uid | Authorize delete in the owning scope. Invalidate links and inspection atomically; preserve the existing pending-delete restriction. |
| POST /:uid/links, DELETE /:uid/links/:linkId | Require share action. Optional label on create; return 201 with metadata and the URL exactly once. Revoke by internal ID. List responses contain metadata only. |
| GET, POST /publishers; DELETE /publishers/:keyId | Scoped trust inventory. Org writes require support.publishers:write; POST accepts displayName and base64 raw public key. Display origin tier. Built-in and configured keys have no API mutation. |
| POST /recipes/verify, POST /recipes/apply | Accept scope and signed envelope; apply also takes an application ID. Require bundle create, plus applicable share permission for requested sharing. Verify returns named publisher, steps, logger impact, target scope, deadlines, bundle and share choices. Apply revalidates and returns run metadata plus any one-time future URL. Retrying the same application returns existing metadata. |
| GET /runs/:runId, POST /runs/:runId/stop | Scope-check read/manage respectively. Return server time, active logger deadlines, scheduled work state, resultant UID and link metadata. Stop requires creator authority in scope. |

For org connectivity, dataSources is a list of UIDs; for instance, use objects with orgId and uid. Omission selects all available in scope, an empty list selects none. Reject unknown/disabled collector IDs, mismatched orgs, non-HTTP(S) endpoints and excess endpoints before creating a job. Only basic and server-logs may cross the instance collector boundary for an org. Expose scope-appropriate plugins, folder-stats and connectivity by default; instance adds settings, db and usage-stats and can opt into users, auth-ldap and enabled oauth-* collectors.

Use 400 for invalid input or an invalid recipe, 403 for missing action, 404 for inaccessible resource IDs and 409 for incompatible state or the link cap. Fail closed for disabled capabilities. Render validation errors as text, without reflecting secrets.

## Public viewer and evidence

`GET /support/shared/<token>` serves the signed-out shell. Under `/api/support/shared/<token>`, GET files, files/:fileId and archive each independently resolve the digest and recheck all grant conditions. Return the same 404 for unknown, expired, revoked, disabled and deleted grants. Scope the manifest lookup to the resolved bundle. Use no-store, no-referrer and nosniff; serve file contents as data and render via escaped text nodes. No authentication redirect. Count a completed archive transfer once per request against the issuing grant and update last download. Browsing, HEAD, aborted and failed transfers do not increment it.

Preserve the existing tar.gz bundle prefix and files. Add server-logs as ordered text, collecting replica identity to basic.json, connectivity/summary.json and HAR 1.2 files. Org paths use connectivity/<datasource-uid>.har and connectivity/endpoints.har. Use an owning-org subdirectory for instance data sources and map file IDs explicitly in the summary; escape or disambiguate reserved names such as endpoints. A summary row identifies its target, outcome, available status, DNS result, resolved IP, latency in ms, TLS expiry, diagnostic text and HAR file ID. A HAR entry preserves method, sanitized URL and headers, response status/headers and up to 64 KiB of body, timings and TLS certificate chain (extension fields for extra observations). Represent opaque/non-HTTP results and truncated/unavailable bodies explicitly. Copy as cURL reconstructs the sanitized outgoing request with safely quoted arguments. Both viewers render the same file list, JSON/log text, summary table and HAR list/detail.

## Signed recipe format

The proposed envelope has `recipe`, `keyId` and `signature` (base64 Ed25519 signature). Sign RFC 8785 canonical bytes of the recipe object containing id, title, expiresAt (RFC 3339 UTC) and ordered steps. Match keyId to the first 16 lowercase hex digits of SHA-256 of the raw trusted public key. Reject duplicate fields, malformed Unicode, invalid signature/expiry and ambiguous key matches. Pasted text and uploaded JSON take the same path.

| Step type | Fields and behavior |
| --- | --- |
| log_level | logger, level, durationMinutes. Match a named log filter; validate level and integer range 1–1440. Preview instance-wide reach even on the org page. |
| endpoint | url. Merge into additional endpoints and enforce the combined limit and outbound policy. |
| collector | uid. Validate in the applying scope and merge with bundle selections. |
| bundle | delayMinutes (nonnegative integer representable as a scheduler deadline), collectors, share (boolean). At most one per recipe; require one when endpoint/collector steps need a destination. Run at application time plus delay. |

Validate the complete document before any side effect. Apply for an expired, altered, newly untrusted or disallowed recipe cannot partially schedule or change levels. For requested sharing, show the preissued URL on the originating status card once the scheduled link is active. Other sessions can see its metadata and revoke it.

## Configuration

Extend `[support_bundles]` with org_bundles_enabled=true, share_links_enabled=true, connectivity_max_endpoints=10, server_log_lines=2000, share_link_ttl=168h and recipe_publisher_keys empty. Use a JSON array of named public-key entries for configured publishers. Parse and validate typed values at startup. Preserve enabled, server_admin_only and public_keys. Archive encryption disables file inspection and sharing for that archive. Reject recipes requesting a link for a bundle that will be encrypted.
