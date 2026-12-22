# Contract: Outbound requests (test connection and delivery)

Every outbound request is built by `OutboundRequestGuard` and sent through `OCP\Http\Client\IClientService`. No other code in the app opens network connections (FR-038–041).

## Address policy

| Endpoint host | Allowed? | Client options |
|---|---|---|
| Public host (every resolved address passes `IRemoteHostValidator`) | yes | `nextcloud.allow_local_address = false`. Client applies DNS pinning and the internal-address check. |
| Host on `approved_onprem_hosts` (exact, case-insensitive host match) | yes | `nextcloud.allow_local_address = true`, plus the guard's own redirect callback |
| Any other host resolving to a private, loopback, link-local, ULA, CGNAT, multicast, unspecified or otherwise internal address | **no**, refused before any socket is opened | – |
| Instance has `allow_local_remote_servers = true` | The guard still enforces the table above with `OC\Net\IpAddressClassifier` and pins the checked IP via `CURLOPT_RESOLVE` | |

Refusal message (shown to the user and stored as the delivery's last message):

> Destination address is not allowed (internal network). Ask an administrator to approve this host as an on-premises review platform.

## Scheme and redirects (FR-039)

- The endpoint must be `https://`. `http://` is accepted only when `onprem = true` and the host is approved.
- Redirects use `allow_redirects = {max: 5, strict: true, protocols: [https] (+ http only for approved onprem), on_redirect: guard}`.
- `on_redirect` re-runs the address policy on the target. It throws if a redirect goes from `https` to `http`, or if the target host is internal and not approved. A redirect from an approved host is followed only to hosts that are public or also approved.
- A 6th redirect fails with "Too many redirects".
- S3 region redirects (301/307 with `x-amz-bucket-region`) and Relativity upload-host redirects are re-signed or re-authorised and pass through the same callback.
- The check runs on **every** request: test, each delivery attempt, each retry, and each hop. Results of earlier checks are never reused (DNS changes, spec edge case).

## Request shapes per destination type

| Type | Test connection | Delivery |
|---|---|---|
| `webdav` | `PROPFIND` (Depth: 0) on endpoint, Basic auth | `MKCOL <endpoint>/<case-matter-number>/` if 404, then `PUT <endpoint>/<case-matter-number>/<caseId>-<exportId>.zip` (streamed body) |
| `s3` | `HEAD` bucket, SigV4 (`Aws\Signature\SignatureV4`) | `PUT` object `<prefix>/<caseId>-<exportId>.zip` (≤ 5 GB), multipart upload above. All requests are signed with SigV4 and sent through `IClient`. |
| `relativity` | `GET` version/health endpoint with bearer token | Upload to the workspace import endpoint with the bearer token, following an upload-host redirect within the policy. The exact endpoints are to be validated with the design partner (research R15). |

## Responses

- **Test connection** returns `{httpStatus, message, refused}`. `message` holds the first 4096 bytes of the response body, decoded as UTF-8 with invalid sequences replaced. It is shown as plain text and never rendered as HTML (FR-040).
- **Delivery attempt** stores `last_http_status`, `last_message` (≤ 4096 bytes), `attempts` and `last_attempt_at`. Success means a 2xx on the final upload request.

## Retry policy (FR-041)

- On failure (network error, refusal, non-2xx), the next attempt is scheduled `min(2^(attempts-1), 60)` minutes later via `IJobList::scheduleAfter`.
- Retries stop when `now − first_attempt_at ≥ 24h`, and the status becomes `failed`.
- An address-policy refusal is retried like any other failure, because the policy is re-evaluated on each attempt and the admin may approve the host in the meantime.
- Every attempt is logged in the case log as `delivery.attempted`, with status. Success is logged as `delivery.succeeded` in the case log and in the admin audit log (`legal_hold.delivery.succeeded`: export, destination, actor, time). The final failure is logged as `delivery.failed`.

## Credentials

- Stored only as `ICrypto::encrypt(json_encode(credentials))`, decrypted in memory just before signing or authenticating, and never logged.
- The API returns `hasCredentials` and `credentialHint` (username or access key ID with all but the last 4 characters replaced by `•`). Secrets are never returned (FR-037).
- Exceptions and response messages are scrubbed of the `Authorization` header and of credential values before they are stored or shown.
