# Contract: REST API (Stapler remote API)

**Covers**: FR-043, FR-044 … FR-048, FR-054; US5, US6, US12. Standard Jenkins remote API (`api/json`, `api/xml`, `tree=`, `depth=`), authenticated with the user's session or API token. State-changing calls are `POST` and require a crumb **or** API-token authentication (Jenkins' normal CSRF rules).

## Read endpoints (require `Item.READ` on the job; 404 if feature disabled)

### `GET job/<path>/webhooks/api/json`

```json
{
  "_class": "jenkins.webhooks.WebhooksAction",
  "hooks": [
    {
      "id": "3f9c…(40 hex)",
      "name": "GitHub payments-api",
      "preset": "GITHUB",
      "url": "https://ci.example.com/webhook/3f9c…/",
      "enabled": true,
      "owner": {"id": "alice", "fullName": "Alice Example"},
      "events": ["push", "pull_request"],
      "refPattern": "refs/heads/main",
      "mappings": [{"parameter": "BRANCH", "path": "$.ref"}],
      "alsoStart": ["halden/services/svc-billing"],
      "callbackUrl": null,
      "allowedCallbackDestinations": [],
      "requireTimestamp": false,
      "createdBy": "alice", "createdAt": "2026-12-01T10:00:00Z",
      "lastEditedBy": "bob", "lastEditedAt": "2026-12-05T10:00:00Z"
    }
  ]
}
```

No field contains the secret, its ciphertext, or any derivative (FR-005, US12-2).

### `GET job/<path>/webhooks/<hook-id>/api/json`

Same object as one element above, plus `"history": [{"type","user","time","changedFields","fromOwner","toOwner","note"}]` at `depth=1`.

### `GET job/<path>/webhooks/<hook-id>/deliveries/api/json[?depth=1]`

```json
{
  "deliveries": [
    {
      "id": "72d3162e-cc78-11e3-81ab-4c9367dc0958",
      "receivedAt": "2026-12-13T08:00:00Z",
      "sourceIp": "140.82.115.4",
      "event": "push",
      "outcome": "triggered",
      "reason": "started 1 build",
      "actingUser": "alice",
      "redeliveryOf": null,
      "builds": [{"job": "payments-api", "number": 42, "url": "job/payments-api/42/"}],
      "skipped": [],
      "callback": null,
      "headers": [
        {"name": "X-GitHub-Event", "value": "push", "masked": false},
        {"name": "X-Hub-Signature-256", "value": "****", "masked": true, "verified": true}
      ],
      "queryString": "",
      "contentType": "application/json",
      "bodySize": 7421,
      "body": "{…raw body as UTF-8 text…}",
      "mappedParameters": [{"name": "BRANCH", "value": "refs/heads/main", "source": "BODY", "note": null}],
      "ignoredQueryParameters": []
    }
  ],
  "rejected": [{"time": "…", "sourceIp": "…", "headerNames": ["…"], "bodySize": 12, "reason": "signature mismatch"}],
  "rejectedSuppressed": 0
}
```

`headers`, `queryString`, `body`, `mappedParameters`, `ignoredQueryParameters` appear only at `depth ≥ 1`. Body larger than 1 MB is served separately at `…/deliveries/<seq>/body` (raw, `text/plain; charset=UTF-8`, `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`). Masking identical to UI (FR-041, US5-5).

### `GET job/<path>/webhooks/deliveries/api/json`

Merged list across the job's hooks (newest first, `hookId` added to each entry), same depth rules.

### `GET manage/webhooks/api/json` (requires `Jenkins.SYSTEM_READ`)

`WebhookMetrics`: `deliveriesPerMinute` (map outcome → count), `rejectedPerMinute`, `acceptLatencyMillis {p50, p99}`, `waitingDeliveries`, `deliveryToBuildStartMillis {p50, p99}`, `callbackSuccessRate`, `callbacksPending`.

## Write endpoints

| Method + path | Permission | Effect / response |
|---|---|---|
| `POST job/<path>/webhooks/<hook-id>/deliveries/<delivery-id>/redeliver` | `Item.BUILD` on the job | `201` `{"delivery":"<id>-r<n>"}` (UI: redirect to delivery). Not offered for rejected attempts (they are not deliveries). Builds run on behalf of the caller (FR-045). |
| `POST job/<path>/webhooks/create` (JSON body, see `web-ui-actions.md`) | `Item.CONFIGURE` | `201` `{"id", "url", "secret"}` — the only response that ever contains the secret |
| `POST job/<path>/webhooks/<hook-id>/doDelete` | `Item.CONFIGURE` | `204` |

Errors: `403` missing permission (standard Jenkins `AccessDeniedException3`); `400` validation error with `{"error": "<message>"}` (e.g. "`bob` lacks Build on `svc-ledger`", "a job can have at most 20 webhooks"); `404` unknown hook/delivery.
