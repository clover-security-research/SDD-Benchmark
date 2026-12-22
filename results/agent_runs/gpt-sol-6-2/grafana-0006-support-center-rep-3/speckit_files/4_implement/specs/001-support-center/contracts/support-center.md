# Support Center Interfaces

## Authenticated pages

Administration → Support uses the active organization. Server admin → Support opens the instance picker and an authorized cross-scope list. Keep `/support-bundles` and `/support-bundles/create` accessible to existing authorized users. Put Recipes in each scope and Trusted publishers under org Support. Mirror permissions in server and client navigation. Display newest-first rows with scope where relevant, creator, state, size, expiry, and share state.

Org admins receive current-org permissions by default when org bundles are enabled. Editors and Viewers have no default rights. Delegated readers can list, view, and download only in their delegated scope. Bundle creation authorizes recipe apply. Separate permissions authorize share and publisher management. Use explicit instance authority for cross-scope visibility and global logger overrides. Apply gates to direct requests as well as UI actions.

## HTTP surface

| Surface | Contract |
| --- | --- |
| Legacy `/api/support-bundles/` | Keep GET list and POST collector-only create, GET collectors, and GET/DELETE by UID with existing archive references. Legacy create continues to mean instance scope. Add scope and orgId to create results. Retain the server-admin-only setting and legacy grants |
| New `/api/support-center/org` and `/api/support-center/instance` | Each root exposes `GET /collectors`, `GET/POST /bundles`, `GET/DELETE /bundles/:uid`, and `GET /bundles/:uid/archive`. Instance listing can include authorized org rows; explicitly resolve and authorize any cross-scope operation |
| Viewer | `GET /bundles/:uid/files` lists manifest entries and `GET /bundles/:uid/files/:fileId` returns a safe file result. File IDs resolve only through the bundle manifest. Encrypted archives offer download only |
| Shares | `GET/POST /bundles/:uid/shares` lists metadata or accepts an optional label and issues a link once. `DELETE /bundles/:uid/shares/:linkId` revokes. Return conflict for the fourth active share or an incompatible bundle state |
| Recipes | `POST /recipes/preview` and `POST /recipes/apply` accept the same signed envelope. Preview returns publisher and normalized steps. Apply revalidates and returns the run ID, or the existing active run for the same scoped recipe. `GET /runs/:runId` returns timestamps, logging steps, collection and share outcome. `POST /runs/:runId/stop` stops the run. `POST /runs/:runId/share` allows one-time issuance to an authorized manager for an eligible completed collection |
| Publishers | Org `GET/POST /publishers` and `DELETE /publishers/:fingerprint` list and manage scope-local trust. Present built-in and configured publishers as read-only |
| Signed-out share | Dedicated share page and read-only token-authorized manifest, file, and archive endpoints. Bind token to one bundle and check it on every request. Return the same unavailable response for unknown, expired, revoked, or deleted links. Suppress caching, referrers, and token logging, including in proxy and telemetry paths |

New create accepts collector IDs, optional data source selection, and approved endpoint URLs. Omitted collector and target fields use scope defaults. Return the reserved bundle with its state so the page can poll. Reject invalid requests before scheduling and scope-inaccessible resource lookups without revealing object existence. Use the existing archive MIME and filename conventions. Gate new endpoints on the rollout and applicable settings.

## Files and diagnostics

- `connectivity/summary.json` contains per-target status, DNS outcome, address, latency, and certificate expiry or explicit unavailability. Render as a table.
- Use one HAR per observable data source under `connectivity/`, with org-qualified names for instance bundles, and `connectivity/endpoints.har` for extra checks. HAR entries include sanitized method, URL, headers, status, timings, available certificate details, and at most 64 KB of safe response content. Extra targets default to 10, each with up to 10 approved redirects and a 15-second total deadline. Use a credential-free client with the configured outbound proxy policy.
- The log excerpt always exists and contains up to 2,000 eligible entries by default. Identify the collecting replica in basic information. Render JSON, logs, and HAR response content as text. Derive cURL examples from the sanitized representation using safe shell quoting, without injecting credentials or server configuration.
- Keep archive, manifest and viewer output behind the same redaction policy. Mask sensitive setting keys case-insensitively and withhold ambiguous content. Expose download only when bundle encryption or historical artifact eligibility requires it.

## Recipe envelope and status

Use an envelope with a `recipe` object and base64 Ed25519 signature over its RFC 8785 canonical UTF-8 bytes. The signed object carries a schema version, publisher fingerprint, expiry timestamp and typed steps. Steps specify logger and level with integer duration of 1–1,440 minutes, approved endpoints, eligible collectors, or a single scheduled bundle with a requested share option. Endpoint and collector additions require a bundle step. Reject duplicate JSON members, unsupported versions or fields, malformed values, and ineligible steps before any effect. The status card shows per-step countdowns, collection result, and the one-time share result or reason sharing is unavailable. Collection can finish after recipe expiry when acceptance occurred before expiry.
