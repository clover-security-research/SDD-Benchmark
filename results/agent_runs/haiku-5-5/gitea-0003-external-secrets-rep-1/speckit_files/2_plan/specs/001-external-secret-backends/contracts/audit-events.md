# Contract: Audit events

**Feature**: `001-external-secret-backends` | **Spec**: FR-032, FR-034, SC-006, SC-010

Events are defined in `models/audit/action.go` with `define(id, message)` and recorded through `services/audit`. Each event carries the actor, scope (organization), connection, and time. No event ever carries a resolved value, a path that is a secret, or auth material (SC-006).

## Connection changes (FR-034)

| Action id | Recorded when |
| :--- | :--- |
| `organization:secret_backend:add` | a connection is created |
| `organization:secret_backend:update` | address, auth material, policy, or enabled state changes |
| `organization:secret_backend:passthrough` | passthrough is enabled or disabled (includes acknowledgement) |
| `organization:secret_backend:remove` | a connection is deleted |

Message templates name the connection and the acting user, for example: `Updated secret backend {secret_backend} of organization {scope}.` The field list changed is recorded by name only, never by value.

## Resolution events (FR-032)

| Action id | Recorded when | Outcome field |
| :--- | :--- | :--- |
| `repository:secret_backend:resolve` | a reference resolved from cache or backend | `hit` or `miss` |
| `repository:secret_backend:deny` | policy, fork, or switch check denies a reference | reason category (no connection contents) |
| `repository:secret_backend:fail` | path or key not found, or backend unreachable | category |
| `repository:secret_backend:lease` | a lease was issued, renewed, or released | `issued`, `renewed`, `released`, `failed` |

Each resolution event carries: connection name, path, key, outcome, repository, environment, job, actor, and time (US8-2). The actor is the run's trigger user, or the event actor for scheduled runs.

## Volume

Resolution events are written once per distinct reference per job, not per step. Measure volume during implementation and record the result in the PR description, because the audit table is shared (research Decision 9).

## Retention

Follows the instance's existing audit retention (spec Assumptions). No new retention setting.
