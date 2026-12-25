# Contract: Audit Events

Family filter: `actions:environment`. The scope is the repository. [1.29] Organisation environments use the organisation for management events.

## Actions

| Action | When |
|---|---|
| `actions:environment:create`, `:update`, `:delete` | `update` has `old` and `new` settings |
| `actions:environment:secret:add`, `:secret:update`, `:secret:remove` | name only |
| `actions:environment:variable:add`, `:variable:update`, `:variable:remove` | name only |
| `actions:environment:deployment:start` | the job reached the gate |
| `actions:environment:deployment:hold` | |
| `actions:environment:deployment:refuse` | branch policy, unknown environment, feature off, environment deleted |
| `actions:environment:deployment:approve`, `:deployment:reject` | |
| `actions:environment:deployment:selfapproval` | refused attempt |
| `actions:environment:deployment:release` | includes rules and how each was satisfied |
| `actions:environment:deployment:reuse` | links to the originally approved deployment |
| `actions:environment:deployment:expire`, `:deployment:cancel`, `:deployment:complete` | |
| `actions:environment:gate:request`, `:gate:result`, `:gate:refuse` | [1.29] |
| `actions:environment:deployment:breakglass` | [1.29] |

The actor is the signed-in user, or the system for timers and expiry. For start and completion it is the user who triggered the attempt.

## Metadata

All entries: `environment`, `environment_id`.

Deployment entries also have `deployment_id`, `run_id`, `run_index`, `attempt`, `job_id`, `job`, `commit`, `ref`, `trigger_event`, `initiators` (`[{id, name}]`), `workflow`, `workflow_repo`, `workflow_commit`, and `pull_request` where it applies.

| Entry | Additional |
|---|---|
| `approve`, `reject` | `comment` |
| `refuse` | `reason` |
| `release` | `release_kind`, `rules_version`, `rules`: list of `{type, required, satisfied_by}` with approver IDs, names and times |
| `reuse` | `source_deployment_id`, `approvers`, `last_approval_at` |
| `complete` | `result`, `held_at`, `released_at`, `started_at`, `ended_at` |
| `breakglass` | `reason`, `skipped_rules`, `was_initiator` |

Secret values, variable values and credentials are never included. The external gate address is logged without user information or query string.

## Guarantees

- A decision, release or environment change and its entry are stored together or not at all.
- Completion and cancellation entries follow within the next sweep if the server stops in between.
- Entries are kept for `ENVIRONMENT_RETENTION_DAYS`, whatever `RETENTION_DAYS` says.
- The JSONL export adds `chain_seq` and `chain_mac` to these entries.

## Verification

```text
gitea admin audit verify [--checkpoint <seq>:<mac>]
```

| Result | Exit code | Output |
|---|---|---|
| Intact | 0 | number of entries, range pruned by retention, current checkpoint |
| Not intact | 1 | first problem: altered, missing, duplicate or reordered sequence, damaged head, or checkpoint mismatch |
| Cannot verify | 2 | for example a database error |

`cron.verify_environment_audit_events` runs the same check daily. It logs the checkpoint, and creates an admin notice on failure.

Operators should store checkpoints outside the database. Changing `SECRET_KEY` makes older entries fail verification.
