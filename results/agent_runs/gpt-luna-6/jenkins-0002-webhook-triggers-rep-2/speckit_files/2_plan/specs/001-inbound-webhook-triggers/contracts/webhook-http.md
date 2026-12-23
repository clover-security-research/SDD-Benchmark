# HTTP Contract: Inbound Webhook Triggers

This document defines the provider-facing delivery contract and the authenticated job JSON routes proposed for the core implementation. `{JENKINS_URL}` includes the Jenkins context path. `{jobUrl}` is the canonical URL of a job (including folder segments); `{hookId}` and `{deliveryId}` are opaque identifiers.

## Provider delivery endpoint

```http
POST {JENKINS_URL}/webhook/{hookId}
Content-Type: application/json
```

The endpoint is intentionally unauthenticated at Jenkins' normal login layer. It is POST-only and authenticates using the provider proof below. It does not require a Jenkins crumb. An unknown hook ID returns 404 without exposing job identity. A known hook with invalid or missing authentication returns 403 and records a rejected delivery. The body limit is 5 MB, including GitHub form-encoded requests.

| Preset | Secret proof | Event header | Delivery ID header | Ref extracted from JSON |
|---|---|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex HMAC-SHA256(raw request body)>` | `X-GitHub-Event` | `X-GitHub-Delivery` | `$.ref` |
| GitLab | `X-Gitlab-Token` equals configured token | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` | `$.object_attributes.target_branch` |
| Bitbucket Cloud | `X-Hub-Signature: sha256=<hex HMAC-SHA256(raw request body)>` | `X-Event-Key` | `X-Request-UUID` | `$.push.changes[0].new.name` |
| Generic | `X-Jenkins-Signature: sha256=<hex HMAC-SHA256(raw request body)>` | JSON `event`; default `trigger` | `X-Jenkins-Delivery` | `$.ref` |

For GitHub's `application/x-www-form-urlencoded` format, the `payload` field contains the JSON document. The signature is checked against the raw encoded request bytes before payload parsing. A missing provider delivery ID is replaced by a generated ID. Event defaults for provider presets are documented by each adapter; Generic uses `trigger` when no body event is present.

Requests must use JSON or the GitHub form format. Unsupported media types return 415, malformed payloads return 400, and oversized bodies return 413. Invalid payloads never schedule builds. A valid request for a disabled hook is recorded as disabled and returns 202.

### Acknowledgment

Accepted delivery and valid disabled-hook requests return promptly without waiting for mapping, build scheduling, build completion, or callback delivery.

```http
HTTP/1.1 202 Accepted
Content-Type: application/json
```

```json
{
  "deliveryId": "provider-id-or-generated-id"
}
```

The caller may retry with the same provider delivery ID. While its original record remains retained, Jenkins records that retry as a duplicate and does not start another build. A redelivery initiated in Jenkins receives a new ID.

## Job JSON management API

All management requests require Jenkins authentication and the corresponding job permission. Authenticated POST routes follow normal Jenkins crumb behavior unless the client authenticates with a mechanism exempt from crumbs (for example, an API token). JSON uses UTF-8. Secret fields are write-only except for the one-time generated-secret result of creation/regeneration.

| Method and path | Permission | Purpose |
|---|---|---|
| `GET {jobUrl}/webhooks/api/hooks` | `Item.READ` | List hook configuration without secrets. |
| `POST {jobUrl}/webhooks/api/hooks` | `Item.CONFIGURE` | Create a hook. Returns its one-time generated secret and endpoint URL. |
| `DELETE {jobUrl}/webhooks/api/hooks/{hookId}` | `Item.CONFIGURE` | Delete a hook belonging to this job. |
| `GET {jobUrl}/webhooks/api/hooks/{hookId}/deliveries` | `Item.READ` | List retained delivery summaries, newest first. |
| `GET {jobUrl}/webhooks/api/hooks/{hookId}/deliveries/{recordId}` | `Item.READ` | Read delivery detail with authentication header values masked. |
| `POST {jobUrl}/webhooks/api/hooks/{hookId}/deliveries/{recordId}/redeliver` | `Item.READ` | Redeliver a retained record without provider secret validation; returns the new record/delivery ID. |

### Create request

```json
{
  "name": "main branch build",
  "provider": "GITHUB",
  "events": ["push"],
  "refPattern": "refs/heads/main",
  "parameterMappings": [
    {"parameterName": "BRANCH", "jsonPath": "$.ref"},
    {"parameterName": "REVISION", "jsonPath": "$.after"}
  ],
  "additionalTargets": ["folder/integration-tests"],
  "callbackUrl": "https://automation.example.invalid/jenkins-result",
  "enabled": true
}
```

`provider` is one of `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, or `GENERIC`. A GitLab hook may include an owner-selected `secret`; other providers receive a generated secret. Generic `events` are free text. Omitted optional fields use documented provider defaults or remain unset.

Creation returns `201 Created` with the normal hook representation plus `secret` exactly once when Jenkins generated it:

```json
{
  "id": "opaque-hook-id",
  "name": "main branch build",
  "provider": "GITHUB",
  "endpoint": "{JENKINS_URL}/webhook/opaque-hook-id",
  "secret": "generated-secret-returned-once"
}
```

List, detail, delete, and delivery responses never contain a secret. An owner-requested regeneration follows the same one-time reveal rule.

### Result and error behavior

Job APIs return normal Jenkins authorization failures for missing permissions and 404 for IDs not belonging to the addressed job. Validation failures return 400 with field-level messages. Duplicate retained provider IDs are not API errors; they are delivery outcomes. Redelivery returns 202 after its new record is durably accepted and references the source record.

Delivery details include timestamp, source address, event, delivery ID, outcome/reason, received headers/query/body, mapped parameters, build attempts, and callback status. Header values used for provider authentication are always masked.
