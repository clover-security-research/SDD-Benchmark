# Contract: Change Events Read API

For the annotation, the drawer, the alert rule page and API users. Every route needs `annotations:read` with scope `annotations:type:organization` in the current org. `404` while the toggle is off.

## `GET /api/change-events`

| Parameter | Notes |
| --- | --- |
| `from`, `to` | Unix milliseconds. Default: the last 6 hours |
| `service` | Repeatable, at most 100. Matches any value |
| `env` | Repeatable. Events without `env` are included |
| `kind` | Repeatable |
| `text` | Case-insensitive, at most 200 characters. Searches message, labels, commit titles, authors and PR titles |
| `dashboardUID` | Adds events without `service` from sources linked to this dashboard |
| `sourceUid` | |
| `limit` | Default 100, maximum 1000 |
| `cursor` | From `nextCursor` |

Newest first. The `service` filter also returns events without a `service` label from sources that cover the service ([rule](../data-model.md#services-covered-by-a-source)). Those have `"serviceMatch": "source"`.

A `dashboardUID` that the caller cannot read is ignored, so the parameter does not reveal whether a dashboard exists.

```json
{
  "events": [
    {
      "uid": "ce3k9x2m1a",
      "annotationId": 991,
      "kind": "deploy.finished",
      "time": 1766740442000,
      "receivedAt": 1766740443120,
      "message": "payments-api v2.14.3",
      "labels": { "service": "payments-api", "env": "prod" },
      "serviceMatch": "label",
      "test": false,
      "source": { "uid": "payments-ci", "name": "payments-ci" },
      "deploymentId": "4412",
      "repositoryUrl": "https://github.com/acme/payments",
      "links": [{ "title": "Deployment", "url": "https://..." }],
      "commits": [
        {
          "sha": "9f2c1ab",
          "url": "https://...",
          "title": "fix retry budget",
          "author": "luis.m",
          "additions": 38,
          "deletions": 12,
          "change": { "number": 4412, "title": "Fix retry budget", "url": "https://..." },
          "status": "ok"
        }
      ],
      "quiet": { "status": "ended", "reason": "" },
      "canViewDelivery": false
    }
  ],
  "nextCursor": ""
}
```

- All text is plain text. Clients must not render it as HTML.
- `commits[].status` is `ok`, `pending` or `failed`. A failure has `reason` (`provider_not_configured`, `access_denied`, `not_found`, `rate_limited`, `timeout`, `address_not_allowed`, `redirected`, `disabled`, `provider_error`) and `httpStatus`. The provider's reply is never included.
- `canViewDelivery` is true only in the owning org for users with `changesources:read`. It controls the UI; the delivery route checks permission again.

## `GET /api/change-events/:uid`

One event in the shape above. `404` if it is not in the current org.

## `GET /api/change-events/linked-dashboards/:dashboardUID`

`{ "linked": true }` if a live source in this org links to the dashboard or one of its parent folders. Requires permission to read the dashboard.

## Existing annotation API

`/api/annotations` is unchanged. A change event appears there as an organization annotation:

| Field | Value |
| --- | --- |
| `text` | Message, HTML-escaped |
| `tags` | `change`, `change_kind:<kind>`, `change_source:<uid>`, then one per label |
| `data` | `{ "changeEventUid": "<uid>" }` |
| `time` = `timeEnd` | Event time |

## Public dashboards

`GET /api/public/dashboards/:accessToken/annotations` never returns change events, for any annotation query on the dashboard.

## Contract tests

- A user without organization annotation access gets `403`; a user with only dashboard annotation access also gets `403`.
- A hand-written annotation tagged `change` is not returned.
- After a user edits the text or time, the new values are returned; after deletion, the event is gone.
- A public dashboard with tag queries for `change`, `service:payments-api` and a label tag returns no change events, also after a user removes the `change` tag from one.
- Events with `<b>`, `<a href="javascript:...">` and `&` round-trip exactly in `message`.
