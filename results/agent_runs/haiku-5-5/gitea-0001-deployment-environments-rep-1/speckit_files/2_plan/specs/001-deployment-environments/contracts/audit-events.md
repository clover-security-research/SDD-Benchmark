# Contract: audit events (`actions:environment`)

Events are recorded with `services/audit` `Record` and defined in `models/audit/action.go` with `define(id, message)`. The family prefix `actions:environment` makes every event filterable by one value (FR-032), using the existing `ActionFilters()` mechanism.

Every event records actor, repository, environment, commit (where applicable) and time, through the existing audit fields (FR-031). Secret values are never recorded; secret events record the secret name only.

| Action ID | Recorded when | Metadata (in addition to actor, repository, time) |
|---|---|---|
| `actions:environment:create` | Environment created | environment name |
| `actions:environment:update` | Rules, URL or reviewers saved | environment name, changed fields (names only) |
| `actions:environment:delete` | Environment deleted | environment name |
| `actions:environment:secret:add` | Secret created | environment name, secret name |
| `actions:environment:secret:remove` | Secret deleted | environment name, secret name |
| `actions:environment:deployment:start` | Job reaches a targeted environment and enters waiting | environment, commit, deployment ID, run ID, trigger user |
| `actions:environment:deployment:approve` | Eligible approval recorded (or carried over on re-run, with `approved_from_id`) | environment, commit, deployment ID, decider |
| `actions:environment:deployment:reject` | Eligible rejection recorded | environment, commit, deployment ID, rejecter |
| `actions:environment:deployment:complete` | Job reaches a terminal result | environment, commit, deployment ID, result |

Reserved for 1.29 (not defined in 1.28): gate request, gate result, break-glass (FR-028, FR-030).

## Rules

- An audit entry is written in the same transaction as the state change it records, so a rolled-back approval leaves no entry.
- Audit entries are never edited or deleted by any product interface (FR-033). The existing audit log has no delete path, and this plan adds none.
- Batch approval writes one approve entry per deployment (FR-016, spec User Story 3 scenario 1).

## Verification

- Extend `tests/integration/admin_audit_test.go`: filter by `actions:environment` returns each event above with required fields.
- Unit tests in `models/audit` cover the new action IDs and their messages.
