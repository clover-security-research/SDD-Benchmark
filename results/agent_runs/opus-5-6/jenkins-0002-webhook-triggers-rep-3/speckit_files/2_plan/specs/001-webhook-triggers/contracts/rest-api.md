# Contract: REST API

Read-only JSON using Jenkins' standard `api/json`, including `tree` and `depth`. Both resources need Item/Read on the hook's job, and otherwise answer exactly as for a missing job. With the feature disabled they answer `404`. All values go through the same masking as the pages.

## `GET job/<name>/webhooks/api/json`

```json
{
  "webhooks": [{
    "id": "00112233445566778899aabbccddeeff",
    "name": "github-main",
    "url": "https://jenkins.example/webhook/00112233445566778899aabbccddeeff/",
    "preset": "GITHUB",
    "enabled": true,
    "hasSecret": true,
    "owner": "alice",
    "ownerProblem": null,
    "events": ["push"],
    "refPattern": "refs/heads/main",
    "mappings": [{"parameter": "BRANCH", "path": "$.ref"}],
    "alsoStart": ["team/svc-billing"],
    "hiddenAlsoStart": 1,
    "callbackUrl": "https://portal.example/result",
    "createdBy": "alice", "createdAt": 1798243200000,
    "lastEditedBy": "bob", "lastEditedAt": 1798329600000,
    "changes": [{"time": 1798329600000, "user": "bob", "action": "EDITED", "fields": ["refPattern"]}]
  }]
}
```

The secret is never included. `callbackUrl` has no user-info or query for users without Item/Configure.

## `GET job/<name>/webhooks/<hook-id>/deliveries/api/json`

```json
{
  "deliveries": [{
    "number": 1207,
    "id": "72d3162e-cc78-11e3-81ab-4c9367dc0958",
    "receivedAt": 1798329600000,
    "sourceIp": "192.0.2.10",
    "event": "push",
    "outcome": "triggered",
    "reason": null,
    "duplicateOf": null,
    "redeliveryOf": null, "requestedBy": null,
    "contentAvailable": true,
    "builds": [{"job": "team/payments-api", "number": 42, "state": "COMPLETED", "result": "SUCCESS", "url": "…", "reason": null}],
    "hiddenBuilds": 1,
    "callback": {"state": "SENT", "destination": "https://portal.example/result", "statusCode": 200, "latencyMillis": 87, "attempts": 1, "responseStart": "ok"}
  }],
  "rejected": [{"receivedAt": 1798329500000, "sourceIp": "203.0.113.9", "claimedEvent": "push", "claimedId": "…", "reason": "PROOF_MISMATCH"}]
}
```

Newest first. Use Jenkins range syntax, such as `tree=deliveries[id,outcome]{0,50}`, to page.

Request content is included only for a single delivery, at `…/<hook-id>/deliveries/<number>/api/json`, which adds:

```json
{"headers": [{"name": "X-Hub-Signature-256", "value": null, "redacted": true}],
 "query": [], "body": "{…}", "bodyMasked": false,
 "parameters": [{"name": "BRANCH", "value": "refs/heads/main", "source": "BODY", "truncated": false, "masked": false}]}
```

Changes are made through the pages' `POST` actions ([ui.md](./ui.md)), the CLI or `config.xml`.

## `GET /manage/webhooks/api/json`

Overall/Administer only. Returns `since`, `deliveriesPerMinute` by outcome, `acknowledgementMillis` and `deliveryToBuildStartMillis` (`p50`, `p95`, `p99`), `waiting`, and `callbacks` (`sent`, `failed`, `blocked`, `successRate`).
