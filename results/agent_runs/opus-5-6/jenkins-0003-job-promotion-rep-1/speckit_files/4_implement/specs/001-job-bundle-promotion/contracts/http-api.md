# Contract: HTTP API

`<item>` is an item URL such as `/job/payments`. `<folder>` is a folder URL, or the Jenkins root for administrators. If another plugin already uses `promotion` on a job, use the alias `job-promotion` (research R16).

## Rules for every address except the signed ones

- An anonymous caller is refused, even with item permissions. For pages this leads to sign-in. The one exception is `GET <item>/promotion/export` and the history page, which follow the item permission alone.
- Every state-changing address is POST and needs a crumb or an API token. There is no crumb exemption.
- Missing Item/Read gives 404, other missing permissions 403.
- Responses are JSON when requested by `Accept: application/json` or an API token, otherwise a page. Errors have the form `{"error": "<code>", "message": "…"}` and never contain secrets or remote content.

## Export

| Request | Permission | Result |
|---|---|---|
| `GET <item>/promotion/export` | Item/ExtendedRead | Bundle with every secret withheld |
| `POST <item>/promotion/export`, body `passphrase` | Item/ExtendedRead | Bundle including secrets of items with Item/Configure |

`Content-Type: application/zip`, `Content-Disposition` attachment, `Cache-Control: no-store`. Headers `X-Jenkins-Promotion-Withheld` and `X-Jenkins-Promotion-Omitted` give counts; the export page lists the items. A passphrase in the query string is refused with 400. One shorter than 14 characters gives 400.

## Import and pull

| Request | Parameters |
|---|---|
| `POST <folder>/promotion/import` | multipart: `bundle`, `passphrase`, `apply` |
| `POST <folder>/promotion/pull` | `source` (link name), `items` (repeatable full name), `apply` |
| `GET <folder>/promotion/receive` | `link`, `ticket`; handoff from a source, stages and shows a preview only |
| `GET /promotion/receive` | `folder`, `link`, `ticket`; where a source sends the browser. Asks for sign-in, then redirects to the folder's `receive`. Below the root because a visitor who is not signed in may not see the folder |
| `GET <folder>/promotion/browse` | `source`, `path`; children of one source folder |
| `GET <folder>/promotion/staged/<id>` | Preview page or JSON; owner only |
| `GET <folder>/promotion/staged/<id>/diff` | `path`; diff of one row |
| `POST <folder>/promotion/staged/<id>/apply` | `previewId` (required) |
| `POST <folder>/promotion/staged/<id>/discard` | |

Starting needs Item/Create on the folder (Overall/Administer at the root). An unknown or foreign staged ID gives 404.

| Status | `result` | Meaning |
|---|---|---|
| 200 | `preview` | Staged, nothing changed |
| 200 | `applied` | All items landed |
| 202 | `request-created` | A protected folder is affected; includes `requestId` and `url` |
| 409 | `stale` | Target changed; includes the new preview |
| 422 | `blocked` | Blocking rows; nothing applied |
| 500 | `failed` | Rolled back; names the item and cause |

Other errors: 400 `invalid-bundle` or `wrong-passphrase`, 413 `too-large`, 502 `source-refused`, `source-unreachable` or `source-unverified`.

```json
{
  "result": "preview",
  "stagedId": "…", "previewId": "…", "url": "…",
  "requiresApproval": false,
  "origin": { "kind": "upload", "verified": false, "source": "https://dev-ci.example.com/" },
  "items": [
    { "path": "payments/settlement-batch", "status": "update",
      "blocked": [], "accessControlChanged": false,
      "secrets": { "changed": 1, "withheld": 0 } }
  ],
  "warnings": [ { "kind": "credential-missing", "path": "…", "value": "nexus-deploy" } ]
}
```

`status` is `create`, `update`, `unchanged` or `blocked`. `secrets.changed` is `null` when the viewer may not know it.

## Folder settings (Item/Configure)

| Request | Parameters |
|---|---|
| `POST <folder>/promotion/sources/check` | `url`; returns fingerprint, or status, final address and likely cause |
| `POST <folder>/promotion/sources/save` | `name`, `url`, `fingerprint` (must equal the identity fetched again now) |
| `POST <folder>/promotion/sources/<linkId>/test`, `/delete` | `test` never changes the pinned key |
| `POST <folder>/promotion/protection` | `protected` |

## Requests

| Request | Permission |
|---|---|
| `GET <folder>/promotion/requests` | Lists only requests visible to the caller |
| `GET <folder>/promotion/requests/<id>` | Requester, or Item/Configure on an affected protected folder |
| `POST <folder>/promotion/requests/<id>/approve`, `previewId` required | See data model |
| `POST <folder>/promotion/requests/<id>/refresh` | Requester |

Approve returns 200 `applied`, 409 `review-again` with the refreshed preview, 403 `not-eligible`, 422 `blocked`, or 502 with the request still open.

## Source side

| Request | Access |
|---|---|
| `GET /promotion/tree`, `GET /promotion/pull` | Signed by a linked target: [controller-protocol.md](./controller-protocol.md) |
| `POST <item>/promotion/handoff`, `linkId` | User holds Item/ExtendedRead and the link scope includes the item; then redirects the browser |
| `/manage/promotion-links/` | Overall/Administer: accept, narrow, revoke, audit log, counters |

## History

`GET <item>/promotion/history`, with field visibility as in the [data model](../data-model.md#promotionhistoryentry).
