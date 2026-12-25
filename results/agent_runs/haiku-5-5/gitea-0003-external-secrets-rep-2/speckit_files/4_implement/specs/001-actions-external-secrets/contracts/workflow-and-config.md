# Contract: Workflow syntax, job failure messages and instance settings

## Workflow reference

```yaml
steps:
  - run: deploy --token "${{ secrets.ext('prod-vault', 'kv/data/ci/${{ inputs.service }}', 'token') }}"
```

Form: `secrets.ext(<connection>, <path>, <key>)` (FR-012).

- `<connection>`: string literal, the connection's name.
- `<path>`: string literal or expression. May use workflow context and inputs (FR-013). Evaluated before resolution. Must satisfy a path rule (FR-007).
- `<key>`: string literal naming a key within the secret.
- Optional fourth argument: the literal `'passthrough'`, which asks for a child token instead of the value (User Story 6). Vault connections only.
- Each distinct `(connection, path, key)` is resolved at most once per job (FR-014). Every reference receives the same value.

Gitea rewrites each call to an opaque secret name (`secrets.GITEA_EXT_<hex>`) before the workflow is parsed (research R2). Authors do not see this name. Job logs show the value masked.

Invalid forms, refused at workflow save or run creation with an error that names the problem:
- `<connection>` or `<key>` not a string literal.
- Wrong argument count, or a fourth argument other than `'passthrough'`.

A path that cannot be evaluated is a job failure at start, not a save error, because `needs` context is only known later (research R2).

## Job start failure messages

Each failure happens before the first step (FR-014, FR-019). The job fails with one of these messages. Messages name the reference by connection, path and key, never a value.

| Condition | Message (template) | Spec |
|---|---|---|
| Feature disabled on instance | `external secrets are disabled on this instance` | FR-036 |
| Fork pull request trigger | `external secrets are unavailable for this trigger` | FR-034 |
| Repository or environment not permitted | `connection "{connection}" is not available to this repository` | FR-010 |
| Path matches no rule, or path empty or malformed | `path "{path}" is not permitted for connection "{connection}"` | FR-007, edge cases |
| Backend unreachable | `connection "{connection}" is unreachable; cannot resolve {path}/{key}` | FR-019, edge cases |
| Key missing at path | `key "{key}" not found at "{path}" for connection "{connection}"` | edge cases |
| Empty value | `value for "{key}" at "{path}" is empty` | edge cases |
| Backend refused (revoked, forbidden) | `connection "{connection}" refused access to "{path}"` | FR-027 |
| Lease renewal refused | `external credential is no longer valid` | FR-025 |
| Passthrough not enabled | `passthrough is not enabled for connection "{connection}"` | FR-032 |
| Passthrough not permitted | `connection "{connection}" is not available to this repository` | FR-032 |

No fallback: a failed reference never falls back to a stored Actions secret with the same name (FR-019).

## Job summary

The job summary lists every external reference the job resolved, with its connection, path, key, outcome (`served`, `cached`, `refused`, `failed`, `passthrough`) and source (`backend`, `cache`, `passthrough`, `none`). It never shows a value (FR-038, SC-008).

## Instance settings

```ini
[actions]
; Gates the feature for the whole instance (FR-036).
EXTERNAL_SECRETS = false
; Seconds a resolved value may be served from cache. 0 disables caching. Maximum 300.
EXTERNAL_SECRETS_CACHE_TTL = 60
```

Invalid values stop startup with a message naming the key (as other `[actions]` options do). `EXTERNAL_SECRETS_CACHE_TTL` outside 0 to 300 is a startup error.

Health check interval is fixed at 5 minutes in 1.29 and is not configurable.

## Runner protocol

No change. Resolved values are delivered in the existing `Task.Secrets` map under the opaque names, and the runner masks them as it does for stored secrets.
