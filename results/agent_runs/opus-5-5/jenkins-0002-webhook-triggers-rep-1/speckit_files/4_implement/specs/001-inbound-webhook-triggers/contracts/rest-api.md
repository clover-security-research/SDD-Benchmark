# Contract: Web UI Routes and REST API

**Classes**: `WebhooksAction`, `HookPage` (per hook), `DeliveriesAction`, `DeliveryPage`, `WebhookAdminLink`
**Requirements**: FR-001, FR-004 – FR-010, FR-034 – FR-038, FR-042, FR-045, FR-047, FR-049

All routes are hidden (`404`) when the feature switch is off. Permission failures behave exactly like the job
itself (`404` without Item/Read via the normal Stapler item lookup; `403` for missing Configure/Build).
State-changing routes are `@RequirePOST` / `@POST` and require a crumb or API-token authentication (FR-038).

## Job-scoped routes

| Method & path (relative to `/job/<name>/`) | Permission | Purpose |
|---|---|---|
| `GET webhooks/` | Item/Read | Hook list (name, preset, URL, events, enabled, owner, warning). |
| `GET webhooks/api/json?depth=…` | Item/Read | Same, exported (no `secret`, no `seal`). |
| `GET webhooks/new` | Item/Configure | Create form (preset chooser pre-fills defaults). |
| `POST webhooks/create` | Item/Configure + Item/Build (hook job and every also-start job) | Create; responds with one-time secret page (UI) or JSON `{id, url, secret}` when `Accept: application/json`. `409` at 20 hooks. |
| `POST webhooks/convert` | Item/Configure + Item/Build | Convert "Trigger builds remotely" to a Generic hook (one-time secret page + reminder). |
| `GET webhooks/hook/<hookId>/` | Item/Read | Hook page: owner at top, config summary, history, warnings. |
| `GET webhooks/hook/<hookId>/api/json` | Item/Read | Hook detail incl. `history`. |
| `GET webhooks/hook/<hookId>/configure` | Item/Configure | Edit form. |
| `POST webhooks/hook/<hookId>/configSubmit` | Item/Configure (+ Item/Build rules of FR-007 if ownership-relevant fields change) | Save; `400` with message naming the blocking job. |
| `POST webhooks/hook/<hookId>/enable` / `disable` | Item/Configure | No owner change. |
| `POST webhooks/hook/<hookId>/regenerateSecret` | Item/Configure + FR-007 Item/Build | New secret shown once; owner := actor. |
| `POST webhooks/hook/<hookId>/takeOwnership` | Item/Configure + FR-007 Item/Build | owner := actor. |
| `POST webhooks/hook/<hookId>/doDelete` | Item/Configure | Delete hook (history files removed). |
| `GET webhooks/hook/<hookId>/checkPath?value=` | Item/Configure | `FormValidation` for mapping paths. |
| `GET deliveries/` | Item/Read | Deliveries tab: all hooks, newest first, filter by hook/outcome, paged (50/page). |
| `GET deliveries/api/json?depth=0` | Item/Read | Summary rows. |
| `GET deliveries/api/json?depth=1` | Item/Read | Full detail as in expanded UI (FR-035 redactions). |
| `GET deliveries/<hookId>/<seq>/` | Item/Read | Expanded delivery (headers, query, body as inert text, mapped params, per-job params, callback). |
| `GET deliveries/<hookId>/<seq>/body` | Item/Read | Raw body download, `Content-Type: text/plain`, `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`. |
| `POST deliveries/<hookId>/<seq>/redeliver` | Item/Build on hook's job; not for `rejected` | Creates `<id>-r<n>`; `303` to new delivery (UI) or `201` JSON `{delivery}`. |

Notes:
- Delivery content is only rendered through Jelly's default escaping or served as `text/plain` attachments
  (FR-036). No user-supplied content in attributes without escaping.
- Redeliver/Configure controls are hidden for users lacking the permission and refused server-side regardless.

## Exported shapes

### Hook (`webhooks/api/json?depth=1`)

```json
{
  "_class": "jenkins.webhooks.Hook",
  "id": "Q2x2bH…", "name": "github", "url": "https://ci.example/webhook/Q2x2bH…/",
  "preset": "GITHUB", "enabled": true, "owner": "alice",
  "events": ["push", "pull_request"], "refPattern": "refs/heads/main",
  "mappings": [{"parameter": "BRANCH", "path": "$.ref"}],
  "alsoStart": ["svc-billing"], "callbackUrl": null, "allowedCallbackPrefixes": [],
  "created": {"time": 1765584000000, "user": "alice"},
  "lastEdited": {"time": 1765584000000, "user": "alice"},
  "ownerWarning": null,
  "history": [{"time": 1765584000000, "user": "alice", "kind": "CREATED", "fields": []}]
}
```

### Delivery (`deliveries/api/json?depth=1`)

```json
{
  "deliveries": [{
    "seq": 17, "id": "72d3162e-…", "hookId": "Q2x2bH…", "hookName": "github",
    "receivedAt": 1765584001000, "sourceAddress": "140.82.115.1", "event": "push", "ref": "refs/heads/main",
    "outcome": "triggered", "reason": "started 2 jobs",
    "headers": [{"name": "X-Hub-Signature-256", "value": "[signature valid]"}],
    "queryString": "", "queryIgnored": false, "body": "{…}", "bodySize": 7312,
    "mappedParameters": [{"name": "BRANCH", "value": "refs/heads/main", "status": "OK"}],
    "jobs": [{"job": "payments-api", "status": "STARTED", "number": 42, "url": "…/job/payments-api/42/",
              "parameters": [{"name": "BRANCH", "value": "refs/heads/main"}]}],
    "callback": {"url": "https://…", "state": "SENT", "statusCode": 200, "latencyMs": 84, "attempts": 1,
                 "responseExcerpt": "ok"},
    "callbackNote": null, "original": null, "redeliveredBy": null
  }]
}
```

`body` is included only at depth ≥ 1 and only for bodies ≤ 256 KB; larger bodies are available via the `body`
route. Rejected deliveries have no `body`, `mappedParameters` or `jobs`.

## Administration

| Route | Permission | Purpose |
|---|---|---|
| `/manage/configure` section "Webhooks" | Overall/Administer | FR-045 settings (`WebhookGlobalConfiguration`). |
| `GET /manage/webhooks/api/json` | Overall/Administer | FR-049 metrics: `deliveriesPerMinute{outcome}`, `ackLatencyMs{p50,p99}`, `queueDepth`, `deliveryToStartMs{p50,p99}`, `callbackSuccessRate`. |
