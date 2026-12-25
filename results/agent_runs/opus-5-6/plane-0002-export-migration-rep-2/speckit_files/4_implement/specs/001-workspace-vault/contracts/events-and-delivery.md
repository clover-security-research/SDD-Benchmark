# Contract: Webhook events and customer destinations

## Webhook events

Sent only to active webhooks with `vault = true`, through the existing sender: headers `X-Plane-Event`,
`X-Plane-Delivery`, `X-Plane-Signature` (HMAC-SHA256 of the body with the webhook secret).

Events: `export.completed`, `export.failed`, `backup.completed`, `backup.failed`, `delivery.completed`,
`delivery.failed`, `import.completed`, `import.failed`.

```json
{
  "event": "export.completed",
  "action": "completed",
  "webhook_id": "…",
  "workspace_id": "…",
  "workspace_slug": "acme",
  "data": {
    "job_id": "…", "type": "manual_export", "initiated_by": "…",
    "started_at": "…", "finished_at": "…",
    "outcome": "completed_with_warnings", "failure_code": null,
    "size": 73400320, "sha256": "…"
  },
  "activity": null
}
```

`data` is built from this fixed list, not from a model serializer. Never present: links, storage or destination
locations, hosts, passphrases, credentials, emails, warning details. `initiated_by` is null for backups.

## Customer buckets

Object key: `<prefix>/plane-vault/<workspace id>/<date>-<archive id>.plane`. Credentials need to put, read metadata of,
list parts of, abort and delete objects under the prefix. The connection test writes, checks and deletes
`<prefix>/plane-vault/connection-test-<random>`, using the same guarded path as real deliveries.

## HTTPS endpoint

```http
POST <configured URL>
Content-Type: application/vnd.plane.archive
Content-Length: <size>
X-Plane-Vault-Event: delivery            (or "test", with a short body)
X-Plane-Vault-Delivery: <delivery id>    (the same on every retry; use it to ignore duplicates)
X-Plane-Vault-Archive: <archive id>
X-Plane-Vault-SHA256: <hex digest of the body>
X-Plane-Vault-Timestamp: <unix seconds>
X-Plane-Vault-Signature: v1=<hex HMAC-SHA256>
```

Signed text: `timestamp + "." + delivery id + "." + archive id + "." + sha256`, with the admin-supplied signing secret
(at least 32 characters). Receivers should recompute the body digest and refuse timestamps older than 5 minutes.

Success is a 2xx with a body of at most 4 KiB: `{"sha256": "<the digest received>"}`. Redirects are not followed.

| Response | Result |
|---|---|
| 2xx with matching digest | delivered |
| 2xx with missing or different digest | failed, retried (`rejected`) |
| 408, 425, 429, 5xx, timeout, connection failure | retried |
| 3xx, other 4xx, address not allowed | failed, not retried |

## Clarifications made during implementation

- Retries of a delivery are counted from when the backup was made. Backups and deliveries stop while Vault is off, and
  erasure goes on.
- Changing a destination's address gives up the copies at the old one. They are listed as `delete_failed`.
- Audit actions added: `archive.opened` in the trail of the archive's workspace when an import opens it, and
  `key.rotated` and `key.revoked` with a `scope` for the instance's signing and recovery keys. An erasure that is given
  up because the destination changed has the reason `destination_changed`.
