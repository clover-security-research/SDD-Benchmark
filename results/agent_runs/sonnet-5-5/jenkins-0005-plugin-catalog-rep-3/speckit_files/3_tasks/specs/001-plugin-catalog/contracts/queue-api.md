# Contract: Queue JSON API

`GET /plugin-catalog/queue/api/json` — Permission: Overall/Read. Supports standard `tree`/`depth` query parameters. Same visibility and redaction as the queue page (FR-037, US8-4).

```json
{
  "_class": "jenkins.plugins.catalog.QueueApi",
  "entries": [
    {
      "id": 17,
      "pluginId": "git",
      "action": "UPGRADE",
      "resolvedVersion": "5.7.0-nw3",
      "siteId": "acme-internal",
      "downloadLocation": "https://repo.example.com/git.hpi?token=REDACTED",
      "sha256": "…",
      "queuedBy": "policy",
      "requestId": null,
      "status": "SKIPPED",
      "reason": "Skipped — security warning",
      "advisoryUrl": "https://www.jenkins.io/security/advisory/…",
      "queuedAt": 1790000000000,
      "startedAt": null,
      "finishedAt": 1790000600000
    }
  ]
}
```

Rules: exported fields are an explicit whitelist; no field may contain a token (verified by test SC-011); `downloadLocation` always passes through the redaction helper; entries older than 400 days (completed) are absent.
