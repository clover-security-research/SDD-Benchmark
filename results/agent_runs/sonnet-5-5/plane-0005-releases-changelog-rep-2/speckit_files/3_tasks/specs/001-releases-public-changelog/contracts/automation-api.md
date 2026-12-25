# Contract: Automation API (API key, `X-Api-Key`)

Base: `/api/v1/workspaces/{slug}/`. Acts as the key's user with the same rules as the app API; a key owned by a Guest → `403`.

| Method & path | Purpose |
|---|---|
| `POST releases/` | Create release `{name, version, target_date?}` (caller becomes owner) |
| `GET releases/{id}/` | Read |
| `POST releases/{id}/items/` | Add by `{identifiers: ["WEB-1", …]}` (≤ 500; same resolve/unknown semantics, atomic) or `{issue_ids}` |

Documented via the existing OpenAPI helpers in `plane/utils/openapi`.
