# Contract: Delivery to customer destinations

Two outbound interfaces: the completion notice (an HTTPS POST from the Zulip
server) and the bucket push (S3 API calls from the Zulip server). Both are
made only after the export has completed, through the server's outgoing
proxy.

## Completion notice

### Request

```http
POST <configured url>
Content-Type: application/json
User-Agent: ZulipComplianceExport/<server version>
X-Zulip-Compliance-Signature: t=1798762360,v1=5f2c…
```

```json
{
  "type": "compliance_export_completed",
  "realm_url": "https://example.zulipchat.com",
  "job_id": 41,
  "schedule_id": 3,
  "matter_reference": "LIT-2027-014",
  "status": "completed",
  "date_completed": 1798762300,
  "bundle_expires_at": 1801354300,
  "sha256sum_hex": "…",
  "tarball_size_bytes": 1048576,
  "job_url": "https://example.zulipchat.com/api/v1/compliance/exports/41",
  "download_request_url": "https://example.zulipchat.com/api/v1/compliance/exports/41/download"
}
```

The body contains no message content, no custodian identities, no download
link, and no token. `job_url` and `download_request_url` are ordinary API
endpoints that require compliance credentials (FR-036); holding the notice
grants nothing.

### Verification by the receiver

1. Split the header into `t` and `v1`.
2. Compute `HMAC-SHA256(signing_secret, t + "." + raw_request_body)` and
   compare with `v1` in constant time.
3. Reject if `t` is more than 5 minutes from the receiver's clock.

`signing_secret` is the `delivery_signing_secret` returned once when the
export or schedule was created.

### Outcome handling

| Destination behavior | Result |
|---|---|
| 2xx within 10 seconds | `delivered` |
| 3xx | Not followed; permanent failure, category `refused` |
| 401, 403 | Permanent, `not_authorized` |
| Other 4xx | Permanent, `refused` |
| 5xx | Temporary, `refused` |
| Connection failure | Temporary, `unreachable` |
| Timeout | Temporary, `timed_out` |
| TLS or certificate failure | Permanent, `tls_error` |
| Destination fails validation or the proxy denies it | Permanent, `not_allowed` |

The response body and headers are discarded. They are not stored, logged, or
shown to anyone.

## Bucket push

| Aspect | Contract |
|---|---|
| Protocol | S3 API over HTTPS with certificate verification, to the configured `endpoint_url`, path-style addressing, SigV4 with the supplied credentials and region |
| Object key | `<key_prefix>zulip-compliance-export-<realm subdomain>-<job id>.tar.gz` |
| Object content | The plaintext bundle tarball (see `bundle-format.md`); the server's at-rest encryption is removed before upload, so the customer's bucket policy governs encryption there |
| Object metadata | `x-amz-meta-zulip-job-id`, `x-amz-meta-sha256` |
| Operations used | Multipart upload calls and `PutObject` only; the server never lists, reads, or deletes in the customer's bucket |
| Credentials | Only the ones supplied for this destination; never the server's own storage credentials, environment credentials, or instance metadata |

| Destination behavior | Result |
|---|---|
| Upload succeeds | `delivered` |
| Access denied, invalid credentials, signature mismatch | Permanent, `not_authorized` |
| No such bucket | Permanent, `refused` |
| Entity too large | Permanent, `too_large` |
| 5xx, slow down | Temporary, `refused` |
| Connection failure, timeout, TLS failure, validation failure | As for notices |

## Destination rules (both types)

- Scheme `https` only; no username or password in the URL.
- Checked when saved and again before every attempt: every address the host
  resolves to must be publicly routable, unless the server operator has
  allowed it (see `server-configuration.md`).
- At connection time the outgoing proxy applies the same rule to the address
  actually connected to.
- A rejected destination is reported as `not_allowed` with no information
  about what it resolved to.

## Retry schedule

First attempt immediately after the export completes; then after 1, 2, 4, 8,
and 16 hours (six attempts). A permanent failure, the sixth temporary
failure, bundle expiry, or job deletion ends delivery. After a final failure
the job is `delivery_failed` and the bundle stays downloadable until it
expires. Each final outcome writes one audit record.
