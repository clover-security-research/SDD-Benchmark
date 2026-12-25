# Contract: OCS API

Base path: `/ocs/v2.php/apps/files_sharing/api/v1/access-requests`. Types go in `ResponseDefinitions.php` and `openapi.json` is regenerated.

**Levels**: `view`, `edit`, `edit_share`. **States**: `pending`, `approved`, `declined`, `withdrawn`, `expired`.

If access requests are off, every endpoint except the settings returns `404`.

## Signed-in requester

| Method and path | Purpose | Limits |
|---|---|---|
| `GET /own/{fileId}` | Own request for this ID, for the card | |
| `POST /` | Send or replace a request | 20 per hour per user |
| `DELETE /own/{id}` | Withdraw | |

`POST /` body: `fileId`, `level`, `message?`. Returns `201` with the request.

`GET /own/{fileId}` returns:

```json
{ "accessible": false, "request": { "id": 12, "state": "pending", "level": "view", "reference": "K7QM2XPA" }, "canRequestFrom": null }
```

- `accessible` says whether the *caller* can see the item. Missing and invisible items look the same.
- `canRequestFrom` is set after a decline, until 24 hours have passed.

| Status | Meaning |
|---|---|
| `400` | Bad level, message too long, or the level adds nothing to access the caller already has |
| `409` | Request is being answered right now, or already closed |
| `429` | Rate limit, or asked again within 24 hours of a decline |

## Decider

Every call first checks that the caller is a current decider of the item. Otherwise it returns `404`, the same as for an unknown ID.

| Method and path | Purpose |
|---|---|
| `GET /item/{fileId}` | Pending requests and whether rules can be edited |
| `GET /{id}/avatar` | Stored picture of an external requester |
| `POST /{id}/decision` | Answer a request |
| `GET /item/{folderId}/rules` | List rules |
| `POST /item/{folderId}/rules` | Add a rule: `kind` (`group`, `domain`), `value` |
| `DELETE /item/{folderId}/rules/{ruleId}` | Remove any rule of this folder |

A listed request:

```json
{
  "id": 12,
  "requester": { "type": "email", "id": "counsel@valmont-legal.com", "displayName": "A. Counsel", "verified": false, "hasAvatar": false },
  "level": "edit",
  "message": "…",
  "createdAt": 1798080000,
  "grantableLevels": ["view"],
  "grantHint": "You can only grant View.",
  "createsNewShare": true
}
```

`grantableLevels` never exceeds the request or the caller's own access. For upgrades it leaves out levels the requester already has.

`POST /{id}/decision`: `answer` (`approve`, `decline`), `level?` (defaults to the requested level), `note?` (decline only). Parameters may be in the query string, as notification actions need.

| Status | Meaning |
|---|---|
| `200` | Done; returns state and share ID |
| `403` | Level above what the caller may grant; nothing changed |
| `409` | Already closed; returns `state` and `answeredBy` |
| `422` | Share could not be created; request still pending, `message` says why |

`POST …/rules` returns `403` if the caller is not a member of the group and `400` for an invalid domain or an item that is not a folder.

## Public

`#[PublicPage]`. Tokens are accepted **only in the request body**, never in the URL.

| Method and path | Body | Limits |
|---|---|---|
| `POST /public` | `fileId`, `type` (`email`, `federated`), `name`, `identifier`, `level`, `message?` | 20 per hour per address |
| `POST /public/status` | `token` | Brute-force protection |
| `POST /public/withdraw` | `token` | Brute-force protection |
| `POST /public/decision/preview` | `token` | Brute-force protection |
| `POST /public/decision` | `token`, `answer`, `level?`, `note?` | Brute-force protection |

**`POST /public`** always returns `201` for valid input, whatever the state of the item, the requester or the rules:

```json
{ "statusUrl": null }
```

- `statusUrl` is set for every federated request and is null for every email request.
- `400` depends only on the submitted text and settings. `400` with `reason: "use_login"` is returned for a Cloud ID on this server and for signed-in callers.

**`POST /public/status`** returns state, level, reference, and the requester's own name, picture (data URI) and message. It never returns anything about the item, share or deciders.

**`POST /public/decision/preview`** changes nothing. It returns the item name, the requester (as in the decider list, picture as data URI), `grantableLevels`, `grantHint`, `createsNewShare` and the name of the bound decider. For a closed request it returns only `state` and `answeredBy`.

**`POST /public/decision`** behaves like the signed-in decision. The decider always comes from the token; a user name in the body or a different signed-in user is ignored.

Unknown tokens, tokens of the wrong kind and tokens of people who are no longer deciders all return the same `404`.

## Administrator

| Method and path | Purpose |
|---|---|
| `GET /settings` | Values, plus which are unavailable because sharing settings disable them |
| `PUT /settings` | Save; `400` names the invalid entry in the server list |

Requires `#[AuthorizedAdminSetting]` and password confirmation for `PUT`.

`occ sharing:access-request:show <reference>` prints one request, including whether it was suppressed or undeliverable. It never prints tokens.
