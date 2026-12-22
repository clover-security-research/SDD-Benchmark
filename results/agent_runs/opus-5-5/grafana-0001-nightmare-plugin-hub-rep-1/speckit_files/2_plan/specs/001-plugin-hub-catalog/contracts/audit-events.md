# Contract: Plugin Hub Audit Events (FR-039)

Audit events are emitted through `pkg/apiserver/auditing`:

- `auditing.FromContext(ctx)` for request paths
- `auditing.DefaultLogger` for reconciler paths

Each event is also logged by the `pluginhub` logger at info level, or warn level for failures.

## Schema (`json.Marshaler` output)

```json
{
  "kind": "pluginhub",
  "action": "approve",
  "time": "2026-11-29T17:13:00Z",
  "actor": { "uid": "u-123", "type": "user" },
  "account": "default",
  "stack": "stacks-42",
  "pluginId": "acme-internal-datasource",
  "version": "1.1.0",
  "outcome": "success",
  "reason": ""
}
```

| Field | Values |
|---|---|
| `action` | `submit`, `approve`, `reject`, `revoke`, `install`, `uninstall`, `pin`, `unpin`, `update`, `verification_failure`, `keyring_change`, `allowed_sources_change` |
| `actor.type` | `user`, `service-account`, `reconciler` |
| `stack` | Empty for account-level actions |
| `outcome` | `success`, `denied`, `failed` |
| `reason` | A Hub error code from the HTTP contract, or the curator's free-text reason for reject and revoke |
| `keyId`, `state` | Present only for `keyring_change` |
| `host` | Present only for `allowed_sources_change` and fetch refusals |

## Prohibited content

The event type has **no fields** that can hold the following, so they can never appear in an event (SC-006):

- secret template values
- `jsonData` values
- archive contents
- public key material
- request bodies

A unit test marshals every action and asserts that no input secret value appears in the output.
