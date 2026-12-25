# Contract: Destination Connections

All requests to destinations go through `GuardedHttpClient`. Nothing else in the app may open a connection to an address entered by a user.

## Address rules

Applied to each hop of each test, attempt, retry and redirect:

1. Scheme `https`. `http` only for an approved platform with `allow_plain_http`. No user info in the URL.
2. Resolve the host once (A, AAAA, and the system resolver for names in `/etc/hosts`). No address: refuse; at a delivery this counts as a failed attempt, as the name server may be unavailable.
3. Check **all** addresses, after unwrapping IPv4 embedded in IPv6:

| Address | Result |
|---|---|
| Loopback, link-local, unspecified, multicast, broadcast | Refused |
| Address of this Nextcloud installation | Refused |
| Other internal address, or internal host name | Allowed only if the destination is marked on-premises **and** host and port are on an approved platform |
| Public | Allowed |

One refused address refuses the hop.

4. Request the URL with the host name as it was checked. Connect to a checked address (`CURLOPT_CONNECT_TO`), with certificate and host name verification against the requested name. With a configured proxy, the tunnel is opened to the checked address.

`allow_local_remote_servers`, `allow_local_address` and `dns_pinning` have no influence.

The rules are also applied when saving, for an early message; the decisive check is at connection time.

## Redirects

- At most 5. Only 307 and 308 repeat a request with a body; 301, 302 and 303 are followed for reading only, and are a failure for uploads.
- Same host and port: credentials are kept. Different: only if both are hosts of the same approved platform. Otherwise the redirect is a failure and is not followed, as the request is useless without credentials.
- From `https` to `http`: never.

## Test

| Type | Request |
|---|---|
| WebDAV | `PROPFIND`, depth 0, on the endpoint |
| S3-compatible | `HeadBucket`, then `ListObjectsV2` with the prefix and `max-keys=1` |
| Relativity | Token request, then a read of the workspace |

Result: HTTP status and up to 4 KB of the body as text. Client secrets, passwords, access tokens and `Authorization` values are replaced by `***` in plain, URL-encoded and Base64 form, before truncation. Clients show it as plain text. Token responses are never shown.

For an approved platform, connection errors are described (such as "certificate not trusted"). For a refused address only *"This address is not approved"*.

## Delivery

- The package is uploaded under its file name. WebDAV: `PUT`. S3: multipart, aborted on failure. Relativity: see [research R16](../research.md#r16-destination-types).
- Before each attempt and each S3 part, and during an upload: the person who started the delivery still has access to the content of the case (else `creator_not_on_team`), case open, export not expired, destination present and permitted.
- Success is a 2xx status of the last request. The size is verified for S3 (`HeadObject`).
- Authentication errors (401, 403) are retried like others, since credentials can be corrected during the 24 hours.
