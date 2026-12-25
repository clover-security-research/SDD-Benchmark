# Contract: webhook event and HTTPS delivery

## `export.completed` webhook

Sent through the existing webhook system to webhooks whose new `export` option is on. The option is off for existing webhooks and by default. It covers manual and scheduled exports. Failed exports do not send it.

```json
{
  "event": "export.completed",
  "action": "completed",
  "webhook_id": "uuid",
  "workspace_id": "uuid",
  "workspace_slug": "acme",
  "data": {
    "job_id": "uuid",
    "workspace": { "id": "uuid", "slug": "acme" },
    "initiator": { "id": "uuid", "display_name": "Ada" },
    "trigger": "manual",
    "status": "completed",
    "started_at": "…",
    "completed_at": "…",
    "size_bytes": 123,
    "counts": { "issue": 100 }
  },
  "activity": null
}
```

`initiator` is null for scheduled runs. Headers, signature and retries are those of existing webhooks. The payload never contains a link, storage location, key, warning text or email address.

## HTTPS destination delivery

`PUT <configured address>` with the encrypted archive as the body.

| Header | Value |
|---|---|
| `Content-Type` | `application/octet-stream` |
| `Content-Length` | Archive size |
| `X-Plane-Vault-Job` | Job ID; the same on every retry, so receivers can ignore duplicates |
| `X-Plane-Vault-Filename` | `<job id>.plane` |
| `X-Plane-Vault-Timestamp` | Unix seconds |
| `X-Plane-Vault-Content-SHA256` | Hex digest of the body |
| `X-Plane-Vault-Signature` | `v1=<hex>` |
| `Authorization` | `Bearer <token>`, if configured |

Signature: `HMAC-SHA256(signing_secret, "v1\n<timestamp>\n<job id>\n<content length>\n<content sha256>")`.

Receivers should verify the signature, reject timestamps older than 5 minutes when the request starts, hash the body as it arrives, and compare the digest before accepting the file.

- Any `2xx` is success. Redirects are not followed and count as failures.
- After a failure there are up to 3 retries, after about 1, 5 and 30 minutes.
- A refused address or rejected credentials is not retried.
- A test request has a small fixed body and `X-Plane-Vault-Test: 1`.

## S3-protocol delivery

Objects are written as `<prefix><workspace id>/<completed time>-<job id>.plane`, using a multipart upload that is aborted on failure. The credentials need permission to put objects and abort uploads. The connection test also deletes its test object, and reports a warning if it cannot.
