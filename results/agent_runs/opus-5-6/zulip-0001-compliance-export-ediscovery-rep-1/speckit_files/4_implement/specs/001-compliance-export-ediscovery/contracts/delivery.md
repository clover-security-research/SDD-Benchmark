# Contract: Delivery

Both types use the connection rules in [R15](../research.md#r15-contacting-customer-destinations).

## Webhook

`POST` with `Content-Type: application/json`:

```json
{
  "event": "compliance_export.completed",
  "delivery_id": "5e0c6c0e-...",
  "job_id": 81,
  "state": "completed",
  "exception_count": 0,
  "url": "https://zulip.example.com/api/v1/compliance/exports/81"
}
```

Events: `compliance_export.completed`, `compliance_export.failed`, `compliance_destination.test`. The body never
contains a matter, custodian, message or download link. `url` needs an operator's credentials or a compliance token.

| Header | Value |
|---|---|
| `X-Zulip-Compliance-Timestamp` | UNIX time of this attempt |
| `X-Zulip-Compliance-Signature` | `v1=` and hex HMAC-SHA256 of `<timestamp>.<raw body>`, using the signing secret |

Receivers should compare signatures in constant time, reject timestamps over 5 minutes old, and ignore repeated
`delivery_id` values. The ID stays the same across retries. Any 2xx response within 30 seconds is success. Redirects
are failures.

## S3-compatible storage

Objects are written under `<prefix>/<job_id>/`: all parts, then `manifest.json` last. A set without the manifest is
incomplete. Keys omit the matter ID.

Required permissions: `s3:PutObject` and `s3:AbortMultipartUpload`; `s3:DeleteObject` for the test; and
`s3:GetObject` for stores that do not return SHA-256 checksums. Delivery succeeds only once every object's integrity
is confirmed ([R16](../research.md#r16-s3-delivery-without-boto3-networking)). Retries overwrite the same keys.
Unfinished multipart uploads are aborted on failure or cancellation.

## Failure codes

`dns_failure`, `connection_failed`, `timeout`, `tls_verification_failed`, `address_not_permitted`,
`redirect_refused`, `authentication_failed`, `http_error` (with status number), `integrity_unverified`,
`bundle_removed`, `access_lost`.

Response bodies and headers are never stored, logged or returned. `address_not_permitted` is not retried
automatically and does not reveal the resolved address. Its message tells the operator to ask the server administrator.
