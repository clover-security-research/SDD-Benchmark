# Community Links v1 interfaces

## Browser

Mount JSON routes below `/community-links`. Use session authentication, CSRF protection, strong parameters and Guardian. Return 201 with created resources, 200 for reads or updated representations and 204 for successful removal. Use 403 for unauthorized actions, 404 for inaccessible objects, 409 for conflicts and 422 for invalid input.

- Admin → Community links uses GET `/admin/links`, POST `/admin/invitations` (base, name), POST `/admin/preview` (code), POST `/admin/confirm` (preview token), POST `/admin/links/:id/rotate`, DELETE `/admin/links/:id` and GET `/admin/links/:id/activity`. Admin only. Show the private code once. Preview verified title, logo and address. List title, base, state, bridge count and directional last success. Activity shows daily inbound/outbound counts, failures, last sanitized error and median enqueue-to-apply latency. Never serialize secret keys.
- Admin settings default to disabled, ten links, 30 history topics (minimum zero), 25 MB per file (maximum 100 MB). Prompt for category group moderation. Manage private destination approvals alongside partner details and before private discovery.
- Category Settings → Community links uses GET `/categories/:id/bridges` including available partners and named offers, POST on the collection with link, remote category and direction, POST member actions `accept`, `pause`, `resume` and DELETE member. Scope to local admin or that category's local moderation groups. Display both audiences, descendant coverage, move persistence and reciprocal direction before consent. Default two-way. Send-only maps to receive-only and vice versa.
- Native posts show fixed “via {partner}” attribution, original link and partner profile details. After unlink show partner and end date and block remote-author changes including edits by matched users to imported posts. Preserve local reading rules. Translate complete strings and support keyboard operation.

## Peer protocol

Under `/community-links/v1`, enabled GET `/identity` returns site UUID, version, title, logo URL, canonical base, upload origins and directory path. Authenticated GET `/categories` returns ID, name and path only for categories visible to the general audience (signed-in baseline on private sites).

POST `/pair/preview`, `/pair/confirm` and `/pair/verify` exchange invitation ID, intended bases, site IDs, version and fresh challenges. Code encodes issuer base, ID and random bearer token. Validate destination before discovery. Use verified HTTPS for pairing and control traffic. Check token digest, exact audience and expiry again at confirmation, consume atomically and exchange a fresh shared key over the verified channel. Require reciprocal signed challenge acknowledgements and confirmed readiness before traffic. Retry interrupted verification by pairing ID without reusing the code. Never log code, keys, fingerprints or raw bodies.

POST `/control` carries idempotent operation ID, actor, version and link or bridge transition including proposals, acknowledgements, pause flags, removal cutoff and rotation. Stage fresh key under existing authentication, acknowledge before switch and accept previous for strictly less than 24 hours. Serialize rotations. Retry removal notices independently of cancelled content.

POST `/receipts` registers event ID, immutable envelope digest and queue time at enqueue. Return signed receipt with receiver time. POST `/deliveries` submits envelope and optional receipt. Sign method, path, body digest, source, target, link UUID, key ID, fresh request timestamp and nonce using HMAC-SHA256. Verify in constant time, enforce five-minute request skew and single-use nonce, re-sign retries with same event ID. Apply equivalent authentication to peer reads, controls and acknowledgements after pairing.

| Envelope | Required data |
| --- | --- |
| Common | Version, event UUID, link and bridge UUIDs, sender and target, origin topic tuple, sender sequence, UTC queue time, kind, revision and actor |
| Topic or post | Origin tuples, parent if applicable, relative category path, title, raw, tags, state or deletion operation, attachment references as applicable |
| Author | Partner user ID, primary fingerprint if available, username, display name, avatar and profile locations, versioned category moderation declaration |
| Moderation | Mapped target, authorized action and state or flag UUID, reason and winning decision. No arbitrary content edits in moderation events. |

Verify at intake and under lock before apply. Require correct peer, active agreement, direction, ownership and allowed kind. Only eligible new topic creation can establish a mapping. Reject unrelated local IDs before identity, file or permission changes. Allow shared moderation both ways. Enforce sender sequence per topic, buffer gaps and let home assign canonical order with sender order preserved. Return canonical sequence acknowledgements to origin without replaying side effects. Reconcile concurrent revisions by canonical order and use shared sequence for ordering concurrent replies without renumbering native permalinks.

Return 202 after durable intake, 200 for identical repeats, 409 on conflicting digest or temporary pause, 401/403 on failed authentication or scope, signed 410 for definitive bridge removal. Send signed applied or failed acknowledgement via `/control`. Retry unacknowledged work from one minute doubling to six hours for at most seven days. Stop on verified removal. Retry missing parents ten times 30 seconds apart then record failure. Hold paused work at source up to seven days, block queued application and report expirations. Exchange cancelled sequence markers to unblock later independent work.

Standalone bridge removal cancels all pending work. Unlink stops sends and retries immediately. Only accept and apply previously active inbound work with matching receiver receipt and queue and receipt times strictly before cutoff, both arrival and execution before cutoff plus 72 hours. Use earliest agreed removal timestamp. Preserve all other checks, never grant privileges or reactivate. Reject unproven work.

Files permit HTTP(S) only on approved base or announced upload hosts. Validate initial URL and each of at most three redirects at URI and connection time. Use 30-second read timeout, verified TLS and no forwarded credentials. Preserve each failed reference and report its error while continuing remaining files.
