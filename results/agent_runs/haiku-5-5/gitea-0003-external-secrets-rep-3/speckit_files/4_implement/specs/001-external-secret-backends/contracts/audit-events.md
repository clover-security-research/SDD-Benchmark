# Contract: Audit Events

**Feature**: `001-external-secret-backends` | **Covers**: FR-031, FR-032, SC-008

Actions are defined with `define()` in `models/audit/action.go`. Each name must be unique, because `define` panics on duplicates. Events are written through `services/audit.Record` (or `RecordAs` for owner-initiated changes).

## Configuration changes (owner-initiated)

| Action | Scope | Metadata |
|--------|-------|----------|
| `secret_backend:create` | organization | connection name, type, address |
| `secret_backend:update` | organization | connection name, changed field names (never values) |
| `secret_backend:enable` / `secret_backend:disable` | organization | connection name |
| `secret_backend:policy` | organization | connection name, old and new policy type, repo IDs or environments |
| `secret_backend:passthrough` | organization | connection name, new passthrough setting |
| `secret_backend:delete` | organization | connection name |

The actor is the owner who made the change (FR-032). Credential fields are never included in metadata, including in the update event: only the field name `credentials` is recorded.

## Resolution events (job-initiated)

| Action | Scope | Metadata |
|--------|-------|----------|
| `secret_backend:resolve` | organization | connection, path, key, cache outcome (`hit` or `miss`), acting repository ID and name, environment |
| `secret_backend:lease` | organization | connection, path, key, lease event (`issued`, `released`, `renew_failed`) |
| `secret_backend:denied` | organization | connection, reference name, reason (`policy`, `fork_pr`, `disabled`, `passthrough_not_enabled`) |

- The actor for job-initiated events is the job's credential, recorded as `gitea-actions:<task id>` in `ActorCredential` (existing field in `models/audit/audit_event.go`).
- Resolution events are written for every resolution, including cache hits, so that SC-007 and FR-031 can be checked from the log.
- `secret_backend:denied` is written even though no backend call is made, so refused access attempts are visible (FR-016, SC-003).
- No event includes a resolved value, a passthrough token or a lease secret. The lease ID is recorded only as the lease event's reference, not as a credential.

## Timing

Events are written in the same request or task step that causes them, which keeps the within-the-minute requirement in SC-008.
