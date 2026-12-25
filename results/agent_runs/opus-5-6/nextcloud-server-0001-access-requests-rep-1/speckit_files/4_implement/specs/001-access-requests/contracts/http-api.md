# Contract: HTTP API

**Data**: [data-model.md](../data-model.md) | **Decisions**: [research.md](../research.md)

OCS routes start with `/ocs/v2.php/apps/files_sharing/api/v1` and are added to `apps/files_sharing/openapi.json`. Page routes start with `/apps/files_sharing`. Levels are `view`, `edit`, `edit-share`.

## Rules for every route

- The server checks the feature switch, requester type and permissions before doing anything. Hidden controls are not a protection.
- Secrets travel only in URL fragments and POST bodies. They are never in paths, queries, responses to others, or logs.
- Unknown, trashed, unsupported and hidden items give the same status and body.
- Responses that depend on such an item take at least 250 ms, and submissions at least 750 ms. Routes for deciders and owners wait only before a `404`.
- User text is returned as plain text and never rendered as HTML.

## Pages

| Route | Access | Purpose |
|---|---|---|
| `GET /request-access/{fileId}` | Public | Request card or public form. Redirects to `/f/{fileId}` if the signed-in user has access |
| `GET /access-requests/status` | Public | Status page; secret in the fragment |
| `GET /access-requests/decision` | Public | Confirmation page; secret in the fragment, for example `#<secret>&action=approve` |

The pages are static shells. Rate limit: 60 per 5 minutes per network address or user. The `action` only preselects a choice.

## Request card (public)

### `GET /request-access/{fileId}/item`

`200`, at least 250 ms, always this shape:

```json
{ "item": null }
```

or, if the owner's choice allows this viewer:

```json
{
  "item": {
    "name": "Syllabus.pdf", "type": "file", "mimetype": "application/pdf",
    "owner": { "displayName": "Lukas", "avatarUrl": "..." },
    "size": 48213, "mtime": 1798000000,
    "path": "Course/Week 1", "hasThumbnail": true
  }
}
```

`path` starts at the folder where the owner made the choice.

### `GET /request-access/{fileId}/thumbnail`

`200` with an image, or `404` with an empty body in every other case. The visibility check runs on every call. `Cache-Control: private, no-store`.

### `POST /request-access/{fileId}`

External requesters. CSRF token required. Limit: 20 per hour per network address.

```json
{ "type": "email", "name": "Dana Reyes", "email": "dana@example.com", "level": "view", "message": "..." }
{ "type": "federated", "name": "Sam", "cloudId": "sam@cloud.example.org", "level": "edit", "message": "..." }
```

| Status | When |
|---|---|
| `202` | Accepted, at least 750 ms. Same body for missing items, duplicates, limits, waits after a decline, and rule matches |
| `400` | Invalid input, judged from the input alone |
| `403` | Requester type switched off, or the visitor is signed in |
| `429` | Rate limit |

```json
{ "message": "If this item exists and can be requested, the people who can share it will be asked." }
```

Federated responses add `statusUrl`, except for a duplicate of a pending request (accepted in the spec).

## Requester (OCS, signed in)

| Route | Purpose |
|---|---|
| `POST /access-requests` | Submit. Limit: 30 per hour per user |
| `GET /access-requests/mine?fileId=` | Own latest request for an item, or `null` |
| `DELETE /access-requests/{id}` | Withdraw own pending request |

`POST` body: `{ "fileId": 123, "level": "edit", "message": "..." }`. The requester is always the session user; identity fields are ignored.

| Status | When |
|---|---|
| `200` | Body is the requester's view. State `approved` if a rule matched |
| `400` | Invalid input, or the level is not above current access |
| `403` | Feature switched off |
| `409` | Within 24 hours of a decline; includes `retryAfter` |

Requester's view:

```json
{ "id": 7, "reference": "AR-7KQ2-M9XD", "state": "pending", "level": "edit", "message": "...",
  "note": null, "createdAt": 1798000000, "expiresAt": 1800592000 }
```

It never contains deciders, or whether the item exists.

## Deciders (OCS, signed in)

Every route checks that the caller is a decider **now**. Otherwise the answer is `404`, as for an unknown ID.

| Route | Purpose |
|---|---|
| `GET /access-requests?fileId=` | Pending requests for one item |
| `POST /access-requests/{id}/decision` | Answer |

Decider's view, in addition to reference, level, message and dates:

```json
{
  "requester": { "type": "email", "id": "dana@example.com", "displayName": "Dana Reyes",
                 "verifiedName": false, "avatar": null },
  "kind": "new",
  "grantableLevels": ["view"]
}
```

`avatar` is a `data:` PNG for federated requesters. Local pictures use the normal avatar route.

Decision body: `{ "action": "approve", "level": "view" }` or `{ "action": "decline", "note": "..." }`. Parameters may also be in the query string, because notification actions cannot send a body.

| Status | When |
|---|---|
| `200` | Decision applied; returns the final state and decided level |
| `400` | Unknown action, or level above the request |
| `403` | Level above the decider's own access |
| `404` | Not a decider, or unknown |
| `409` | Already closed or being answered; returns the state and who answered |
| `410` | Item no longer available |
| `422` | A sharing rule or the share provider refused; returns the reason. The request stays pending |

## Decision by email link (public, no session)

| Route | Body | Purpose |
|---|---|---|
| `POST /access-requests/decision/view` | `{ "secret": "..." }` | Requester, item name, level, state, `grantableLevels`, decider's own name |
| `POST /access-requests/decision` | `{ "secret": "...", "action": "...", "level": "...", "note": "..." }` | Decide |

- The decider comes only from the secret. Any session or identity parameter is ignored.
- Same results as the signed-in decision. An unknown secret, or a decider who no longer qualifies, gets `404` without details; unknown secrets are also slowed down.
- `view` never changes anything.

## Status link (public, no session)

| Route | Body | Purpose |
|---|---|---|
| `POST /access-requests/status/view` | `{ "secret": "..." }` | Requester's view plus own name and picture. The item link appears only once approved, and only for local requesters |
| `POST /access-requests/status/withdraw` | `{ "secret": "..." }` | Withdraw |

Never returns deciders or an email share's access link. A status secret is not valid on decision routes, and the reverse.

## Rules (OCS, deciders of the folder)

| Route | Body |
|---|---|
| `GET /access-request-rules?folderId=` | – |
| `POST /access-request-rules` | `{ "folderId": 5, "kind": "group", "value": "course-a" }` |
| `DELETE /access-request-rules/{id}` | – |

`400` for files, unknown groups, groups the caller is not in, and invalid domains. `403` if rules are switched off.

## Detail visibility (OCS, owner only)

| Route | Body |
|---|---|
| `GET /access-request-visibility/{fileId}` | – |
| `PUT /access-request-visibility/{fileId}` | `{ "audience": "nobody" }`, `"signed-in"` or `"anyone"` |

The response includes the effective audience, the folder it comes from, and the allowed options. `anyone` gives `403` if the owner may not create public links.

## Admin settings

`PUT /settings/access-requests`, `#[AuthorizedAdminSetting]`. Saves and validates all six settings in the [data model](../data-model.md#configuration-configlexicon-app-files_sharing). `400` names the invalid field.

## Capability

`files_sharing.access_requests`: `{ "enabled": true, "email": true, "federated": true, "rules": true }`, using effective values.
