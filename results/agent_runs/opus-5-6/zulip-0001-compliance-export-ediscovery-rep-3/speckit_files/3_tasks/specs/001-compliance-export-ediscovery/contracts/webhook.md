# Contract: Completion Webhook

`POST` to the saved `https` address. Redirects are not followed. Any `2xx` within 10 seconds counts as received; anything else is retried (research R13).

## Body

```json
{
  "version": 1,
  "type": "export.completed",
  "delivery_id": "0b0c3a52-5a2e-4f0e-9f5e-3f3a1f5b8c11",
  "export_id": 31,
  "status": "completed_with_exceptions",
  "fetch_url": "https://org.example.com/api/v1/compliance/exports/31/bundle"
}
```

`type` is `export.completed` or `test`. A `test` has `export_id`, `status` and `fetch_url` set to null.

Nothing else is ever added without a new `version`. In particular there is no matter, custodian, channel, count or signed link. `fetch_url` requires a compliance token.

## Headers

| Header | Value |
|---|---|
| `X-Zulip-Compliance-Delivery` | Same as `delivery_id`; unchanged across retries |
| `X-Zulip-Compliance-Timestamp` | Unix seconds when this attempt was sent |
| `X-Zulip-Compliance-Signature` | `v1=` + hex HMAC-SHA256 of `<timestamp>.<raw body>` using the signing secret |

## Receiver checks

1. Compute the signature over the raw body and compare in constant time.
2. Reject timestamps more than 5 minutes from now.
3. Ignore a `delivery_id` already processed.

When an export has both an S3 destination and a webhook, the webhook is sent after the S3 upload is verified or has finally failed.
