# Contract: OCS API (logged-in users)

Base: `/ocs/v2.php/apps/files_sharing/api/v1/access-requests`. Standard OCS envelope. Authentication: session or app password. Controller: `AccessRequestAPIController`. Documented in `openapi.json` through the usual OpenAPI attributes.

| Method | Path | Purpose | Auth / limits |
|--------|------|---------|---------------|
| GET | `/card/{fileId}` | Card metadata (name, icon, owner, folder path, size, mtime, preview URL, state: `requestable`, `already_has_access`, `pending`, `no_longer_exists`, `ask_folder_admin`) | user; `UserRateLimit` |
| POST | `/` | Create request. Body: `fileId`, `level` (1–3), `message?`, `raisesShareId?` | user; `UserRateLimit`; replaces existing pending |
| DELETE | `/{id}` | Withdraw own pending request | requester only |
| GET | `/item/{fileId}` | List pending requests the caller can decide, with deciders and requested level | caller must hold Share on item |
| POST | `/{id}/decision` | Body: `action` (`approve`\|`decline`), `level?`, `note?` | caller must be a decider *now*; capped to caller's permissions |
| GET | `/folder/{fileId}/rules` | List rules | decider of folder |
| POST | `/folder/{fileId}/rules` | Body: `kind` (`group`\|`domain`), `value` | decider; group membership required; feature switch on |
| DELETE | `/rules/{ruleId}` | Remove rule | any decider of the folder |

## Responses and errors

- 200/201: the request or rule object. Fields are described in [data-model.md](../data-model.md). The response never includes secrets or token hashes.
- 400: validation (message too long, bad level). 403: not a decider, or approval exceeds own permissions. 404: item or request unknown (the same response for unauthorised callers, to limit enumeration). 409: already answered, with `{state, decider}`. 422: sharing rules forbid the share (reason included, request stays pending). 429: rate limit.

Decision of a request the caller already lost Share permission on returns 403 and changes nothing.
