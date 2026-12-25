# Security Review Inputs: Data Rooms

**Date**: 2026-12-24 | **Contracts**: [contracts/http-api.md](contracts/http-api.md), [contracts/webhook.md](contracts/webhook.md) | **Tasks**: T153

This note gives the reviewer the rules the code is meant to enforce. It states what is implemented, the known limits, and where to look.

## Reporting

Do not open a public GitHub issue for a suspected vulnerability. Report it through [HackerOne](https://hackerone.com/nextcloud), following the [security policy](https://nextcloud.com/security/). The contributor verifies each finding independently before it is submitted (AGENTS.md).

## Webhook egress

Rules: [contracts/webhook.md, Egress rules](contracts/webhook.md#egress-rules-security).

- Code: `apps/data_rooms/lib/Service/WebhookEgressPolicy.php` (checks) and `WebhookService.php` (send options).
- Every send, including the test event, runs the policy first. A refusal sends nothing.
- The policy is the only check for these requests. The request sets the core option `nextcloud.allow_local_address`, which turns off core's own local address check and its DNS pinning middleware.
- Refused ranges: loopback, link-local (including metadata addresses), unspecified, and `::/8`. IPv4-mapped and NAT64 addresses are checked as the IPv4 address they carry.
- Own hosts (`overwrite.cli.url`, `trusted_domains`) are refused by name, and by address where an IP entry is configured.

## Redirect handling

- `allow_redirects` is `false`. A `3xx` response is a failed attempt and its `Location` is never followed.

## Pinning limits

- For a host name, the host is resolved once and all addresses are checked. The send passes `CURLOPT_RESOLVE` with the checked addresses, so curl does not resolve the name again.
- A configured HTTP proxy resolves the host itself. Pinning does not apply through a proxy.
- An IP-literal URL is not pinned; it is checked as given.
- A CNAME is followed for A records only.
- The response body is read in full and cut to 1,024 characters afterwards. The 10-second timeout bounds the size in practice, but a streamed read would be safer.

## Secret and token storage

| Value | Storage | Where to check |
|---|---|---|
| Webhook secret | `data_rooms_webhooks.secret_encrypted`, encrypted with `ICrypto`. Returned only as `hasSecret` | `WebhookService.php` (encrypt on save, decrypt only to sign) |
| Room entry token | `token_hash`: SHA-256 of a 48-character `ISecureRandom` token. The plaintext is shown once on creation | `TokenService.php`, `RoomService::create` |
| Room entry token, encrypted copy | `token_encrypted`, encrypted with `ICrypto`. Read only by `RoomTokenService::decrypt`, which only `MailService::sendInvitation` uses to build the invitation link. Not in any API response | `RoomTokenService.php`, decision 51 in `tasks.md` |
| Session token | `token_hash`: SHA-256 of the cookie value | `VisitorAuthService.php` |
| Sign-in code | `code_hash`: `IHasher` of a 6-digit `ISecureRandom` code | `VisitorAuthService.php` |

The encrypted entry token is a deliberate exception to the hash-only rule. It lets invitations link to the room, so the reviewer should decide whether that trade-off is acceptable.

## Sign-in and session model

- Only invited addresses get a code. Requests for other addresses return the same response, and the code is hashed in both paths (best effort, not constant time).
- A code is 6 digits, lasts 600 seconds, and is single use. Earlier unused codes stay valid until they expire. `markUsed` is a conditional update, so two submissions of one code cannot both succeed.
- Five failed verifications for one address pause sign-in for 900 seconds. Verify responses are the same `invalid_code` whether the cause is wrong, expired, reused or paused.
- Rate limits: code requests use `ILimiter` (20 per IP, 5 per address, 10 minutes). Verification uses `IThrottler`. Both return `429`.
- A session lasts 12 hours. The cookie is `data_rooms_visitor_{roomId}`, set `HttpOnly` by the framework, and `Secure` on https.
- A request is refused when the session is unknown, belongs to another room, is revoked or expired, the visitor is removed, or the visitor's group is deleted. Viewing also needs the current NDA version.
- Sessions are revoked on visitor removal, group deletion, room close (in the same transaction as the state change), and sign-out. `CleanupJob` removes sign-in codes and sessions at or past their expiry, and page renderings not written for 7 days, once an hour.
- Room deletion removes sessions and every child row in one transaction, and never changes the folder.

## Access control

- Each visitor route resolves the session first, then `AccessResolver::requireLevel`, then the file read. A missing grant returns `404`. A View grant on download returns `403`.
- The visible tree, search, index and item routes use the same grant resolution. The index shows only names the group can see (decision 80 in `tasks.md`).
- Leads act only on their own group. A target in another group returns `404`, so IDs cannot be probed.
- Cache headers: `Cache-Control: private, no-store` on pages, downloads, item and search responses.
- Owner state is not checked. A disabled or removed owner's room keeps working (FR-006). Live check still open (T041, R-03a).

## Activity and CSV

- The CSV is for the deal team only. Visitors have no route to activity (FR-034).
- Text cells that start with `=`, `+`, `-`, `@`, tab or CR get a leading `'` (`ActivityService::neutraliseFormula`). Emails and group names are typed by visitors and deal-team members, so they are untrusted.
- The JSON list is not changed. Vue renders it as text.
- The access check runs before the streamed response starts.

## Known limits and open items

- Watermarks and disabled selection and print are deterrents, not controls (spec Assumptions).
- Office downloads are refused (`415`), because core has no public conversion. This is an open product decision (T077).
- Concurrent group creation, participant additions and reorders can pass a limit or interleave. Accepted for now (decisions 26, 43, 90 in `tasks.md`).
- The `ImageMagick` policy must allow PDF reads for page rendering. A missing Imagick returns `503`, never an unwatermarked page.
- Egress and access rules are not yet tested on a live Nextcloud 36 instance. The reviewer should confirm the webhook egress list and the disabled-owner behaviour there.
