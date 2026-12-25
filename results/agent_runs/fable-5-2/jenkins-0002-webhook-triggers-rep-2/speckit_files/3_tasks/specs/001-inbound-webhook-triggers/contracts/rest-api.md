# Contract: REST API and Web Endpoints

Requirements: FR-001, FR-005 – FR-008, FR-039 – FR-048, FR-052. All paths are relative to the job URL (`job/<name>/`, nested for folders). Standard Jenkins authentication and CSRF protection apply to everything here.

When the feature is switched off (`jenkins.webhooks.enabled=false`) none of these paths exist (`404`).

## Read (Item/Read on the job; denied exactly as the job itself)

| Method and path | Returns |
|---|---|
| `GET webhooks/` | Hook list page |
| `GET webhooks/api/json` | Hooks of the job |
| `GET webhooks/<hook-id>/` | Hook page: owner, URL, example request (Generic), settings, history |
| `GET webhooks/<hook-id>/api/json` | One hook, with history |
| `GET webhooks/deliveries/` | **Deliveries** view for the job, grouped per hook |
| `GET webhooks/<hook-id>/deliveries/api/json` | Deliveries and rejected attempts of the hook, newest first |
| `GET webhooks/<hook-id>/deliveries/<record>/api/json` | One delivery |
| `GET webhooks/<hook-id>/deliveries/<record>/body` | Stored body: `text/plain; charset=utf-8`, `X-Content-Type-Options: nosniff`, `Content-Disposition: attachment` |

The standard `tree`, `depth` and `api/xml` forms of the Jenkins remote API work as usual.

### `webhooks/api/json`

```json
{
  "_class": "jenkins.webhooks.WebhooksAction",
  "limit": 20,
  "hooks": [
    {
      "id": "3f9c…",
      "name": "github-main",
      "preset": "GITHUB",
      "url": "https://jenkins.example.com/webhook/3f9c…/",
      "owner": "alice",
      "enabled": true,
      "events": ["push"],
      "refPattern": "refs/heads/main",
      "mappings": [{ "name": "BRANCH", "path": "$.ref" }],
      "urlParameters": ["ENV"],
      "alsoStart": ["team/svc-billing"],
      "callbackUrl": null,
      "allowedCallbackPrefixes": [],
      "createdBy": "alice",
      "createdAt": 1798200000000,
      "lastEditedBy": "bob",
      "lastEditedAt": 1798203600000
    }
  ]
}
```

There is no `secret` property, in any form, at any depth.

### `webhooks/<hook-id>/deliveries/api/json`

```json
{
  "_class": "jenkins.webhooks.HookDeliveries",
  "hookId": "3f9c…",
  "historySize": 500,
  "deliveries": [
    {
      "record": 118,
      "deliveryId": "72d3162e-cc78-11e3-81ab-4c9367dc0958",
      "receivedAt": 1798203700000,
      "sourceAddress": "192.0.2.10",
      "event": "push",
      "outcome": "TRIGGERED",
      "reason": "started 2 of 3 jobs",
      "redeliverable": true,
      "redeliveryOf": null,
      "redeliveredBy": null,
      "credentialCheck": "PASSED",
      "headers": [
        { "name": "X-GitHub-Event", "value": "push", "redacted": false },
        { "name": "X-Hub-Signature-256", "value": null, "redacted": true }
      ],
      "queryString": "ENV=prod-eu&debug=1",
      "queryParameters": [
        { "name": "ENV", "status": "USED" },
        { "name": "debug", "status": "IGNORED" }
      ],
      "mappedParameters": [
        { "name": "BRANCH", "path": "$.ref", "status": "MATCHED", "value": "refs/heads/main" },
        { "name": "API_KEY", "path": "$.key", "status": "MATCHED", "value": "****" }
      ],
      "targets": [
        { "job": "team/dispatch", "state": "COMPLETED", "buildNumber": 42, "result": "SUCCESS", "url": "job/team/job/dispatch/42/" },
        { "job": "ops/deploy-prod", "state": "NOT_STARTED", "notStartedReason": "the hook's owner cannot build this job, or it does not exist" }
      ],
      "callback": { "state": "SENT", "destination": "https://portal.example.com/ci", "status": 200, "latencyMillis": 84, "attempts": 1, "responseExcerpt": "ok" },
      "bodySize": 7421,
      "bodyUrl": "webhooks/3f9c…/deliveries/118/body"
    }
  ],
  "rejected": [
    { "time": 1798203650000, "sourceAddress": "198.51.100.7", "event": "push", "deliveryId": null, "reason": "CREDENTIAL_MISMATCH" }
  ]
}
```

- Redactions are the same as in the UI (FR-041): credential and signature header values are absent (they were never stored); sensitive mapped values are masked.
- The body is not inlined in listings; it is fetched from `bodyUrl`.
- Rejected attempts carry no body, headers or credentials and have no `record`.

## Change (all `POST`)

| Path | Permission | Effect |
|---|---|---|
| `webhooks/create` | Item/Configure + Build rule | Creates a hook from the form; the response page shows the secret **once** (`Cache-Control: no-store`) |
| `webhooks/<hook-id>/configSubmit` | Item/Configure + Build rule | Saves events, ref pattern, mappings, URL parameter list, also-start list, callback settings, name |
| `webhooks/<hook-id>/enable` | Item/Configure + Build rule | |
| `webhooks/<hook-id>/disable` | Item/Configure | |
| `webhooks/<hook-id>/doDelete` | Item/Configure | Removes the hook, its history and its deliveries |
| `webhooks/<hook-id>/regenerateSecret` | Item/Configure + Build rule | Response shows the new secret once. GitLab preset may post its own secret (≥ 20 characters) |
| `webhooks/<hook-id>/takeOwnership` | Item/Configure + Build rule | Current user becomes owner |
| `webhooks/<hook-id>/deliveries/<record>/redeliver` | Item/Build on the hook's job **and** on every job in its current also-start list | New delivery `<original>-r<n>`; refused for rejected attempts (they have no `record`) |
| `webhooks/convertRemoteTrigger` | Item/Configure + Build rule | Creates a Generic hook owned by the current user with a new secret (shown once); the remote trigger is untouched |

**Build rule**: the acting user holds Item/Build on the hook's job and on every job in the resulting also-start list.

### Errors

| Status | When |
|---|---|
| `403` | Missing permission. For a target job the message is always "*name*: no such job, or you are not permitted to build it." |
| `400` | Validation failure (21st hook, invalid path/pattern/URL, unknown event for the preset, short GitLab secret, duplicate name) |
| `404` | Unknown hook ID or record for this job |
| `405` | Not `POST` |

## Whole-job configuration

`GET/POST job/<name>/config.xml`, `createItem`, and copy keep their existing permissions. Hooks inside the XML are subject to the rules in [data-model.md § Reconciliation](../data-model.md#reconciliation-of-submitted-job-configuration); a refused submission answers `400`/`403` and changes nothing. In `GET config.xml` the secret appears only as an encrypted `Secret`, and is redacted for users without Item/Configure (existing Extended Read behaviour).

## Administration

| Path | Permission | |
|---|---|---|
| `manage/configure` (section **Webhooks**) | Overall/Administer | Workers, history size, callback timeout, permitted callback destinations |
| `manage/webhook-statistics/` and `…/api/json` | Overall/SystemRead (implied by Administer) | Deliveries per minute by outcome, time-to-answer distribution, backlog depth and capacity, delivery-to-build-start distribution, callback success rate |
