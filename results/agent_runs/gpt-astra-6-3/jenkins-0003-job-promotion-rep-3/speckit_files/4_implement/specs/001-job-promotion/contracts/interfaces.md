# Proposed promotion interfaces

## User and automation routes

Mount under Jenkins context /promotion/. Use authenticated POST with Jenkins crumb enforcement for browser actions and standard Jenkins API-token authentication for automation. Use multipart for uploads and passphrase fields, JSON otherwise. Never place sensitive fields in URLs or logs. Enforce authorization server-side on every channel.

| Route | Inputs and outcome |
|---|---|
| export | Source paths and optional passphrase, returns application/zip attachment. Export bundle side action requires ExtendedRead, Configure for protected values. |
| upload | File, destination and optional passphrase. Import bundle requires folder Create or root Administer plus applicable manual rights. |
| pull | Destination, link ID and selected paths. Promote from… requires destination Create and offers scoped tree selection. |
| confirm | Owner preview ID and revision. Explicitly apply or open a protected request. |
| requests/{id}/refresh | Requester and current revision return updated linked preview. |
| requests/{id}/approve | Reviewer and revision confirm latest-content rule and return final outcome. |
| GET requests | Return visible requests and states for requester or eligible reviewers. |
| GET history | Item full name, requires Read. Render Promotion history with current visibility. |

Upload and pull default to preview. Explicit apply=true runs comparison and submission once. JSON results carry status, previewId, revision, rows (path, type, create/update/unchanged, masked side-by-side diff, secret change count), warnings, blockers and optional requestId or commitId. Display •••• on both sides of secret differences. Return 200 for preview or completion, 202 for open review, 400 for invalid input, 403 for denied operations, 404 for hidden resources, 409 for stale or conflicting state, 413 for size, 422 for blocked apply and 502 for unavailable source. Return stable error codes and only permitted failing paths.

CLI commands export-bundle, import-bundle, inspect-bundle, list-promotion-requests and approve-promotion use the same fields and rights. Stream archives via standard input/output, JSON results on stdout, sanitized errors on stderr and nonzero exit on failure. Accept secrets via separate protected input stream or interactive prompt, never command arguments. Import requires --apply for submission.

## Linked controllers

Folder → Promotion → Sources requires Configure for add/edit/test. Accept HTTPS controller roots without userinfo, query or fragment. Use controller proxy and outbound policy, validate resolved addresses and actual connection destinations on every hop, default deny unapproved private destinations, permit explicitly configured internal controllers. Bound timeouts and redirects. Never forward authentication across origins. Show status, fingerprint and at most 2048 bytes of permitted sanitized unexpected-page text. Suppress unknown sensitive content.

Source Trusted controllers requires Administer. Compare fingerprints independently, approve target folder, operators, shared roots and secret scope. Activate after mutual signed challenge verification. Bind operator assertions to the target link and verify scope for every tree and fetch. No personal source account required.

POST peer/tree and peer/fetch accept signed UTF-8 JSON bodies with operation, both fingerprints, link, destination, operator, selection, UTC time and random nonce. Verify SHA256withRSA over exact bytes against enrolled key before processing. Reject future or older-than-five-minute messages and atomically persist consumed nonces through validity. Sign response digest with request nonce and identities. Return scoped names/types or target-wrapped bundle. Recheck identity on every exchange.

Promote to… posts a short-lived signed selection to a verified target landing page. Preserve only an opaque continuation through target login. Validate target session, link and Create before fetching preview. Landing cannot submit or approve. Require separate crumb-protected target confirmation.

System → Promotion requires Administer for positive size, retention and lifetime settings. Expose counters for exports, pulls, committed imports and created/updated items, requests opened/approved/expired and median preview-to-apply duration. Record selection time separately for usability timing. Log verification and import stages, durations and safe reason codes only.
