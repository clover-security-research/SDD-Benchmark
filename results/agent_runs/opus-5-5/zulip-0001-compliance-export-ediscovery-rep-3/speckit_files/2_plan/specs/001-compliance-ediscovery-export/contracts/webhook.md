# Contract: Webhook completion notice (outbound)

When a job with a `webhook` destination reaches `succeeded`, Zulip sends one POST.
It also sends one when the job reaches `failed`.

**Request**

- `POST <configured https URL>`. Sent through `OutgoingSession(role="compliance_delivery")`
  and Smokescreen, with `allow_redirects=False` and a timeout of
  `COMPLIANCE_DELIVERY_TIMEOUT_SECONDS` (default 30).
- Headers:
  - `Content-Type: application/json`
  - `User-Agent: ZulipComplianceDelivery/<ZULIP_VERSION>`
  - `X-Zulip-Compliance-Event: export.succeeded` or `export.failed`
  - `X-Zulip-Compliance-Delivery: <uuid>`. Stable across retries of the same
    delivery, so receivers can de-duplicate.
  - `X-Zulip-Compliance-Timestamp: <unix seconds>`
  - `X-Zulip-Compliance-Signature: v1=<hex HMAC-SHA256(signing_secret, timestamp + "." + body)>`
- Body (no message content, FR-026):

```json
{
  "event": "export.succeeded",
  "realm_url": "https://example.zulipchat.com",
  "export_id": 81,
  "matter_id": "LIT-2027-014",
  "state": "succeeded",
  "manifest_summary": {
    "custodian_count": 2, "message_count": 4210, "conversation_count": 57,
    "attachment_count": 33, "omitted_item_count": 0
  },
  "bundle": {"size_bytes": 10485760, "sha256": "…"},
  "fetch_url": "https://example.zulipchat.com/compliance/exports/bundle/<signed-token>",
  "fetch_url_expires_at": 1795000900
}
```

**Semantics**

- Any 2xx response is success. Any other status, timeout, connection error, proxy
  denial, or 3xx is a failed attempt.
- Retries: 5 attempts total, with delays of 5 min, 30 min, 2 h, 6 h, 16 h. Each
  retry gets a **fresh** `fetch_url`. Each issued link writes a
  `BUNDLE_DOWNLOAD_LINK_ISSUED` audit entry with `details.via = "webhook"`.
- Final failure: the job's `delivery.state` becomes `failed` with `EXPORT_DELIVERY_FAILED`
  audited. The bundle stays downloadable until `expires_at`.

# Contract: S3-compatible delivery (outbound)

- Uses a boto3 `s3` client with `endpoint_url`, `region_name`, and the decrypted
  credentials, and `Config(proxies={https: <smokescreen>}, retries={"max_attempts": 1}, signature_version="s3v4")`.
  It never reuses Zulip's own S3 credentials.
- Uploads two objects:
  - `<path_prefix>zulip-compliance-<realm_subdomain>-<export_id>-<YYYYMMDDTHHMMSSZ>.tar.gz`
  - the same name with `.manifest.json`
- Both are uploaded with `ContentMD5`/checksums. The manifest is written last, so it
  acts as a completion marker.
- Success and retry semantics are the same as for webhooks. The audit destination
  records the endpoint, region, bucket, and object keys, never credentials.
