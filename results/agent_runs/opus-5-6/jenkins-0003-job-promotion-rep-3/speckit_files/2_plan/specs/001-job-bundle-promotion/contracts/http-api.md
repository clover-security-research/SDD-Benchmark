# Contract: HTTP Interface

`<item>` and `<folder>` are normal Jenkins item URLs. The controller root also accepts `/promotion/import`, for administrators.

**All POST requests** need the crumb or an API token. There is no exemption for any of these addresses.
**Without permission**, an address returns 404 if the user cannot see the item, otherwise 403.
**Any passphrase in a query string** is refused with 400.

## Export

| Method and path | Body | Result |
|---|---|---|
| `GET <item>/promotion/export` | – | Export form |
| `POST <item>/promotion/export` | `passphrase` (optional) | `200`, the bundle. `X-Jenkins-Bundle-Omitted-Secrets` gives a count and `X-Jenkins-Bundle-Incomplete` is `true` or `false` |

The UI shows omissions before download. Scripts can read the detail in the manifest.

## Import and preview

| Method and path | Body | Result |
|---|---|---|
| `POST <folder>/promotion/import` | Multipart: `bundle`, `passphrase`, `apply` | See below |
| `GET <folder>/promotion/previews/<id>/` | – | Preview page (owner only; 404 for others) |
| `GET …/previews/<id>/api/json` | – | Preview as JSON |
| `GET …/previews/<id>/diff?row=<n>` | – | One side-by-side diff |
| `POST …/previews/<id>/apply` | `digest` | Applies, or creates a request if protected |
| `POST …/previews/<id>/discard` | – | Deletes the preview |

Results of import and apply:

| Status | Meaning |
|---|---|
| `200` | Applied |
| `201` + `Location` | Preview or promotion request created. The JSON `kind` is `preview` or `request` |
| `202` + `Location` | Still applying after 30 seconds |
| `400` | Bundle refused, or wrong passphrase |
| `403` | A required permission is missing. Nothing applied |
| `409` | The digest is out of date, the target changed or a row is blocked. The body has the current preview |
| `413` | A limit was exceeded |
| `500` | Apply failed and was rolled back. The body names the item and reason |

Browsers are redirected to the matching page instead.

```json
{
  "kind": "preview",
  "id": "…",
  "digest": "…",
  "applicable": true,
  "rows": [
    {
      "index": 0,
      "path": "payments/settlement-batch",
      "action": "UPDATE",
      "reason": null,
      "secrets": [{ "locator": "…", "state": "CHANGED" }],
      "warnings": [{ "kind": "PLUGIN_VERSION", "message": "…" }]
    }
  ]
}
```

A secret's `state` is `NOT_COMPARED` for viewers without Item/Configure on the item. Secret values and response bodies from a source never appear in any answer or error.

## Linked sources

| Method and path | Requires | Notes |
|---|---|---|
| `POST <folder>/promotion/sources/add` | Item/Configure | `name`, `url`. Returns the fingerprint; the link is unconfirmed |
| `POST …/sources/<id>/confirm` | Item/Configure | `fingerprint`, which is fetched and compared again |
| `POST …/sources/<id>/test`, `/update`, `/remove` | Item/Configure | |
| `GET …/sources/<id>/items` | Item/Create | Exposed items, listed from the source |
| `POST …/sources/<id>/preview` | Item/Create | `item` (repeatable). Pulls and creates a preview |

A failed check returns `{ "status": 200, "finalUrl": "https://…/login", "diagnosis": "LOGIN_PAGE" }`. The final URL has no query string. Diagnoses: `LOGIN_PAGE`, `NOT_JENKINS`, `NO_IDENTITY`, `UNREACHABLE`, `ADDRESS_REFUSED`, `TOO_MANY_REDIRECTS`, `REDIRECTED_AGAIN`, `REFUSED_BY_SOURCE`, `CLOCK_DIFFERENCE`, `IDENTITY_CHANGED`.

## Promote to…

| Method and path | On | Notes |
|---|---|---|
| `GET <item>/promotion/promote-to` | Source | Choose a target and destination folder |
| `POST <item>/promotion/handoff` | Source | `target`, `destination`. Returns a bundle for that target |
| `GET <folder>/promotion/receive` | Target | Receiving page. Needs a signed-in user with Item/Create |
| `POST <folder>/promotion/receive` | Target | Multipart `bundle`. Always answers with a preview. Every other parameter, including `apply`, is ignored |

Message exchange between the two windows:

1. Target to opener: `{ "type": "jenkins-promotion-ready", "version": 1 }`. It carries no private data.
2. Source to target, addressed to the target's exact origin: `{ "type": "jenkins-promotion-bundle", "version": 1, "bundle": Blob }`. The source replies only to the window it opened and only if the message came from the configured origin.

The receiving page takes one bundle, only from its opener.

## Protection, requests and history

| Method and path | Requires |
|---|---|
| `POST <folder>/promotion/protect`, `/unprotect` | Item/Configure |
| `GET <folder>/promotion/requests/` and `api/json` | Requester, or Item/Configure on an affected protected folder |
| `GET …/requests/<id>/` and `api/json` | Same |
| `POST …/requests/<id>/approve` | `digest`. Approver rules in [data-model.md](../data-model.md#permissions) |
| `POST …/requests/<id>/refresh` | Requester |
| `GET <item>/promotion/history/` and `api/json` | Item/Read; details need Item/ExtendedRead |

A requester's approval attempt returns 403 whatever their permissions. An approval with an old digest returns 409.

## Administration

`/manage/promotion/` (Overall/Administer): this controller's fingerprint, limits, trusted controllers, recent pulls and statistics. Trusted controllers are changed with `POST trusted/add`, `trusted/<id>/update` and `trusted/<id>/revoke`. The acceptance form states that pulls include the secrets of every exposed item.
