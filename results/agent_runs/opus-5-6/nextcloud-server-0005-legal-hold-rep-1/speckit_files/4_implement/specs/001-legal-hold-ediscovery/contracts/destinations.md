# Contract: Destinations and Outgoing Connections

All traffic goes through `GuardedHttpClient`. Adapters must not create any other HTTP client.

## Check for every request and redirect

1. Scheme is `https`; no user name or password in the address.
2. Resolve the host; literal addresses are parsed, including unusual notations. Collect **all** addresses.
3. Decide:

| Destination | Allowed if |
|---|---|
| Normal | Every address is public according to `IpAddressClassifier`. `allow_local_remote_servers` is ignored |
| On-premises | Host and port are on the approved list. Loopback and link-local addresses only if approved as a literal address |

4. Connect to one of the checked addresses with `CURLOPT_CONNECT_TO`, also through a proxy. Certificate and SNI use the original host; the bundle includes certificates trusted by the instance admin.
5. Do not follow redirects automatically. At most 5; each starts again at step 1.

## Who receives credentials and content

| Target of a request | Credentials | Export content |
|---|---|---|
| Same scheme, host and port as the destination or an entered upload address | yes | yes |
| Any other permitted address | no | no; delivery fails with `upload_address_missing` |

## Messages to the case team

- Blocked or unresolvable: only `address_not_approved`: "This address cannot be reached. An instance admin has to approve it if it is an on-premises platform." No status, address, timing or DNS detail.
- Otherwise: status and up to 4 KB of the answer as plain text.
- Masking happens before shortening and covers each secret in plain, URL-encoded and Base64 form, as well as access tokens received from the platform.

## Types

| Type | Credentials | Test | Upload |
|---|---|---|---|
| `webdav` | User name and password, or token | `PROPFIND`, depth 0 | `PUT` to `.part`, then `MOVE` |
| `s3` | Access key and secret | `HeadBucket`, then `ListObjectsV2` with one key for the message | Multipart upload; aborted on failure |
| `relativity` | Client ID and secret | Request a token | To the entered upload address. **Contract to be confirmed with a design partner first** ([research](../research.md#open-points-for-review)) |

After an upload the size is compared where the platform reports it.

## Delivery

- Retry after 5, 15, 30, 60, 120 minutes, then every 4 hours, until 24 hours after the start.
- Retried: connection errors, `408`, `429`, `5xx`. Not retried: other `4xx`, `address_not_approved`, `upload_address_missing`.
- Before each attempt: the case is open, export and destination exist, the export has not expired, the person who started it still has the permission. Otherwise `stopped` with a reason.
