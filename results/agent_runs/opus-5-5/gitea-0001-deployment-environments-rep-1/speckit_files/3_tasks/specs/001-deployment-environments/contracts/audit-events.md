# Contract: Audit events (`actions:environment` family)

Events are defined in `models/audit/action.go`. Filtering on the prefix `actions:environment` selects all of them (US3).

- **Scope**: the repository that owns the environment. For organisation environments, environment management events use the organisation scope, and deployment events use the deploying repository's scope.
- **Origin**: ui, api or system.
- **Actor**:
  - the doer for user actions;
  - `gitea-actions` (-2) for timers, expiry and job completion;
  - `gitea-environment-gate` (-6, new system user) for gate callbacks and delivery results.
- **Forbidden in any field** (FR-033): secret values, gate secrets, callback tokens.

| Action ID | When | Metadata keys (besides the standard actor/scope/time) |
|---|---|---|
| `actions:environment:create` | environment created | environment, environment_id |
| `actions:environment:update` | name or URL changed | environment, environment_id, changes |
| `actions:environment:delete` | environment deleted | environment, environment_id |
| `actions:environment:protection:update` | reviewers, N, timer, ref policy or gate changed | environment, environment_id, changes (names of the changed rules, gate URL host) |
| `actions:environment:secret:add` / `:update` / `:remove` | environment secret changed | environment, environment_id, secret (name only) |
| `actions:environment:variable:add` / `:update` / `:remove` | environment variable changed | environment, environment_id, variable (name only) |
| `actions:environment:deployment:request` | deployment created (any outcome, including policy_failed) | deployment fields¹ |
| `actions:environment:deployment:approve` | reviewer approval recorded | deployment fields¹, comment |
| `actions:environment:deployment:reject` | reviewer rejection | deployment fields¹, comment |
| `actions:environment:deployment:gate_request` | gate notification delivered or permanently failed | deployment fields¹, gate_host, result (`delivered`/`failed`/`denied`) |
| `actions:environment:deployment:gate_result` | valid callback accepted | deployment fields¹, state, comment |
| `actions:environment:deployment:gate_refused` | callback refused | reason, deployment_id (only when the token matched) |
| `actions:environment:deployment:break_glass` | site admin break-glass | deployment fields¹, justification |
| `actions:environment:deployment:complete` | deployment reached a terminal state | deployment fields¹, result (`succeeded`/`failed`/`rejected`/`cancelled`/`expired`/`policy_failed`/`error`), reason |

¹ Deployment fields: `environment`, `environment_id`, `deployment_id`, `run_id`, `job_id`, `attempt`, `commit_sha`, `ref`, `trigger_user`.

Every event in the list in FR-032 maps to exactly one row above. Message templates use only the metadata keys, e.g. `"{actor} approved deployment of {commit_sha} to {environment} (run {run_id})"`.

**Coverage invariant** (SC-002): for every deployment that is `succeeded` or `failed` and whose environment had rules, the log contains `approve` entries up to N, a `gate_result`, or `break_glass` for the same `deployment_id`.
