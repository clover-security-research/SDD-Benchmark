# Contract: Service-to-service channel (api ⇄ live)

Not reachable by end users (FR-059). Used only when co-edit is enabled.

## Request authentication

Every request carries:

| Header | Value |
|--------|-------|
| `X-Coedit-Timestamp` | Unix seconds |
| `X-Coedit-Nonce` | 128-bit random, hex |
| `X-Coedit-Signature` | hex HMAC-SHA256, key `LIVE_SERVER_SECRET_KEY`, over `METHOD \n PATH \n TIMESTAMP \n NONCE \n SHA256(body)` |

The receiver rejects with `401` (no detail) when: the key is unset or a shipped placeholder; the
timestamp is more than 60 s from its clock; the nonce was seen in the last 120 s; or the
signature does not match (constant-time comparison). No session cookie is accepted or needed on
these routes, and they are excluded from the public proxy routes (`apps/proxy/Caddyfile.*`).

The channel carries page state and audit records only. It has no operation that evaluates or
asserts a user's access; access is always decided from the user's own session
([api-rest.md](./api-rest.md) §1).

## live → api (`/api/internal/coedit/`)

| Method & path | Purpose | Body / response |
|---------------|---------|-----------------|
| `GET pages/{page_id}/state/` | load a page into a live session | `200 {workspace_id, project_ids, page_state, name, description_binary (base64), description_html}`; `404` if gone |
| `PUT pages/{page_id}/state/` | store accepted changes | body `{description_binary, description_html, description_json, contributor_ids: [uuid], version: null \| {kind: "auto" \| "idle" \| "pre_restore" \| "restore" \| "pre_resync", actor_id?, restored_from?}}` → `200 {version_id \| null}`; `409 {page_state}` if the page was deleted; `413` over size |
| `GET pages/{page_id}/versions/{version_id}/` | fetch a version for restore | `200 {description_binary}`; `404` unless the version belongs to the page |
| `POST audit-events/` | report events observed by live | body `{events: [{workspace_slug, page_id, actor_id, event_type, metadata, occurred_at}]}` (≤ 100); unknown types or metadata keys are rejected |

Store rules: runs in a transaction with a row lock on the page; a `version` is skipped when the
content hash equals the latest version; `contributor_ids` must be users (unknown ids are dropped,
not trusted for access).

## api → live (`{LIVE_BASE_PATH}/internal/`)

| Method & path | Purpose | Body / response |
|---------------|---------|-----------------|
| `POST pages/{page_id}/restore` | apply a restore the API has already authorized | body `{workspace_id, version_id, actor_id}` → `200 {version_id, pre_restore_version_id}`; `409` if the page is not editable; `423` if another restore holds the lock longer than 10 s |

The API calls this only after verifying the actor's `edit` access and that the version belongs to
the page ([api-rest.md](./api-rest.md) §5).

## api → live events (Redis pub/sub channel `coedit:events`)

Published after commit. Hints only: live always re-verifies through the API before changing a
session, and the periodic re-check covers any missed event.

```json
{ "type": "access_changed", "user_id": "uuid|null", "page_id": "uuid|null",
  "project_id": "uuid|null", "workspace_id": "uuid|null" }
{ "type": "page_state_changed", "page_id": "uuid" }
{ "type": "sign_in_ended", "user_id": "uuid" }
{ "type": "entity_changed", "ref": { "type": "page|work_item", "id": "uuid" } }
```

| Event | Emitted when | Live reaction |
|-------|--------------|---------------|
| `access_changed` | project/workspace membership created, changed, deactivated or removed; page `access` or owner changed; project–page link removed; project `guest_view_all_features` changed; account deactivated | re-verify matching sessions now |
| `page_state_changed` | lock, unlock, archive, unarchive, delete | re-verify all sessions of the page |
| `sign_in_ended` | sign-out or session invalidation | re-verify that user's sessions |
| `entity_changed` | work item saved; page properties changed | notify connections holding a valid watch for `ref` |

## Embed watch tokens

Issued by the API in the embed resolver response, verified by live.

`token = base64url(payload) + "." + hex HMAC-SHA256(LIVE_SERVER_SECRET_KEY, "embed-watch" + payload)`
with `payload = {"u": user_id, "t": type, "i": id, "exp": unix_seconds}`, `exp ≤ now + 60`.

Live accepts a token only if the signature is valid, it has not expired, and `u` equals the
connection's authenticated user.
