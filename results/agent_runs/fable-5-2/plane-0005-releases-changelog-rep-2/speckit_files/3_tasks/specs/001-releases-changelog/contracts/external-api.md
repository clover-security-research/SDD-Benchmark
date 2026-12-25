# Contract: Programmatic API (`/api/v1/`)

Base: `/api/v1/workspaces/{slug}/` · Authentication: existing API token in `X-API-Key` (`APIKeyAuthentication`) · Throttling: existing per-token limit · Format: JSON.

Scope for this feature is what FR-072 asks for: creating releases and adding items, plus the reads needed to use them.

## Same rules as the app

The token acts as its user. Every check is made by the same functions the app API uses (`plane/utils/releases/permissions.py`, `paste.py`, `workflow.py`):

- feature off → `404`;
- the user must be an active workspace Member or Admin → otherwise `403`;
- editing a release requires being its owner, an editor, or a workspace admin;
- a work item can be added only if the token's user may add it (member of its project with role Member or above, or the project is public);
- the 500-entry limit, the single `not_added` list with no reasons, and the status changes caused by adding items to an approved or scheduled release all apply unchanged.

A parity test (in the style of `tests/contract/api/test_api_permission_parity.py`) runs the same cases against both APIs.

## Endpoints

| Method & path | Purpose | Notes |
|---|---|---|
| `GET releases/` | List releases | Same filters and sort order as the app. |
| `POST releases/` | Create a release | Body: `name`, `version`, `target_date?`. The token's user becomes owner. |
| `GET releases/{id}/` | Release detail | Same object as the app, without `permissions`. |
| `GET releases/{id}/items/` | List items | Same per-caller field rules as the app. |
| `POST releases/{id}/items/` | Add items | Body: either `issue_ids: [uuid]` or `identifiers: ["WEB-123", "https://…"]` (≤ 500 in total). Items are recorded with `added_via: "api"`. |

**Add response**

```json
{ "added": ["release-item-uuid"], "not_added": ["SEC-12"], "release_status": "draft" }
```

Not offered through the token API in this feature: review and publishing actions, Changelog settings, widget key, identity signing secret, audiences, approvers, subscribers.
