# Contract: Connection management (REST API and web)

**Feature**: `001-external-secret-backends` | **Spec**: FR-001, FR-002, FR-003, FR-004, FR-006, FR-007, FR-014, FR-018, FR-029, FR-031, FR-035, FR-036

Applies to organization owners only. Every endpoint returns `403` for any other member (FR-018, US2-5, US8-3). When the instance switch is off, endpoints return `404` and the web page is not shown (FR-036).

## REST API (v1)

Base path: `/api/v1/orgs/{org}/actions/secret-backends`. Documented with swagger comments per `docs/guidelines-backend.md`. Request and response bodies are structs in `modules/structs/`.

| Method | Path | Success | Purpose |
| :--- | :--- | :--- | :--- |
| GET | `` | 200 list, `X-Total-Count` | list connections (pagination `page`, `limit`) |
| POST | `` | 201 + connection | create (FR-001) |
| GET | `/{id}` | 200 + connection | read one |
| PATCH | `/{id}` | 200 + connection | edit fields, policy, passthrough, enabled state (FR-001, FR-017) |
| DELETE | `/{id}` | 204 | delete; purges local cache (FR-024) |

### Connection representation (response)

```json
{
  "id": 1,
  "name": "prod-vault",
  "type": "vault",
  "address": "https://vault.example.internal:8200",
  "auth_method": "approle",
  "auth_material_set": true,
  "enabled": true,
  "reachable": "reachable",
  "last_checked": "2026-12-24T10:00:00Z",
  "policy": {"kind": "selected_repos", "repositories": ["org/a", "org/b"], "environments": []},
  "passthrough_enabled": false,
  "created": "...",
  "updated": "..."
}
```

Rules:
- `auth_material` is accepted on create and on PATCH but never returned (FR-007). The response carries only `auth_material_set` (US2-4).
- `policy.kind` is one of `none`, `all_repos`, `selected_repos`, `environments` (FR-014). New connections start with `none`.
- `passthrough_enabled` may be set to `true` only with an explicit `passthrough_acknowledged: true` in the same request. Without it, the request fails with `422` and the message states that a job using passthrough can read anything the connection's identity can read, regardless of the policy (FR-031).

### Errors

- `400` invalid body or a rejected address, with a reason (FR-004). The reason never contains auth material.
- `403` not an organization owner (FR-018).
- `404` unknown connection or feature off.
- `409` duplicate `name` for the organization.
- `422` passthrough without acknowledgement, or passthrough on a non-Vault connection in 1.29.
- `default` responses reference `#/responses/error` per `docs/guidelines-backend.md`.

## Web UI

- Route: organization settings → Actions → "Secret backends" (next to Secrets and Variables).
- Visible only to organization owners and only when the instance switch is on (FR-036, US8-3).
- Actions: create, edit (address, auth material fields that are write-only, policy, passthrough with confirmation text from FR-031), enable or disable, delete.
- The list shows type, reachability status, time of last check, and policy kind.
- Implementation: Go HTML template with a small form, per `docs/guidelines-frontend.md` (simple page; Vue is not needed). Writes go through the same service as the API.

## Save-time behaviour

On create and on any change to address or auth material:
1. The address is validated and checked against the egress policy (FR-004, FR-005).
2. For Vault, an AppRole login is attempted with the given material. For AWS, `AssumeRole` is attempted.
3. On failure, the save is rejected with the reason. Nothing is stored.
4. On success, `reachable = reachable`, `last_checked = now`, and `generation` increments.

Failed periodic checks later only update `reachable` and `last_checked` (FR-006).
