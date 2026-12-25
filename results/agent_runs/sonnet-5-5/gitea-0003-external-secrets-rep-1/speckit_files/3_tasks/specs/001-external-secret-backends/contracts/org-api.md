# Contract: Org API

Base `/api/v1/orgs/{org}/actions/secret-backends`. All routes: org owner (or site admin) only, `404` when `[actions] EXTERNAL_SECRETS` is off. Responses never contain `credential`; they carry `has_credential: true`.

| Method | Path | Body | Result |
|--------|------|------|--------|
| GET | `/` | | `[SecretBackend]` |
| POST | `/` | `CreateSecretBackendOption` | `201 SecretBackend` |
| GET | `/{name}` | | `SecretBackend` with `grants` |
| PATCH | `/{name}` | `EditSecretBackendOption` (credential optional; omitted keeps existing) | `SecretBackend` |
| DELETE | `/{name}` | | `204` |
| PUT | `/{name}/grants` | `[SecretBackendGrant]` (replaces policy) | `[SecretBackendGrant]` |

```jsonc
// SecretBackend
{ "name": "corp-vault", "type": "vault", "endpoint": "https://vault.example.com",
  "auth_method": "approle", "config": {"namespace": "ci"}, "enabled": true,
  "allow_passthrough": false, "has_credential": true,
  "health": {"status": "healthy", "checked_at": "2026-12-24T10:00:00Z", "message": ""} }
// SecretBackendGrant
{ "repository": "org/repo" /* or "*" */, "environment": "production",
  "refs": ["main"], "paths": ["kv/data/apps"], "keys": ["*"],
  "passthrough_policies": [] }
```

Errors: `422` invalid endpoint/egress denied/invalid path pattern (nothing stored), `403` non-owner, `404` unknown connection or feature off, `409` duplicate name. Writes are audited; narrowing grants, disabling, credential edits and deletes drop cache and leases immediately.
