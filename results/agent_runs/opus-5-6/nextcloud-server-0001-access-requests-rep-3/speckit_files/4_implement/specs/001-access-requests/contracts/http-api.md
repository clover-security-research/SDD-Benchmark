# Contract: HTTP API and pages

OCS base: `/ocs/v2.php/apps/files_sharing/api/v1`. All endpoints are described with `#[OpenAPI]` types in `ResponseDefinitions.php`, and `apps/files_sharing/openapi.json` and the root `openapi.json` are regenerated.

**Common rules**

- If the master switch or the relevant part is off, every endpoint returns `404` without further detail.
- Errors carry a stable `error` code and a translated `message`.
- State-changing endpoints keep the CSRF check. Public pages supply the request token.
- `id` routes require digits, so they do not capture the fixed paths.

## Pages

| Route | Access | Behaviour |
|---|---|---|
| `GET /f/{fileid}` | Signed in | Unchanged route. Without access: request form |
| `GET /apps/files_sharing/request-access/{fileId}` | Public | Public form. Signed-in users are redirected to `/f/{fileId}` |
| `GET /apps/files_sharing/access-requests/status` | Public | Status page; token in the fragment |
| `GET /apps/files_sharing/access-requests/decide` | Public | Decision page; token and preselected action in the fragment |

The pages return the same HTML for every item and token. No page load changes state.

## Signed-in requester

### `POST /access-requests`

Body: `fileId`, `level`, `message?`. Limited to 20 per hour per user. Takes at least 1 s (R4).

`200`:

```json
{ "id": "7352…", "reference": "K7M2-Q9XD", "state": "pending", "level": "edit", "message": "…",
  "createdAt": 1798099200, "expiresAt": 1800691200, "grantedLevel": null, "declineNote": null, "retryAt": null }
```

`retryAt` is set while the wait after a decline is running. `state` is `approved` if a rule matched. A pending request by the same user is replaced.

| Status | `error` | When |
|---|---|---|
| 400 | `invalid_item`, `invalid_level`, `message_too_long` | Validation. `invalid_item` only for IDs that no item can have |
| 409 | `being_answered` | The earlier request is being answered right now |
| 409 | `already_has_level`, `unsupported_storage`, `is_owner` | Only if the caller can already see the item |
| 429 | `wait_after_decline` with `retryAt` | Within 24 hours of a decline |

There is no response for "item not found".

### `GET /access-requests/mine?fileId=`

The caller's latest request for the item, or `null`. Same shape as above.

### `DELETE /access-requests/{id}`

Withdraws the caller's own pending request. `404` if it is not theirs, `409 being_answered` or `409 not_pending` otherwise.

## Deciders (signed in)

Every endpoint checks `DeciderService::getAuthority()` before reading or changing anything. Without authority the answer is `404`.

### `GET /access-requests?fileId=`

Pending requests on exactly this item:

```json
[{ "id": "7352…", "reference": "K7M2-Q9XD",
   "requester": { "type": "email", "id": "jo@valmont-legal.com", "name": "Jo Valmont",
                  "nameVerified": false, "idVerified": false, "hasPicture": false },
   "level": "edit", "message": "…", "createdAt": 1798099200, "expiresAt": 1800691200,
   "grantableLevels": ["view", "edit"], "currentLevel": null }]
```

### `GET /access-requests/{id}/picture`

Stored picture as `image/png`, or a generated one. Never contacts another server.

### `POST /access-requests/{id}/decision`

Body: `decision` (`approve` or `decline`), `level` (required for `approve`), `note?` (for `decline`), `channel?` (`notification` or `files`, default `files`).

`200`: `{ "state": "approved", "grantedLevel": "view" }`

| Status | `error` | When |
|---|---|---|
| 400 | `invalid_decision`, `note_too_long` | Validation |
| 403 | `level_not_permitted` | Level above the request or the decider's own permissions |
| 409 | `already_answered` with `answeredBy`, `not_pending`, `being_answered` | See R9 |
| 422 | `sharing_blocked` with `message` | Sharing rules or delivery prevented the share. The request stays pending |

### Rules

| Endpoint | Body or query | Result |
|---|---|---|
| `GET /access-requests/rules?fileId=` | – | Rules on this folder: `id`, `type`, `value`, `displayName`, `createdBy`, `createdByDisplayName`, `createdAt`, `active` |
| `POST /access-requests/rules` | `fileId`, `type`, `value` | The rule. `400 invalid_type`, `400 invalid_domain`, `403 not_group_member`, `409 rule_exists` |
| `DELETE /access-requests/rules/{id}` | – | `200`. Any decider of the folder may do this |

`active` is false if the creator no longer qualifies.

## Public requester

### `POST /access-requests/public`

Body: `fileId`, `type` (`email` or `federated`), `name`, `identifier`, `level`, `message?`. Limited to 20 per hour per network address.

| Case | Response |
|---|---|
| `email` | `200 { "sent": true }`, always the same |
| `federated` | `200 { "sent": true, "statusUrl": "https://…/access-requests/status#…" }`, shown once |
| `federated`, request pending or wait running | `409 request_exists` |
| Federated Cloud ID on this server | `400 local_account` |
| Invalid input | `400 invalid_item`, `invalid_name`, `invalid_email`, `invalid_cloud_id`, `invalid_level`, `message_too_long` |

Takes at least 1 s, like the signed-in submission. The item is not looked up while handling this call. A matching rule is never mentioned.

### Status token endpoints

All take `token` in the body. Unknown tokens return `404` and are throttled (`accessRequestToken`).

| Endpoint | Effect |
|---|---|
| `POST /access-requests/status` | Reads the request. Changes nothing |
| `POST /access-requests/status/confirm` | Confirms the address. For an unconfirmed request, also replaces the earlier one. `409 wait_after_decline` with `retryAt` |
| `POST /access-requests/status/open` | Email only, and only if a matching rule was recorded (otherwise `409 not_available`, without looking the item up). Confirms the address and checks rules again. On a match creates the share and returns `{ "url": "https://…/s/…" }`; otherwise `{ "url": null }` and deciders are notified |
| `POST /access-requests/status/withdraw` | Withdraws |

`POST /access-requests/status` returns:

```json
{ "type": "email", "reference": "K7M2-Q9XD", "state": "pending", "level": "view", "grantedLevel": null,
  "declineNote": null, "expiresAt": 1800691200, "retryAt": null, "actions": ["open", "withdraw"],
  "asSeenByDeciders": { "name": "Jo Valmont", "picture": "data:image/png;base64,…", "message": "…" } }
```

It never contains item details, decider names, the share link, or a reason for a delay. `actions` contains `open` only if the background job recorded a matching rule; this call does not look the item up.

## Decision links

Both endpoints are public, take `token` in the body and are throttled like the status endpoints. The decider is the one stored with the link. The caller cannot name one.

### `POST /access-requests/decision-link`

Read only.

```json
{ "state": "pending", "answeredBy": null, "decider": "Lukas Berg",
  "item": { "name": "Budget.ods", "type": "file" },
  "requester": { "type": "user", "id": "mia", "name": "Mia Hart", "nameVerified": true, "idVerified": true, "picture": "data:…" },
  "level": "edit", "message": "…", "grantableLevels": ["view", "edit"], "currentLevel": null, "reference": "K7M2-Q9XD" }
```

If the request is no longer pending, only `state`, `answeredBy` and `reference` are returned. If the decider no longer qualifies: `403 not_a_decider`, without details. A browser signed in as the requester also gets `403 not_a_decider`.

### `POST /access-requests/decision-link/decide`

Body: `token`, `decision`, `level?`, `note?`. Same results as the signed-in decision endpoint. Recorded with channel `email_link`.

## Administration

### `PUT /access-requests/settings`

Admin or delegated admin (`#[AuthorizedAdminSetting]`). Body: any of `enabled`, `allowEmail`, `allowFederated`, `allowRules`, `expiryDays` (1–90), `privateServers` (list). `400 invalid_expiry_days`; `400 invalid_private_server` names the rejected entry in `entry`. Loopback, link-local and metadata addresses and ranges covering them are rejected, including `fd00::/8`, which covers a metadata address.

The endpoint has the OpenAPI scope `administration`, so `openapi-administration.json` and `openapi-full.json` are generated as well.

## Capabilities

`files_sharing.access_requests`: `{ "enabled": bool, "rules": bool }`, for signed-in clients only.
