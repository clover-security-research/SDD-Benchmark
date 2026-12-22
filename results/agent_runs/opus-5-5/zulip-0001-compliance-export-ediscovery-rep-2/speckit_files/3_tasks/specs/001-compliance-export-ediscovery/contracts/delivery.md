# Contract: Outbound Delivery (webhook + S3-compatible)

**Feature**: `001-compliance-export-ediscovery`

All outbound connections are made through the server's egress controls
(R6):

- **Webhooks** use `OutgoingSession(role="compliance_delivery")`, which
  goes through Smokescreen.
- **S3** uses a `boto3` client with Smokescreen forced on as its proxy.

The rules that apply to every connection:

- HTTPS only.
- Destinations that resolve to a private, loopback, link-local, or
  cloud-metadata address are refused unless they fall within
  `COMPLIANCE_DELIVERY_ALLOWED_PRIVATE_RANGES`. Those ranges must also
  be listed in `[http_proxy] allow_ranges`.
- Redirects are **not** followed.
- Timeouts are 10 s for connect and 60 s for read on webhooks. S3 uses
  the boto defaults with `retries={"max_attempts": 1}`, because retries
  are owned by Zulip's backoff.

## Webhook completion notice (FR-025)

`POST <destination.url>`

Headers:

```text
Content-Type: application/json
User-Agent: ZulipComplianceDelivery/<ZULIP_VERSION>
X-Zulip-Compliance-Timestamp: 1798762100
X-Zulip-Compliance-Signature: sha256=<hex HMAC-SHA256(signing_secret, timestamp + "." + body)>
```

Body:

```json
{
  "event": "compliance_export.completed",    // or "compliance_export.failed"
  "realm_host": "acme.zulipchat.com",
  "export_id": 42,
  "matter": "LIT-2027-014",
  "status": "completed",
  "manifest_summary": {"message_count": 100412, "conversation_count": 99, "attachment_count": 2210,
                       "user_count": 187, "excluded_item_count": 1, "empty": false},
  "bundle_sha256": "…",
  "bundle_size_bytes": 81234567,
  "fetch_url": "https://acme.zulipchat.com/compliance/bundles/<signed>",
  "fetch_url_expires_at": 1798763000
}
```

What the notice never contains:

- message content, topic names, or user names or emails
- destination credentials
- any token. `fetch_url` is a ≤15-minute signed, single-bundle link
  (FR-030), and fetching it is audited as
  `COMPLIANCE_EXPORT_BUNDLE_FETCHED` with `via=webhook_fetch`.

Success is any `2xx` response. A `408`, a `429`, a `5xx`, or a
connection error is retried. Any other `4xx` response is a permanent
failure.

For failed jobs, the webhook receives `event:
"compliance_export.failed"` with `failure_reason` and no `fetch_url`.

## S3-compatible upload (FR-022)

- Object key: `<s3_path_prefix>zulip-compliance-export-<realm>-<export_id>.tar.gz`.
- A sidecar is written next to it,
  `…-<export_id>.manifest.json`, containing a copy of
  `compliance_manifest.json`.
- The upload is multipart, with 64 MiB parts, from the decrypting
  stream. `ContentMD5` or the default checksum is computed per part.
- No ACL is set; the bucket's defaults apply. The client requests SSE
  with `ServerSideEncryption=AES256` only when the destination enables
  it. **[review]** Exposing that toggle is optional; the default is
  off, because MinIO may not support SSE.
- Success means `CompleteMultipartUpload` returned `200`. When the
  upload fails, the plan aborts the multipart upload to avoid
  orphaned parts.

## Delivery state and audit

The delivery states and attempt history are defined in
[data-model.md](../data-model.md#compliancedeliveryattempt).

The following are recorded in the audit trail:

- `COMPLIANCE_EXPORT_DELIVERED` and `COMPLIANCE_EXPORT_DELIVERY_FAILED`,
  with `destination_summary` and no credentials
- every scheduled run, as `COMPLIANCE_SCHEDULED_RUN_STARTED`
