# Contract: HTTP API

`<item>` is an item URL such as `job/payments`; omit it for the top level (Overall/Administer). All POST operations need a crumb or an API token and refuse anonymous users. They use `@RequirePOST`, and no `CrumbExclusion` is added. Passphrases are accepted only in a POST body; a request with `passphrase` in the query string is refused with 400.

## Export

| Request | Result |
|---|---|
| `GET <item>/promotion/exportSummary` | JSON: visible item count, secrets included and omitted per item, and a general note that unreadable items may be left out |
| `POST <item>/promotion/export` with `passphrase` | The `.jbundle` file. Header `X-Jenkins-Omitted-Secrets: <count>` |

Without a passphrase, export succeeds only if no secrets would be included; otherwise 400.

## Import

| Request | Parameters | Result |
|---|---|---|
| `POST <folder>/promotion/import` | multipart `bundle`, `passphrase`, `apply` (default false) | Staged import with preview, or the apply result |
| `POST <folder>/promotion/pull` | `source`, repeated `item`, `apply` | Same |
| `GET <folder>/promotion/sourceItems` | `source`, `path` | Items available over the link |
| `GET <folder>/promotion/pending/<id>/api/json` | | Preview |
| `GET <folder>/promotion/pending/<id>/diff` | `path`, `version` | Masked diff of one item |
| `POST <folder>/promotion/pending/<id>/apply` | `version` | Apply result, or a new request if protected |
| `POST <folder>/promotion/pending/<id>/discard` | | 204 |

`sourceItems` makes the controller contact a source, so it needs Item/Create or Item/Configure on the folder, or Item/ExtendedRead if the folder is protected.

Preview and result:

```json
{
  "id": "…", "version": "…", "applicable": true, "requiresApproval": false,
  "origin": { "kind": "link", "name": "dev-ci", "verified": true },
  "items": [{
    "path": "payments/settlement-batch", "action": "update", "result": "applied",
    "secretsChanged": 1, "secretsOmitted": 0, "fieldsLeftEmpty": [],
    "accessChanged": false, "credentialsChanged": false, "warnings": []
  }],
  "status": "applied"
}
```

`status` is `preview`, `applied`, `approval-required` (with `request` ID and URL; nothing was applied) or `failed` (with `failedItem` and `message`; nothing remains).

## Requests

| Request | Who |
|---|---|
| `GET <folder>/promotion/requests/api/json` | Item/ExtendedRead on the folder |
| `GET <folder>/promotion/requests/<id>/api/json` and `/diff` | Same; details hidden per item |
| `POST …/<id>/approve` with `version` | Approver; approves and applies |
| `POST …/<id>/refresh`, `POST …/<id>/cancel` | Requester |

## Settings

| Request | Who |
|---|---|
| `POST <folder>/promotion/protect` with `value` | Item/Configure on the folder |
| `POST <folder>/promotion/testSource` with `url` | Same; returns fingerprint or classified failure |
| `POST <folder>/promotion/addSource`, `editSource`, `removeSource` | Same; adding or changing an address requires the confirmed `fingerprint` |
| `POST <folder>/promotion/share`, `unshare` | Item/Configure on the folder; sharing also requires it on all contents |
| `POST manage/linked-controllers/accept`, `remove` | Overall/Administer |

## History

`GET <item>/promotion-history/api/json`: Item/Read. Changes and manifest details appear only with Item/ExtendedRead.

## Status codes

| Code | Meaning |
|---|---|
| 200 / 201 | Done or staged / request created |
| 400 | Invalid input, bundle or passphrase |
| 403 | Missing permission, missing crumb, anonymous, or self-approval |
| 404 | Not found or not visible |
| 409 | Preview version or state changed (body has the new preview), or the import has blocking rows |
| 413 | Over a size limit |
| 422 | Apply failed and was rolled back |
| 502 | Source could not be reached or verified, with a failure class |
