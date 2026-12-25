# Contract: Job webhook pages and REST API

Base: `<JENKINS_URL>/job/<name>/webhooks/` (for jobs in folders, the usual `job/…/job/…` path).
Everything below answers `404` while the feature is switched off. All state changes are `POST`
and need a CSRF crumb (or API-token authentication), like other Jenkins form posts. Sender- and
destination-supplied text is always rendered as inert text (FR-040).

## Pages

| URL (relative to base) | Permission | Content |
|---|---|---|
| `./` | Item/Read | list of hooks: name, preset, state, owner, URL; **Add webhook** (Item/Configure); Convert banner target |
| `new` | Item/Configure | add form: name, preset, events, ref pattern, mappings, allowed URL parameters, also start, callback URL, (GitLab) own secret |
| `hook/<id>/` | Item/Read | owner at the top; configuration (no secret); state; warnings (callback destination not approved, stale also-start entries, secret pending); history entries; Generic: example request with `<SECRET>` placeholder |
| `hook/<id>/configure` | Item/Configure | edit form (owner and preset not editable) |
| `deliveries/` | Item/Read | **Deliveries** tab: newest first, 50 per page, optional `?hook=<id>`; columns time, source address, event, delivery ID, outcome, reason, builds/skipped jobs, callback outcome; **Redeliver** button only with Item/Build and only on redeliverable rows |
| `hook/<id>/delivery/<seq>/` | Item/Read | expanded delivery: headers, query, body as received (redacted values marked "redacted"), derived parameters (sensitive ones masked), notes, targets, callback outcome, redelivery references |

Also-start jobs, started builds and skipped jobs are listed only if the viewer has Item/Read on
that job; the rest is summarised as a count without names.

## State-changing requests (`POST`)

| URL | Permission | Effect / response |
|---|---|---|
| `create` | Item/Configure + Item/Build on each also-start job | creates the hook owned by the caller; response page (or JSON, see below) shows URL and secret once, `Cache-Control: no-store` |
| `hook/<id>/configSubmit` | same as create | edits events, ref pattern, mappings, allowed URL parameters, also start, callback URL, name; owner unchanged; `edited` entry |
| `hook/<id>/enable`, `hook/<id>/disable` | Item/Configure | toggles the switch |
| `hook/<id>/doDelete` | Item/Configure | deletes hook, history, deliveries |
| `hook/<id>/takeOwnership` | Item/Configure | caller becomes owner; `ownership taken` entry |
| `hook/<id>/regenerateSecret` | Item/Configure | new secret shown once in the response; earlier deliveries become non-redeliverable |
| `hook/<id>/delivery/<seq>/redeliver` | Item/Build on the hook's job | new delivery `<original>-r<n>`; refused (`409`) for `rejected` deliveries and deliveries older than the current secret; `503` if the backlog is full |
| `convert` | Item/Configure; job uses "Trigger builds remotely" | creates a Generic hook owned by the caller with a new secret shown once; remote trigger untouched |

Refusals: `403` missing permission, `404` unknown hook/delivery (also for a hook of another
job), `400` validation failure with a message. The message for also-start problems is the same
for a missing job and for a job the caller may not build. `GET` on these URLs → `405`.

When the request has `Accept: application/json`, `create`, `regenerateSecret` and `convert`
answer `{"id": "...", "url": "...", "secret": "..."}` and `redeliver` answers
`{"delivery": "<new id>"}`.

## REST reads (Item/Read)

`GET api/json` (also `api/xml`) — hooks of the job:

```json
{
  "hooks": [
    {
      "id": "3f0c…", "name": "github-main", "preset": "GITHUB",
      "url": "https://jenkins.example.com/webhook/3f0c…/",
      "state": "ACTIVE", "enabled": true, "owner": "alice",
      "events": ["push"], "refPattern": "refs/heads/main",
      "mappings": [{"parameter": "BRANCH", "path": "$.ref"}],
      "allowedUrlParameters": ["ENV"],
      "alsoStart": [{"job": "services/api", "stale": false}], "alsoStartHidden": 2,
      "callbackUrl": "https://portal.example.com/hooks/jenkins", "callbackDestinationApproved": true,
      "createdBy": "alice", "createdAt": 1798156800000, "lastEditedBy": "bob", "lastEditedAt": 1798243200000,
      "history": [{"type": "CREATED", "user": "alice", "time": 1798156800000, "changedFields": []}]
    }
  ]
}
```

There is no `secret` property in any representation.

`GET hook/<id>/deliveries/api/json?start=0&limit=50` — deliveries of a hook, newest first
(`limit` ≤ 100):

```json
{
  "deliveries": [
    {
      "id": "72d3162e-…", "seq": 118, "receivedAt": 1798243205000, "sourceAddress": "192.0.2.10",
      "event": "push", "outcome": "TRIGGERED", "reason": "started 2 builds, skipped 1 job",
      "redeliverable": true, "redeliveryOf": null, "redeliveredBy": null,
      "builds": [{"job": "monorepo-dispatch", "number": 57, "result": "SUCCESS", "url": "job/monorepo-dispatch/57/"}],
      "skipped": [{"job": "services/api", "reason": "hook owner may not build this job"}],
      "targetsHidden": 1,
      "callback": {"destination": "https://portal.example.com/hooks/jenkins", "status": "SENT", "httpStatus": 200, "latencyMs": 84, "attempts": 1}
    }
  ],
  "rejected": [{"time": 1798243100000, "sourceAddress": "198.51.100.7", "claimedEvent": "push", "reason": "signature mismatch"}]
}
```

`GET hook/<id>/delivery/<seq>/api/json` adds `headers` (`[{"name","value","redacted"}]`),
`query` (`[{"name","value","redacted","used","ignored"}]`), `body` (string), `parameters`
(`[{"name","value","source","masked","truncated"}]`), `notes`, and the callback's
`responseExcerpt`. Redacted and masked entries have `"value": null`.

## Administration

| URL | Permission | Content |
|---|---|---|
| `manage/configure` → section **Webhooks** | Overall/Administer | enabled, delivery workers, history size per hook, callback timeout, approved callback destinations |
| `manage/webhooks/` and `manage/webhooks/api/json` | Overall/Administer | deliveries per minute by outcome, time to answer (median, 99th percentile), backlog size, time from delivery to build start, callback success rate; orphaned hooks |
