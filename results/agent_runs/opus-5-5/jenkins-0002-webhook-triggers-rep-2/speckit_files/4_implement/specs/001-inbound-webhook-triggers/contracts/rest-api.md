# Contract: Jenkins UI routes and REST API

**Implements**: FR-001, FR-004 … FR-008, FR-010, FR-034, FR-035, FR-040 … FR-041, FR-043, FR-045, FR-047, FR-049.

All routes below are relative to a job URL `{JOB}` = `job/<a>/job/<b>/…/`. They exist only when `jenkins.webhooks.enabled` is not `false` (otherwise `404`). State-changing routes are `POST` and require the standard crumb (or API token auth, per Jenkins rules). They return `403` without the listed permission.

## Read routes

| Route | Permission | Response |
|---|---|---|
| `GET {JOB}webhooks/` | Item/Read | Webhooks tab: Hooks sub-tab (list, owner, URL, enabled) |
| `GET {JOB}webhooks/deliveries` | Item/Read | Deliveries sub-tab, grouped per hook |
| `GET {JOB}webhooks/{hookId}/` | Item/Read | Hook page: owner at top, URL, events, ref pattern, mappings, allowed URL params, additional jobs (hidden ones masked), callback settings, change history; Generic → signed `curl` example |
| `GET {JOB}webhooks/{hookId}/deliveries/` | Item/Read | Delivery table for one hook (newest first, paged 50) |
| `GET {JOB}webhooks/{hookId}/deliveries/{deliveryId}/` | Item/Read | Expanded delivery (FR-035) |
| `GET {JOB}webhooks/api/json[?depth=n]` | Item/Read | See below |
| `GET {JOB}webhooks/{hookId}/api/json` | Item/Read | Single hook (same shape as list entry) |
| `GET {JOB}webhooks/{hookId}/deliveries/api/json[?depth=1]` | Item/Read | See below |
| `GET manage/webhooks/api/json` | Overall/SystemRead | Metrics (FR-049) |

### `webhooks/api/json`

```json
{
  "_class": "jenkins.webhooks.WebhooksTab",
  "hooks": [
    {
      "id": "3f9c…e1", "name": "github", "preset": "GITHUB", "enabled": true,
      "url": "https://jenkins.example/webhook/3f9c…e1/",
      "owner": "alice",
      "events": ["push", "pull_request"], "refPattern": "refs/heads/main",
      "mappings": [{"parameter": "BRANCH", "path": "$.ref"}],
      "allowedUrlParameters": [],
      "additionalJobs": [{"name": "halden/services/svc-billing"}, {"hidden": true}],
      "callbackUrl": null, "allowedCallbackPrefixes": [],
      "createdBy": "alice", "createdAt": 1797000000000,
      "lastEditedBy": "bob", "lastEditedAt": 1797100000000
    }
  ]
}
```

- **Never** contains `secret`, in any form (FR-005, SC-007).

### `webhooks/{hookId}/deliveries/api/json?depth=1`

```json
{
  "deliveries": [
    {
      "deliveryId": "72d3…", "providerDeliveryId": null, "receivedAt": 1797000000000,
      "sourceAddress": "140.82.112.3", "event": "push", "ref": "refs/heads/main",
      "outcome": "triggered", "reason": null, "signatureVerified": true,
      "originalDeliveryId": null, "redeliveredBy": null, "runAs": "alice",
      "headers": [{"name": "X-Hub-Signature-256", "value": "[redacted]", "redacted": true}],
      "query": [{"name": "DRY_RUN", "value": "false", "disposition": "NOT_ALLOWED"}],
      "body": "{…as received…}",
      "parameters": [{"name": "BRANCH", "value": "refs/heads/main", "source": "BODY", "truncated": false, "missing": false}],
      "builds": [
        {"job": "payments-api", "number": 88, "status": "COMPLETED", "result": "SUCCESS", "url": "…"},
        {"hidden": true, "status": "COMPLETED"}
      ],
      "skipped": [{"job": "svc-ledger", "reason": "owner `alice` lacks Build on `svc-ledger`"}],
      "callback": {"destination": "https://…", "state": "SUCCEEDED", "statusCode": 200, "latencyMs": 84, "responseExcerpt": "ok"}
    }
  ]
}
```

- At `depth=0`, `headers`, `query`, `body` and `parameters` are omitted.
- `builds`/`skipped` entries for jobs the viewer cannot see are replaced by `{"hidden": true, …}` without name or URL (FR-028).
- Rejected requests are listed separately at `webhooks/{hookId}/rejected/api/json`: `{at, sourceAddress, presentedDeliveryId, reason}`.

## State-changing routes (POST + crumb)

| Route | Permission | Effect |
|---|---|---|
| `{JOB}webhooks/create` (form: `name`, `preset`, `events`, `refPattern`, `mappings`, `allowedUrlParameters`, `additionalJobs`, `callbackUrl`, `allowedCallbackPrefixes`, `enabled`, optional `customSecret` [GitLab only]) | Item/Configure | Creates the hook. The caller becomes the owner. FR-011 validation. Max 20. → redirect to `{hookId}/secret` (secret shown once). |
| `{JOB}webhooks/{hookId}/configSubmit` | Item/Configure | Edit. Ownership transfer per FR-010, FR-011 validation, history entry. |
| `{JOB}webhooks/{hookId}/regenerateSecret` | Item/Configure | New secret → redirect to `secret` (shown once). History `SECRET_REGENERATED`. |
| `{JOB}webhooks/{hookId}/takeOwnership` | Item/Configure | Owner = current user (FR-011 validated). History. |
| `{JOB}webhooks/{hookId}/enable`, `/disable` | Item/Configure | Guarded field, so ownership transfers if the caller is not the owner. |
| `{JOB}webhooks/{hookId}/doDelete` | Item/Configure | Removes the hook and its delivery directory. Its URL answers 404 afterwards. |
| `{JOB}webhooks/{hookId}/deliveries/{deliveryId}/redeliver` | Item/Build on the hook's job | New delivery `<id>-r<n>`, runs as the caller. → redirect to the new delivery. JSON clients get `201 {"delivery": "<id>-r<n>"}`. |
| `{JOB}webhooks/convertRemoteTrigger` | Item/Configure; job has `getAuthToken() != null` | Creates a Generic hook owned by the caller with a fresh secret. The old token is unchanged. → `secret` page with the example request. |
| `manage/configure` (`WebhookGlobalConfiguration` section) | Overall/Administer | Workers, history size, callback timeout (FR-045). |

- `GET {JOB}webhooks/{hookId}/secret` is available only once after one of the above actions, within the same session. Otherwise it redirects to the hook page. It responds with `Cache-Control: no-store`.
- Validation errors → `400` with a `FormException` message. Examples: "a job you cannot access", "`alice` cannot build `svc-ledger`", "A job can have at most 20 webhooks".

## Job configuration XML (FR-044, FR-012)

```xml
<properties>
  <jenkins.webhooks.WebhooksJobProperty>
    <hooks>
      <jenkins.webhooks.Webhook>
        <id>3f9c…e1</id>
        <name>github</name>
        <preset>GITHUB</preset>
        <secret>{AQAAABAAAAAw…}</secret>
        <events><string>push</string></events>
        <refPattern>refs/heads/main</refPattern>
        <mappings><jenkins.webhooks.ParameterMapping><parameter>BRANCH</parameter><path>$.ref</path></jenkins.webhooks.ParameterMapping></mappings>
        <allowedUrlParameters/>
        <additionalJobs/>
        <allowedCallbackPrefixes/>
        <enabled>true</enabled>
        <owner>alice</owner>
        <createdBy>alice</createdBy><createdAt>1797000000000</createdAt>
        <history>…</history>
      </jenkins.webhooks.Webhook>
    </hooks>
  </jenkins.webhooks.WebhooksJobProperty>
</properties>
```

- `secret` is masked as `********` for users with Extended Read but without Configure.
- On submission (`POST config.xml`, `createItem`, `update-job`, `create-job`, copy), the reconciliation in research R4 applies:
  - the submitted `owner` is honored only if it equals the trusted owner, or the submitter is that user or an admin;
  - a non-owner change to guarded fields → the submitter becomes the owner;
  - a hook ID colliding with another job → regenerated, disabled, and owned by the submitter;
  - FR-011 is validated. On failure the request returns `400`, and the previous configuration stays in effect, both in memory and on disk.
