# Contract: Review-platform requests and occ commands

## Outbound requests

All outbound requests go through `OCP\Http\Client\IClientService`. The per-request option `nextcloud.allow_local_address` is `true` only for destinations marked on-premises (FR-035). Redirects are followed and each hop is checked (FR-038).

### WebDAV

- **Credentials**: the stored object holds `username` and `password`.
- **Test connection**: `PROPFIND <endpoint>` with `Depth: 0`, basic auth from the stored credentials. Response: HTTP status and first 4 KB of the body (FR-036).
- **Deliver**: `PUT <endpoint>/<export id>/<path>` for each native file and for `loadfile.csv`, `caselog.csv` and `notfound.csv`. Basic auth. Any `2xx` is success.

### S3-compatible

- **Credentials**: the stored object holds `accessKey`, `secretKey` and `bucket`. The bucket is not a separate destination field.
- **Test connection**: signed `HEAD <endpoint>/<bucket>` (AWS Signature Version 4, region from the endpoint or `us-east-1`).
- **Deliver**: signed `PUT <endpoint>/<bucket>/<export id>/<path>`. Key and secret from the stored credentials.
- Payload hash is the SHA-256 of the body. Files are sent one request each.

### Relativity

- Connector interface only in this release. The request format is **not yet defined**; it must be confirmed from the Relativity documentation before the connector is implemented. Test connection and delivery are disabled for this type until then.

### Retry policy

Temporary failures (network errors, HTTP `429` and `5xx`) are retried with increasing waits for up to 24 hours. Other `4xx` responses fail at once. The last status and response are kept on the delivery (FR-037).

The waits are 1, 2, 4, 8, 16 and 32 minutes, then one hour each. The delivery fails when the next wait would bring the total scheduled wait past 24 hours. The total counts the scheduled waits, not the time the cron jobs took. The last response is kept up to 4 KB.

## occ commands

Registered from `apps/legal_hold/lib/Command/`. Output is human-readable by default and JSON with `--output=json` (Nextcloud's standard option).

| Command | Purpose | FR |
|---|---|---|
| `legal_hold:case:list [--status=open\|closed]` | List cases: ID, name, matter number, owner, status | FR-049 |
| `legal_hold:case:custodians <caseId>` | List custodians of a case: UID, hold type, added, notified, acknowledged, removed | FR-049 |
| `legal_hold:held:list` | List held accounts with the open cases that hold them | FR-049 |

Commands read data directly and do not write case or hold state. They do not show preserved content.
