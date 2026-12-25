# Contract: Sync log entry and download format

The on-screen entry and each element of the downloaded JSON array have the same shape (FR-033).

```json
{
  "id": "uuid",
  "createdAt": "2026-12-24T10:15:30.123Z",
  "method": "PATCH",
  "path": "/scim/v2/Users/6f1c...",
  "query": "",
  "resource": "Users",
  "status": 200,
  "durationMs": 42,
  "request": {
    "headers": { "authorization": "[REDACTED]", "content-type": "application/scim+json" },
    "body": { "Operations": [{ "op": "replace", "value": { "active": "false" } }] }
  },
  "response": { "body": { "id": "6f1c...", "active": false } },
  "truncated": false
}
```

## Rules

- Redaction marker: the string `[REDACTED]`. It replaces `Authorization`, `Cookie` and `Set-Cookie` header values, any key matching (case, underscore and hyphen insensitive) `password`, `secret`, `token`, `credential`, and any occurrence of the connection's bearer token in a string. Nothing else is altered (A-4).
- Redaction is applied before the entry is queued, so unredacted secrets are never persisted anywhere, including Redis.
- Fields larger than 256 KB are cut and `truncated` is set to true.
- Filters: `status` class, `method`, `resource`, and `q` (case-insensitive substring of an email or externalId found anywhere in path, query or body).
- Download file name: `directory-sync-log-<yyyymmdd>.json`, content type `application/json`, newest first, same filters as the list view.
- Retention: 30 days, deleted by the daily cleanup task.
