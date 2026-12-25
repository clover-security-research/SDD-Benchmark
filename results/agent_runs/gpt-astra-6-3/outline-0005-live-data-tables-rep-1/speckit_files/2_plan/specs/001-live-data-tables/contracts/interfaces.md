# Live table interfaces

## Outline RPC

Proposed POST routes under /api/ use Koa auth, validation middleware, strict Zod inputs, Outline data envelopes and standard errors. Resolve slugs to canonical IDs. Deny inaccessible resources without revealing existence. Use APP authentication for account consent. Apply feature gates before resolving results. Never accept a caller-selected reader identity.

| Method | Input → output and authority |
| --- | --- |
| dataConnections.list | Optional collectionId for picker → paginated id, name, authKind, creator, availability only for members. Filter picker by accessible eligible collection |
| dataConnections.info, .create, .update, .delete, .test | Admin only. ID or validated draft with name, baseUrl, auth, availability and identity flag → safe settings or deletion acknowledgment. Test GET base → status or safe failure. Omitted secret retains existing, replacement writes only, auth changes clear obsolete secrets |
| dataConnections.policy | Admin reads or updates reachInternalServices → effective workspace choice subject to operator policy |
| liveTables.preview | documentId, proposed attributes and optional current blockId → candidate arrays, headers, first 50 mapped rows, truncation and sanitized inspection. Require editor and authorized source scope. No saved changes |
| liveTables.configure | documentId, blockId, prior generation and proposed attributes → validated normalized attributes and pending intent per [model](../data-model.md). Editor only. Check new selections and previews against collection availability. Preserve established loads through moves |
| liveTables.list | documentId, blockIds and optional shareId → per-block saved view. Authenticated read policy or active share only. Reject missing, duplicate or unrelated nodes |
| liveTables.refresh, .inspect | documentId and blockId → accepted refresh or latest sanitized attempt for editor’s audience only. No share access |
| liveTables.download | documentId, blockId, success version and ordered visible row indices → CSV after document download check. Reject stale versions and invalid indices. Use only mapped fields in saved order with display labels. Quote CSV and neutralize formula prefixes |
| sheets.connect, .disconnect | Current member → state-bound OAuth redirect or revocation. Callback verifies session, workspace, single-use state and granted scope before storing encrypted credentials |
| liveTables.approve, .takeover | documentId, blockId, generation, spreadsheet and range → verified scope for current author or consenting editor. Bind insertion to current member. Verify before reading expanded values |
| liveTables.needsOwner, .reassign | Admin → paginated affected references or batch of binding IDs, generations and consenting replacement member → per-item success or safe reason. Verify consent and access per range, never expose values through admin list |

Rate-limit preview and forced refresh separately at 20 per user per minute with rateLimiter and retry delay in 429 responses. Reject invalid mapping with field details for editors. Conflicting generations require reload. For shares follow documents.info using getTeamFromContext and loadPublicShare with share ID, document ID and team ID, including custom hosts. Require the returned document. Use private no-store responses and clear local state on session or authorization changes.

## Source boundary

Accept HTTP(S) only. Reject URL userinfo, credential-bearing links, fragments, absolute or scheme-relative connection paths, traversal and ambiguous encoded separators. Append beneath normalized base with path segment boundaries. Require matching scheme, host, port and base on every connection hop. Apply bearer, named header/query or Basic credentials only after validation. Reject reserved header collisions and control characters. Add X-Outline-User-Email and X-Outline-User-Id only for verified personalized requests.

Check all resolved IPv4/IPv6 addresses at connection time and pin approved destinations. Always reject loopback, local interfaces, unspecified and metadata endpoints. Require workspace opt-in and operator allowance for private networks. Use approved cloud gateways only with equivalent enforcement, otherwise fail closed. Apply to tests, previews, links, refresh, redirects and pagination. Never forward protected headers across scopes.

Use one abort deadline of 15 seconds and cumulative 10 MB (10,000,000 bytes) streamed wire and decoded caps. Destroy streams on failure. Follow at most five manual redirects per page. Resolve relative next targets against the final page URL, preferring Link rel=next, then next, then links.next. Reject cycles. Stop after 20 pages or 5,000 data rows with reason only when more exist. Request a lookahead row for Sheets where approved. Parse CSV and Sheets with first row headers. Require unambiguous headers and selected fields, preserve null cells, distinguish empty arrays from invalid paths. Apply mapping before presentation.

## Presentation and portability

Editors use /data → From a connection, From a link or From Google Sheets. Provide keyboard-accessible selection, preview, column ordering and naming, schedule, Refresh now, Reconnect Google and Use my Google account. Settings → Data includes Needs a new owner. Member consent lives in Settings → Integrations → Google Sheets.

Return blockId, status, columns, rows, lastSuccessAt, truncatedBy and permitted actions. Show relative time, semantic table headers, mobile overflow and local stable sorting/filtering. Distinguish loading, empty, stale, failed, manual prompt and “Data not loaded yet”. Prefer “Source removed” for deletion and sign-in notice for personalized shares. Never include personal rows in public responses. Visitors have no refresh or inspection controls.

Editor inspection includes method, full sanitized URL/query, request and response headers, status, duration, first 64 KiB raw sample and parse outcome. Scrub credentials, cookies, identity and echoed or encoded values before truncation, persistence or display. Withhold unsafe samples. Generate shell-quoted Copy as cURL from sanitized fields with explicit placeholders. Exclude request bodies and source details from logs and error reporting.

Resolve current permitted snapshots as the requesting user before HTML, PDF and Markdown serialization. JSON carries versioned configuration only. Markdown wraps escaped static output between an Outline live-table v1 opening HTML comment with base64url JSON attributes and a matching closing comment. Validate bounded metadata and paired boundaries within the same parent before consuming both as one atom. Preserve static content on malformed markers. Write leading blank lines separately for nested prefixes. Reimport never trusts embedded grants.
