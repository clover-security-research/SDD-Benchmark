# Management and Callback Contracts

## Job UI and API

The job's Webhooks page is available with Item/Read. Use Jenkins job URLs, including repeated `job/` segments for nested paths. The feature flag hides the page and rejects ingress and redelivery while disabled.

| Interface | Permission and response |
| --- | --- |
| `GET <job-url>/webhooks/api/json` | Item/Read. Returns hook metadata, including ID, name, owner, preset, enabled flag, routing settings and ingress URL. Redact sensitive configured URL details. |
| `GET <job-url>/webhooks/<hook-id>/deliveries/api/json?depth=1` | Item/Read. Returns newest-first retained attempts with IDs, occurrence key, time, source IP, event, outcome, reason, replay linkage, sanitized request and effective parameter details, readable build outcomes, and redacted callback status. |
| `POST <job-url>/webhooks/<hook-id>/deliveries/<occurrence-key>/redeliver` | Source Item/Read and Item/Build. Returns 202 and the new delivery ID on admission, 403 for permission denial, 404 for unknown or inaccessible records, 409 for a record without replayable inputs, or 503 on admission failure. The caller and current hook owner each need current visibility and Build permission on any scheduled target. |
| Hook creation, edits, toggles, deletion, rotation, transfer and legacy conversion | Item/Configure and normal Jenkins POST protection. Creation and transfer set the owner to the current user. Show newly created or rotated secrets once. Converting a legacy token creates a separate Generic hook using that token. |
| Manage Jenkins → System → Webhooks | Overall/Administer for updates. Apply the settings from the data model to subsequent work and enforce smaller history limits during pruning. |
| Job config.xml GET/POST and matching CLI automation | Existing Jenkins config permissions and XML conventions. Round-trip encrypted hook secrets in authorized exports on the same controller, and apply Extended Read redaction. History remains in controller storage. |

Replays use IDs of the form `<original>-r<n>`, starting at 1. Replaying a replay keeps the original lineage and records the immediate source. Rejected and duplicate attempts are ineligible. An authorized submission and subsequent dispatch each enforce their applicable current permissions. Apply Jenkins crumb handling to management POSTs.

## CLI

| Command | Result |
| --- | --- |
| `list-webhooks <job>` | Lists hook metadata for Item/Read users. |
| `create-webhook <job> --preset … --name …` | Requires Item/Configure. Prints hook ID, ingress URL and one-time secret. |
| `delete-webhook <job> <hook-id>` | Requires Item/Configure. Deletes the identified hook. |
| `redeliver-webhook <job> <delivery-id>` | Applies the replay permissions and prints the new linked ID. An ID matching multiple replayable records fails with guidance to use the hook-scoped UI or API. |

## Outbound result

Select the first present URL from the last query `callback_url`, the configured mapping, and the hook's callback setting. Generic supplies the mapping `$.callback_url` by default. A selected destination that fails policy records a callback failure. No builds means no result POST. The terminal summary is sent as JSON.

```json
{
  "hook": "hook-id",
  "delivery": "delivery-id",
  "builds": [
    {"job":"team/service-a","number":42,"result":"SUCCESS","url":"https://jenkins.example/job/team/job/service-a/42/"},
    {"job":"team/service-b","number":null,"result":"ABORTED","url":null}
  ],
  "result": "ABORTED"
}
```

Use the stable `Idempotency-Key` header on the initial POST and all retries. A canceled queue item has no run number or URL. Overall result is the least successful terminal entry. A 2xx completes the callback, a 5xx or a connection failure allows up to three retries after the first attempt, and other failures are terminal. Use backoff of 1, 2 and 4 seconds. Follow at most three approved HTTP redirects while preserving the POST body only for 307 and 308. Check policy on each hop, use Jenkins proxy settings, and apply the configured timeout across each attempt. A receiver can deduplicate attempts using the key. History records final status, latency and a bounded sanitized response excerpt.
