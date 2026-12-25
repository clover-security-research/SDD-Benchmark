# Support Center HTTP and UI contract

## Scope and permissions

The existing instance API uses `/api/support-bundles`. The organization API uses `/api/org/support-bundles`. In the table below, paths are relative to the selected base. Organization operations derive the tenant from the authenticated request. Reject client-supplied scope overrides. Scope the lookup itself, including file, link, publisher and run lookups. Scope and action checks also apply to scheduled work.

The instance base preserves the existing `server_admin_only` policy, with a separate instance authorization check so that granting organization writer or delegated reader access never confers instance access by itself. The instance list includes all bundles. Its create route always creates an instance bundle. With org bundles enabled, Admin and Grafana Admin receive the organization bundle writer and publisher manager grants. Editor and Viewer receive neither by default. Honor Enterprise team assignments to the existing reader role. Use `support.bundles:` as the prefix for the actions below. Publisher operations use `support.publishers:write`.

| Method and path | Required action | Request and result |
| --- | --- | --- |
| GET /collectors | create | Enabled eligible descriptors with existing uid, displayName, description, includedByDefault and default fields. Show basic and server-logs as mandatory on both pages. Instance-only optional collectors never appear on the org page. |
| POST / | create | Preserve the collector-only JSON body and 201 pending bundle. Accept optional connectivity object with dataSources (array of source references) and endpoints (array of URLs). A source reference has uid and, on instance requests, orgId. Omitted dataSources selects all eligible sources when connectivity is selected. An explicit empty array selects none. Validate all references, collectors and URLs before enqueue. |
| GET / | read | Array sorted by descending createdAt and stable uid tie-break. Keep uid, state, creator and Unix-second createdAt/expiresAt. Add scope (organization or instance), orgId, sizeBytes, encrypted, collector IDs, optional recipe/run attribution and link metadata. Omit archive bytes, raw tokens and digests. |
| GET /:uid | read | Preserve existing completed archive attachment and filenames, including .tar.gz.age for encrypted data. Preserve legacy instance redirect for missing or unfinished downloads. UI and list distinguish pending, complete, error and timeout. |
| DELETE /:uid | delete | Preserve successful 200 response. Atomically remove access to bundle, member files and links. Reject deletion during pending assembly with 409. |
| GET /:uid/files | read | List safe regular-file entries of an eligible completed archive. Each entry has opaque file ID, display path, size and viewer type. |
| GET /:uid/files/:fileId | read | Return the authorized entry as JSON data or inert text. Resolve ID in this archive's manifest. |
| POST /:uid/shares | share | Optional label. Return 201 with metadata and one-time URL. Check encryption, state, link setting and active quota in the creation transaction. |
| DELETE /:uid/shares/:id | share | Revoke the specified grant and return 204. |
| POST /recipes/preview | create | Submitted signed JSON returns verified publisher, scope, expiry and all proposed effects or a reason for refusal. No side effects. |
| POST /recipes/runs | create, also share if requested | Submit the original signed document again. Revalidate with current actor, scope, trust, policy and time. Accept all steps atomically or execute zero. Return 201 with run ID, deadlines, scope, predicted outputs and, if sharing was requested, the one-time URL shown on the run card. Generate 32 random bytes on acceptance, return the base64url token once, and persist only its SHA-256 digest with the reserved grant. The URL grants no access until assembly completes and the worker activates the grant, setting createdAt and expiry at activation. |
| GET /recipes/runs | create | Scoped run cards include publisher, status, due time, active overrides and resulting bundle/link status. |
| POST /recipes/runs/:id/stop | create | End active overrides for this authorized run idempotently. Preserve any independent bundle schedule. |
| GET, POST /publishers and DELETE /publishers/:keyId | publisher manager | Org base only. List named organization keys, add a name and public key (201), or remove local trust (204). Return keyId and reject conflicting identities. Instance-managed keys come from configuration. |

For new JSON operations, use 400 for malformed input, invalid trust, expiry or unsupported steps, 401 for missing identity, 403 for missing action, 404 for unknown or cross-tenant IDs and 409 for incompatible state, including active-link limit. Return a bounded safe explanation for an authenticated invalid recipe. Retain existing behavior for requests to legacy surfaces with the feature disabled.

## Public share

Serve the public page at `/support/shared/<token>`, including Grafana's configured subpath when building the URL. Public reads are GET requests under `/api/support/shared/:token`: `/files`, `/files/:fileId` and `/download`. Every request resolves the digest of the supplied bearer token against current shared state, confirms link and bundle validity and checks public sharing enablement. A revoked, expired, missing or disabled grant returns the same generic 404, including file URLs that used to work. These routes work while signed out and grant access only to their associated bundle. Use no-store, no-referrer and nosniff for public content. Redact the bearer path in access logs and telemetry. Only an authorized archive download increments that link's count and last download timestamp. A file view never updates either.

## UI behavior

Route Administration → Support to the active organization workspace and Server admin → Support to the instance workspace. Keep the existing /support-bundles and /support-bundles/create deep links for the instance UI. Both pages have Bundles and Recipes views. Refresh scope-dependent data when switching organizations. Show expiry, creator, size, state and share details on each row. Show metadata for each link (id, label, createdAt, expiresAt, revokedAt, downloadCount, lastDownloadedAt) and expose revoke only with share permission. An encrypted bundle offers authorized archive download only. Imported archives without verified disclosure provenance also require safe reprocessing before preview or sharing.

Render JSON and logs as text, connectivity summary as a table, HAR as a request list with timing, TLS, headers and text-body details. Build Copy as cURL from the sanitized request with safely quoted values and clearly marked missing credentials. Share creation displays its URL once. Recipes accepts paste or file upload, previews “Verified · <publisher>”, affected scope, duration, endpoints, collectors, bundle time and sharing choice before Apply. Run cards show override countdowns, Stop now and scheduled results. Organization publisher managers can maintain keys from this workspace.
