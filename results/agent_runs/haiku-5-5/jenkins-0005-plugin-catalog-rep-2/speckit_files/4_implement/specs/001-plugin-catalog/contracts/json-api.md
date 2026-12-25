# Contract: Machine-Readable JSON Output

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Every catalog model object is `@Exported`, so Jenkins' standard `api/json` and `api/xml` suffixes work on each object page. The explicit endpoints below are the stable contract. Output follows the same visibility rules as the web pages (FR-034), and is redacted as described in FR-011.

## Global rules

- Tokens never appear in any field, under any suffix (SC-008). A `Secret`-typed property is not exported.
- Any URL field is the redacted form: the token query parameter is removed (FR-011, FR-033).
- Times are ISO-8601 UTC instants with an offset (`2026-12-24T16:37:00Z`).
- Unknown fields may be added in later versions; consumers must ignore them.

## `GET /plugin-catalog/queue/api/json` (FR-033, FR-034)

Returns the queue and history.

```json
{
  "entries": [
    {
      "id": 17,
      "pluginId": "git",
      "actionType": "UPGRADE",
      "status": "INSTALLED",
      "resolvedVersion": "5.7.1",
      "siteId": "internal-artifactory",
      "siteName": "Internal Artifactory",
      "downloadAddress": "https://repo.example.com/jenkins/plugins/git.hpi",
      "sha256": "base64-or-hex-as-published",
      "queuedBy": "alice",
      "requestId": 42,
      "reason": null,
      "advisoryUrl": null,
      "queuedAt": "2026-12-23T18:00:00Z",
      "startedAt": "2026-12-24T02:00:03Z",
      "finishedAt": "2026-12-24T02:00:41Z"
    }
  ]
}
```

- `status` is one of `QUEUED`, `RUNNING`, `INSTALLED`, `ROLLED_BACK`, `FAILED`, `SKIPPED`, `CANCELLED`.
- `reason` is required for `FAILED`, `SKIPPED` and `CANCELLED`. Skipped examples: "Security warning" (with `advisoryUrl`), "Artifact changed", "No change needed".
- Completed entries older than 400 days are omitted (FR-035).
- Supports `?status=` filter and `?pluginId=` filter.

## `GET /plugin-catalog/requests/{id}/approvals.json` (FR-039)

The approval history export for one request, for an external change board.

```json
{
  "id": 42,
  "pluginId": "git",
  "requestedVersion": "5.7.1",
  "sourceType": "SITE",
  "siteId": "internal-artifactory",
  "justification": "Needed for the release pipeline.",
  "status": "APPROVED",
  "approvals": [
    { "userId": "bob", "approvedAt": "2026-12-23T09:12:00Z", "artifactSha256": null },
    { "userId": "carol", "approvedAt": "2026-12-23T10:03:00Z", "artifactSha256": null }
  ],
  "history": [
    { "type": "FILED", "actor": "alice", "at": "2026-12-23T08:55:00Z" },
    { "type": "APPROVED", "actor": "bob", "at": "2026-12-23T09:12:00Z" },
    { "type": "APPROVED", "actor": "carol", "at": "2026-12-23T10:03:00Z" }
  ]
}
```

- Lists every approver, the time of each approval, and the justification (US8 scenario 3).
- For source-address requests, `sourceAddress` is included in redacted form and `artifactSha256` is set on each approval.

## `GET /plugin-catalog/sites/api/json`

```json
{
  "sites": [
    {
      "id": "internal-artifactory",
      "displayName": "Internal Artifactory",
      "metadataAddress": "https://repo.example.com/jenkins/update-center.json",
      "private": true,
      "owner": "dana",
      "tokenSaved": true,
      "tokenParameter": "token",
      "lastVerification": { "result": "VERIFIED", "message": "3 plugins found; signature OK" }
    }
  ]
}
```

- `token` is never included. `tokenSaved` is a boolean only (FR-011).
- `metadataAddress` is redacted.

## `GET /plugin-catalog/api/json` (catalog entries)

```json
{
  "enabled": true,
  "latestEnabled": false,
  "entries": [
    {
      "pluginId": "git",
      "policy": "LATEST_PATCH",
      "pinnedVersion": null,
      "notes": "Team standard",
      "addedBy": "alice",
      "addedAt": "2026-12-20T12:00:00Z",
      "requestId": 42
    }
  ]
}
```

## Errors

Errors use Jenkins' standard status codes: 403 for permission refusals, 404 when the feature is off or the object does not exist, 409 for state conflicts (for example, approving a request whose source preview failed), and 400 for validation errors. Error bodies carry a human-readable message and never echo a token or a raw token-bearing URL.
